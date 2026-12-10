"""
The owner answers the open revision requests with a new version (ADR-032 §5
and its 2026-10-08 and 2026-10-29 Amendments; IR-273, IR-632).

**This is ADR-003's contribution on the new model.** One act, by an owner of
a record on the new model with at least one revision request open, that has
changed since the newest request:

1. writes the record's next version through `versions.write_version`, the one
   writer (IR-416). A metadata-only version names the same manuscript as the
   version before it;
2. resolves every open request as `resubmitted` (ADR-021 §11);
3. resets clearances by the resubmission policy (ADR-004, IR-137):
   `CLEARANCE_AWARE`, the default, resets only the requesting parties'; the
   comparison arm `RESTART_ALL` resets every one. **The arms differ only in
   which offices reset and review again**, so seats and assignments below
   follow the reset rather than reading the policy;
4. returns the finished seats of every party that reviews again to
   `in_review`: the requesting parties, and under `RESTART_ALL` every reset
   office that had completed, whose assignment reopens with the same seats
   (IR-632). Their reviewers review the new version, in parallel. Under
   `CLEARANCE_AWARE` every other party's seats, and the Adviser's and RDCO's,
   are untouched, so if RDCO asked only RDCO looks again, and if the Adviser
   asked only the Adviser does. An office still reviewing keeps its seats
   under both policies: it has nothing to redo;
5. records the resubmission on the record (IR-139), so
   `clearance_state.is_preserved` tells a surviving clearance from a reset
   one.

Nothing is deleted: every round stays visible as a version in the timeline.

**A revised manuscript is extracted here, not on upload.** Until the version
is submitted, reviewers are served the latest version's manuscript, so the
chunks Ask IRIS and Paper Chat answer from must stay that file's too
(`versions.manuscript_awaits_submission`). A metadata-only version re-extracts
nothing.

**Every open *Must fix* thread of a requesting party needs an answer first**
-- *Addressed* or *Declined* (ADR-032 §7, 2026-11-04 as corrected; IR-874,
`threads.new_version_blocked_reason`).

**What counts as a change** (`unchanged_reason`): a manuscript other than the
latest version's, a supporting document an owner uploaded since the newest
request, or a detail edited since then (`Record.details_edited_at`).

The requesting parties' reviewers are told, after commit.

**Nothing after the commit can report a saved version as failed** (IR-1049).
Every step queued for after it -- the manuscript's read, its review text, the
threads' placement and the notices -- runs with `robust=True`: a step that
raises is logged and the rest still run. A send that fails is not lost: the
manuscript's read is marked failed for Publish's Retry or
`reextract_manuscripts`, a review text is sent again when the comparison is
opened, and the threads are placed here instead (`_place_threads`).
"""

from __future__ import annotations

import logging
from typing import Optional

from django.db import transaction
from django.utils import timezone

from apps.audit import workflow as audit
from apps.records import lifecycle
from apps.records.services import queue_manuscript_extraction
from apps.records.versions import (
    latest_version,
    restore_submitted_manuscript,
    stored_manuscript_unsubmitted,
    write_version,
)
from core.enums import (
    OPEN_SEAT_STATES,
    AssignmentState,
    ClearanceStatus,
    ResubmissionRequestState,
    SeatState,
    VersionCause,
)
from core.permissions import is_record_owner

from . import revisions, routing
from . import response_letter
from .threads import new_version_blocked_reason
from .models import RecordAssignment, RecordClearance, ResubmissionRequest, ReviewerSeat

logger = logging.getLogger(__name__)

_label = revisions._label


def _place_threads(record_id):
    """Queue the threads' placement; with the queue down, place them here (IR-1049).
    Placing is idempotent, so a later reading placing them again is harmless."""
    from .tasks import place_review_threads

    try:
        place_review_threads.delay(record_id)
    except Exception:
        logger.exception("record %s: placing review threads here, the queue is down", record_id)
        place_review_threads(record_id)


class NewVersionError(Exception):
    """Understood, but not possible as asked. A 400."""


class NewVersionRefused(Exception):
    """The caller may not submit a new version of this record. A 403."""


