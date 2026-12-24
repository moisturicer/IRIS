"""Building a pending Embedding Space beside the active one (ADR-049). It cannot
activate a space.

Isolation is by construction: a build writes only `(record, space)` and
`(chunk, space)` rows of the pending space and never touches `RecordEmbedding`,
so readers see no change.

The provider must name the space's model and width. Owed work is recomputed from
the database each call, so a crash or redelivery resumes. A session advisory lock
per `(space, record)` stops two workers paying twice; it needs a direct or
session-pooled connection. This is not exactly-once billing.

Every send goes through provider admission and the disclosure gate.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Optional, Sequence

from django.db import connection

from apps.ai import indexing
from apps.ai.admission.errors import AdmissionDenied
from apps.ai.admission.scope import charged_to
from apps.ai.indexing import (
    embed_active_chunk_set,
    embed_record_summary,
    pending_chunks,
    record_source_hash,
    summary_text,
)
from apps.ai.providers.ports import EmbeddingProvider

__all__ = [
    "BuildRefused",
    "BuildReport",
    "Readiness",
    "build_pending_space",
    "pinned_space",
    "record_lock_keys",
    "record_source_hash",
    "space_readiness",
    "stored_dimension_mismatches",
]

STOPPED_MAX_RECORDS = "max_records"
STOPPED_TOKEN_BUDGET = "token_budget"
# The space left the pending state while the build ran.
STOPPED_NOT_PENDING = "space_not_pending"
# Followed by the ledger's reason when it refused an attempt.
STOPPED_ADMISSION = "admission:"

# High half of the two-int advisory-lock key; only has to differ from other users of
# that form.
_LOCK_NAMESPACE = 752 << 20


class BuildRefused(Exception):
    """The target or provider is not one a build may write with."""


@dataclass
class BuildReport:
    """What one bounded build did, accumulated so it holds if the run stops half way."""

    space_id: int
    records_built: int = 0
    summaries_embedded: int = 0
    passages_embedded: int = 0
    records_already_built: int = 0
    estimated_tokens: int = 0
    refused: list = field(default_factory=list)
    failed: list = field(default_factory=list)
    busy: list = field(default_factory=list)
    #: Why the run ended early; empty when it walked every record.
    stopped: str = ""

    def as_dict(self) -> dict:
        return {
            "space_id": self.space_id,
            "records_built": self.records_built,
            "summaries_embedded": self.summaries_embedded,
            "passages_embedded": self.passages_embedded,
            "records_already_built": self.records_already_built,
            "estimated_tokens": self.estimated_tokens,
            "refused": list(self.refused),
            "failed": list(self.failed),
            "busy": list(self.busy),
            "stopped": self.stopped,
        }


def pinned_space(space_id: int, provider: EmbeddingProvider):
    """The pending space `provider` is allowed to fill, or `BuildRefused`, checked before
    any send.
    """
    from apps.ai.models import (
        VECTOR_COLUMN_DIMENSIONS,
        EmbeddingSpace,
        EmbeddingSpaceState,
        assert_embedding_space_consistent,
    )

    assert_embedding_space_consistent(VECTOR_COLUMN_DIMENSIONS, context="indexing")
    space = EmbeddingSpace.objects.filter(pk=space_id).first()
    if space is None:
        raise BuildRefused(f"No EmbeddingSpace with id {space_id}.")
    if space.state != EmbeddingSpaceState.PENDING:
        raise BuildRefused(
            f"Space {space.pk} is {space.state}. Only a pending space is built; "
            f"writing into the active one would mutate the live index in place, "
            f"and a retired one is read by nothing."
        )
    if space.dimensions != VECTOR_COLUMN_DIMENSIONS:
        raise BuildRefused(
            f"Space {space.pk} is {space.dimensions} dimensions but the vector "
            f"columns hold {VECTOR_COLUMN_DIMENSIONS}."
        )
    if space.metric != "cosine":
        raise BuildRefused(
            f"Space {space.pk} uses the {space.metric!r} metric; the vector "
            f"indexes are cosine."
        )
    if provider.model_id is None or provider.model_id != space.model_id:
        raise BuildRefused(
            f"The embedding provider names model {provider.model_id!r} but space "
            f"{space.pk} is pinned to {space.model_id!r}. A build refuses a "
            f"provider that cannot be shown to be the space's model."
        )
    if provider.dimensions != space.dimensions:
        raise BuildRefused(
            f"The embedding provider emits {provider.dimensions} dimensions but "
            f"space {space.pk} is {space.dimensions}."
        )
    return space


def record_lock_keys(space_id: int, record_id: int) -> tuple[int, int]:
    return _LOCK_NAMESPACE + space_id, record_id


@contextmanager
def _claim(space_id: int, record_id: int):
    keys = record_lock_keys(space_id, record_id)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s, %s)", keys)
        got = cursor.fetchone()[0]
    try:
        yield got
    finally:
        if got:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s, %s)", keys)


def _still_pending(space_id: int) -> bool:
    from apps.ai.models import EmbeddingSpace, EmbeddingSpaceState

    return EmbeddingSpace.objects.filter(
        pk=space_id, state=EmbeddingSpaceState.PENDING
    ).exists()


def _active_chunk_set(record_id: int):
    from apps.ai.models.chunk import ChunkSet

    return ChunkSet.objects.filter(record_id=record_id, is_active=True).first()


def _owed(record, space_id: int):
    """``(summary owed, pending chunks)`` for one record, from the database."""
    from apps.ai.models.embedding import RecordSpaceEmbedding

    stored = (
        RecordSpaceEmbedding.objects.filter(record_id=record.pk, space_id=space_id)
        .values_list("source_hash", flat=True)
        .first()
    )
    return stored != record_source_hash(record), pending_chunks(record.pk, space_id)


def _estimate(record, needs_summary: bool, chunks) -> int:
    from apps.ai.providers.batching import estimate_tokens

    tokens = sum(estimate_tokens(chunk.text) for chunk in chunks)
    return tokens + (estimate_tokens(summary_text(record)) if needs_summary else 0)


@charged_to("ingestion")
def build_pending_space(
    space_id: int,
    *,
    provider: Optional[EmbeddingProvider] = None,
    record_ids: Optional[Sequence[int]] = None,
    max_records: int = 0,
    token_budget: int = 0,
) -> BuildReport:
    """Embed what `space_id` still owes, up to the bounds, and report.

    `max_records` counts records attempted, not those another worker holds.
    `token_budget` is an upper-bound estimate that stops before the record exceeding
    it, but a slice always takes its first record. `0` means no bound. Records with no
    active chunks are left alone, as in promotion.
    """
    from apps.ai.backfill import records_to_consider

    if provider is None:
        from apps.ai.models import EmbeddingSpace

        model = EmbeddingSpace.objects.filter(pk=space_id).values_list(
            "model_id", flat=True
        ).first()
        if model is None:
            raise BuildRefused(f"No EmbeddingSpace with id {space_id}.")
        # The space's model, not the configured one: the live setting is what readers embed
        # queries with.
        provider = indexing.build_embedding_provider(model=model)
    space = pinned_space(space_id, provider)
    report = BuildReport(space_id=space.pk)
    attempted = 0

    for record in records_to_consider(record_ids).iterator():
        active_set = _active_chunk_set(record.pk)
        if active_set is None:
            continue
        needs_summary, chunks = _owed(record, space.pk)
        if not needs_summary and not chunks:
            report.records_already_built += 1
            continue

        if max_records and attempted >= max_records:
            report.stopped = STOPPED_MAX_RECORDS
            break
        estimate = _estimate(record, needs_summary, chunks)
        # Always take the first record, or one larger than the budget would stall every
        # later slice.
        if (token_budget and report.estimated_tokens
                and report.estimated_tokens + estimate > token_budget):
            report.stopped = STOPPED_TOKEN_BUDGET
            break

        # After a state change a write would mutate the live index.
        if not _still_pending(space.pk):
            report.stopped = STOPPED_NOT_PENDING
            break

        with _claim(space.pk, record.pk) as claimed:
            if not claimed:
                report.busy.append(record.pk)
                continue
            attempted += 1
            # Re-read under the lock: the previous holder may have finished the record.
            needs_summary, chunks = _owed(record, space.pk)
            if not needs_summary and not chunks:
                report.records_already_built += 1
                continue
            report.estimated_tokens += estimate
            try:
                if _build_record(record, space, provider, active_set, needs_summary,
                                 bool(chunks), report):
                    report.records_built += 1
            except AdmissionDenied as denied:
                report.stopped = STOPPED_ADMISSION + denied.reason
                break
            except Exception as error:  # noqa: BLE001 - reported, and the run goes on
                report.failed.append((record.pk, str(error)))
    return report


def _build_record(record, space, provider, active_set, needs_summary, needs_passages, report) -> bool:
    """Embed one record's owed summary and passages. True when nothing refused."""
    if needs_summary:
        outcome = embed_record_summary(record.pk, provider=provider, space_id=space.pk)
        if outcome.refused:
            report.refused.append((record.pk, outcome.reason))
            return False
        report.summaries_embedded += outcome.embedded
    if needs_passages:
        outcome = embed_active_chunk_set(
            record.pk,
            provider=provider,
            space_id=space.pk,
            chunk_set_id=active_set.pk,
            source_revision=active_set.source_revision,
        )
        if outcome.refused:
            report.refused.append((record.pk, outcome.reason))
            return False
        report.passages_embedded += outcome.embedded
    return True


