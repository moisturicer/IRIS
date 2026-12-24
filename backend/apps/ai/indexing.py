"""Turning stored text into vectors (ADR-024): a record's summary (title and
abstract) and its active chunk set.

Both run in Django's process through `EmbeddingProvider`. Before anything is
spent: the active `EmbeddingSpace` matches the vector columns, the provider
matches the space, the disclosure gate permits the content to leave, and there
is something left to embed.

Retries, breakers and rate limits compose around the port, and Celery and logging
belong to `apps/ai/tasks.py`, so this is callable with no broker.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Optional, Sequence

from django.core.exceptions import ImproperlyConfigured

from apps.ai.admission.scope import charged_to
from apps.ai.policy.disclosure import Decision
from apps.ai.policy.outbound import Dependency, OutboundGuard, Withheld
from apps.ai.providers.batching import window_for_embedding
from apps.ai.providers.ports import EmbeddingProvider

class EmbeddingRefused(Exception):
    """The disclosure policy will not let this record's content be sent.

    Raised, not returned as a zero, so a backfill can count and name withheld records.
    """


@dataclass(frozen=True)
class EmbeddingOutcome:
    """What one embedding run did, and what it declined to do.

    On a re-run `embedded=0, skipped=47` is healthy; `embedded=0, skipped=0` means the
    record has no chunks.
    """

    record_id: int
    space_id: Optional[int]
    embedded: int = 0
    skipped: int = 0
    refused: bool = False
    reason: str = ""

    # Only part of the document was sent, so these vectors saw the changed passages,
    # not the whole document. They look identical to fully contextualized ones.
    partial_context: bool = False

    # How many windows the record's chunks were embedded as (more than one for a long paper).
    windows: int = 1

    @property
    def spent_a_vendor_call(self) -> bool:
        return self.embedded > 0

    def as_dict(self) -> dict:
        """The shape a Celery task returns. A result missing `refused` reads as success."""
        return {
            "record_id": self.record_id,
            "space_id": self.space_id,
            "embedded": self.embedded,
            "skipped": self.skipped,
            "refused": self.refused,
            "reason": self.reason,
            "partial_context": self.partial_context,
            "windows": self.windows,
        }


def build_embedding_provider(model: Optional[str] = None) -> EmbeddingProvider:
    """The adapter the indexing path uses.

    `model` is passed only by a pending-space build, so the live setting stays put.
    A function so nothing reads settings at import time.
    """
    from apps.ai.providers.voyage import VoyageEmbeddingProvider

    return VoyageEmbeddingProvider(model=model)


def _checked_space(provider: EmbeddingProvider, space_id: Optional[int] = None):
    """The `EmbeddingSpace` to write into, after every free check.

    The space must match the vector columns, and the provider must emit it: a wrong
    width is rejected by the column, but a wrong model is accepted and ranks badly.

    `space_id` names a pending space to fill before promotion. A retired one is refused.
    """
    from apps.ai.models import (
        VECTOR_COLUMN_DIMENSIONS,
        EmbeddingSpace,
        EmbeddingSpaceState,
        assert_embedding_space_consistent,
        get_active_embedding_space,
    )

    assert_embedding_space_consistent(VECTOR_COLUMN_DIMENSIONS, context="indexing")
    if space_id is None:
        space = get_active_embedding_space()
    else:
        space = EmbeddingSpace.objects.get(pk=space_id)
        if space.state == EmbeddingSpaceState.RETIRED:
            raise ImproperlyConfigured(
                f"EmbeddingSpace {space_id} is retired. Indexing into a space "
                f"no query path reads spends money for nothing."
            )
        if space.dimensions != VECTOR_COLUMN_DIMENSIONS:
            raise ImproperlyConfigured(
                f"EmbeddingSpace {space_id} is {space.dimensions} dimensions "
                f"but the vector columns hold {VECTOR_COLUMN_DIMENSIONS}."
            )
    if provider.dimensions != space.dimensions:
        raise ImproperlyConfigured(
            f"The embedding provider emits {provider.dimensions} dimensions "
            f"but space {space.pk} ({space.model_id!r}) is {space.dimensions}. "
            f"Refusing before the vendor call rather than after it."
        )
    # A worker still configured for the old model would write old vectors into a
    # promoted space. A provider naming no model (a fake) is let by.
    if provider.model_id is not None and provider.model_id != space.model_id:
        raise ImproperlyConfigured(
            f"The embedding provider is model {provider.model_id!r} but space "
            f"{space.pk} is {space.model_id!r}. Refusing before the vendor call: "
            f"its vectors do not belong in this space."
        )
    return space


def default_permits(record) -> Decision:
    """The real gate (ADR-015). An undetermined embargo counts as an embargo (ADR-052),
    so it fails closed.
    """
    from apps.ai.policy import decision_for_record

    return decision_for_record(record)


# Why an embed stopped at the send itself.
WITHHELD_BEFORE_SEND = "disclosure refused: a governing fact changed before sending"
PROVIDER_REFUSED = "disclosure refused: the embedding model has no known provider policy"


def _withheld(record_id, space, refused) -> "EmbeddingOutcome":
    reason = PROVIDER_REFUSED if refused.authorization.provider_refused else WITHHELD_BEFORE_SEND
    return EmbeddingOutcome(record_id=record_id, space_id=space.id, refused=True, reason=reason)


def _require_disclosure(record) -> None:
    """Enforce the gate for this record, or raise with the reason."""
    decision = default_permits(record)
    if not decision:
        raise EmbeddingRefused(decision.explain())


# Why a write stopped: its space was retired while it embedded.
SPACE_RETIRED = "The embedding space was retired while this was embedding; nothing was written."


def _hold_space(space) -> bool:
    """Share-lock `space`'s row until the transaction ends; True while it is writable.

    A promotion holds every space row `FOR UPDATE`, so a late write either commits
    before the final check or finds the space retired. Otherwise an old-space vector
    could land after the flip.
    """
    from django.db import connection

    from apps.ai.models import EmbeddingSpaceState

    with connection.cursor() as cursor:
        cursor.execute("SELECT state FROM ai_embeddingspace WHERE id = %s FOR SHARE", [space.pk])
        row = cursor.fetchone()
    return row is not None and row[0] != EmbeddingSpaceState.RETIRED


def summary_text(record) -> str:
    """The exact text a Record's summary vector is computed from."""
    return f"{record.title}. {record.abstract}"


