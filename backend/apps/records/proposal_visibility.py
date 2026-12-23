"""
The Discoverable setting: a Proposal its owner lets other users find (ADR-032 §8, IR-1453).

It shows a summary card, never the Record: `Record.objects.visible_to()` doesn't
read it. It is its own consent, and never read from, or as, the Data Privacy Act
acceptance.
"""

from __future__ import annotations

from rest_framework import serializers

from apps.audit import workflow as audit
from core.enums import PipelineStatus, ProposalVisibility, RecordTypeName

from .models import Record

#: The request body's field.
FIELD = "proposal_visibility"

#: What the owner agrees to, shown beside the control (ADR-032 §8, as amended
#: 2026-10-31). ADR-081 decision 11 replaces it once Accepted. Changing it needs a
#: new CONSENT_WORDING, and whoever chose Discoverable under the old text asked again.
CONSENT_TEXT = (
    "Other IRIS users can see your title, abstract and names, and IRIS's AI will compare your "
    "proposal with other open proposals to suggest collaborators, and IRIS will share your "
    "proposal's contact person's email with the owners of a similar open proposal."
)
CONSENT_WORDING = "adr-032-2026-10-31"

#: ADR-032 §8: on every card.
STATUS_LABEL = "Proposal · In development — not institutionally approved research"

NOT_A_CHOICE = "Choose private or discoverable."
NOT_A_PROPOSAL = "Only a proposal can be made discoverable."
NOT_IN_REVIEW = "You can change this only while the proposal is in review."


def is_proposal(record: Record) -> bool:
    return record.record_type is not None and record.record_type.name == RecordTypeName.PROPOSAL


def may_be_set(record: Record) -> bool:
    return is_proposal(record) and record.pipeline_status == PipelineStatus.IN_REVIEW


def set_visibility(record: Record, value, *, actor) -> dict:
    """Store the owner's choice. The caller holds the record's lock and has checked ownership."""
    if value not in ProposalVisibility.values:
        raise serializers.ValidationError({FIELD: [NOT_A_CHOICE]})
    if not is_proposal(record):
        raise serializers.ValidationError({"detail": NOT_A_PROPOSAL})
    if record.pipeline_status != PipelineStatus.IN_REVIEW:
        raise serializers.ValidationError({"detail": NOT_IN_REVIEW})
    if record.proposal_visibility != value:
        previous = record.proposal_visibility
        record.proposal_visibility = value
        record.save(update_fields=[FIELD, "updated_at"])
        audit.proposal_visibility_set(
            record, actor, previous=previous, value=value,
            consent=CONSENT_WORDING if value == ProposalVisibility.DISCOVERABLE else None,
        )
    return {FIELD: value}
