"""Why retrieval returned what it returned, so a refusal can be diagnosed.

The outcome is computed over the selection stage only (what the retriever
returned); recall-stage counts never classify. A count that cannot be observed is
None, not zero. Records `visible_to` removes are never candidates and never reach
a bucket. Nothing here is serialized.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Iterable, Optional

# The six outcomes.
FAILED = "failed"
EMPTY = "empty"
WITHHELD_ALL = "withheld_all"
NONE_RELEVANT = "none_relevant"
FOUND_RELEVANT = "found_relevant"
FOUND_UNASSESSED = "found_unassessed"

# Precedence order, the order `classify` tests in.
OUTCOMES: tuple[str, ...] = (
    FAILED,
    EMPTY,
    WITHHELD_ALL,
    NONE_RELEVANT,
    FOUND_RELEVANT,
    FOUND_UNASSESSED,
)


def _ids(value: Optional[Iterable[int]]) -> Optional[frozenset[int]]:
    return None if value is None else frozenset(value)


def chunk_ids(chunks: Iterable) -> frozenset[int]:
    return frozenset(chunk.chunk_id for chunk in chunks)


@dataclass(frozen=True)
class ChunkBuckets:
    """Sets of chunk ids over one stage of retrieval.

    The first four are terminal and mutually exclusive; `gate_evaluated` is what the
    disclosure gate ran on and overlaps `withheld`. None means not observable on this
    path.
    """

    withheld: Optional[frozenset[int]] = None
    below_floor: Optional[frozenset[int]] = None
    kept: Optional[frozenset[int]] = None
    not_selected: Optional[frozenset[int]] = None
    gate_evaluated: Optional[frozenset[int]] = None

    TERMINAL: ClassVar[tuple[str, ...]] = (
        "withheld",
        "below_floor",
        "kept",
        "not_selected",
    )

    def __post_init__(self) -> None:
        for name in (*self.TERMINAL, "gate_evaluated"):
            object.__setattr__(self, name, _ids(getattr(self, name)))

    @property
    def counts(self) -> dict[str, Optional[int]]:
        names = (*self.TERMINAL, "gate_evaluated")
        return {
            name: (None if getattr(self, name) is None else len(getattr(self, name)))
            for name in names
        }

    @property
    def observed(self) -> frozenset[int]:
        """The union of the terminal buckets this stage observed."""
        seen: frozenset[int] = frozenset()
        for name in self.TERMINAL:
            bucket = getattr(self, name)
            if bucket is not None:
                seen |= bucket
        return seen

    @property
    def overlaps(self) -> dict[tuple[str, str], frozenset[int]]:
        """Any chunk in two terminal buckets at once. Empty is the invariant."""
        found: dict[tuple[str, str], frozenset[int]] = {}
        names = [n for n in self.TERMINAL if getattr(self, n) is not None]
        for position, left in enumerate(names):
            for right in names[position + 1:]:
                shared = getattr(self, left) & getattr(self, right)
                if shared:
                    found[(left, right)] = shared
        return found


@dataclass(frozen=True)
class RetrievalConfiguration:
    """How retrieval was configured, without which the counts cannot be read."""

    mode: Optional[str] = None
    degraded: Optional[bool] = None
    embedding_space_id: Optional[int] = None
    recall_limit: Optional[int] = None
    requested_limit: Optional[int] = None
    reranker: Optional[str] = None
    reranker_transmits: Optional[bool] = None
    disclosure_gate: Optional[bool] = None
    max_sources: Optional[int] = None

    @property
    def summary(self) -> dict[str, object]:
        """Only what this stage knows."""
        return {
            name: getattr(self, name)
            for name in self.__dataclass_fields__
            if getattr(self, name) is not None
        }


@dataclass(frozen=True)
class StageDiagnostics:
    """One stage's buckets and configuration; all absent where the stage does not exist."""

    buckets: ChunkBuckets = ChunkBuckets()
    configuration: RetrievalConfiguration = RetrievalConfiguration()

    @property
    def observed_anything(self) -> bool:
        return any(value is not None for value in self.buckets.counts.values())

    @property
    def summary(self) -> dict[str, object]:
        return {"counts": self.buckets.counts, "config": self.configuration.summary}

    @property
    def log_summary(self) -> dict[str, object]:
        """`summary` without the withheld count, which no log line may carry: it says
        relevant work exists and was refused.
        """
        counts = {k: v for k, v in self.buckets.counts.items() if k != "withheld"}
        return {"counts": counts, "config": self.configuration.summary}


def classify(
    presented: Optional[Iterable[int]],
    buckets: ChunkBuckets,
    *,
    relevance_assessed: bool = False,
) -> str:
    """The one outcome for this retrieval.

    `presented` is None when retrieval raised. With no relevance signal, surviving
    evidence is `found_unassessed`, never irrelevant.
    """
    if presented is None:
        return FAILED

    presented_ids = frozenset(presented)
    if not presented_ids:
        return EMPTY

    if not (presented_ids - (buckets.withheld or frozenset())):
        return WITHHELD_ALL

    if not (buckets.kept or frozenset()):
        # Survivors existed and none was kept: only a relevance floor can do that.
        return NONE_RELEVANT

    return FOUND_RELEVANT if relevance_assessed else FOUND_UNASSESSED


@dataclass(frozen=True)
class RetrievalDiagnostics:
    """The whole retrieval, classified. `degraded` cannot be derived from the counts."""

    outcome: str
    selection: StageDiagnostics = StageDiagnostics()
    recall: StageDiagnostics = StageDiagnostics()
    degraded: bool = False

    @classmethod
    def failed(cls) -> "RetrievalDiagnostics":
        """Retrieval raised, so no bucket was filled."""
        return cls(outcome=FAILED)

    @property
    def summary(self) -> dict[str, object]:
        """Every count, for a test or debugger; a log line takes `log_summary`."""
        return {
            "outcome": self.outcome,
            "degraded": self.degraded,
            "selection": self.selection.summary,
            "recall": self.recall.summary,
        }

    @property
    def log_summary(self) -> dict[str, object]:
        """What an ordinary log line carries: no withheld count."""
        return {
            "outcome": self.outcome,
            "degraded": self.degraded,
            "selection": self.selection.log_summary,
            "recall": self.recall.log_summary,
        }
