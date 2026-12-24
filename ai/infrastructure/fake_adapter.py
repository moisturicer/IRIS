"""A deterministic fake embedder.

Text hashes to a stable vector, so the port's contract suite runs with no
network call or vendor key.
"""

import hashlib
import struct
from typing import List

from ai.domain.ports import EmbeddingProvider

DEFAULT_DIMENSIONS = 1024  # voyage-context-4's default (ADR-015), so a fake
                           # swapped in for a real adapter in a test needs no
                           # EmbeddingSpace dimension change to match it.


class DeterministicFakeEmbeddingProvider(EmbeddingProvider):
    """Hashes text to a vector of ``dimensions`` floats in ``[-1.0, 1.0]``.

    Seeded per component: tiling one digest would make every 32-byte chunk
    identical and hide a degenerate vector from the tests.
    """

    def __init__(self, dimensions: int = DEFAULT_DIMENSIONS):
        if dimensions < 1:
            raise ValueError("dimensions must be at least 1")
        self.dimensions = dimensions

    def _hash_to_vector(self, text: str) -> List[float]:
        vector = []
        for i in range(self.dimensions):
            digest = hashlib.sha256(f"{text}\x1f{i}".encode("utf-8")).digest()
            # Take the first 8 bytes as an unsigned int, normalise to [-1, 1].
            (as_int,) = struct.unpack(">Q", digest[:8])
            vector.append((as_int / 0xFFFFFFFFFFFFFFFF) * 2.0 - 1.0)
        return vector

    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._hash_to_vector(text) for text in texts]

    async def embed_query(self, text: str) -> List[float]:
        return self._hash_to_vector(text)
