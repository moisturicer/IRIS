"""The retrieval seam: a question and a user in, ranked chunks the user may read out."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from typing import Optional, Sequence

from apps.ai.regions import Region

from .diagnostics import StageDiagnostics

# The two ways a result can have been produced.
VECTOR = "vector"
FULL_TEXT = "full-text"


@dataclass(frozen=True)
class RetrievedChunk:
    """A passage the asking user is entitled to read.

    Carries record and page, so a citation needs no second query where visibility
    could be forgotten.
    """

    chunk_id: int
    record_id: int
    record_title: str
    content: str
    context_path: Sequence[str]
    source_page: Optional[int]
    score: float
    regions: Sequence[Region] = ()
    # The text vector search read and the chunk's element kinds, for the reranker.
    embedded: str = ""
    element_kinds: Sequence[str] = ()


@dataclass(frozen=True)
class RetrievalResult:
    """What a retrieval produced, and how.

    A frozen value, not a list, so a decorator cannot silently drop `degraded`
    (ADR-008 promises the reader is told). `query_vector` is kept to store as a
    Turn's memory vector. `diagnostics` defaults to every bucket absent, not zero.
    """

    passages: tuple[RetrievedChunk, ...] = ()
    degraded: bool = False
    mode: Optional[str] = None
    embedding_space_id: Optional[int] = None
    query_vector: Optional[Sequence[float]] = None
    diagnostics: StageDiagnostics = StageDiagnostics()

    def with_passages(
        self,
        passages: Sequence[RetrievedChunk],
        *,
        diagnostics: Optional[StageDiagnostics] = None,
    ) -> "RetrievalResult":
        """The same result, re-ranked or trimmed, everything else carried forward.

        `diagnostics` may be replaced by a decorator that gates or trims.
        """
        if diagnostics is None:
            return replace(self, passages=tuple(passages))
        return replace(self, passages=tuple(passages), diagnostics=diagnostics)


class Retriever(ABC):
    @abstractmethod
    def retrieve(self, question: str, user, limit: int = 20) -> RetrievalResult:
        """Ranked, permitted passages for `question`.

        Never return a chunk `user` cannot read. A decorator must return
        `inner_result.with_passages(...)`, never a new result, which would reset
        `degraded`.
        """
