"""One person's ideas and Proposals sent to UniLink (IR-1454, ADR-082 §5, §6, §9)."""

from __future__ import annotations

from typing import Optional

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q, QuerySet

from apps.ai.models import UniLinkSubmission
from apps.ai.policy import ProposalReason, decision_for_proposal
from apps.records.models import Record
from core.enums import RecordTypeName

from .types import Work

Kind, State = UniLinkSubmission.Kind, UniLinkSubmission.State

#: Still being worked on.
OPEN_STATES = (State.QUEUED, State.EXTRACTING, State.MATCHING)


class NotAProposal(Exception):
    """The person's own paper, but not a Proposal."""


class NotOpen(Exception):
    """The person's own Proposal, which AI may not read yet (ADR-082 §9)."""

    def __init__(self, reasons: tuple[ProposalReason, ...]) -> None:
        super().__init__(", ".join(reason.value for reason in reasons))
        self.reasons = reasons


def typed_words(submission: UniLinkSubmission) -> Work:
    """What a model may read of a typed idea: never the proponents or the adviser (IR-1469)."""
    parts = (
        submission.text,
        submission.keywords and f"Keywords: {submission.keywords}",
        submission.have and f"What we have:\n{submission.have}",
        submission.need and f"What we need:\n{submission.need}",
    )
    return Work(submission.title, "\n\n".join(part for part in parts if part)).without_emails()


def mine(user) -> QuerySet[UniLinkSubmission]:
    """The submissions ``user`` may open: their own, and of a Proposal only while they own it."""
    theirs = Record.objects.owned_by(user)
    return (
        UniLinkSubmission.objects.filter(owner=user)
        .filter(Q(kind=Kind.TEXT) | Q(proposal__in=theirs))
        .select_related("proposal__adviser", "proposal__classification").order_by("-created_at", "-pk")
    )


def own_open_proposal(user, record_id: int) -> Optional[Record]:
    """``user``'s own Proposal, or ``None`` when they own no such paper.

    Raises `NotAProposal` or `NotOpen` when it is theirs and can't be used.
    """
    record = Record.objects.owned_by(user).select_related("record_type").filter(pk=record_id).first()
    if record is None:
        return None
    if record.record_type is None or record.record_type.name != RecordTypeName.PROPOSAL:
        raise NotAProposal
    decision = decision_for_proposal(record)
    if not decision:
        raise NotOpen(decision.reasons)
    return record


def submit(
    user, *, title: str = "", text: str = "", proposal: Optional[Record] = None, **details: str,
) -> UniLinkSubmission:
    """Save it and start its run. The same thing sent again while its run is going is the same submission."""
    fields = {"kind": Kind.PROPOSAL if proposal else Kind.TEXT, "title": title, "text": text, "proposal": proposal, **details}
    with transaction.atomic():
        # Two clicks at once would otherwise both find nothing running.
        get_user_model().objects.select_for_update(no_key=True).get(pk=user.pk)
        running = UniLinkSubmission.objects.filter(owner=user, state__in=OPEN_STATES, **fields).first()
        if running:
            return running
        submission = UniLinkSubmission.objects.create(owner=user, **fields)
        # ``robust``: it is saved, so a broker outage isn't an error for the person.
        # `expire_stuck` ends a run nobody picked up.
        transaction.on_commit(lambda: _queue(submission.pk), robust=True)
    return submission


def delete(submission: UniLinkSubmission) -> None:
    """Remove it and everything found for it."""
    with transaction.atomic():
        # Locked first, so a run saving at this moment is either seen here or finds nothing to save to.
        UniLinkSubmission.objects.select_for_update().filter(pk=submission.pk).first()
        submission.delete()


def _queue(submission_id) -> None:
    from apps.ai.tasks import run_unilink_submission

    run_unilink_submission.delay(str(submission_id))