@dataclass(frozen=True)
class Readiness:
    """Whether a space holds a complete, current, well-formed copy of the corpus.
    Read-only; `ready` promotes nothing.
    """

    space_id: int
    state: str
    records_total: int
    summaries_built: int
    summaries_missing: int
    summaries_stale: int
    summaries_unverified: int
    passages_total: int
    passages_embedded: int
    passages_missing: int
    #: Stored vectors whose width is not the space's, plus one if the space
    #: itself does not match the columns.
    dimension_mismatches: int
    shortfalls: tuple = ()

    @property
    def ready(self) -> bool:
        return not (
            self.summaries_missing
            or self.summaries_stale
            or self.summaries_unverified
            or self.passages_missing
            or self.dimension_mismatches
        )


def stored_dimension_mismatches(space) -> int:
    """Stored vectors whose width is not the space's, plus one if the space does not
    match the columns.
    """
    from apps.ai.models import VECTOR_COLUMN_DIMENSIONS

    mismatches = 0
    with connection.cursor() as cursor:
        for table in ("ai_chunkembedding", "ai_recordspaceembedding"):
            cursor.execute(
                f"SELECT count(*) FROM {table} WHERE space_id = %s AND vector_dims(embedding) <> %s",
                [space.pk, space.dimensions],
            )
            mismatches += cursor.fetchone()[0]
    if space.dimensions != VECTOR_COLUMN_DIMENSIONS:
        mismatches += 1
    return mismatches


