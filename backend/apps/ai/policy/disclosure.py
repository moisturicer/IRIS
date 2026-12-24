"""May this record's content leave the deployment? (ADR-015, ADR-052)

Refused content is sent to no AI provider; answers degrade to full-text search.

Four independent facts: IP status, embargo, consent and publication. An IP mark
refuses until ITSO releases it, which opens nothing else.

Pure. It reads an embargo's state, never its date: sent text cannot be recalled,
so a date passing must not be what sends it. Enforcing the decision is the
caller's job.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass

from core.enums import EmbargoState


class Reason(enum.Enum):
    """Why a disclosure was refused, one member per input plus unknown."""

    UNRELEASED_IP = "unreleased_ip"
    EMBARGOED = "embargoed"
    NO_CONSENT = "no_consent"
    EMBARGO_UNKNOWN = "embargo_unknown"
    UNPUBLISHED = "unpublished"


_EXPLANATIONS = {
    Reason.UNRELEASED_IP: (
        "the record is marked intellectual property and ITSO has not released "
        "it, and disclosing unprotected IP to a third party can defeat a later "
        "claim over it"
    ),
    Reason.EMBARGOED: "the record is under embargo",
    Reason.NO_CONSENT: "the author has not consented to this disclosure",
    Reason.EMBARGO_UNKNOWN: (
        "whether the record is under embargo could not be determined, and an "
        "undetermined embargo is treated as an embargo"
    ),
    Reason.UNPUBLISHED: "the record is not published",
}


@dataclass(frozen=True)
class DisclosureInputs:
    """The governing facts as values, testable without a database."""

    is_ip: bool
    embargo: EmbargoState
    consent_given: bool
    # ITSO's release of the mark; defaults to unreleased so a forgetful caller is refused.
    ip_released: bool = False
    # Published and not deleted; defaults to unpublished so a forgetful caller is refused.
    published: bool = False


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reasons: tuple[Reason, ...] = ()

    def __bool__(self) -> bool:
        """So ``if may_disclose(...):`` cannot read a refusal as permission."""
        return self.allowed

    def explain(self) -> str:
        if self.allowed:
            return "disclosure permitted"
        causes = "; ".join(_EXPLANATIONS[reason] for reason in self.reasons)
        return f"disclosure refused: {causes}"


def _embargo_reason(embargo: EmbargoState) -> Reason | None:
    """Only a release allows; anything unrecognised refuses as unknown (ADR-052)."""
    if embargo == EmbargoState.RELEASED:
        return None
    if embargo == EmbargoState.ACTIVE:
        return Reason.EMBARGOED
    return Reason.EMBARGO_UNKNOWN


def may_disclose(inputs: DisclosureInputs) -> Decision:
    """Decide whether this content may be sent to a commercial AI vendor. Every failing
    input is reported, not just the first.
    """
    reasons: list[Reason] = []

    if inputs.is_ip and not inputs.ip_released:
        reasons.append(Reason.UNRELEASED_IP)

    embargo_reason = _embargo_reason(inputs.embargo)
    if embargo_reason is not None:
        reasons.append(embargo_reason)

    if not inputs.consent_given:
        reasons.append(Reason.NO_CONSENT)

    if not inputs.published:
        reasons.append(Reason.UNPUBLISHED)

    return Decision(allowed=not reasons, reasons=tuple(reasons))
