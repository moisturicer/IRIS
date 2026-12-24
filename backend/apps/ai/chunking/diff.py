"""Which chunks of a re-chunk are new, so only those are re-embedded.

A chunk's vector is computed from ``text`` alone, so equal text hashes are
interchangeable wherever the chunk sits; sequence does not take part.
"""

from dataclasses import dataclass
from typing import Optional

from .hashing import chunk_text_hash
from .values import Chunk, ChunkSet


@dataclass(frozen=True)
class ChunkSetDiff:
    """The plan for one re-chunk.

    ``unchanged`` is decided by the set hash alone: an identical re-run must
    cost zero writes and zero embedding calls.
    """

    unchanged: bool
    reused: tuple[Chunk, ...]
    to_embed: tuple[Chunk, ...]
    removed_hashes: tuple[str, ...]


def diff_chunk_sets(
    *, previous: Optional[ChunkSet], incoming: ChunkSet
) -> ChunkSetDiff:
    """Classify ``incoming``'s chunks against ``previous`` (``None`` on first chunking)."""
    if previous is not None and previous.content_hash == incoming.content_hash:
        return ChunkSetDiff(
            unchanged=True, reused=(), to_embed=(), removed_hashes=()
        )

    previous_hashes = (
        tuple(chunk_text_hash(chunk) for chunk in previous.chunks)
        if previous is not None
        else ()
    )
    previous_hash_set = set(previous_hashes)

    reused: list[Chunk] = []
    to_embed: list[Chunk] = []
    surviving: set[str] = set()
    for chunk in incoming.chunks:
        text_hash = chunk_text_hash(chunk)
        if text_hash in previous_hash_set:
            surviving.add(text_hash)
            reused.append(chunk)
        else:
            to_embed.append(chunk)

    removed = tuple(
        text_hash
        for text_hash in dict.fromkeys(previous_hashes)
        if text_hash not in surviving
    )

    return ChunkSetDiff(
        unchanged=False,
        reused=tuple(reused),
        to_embed=tuple(to_embed),
        removed_hashes=removed,
    )
