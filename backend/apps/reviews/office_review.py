"""
An office reviewer clears, and what follows when the office finishes
(ADR-032 §3, §4 and its 2026-10-08 Amendment; IR-269; ADR-078).

**The act.** A seat holder for ITSO, IERC or KTTO, on a record on the new
model, *clears*. That writes their own `approved` `Review` under the office's
assignment, then ends their seat through `seats.complete_seat()`. A clearance
may carry a comment. **Offices no longer record findings** (ADR-078 §6, as
decided 2026-12-10): an office that needs something changed requests changes
(`revisions.request_revision`) and keeps the record until it clears. Offices
never reject and never publish, so any other outcome is refused.

**Before anything is written**, the act refuses:

- a caller holding no open specialist seat here (403, who before what);
- a record not in review (400);
- an outcome other than `cleared` (a finding is refused, ADR-078 §6);
- a seat not yet opened: *Open review* stamps the time-on-task start, so
  finishing an unopened seat would leave it empty;
- an office with its own document request still open. An office never
  finishes while it is still asking the author for something; likewise an
  office with its own revision request open (IR-272);
- *Clear* while the office has an open *Must fix* review thread (ADR-032 §7,
  IR-874), so no reviewer finishes with their own Must fix still open.

**When an office completes** -- every seat it did not withdraw is done, by the
last verdict or by a coordinator withdrawing the last unfinished seat --
`office_completed()` runs, from `seats._close_if_complete`:

1. **The clearance takes this review round's outcome:** `cleared`, or
   `not_cleared` where a reviewer's latest `Review` on the assignment is a
   finding recorded before ADR-078 §6. The latest completed round wins, so an
   office routed again replaces its earlier outcome only when its new round
   completes. `reviewed_by` and `comment` stay empty: each seat's verdict is
   its own `Review`.
2. **RDCO is last** (ADR-078 §2): once every office the record went to has
   cleared it, `routing.hand_back` opens RDCO's turn. When RDCO already holds
   the record -- it asked the office at its turn, or the record was sent to
   RDCO before ADR-078 -- RDCO is notified, as before.
3. **Notifications**, after commit (`notify_office_completed`).
"""

from __future__ import annotations

from django.db import transaction

from apps.audit import workflow as audit
from apps.records.versions import latest_version

from core.enums import (
    OPEN_SEAT_STATES,
    AssignmentState,
    ClearanceStatus,
    DocumentRequestState,
    Party,
    ReviewDecision,
    SeatState,
)
from core.permissions import holds_seat
from core.text_limits import too_long, too_long_message

from . import revisions, routing, seats
from .models import RecordAssignment, RecordClearance, Review, ReviewerSeat
from .threads import approval_blocked_reason

#: The specialist offices (ADR-032 §3): the only parties that clear.
SPECIALIST_PARTIES = (str(Party.ITSO), str(Party.IERC), str(Party.KTTO))

#: The one outcome an office reviewer records, and the verdict it writes.
#: Spelled through `ClearanceStatus`: the wire word is the office outcome.
CLEARED = str(ClearanceStatus.CLEARED.value)
#: The wire word a finding had. Refused since ADR-078 §6; earlier rounds keep
#: their `negative_finding` Reviews, which still read as `not_cleared`.
FINDING = "finding"
OUTCOMES = {CLEARED: ReviewDecision.APPROVED}

_label = seats._label


class OfficeReviewError(Exception):
    """Understood, but not possible as asked. A 400."""


class OfficeReviewRefused(Exception):
    """The caller may not review this record for an office. A 403."""


# --- who may act, as what ------------------------------------------------------

def _seated_specialist(record, user):
    """The specialist office `user` holds an open seat for on `record`, or None."""
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    return next((p for p in SPECIALIST_PARTIES if holds_seat(user, record, p)), None)


def _open_seat(record, user, party) -> ReviewerSeat:
    return (
        ReviewerSeat.objects.select_related("assignment")
        .filter(
            assignment__record=record, assignment__party=party,
            assignment__state=AssignmentState.ACTIVE, reviewer=user,
            state__in=OPEN_SEAT_STATES,
        )
        .first()
    )


def _open_document_request(record, party) -> bool:
    from apps.documents.models import DocumentRequest

    return DocumentRequest.objects.filter(
        record=record, party=party, state=DocumentRequestState.OPEN,
    ).exists()


def _blocked_reason(record, user, party):
    """Why `user` cannot clear as `party` yet, or None."""
    seat = _open_seat(record, user, party)
    if seat is not None and seat.state == SeatState.ASSIGNED:
        return "Open the review first."
    if _open_document_request(record, party):
        return (
            f"Withdraw {_label(party)}'s document request first. An office "
            f"finishes only once it is no longer asking the author for anything."
        )
    # Its own revision request, likewise (ADR-032 §5 Amendment, IR-272).
    # Another office's request blocks nothing here.
    return revisions.office_blocked_reason(record, party)


