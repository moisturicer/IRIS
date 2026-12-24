"""The shapes the AI surface puts on the wire: passages and record cards.

The record lookup is keyed on ids retrieval already permitted and must not
re-derive visibility: a second predicate would drift from `visible_to`.
"""

from __future__ import annotations

from typing import Iterable, Sequence

from apps.ai.answers.citations import (
    GENERATED,
    NO_SOURCES,
    PARTIAL,
    UNAVAILABLE,
    Citation,
)
from apps.ai.regions import regions_wire
from apps.ai.retrieval.ports import RetrievedChunk
from apps.records.models import Record


def passage(chunk: RetrievedChunk) -> dict:
    """One retrieved passage as a reader's citation is built from it. `text` is the
    chunk's `content`, never the normalized text a vector was computed from.
    """
    return {
        "chunk_id": chunk.chunk_id,
        "record_id": chunk.record_id,
        "record_title": chunk.record_title,
        "page": chunk.source_page,
        "text": chunk.content,
        "context_path": list(chunk.context_path or ()),
        # Where to draw the highlight, as fractions of the page (IR-334).
        # Empty is a real answer: open the page, draw nothing.
        "regions": regions_wire(chunk.regions or ()),
        "score": round(float(chunk.score), 4),
    }


def citation(resolved: Citation) -> dict:
    """A passage plus its `[n]` marker. No score: beside a quote it would read as
    confidence in the claim.
    """
    return {
        "marker": resolved.marker,
        "chunk_id": resolved.chunk_id,
        "record_id": resolved.record_id,
        "record_title": resolved.record_title,
        "page": resolved.source_page,
        "text": resolved.text,
        "context_path": list(resolved.context_path or ()),
        "regions": regions_wire(resolved.regions or ()),
    }


def _ranked_record_ids(passages: Sequence[RetrievedChunk]) -> list[int]:
    """Record ids best passage first, no duplicates."""
    seen: list[int] = []
    for passage in passages:
        if passage.record_id not in seen:
            seen.append(passage.record_id)
    return seen


def record_sources(passages: Sequence[RetrievedChunk]) -> list[dict]:
    """Record cards for the retrieved passages, in rank order.

    `score` is the record's best passage, not an average. A record deleted since
    retrieval is skipped.
    """
    ordered_ids = _ranked_record_ids(passages)
    best_score = {}
    for passage in passages:
        current = best_score.get(passage.record_id)
        if current is None or passage.score > current:
            best_score[passage.record_id] = passage.score

    records = (
        Record.objects.filter(pk__in=ordered_ids)
        .select_related("classification")
        .prefetch_related("authors")
        .in_bulk()
    )

    cards = []
    for record_id in ordered_ids:
        record = records.get(record_id)
        if record is None:
            continue
        cards.append(record_card(record, best_score.get(record_id, 0.0)))
    return cards


def record_card(record: Record, score: float) -> dict:
    """One record card, shared with related works so the two cannot drift."""
    return {
        "id": record.id,
        "title": record.title,
        "abstract": (record.abstract or "").strip(),
        "authors": ", ".join(a.name.strip() for a in record.authors.all() if a.name.strip()),
        "origin": record.origin,
        "year": record.publication_year,
        "classification": (
            record.classification.name if record.classification_id else None
        ),
        "score": round(float(score), 4),
    }


def citations(resolved: Iterable[Citation]) -> list[dict]:
    """The citations the answer made, in marker order, not deduplicated by record: two
    passages from one paper are two pieces of evidence.
    """
    return [citation(item) for item in resolved]


# The API's own names for the answer states.
GENERATIVE_MODE = "generative"
NO_RESULTS_MODE = "no_results"
UNAVAILABLE_MODE = "unavailable"
PARTIAL_MODE = "partial"

# A state missing here renders as unavailable, never as a finding.
_WIRE_MODE = {
    GENERATED: GENERATIVE_MODE,
    NO_SOURCES: NO_RESULTS_MODE,
    UNAVAILABLE: UNAVAILABLE_MODE,
    PARTIAL: PARTIAL_MODE,
}

NO_RESULTS_MESSAGE = (
    "No readable sources in the CIT-U repository matched that question. Try "
    "different keywords, or browse Discover to see what is available."
)


def answer_mode(state: str) -> str:
    """The wire name for `state`; an unrecognised one is `unavailable`."""
    return _WIRE_MODE.get(state, UNAVAILABLE_MODE)


def answer_body(mode: str, text: str, *, preserve_no_results: bool = False) -> dict:
    """The `answer`/`message` pair for one answer state.

    `answer` is a written answer or null, so a client cannot present an apology or a
    fragment as a finding.
    """
    if mode == GENERATIVE_MODE:
        return {"answer": text, "message": None}
    if mode == NO_RESULTS_MODE:
        return {"answer": None, "message": text if preserve_no_results else NO_RESULTS_MESSAGE}
    return {"answer": None, "message": text}
