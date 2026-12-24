"""Why a paid provider attempt was not made (ADR-041)."""

from __future__ import annotations

from apps.ai.providers.errors import ErrorKind
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.resilience.rate_limit import RateLimited

# Reason codes are public: never a number, key or vendor message.
NOT_CONFIGURED = "not_configured"
STORE_UNAVAILABLE = "store_unavailable"
UNPRICED_MODEL = "unpriced_model"
UNBOUNDED_OUTPUT = "unbounded_output"
LANE_NOT_CONFIGURED = "lane_not_configured"
LANE_BUSY = "lane_busy"
ACCOUNT_BUSY = "account_busy"
CAMPAIGN_EXHAUSTED = "campaign_exhausted"
RUN_BUDGET_EXHAUSTED = "run_budget_exhausted"
#: Research must leave capacity for final answer and its bounded repair.
ANSWER_RESERVED = "answer_reserved"
LEASE_LOST = "lease_lost"
# The asker cancelled the run: nothing new is sent for it.
RUN_CANCELLED = "run_cancelled"
# An attempt that may only be made admitted, with admission off.
ADMISSION_OFF = "admission_off"

# Denials that hold for every later attempt in the run. One tied to a lane, model or
# transient error is not here: an unpriced rerank must not stop the answer.
STICKY = frozenset({NOT_CONFIGURED, CAMPAIGN_EXHAUSTED, RUN_BUDGET_EXHAUSTED, RUN_CANCELLED})


class AdmissionDenied(LLMUnavailable, RateLimited):
    """No reservation, so nothing was sent.

    `LLMUnavailable` gives the explicit unavailable state, `RateLimited` degrades
    retrieval to full text, and kind `rate_limit` stops retries. It never counts
    against a circuit or triggers fallback: the vendor did not fail.
    """

    counts_against_circuit = False

    def __init__(self, reason: str) -> None:
        LLMUnavailable.__init__(self, f"provider admission refused: {reason}", kind=ErrorKind.RATE_LIMIT)
        self.reason = reason


class AdmissionLost(AdmissionDenied):
    """A stream's lease could not be renewed and its slot was given away, so it stops."""

    def __init__(self) -> None:
        super().__init__(LEASE_LOST)
