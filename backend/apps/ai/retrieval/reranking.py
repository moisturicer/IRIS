"""Reranking as a decorator over any `Retriever`: widen recall, apply the disclosure
gate, rerank what survives, trim. The wrapped retriever keeps the visibility
guarantee in one place.
"""

from __future__ import annotations

from contextlib import nullcontext
from dataclasses import replace
from typing import Callable, Optional, Sequence

from apps.ai.policy import decision_for_record
from apps.ai.policy.outbound import Dependency, OutboundGuard, Withheld
from apps.ai.providers.noop import NoOpReranker
from apps.ai.providers.ports import Reranker
from apps.records.models import Record

from .diagnostics import (
    ChunkBuckets,
    RetrievalConfiguration,
    StageDiagnostics,
    chunk_ids,
)
from .ports import RetrievalResult, RetrievedChunk, Retriever
from .reranker_input import READS, TODAY, reranker_text

# Reranking needs more candidates than it returns, or it improves nothing.
DEFAULT_RECALL_LIMIT = 100


def disclosure_permits(record: Record) -> bool:
    """Whether this record's content may be sent to a commercial vendor. An unanswered
    embargo refuses (ADR-052). Injectable for tests and other policies.
    """
    return decision_for_record(record).allowed


class RerankingRetriever(Retriever):
    def __init__(
        self,
        inner: Retriever,
        reranker: Optional[Reranker] = None,
        recall_limit: int = DEFAULT_RECALL_LIMIT,
        policy_enabled: bool = True,
        cache: Optional[dict] = None,
        permits: Callable[[Record], bool] = disclosure_permits,
        reads: str = TODAY,
    ) -> None:
        if reads not in READS:
            raise ValueError(f"reranker reads one of {', '.join(READS)}, not {reads!r}")
        self._inner = inner
        self._reranker = reranker or NoOpReranker()
        self._recall_limit = recall_limit
        self._policy_enabled = policy_enabled
        self._cache = cache
        self._permits = permits
        self._reads = reads

    @property
    def _gate_runs(self) -> bool:
        """Whether the gate evaluates anything on this configuration."""
        return self._policy_enabled and self._reranker.transmits_externally

    def _permitted(self, candidates: Sequence[RetrievedChunk]) -> list[RetrievedChunk]:
        """Drop anything the disclosure policy refuses, before the reranker is called:
        filtering its results would be after the text had left (ADR-015). A reranker that
        transmits nothing is not gated.
        """
        if not self._gate_runs:
            return list(candidates)

        record_ids = {c.record_id for c in candidates}
        records = Record.objects.filter(pk__in=record_ids).in_bulk()
        allowed = {rid for rid, record in records.items() if self._permits(record)}
        return [c for c in candidates if c.record_id in allowed]

    def _fence(self, user, candidates):
        """Recheck the gate as the rerank request leaves."""
        if not self._gate_runs:
            return nullcontext()
        guard = OutboundGuard(principal=user, permits=self._permits)
        return guard.fence(lambda: {Dependency.metadata(c.record_id) for c in candidates})

    def _cache_key(self, question: str, candidates: Sequence[RetrievedChunk]):
        """The candidate ids are in the key, so a changed corpus is reranked again."""
        return (question, self._reads, tuple(sorted(c.chunk_id for c in candidates)))

    def _configuration(self, inner: RetrievalResult, limit: int):
        """The settings the recall counts are read under."""
        return RetrievalConfiguration(
            mode=inner.mode,
            degraded=inner.degraded,
            embedding_space_id=inner.embedding_space_id,
            recall_limit=self._recall_limit,
            requested_limit=limit,
            reranker=type(self._reranker).__name__,
            reranker_transmits=self._reranker.transmits_externally,
            disclosure_gate=self._gate_runs,
        )

    def _observed(
        self,
        inner: RetrievalResult,
        limit: int,
        recalled: Sequence[RetrievedChunk],
        survivors: Sequence[RetrievedChunk],
        kept: Sequence[RetrievedChunk],
    ) -> StageDiagnostics:
        """Partition the candidates this stage saw. `below_floor` stays absent: no relevance
        floor exists here. `gate_evaluated` is empty, not absent, when the gate did not
        run.
        """
        recalled_ids = chunk_ids(recalled)
        survivor_ids = chunk_ids(survivors)
        kept_ids = chunk_ids(kept)
        return StageDiagnostics(
            buckets=ChunkBuckets(
                withheld=recalled_ids - survivor_ids,
                kept=kept_ids,
                not_selected=survivor_ids - kept_ids,
                gate_evaluated=recalled_ids if self._gate_runs else frozenset(),
            ),
            configuration=self._configuration(inner, limit),
        )

    def retrieve(self, question: str, user, limit: int = 20) -> RetrievalResult:
        # Carry the inner result through; this decorator only reorders passages.
        inner = self._inner.retrieve(question, user, limit=self._recall_limit)
        # The vendor refuses an empty document.
        permitted = self._permitted(inner.passages)
        texts = {c.chunk_id: reranker_text(c, self._reads) for c in permitted}
        candidates = [c for c in permitted if texts[c.chunk_id].strip()]
        if not candidates:
            return inner.with_passages(
                (),
                diagnostics=self._observed(inner, limit, inner.passages, (), ()),
            )

        key = self._cache_key(question, candidates)
        if self._cache is not None and key in self._cache:
            order = self._cache[key]
        else:
            try:
                with self._fence(user, candidates):
                    ranked = self._reranker.rerank(
                        question, [texts[c.chunk_id] for c in candidates]
                    )
                order = [(item.index, item.score) for item in ranked]
                if self._cache is not None:
                    self._cache[key] = order
            except Withheld as refused:
                # Nothing was sent: keep recall order over what is still permitted.
                if not refused.authorization.provider_refused:
                    candidates = list(refused.authorization.retain(
                        candidates, lambda c: {Dependency.metadata(c.record_id)}))
                order = [(index, c.score) for index, c in enumerate(candidates)]

        # `replace`, so a field added to `RetrievedChunk` survives reranking.
        kept = [
            replace(candidates[index], score=score)
            for index, score in order
        ][:limit]
        return inner.with_passages(
            kept,
            diagnostics=self._observed(inner, limit, inner.passages, candidates, kept),
        )
