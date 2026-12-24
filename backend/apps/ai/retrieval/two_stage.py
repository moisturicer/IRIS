"""Two-stage retrieval: candidate records, then chunks within them.

Visibility (`visible_to(user)`) narrows candidates before anything is scored, so a
chunk the asker cannot read is never ranked, reranked or paid for. One predicate,
because two would drift (ADR-014). Retrieval runs in Django, never the gateway.
"""

from __future__ import annotations

import logging
from typing import AbstractSet, Optional

from pgvector.django import CosineDistance

from apps.ai.models.chunk import ChunkEmbedding
from apps.ai.models.embedding_space import EmbeddingSpace, EmbeddingSpaceState
from apps.ai.record_vectors import record_vectors
from apps.ai.providers.ports import EmbeddingProvider
from apps.ai.regions import normalized_regions
from apps.records.models import Record

from .ports import VECTOR, RetrievalResult, RetrievedChunk, Retriever
from .scan_depth import scan_depth
from .scope import chunk_set_scope
from apps.ai.grants.reads import research_records

logger = logging.getLogger(__name__)

# A few dozen records is roughly a thousand chunks, a cheap stage-2 search (ADR-013).
DEFAULT_RECORD_CANDIDATES = 40

# Wider than an answer needs: reranking only improves on what recall found.
DEFAULT_CHUNK_LIMIT = 20


class TwoStageRetriever(Retriever):
    def __init__(
        self,
        embedder: EmbeddingProvider,
        record_candidates: int = DEFAULT_RECORD_CANDIDATES,
        space: Optional[EmbeddingSpace] = None,
        record: Optional[Record] = None,
        records: Optional[AbstractSet[int]] = None,
        trial_variant: Optional[str] = None,
    ) -> None:
        """`record` or `records` narrow stage 1, intersected with `visible_to`, never
        instead of it; an empty set finds nothing. Constructor arguments so the
        `Retriever` port stays unchanged.
        """
        self._embedder = embedder
        self._record_candidates = record_candidates
        self._space = space
        self._record = record
        self._records = records
        # Evaluation only: read a trial chunk set instead.
        self._trial_variant = trial_variant

    def _active_space(self) -> Optional[EmbeddingSpace]:
        if self._space is not None:
            return self._space
        return EmbeddingSpace.objects.filter(state=EmbeddingSpaceState.ACTIVE).first()

    def retrieve(self, question: str, user, limit: int = DEFAULT_CHUNK_LIMIT):
        space = self._active_space()
        if space is None:
            # No active space: return nothing. Comparing vectors across spaces ranks plausibly
            # and wrong.
            return RetrievalResult(mode=VECTOR)

        # A query embedded by another model is the right width in the wrong space, so find
        # nothing. A provider naming no model is let by.
        pinned_model = self._embedder.model_id
        if pinned_model is not None and pinned_model != space.model_id:
            logger.error(
                "Query embedder is %r but the active embedding space %s is %r; "
                "retrieval refused rather than mix vector spaces.",
                pinned_model, space.pk, space.model_id,
            )
            return RetrievalResult(mode=VECTOR)

        query_vector = self._embedder.embed_query(question)

        # Both stages and their row reads share one scan depth.
        with scan_depth():
            visible_records = research_records(user)
            if self._record is not None:
                # Still through `visible_to`: the Record may no longer be readable.
                visible_records = visible_records.filter(pk=self._record.pk)
            if self._records is not None:
                visible_records = visible_records.filter(pk__in=self._records)
            visible_records = visible_records.values("pk")
            # Stage 1 reads the same space as stage 2.
            candidate_ids = list(
                record_vectors(space).filter(record__in=visible_records)
                .order_by(CosineDistance("embedding", query_vector))
                .values_list("record_id", flat=True)[: self._record_candidates]
            )
            if not candidate_ids:
                return RetrievalResult(
                    mode=VECTOR, embedding_space_id=space.pk, query_vector=query_vector
                )

            distance = CosineDistance("embedding", query_vector)
            rows = list(
                ChunkEmbedding.objects.filter(
                    chunk_set_scope("chunk__", self._trial_variant),
                    space=space,
                    # `record` is denormalized on the chunk, so no join through the chunk set.
                    chunk__record_id__in=candidate_ids,
                    chunk__deleted_at__isnull=True,
                )
                # `chunk_set.page_sizes` turns stored rectangles into drawable ones.
                .select_related("chunk", "chunk__record", "chunk__chunk_set")
                .annotate(distance=distance)
                .order_by("distance")[:limit]
            )

        return RetrievalResult(
            passages=tuple(
                RetrievedChunk(
                    chunk_id=row.chunk_id,
                    record_id=row.chunk.record_id,
                    record_title=row.chunk.record.title,
                    content=row.chunk.content,
                    embedded=row.chunk.text,
                    element_kinds=tuple(row.chunk.element_kinds or ()),
                    context_path=tuple(row.chunk.context_path or ()),
                    source_page=row.chunk.source_page,
                    # Cosine distance runs 0 to 2; flip it so larger is better.
                    score=1.0 - float(row.distance),
                    regions=normalized_regions(
                        row.chunk.bboxes, row.chunk.chunk_set.page_sizes
                    ),
                )
                for row in rows
            ),
            mode=VECTOR,
            embedding_space_id=space.pk,
            query_vector=query_vector,
        )
