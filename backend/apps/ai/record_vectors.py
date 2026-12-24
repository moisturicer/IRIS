"""The one way a reader reaches Record-level summary vectors (ADR-049).

`RecordEmbedding` has no space key, so readers ask for `(record, space)` rows
here. A reader resolves the space once per request and uses it for both stages, so
a mid-request promotion cannot mix two spaces.
"""

from __future__ import annotations

from typing import Optional

from apps.ai.models.embedding import RecordSpaceEmbedding
from apps.ai.models.embedding_space import EmbeddingSpace, EmbeddingSpaceState


def active_space() -> Optional[EmbeddingSpace]:
    return EmbeddingSpace.objects.filter(state=EmbeddingSpaceState.ACTIVE).first()


def record_vectors(space: Optional[EmbeddingSpace]):
    """Summary vectors stored under ``space``; an empty queryset without one."""
    if space is None:
        return RecordSpaceEmbedding.objects.none()
    return RecordSpaceEmbedding.objects.filter(space_id=space.pk)