def space_readiness(space_id: int) -> Readiness:
    from django.db.models import Q

    from apps.ai.models import EmbeddingSpace
    from apps.ai.models.chunk import ChunkEmbedding, DocumentChunk
    from apps.ai.models.embedding import RecordSpaceEmbedding
    from apps.ai.promotion import records_missing_vectors
    from apps.records.models import Record

    space = EmbeddingSpace.objects.get(pk=space_id)
    active = Q(chunk_set__is_active=True, deleted_at__isnull=True)
    corpus = Record.objects.filter(
        pk__in=DocumentChunk.objects.filter(active).values("record_id")
    ).order_by("pk")

    stored = dict(
        RecordSpaceEmbedding.objects.filter(space_id=space_id).values_list(
            "record_id", "source_hash"
        )
    )
    total = built = missing = stale = unverified = 0
    for record in corpus.iterator():
        total += 1
        if record.pk not in stored:
            missing += 1
        elif stored[record.pk] == "":
            unverified += 1
        elif stored[record.pk] != record_source_hash(record):
            stale += 1
        else:
            built += 1

    passages_total = DocumentChunk.objects.filter(active).count()
    passages_embedded = ChunkEmbedding.objects.filter(
        space_id=space_id, chunk__chunk_set__is_active=True, chunk__deleted_at__isnull=True
    ).count()

    mismatches = stored_dimension_mismatches(space)

    return Readiness(
        space_id=space.pk,
        state=space.state,
        records_total=total,
        summaries_built=built,
        summaries_missing=missing,
        summaries_stale=stale,
        summaries_unverified=unverified,
        passages_total=passages_total,
        passages_embedded=passages_embedded,
        passages_missing=passages_total - passages_embedded,
        dimension_mismatches=mismatches,
        shortfalls=tuple(records_missing_vectors(space_id)),
    )
