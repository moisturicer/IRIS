"""
The Adviser or RDCO decides a record (ADR-032 §2, §3, §11; ADR-021 §12;
IR-270, IR-271).

**A Decision ends a record's review.** The outcomes depend on the record and
on who decides:

- **A Proposal: its Adviser alone** (IR-271): *accept* (`approved`, shown as
  *Accepted*, its resting state) or *reject*. RDCO has no Proposal role, and a
  Proposal is never routed, so the Adviser's seat is the only one it has.
- **A Thesis/Research or Project, by its Adviser**, while their own seat is
  open: *reject* only. The Adviser accepts by sending it to the offices it
  needs, or straight to RDCO (ADR-078).
- **A Thesis/Research or Project, by RDCO**, holding RDCO's seat: *publish*,
  *keep unlisted* (`completed`) or *reject*. Only RDCO publishes (ADR-047 §5),
  and only once every office has cleared it: RDCO is last (ADR-078 §3).

*Reject* is the same act on every record: `rejected`, shown as *Archived*,
terminal.

Accept & send is not a Decision. It is an acceptance that closes
nothing; it shares only the rule that it is refused while a revision request
is open (`revisions.decision_blocked_reason`).

**What a Decision writes, in one transaction:**

1. the decider's own `Review` -- `approved` for every accept, `rejected` for a
   reject -- against the latest version. My Reviews tells *published* from
   *accepted* by the record's status and "this is its latest approval", so no
   outcome is stored twice (IR-268);
2. the decider's seat `done`, and their assignment `completed`. Any other
   unfinished seat on that assignment -- a second RDCO reviewer -- is
   withdrawn;
3. every other active assignment and its unfinished seats `withdrawn`, and
   every open `DocumentRequest` `withdrawn`, the decider's own included. Each
   closed assignment, withdrawn seat and request names the decision in
   `closed_by_decision`, which is the reason ADR-021 §12 asks for. A withdrawn office round leaves
   its `RecordClearance` as it was: a clearance records completed rounds only
   (ADR-032 §4 Amendment);
4. `pipeline_status` -- written here. `lifecycle.apply()` holds only the
   record-owned edges (deletion and restore); entering review
   (`routing.enter_at_adviser()`) and a Decision write the status themselves,
   in the transaction that writes the review state it summarises.

**Before anything is written**, the act refuses, who before what:

- a caller holding no open Adviser or RDCO seat here (403). An Adviser who
  has already accepted & routed is told RDCO decides now; an RDCO member
  without a seat is told to claim it;
- a record not in review (400);
- an unknown outcome, or one that does not fit -- a Proposal is never
  published or kept unlisted, a Thesis or Project is never merely accepted,
  and only RDCO keeps a record unlisted (400);
- a reject with no reason (400);
- an unopened seat (400, "Open the review first", as Clear and Request
  revision refuse);
- an open revision request (400, its explanation);
- a Proposal's *Accept* while the Adviser has an open *Must fix* thread, and
  any outcome with no comment while a *Must fix* thread is open: the comment
  is the reason each open thread closes with (400; ADR-032 §7, IR-874);
- a stale dialog (409). Record detail carries a `token` summarising what the
  decision would close; the client echoes it, and a record that has moved
  since -- a new version, an office routed to, a seat or document request
  opened -- is refused with what the decision would close now, so nobody
  decides into a state they did not see.

Notifications, after commit: the owners once, and the holders of the open
seats the decision withdrew.
"""

from __future__ import annotations

import hashlib
from typing import Optional

from django.db import transaction
from django.utils import timezone

from apps.audit import workflow as audit
from apps.records.embargo import state_payload as embargo_payload
from apps.records.lifecycle import follows_research_rules, type_name_of
from apps.records.versions import latest_version
from core.enums import (
    OPEN_SEAT_STATES,
    PUBLICLY_VISIBLE_STATUSES,
    AssignmentState,
    DocumentRequestState,
    EmbargoState,
    Party,
    PipelineStatus,
    RecordTypeName,
    ResubmissionRequestState,
    ReviewDecision,
    RoleName,
    SeatState,
)
from core.permissions import is_office_member
from core.text_limits import too_long, too_long_message

from . import removal, revisions, routing, seats, threads
from .models import RecordAssignment, Review, ReviewerSeat

