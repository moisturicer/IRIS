"""The chunk, the chunk set and their options, all frozen."""

from dataclasses import dataclass, field
from typing import Mapping

from .document import BoundingBox

# A literal, because importing strategies.structural here would be circular.
DEFAULT_STRATEGY = "structural-markdown-v1"

# ADR-067 decision 14: the packer aims for the target; nothing may exceed the
# safety ceiling.
DEFAULT_TARGET_TOKENS = 700
DEFAULT_MAX_TOKENS = 2000


@dataclass(frozen=True)
class Chunk:
    """One retrievable unit of a document.

    ``text`` is exactly what was embedded and must never change; ``content`` is
    what a citation shows. Neither is derived from the other at read time.
    """

    text: str
    content: str
    context_path: tuple[str, ...]
    sequence: int
    token_count: int
    source_page: int | None = None
    element_kinds: frozenset[str] = field(default_factory=frozenset)
    bboxes: tuple[BoundingBox, ...] = ()
    # Full heading path of the chunk's section. Not hashed (IR-1050).
    section_key: tuple[str, ...] = ()
    # What the keyword index reads instead of ``content``; ``None`` reads it (IR-1102).
    keyword_text: str | None = None


@dataclass(frozen=True)
class ChunkingOptions:
    """The strategy's parameters, in ``voyage-context-4`` tokens.

    Packing aims for ``target_tokens``; ``max_tokens`` is the ceiling no chunk,
    trail included, may pass (ADR-067 decision 14). An unset target is 700 or
    the ceiling, whichever is smaller.
    """

    strategy: str = DEFAULT_STRATEGY
    max_tokens: int = DEFAULT_MAX_TOKENS
    target_tokens: int | None = None
    min_tokens: int | None = None
    context_path_max_tokens: int = 64
    merge_short_siblings: bool = True
    exclude_sections: tuple[str, ...] = ()
    # Transcribed formulas in the embedded and keyword text (IR-1102).
    index_formulas: bool = False
    # Figures as passages of their own, out of the text flow (IR-1054).
    figure_passages: bool = False
    # Below this many tokens a passage merges with the next section under the
    # same parent heading; 0 is off (IR-1147).
    sibling_merge_floor: int = 0

    def __post_init__(self) -> None:
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be at least 1")
        if self.target_tokens is not None:
            if self.target_tokens < 1:
                raise ValueError("target_tokens must be at least 1")
            if self.target_tokens > self.max_tokens:
                raise ValueError("target_tokens must not exceed max_tokens")
        if self.min_tokens is not None:
            if self.min_tokens < 0:
                raise ValueError("min_tokens must not be negative")
            if self.min_tokens > self.effective_target_tokens:
                raise ValueError("min_tokens must not exceed the target size")
        if self.sibling_merge_floor < 0:
            raise ValueError("sibling_merge_floor must not be negative")

    @property
    def effective_target_tokens(self) -> int:
        if self.target_tokens is not None:
            return self.target_tokens
        return min(DEFAULT_TARGET_TOKENS, self.max_tokens)

    @property
    def effective_sibling_merge_floor(self) -> int:
        """The merge floor, capped at the target so a small target still chunks."""
        return min(self.sibling_merge_floor, self.effective_target_tokens)

    @property
    def effective_min_tokens(self) -> int:
        """The floor below which a chunk merges with its next sibling.

        Derived from the target, since a fixed default could exceed a small window.
        """
        if self.min_tokens is not None:
            return self.min_tokens
        # 88 real tokens is the old 64-word cap (IR-287).
        return max(1, min(88, self.effective_target_tokens // 8))


@dataclass(frozen=True)
class ChunkSet:
    """One chunking of one document, so it can be hashed and replaced atomically."""

    chunks: tuple[Chunk, ...]
    strategy_id: str
    options: ChunkingOptions
    content_hash: str
    page_sizes: Mapping[int, tuple[float, float]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.chunks, tuple):
            object.__setattr__(self, "chunks", tuple(self.chunks))

    def __len__(self) -> int:
        return len(self.chunks)
