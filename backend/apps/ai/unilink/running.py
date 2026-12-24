"""A submission's run in the worker: read it, find what is missing, then match it (IR-1454).

The person can close the page: everything is in the submission's state. Deleting an
idea, or letting it time out, stops its run before the next paid call. A Proposal's
reading isn't the submission's: it is saved for the Proposal and matched with others,
so it is finished as long as the Proposal is open.
"""

from __future__ import annotations

import logging
from datetime import timedelta
from functools import partial

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.ai.admission import scope
from apps.ai.models import MatchRun, UniLinkSubmission, WorkProfile
from apps.ai.models.unilink import StepState

from . import profiles
from .formats import BUSY, NO_LONGER_ALLOWED, StepFailed
from .matching import find_matches, link_papers, similar_projects
from .prompts import PROMPT_VERSION
from .reading import STEP as READ_STEP
from .service import analyse
from .submissions import OPEN_STATES, State
from .types import Work

logger = logging.getLogger(__name__)

#: Longer than any one step, retries included.
RUN_TIMEOUT = timedelta(minutes=30)
#: Waiting behind an indexing backlog is not a dead worker.
QUEUE_TIMEOUT = timedelta(hours=3)

TIMED_OUT = "timed_out"


def run(submission_id, *, last_try: bool = True) -> bool:
    """Work on one queued submission. ``False`` means it is queued again, for later."""
    if not settings.AI_UNILINK_ENABLED or not _advance(submission_id, State.QUEUED, State.EXTRACTING):
        return True
    submission = UniLinkSubmission.objects.filter(pk=submission_id).first()
    if submission is None:
        return True
    try:
        read = _read_proposal if submission.proposal_id else _read_text
        profile = read(submission)
        if _advance(submission_id, State.EXTRACTING, State.MATCHING):
            _match(submission, profile)
            _advance(submission_id, State.MATCHING, State.DONE)
    except StepFailed as exc:
        if exc.reason == BUSY and not last_try and _requeue(submission_id):
            return False
        _fail(submission_id, exc.reason)
    except Exception:
        # Deleted while a step was saving: there is nothing left to fail.
        if UniLinkSubmission.objects.filter(pk=submission_id).exists():
            _fail(submission_id, profiles.UNEXPECTED)
            raise
        logger.info("UniLink submission %s was deleted while it ran", submission_id)
    return True


def _advance(submission_id, now: State, then: State) -> bool:
    """Move it on. ``False`` when it was deleted, ended or taken by another worker."""
    return bool(UniLinkSubmission.objects.filter(pk=submission_id, state=now).update(
        state=then, updated_at=timezone.now()))


def _requeue(submission_id) -> bool:
    return bool(_open(submission_id).update(state=State.QUEUED, updated_at=timezone.now()))


def _fail(submission_id, reason: str) -> None:
    if _open(submission_id).update(state=State.FAILED, reason=reason, updated_at=timezone.now()):
        logger.warning("UniLink submission %s failed: %s", submission_id, reason)


def _open(submission_id):
    return UniLinkSubmission.objects.filter(pk=submission_id, state__in=OPEN_STATES)


def _keep_alive(submission_id) -> bool:
    """Asked before every send: note that the run is alive. ``False`` once it was deleted or ended."""
    return bool(_open(submission_id).update(updated_at=timezone.now()))


# -- reading -------------------------------------------------------------------


def _read_proposal(submission: UniLinkSubmission) -> WorkProfile:
    """The Proposal's own saved reading, made now if it has none. It is read once, whoever asks."""
    result = profiles.build(submission.proposal_id)
    if result.outcome == profiles.Outcome.IN_PROGRESS:
        raise StepFailed(READ_STEP, BUSY)
    if result.outcome == profiles.Outcome.NOT_ALLOWED:
        raise StepFailed(READ_STEP, NO_LONGER_ALLOWED)
    if result.outcome == profiles.Outcome.FAILED:
        raise StepFailed(READ_STEP, result.reason)
    if result.outcome == profiles.Outcome.SAVED:
        # Read here first, so the job that would have told other teams found it taken.
        from apps.ai.tasks import index_work_profile, match_open_proposal

        index_work_profile.delay(submission.proposal_id)
        match_open_proposal.delay(submission.proposal_id)
    profile = WorkProfile.objects.filter(
        proposal_id=submission.proposal_id, state=StepState.DONE).order_by("-pk").first()
    if profile is None:
        raise StepFailed(READ_STEP, NO_LONGER_ALLOWED)
    return profile


def _read_text(submission: UniLinkSubmission) -> WorkProfile:
    saved = submission.profiles.filter(state=StepState.DONE).first()
    if saved:
        return saved
    usage: dict = {}
    work = Work(submission.title, submission.text).without_emails()
    still_open, run_key = partial(_keep_alive, submission.pk), f"unilink-submission:{submission.pk}"
    with scope.run(scope.new_run(run_key)):
        similar = similar_projects(submission.owner, work.title, work.text, still_open=still_open)
    analysis = analyse(
        submission.owner_id, work, similar, run_key=run_key, usage=usage, still_open=still_open)
    with transaction.atomic():
        # Locked, so a delete at this moment leaves nothing behind.
        if not _open(submission.pk).select_for_update().first():
            raise StepFailed(READ_STEP, NO_LONGER_ALLOWED)
        profile = WorkProfile.objects.create(
            submission=submission, text_hash=work.text_hash,
            problem=analysis.reading.problem_plain, model_name=usage[READ_STEP]["model"][:100],
            prompt_version=str(PROMPT_VERSION), usage=usage, state=StepState.DONE,
        )
        profiles.save_items(profile, list(profiles.offers_and_needs(analysis)))
    return profile


# -- matching ------------------------------------------------------------------


def _match(submission: UniLinkSubmission, profile: WorkProfile) -> None:
    """Find teams, then papers. If only the papers fail, the teams found are still shown."""
    asked = {"user": submission.owner, "submission": submission,
             "still_open": partial(_keep_alive, submission.pk)}
    # A retry doesn't pay for the same search twice.
    if not submission.runs.filter(profile=profile, state=StepState.DONE).exists():
        find_matches(profile, **asked)
    link_papers(profile, **asked)


# -- ending what died ----------------------------------------------------------


def expire_stuck() -> int:
    """End every run whose worker died, with a reason."""
    now = timezone.now()
    ended = {"state": State.FAILED, "reason": TIMED_OUT, "updated_at": now}
    since = now - RUN_TIMEOUT
    count = UniLinkSubmission.objects.filter(
        Q(state__in=[State.EXTRACTING, State.MATCHING], updated_at__lt=since)
        | Q(state=State.QUEUED, updated_at__lt=now - QUEUE_TIMEOUT)).update(**ended)
    MatchRun.objects.filter(
        state__in=[StepState.QUEUED, StepState.RUNNING], updated_at__lt=since,
    ).exclude(submission__state__in=OPEN_STATES).update(**ended)
    return count
