"""Degrading to full-text search when the vendor is unreachable (ADR-008).

The degraded path uses the same `visible_to(user)` predicate as the healthy one,
so what a reader may see never depends on the vendor being up (ADR-014).
"""

from __future__ import annotations

import logging
from typing import AbstractSet, Callable, Optional

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db.models import F

from apps.ai.keyword_index import CONFIG
from apps.ai.models.chunk import DocumentChunk
from apps.ai.regions import normalized_regions
from apps.ai.resilience.circuit import CircuitOpen
from apps.ai.resilience.rate_limit import RateLimited
from apps.records.models import Record

from .ports import FULL_TEXT, RetrievalResult, RetrievedChunk, Retriever
from .scope import chunk_set_scope
from apps.ai.grants.reads import research_records

logger = logging.getLogger(__name__)


def is_vendor_unavailable(exc: BaseException) -> bool:
    """The failures nameable without importing an adapter: an open circuit or a spent
    rate limit. A composition root extends this for vendor errors.
    """
    return isinstance(exc, (CircuitOpen, RateLimited))


class FullTextRetriever(Retriever):
    """Chunk-level full-text search, visibility-filtered like the vector path.

    `rank > 0`, not the `@@` match: `@@` demands every query term, `ts_rank` scores a
    passage holding some. `record` narrows to one Record on the degraded path too.
    """

    def __init__(
        self,
        record: Optional[Record] = None,
        records: Optional[AbstractSet[int]] = None,
        trial_variant: Optional[str] = None,
    ) -> None:
        self._record = record
        # A set of Record ids, intersected with `visible_to`.
        self._records = records
        # Evaluation only: read a trial chunk set instead.
        self._trial_variant = trial_variant

    def retrieve(self, question: str, user, limit: int = 20):
        if not question.strip():
            return RetrievalResult(degraded=True, mode=FULL_TEXT)

        visible = research_records(user)
        if self._record is not None:
            visible = visible.filter(pk=self._record.pk)
        if self._records is not None:
            visible = visible.filter(pk__in=self._records)
        visible = visible.values("pk")
        query = SearchQuery(question, config=CONFIG)

        rows = (
            DocumentChunk.objects.filter(
                chunk_set_scope("", self._trial_variant),
                record__in=visible,
                deleted_at__isnull=True,
            )
            .annotate(rank=SearchRank(F("search_vector"), query))
            .filter(rank__gt=0)
            .select_related("record", "chunk_set")
            .order_by("-rank")[:limit]
        )

        return RetrievalResult(
            passages=tuple(
                RetrievedChunk(
                    chunk_id=row.pk,
                    record_id=row.record_id,
                    record_title=row.record.title,
                    content=row.content,
                    embedded=row.text,
                    element_kinds=tuple(row.element_kinds or ()),
                    context_path=tuple(row.context_path or ()),
                    source_page=row.source_page,
                    score=float(row.rank),
                    regions=normalized_regions(
                        row.bboxes, row.chunk_set.page_sizes
                    ),
                )
                for row in rows
            ),
            degraded=True,
            mode=FULL_TEXT,
        )


class DegradableRetriever(Retriever):
    """Tries the vector path; falls back to full text when the vendor is out.

    A bug of ours, an auth failure or an oversized prompt is not an outage and must
    surface. `degrade_on` is a predicate because one vendor exception can be either.
    """

    def __init__(
        self,
        primary: Retriever,
        fallback: Optional[Retriever] = None,
        degrade_on: Callable[[BaseException], bool] = is_vendor_unavailable,
    ) -> None:
        self._primary = primary
        self._fallback = fallback or FullTextRetriever()
        self._should_degrade = degrade_on

    def retrieve(self, question: str, user, limit: int = 20):
        try:
            results = self._primary.retrieve(question, user, limit=limit)
        except Exception as exc:
            if not self._should_degrade(exc):
                raise
            logger.warning(
                "retrieval degraded to full-text search: %s", exc, exc_info=False
            )
            return self._fallback.retrieve(question, user, limit=limit)

        return results
