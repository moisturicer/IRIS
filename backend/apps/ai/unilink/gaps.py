"""Finding what a plan needs and doesn't show it has (IR-1455, calls 2 and 3).

The model proposes; code decides what may be a main gap. A main gap has a type
from the list and a sentence really in the text. Everything else the model
finds goes to "More to consider", and nothing is dropped there except
duplicates and needs the plan already covers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Collection, Optional, Sequence

from apps.ai.providers.ports import LLMProvider

from .formats import NO_LONGER_ALLOWED, StepFailed, ask, parse_edit, parse_requirements
from .prompts import EDIT_SYSTEM, GAPS_SYSTEM, edit_prompt, gaps_prompt
from .quotes import find_quote
from .reading import split_sections
from .types import (
    Consideration, EditReply, FoundBy, Gap, GapReport, Importance, ItemType,
    Reading, RequirementsReply, SimilarProject, Work,
)

MAX_MAIN_GAPS = 5
#: Similar projects sent with a plan, and how much of each.
MAX_SIMILAR = 8
SIMILAR_CHARS = 2_000

GAPS_STEP = "gaps"
EDIT_STEP = "edit"


@dataclass(frozen=True)
class _Idea:
    """One possible gap before editing. ``quote`` has been checked."""

    kind: str  # gap, usual or general
    what: str
    quote: Optional[str] = None
    type: Optional[ItemType] = None
    seen_in: tuple[int, ...] = ()
    found_by: FoundBy = FoundBy.GENERAL


def find_gaps(
    work: Work,
    reading: Reading,
    *,
    similar: Sequence[SimilarProject],
    llm: LLMProvider,
    allowed: Callable[[], bool],
    may_open: Callable[[Collection[int]], Collection[int]],
) -> GapReport:
    """What ``work`` is missing. Raises `StepFailed`, never a partial result.

    ``allowed`` says whether this text may still be sent for its owner.
    ``may_open`` gives back the similar projects, by number, that the owner
    may open now. Both are asked before each send and again at the end, so a
    project that closes part way ends the run; run it again without that one.
    """
    numbers = {project.number for project in similar}
    openable = set(may_open(numbers)) & numbers
    sent = [
        SimilarProject(project.number, project.title, project.text[:SIMILAR_CHARS])
        for project in similar if project.number in openable
    ][:MAX_SIMILAR]
    sent_numbers = {project.number for project in sent}

    def may_send() -> bool:
        return allowed() and sent_numbers <= set(may_open(sent_numbers))

    ideas = _stated(reading)
    sections = split_sections(work.text)
    for section in sections:
        reply = ask(
            llm, GAPS_STEP, GAPS_SYSTEM,
            gaps_prompt(work.title, section, reading.offers if len(sections) > 1 else (), sent),
            parse_requirements,
            allowed=may_send,
        )
        ideas += _proposed(reply, work, reading, sent_numbers)
    ideas = list(dict.fromkeys(ideas))
    if not ideas:
        _require(may_send, GAPS_STEP)
        return GapReport()

    edit = ask(
        llm, EDIT_STEP, EDIT_SYSTEM,
        edit_prompt(work, reading.problem, (_entry(n, idea) for n, idea in enumerate(ideas))),
        parse_edit, allowed=may_send,
    )
    _require(may_send, EDIT_STEP)
    return _chosen(ideas, edit)


def _require(allowed: Callable[[], bool], step: str) -> None:
    if not allowed():
        raise StepFailed(step, NO_LONGER_ALLOWED)


# -- what the model proposed --------------------------------------------------


def _stated(reading: Reading) -> list[_Idea]:
    return [
        _Idea("gap", need.what, need.quote, need.type, found_by=FoundBy.STATED)
        for need in reading.stated_needs
    ] + [_Idea("general", what) for what in reading.unchecked_needs]


def _proposed(reply: RequirementsReply, work: Work, reading: Reading, sent: set[int]) -> list[_Idea]:
    def quoted(quote):
        return find_quote(quote, work.title, work.text)

    def seen(numbers):
        return tuple(number for number in numbers if number in sent)

    ideas = []
    for need in reply.requirements:
        # Only a sentence really in the plan shows that the plan has it. One that
        # also shows the need, or says it's missing, leaves doubt: the author decides.
        quote, cover = quoted(need.implied_by), quoted(need.covered_by)
        doubtful = cover is not None and (cover == quote or _says_missing(cover, reading))
        if cover and not doubtful:
            continue
        kind = "gap" if quote and need.type and not doubtful else "general"
        ideas.append(_Idea(kind, need.what, quote, need.type, seen(need.seen_in), FoundBy.IMPLIED))
    ideas += [
        _Idea("usual", need.what, quoted(need.relates_to), need.type, seen(need.seen_in), FoundBy.SIMILAR)
        for need in reply.usual_needs
    ]
    ideas += [_Idea("general", need.what) for need in reply.general_needs]
    return ideas


def _says_missing(cover: str, reading: Reading) -> bool:
    return any(cover in need.quote or need.quote in cover for need in reading.stated_needs)


def _entry(number: int, idea: _Idea) -> dict:
    return {"number": number, "kind": idea.kind, "type": idea.type.value if idea.type else None,
            "what": idea.what, "quote": idea.quote}


# -- what the author sees -----------------------------------------------------


def _chosen(ideas: list[_Idea], edit: EditReply) -> GapReport:
    """Apply the edit. An idea is used once; one the editor skipped is kept."""
    waiting = dict(enumerate(ideas))

    def take(sources):
        return [waiting.pop(number) for number in sources if number in waiting]

    main: list[Gap] = []
    more: list[Consideration] = []
    for edited in edit.gaps:
        merged = take(edited.sources)
        lead = next((idea for idea in merged if idea.kind == "gap"), None)
        if lead is None:
            more += _considered(merged, edited.question)
            continue
        main.append(Gap(
            type=lead.type, what=lead.what, quote=lead.quote, importance=edited.importance,
            question=edited.question or _question(lead), plain=edited.plain or lead.what,
            ideal_offer=edited.ideal_offer, found_by=lead.found_by, seen_in=_seen(merged),
        ))
    main.sort(key=lambda gap: gap.importance is not Importance.CRITICAL)
    more = [
        Consideration(gap.what, gap.question, gap.type, gap.found_by, gap.quote, gap.seen_in)
        for gap in main[MAX_MAIN_GAPS:]
    ] + more
    for edited in (*edit.usual, *edit.general):
        more += _considered(take(edited.sources), edited.question)
    for idea in waiting.values():
        more += _considered([idea], "")
    return GapReport(tuple(main[:MAX_MAIN_GAPS]), tuple(more))


def _considered(merged: list[_Idea], question: str) -> list[Consideration]:
    if not merged:
        return []
    lead = merged[0]
    return [Consideration(
        lead.what, question or _question(lead), lead.type, lead.found_by if lead.type else FoundBy.GENERAL,
        next((idea.quote for idea in merged if idea.quote), None), _seen(merged),
    )]


def _seen(merged: list[_Idea]) -> tuple[int, ...]:
    return tuple(dict.fromkeys(n for idea in merged for n in idea.seen_in))


def _question(idea: _Idea) -> str:
    return f"Does your plan cover this: {idea.what.rstrip('.?')}?"