ACCEPT = "accept"
PUBLISH = "publish"
KEEP_UNLISTED = "keep_unlisted"
REJECT = "reject"

#: Each outcome: the decider's verdict, and the status it leaves the record in.
OUTCOMES = {
    ACCEPT: (ReviewDecision.APPROVED, PipelineStatus.APPROVED),
    PUBLISH: (ReviewDecision.APPROVED, PipelineStatus.PUBLISHED),
    KEEP_UNLISTED: (ReviewDecision.APPROVED, PipelineStatus.COMPLETED),
    REJECT: (ReviewDecision.REJECTED, PipelineStatus.REJECTED),
}


#: Who may take which outcome on a Thesis/Research or Project, in the order
#: the action bar offers them. Only RDCO publishes or keeps one unlisted (ADR-047 §5).
OUTCOMES_FOR = {
    str(Party.ADVISER): (REJECT,),
    str(Party.RDCO): (PUBLISH, KEEP_UNLISTED, REJECT),
}

#: A Proposal's outcomes: its Adviser alone accepts or rejects it (§2).
PROPOSAL_OUTCOMES = (ACCEPT, REJECT)

#: How the tracker and the notifications name a Decision ("RDCO published the
#: record").
OUTCOME_PHRASE = {
    ACCEPT: "accepted the proposal",
    PUBLISH: "published the record",
    KEEP_UNLISTED: "accepted the record and kept it unlisted",
    REJECT: "rejected the record",
}

#: Each outcome as the decider would say it, for a refusal's message.
OUTCOME_WORDS = {
    ACCEPT: "accept", PUBLISH: "publish", KEEP_UNLISTED: "keep unlisted", REJECT: "reject",
}

#: Who decided, in prose: the owner's notification and the tracker's "RDCO
#: published the record". Structured payloads keep the party's own label.
DECIDER_NAME = {str(Party.ADVISER): "The Adviser", str(Party.RDCO): RoleName.RDCO.value}

_label = seats._label


class DecisionError(Exception):
    """Understood, but not possible as asked. A 400."""


class DecisionRefused(Exception):
    """The caller may not decide this record. A 403."""


class DecisionStale(Exception):
    """The record changed since the caller's dialog read it. A 409."""


# --- which outcomes, for which record ---------------------------------------------------

def _is_proposal(record) -> bool:
    return type_name_of(record) == RecordTypeName.PROPOSAL


def outcomes_for(record, party) -> tuple:
    """
    The outcomes `party` may decide `record` with, in the bar's order.

    An embargoed paper is never published (ADR-052's first 2026-11-04
    amendment, ADR-047 §10): RDCO keeps it unlisted or rejects it, and publishes
    it once the Adviser or RDCO has released the embargo.
    """
    if _is_proposal(record):
        return PROPOSAL_OUTCOMES if party == Party.ADVISER else ()
    allowed = OUTCOMES_FOR.get(str(party), ())
    if record.embargo_state != EmbargoState.RELEASED:
        allowed = tuple(o for o in allowed if o != PUBLISH)
    return allowed


def embargo_refusal(record) -> str:
    """Why an embargoed paper can't be published, as RDCO is told (ADR-047 §10)."""
    until = record.embargoed_until
    dated = f" until {until:%d %b %Y}" if until else ""
    return f"Under embargo{dated}. Release the embargo, then publish."


# --- who decides, as what ------------------------------------------------------------

def _deciding_party(record, user) -> Optional[str]:
    """
    The party `user` may decide `record` as, or None: its Adviser holding the
    open Adviser seat (and not owning the record), or RDCO's seat holder.
    """
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    if routing._seated_adviser(record, user):
        return str(Party.ADVISER)
    # RDCO has no Proposal role (ADR-032 §2), whatever seat it might hold.
    proposal = _is_proposal(record)
    if not proposal and _decider_seat(record, user, Party.RDCO) is not None:
        return str(Party.RDCO)
    return None


def _decider_seat(record, user, party) -> Optional[ReviewerSeat]:
    return (
        ReviewerSeat.objects.select_related("assignment")
        .filter(
            assignment__record=record, assignment__party=party,
            assignment__state=AssignmentState.ACTIVE, reviewer=user,
            state__in=OPEN_SEAT_STATES,
        )
        .first()
    )


