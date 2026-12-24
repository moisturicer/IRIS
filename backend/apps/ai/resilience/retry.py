"""Bounded retry with backoff. Refusals the vendor will repeat are not retried, and
retrying a rate limit makes the outage worse.
"""

from __future__ import annotations

import time
from typing import Callable, Sequence, Type, TypeVar

T = TypeVar("T")


def retry_with_backoff(
    operation: Callable[[], T],
    attempts: int = 3,
    base_delay: float = 0.5,
    retry_on: Sequence[Type[BaseException]] = (Exception,),
    give_up_on: Sequence[Type[BaseException]] = (),
    give_up_on_kind: Sequence[object] = (),
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Call `operation`, retrying transient failures with doubling delays.

    `give_up_on` and `give_up_on_kind` win over `retry_on`. The kind form matches the
    `.kind` adapters attach, since they raise one exception type for many failures.
    The last failure is re-raised unwrapped, so the breaker sees it.
    """
    if attempts < 1:
        raise ValueError(f"attempts must be at least 1, got {attempts}")

    delay = base_delay
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except give_up_on:
            raise
        except retry_on as exc:
            if give_up_on_kind and getattr(exc, "kind", None) in give_up_on_kind:
                raise
            if attempt == attempts:
                raise
            sleep(delay)
            delay *= 2
    raise AssertionError("unreachable: the loop either returns or raises")