def _parties(requests) -> list[str]:
    """The parties that asked, in the tracker's order."""
    asked = {r.party for r in requests}
    return [p for p in revisions.ASKING_PARTIES if p in asked]


# --- what a version would do ---------------------------------------------------------

def unchanged_reason(record, requests) -> Optional[str]:
    """Why a new version would answer none of `requests` now, or None (module note)."""
    from apps.documents.models import RecordUpload

    since = max(r.created_at for r in requests)
    if latest_version(record) is None or stored_manuscript_unsubmitted(record):
        return None
    if record.details_edited_at is not None and record.details_edited_at > since:
        return None
    if RecordUpload.objects.filter(
        record=record, created_at__gt=since, uploaded_by__owned_records__record=record,
    ).exists() or RecordUpload.objects.filter(record=record).held().exists():
        return None
    who = revisions.join_labels([_label(p) for p in _parties(requests)])
    return (
        f"Nothing has changed since {who} asked for a revision. Upload a revised "
        f"manuscript or a supporting document, or edit the record's details, "
        f"then submit the new version."
    )


def _reset_offices(record, parties) -> list[str]:
    """The offices whose clearance this version resets, by the policy (module note)."""
    rows = RecordClearance.objects.filter(record=record)
    if lifecycle.resubmission_policy() is not lifecycle.ResubmissionPolicy.RESTART_ALL:
        rows = rows.filter(office__in=parties)
    return list(rows.values_list("office", flat=True))


def _reopened_assignments(record, parties, reset) -> list:
    """
    The completed assignments of the reset offices: under
    `RESTART_ALL` they review the new version too (ADR-032 §5, IR-632
    amendment). Each office's latest assignment, and only when it completed:
    one still active has nothing to redo, and a withdrawn one was not
    reviewing. Under `CLEARANCE_AWARE` the reset offices are the requesting
    parties, so this is empty without reading the policy.
    """
    reopened = []
    for office in reset:
        # A requesting office normally still holds the record. One whose
        # finding became its request (ADR-078 §6) had completed, so its round
        # reopens too, with the same reviewers.
        latest = RecordAssignment.objects.filter(record=record, party=office).order_by("-pk").first()
        if latest is not None and latest.state == AssignmentState.COMPLETED:
            reopened.append(latest)
    return reopened


def _rereview(parties, reopened) -> list[str]:
    """Every party that reviews the new version, in the tracker's order."""
    again = set(parties) | {str(a.party) for a in reopened}
    return [p for p in revisions.ASKING_PARTIES if p in again]


def _kept_offices(record, reset) -> list[str]:
    """The offices whose `cleared` clearance a version resetting `reset` keeps."""
    return list(
        RecordClearance.objects.filter(record=record, status=ClearanceStatus.CLEARED)
        .exclude(office__in=reset).order_by("office").values_list("office", flat=True)
    )


def unsent(record) -> dict:
    """
    What the owner has changed that no version carries yet (IR-1318), so the
    Documents tab can mark it *not yet submitted*: a revised manuscript, edited
    details, and every upload still held (ADR-022 Amendment 8, IR-1322), which
    the next send carries.
    """
    from apps.documents.models import RecordUpload

    latest = latest_version(record)
    if latest is None:
        return {"manuscript": False, "details": False, "uploads": []}
    uploads = (
        RecordUpload.objects.filter(record=record).held()
        .select_related("slot").order_by("created_at", "pk")
    )
    return {
        "manuscript": stored_manuscript_unsubmitted(record),
        "details": record.details_edited_at is not None and record.details_edited_at > latest.created_at,
        "uploads": [{"id": u.pk, "label": u.slot.name} for u in uploads],
    }


