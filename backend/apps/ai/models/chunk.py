"""Chunk persistence: the chunk set, the chunk and its vectors, mirroring
`apps.ai.chunking`. Schema only; `apps.ai.repositories` translates.
"""

from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.db import models
from pgvector.django import HnswIndex, VectorField

from .embedding_space import VECTOR_COLUMN_DIMENSIONS


class ChunkSet(models.Model):
    """One chunking of one record's extraction, written and replaced whole. A database
    constraint keeps one active per record.
    """

    record = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, related_name="chunk_sets"
    )
    extraction_hash = models.CharField(max_length=64)
    source_revision = models.UUIDField(null=True, blank=True, editable=False)
    strategy_id = models.CharField(max_length=100)
    options = models.JSONField()
    content_hash = models.CharField(max_length=64)
    page_sizes = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=False)
    # Set only on an evaluation trial set: never active, never read by a reader path.
    trial_variant = models.CharField(max_length=100, null=True, blank=True, default=None)
    trial_spec = models.CharField(max_length=300, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["record"],
                condition=models.Q(is_active=True),
                name="one_active_chunk_set_per_record",
            ),
            models.CheckConstraint(
                condition=models.Q(is_active=False) | models.Q(trial_variant__isnull=True),
                name="trial_chunk_set_is_never_active",
            ),
            models.UniqueConstraint(
                fields=["record", "trial_variant"],
                condition=models.Q(trial_variant__isnull=False),
                name="one_trial_chunk_set_per_record_and_variant",
            ),
        ]

    def __str__(self) -> str:
        return f"ChunkSet(record={self.record_id}, strategy={self.strategy_id!r}, active={self.is_active})"


class DocumentChunk(models.Model):
    """One retrievable unit of a document.

    `text` is what the vector was computed from and never changes; `content` is what a
    citation shows. `record` and `max_sequence` are denormalized, safe because a chunk
    set is immutable.
    """

    chunk_set = models.ForeignKey(ChunkSet, on_delete=models.CASCADE, related_name="chunks")
    record = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, related_name="document_chunks"
    )
    sequence = models.PositiveIntegerField()
    max_sequence = models.PositiveIntegerField()
    text = models.TextField()
    content = models.TextField()
    context_path = ArrayField(models.CharField(max_length=500), default=list, blank=True)
    text_hash = models.CharField(max_length=64, db_index=True)
    token_count = models.PositiveIntegerField()
    source_page = models.PositiveIntegerField(null=True, blank=True)
    element_kinds = ArrayField(models.CharField(max_length=30), default=list, blank=True)
    bboxes = models.JSONField(default=list, blank=True)
    # Full heading path of the chunk's section; null until set.
    section_key = models.JSONField(null=True, blank=True, default=None)
    created_at = models.DateTimeField(auto_now_add=True)
    # Set when a re-chunk finds this text nowhere in the document. A chunk whose text
    # carried over stays null. A tombstone keeps the vector for the next re-chunk.
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    # What the keyword index reads instead of `content`, where a formula was transcribed.
    keyword_text = models.TextField(null=True, blank=True, default=None)
    # Written by a database trigger over `keyword_text`, else `content`; never by this
    # model (ADR-033). See `apps.ai.keyword_index`.
    search_vector = SearchVectorField(null=True, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["chunk_set", "sequence"], name="unique_sequence_per_chunk_set"
            ),
        ]
        indexes = [
            models.Index(fields=["record", "sequence"], name="ai_chunk_record_seq_idx"),
            GinIndex(fields=["search_vector"], name="ai_chunk_search_gin_idx"),
        ]

    def __str__(self) -> str:
        return f"DocumentChunk(chunk_set={self.chunk_set_id}, sequence={self.sequence})"


class ChunkEmbedding(models.Model):
    """A chunk's vector under one embedding space, keyed by both: re-chunking or a model
    change each invalidate it.
    """

    chunk = models.ForeignKey(DocumentChunk, on_delete=models.CASCADE, related_name="embeddings")
    space = models.ForeignKey(
        "ai.EmbeddingSpace", on_delete=models.CASCADE, related_name="chunk_embeddings"
    )
    embedding = VectorField(dimensions=VECTOR_COLUMN_DIMENSIONS)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["chunk", "space"], name="unique_chunk_embedding_per_space"
            ),
        ]
        indexes = [
            HnswIndex(
                name="chunk_embedding_hnsw_idx",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
        ]

    def __str__(self) -> str:
        return f"ChunkEmbedding(chunk={self.chunk_id}, space={self.space_id})"
