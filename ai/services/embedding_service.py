"""Embed one query through the configured embedding provider (IR-156).

Batch document embedding is not offered here: it belongs to the indexing path,
which batches it (IR-108).
"""

from __future__ import annotations

from typing import List

from ai.domain.ports import EmbeddingProvider


class EmbeddingService:
    def __init__(self, embedder: EmbeddingProvider) -> None:
        self._embedder = embedder

    async def create_embedding(self, text: str) -> List[float]:
        """Embed one query string and return the raw vector.

        No dimension is asserted: it is a property of the active `EmbeddingSpace` (ADR-015).
        """
        if not text or not text.strip():
            raise ValueError("text must not be empty")
        return await self._embedder.embed_query(text)
