"""Chunk-level RAG: the chunker domain.

The chunk, not the record, is the unit of retrieval (ADR-013). The package is
pure: no Django, database, network, clock, randomness or vendor SDK. The one
exception is ``tokens``, which loads the vendored vocabulary from disk once.
"""

from .diff import ChunkSetDiff, diff_chunk_sets
from .document import (
    CAPTION,
    HEADING,
    LIST_ITEM,
    PAGE_FOOTER,
    PAGE_HEADER,
    PARAGRAPH,
    TABLE_HEADER,
    TABLE_ROW,
    BoundingBox,
    DocumentElement,
    NormalizedDocument,
)
from .hashing import chunk_text_hash, chunkset_hash
from .normalizer import normalize
from .ports import Chunker, ChunkingError, UnknownChunkingStrategy
from .registry import build_chunker, register_chunker, registered_strategies
from .tokens import count_tokens
from .values import DEFAULT_STRATEGY, Chunk, ChunkingOptions, ChunkSet

from . import strategies  # noqa: E402,F401  (import for side effect)

__all__ = [
    "NormalizedDocument",
    "DocumentElement",
    "BoundingBox",
    "ChunkSetDiff",
    "diff_chunk_sets",
    "HEADING",
    "PARAGRAPH",
    "TABLE_ROW",
    "TABLE_HEADER",
    "LIST_ITEM",
    "CAPTION",
    "PAGE_HEADER",
    "PAGE_FOOTER",
    "Chunk",
    "ChunkSet",
    "ChunkingOptions",
    "DEFAULT_STRATEGY",
    "Chunker",
    "ChunkingError",
    "UnknownChunkingStrategy",
    "build_chunker",
    "register_chunker",
    "registered_strategies",
    "chunkset_hash",
    "chunk_text_hash",
    "count_tokens",
    "normalize",
]
