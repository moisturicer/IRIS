"""`ChunkRepository`: in-memory and Django implementations of one contract, run by
`apps/ai/tests/test_chunk_repository_contract.py`.

The only place the pure `apps.ai.chunking` values meet Django; the re-chunk diff
itself lives in `chunking.diff`.
"""

from dataclasses import dataclass
from typing import Any, Optional, Protocol

from django.db import transaction
from django.utils import timezone

from apps.ai.chunking import (
    Chunk,
    ChunkingOptions,
    ChunkSet,
    chunk_text_hash,
    diff_chunk_sets,
)
from apps.ai.chunking.document import BoundingBox


@dataclass(frozen=True)
class PersistedChunkSet:
    """A chunk set plus the identifiers a repository owns."""

    id: object  # an int for DjangoChunkRepository; opaque otherwise
    record_id: int
    extraction_hash: str
    chunk_set: ChunkSet

    @property
    def chunk_count(self) -> int:
        return len(self.chunk_set.chunks)


@dataclass(frozen=True)
class RechunkOutcome:
    """What a re-chunk did, and what it left to pay for.

    Embed `to_embed`, not `chunk_set`: `reused` chunks carry their vectors across.
    The counts are a text diff, so a reused chunk of a never-embedded set still has no
    vector; the embedding stage catches that.
    """

    chunk_set: PersistedChunkSet
    unchanged: bool
    to_embed: tuple[Chunk, ...]
    reused: int
    soft_deleted: int

    @property
    def to_embed_count(self) -> int:
        return len(self.to_embed)


class ChunkRepository(Protocol):
    """A chunk set is written, read and swapped whole, never chunk by chunk."""

    def rechunk(
        self, *, record_id: int, extraction_hash: str, chunk_set: ChunkSet
    ) -> RechunkOutcome:
        """Make `chunk_set` the active chunk set for `record_id`.

        No writes if the content hash matches. Otherwise the swap is one transaction, so
        a concurrent reader sees exactly one active set.
        """

    def save(
        self, *, record_id: int, extraction_hash: str, chunk_set: ChunkSet
    ) -> PersistedChunkSet:
        """`rechunk` without the cost report."""

    def get_active(self, record_id: int) -> Optional[PersistedChunkSet]:
        """The active chunk set for ``record_id``, or ``None`` if there is
        no chunk set for that record."""


def _unchanged_outcome(previous: PersistedChunkSet) -> RechunkOutcome:
    """The outcome of a re-chunk that turned out to be a re-run; both repositories share it."""
    return RechunkOutcome(
        chunk_set=previous,
        unchanged=True,
        to_embed=(),
        reused=len(previous.chunk_set.chunks),
        soft_deleted=0,
    )


def _serialize_options(options: ChunkingOptions) -> dict:
    return {
        "strategy": options.strategy,
        "max_tokens": options.max_tokens,
        "target_tokens": options.target_tokens,
        "min_tokens": options.min_tokens,
        "context_path_max_tokens": options.context_path_max_tokens,
        "merge_short_siblings": options.merge_short_siblings,
        "exclude_sections": list(options.exclude_sections),
        "index_formulas": options.index_formulas,
        "figure_passages": options.figure_passages,
        "sibling_merge_floor": options.sibling_merge_floor,
    }


def _deserialize_options(data: dict) -> ChunkingOptions:
    return ChunkingOptions(
        strategy=data["strategy"],
        max_tokens=data["max_tokens"],
        # Rows written before the target/ceiling split hold one number, the packing size.
        target_tokens=data["target_tokens"] if "target_tokens" in data else data["max_tokens"],
        min_tokens=data.get("min_tokens"),
        context_path_max_tokens=data.get("context_path_max_tokens", 64),
        merge_short_siblings=data.get("merge_short_siblings", True),
        exclude_sections=tuple(data.get("exclude_sections", ())),
        index_formulas=data.get("index_formulas", False),
        figure_passages=data.get("figure_passages", False),
        sibling_merge_floor=data.get("sibling_merge_floor", 0),
    )


def serialize_regions(bboxes: tuple[BoundingBox, ...]) -> list[dict[str, Any]]:
    """Regions as stored JSON.

    A degenerate rect is kept, flagged, because it still says which page the passage
    came from; the overlay skips drawing it.
    """
    rows: list[dict[str, Any]] = []
    for b in bboxes:
        row = {
            "page": b.page,
            "left": b.left,
            "top": b.top,
            "right": b.right,
            "bottom": b.bottom,
        }
        if b.is_degenerate:
            row["degenerate"] = True
        rows.append(row)
    return rows


def deserialize_regions(rows: list[dict[str, Any]]) -> tuple[BoundingBox, ...]:
    """The inverse. `degenerate` is derived from the rect, so it is not read back."""
    return tuple(
        BoundingBox(
            page=row["page"],
            left=row["left"],
            top=row["top"],
            right=row["right"],
            bottom=row["bottom"],
        )
        for row in rows
    )