def _refusal(record, user) -> str:
    """Why `user`, holding no deciding seat, may not decide: said as usefully as we can."""
    proposal = _is_proposal(record)
    if user is not None and record.adviser_id == getattr(user, "pk", None):
        if record.owners.filter(user=user).exists():
            return "Nobody decides their own submission."
        if proposal:
            return "This proposal is no longer in your review, so there is nothing to decide."
        return (
            "You have already accepted this record and sent it on, "
            "so RDCO decides it once the offices have cleared it."
        )
    if proposal:
        return "Only the proposal's Adviser decides it (ADR-032 §2)."
    if is_office_member(user, Party.RDCO):
        return (
            "Claim this review from RDCO's pool, or be assigned it, before you "
            "decide it."
        )
    return (
        "Only the record's Adviser, holding its review, or RDCO's reviewer may "
        "decide this record."
    )


def _decidable(record) -> bool:
    """In review, and a type a Decision is taken on."""
    return routing.is_in_review(record) and bool(type_name_of(record))


def _require_decidable(record):
    if not _decidable(record):
        raise DecisionError("This record is not in review.")


def _blocked_reason(record, seat) -> Optional[str]:
    """Why the seated decider cannot decide yet, or None."""
    if seat is not None and seat.state == SeatState.ASSIGNED:
        return "Open the review first."
    if seat is not None and seat.assignment.party == Party.RDCO:
        # RDCO is last (ADR-078 §3): it decides once every office has cleared.
        return routing.rdco_wait_reason(record)
    return revisions.decision_blocked_reason(record)


# --- what a decision would close -------------------------------------------------------

def _open_document_requests(record):
    from apps.documents.models import DocumentRequest

    return DocumentRequest.objects.filter(record=record, state=DocumentRequestState.OPEN)


def _closing(record):
    """
    The assignments a decision would close and, for each, the open seats it
    would withdraw: every active assignment but the decider's, plus the
    decider's own when someone else is seated on it too.
    """
    rows = []
    for assignment in (
        RecordAssignment.objects.filter(record=record, state=AssignmentState.ACTIVE)
        .order_by("opened_at", "pk")
    ):
        open_seats = list(
            assignment.seats.filter(state__in=OPEN_SEAT_STATES)
            .select_related("reviewer").order_by("assigned_at", "pk")
        )
        rows.append((assignment, open_seats))
    return rows


def closes_payload(record, decider_seat) -> dict:
    """
    `closes` on record detail and on a 409: what deciding now would end.
    Holders' names go only to the decider, who holds a seat and so may read
    the review (IR-479).
    """
    assignments = []
    for assignment, open_seats in _closing(record):
        others = [s for s in open_seats if s.pk != decider_seat.pk]
        holders = [
            (s.reviewer.get_full_name() or s.reviewer.email) if s.reviewer else "Former reviewer"
            for s in others
        ]
        if assignment.pk == decider_seat.assignment_id and not holders:
            continue  # the decider's own turn, with nobody else on it, simply completes
        assignments.append({
            "party": assignment.party, "label": _label(assignment.party), "holders": holders,
            # What each of them leaves, for the warning beside their name (IR-1226).
            "leaving": [removal.leaving(record, s.reviewer, assignment.party) for s in others if s.reviewer],
        })
    return {
        "assignments": assignments,
        "document_requests": _open_document_requests(record).count(),
        "revision_requests": [
            {"id": r.pk, "party": r.party, "label": _label(r.party), "reason": r.reason}
            for r in revisions.open_requests(record)
        ] if decider_seat.assignment.party == Party.RDCO else [],
        "findings": [
            {"party": r.stage, "label": _label(r.stage), "comment": r.comment}
            for r in record.reviews.filter(status=ReviewDecision.NEGATIVE_FINDING)
        ],
        # The open threads deciding closes, the decider's own drafts included
        # (ADR-032 §7, IR-874).
        "threads": threads.closing_payload(record, decider_seat.reviewer),
    }