def new_version_hint(record, user) -> Optional[dict]:
    """
    What record detail tells an owner about the version they would submit
    (IR-273), for the confirmation that names who reviews it. None for
    anyone else, or with no request open. A rendering hint; the endpoint
    re-checks all of it.

    - `number`: the version it would be;
    - `rereview`: the parties that review it: those that asked, and under
      `RESTART_ALL` the completed offices it reopens;
    - `kept`: the offices whose `cleared` clearance it keeps;
    - `blocked`: why it cannot be submitted yet;
    - `letter`: the response to reviewers it would carry (IR-876);
    - `unsent`: what it would carry that no version does yet (IR-1318).
    """
    if not routing.is_in_review(record) or not is_record_owner(user, record):
        return None
    requests = list(revisions.open_requests(record))
    if not requests:
        return None
    parties = _parties(requests)
    reset = set(_reset_offices(record, parties))
    rereview = _rereview(parties, _reopened_assignments(record, parties, reset))
    latest = latest_version(record)
    kept = _kept_offices(record, reset)
    return {
        "number": (latest.number if latest else 0) + 1,
        "rereview": [_label(p) for p in rereview],
        "kept": [_label(o) for o in kept],
        "blocked": unchanged_reason(record, requests) or new_version_blocked_reason(record, requests),
        "letter": response_letter.assemble(record, requests),
        "unsent": unsent(record),
    }


# --- the acts -------------------------------------------------------------------------

@transaction.atomic
def discard_revised_manuscript(record, actor):
    """
    Throw away the revised manuscript an owner uploaded and has not yet
    submitted (IR-1047), so the record's manuscript is the latest version's
    again. The same restore a withdrawn last request runs
    (`versions.restore_submitted_manuscript`), asked for by the owner instead.

    Who comes first, then what, as in `submit_new_version`: a caller who is
    not an owner is a 403 whatever the record's state. Only while a revision is
    asked for, and only when the stored manuscript is not the latest
    version's; otherwise a 400 that says which.

    Nothing else moves. The file stays in storage, as every manuscript file
    does. Reviewers never read the upload (`versions.served_manuscript`), so
    nobody is notified, and their chunks were never replaced
    (`versions.manuscript_awaits_submission`). Details the owner edited and
    documents they uploaded are untouched: they are saved as they are made.
    """
    record = routing._locked(record)
    if not is_record_owner(actor, record):
        raise NewVersionRefused("Only an owner of this record may discard its revised manuscript.")
    if not routing.is_in_review(record) or not revisions.open_requests(record).exists():
        raise NewVersionError(
            "No reviewer has asked for a revision, so there is no revised manuscript to discard."
        )
    if not stored_manuscript_unsubmitted(record):
        raise NewVersionError("There is no unsent revised manuscript to discard.")
    discarded = record.manuscript_revision
    restore_submitted_manuscript(record)
    audit.revision_draft_discarded(record, actor, discarded_revision=discarded)


