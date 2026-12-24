"""The shapes the AI surface puts on the wire: citations, record cards and answer states."""

from __future__ import annotations

from typing import Iterable

from apps.ai.answers.citations import (
    GENERATED,
    NO_SOURCES,
    PARTIAL,
    UNAVAILABLE,
    Citation,
)
from apps.ai.regions import regions_wire
from apps.records.models import Record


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
