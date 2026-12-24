"""A circuit breaker for the vendor calls, so a dead vendor cannot consume the
connection pool in timeouts (ADR-008). The clock is injected for tests.
"""

from __future__ import annotations

import enum
import threading
import time
from typing import Callable, TypeVar

T = TypeVar("T")


class CircuitState(enum.Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpen(RuntimeError):
    """The dependency is presumed down and the call was not made, as opposed to tried
    and failed.
    """


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        reset_after_seconds: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._failure_threshold = failure_threshold
        self._reset_after = reset_after_seconds
        self._clock = clock
        self._failures = 0
        self._opened_at: float | None = None
        self._half_open = False
        # Shared by threads under gunicorn.
        self._lock = threading.Lock()

    @property
    def state(self) -> CircuitState:
        with self._lock:
            return self._state_unlocked()

    @property
    def failures(self) -> int:
        """Consecutive failures since the last success; 0 when healthy."""
        with self._lock:
            return self._failures

    def _state_unlocked(self) -> CircuitState:
        if self._opened_at is None:
            return CircuitState.CLOSED
        if self._half_open:
            return CircuitState.HALF_OPEN
        if self._clock() - self._opened_at >= self._reset_after:
            return CircuitState.HALF_OPEN
        return CircuitState.OPEN

    def call(self, operation: Callable[[], T]) -> T:
        """Run `operation`, or refuse if the circuit is open. The call is outside the lock,
        or every caller would queue behind the slowest.
        """
        with self._lock:
            state = self._state_unlocked()
            if state is CircuitState.OPEN:
                raise CircuitOpen(
                    f"circuit open after {self._failures} consecutive failures; "
                    f"retrying in "
                    f"{self._reset_after - (self._clock() - self._opened_at):.0f}s"
                )
            trial = state is CircuitState.HALF_OPEN
            self._half_open = trial

        try:
            result = operation()
        except Exception as exc:
            if getattr(exc, "counts_against_circuit", True) is False:
                with self._lock:
                    self._half_open = False
                raise
            with self._lock:
                if trial:
                    # A failed trial reopens immediately.
                    self._opened_at = self._clock()
                    self._half_open = False
                else:
                    self._failures += 1
                    if self._failures >= self._failure_threshold:
                        self._opened_at = self._clock()
                        self._half_open = False
            raise

        with self._lock:
            # Reset, not decrement: two failures an hour apart are not an outage.
            self._failures = 0
            self._opened_at = None
            self._half_open = False
        return result
