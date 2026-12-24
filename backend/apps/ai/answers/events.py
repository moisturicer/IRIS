"""The streaming event vocabulary for Ask IRIS (IR-326).

Yielded by `GroundedAnswerService.answer_stream` in the order a reader should
see them: retrieval, then generation, then the citations resolved once the
full answer is in hand. Pure domain shapes -- turning one into an SSE line is
the view's job (`apps/ai/views/chatbot.py`), the same split `presentation.py`
already draws between the domain's `GroundedAnswer` and the wire's JSON.

**Per ADR-028, this is honest progress reporting for one deterministic
retrieval call followed by one generation call -- never framed as parallel
agents or multi-step autonomous search.** The research lane (ADR-038) is the
one exception: its planner's steps arrive as `AgentStep` (IR-504).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Optional

from .citations import Citation, GroundedAnswer


class AnswerEvent:
    """Common base of the streamed events."""

    name: ClassVar[str]


@dataclass(frozen=True)
class RetrievalStarted(AnswerEvent):
    name: ClassVar[str] = "retrieval_started"


@dataclass(frozen=True)
class RetrievalFinished(AnswerEvent):
    """What retrieval found, before the gate or the model see it."""

    passage_count: int
    record_count: int
    degraded: bool
    name: ClassVar[str] = "retrieval_finished"


@dataclass(frozen=True)
class GenerationStarted(AnswerEvent):
    name: ClassVar[str] = "generation_started"


@dataclass(frozen=True)
class ReasoningDelta(AnswerEvent):
    """One increment of reasoning. Never concatenated into the answer, scanned for
    markers or persisted as `Turn.answer`.
    """

    text: str
    name: ClassVar[str] = "reasoning_delta"


@dataclass(frozen=True)
class TextDelta(AnswerEvent):
    """One increment of the answer, markers unparsed: `parse_citations` needs complete
    markers, so it runs once on the full text.
    """

    text: str
    name: ClassVar[str] = "text_delta"


@dataclass(frozen=True)
class CitationsResolved(AnswerEvent):
    citations: tuple[Citation, ...]
    name: ClassVar[str] = "citations_resolved"


@dataclass(frozen=True)
class Done(AnswerEvent):
    """The stream is over, with the same `GroundedAnswer` `answer()` returns."""

    answer: GroundedAnswer
    name: ClassVar[str] = "done"


# `pending` is only a preview: it establishes no match and counts as none.
PENDING, INCLUDED, EXCLUDED, UNCERTAIN, UNASSESSED = (
    "pending", "included", "excluded", "uncertain", "unassessed",
)
CANDIDATE_STATES = (PENDING, INCLUDED, EXCLUDED, UNCERTAIN, UNASSESSED)


@dataclass(frozen=True)
class CandidatesSelected(AnswerEvent):
    """The candidates a listing will screen, before any is judged.

    Every row names a Record the reader may see. `more_available` False never means
    nothing else exists.
    """

    candidates: tuple[dict, ...]
    limit: int
    more_available: bool
    degraded: bool
    name: ClassVar[str] = "candidates_selected"

    def wire(self) -> dict:
        return {
            "candidates": list(self.candidates), "limit": self.limit,
            "more_available": self.more_available, "degraded": self.degraded,
        }


@dataclass(frozen=True)
class CandidatesUpdated(AnswerEvent):
    """New states for announced candidates: state only, no quote or model text."""

    candidates: tuple[dict, ...]
    name: ClassVar[str] = "candidates_updated"

    def wire(self) -> dict:
        return {"candidates": list(self.candidates)}


@dataclass(frozen=True)
class AgentStep(AnswerEvent):
    """One research-planner step: names, codes and counts, no content. Sent `running`
    first and again with its outcome.
    """

    position: int
    kind: str
    status: str
    tool: str = ""
    duplicate: bool = False
    latency_ms: int = 0
    coverage: Optional[str] = None
    found: Optional[int] = None
    name: ClassVar[str] = "agent_step"

    @classmethod
    def of(cls, position: int, step, *, coverage=None, found=None) -> "AgentStep":
        return cls(position, step.kind, step.status, tool=step.tool, duplicate=step.duplicate,
                   latency_ms=step.latency_ms, coverage=coverage, found=found)

    def wire(self) -> dict:
        return {
            "position": self.position, "kind": self.kind, "status": self.status,
            "tool": self.tool, "duplicate": self.duplicate, "latency_ms": self.latency_ms,
            "coverage": self.coverage, "found": self.found,
        }
