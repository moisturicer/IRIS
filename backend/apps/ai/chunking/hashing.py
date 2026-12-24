"""Content hashing of a chunk set, so re-chunking re-embeds only what moved.

``hashlib``, not ``hash()``: the built-in is randomised per process.
"""

import hashlib
import json
from typing import Iterable

from .values import Chunk

# Placed between chunks so ["ab", "c"] and ["a", "bc"] hash differently.
_SEPARATOR = b"\x1f"

# PINNED: changing this re-flips every stored chunk set once, so it is a
# deliberate release event. token_count and display metadata are left out on
# purpose: they move without any change of meaning.
_HASHED_FIELDS = ("text", "sequence", "context_path")


def chunkset_hash(chunks: Iterable[Chunk]) -> str:
    digest = hashlib.sha256()
    for chunk in chunks:
        digest.update(_SEPARATOR)
        digest.update(
            json.dumps(
                {
                    "t": chunk.text,
                    "s": chunk.sequence,
                    "p": list(chunk.context_path),
                },
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
        )
    return digest.hexdigest()


def chunk_text_hash(chunk: Chunk) -> str:
    """Per-chunk digest, so re-chunking can diff and re-embed only what moved."""
    return hashlib.sha256(chunk.text.encode("utf-8")).hexdigest()
