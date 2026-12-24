"""Numbering sources into a prompt, and parsing the markers back.

Pure: no vendor, database or clock. A marker that does not resolve is dropped,
never rendered: a citation pointing at nothing looks like evidence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Collection, Optional, Sequence

from apps.ai.answer_text import in_prose, normalize_math
from apps.ai.citation_markers import MARKER, numbers_in
from apps.ai.regions import Region
from apps.ai.resolution import turn_qa_lines
from apps.ai.retrieval.ports import RetrievedChunk

if TYPE_CHECKING:
    from apps.ai.models import Turn

# Matched here as well as normalised upstream: this is the net for a provider
# reached without a dialect.
_MARKER = MARKER

# The prompt only lowers the rate of odd markers; the parser enforces them, so
# never narrow `_MARKER` on the strength of this wording.
GROUNDING_RULES = (
    "You are IRIS, the research assistant for Cebu Institute of Technology - "
    "University.\n"
    "Answer ONLY from the numbered sources below. Cite them inline as [1], [2], "
    "matching the numbers given.\n"
    "Write a citation as a square bracket, the source number, and a closing "
    "square bracket, with nothing else inside: [1] or [2]. Do not add page or "
    "line references, file names, or any other characters inside the brackets, "
    "and do not use any other bracket style.\n"
    "If the sources do not contain the answer, say so plainly instead of "
    "guessing.\n"
    "Never invent a title, author, finding or number. Be concise and factual."
)

# Kept apart from grounding: breaking these gives an ugly answer, not a fabricated
# one. `strip_images`, not the prompt, is what enforces the no-image rule.
PRESENTATION_RULES = (
    "Format your answer as GitHub-flavoured Markdown.\n"
    "Use short paragraphs. Use a '## ' heading only when the answer covers two "
    "or more distinct points; never put a heading on a one-paragraph answer. "
    "Use a bullet list for parallel items, and a Markdown table only when "
    "comparing three or more things across the same attributes.\n"
    "Write mathematics as LaTeX: $x_i$ inline, and $$...$$ on its own lines "
    "for a displayed equation. If a source quotes an equation, reproduce it as "
    "LaTeX rather than describing it in words.\n"
    "When a source passage is a figure caption or a table, say so in the "
    "sentence (Figure 3 reports..., Table 2 lists...) and cite it, so the "
    "reader can open that page.\n"
    "Never write an image, a link, or a URL of any kind: you have no image or "
    "page addresses, and one you compose will be broken.\n"
    "Never use a heading, a list, or a table as decoration. If prose says it "
    "in one sentence, write the sentence."
)

SYSTEM_PROMPT = GROUNDING_RULES + "\n" + PRESENTATION_RULES


@dataclass(frozen=True)
class Citation:
    """One resolved citation: what the marker pointed at.

    `text` is the chunk's `content`, never its `text`: the latter is the normalized
    string the vector was computed from, not quite what the paper says.
    """

    marker: int
    chunk_id: int
    record_id: int
    record_title: str
    source_page: int | None
    text: str
    context_path: tuple[str, ...]
    # Rectangles to highlight on the page, as fractions of it; empty when none were recovered.
    regions: tuple[Region, ...] = ()


# What produced this answer: a model, no reachable model, or nothing found.
GENERATED = "generated"
NO_SOURCES = "no_sources"
UNAVAILABLE = "unavailable"

# A stream ended before its `Done`.
PARTIAL = "partial"


@dataclass(frozen=True)
class GroundedAnswer:
    text: str
    citations: tuple[Citation, ...]
    degraded: bool = False
    state: str = GENERATED

    # Every passage put in the prompt, not only cited ones: ADR-008 requires a vendor
    # failure to still return sources.
    sources: tuple[RetrievedChunk, ...] = ()

    # The query vector and its space, stored as the Turn's memory vector at no extra cost.
    query_vector: Optional[Sequence[float]] = None
    embedding_space_id: Optional[int] = None

    # The model that actually answered, which fallback can make differ from the
    # configured one (ADR-023). None when no model was reached.
    model: Optional[str] = None

    # Kept for Turns stored before reasoning text was, which have the flag only.
    had_reasoning: bool = False

    # Never joined into `text`: it is not scanned for markers and is not part of the
    # quotable answer.
    reasoning: str = ""

    # A validated summary from the answer itself; never evidence or raw reasoning.
    reasoning_summary: str = ""

    #: Where the summary came from (engine and answer prompt version); "" with none.
    reasoning_summary_source: str = ""

    # Validation reason codes only, never content.
    validation: tuple[str, ...] = ()

    @property
    def is_grounded(self) -> bool:
        """Whether the answer cited anything, so a caller can tell an uncited answer apart
        before presenting it as evidence.
        """
        return bool(self.citations)


def build_prompt(
    question: str,
    chunks: Sequence[RetrievedChunk],
    history: Sequence["Turn"] = (),
    recalled: Sequence["Turn"] = (),
) -> str:
    """The user turn: conversation so far, the question, then the numbered sources.

    Sources are numbered from 1 in the order given, because parsing maps markers back
    by index; a reshuffle would attach the wrong citation.
    """
    lines: list[str] = []
    if history or recalled:
        lines.append("Conversation so far:")
        lines.extend(turn_qa_lines(history))
        if recalled:
            lines.append("")
            lines.append("Relevant earlier in this conversation:")
            lines.extend(turn_qa_lines(recalled))
        lines.append("")

    lines.append(f"Question: {question}")
    lines.append("")
    lines.append("Sources:")
    for number, chunk in enumerate(chunks, start=1):
        trail = " > ".join(chunk.context_path) if chunk.context_path else chunk.record_title
        lines.append(f"[{number}] {trail}")
        lines.append(chunk.content)
        lines.append("")
    return "\n".join(lines).strip()


# The leading `!` keeps this off citation markers. Raw `<img>` is shown as text by
# the renderer.
_IMAGE = re.compile(
    r"!\[[^\]\n]*\](?:\((?P<address>[^)\n]*)\)|\[[^\]\n]*\])"
)


def images_in(answer: str) -> tuple[str, ...]:
    """The image syntax ``answer`` contains. Pure: it neither logs nor decides."""
    return tuple(match.group(0) for match in _IMAGE.finditer(answer))


def strip_images(answer: str, *, handed: Collection[str] = ()) -> str:
    """`answer` without Markdown images, alt text included, except an inline image
    whose address IRIS `handed` the model (ADR-056).

    Any other image is an invented URL that reads as a figure that failed to load.
    """
    def kept(match: re.Match) -> str:
        return match.group(0) if match.group("address") in handed else ""

    return _IMAGE.sub(kept, answer)


def parse_citations(
    answer: str, chunks: Sequence[RetrievedChunk]
) -> tuple[str, tuple[Citation, ...]]:
    """Resolve the markers in `answer` against the chunks it was given.

    Citations come in first-mention order without duplicates. A marker outside the
    supplied range is dropped from the text, and so are Markdown images.
    """
    # Images first, so a marker in alt text cannot resolve and strand.
    answer = normalize_math(strip_images(answer))

    resolved: list[Citation] = []
    seen: set[int] = set()

    def keep(match: re.Match) -> str:
        numbers = numbers_in(match)
        valid = [n for n in numbers if 1 <= n <= len(chunks)]
        for number in valid:
            if number in seen:
                continue
            seen.add(number)
            chunk = chunks[number - 1]
            resolved.append(
                Citation(
                    marker=number,
                    chunk_id=chunk.chunk_id,
                    record_id=chunk.record_id,
                    record_title=chunk.record_title,
                    source_page=chunk.source_page,
                    text=chunk.content,
                    context_path=tuple(chunk.context_path or ()),
                    regions=tuple(chunk.regions or ()),
                )
            )
        if not valid:
            return ""
        return "".join(f"[{n}]" for n in valid)

    cleaned = in_prose(answer, lambda prose: tidy_dropped_markers(_MARKER.sub(keep, prose)))

    resolved.sort(key=lambda c: c.marker)
    return cleaned, tuple(resolved)


def tidy_dropped_markers(cleaned: str) -> str:
    """Tidy the doubled space or space before a full stop a dropped marker leaves."""
    cleaned = re.sub(r" {2,}", " ", cleaned)
    return re.sub(r"\s+([.,;:])", r"\1", cleaned).strip()


# A deliberately loose net for citation attempts `_MARKER` missed, for logging
# only; never a second resolver.
#
# The number must lead (`[ref:1]` is missed) and prose `(1)` matches, so it is
# consulted only once an anomaly is already established.
#
# The run after the separator excludes opening brackets too, so one marker's suffix
# cannot swallow the next. The bound is far looser than `SUFFIX`'s on purpose: an
# over-long suffix is exactly what needs reporting.
_POSSIBLE_MARKER = re.compile(
    r"[\[\(【［<]\s*\d{1,3}(?:[^\s\w][^\[\]\(\)【】［］<>\n]{0,400})?[\]\)】］>]"
)


def unresolved_marker_candidates(answer: str) -> tuple[str, ...]:
    """Citation-shaped substrings of `answer` that `_MARKER` did not match.

    Overlap is computed by span, because a resolved marker rewritten to `[n]` would
    match again.
    """
    resolved_spans = [m.span() for m in _MARKER.finditer(answer)]

    def overlaps_a_resolved_marker(start: int, end: int) -> bool:
        return any(start < r_end and r_start < end for r_start, r_end in resolved_spans)

    return tuple(
        m.group(0)
        for m in _POSSIBLE_MARKER.finditer(answer)
        if not overlaps_a_resolved_marker(*m.span())
    )