def decision_token(record, user=None) -> str:
    """
    A short digest of everything a decision would act on: the latest version,
    every active assignment, every open seat and every open document request,
    the open review threads it would close as `user` sees them (IR-874), and the embargo that decides whether RDCO may publish (ADR-052 §14). Any change to any of
    them changes the token, so a dialog opened before the change is refused
    rather than deciding into it (IR-270, decision 11).
    """
    version = latest_version(record)
    active = sorted(
        RecordAssignment.objects.filter(record=record, state=AssignmentState.ACTIVE)
        .values_list("pk", flat=True)
    )
    open_seats = sorted(
        ReviewerSeat.objects.filter(
            assignment__record=record, assignment__state=AssignmentState.ACTIVE,
            state__in=OPEN_SEAT_STATES,
        ).values_list("pk", "state", "reviewer_id")
    )
    requests = sorted(_open_document_requests(record).values_list("pk", flat=True))
    revision_requests = list(revisions.open_requests(record).values_list("pk", "reason"))
    findings = list(record.reviews.filter(status=ReviewDecision.NEGATIVE_FINDING).order_by("pk").values_list("pk", "comment"))
    embargo = embargo_payload(record)
    open_threads = threads.token_facts(record, user)
    facts = (
        f"{version.pk if version else 0}|{active}|{open_seats}|{requests}|{revision_requests}|{findings}"
        f"|{embargo}|{open_threads}"
    )
    return hashlib.sha256(facts.encode()).hexdigest()[:16]


# --- what record detail tells Paper View ------------------------------------------------

def author_hints(record) -> list[str]:
    """The author's flags, as the routing dialog words them (ADR-032 §3)."""
    return [text for field, _, text in routing._AUTHOR_FLAGS if getattr(record, field, False)]


def decision_flags(record, user) -> dict:
    """
    `decision` on record detail (IR-270): the outcomes the viewer may take, why
    not yet, what deciding would close, the staleness token, and -- for the
    Adviser -- the author's hints the send-to-RDCO dialog shows; for RDCO, the
    embargo that keeps it from publishing (ADR-052 §14 as amended). A
    rendering hint; `decide/` re-checks all of it.
    """
    empty = {
        "party": None, "outcomes": [], "blocked": None, "blocked_outcomes": {},
        "reason_required": False, "closes": None,
        "token": None, "author_hints": [], "embargo": None, "ip_in_application": [],
    }
    if not _decidable(record):
        return empty
    party = _deciding_party(record, user)
    if party is None:
        return empty
    seat = _decider_seat(record, user, party)
    # The hints say which offices the author thought were needed: a question
    # for the Adviser sending it to RDCO, which a Proposal never is.
    routable = follows_research_rules(type_name_of(record))
    return {
        "party": party,
        # RDCO's *publish* is offered while the paper is embargoed, so the
        # screen can show it and say why it waits (IR-1139); `decide/` still
        # refuses it through `outcomes_for` (ADR-052 decision 14).
        "outcomes": list(_offered_outcomes(record, party)),
        "blocked": _blocked_reason(record, seat),
        # An outcome alone held back, when the rest are not (IR-874).
        "blocked_outcomes": _blocked_outcomes(record, party),
        # A Decision now closes an open Must fix, so it needs a comment.
        "reason_required": threads.decision_needs_reason(record, user),
        "closes": closes_payload(record, seat),
        "token": decision_token(record, user),
        "author_hints": author_hints(record) if party == Party.ADVISER and routable else [],
        "embargo": embargo_payload(record) if party == Party.RDCO else None,
        # RDCO is warned, never stopped, before publishing a paper whose IP
        # document is still in application: publishing first can cost an
        # invention its novelty (IR-1356, ADR-077 decision 7).
        "ip_in_application": _ip_in_application(record) if party == Party.RDCO else [],
    }


def _ip_in_application(record) -> list[str]:
    from apps.documents.ip_documents import in_application

    return in_application(record)


def _embargo_holds_publish(record, party) -> bool:
    """RDCO could publish this paper but for its embargo (ADR-052 decision 14)."""
    return (
        not _is_proposal(record)
        and PUBLISH in OUTCOMES_FOR.get(str(party), ())
        and record.embargo_state != EmbargoState.RELEASED
    )


def _offered_outcomes(record, party) -> tuple:
    """
    What record detail offers: `outcomes_for`, plus RDCO's *publish* while an
    embargo holds it, which `_blocked_outcomes` then names (IR-1139). An offer
    is a rendering hint; `decide/` checks `outcomes_for` alone.
    """
    if _embargo_holds_publish(record, party):
        return OUTCOMES_FOR[str(party)]
    return outcomes_for(record, party)