@transaction.atomic
def submit_new_version(record, actor):
    """
    Submit `record`'s next version, answering every open revision request
    (module note). Who comes first, then what: a caller who is not an owner is
    a 403 whatever state the record is in.
    """
    record = routing._locked(record)
    if not is_record_owner(actor, record):
        raise NewVersionRefused("Only an owner of this record may submit a new version of it.")
    if not routing.is_in_review(record):
        raise NewVersionError("This record is not in review.")
    # Read before anything is written, so a misconfigured policy refuses this
    # version cleanly instead of halfway through it (IR-137).
    lifecycle.resubmission_policy()
    requests = list(revisions.open_requests(record))
    if not requests:
        raise NewVersionError(
            "No reviewer has asked for a revision, so there is nothing for a new "
            "version to answer."
        )
    blocked = unchanged_reason(record, requests) or new_version_blocked_reason(record, requests)
    if blocked:
        raise NewVersionError(blocked)
    if stored_manuscript_unsubmitted(record):
        # The file was accepted while the owner could read a particular set of
        # Records. Recheck that set at the actual version boundary as well.
        from apps.records.duplicates import enforce_exact, lock_digest

        lock_digest(record.manuscript_sha256)
        enforce_exact(actor, record.pk, record.manuscript_sha256)

    parties = _parties(requests)
    reset = _reset_offices(record, parties)
    reopened = _reopened_assignments(record, parties, reset)
    rereview = _rereview(parties, reopened)
    # Read before the reset: the offices whose `cleared` clearance this version
    # keeps -- ADR-003's contribution, counted per office (IR-144).
    preserved = _kept_offices(record, reset)
    now = timezone.now()

    previous = latest_version(record)
    # Every held upload goes with this version, so it names them, and they
    # answer what they answer (ADR-022 Amendment 8, point 4; IR-1322).
    from apps.documents.requests import send_held_uploads

    send_held_uploads(record, actor)
    version = write_version(record, actor, VersionCause.REVISION)
    # Frozen before the requests resolve, from the same open threads the
    # owner was shown (ADR-032 §7, IR-876).
    response_letter.freeze(version, requests)
    # A metadata-only Version shares its reading, so nothing will be read:
    # place the threads now too (ADR-032 §7, IR-876).
    transaction.on_commit(lambda: _place_threads(record.pk), robust=True)
    if (version.manuscript.name or None) != (previous.manuscript.name or None):
        # The revised manuscript waited for this version to be extracted
        # (`versions.manuscript_awaits_submission`); now it is the one
        # reviewers are served, so it is the one Ask IRIS answers from.
        queue_manuscript_extraction(record)
    ResubmissionRequest.objects.filter(pk__in=[r.pk for r in requests]).update(
        state=ResubmissionRequestState.RESUBMITTED, resolved_by=actor, resolved_at=now,
    )
    # Resolved is final (ADR-069, IR-1075): stamp every notification whose task
    # has ended *before* the rows below reopen, or the reopening would undo it.
    from apps.notifications.settling import settle_record

    settle_record(record)
    # Recorded before the reset, so every reset row is dated after it and
    # never reads as preserved (`clearance_state.is_preserved`).
    record.resubmission_count = (record.resubmission_count or 0) + 1
    record.last_resubmitted_at = now
    record.save(update_fields=["resubmission_count", "last_resubmitted_at", "updated_at"])
    RecordClearance.objects.filter(record=record, office__in=reset).update(
        **lifecycle.clearance_reset_fields()
    )
    # A reopened office keeps its seats, so its same reviewers look again
    # (ADR-032 §5, IR-632 amendment).
    RecordAssignment.objects.filter(pk__in=[a.pk for a in reopened]).update(
        state=AssignmentState.ACTIVE, closed_by=None, closed_at=None,
    )
    # The seats of every party reviewing again, on the assignments now active.
    requesting_seats = ReviewerSeat.objects.filter(
        assignment__record=record, assignment__party__in=rereview,
        assignment__state=AssignmentState.ACTIVE,
    )
    requesting_seats.filter(state=SeatState.DONE).update(state=SeatState.IN_REVIEW, done_at=None)
    from .deadlines import start_clock

    # Every assignment that reopens gets a fresh due date (ADR-043 §5): the
    # requesting parties', and under `RESTART_ALL` each reopened office's, so
    # the arms differ in nothing but who reviews again (IR-869). An office
    # still reviewing reopened nothing and keeps its date.
    for assignment in RecordAssignment.objects.select_for_update().filter(
        record=record, party__in=rereview, state=AssignmentState.ACTIVE,
    ):
        start_clock(assignment, now)
        assignment.save(update_fields=[
            "due_at", "original_due_at", "clock_started_at", "document_pause_started_at",
        ])
    audit.resubmitted(
        record, actor, version=version, policy=lifecycle.resubmission_policy().value,
        requests=[r.pk for r in requests], rereview_parties=rereview,
        reset_parties=reset, preserved_parties=preserved,
    )

    # Which policy was active, per resubmission
    # (IR-137, ADR-004's documentation requirement).
    logger.info(
        "record %s: v%s submitted under %s policy; %s review again",
        record.pk, version.number, lifecycle.resubmission_policy().value, ", ".join(rereview),
    )

    reviewers = list({
        seat.reviewer for seat in requesting_seats.filter(
            state__in=OPEN_SEAT_STATES, reviewer__isnull=False,
        ).select_related("reviewer")
    })
    from apps.notifications.services import notify_new_version

    seat_ids = {}
    for seat in requesting_seats.filter(
        state__in=OPEN_SEAT_STATES, reviewer__isnull=False,
    ).order_by("pk"):
        seat_ids.setdefault(seat.reviewer_id, seat.pk)

    who = revisions.join_labels([_label(p) for p in parties])
    transaction.on_commit(lambda: notify_new_version(
        record, version, submitted_by=actor, reviewers=reviewers, asked_by=who,
        seat_ids=seat_ids,
    ), robust=True)
    return version
