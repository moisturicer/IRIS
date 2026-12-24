"""A token budget shared across replicas, in Redis: in-process counters would let
four replicas spend four times the limit.

Query and ingestion lanes are budgeted apart, so a backfill cannot starve a
person waiting. A fixed window needs one atomic increment; a leaky bucket would
need Lua.
"""

from __future__ import annotations

import enum
import math
import time
from typing import Callable, Optional, Protocol


class Lane(enum.Enum):
    QUERY = "query"
    INGESTION = "ingestion"


# The query lane gets more because a person is waiting on it.
_LANE_SHARE = {Lane.QUERY: 0.7, Lane.INGESTION: 0.3}


class RateLimited(RuntimeError):
    """The lane's budget for this window is spent. Raised, not blocked on: holding a
    request open for quota exhausts the pool.
    """


class _Store(Protocol):
    """Narrow, so tests can substitute a dict."""

    def incrby(self, key: str, amount: int) -> int: ...
    def expire(self, key: str, seconds: int) -> bool: ...


def lane_budget(lane: Lane, total: int) -> int:
    return int(math.floor(total * _LANE_SHARE[lane]))


class TokenBucket:
    def __init__(
        self,
        store: _Store,
        lane: Lane,
        budget: int,
        window_seconds: int = 60,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._store = store
        self._lane = lane
        self._budget = budget
        self._window = window_seconds
        self._clock = clock

    def _key(self) -> str:
        """The window is in the key, so expiry is Redis's job and nothing races."""
        window = int(self._clock() // self._window)
        return f"iris:ratelimit:{self._lane.value}:{window}"

    def spend(self, tokens: int) -> str:
        """Consume `tokens` from this lane, or raise. A refused spend is given back, or the
        locked-out caller keeps burning the window.
        """
        key = self._key()
        spent = self._store.incrby(key, tokens)
        # Refresh the expiry on every write: a key that outlived its window
        # would carry spend into the next one.
        self._store.expire(key, self._window * 2)

        if spent > self._budget:
            self._store.incrby(key, -tokens)
            raise RateLimited(
                f"{self._lane.value} lane has spent its budget of {self._budget} "
                f"for this {self._window}s window"
            )
        return key

    def adjust(self, tokens: int, key: str) -> None:
        """Correct the window ``key`` (as `spend` returned it) by ``tokens``,
        never refusing: the tokens were already paid for."""
        if not tokens:
            return
        self._store.incrby(key, tokens)
        self._store.expire(key, self._window * 2)


def bucket_for(lane: Lane, store: Optional[_Store] = None) -> TokenBucket:
    """The configured bucket for a lane, on a raw Redis client: `django.core.cache`
    cannot increment and set an expiry atomically.
    """
    from django.conf import settings

    if store is None:
        import redis

        store = redis.Redis.from_url(
            getattr(settings, "REDIS_URL", "redis://localhost:6379/0"),
            decode_responses=True,
        )

    total = getattr(settings, "AI_RATE_LIMIT_TOKENS_PER_MINUTE", 1_000_000)
    budget = lane_budget(lane, total)
    return TokenBucket(store, lane, budget=budget, window_seconds=60)