def _blocked_outcomes(record, party) -> dict:
    """
    The outcomes held back while the rest are not: a Proposal's *Accept*, by
    the Adviser's own open *Must fix* (ADR-032 §7, IR-874), and RDCO's
    *publish* on an embargoed paper, with the words `decide/` refuses it with
    (IR-1139). *Reject* never is.
    """
    if party == Party.ADVISER and _is_proposal(record):
        reason = threads.approval_blocked_reason(record, Party.ADVISER)
        if reason:
            return {ACCEPT: reason}
    if _embargo_holds_publish(record, party):
        return {PUBLISH: embargo_refusal(record)}
    return {}


# --- the act ------------------------------------------------------------------------------

def _close_assignment(assignment, actor, now, review, state):
    assignment.state = state
    assignment.closed_by = actor
    assignment.closed_at = now
    assignment.closed_by_decision = review
    assignment.save(update_fields=["state", "closed_by", "closed_at", "closed_by_decision"])


@transaction.atomic
def decide(record, actor, *, outcome, comment="", token=None, thread_count=0) -> Review:
    """
    Decide `record` as the caller's party. Returns the decider's `Review`.
    Raises `DecisionRefused` (403), `DecisionError` (400) or `DecisionStale`
    (409), writing nothing.
    """
    record = routing._locked(record)
    # And every active assignment: a claim or an *Add reviewer* locks only its
    # assignment, not the record, so without this one could land between the
    # token check and the closing below and leave an open seat behind on a
    # withdrawn turn. Everything else that opens work here -- routing, a
    # revision request, a document request -- locks the record.
    list(
        RecordAssignment.objects.select_for_update()
        .filter(record=record, state=AssignmentState.ACTIVE)
    )
    party = _deciding_party(record, actor)
    if party is None:
        raise DecisionRefused(_refusal(record, actor))
    _require_decidable(record)

    allowed = outcomes_for(record, party)
    if not isinstance(outcome, str) or outcome not in OUTCOMES:
        choices = " or ".join(OUTCOME_WORDS[o] for o in allowed)
        raise DecisionError(f"Choose to {choices}.")
    if outcome not in allowed:
        if outcome == PUBLISH and party == Party.RDCO and not _is_proposal(record):
            raise DecisionError(embargo_refusal(record))
        if _is_proposal(record):
            raise DecisionError(
                "A Proposal is accepted or rejected, never published or kept unlisted "
                "(ADR-032 §2)."
            )
        if outcome == ACCEPT:
            raise DecisionError(
                "A Thesis or Project is accepted by publishing it, keeping it unlisted "
                "or sending it to RDCO, never left merely accepted."
            )
        raise DecisionError(
            "Only RDCO publishes a Thesis/Research or Project or keeps it unlisted. "
            "Accept it by sending it to RDCO (ADR-047)."
        )
    comment = comment.strip() if isinstance(comment, str) else ""
    if outcome == REJECT and not comment:
        raise DecisionError("Say why the record is rejected. The owner reads it as written.")
    if too_long(comment):
        raise DecisionError(too_long_message("A decision comment"))

    seat = _decider_seat(record, actor, party)
    blocked = _blocked_reason(record, seat) or _blocked_outcomes(record, party).get(outcome)
    if blocked:
        raise DecisionError(blocked)
    if not comment and threads.decision_needs_reason(record, actor):
        raise DecisionError(
            "Say why you're deciding while Must fix threads are open. Each one closes "
            "with your reason."
        )
    if not isinstance(token, str) or not token:
        raise DecisionError("Reload the record and decide again.")
    if token != decision_token(record, actor):
        raise DecisionStale(
            "This record changed while you were deciding. Check what deciding "
            "would now close, then decide again."
        )

    verdict, new_status = OUTCOMES[outcome]
    review = Review.objects.create(
        record=record, reviewed_by=actor, stage=party, status=verdict,
        comment=comment, assignment=seat.assignment, version=latest_version(record),
    )
    audit.decision_recorded(record, actor, party=party, outcome=outcome, final=True, review=review)

    # Seats are closed here rather than through `seats.complete_seat()` and
    # `seats.withdraw()`: those run the office completion rule and its
    # notices, which must not fire on a record the Decision is ending, and
    # `withdraw()` is a coordinator's act with a coordinator's checks.
    now = timezone.now()
    cut_off = []  # reviewers whose open seat the decision withdrew
    dropped = []  # (reviewer, party) whose unsent drafts go with that seat (IR-1226)
    for assignment, open_seats in _closing(record):
        own = assignment.pk == seat.assignment_id
        others = [s for s in open_seats if s.pk != seat.pk]
        ReviewerSeat.objects.filter(pk__in=[s.pk for s in others]).update(
            state=SeatState.WITHDRAWN, closed_by_decision=review,
        )
        cut_off.extend(s.reviewer for s in others if s.reviewer is not None)
        dropped.extend((s.reviewer, assignment.party) for s in others if s.reviewer is not None)
        _close_assignment(
            assignment, actor, now, review,
            AssignmentState.COMPLETED if own else AssignmentState.WITHDRAWN,
        )
        audit.assignment_closed(
            assignment, actor, how=audit.COMPLETED if own else audit.CLOSED_BY_DECISION,
            decision=review, withdrawn_seats=[s.pk for s in others],
        )
    ReviewerSeat.objects.filter(pk=seat.pk).update(state=SeatState.DONE, done_at=now)
    # The other reviewers' unsent drafts go with their seats (IR-1226); the
    # decider's stay theirs, sent with *Finish review*.
    for reviewer, cut_party in dropped:
        removal.discard_drafts(record, reviewer, cut_party)

    requests = list(_open_document_requests(record).select_for_update())
    for request in requests:
        request.state = DocumentRequestState.WITHDRAWN
        request.closed_at = now
        request.closed_by_decision = review
        request.save(update_fields=["state", "closed_at", "closed_by_decision"])
        audit.document_request_withdrawn(request, actor, closed_by=audit.BY_DECISION)

    closed_revisions = list(revisions.open_requests(record).select_for_update())
    for request in closed_revisions:
        request.state = ResubmissionRequestState.WITHDRAWN
        request.resolved_at = now
        request.resolved_by = actor
        request.closed_by_decision = review
        request.save(update_fields=["state", "resolved_at", "resolved_by", "closed_by_decision"])
        audit.revision_request_withdrawn(request, actor, closed_by=audit.BY_DECISION)
    if closed_revisions:
        from apps.records.versions import restore_submitted_manuscript

        restore_submitted_manuscript(record)

    # Every open thread closes, named by the Decision and its reason (ADR-032
    # §7, IR-874). The decider's drafts were sent first, by Finish review.
    threads.close_by_decision(record, actor, review, reason=comment)

    # The one status write of a Decision (module note, point 4).
    record.pipeline_status = new_status
    record.save(update_fields=["pipeline_status", "updated_at"])
    if new_status in PUBLICLY_VISIBLE_STATUSES:
        from apps.ai.tasks import send_to_ai_on_commit

        audit.published(record, actor, party=party)
        # Publishing opens the disclosure gate (ADR-052 as amended, IR-1252).
        send_to_ai_on_commit(record.pk)

    _notify(record, actor, party, outcome, review, closed_requests=len(requests), cut_off=cut_off,
            closed_revisions=[{"id": r.pk, "label": _label(r.party)} for r in closed_revisions],
            threads=thread_count)
    return review