def record_source_hash(record) -> str:
    """SHA-256 of `summary_text`. A stored vector with a different hash is stale."""
    return hashlib.sha256(summary_text(record).encode("utf-8")).hexdigest()


@charged_to("ingestion")
def embed_record_summary(
    record_id: int,
    *,
    provider: Optional[EmbeddingProvider] = None,
    skip_existing: bool = False,
    space_id: Optional[int] = None,
) -> EmbeddingOutcome:
    """Embed a record's title and abstract.

    With no `space_id`, writes `RecordEmbedding` (what readers use) and mirrors it
    into `RecordSpaceEmbedding`. With one, fills that space only and never touches
    the legacy row.

    `skip_existing` is for backfills. It keys on the model id only, so an edited title
    or abstract is not re-embedded by a backfill; the task path does that.
    """
    from django.db import transaction

    from apps.ai.models import RecordEmbedding
    from apps.ai.models.embedding import RecordSpaceEmbedding
    from apps.records.models import Record

    record = Record.objects.get(pk=record_id)
    provider = provider or build_embedding_provider()
    space = _checked_space(provider, space_id)

    if space_id is None and skip_existing and RecordEmbedding.objects.filter(
        record_id=record_id, model_name=space.model_id
    ).exists():
        return EmbeddingOutcome(record_id=record_id, space_id=space.id, skipped=1)

    try:
        _require_disclosure(record)
    except EmbeddingRefused as exc:
        return EmbeddingOutcome(
            record_id=record_id, space_id=space.id, refused=True, reason=str(exc)
        )

    text = summary_text(record)
    sent = Dependency.abstract(record.pk, record.title, record.abstract)
    try:
        with OutboundGuard(principal=None, permits=default_permits).fence(lambda: {sent}):
            vector = provider.embed_documents([text])[0]
    except Withheld as refused:
        return _withheld(record_id, space, refused)
    with transaction.atomic():
        if not _hold_space(space):
            return EmbeddingOutcome(
                record_id=record_id, space_id=space.id, refused=True, reason=SPACE_RETIRED)
        if space_id is None:
            RecordEmbedding.objects.update_or_create(
                record=record,
                defaults={"embedding": vector, "model_name": space.model_id},
            )
        RecordSpaceEmbedding.objects.update_or_create(
            record=record,
            space=space,
            defaults={"embedding": vector, "source_hash": record_source_hash(record)},
        )
    return EmbeddingOutcome(record_id=record_id, space_id=space.id, embedded=1)


def active_chunks(record_id: int):
    """A record's retrievable chunks: the active set, tombstones excluded, in reading
    order so a contextualized embedding sees them as a document.

    The one definition: copies of this predicate could leave a chunk counted as owed
    and never finished, at a cost per chunk.
    """
    from apps.ai.models.chunk import DocumentChunk

    return DocumentChunk.objects.filter(
        record_id=record_id,
        chunk_set__is_active=True,
        deleted_at__isnull=True,
    ).order_by("sequence")


def pending_chunks(record_id: int, space_id: int, *, force: bool = False) -> list:
    """The active chunks that have no vector in `space_id` yet.

    Unchanged text keeps its vector through a re-chunk
    (`DjangoChunkRepository._carry_vectors_over`).
    """
    chunks = active_chunks(record_id)
    if not force:
        chunks = chunks.exclude(embeddings__space_id=space_id)
    return list(chunks)