def chunk_rows(db_chunk_set, record_id: int, chunk_set: ChunkSet) -> list:
    """Unsaved ``DocumentChunk`` rows for ``chunk_set``, one per chunk."""
    from apps.ai.models.chunk import DocumentChunk as DocumentChunkModel

    max_sequence = len(chunk_set.chunks) - 1 if chunk_set.chunks else 0
    return [
        DocumentChunkModel(
            chunk_set=db_chunk_set,
            record_id=record_id,
            sequence=chunk.sequence,
            max_sequence=max_sequence,
            text=chunk.text,
            content=chunk.content,
            keyword_text=chunk.keyword_text,
            context_path=list(chunk.context_path),
            text_hash=chunk_text_hash(chunk),
            token_count=chunk.token_count,
            source_page=chunk.source_page,
            element_kinds=sorted(chunk.element_kinds),
            bboxes=serialize_regions(chunk.bboxes),
            section_key=list(chunk.section_key),
        )
        for chunk in chunk_set.chunks
    ]


def _serialize_page_sizes(page_sizes) -> dict:
    # JSON object keys are strings.
    return {str(page): list(size) for page, size in page_sizes.items()}


def _deserialize_page_sizes(data: dict) -> dict:
    return {int(page): tuple(size) for page, size in data.items()}


class InMemoryChunkRepository:
    """The Django swap semantics over a dict, superseded sets kept. Holds no vectors."""

    def __init__(self) -> None:
        self._by_record: dict[int, PersistedChunkSet] = {}
        self._next_id = 1

    def rechunk(
        self, *, record_id: int, extraction_hash: str, chunk_set: ChunkSet
    ) -> RechunkOutcome:
        previous = self._by_record.get(record_id)
        diff = diff_chunk_sets(
            previous=previous.chunk_set if previous else None, incoming=chunk_set
        )
        if diff.unchanged:
            return _unchanged_outcome(previous)

        persisted = PersistedChunkSet(
            id=self._next_id,
            record_id=record_id,
            extraction_hash=extraction_hash,
            chunk_set=chunk_set,
        )
        self._next_id += 1
        self._by_record[record_id] = persisted
        return RechunkOutcome(
            chunk_set=persisted,
            unchanged=False,
            to_embed=diff.to_embed,
            reused=len(diff.reused),
            soft_deleted=len(diff.removed_hashes),
        )

    def save(
        self, *, record_id: int, extraction_hash: str, chunk_set: ChunkSet
    ) -> PersistedChunkSet:
        return self.rechunk(
            record_id=record_id, extraction_hash=extraction_hash, chunk_set=chunk_set
        ).chunk_set

    def get_active(self, record_id: int) -> Optional[PersistedChunkSet]:
        return self._by_record.get(record_id)


