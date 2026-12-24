"""Classifying a vendor failure by kind, from the HTTP status or SDK exception type,
then the message.

A kind exists only if a caller branches on it; anything else is `UNKNOWN`.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Optional


class ErrorKind(enum.Enum):
    # Bad or missing credential. Neither retried nor degraded past, which would hide it.
    AUTH = "auth"

    # Over quota. Retrying spends more of a budget already gone.
    RATE_LIMIT = "rate_limit"

    # The request or response never got through. Transient.
    NETWORK = "network"

    # Reached but too slow; separate from `NETWORK` for a different retry budget.
    TIMEOUT = "timeout"

    # The request is too large; a real error, since it will not get shorter.
    CONTEXT_OVERFLOW = "context_overflow"

    # Anything unrecognised, treated as a real error.
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ClassifiedError:
    """A vendor failure classified at the adapter boundary; `original` is kept."""

    kind: ErrorKind
    original: BaseException


# Phrases in real 400 bodies that mean the request was too large. A closed list.
_CONTEXT_OVERFLOW_HINTS = (
    "context length",
    "context_length",
    "maximum context",
    "too many tokens",
    "reduce the length",
    "token limit",
)


def _looks_like_context_overflow(code: Optional[str], message: str) -> bool:
    if code and "context_length" in code:
        return True
    lowered = (message or "").lower()
    return any(hint in lowered for hint in _CONTEXT_OVERFLOW_HINTS)


def classify_status_code(
    status_code: int, code: Optional[str], message: str
) -> ErrorKind:
    """Classify an HTTP status; both adapters share this."""
    if status_code in (401, 403):
        return ErrorKind.AUTH
    if status_code == 429:
        return ErrorKind.RATE_LIMIT
    if status_code == 400 and _looks_like_context_overflow(code, message):
        return ErrorKind.CONTEXT_OVERFLOW
    if status_code >= 500:
        # A vendor 5xx is transient like a network failure.
        return ErrorKind.NETWORK
    return ErrorKind.UNKNOWN


def classify_message(message: str) -> ErrorKind:
    """Classify a failure with no status code, from its text."""
    lowered = (message or "").lower()
    if _looks_like_context_overflow(None, message):
        return ErrorKind.CONTEXT_OVERFLOW
    if "timed out" in lowered or "timeout" in lowered:
        return ErrorKind.TIMEOUT
    if "rate limit" in lowered or "429" in lowered:
        return ErrorKind.RATE_LIMIT
    if (
        "unauthorized" in lowered
        or "authentication" in lowered
        or "forbidden" in lowered
        or "401" in lowered
        or "403" in lowered
    ):
        return ErrorKind.AUTH
    if "connection" in lowered or "network" in lowered:
        return ErrorKind.NETWORK
    return ErrorKind.UNKNOWN
