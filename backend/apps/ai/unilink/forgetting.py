"""Delete what UniLink stored about a Proposal or paper that closed (IR-1454, ADR-081 §9).

Results already leave these out on every read. This removes the rows. Notices
already sent stay, and so does the note that a pair was told.
"""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.ai.models import Match, PaperLink, UniLinkSubmission, WorkProfile
from apps.records.models import Record

from .formats import NO_LONGER_ALLOWED
from .profiles import PAPER, PROPOSAL, allowed_as
from .submissions import State


def forget_if_closed(record: Record) -> None:
    """Call it in the transaction that closed ``record``, so a run saving now is either seen or refused."""
    kind = allowed_as(record)
    if kind != PROPOSAL:
        _forget_proposal(record.pk)
    if kind != PAPER:
        _forget_paper(record.pk)


def _forget_proposal(record_id: int) -> None:
    # Its items, vectors and runs go with its reading, and so does every pair that names one of its items.
    WorkProfile.objects.filter(proposal_id=record_id).delete()
    Match.objects.filter(proposal_id=record_id).delete()
    PaperLink.objects.filter(proposal_id=record_id).delete()
    UniLinkSubmission.objects.filter(proposal_id=record_id).exclude(state=State.FAILED).update(
        state=State.FAILED, reason=NO_LONGER_ALLOWED, updated_at=timezone.now())


def _forget_paper(record_id: int) -> None:
    WorkProfile.objects.filter(paper_id=record_id).delete()
    PaperLink.objects.filter(paper_id=record_id).delete()


def sweep() -> int:
    """Forget anything closed by a write that sent no signal, or while UniLink was off."""
    held = set()
    for rows, subject in (
        (WorkProfile, "proposal"), (WorkProfile, "paper"), (Match, "proposal"),
        (PaperLink, "proposal"), (PaperLink, "paper"),
    ):
        held |= set(rows.objects.filter(**{f"{subject}__isnull": False}).values_list(f"{subject}_id", flat=True))
    closed = 0
    # `Record.objects` hides deleted records, which are among the ones looked for.
    records = Record._base_manager
    for record in records.filter(pk__in=held).select_related("record_type"):
        if allowed_as(record) is None:
            with transaction.atomic():
                forget_if_closed(records.select_for_update(of=("self",)).get(pk=record.pk))
            closed += 1
    return closed
