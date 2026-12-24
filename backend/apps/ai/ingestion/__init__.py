"""Ingestion: lifecycle, idempotency key and job. ``lifecycle`` and ``keys``
are pure; ``jobs`` is the Django layer."""

from .keys import ingestion_job_key
from .lifecycle import (
    ALLOWED_TRANSITIONS,
    IllegalTransition,
    IngestionState,
    assert_transition,
    is_allowed_transition,
    staleness_after,
)

__all__ = [
    "ALLOWED_TRANSITIONS",
    "IllegalTransition",
    "IngestionState",
    "assert_transition",
    "is_allowed_transition",
    "staleness_after",
    "ingestion_job_key",
]