def withdrawn_by_label(review) -> str:
    """
    How the tracker names the Decision that closed something: "RDCO published
    the record". *Published* is told from *kept unlisted* by the record's
    status, the rule My Reviews uses (ADR-032 §9 Amendment), so the two always
    agree. A paper RDCO published later from Unlisted (IR-878) was kept
    unlisted by its Decision, and its `UnlistedPublication` says so.
    """
    from apps.records.unlisted import was_published_from_unlisted

    record = review.record
    outcome = (
        REJECT if review.status == ReviewDecision.REJECTED
        else ACCEPT if _is_proposal(record)
        else PUBLISH if (
            record.pipeline_status == PipelineStatus.PUBLISHED
            and not was_published_from_unlisted(record)
        )
        else KEEP_UNLISTED
    )
    return f"{DECIDER_NAME[str(review.stage)]} {OUTCOME_PHRASE[outcome]}"


def _notify(record, actor, party, outcome, review, *, closed_requests, cut_off, closed_revisions,
            threads=0):
    from apps.notifications.services import notify_decided

    transaction.on_commit(lambda: notify_decided(
        record,
        actor=actor,
        decided_by=DECIDER_NAME[party],
        outcome=outcome,
        reason=review.comment,
        closed_requests=closed_requests,
        cut_off=cut_off,
        closed_revisions=closed_revisions,
        threads=threads,
    ))