class DjangoChunkRepository:
    """The production implementation: an atomic swap, not a replace.

    Deactivate before insert: `one_active_chunk_set_per_record` is checked per
    statement. The superseded set is kept so unchanged text keeps its vectors;
    chunks whose text left are tombstoned with `deleted_at`.
    """

    def rechunk(
        self, *, record_id: int, extraction_hash: str, chunk_set: ChunkSet
    ) -> RechunkOutcome:
        from apps.ai.models.chunk import ChunkEmbedding
        from apps.ai.models.chunk import ChunkSet as ChunkSetModel
        from apps.ai.models.chunk import DocumentChunk as DocumentChunkModel
        from apps.records.models import Record

        # Read outside the transaction: the no-op path must neither write nor lock, or a
        # backfill re-run would serialise on rows it never touches.
        previous_row, previous = self._load_active(record_id)
        if self._diff_against(previous, chunk_set).unchanged:
            self._fill_section_keys(previous_row, chunk_set)
            return _unchanged_outcome(previous)

        with transaction.atomic():
            # Two workers would otherwise both insert an active row. Lock the record row, as a
            # first chunking has no chunk set row to lock.
            Record.objects.select_for_update().filter(pk=record_id).first()

            # Re-read under the lock: another swap may have committed meanwhile.
            previous_row, previous = self._load_active(record_id)
            diff = self._diff_against(previous, chunk_set)
            if diff.unchanged:
                return _unchanged_outcome(previous)

            if previous_row is not None:
                ChunkSetModel.objects.filter(pk=previous_row.pk).update(is_active=False)

            db_chunk_set = ChunkSetModel.objects.create(
                record_id=record_id,
                extraction_hash=extraction_hash,
                strategy_id=chunk_set.strategy_id,
                options=_serialize_options(chunk_set.options),
                content_hash=chunk_set.content_hash,
                page_sizes=_serialize_page_sizes(chunk_set.page_sizes),
                is_active=True,
            )

            rows = DocumentChunkModel.objects.bulk_create(
                chunk_rows(db_chunk_set, record_id, chunk_set)
            )

            self._carry_vectors_over(
                previous_row=previous_row, new_rows=rows, embedding_model=ChunkEmbedding
            )
            soft_deleted = self._tombstone_removed(
                previous_row=previous_row,
                removed_hashes=diff.removed_hashes,
                chunk_model=DocumentChunkModel,
            )

        persisted = PersistedChunkSet(
            id=db_chunk_set.id,
            record_id=record_id,
            extraction_hash=extraction_hash,
            chunk_set=chunk_set,
        )
        return RechunkOutcome(
            chunk_set=persisted,
            unchanged=False,
            to_embed=diff.to_embed,
            reused=len(diff.reused),
            soft_deleted=soft_deleted,
        )

    def save(
        self, *, record_id: int, extraction_hash: str, chunk_set: ChunkSet
    ) -> PersistedChunkSet:
        return self.rechunk(
            record_id=record_id, extraction_hash=extraction_hash, chunk_set=chunk_set
        ).chunk_set

    def get_active(self, record_id: int) -> Optional[PersistedChunkSet]:
        from apps.ai.models.chunk import ChunkSet as ChunkSetModel

        db_chunk_set = ChunkSetModel.objects.filter(
            record_id=record_id, is_active=True
        ).first()
        if db_chunk_set is None:
            return None
        return self._to_value(db_chunk_set)

    @classmethod
    def _load_active(cls, record_id: int):
        """The active chunk set row and its value, or ``(None, None)``."""
        from apps.ai.models.chunk import ChunkSet as ChunkSetModel

        row = ChunkSetModel.objects.filter(record_id=record_id, is_active=True).first()
        return row, (cls._to_value(row) if row else None)

    @staticmethod
    def _diff_against(previous: Optional[PersistedChunkSet], incoming: ChunkSet):
        return diff_chunk_sets(
            previous=previous.chunk_set if previous else None, incoming=incoming
        )

    @staticmethod
    def _to_value(db_chunk_set) -> PersistedChunkSet:
        from apps.ai.models.chunk import DocumentChunk as DocumentChunkModel

        rows = DocumentChunkModel.objects.filter(
            chunk_set=db_chunk_set, deleted_at__isnull=True
        ).order_by("sequence")
        chunks = tuple(
            Chunk(
                text=row.text,
                content=row.content,
                keyword_text=row.keyword_text,
                context_path=tuple(row.context_path),
                sequence=row.sequence,
                token_count=row.token_count,
                source_page=row.source_page,
                element_kinds=frozenset(row.element_kinds),
                bboxes=deserialize_regions(row.bboxes),
                section_key=tuple(row.section_key or ()),
            )
            for row in rows
        )
        chunk_set = ChunkSet(
            chunks=chunks,
            strategy_id=db_chunk_set.strategy_id,
            options=_deserialize_options(db_chunk_set.options),
            content_hash=db_chunk_set.content_hash,
            page_sizes=_deserialize_page_sizes(db_chunk_set.page_sizes),
        )
        return PersistedChunkSet(
            id=db_chunk_set.id,
            record_id=db_chunk_set.record_id,
            extraction_hash=db_chunk_set.extraction_hash,
            chunk_set=chunk_set,
        )

    @staticmethod
    def _carry_vectors_over(*, previous_row, new_rows, embedding_model) -> int:
        """Copy every vector whose text survived into the new chunk set.

        Copied, not repointed, so the superseded set stays complete. Returns the number of
        chunks given a vector, not the number of vectors.
        """
        if previous_row is None:
            return 0

        old_vectors: dict[str, dict[int, list]] = {}
        for text_hash, space_id, vector in embedding_model.objects.filter(
            chunk__chunk_set=previous_row
        ).values_list("chunk__text_hash", "space_id", "embedding"):
            old_vectors.setdefault(text_hash, {}).setdefault(space_id, vector)

        carried_rows = []
        carried_chunks = 0
        for row in new_rows:
            by_space = old_vectors.get(row.text_hash)
            if not by_space:
                continue
            carried_chunks += 1
            carried_rows.extend(
                embedding_model(chunk=row, space_id=space_id, embedding=vector)
                for space_id, vector in by_space.items()
            )

        if carried_rows:
            embedding_model.objects.bulk_create(carried_rows)
        return carried_chunks

    @staticmethod
    def _fill_section_keys(previous_row, chunk_set: ChunkSet) -> None:
        """Refresh stored section keys on an unchanged re-chunk: the key is not hashed, so
        nothing else would rewrite it.
        """
        from apps.ai.models.chunk import DocumentChunk as DocumentChunkModel

        keys = {chunk.sequence: list(chunk.section_key) for chunk in chunk_set.chunks}
        stale = [
            row
            for row in DocumentChunkModel.objects.filter(
                chunk_set=previous_row, deleted_at__isnull=True
            ).only("pk", "sequence", "section_key")
            if row.section_key != keys.get(row.sequence, [])
        ]
        for row in stale:
            row.section_key = keys.get(row.sequence, [])
        if stale:
            DocumentChunkModel.objects.bulk_update(stale, ["section_key"])

    @staticmethod
    def _tombstone_removed(*, previous_row, removed_hashes, chunk_model) -> int:
        """Soft-delete superseded chunks whose text left the document, so `deleted_at` means
        gone and not merely superseded.
        """
        if previous_row is None or not removed_hashes:
            return 0
        return chunk_model.objects.filter(
            chunk_set=previous_row,
            text_hash__in=list(removed_hashes),
            deleted_at__isnull=True,
        ).update(deleted_at=timezone.now())
