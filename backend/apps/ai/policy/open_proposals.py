"""May UniLink send this Proposal's title and abstract to the AI? (ADR-081, IR-1453)

The one exception to `may_disclose`, which refuses anything unpublished and is
unchanged. Only UniLink calls this rule. Every condition has to be known and met:
a missing or unknown fact refuses, so every input defaults to closed.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Any

from core.enums import EmbargoState, PipelineStatus, ProposalVisibility, RecordTypeName


class ProposalReason(enum.Enum):
    """Why a Proposal isn't open to UniLink. One per condition of ADR-081 decision 2."""

    NOT_IN_REVIEW = "not_in_review"
    NOT_DISCOVERABLE = "not_discoverable"
    NOT_RELEASED = "not_released"
    UNRELEASED_IP = "unreleased_ip"
    NO_CONSENT = "no_consent"


@dataclass(frozen=True)
class OpenProposalInputs:
    #: A Proposal, in review and not deleted.
    in_review: bool = False
    #: Its owner made it Discoverable.
    discoverable: bool = False
    #: Its Adviser or RDCO released its embargo.
    embargo: EmbargoState | None = None
    #: It carries no IP mark, or ITSO released the mark.
    ip_clear: bool = False
    #: Its Contact person's stored answer to the AI question is Yes.
    consent_given: bool = False


@dataclass(frozen=True)
class ProposalDecision:
    allowed: bool
    reasons: tuple[ProposalReason, ...] = ()

    def __bool__(self) -> bool:
        return self.allowed


def may_read_open_proposal(inputs: OpenProposalInputs) -> ProposalDecision:
    """Every failing condition is named, not just the first."""
    met = {
        ProposalReason.NOT_IN_REVIEW: inputs.in_review is True,
        ProposalReason.NOT_DISCOVERABLE: inputs.discoverable is True,
        ProposalReason.NOT_RELEASED: inputs.embargo == EmbargoState.RELEASED,
        ProposalReason.UNRELEASED_IP: inputs.ip_clear is True,
        ProposalReason.NO_CONSENT: inputs.consent_given is True,
    }
    reasons = tuple(reason for reason, holds in met.items() if not holds)
    return ProposalDecision(allowed=not reasons, reasons=reasons)


def inputs_for_proposal(record: Any) -> OpenProposalInputs:
    """Read the five conditions off a Record. `reads.open_proposals` is the same rule in SQL."""
    kind = record.record_type
    return OpenProposalInputs(
        in_review=(kind is not None and kind.name == RecordTypeName.PROPOSAL
                   and record.pipeline_status == PipelineStatus.IN_REVIEW
                   and record.is_deleted is False),
        discoverable=record.proposal_visibility == ProposalVisibility.DISCOVERABLE,
        embargo=record.embargo_state,
        ip_clear=record.is_ip is False or record.ip_released is True,
        consent_given=record.ai_consent is True,
    )


def decision_for_proposal(record: Any) -> ProposalDecision:
    """The verdict on a Record as it stands. Read it fresh before every send (ADR-081 decision 8)."""
    return may_read_open_proposal(inputs_for_proposal(record))
