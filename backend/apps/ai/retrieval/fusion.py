"""Hybrid retrieval: the keyword and vector lists merged by rank (ADR-033).

A dense embedding blurs identifiers, surnames and acronyms. Merged by position, so
there is no fitted constant. Fusion sits inside reranking, and visibility is
`visible_to` inside each search. Off by default.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Callable, Hashable, Iterable, Sequence, TypeVar

from .ports import RetrievalResult, RetrievedChunk, Retriever

T = TypeVar("T")


def fuse_by_rank(
    lists: Iterable[Sequence[T]],
    key: Callable[[T], Hashable],
) -> list[T]:
    """Interleave ranked lists by position, keeping each item's best rank; ties go to
    the earlier list. No weight or `k` to tune.
    """
    ranked = [list(items) for items in lists]
    depth = max((len(items) for items in ranked), default=0)

    seen: set[Hashable] = set()
    merged: list[T] = []
    for position in range(depth):
        for items in ranked:
            if position >= len(items):
                continue
            item = items[position]
            identity = key(item)
            if identity in seen:
                continue
            seen.add(identity)
            merged.append(item)
    return merged


def _at_position(passage: RetrievedChunk, position: int) -> RetrievedChunk:
    """The passage with the reciprocal of its merged position as score.

    `ts_rank` and cosine similarity are not comparable, and consumers sort by score.
    Never shown to a reader (ADR-033).
    """
    return replace(passage, score=1.0 / (position + 1))


class KeywordFusionRetriever(Retriever):
    """Runs a keyword search alongside `inner` and merges by rank.

    Returns `inner_result.with_passages(...)`, never a fresh result. An
    already-degraded result passes through: it is full-text search already.
    """

    def __init__(self, inner: Retriever, keyword: Retriever) -> None:
        self._inner = inner
        self._keyword = keyword

    def retrieve(self, question: str, user, limit: int = 20) -> RetrievalResult:
        inner = self._inner.retrieve(question, user, limit=limit)
        if inner.degraded:
            return inner

        # Passages only: `FullTextRetriever` reports `degraded=True`, which here would tell
        # a reader the vendor was out.
        keyword = self._keyword.retrieve(question, user, limit=limit)

        # Vector first, so it breaks ties. Trimming to `limit` means a keyword hit
        # displaces a vector candidate (IR-438).
        merged = fuse_by_rank(
            (inner.passages, keyword.passages),
            key=lambda passage: passage.chunk_id,
        )[:limit]

        return inner.with_passages(
            [_at_position(passage, position) for position, passage in enumerate(merged)]
        )