def office_review_flags(record, user) -> dict:
    """
    What record detail tells Paper View (IR-269): the office the viewer may
    clear as, why they cannot yet, and whether they may add a colleague. A
    rendering hint; the endpoints re-check all of it.
    """
    party = _seated_specialist(record, user) if routing.is_in_review(record) else None
    if party is None:
        return {
            "party": None, "label": None, "blocked": None, "clear_blocked": None,
            "assignment": None,
        }
    seat = _open_seat(record, user, party)
    return {
        "party": party,
        "label": _label(party),
        "blocked": _blocked_reason(record, user, party),
        # Clear, held by the office's own open Must fix (ADR-032 §7, IR-874).
        "clear_blocked": approval_blocked_reason(record, party),
        "assignment": seat.assignment_id if seat else None,
    }


# --- the act ------------------------------------------------------------------------

@transaction.atomic
def record_office_review(record, actor, *, outcome, comment="", threads=0):
    """
    Clear, for the office `actor` is seated for.

    Returns `(party, completed)`: the office, and whether this verdict
    completed its review round.
    """
    record = routing._locked(record)
    party = _seated_specialist(record, actor)
    if party is None:
        raise OfficeReviewRefused(
            "Only a reviewer seated for ITSO, IERC or KTTO on this record may clear it."
        )
    if not routing.is_in_review(record):
        raise OfficeReviewError("This record is not in review.")
    if outcome == FINDING:
        raise OfficeReviewError(
            "Offices no longer record findings. To get something changed, request "
            "changes: your review stays open until you clear it."
        )
    if not isinstance(outcome, str) or outcome not in OUTCOMES:
        raise OfficeReviewError(
            "An office clears a record, or requests changes. Offices never "
            "reject and never publish (ADR-032 §3); RDCO decides."
        )
    comment = (comment or "").strip() if isinstance(comment, str) else ""
    if too_long(comment):
        raise OfficeReviewError(too_long_message("An office comment"))

    seat = _open_seat(record, actor, party)
    blocked = _blocked_reason(record, actor, party) or approval_blocked_reason(record, party)
    if blocked:
        raise OfficeReviewError(blocked)

    review = Review.objects.create(
        record=record, reviewed_by=actor, stage=party, status=OUTCOMES[outcome],
        comment=comment, assignment=seat.assignment,
        version=latest_version(record),
    )
    audit.decision_recorded(record, actor, party=party, outcome=outcome, final=False, review=review)
    try:
        completed = seats.complete_seat(seat, actor, threads=threads)
    except seats.SeatError as exc:
        raise OfficeReviewError(str(exc))
    return party, completed


# --- when an office completes --------------------------------------------------------

def office_completed(assignment, actor, threads=0) -> None:
    """
    `assignment` has just completed (`seats._close_if_complete`). For a
    specialist office: settle its clearance, open RDCO's turn once every
    office has cleared (ADR-078 §2), and notify RDCO. Any other party
    completing changes nothing here -- the Adviser's completion is accept &
    route's (IR-261).
    """
    party = str(assignment.party)
    if party not in SPECIALIST_PARTIES:
        return
    record = assignment.record

    finding = _latest_round_has_finding(assignment)
    outcome = ClearanceStatus.NOT_CLEARED if finding else ClearanceStatus.CLEARED
    clearance, _ = RecordClearance.objects.get_or_create(
        record=record, office=party, defaults={"status": outcome},
    )
    clearance.status = outcome
    clearance.reviewed_by = None
    clearance.comment = ""
    clearance.save(update_fields=["status", "reviewed_by", "comment", "updated_at"])

    if not finding:
        routing.hand_back(record, actor, party)

    rdco = RecordAssignment.objects.filter(
        record=record, party=Party.RDCO, state=AssignmentState.ACTIVE,
    ).first()
    _notify(record, actor, party, outcome, rdco, threads=threads)


def _latest_round_has_finding(assignment) -> bool:
    """
    Whether any reviewer's latest review on `assignment` is a finding, which
    only a round from before ADR-078 §6 can hold. A reopened round keeps its
    assignment, so an earlier finding must not outlive the reviewer's new verdict.
    """
    latest: dict = {}
    for reviewer, status in (
        Review.objects.filter(assignment=assignment).order_by("created_at", "pk")
        .values_list("reviewed_by", "status")
    ):
        latest[reviewer] = status
    return ReviewDecision.NEGATIVE_FINDING in latest.values()


def _notify(record, actor, party, outcome, rdco, threads=0):
    from apps.notifications.services import notify_office_completed

    rdco_holders = []
    if rdco is not None:
        rdco_holders = list(
            rdco.seats.filter(state__in=OPEN_SEAT_STATES).select_related("reviewer")
        )
        rdco_holders = [s.reviewer for s in rdco_holders if s.reviewer is not None]
    transaction.on_commit(lambda: notify_office_completed(
        record,
        actor=actor,
        office_label=_label(party),
        outcome_label=str(ClearanceStatus(outcome).label),
        rdco_holding=rdco is not None,
        rdco_holders=rdco_holders,
        threads=threads,
    ))
