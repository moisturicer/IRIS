"""Adapts a `Record` to the pure disclosure policy's inputs."""

from __future__ import annotations

from typing import Any

from core.enums import PUBLICLY_VISIBLE_STATUSES

from .disclosure import Decision, DisclosureInputs, Reason, may_disclose

#: The one refusal a reader is told (ADR-054 decision 8).
NO_CONSENT = Reason.NO_CONSENT.value


def inputs_for_record(record: Any) -> DisclosureInputs:
    """Read the governing facts off a record.

    Embargo is `Record.embargo_state`, not the date column: a blank date is stored for
    both unanswered and "no". Consent is `Record.ai_consent`, the Contact person's
    answer copied onto the paper (ADR-054), not their current answer or
    `dpa_accepted`; only True is consent. Publication means a status Discover lists,
    on an undeleted paper (ADR-052).
    """
    return DisclosureInputs(
        is_ip=bool(record.is_ip),
        ip_released=bool(record.ip_released),
        embargo=record.embargo_state,
        consent_given=record.ai_consent is True,
        published=(record.pipeline_status in PUBLICLY_VISIBLE_STATUSES
                   and not record.is_deleted),
    )


def decision_for_record(record: Any) -> Decision:
    """The gate's verdict on a record, so callers cannot assemble the two steps wrongly."""
    return may_disclose(inputs_for_record(record))


def reader_refusal(record: Any) -> str | None:
    """``NO_CONSENT`` for a stored No only; never another reason (ADR-052)."""
    # The gate merges No with no answer; only a No is reported as one.
    if record.ai_consent is not False:
        return None
    return NO_CONSENT if Reason.NO_CONSENT in decision_for_record(record).reasons else None
