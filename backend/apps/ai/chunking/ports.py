"""The chunker port: synchronous and pure, since the document arrives extracted."""

from typing import Protocol, runtime_checkable

from .document import NormalizedDocument
from .values import ChunkSet, ChunkingOptions


class ChunkingError(Exception):
    """Base class for chunking failures."""


class UnknownChunkingStrategy(ChunkingError):
    """An unregistered strategy id. It raises rather than falling back to a default."""

    def __init__(self, strategy: str, known: list[str]):
        self.strategy = strategy
        self.known = known
        super().__init__(
            f"Unknown chunking strategy {strategy!r}. "
            f"Known strategies: {', '.join(known) if known else '(none registered)'}"
        )


class EvaluationOnlyStrategy(ChunkingError):
    """Raised when ingestion names a baseline kept for measurement (IR-1054)."""

    def __init__(self, strategy: str, allowed: list[str]):
        self.strategy = strategy
        super().__init__(
            f"Chunking strategy {strategy!r} is an evaluation baseline and cannot "
            f"index papers. Use one of: {', '.join(allowed)}"
        )


@runtime_checkable
class Chunker(Protocol):
    """Turns a normalized document into a ChunkSet.

    No I/O, clock or randomness: the same document and options give the same
    ChunkSet and hash across processes.
    """

    def chunk(
        self, document: NormalizedDocument, options: ChunkingOptions
    ) -> ChunkSet: ...