@charged_to("ingestion")
def embed_active_chunk_set(
    record_id: int,
    *,
    provider: Optional[EmbeddingProvider] = None,
    force: bool = False,
    space_id: Optional[int] = None,
    chunk_set_id=None,
    source_revision=None,
) -> EmbeddingOutcome:
    """Embed the chunks of `record_id`'s active chunk set that lack a vector.

    Chunks go as one document when they fit the model's window, so each is embedded
    with its siblings in view; a longer paper goes as consecutive windows.

    When only some chunks are pending, only those are sent and their context is
    partial. `force=True` re-sends everything, at full cost.
    """
    from apps.ai.models.chunk import ChunkEmbedding, ChunkSet
    from apps.records.models import Record

    provider = provider or build_embedding_provider()
    space = _checked_space(provider, space_id)

    chunks = pending_chunks(record_id, space.id, force=force)
    if chunk_set_id is not None and (
        any(chunk.chunk_set_id != chunk_set_id for chunk in chunks)
        or not ChunkSet.objects.filter(pk=chunk_set_id, record_id=record_id,
                                       is_active=True, source_revision=source_revision).exists()
    ):
        return EmbeddingOutcome(record_id=record_id, space_id=space.id,
                                refused=True, reason="The manuscript source has changed.")
    total = active_chunks(record_id).count()
    if not chunks:
        # Nothing to pay for, so no gate check or record load.
        return EmbeddingOutcome(record_id=record_id, space_id=space.id, skipped=total)

    try:
        _require_disclosure(Record.objects.get(pk=record_id))
    except EmbeddingRefused as exc:
        return EmbeddingOutcome(
            record_id=record_id, space_id=space.id, refused=True, reason=str(exc)
        )

    # voyage-context-4 rejects a document over its window instead of truncating.
    windows = embedding_windows(chunks)
    versions = {
        Dependency.passage(record_id, version)
        for version in ChunkSet.objects.filter(
            pk__in={chunk.chunk_set_id for chunk in chunks}
        ).values_list("content_hash", flat=True)
    }
    try:
        # Rechecked per window and per retry: a refusal mid-paper sends no more.
        with OutboundGuard(principal=None, permits=default_permits).fence(lambda: versions):
            vectors = [
                vector
                for group in provider.embed_document_chunks(windows)
                for vector in group
            ]
    except Withheld as refused:
        return _withheld(record_id, space, refused)
    if len(vectors) != len(chunks):
        raise ValueError(
            f"The provider returned {len(vectors)} vectors for {len(chunks)} "
            f"chunks of record {record_id}. Vectors are matched positionally."
        )

    from django.db import transaction
    with transaction.atomic():
        Record.objects.select_for_update().get(pk=record_id)
        if not _hold_space(space):
            return EmbeddingOutcome(
                record_id=record_id, space_id=space.id, refused=True, reason=SPACE_RETIRED)
        if chunk_set_id is not None and not ChunkSet.objects.filter(
            pk=chunk_set_id, record_id=record_id, is_active=True, source_revision=source_revision,
        ).exists():
            return EmbeddingOutcome(record_id=record_id, space_id=space.id,
                                    refused=True, reason="The manuscript source has changed.")
        ChunkEmbedding.objects.bulk_create(
            (
                ChunkEmbedding(chunk=chunk, space=space, embedding=vector)
                for chunk, vector in zip(chunks, vectors)
            ),
            # A second worker may already have written this same vector.
            ignore_conflicts=True,
        )
    return EmbeddingOutcome(
        record_id=record_id,
        space_id=space.id,
        embedded=len(chunks),
        skipped=max(total - len(chunks), 0),
        partial_context=len(chunks) < total,
        windows=len(windows),
    )


def estimate_pending_tokens(record_id: int, space_id: int) -> int:
    """A conservative token estimate (an upper bound) for embedding this record."""
    from apps.ai.providers.batching import estimate_tokens

    return sum(
        estimate_tokens(chunk.text) for chunk in pending_chunks(record_id, space_id)
    )


def chunk_texts(chunks: Sequence) -> list[str]:
    """What is sent to the vendor: `text`, never `content`, so a vector cannot drift
    from the passage it indexes.
    """
    return [chunk.text for chunk in chunks]


def windows_mode() -> str:
    """How production cuts a long paper into embedding windows."""
    from django.conf import settings

    return "section" if settings.AI_SECTION_ALIGNED_WINDOWS else "count"


def embedding_windows(chunks: Sequence, mode: Optional[str] = None) -> list[list[str]]:
    """``chunks``' texts cut into embedding windows, by count or at section breaks."""
    texts = chunk_texts(chunks)
    if (mode or windows_mode()) == "section":
        return window_for_embedding(texts, section_keys=[c.section_key for c in chunks])
    return window_for_embedding(texts)
