"""The no-op reranker, the default: a true substitute, so switching reranking off is
configuration (ADR-015).
"""

from __future__ import annotations

from typing import Sequence

from .ports import RerankedCandidate, Reranker

# All candidates score the same: no invented ranking, no apparent rejection.
_NEUTRAL_SCORE = 1.0


class NoOpReranker(Reranker):
    transmits_externally = False

    def rerank(
        self, query: str, candidates: Sequence[str]
    ) -> list[RerankedCandidate]:
        return [
            RerankedCandidate(index=i, text=text, score=_NEUTRAL_SCORE)
            for i, text in enumerate(candidates)
        ]
