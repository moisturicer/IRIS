"""Which retrieved passages the model is given: the disclosure gate and the source cap.

Separate from answering so evaluation can measure the final set without calling a
model. The gate is applied again here because a prompt leaves the deployment too.
Retrieval is classified at this stage, the one gate that runs on every path.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from apps.ai.retrieval.diagnostics import (
    ChunkBuckets,
    RetrievalConfiguration,
    RetrievalDiagnostics,
    StageDiagnostics,
    chunk_ids,
    classify,
)
from apps.ai.retrieval.ports import RetrievalResult, RetrievedChunk
from apps.records.models import Record


def permits_nothing_unknown(record: Record) -> bool:
    from apps.ai.retrieval.reranking import disclosure_permits

    return disclosure_permits(record)


@dataclass(frozen=True)
class Selection:
    passages: tuple[RetrievedChunk, ...]
    diagnostics: RetrievalDiagnostics


@dataclass(frozen=True)
class SourceSelection:
    permits: Callable[[Record], bool] = permits_nothing_unknown
    policy_enabled: bool = True
    max_sources: int = 8

    def disclosable(self, chunks: Sequence[RetrievedChunk]) -> list[RetrievedChunk]:
        # Accepted unknown: the response is the same whether this removed nothing or
        # everything, but the time taken is not (ADR-034 §Security Impact).
        if not self.policy_enabled:
            return list(chunks)
        records = Record.objects.filter(pk__in={c.record_id for c in chunks}).in_bulk()
        allowed = {rid for rid, rec in records.items() if self.permits(rec)}
        return [c for c in chunks if c.record_id in allowed]

    def apply(self, chunks: Sequence[RetrievedChunk]) -> list[RetrievedChunk]:
        return self.disclosable(chunks)[: self.max_sources]

    def select(self, result: RetrievalResult) -> Selection:
        """What the model may be shown, plus the classified outcome."""
        presented = tuple(result.passages)
        survivors = self.disclosable(presented)
        kept = survivors[: self.max_sources]
        buckets = ChunkBuckets(
            withheld=chunk_ids(presented) - chunk_ids(survivors),
            # Absent, not zero: there is no relevance floor to fall below.
            below_floor=None,
            kept=chunk_ids(kept),
            not_selected=chunk_ids(survivors) - chunk_ids(kept),
            # Gate off means it evaluated nothing: empty, not absent.
            gate_evaluated=chunk_ids(presented) if self.policy_enabled else frozenset(),
        )

        return Selection(
            passages=tuple(kept),
            diagnostics=RetrievalDiagnostics(
                # No relevance signal exists, so surviving evidence is unassessed.
                outcome=classify(chunk_ids(presented), buckets, relevance_assessed=False),
                selection=StageDiagnostics(
                    buckets=buckets, configuration=self._configuration(result)
                ),
                recall=result.diagnostics,
                degraded=result.degraded,
            ),
        )

    def _configuration(self, result: RetrievalResult) -> RetrievalConfiguration:
        return RetrievalConfiguration(
            mode=result.mode,
            degraded=result.degraded,
            embedding_space_id=result.embedding_space_id,
            disclosure_gate=self.policy_enabled,
            max_sources=self.max_sources,
        )
