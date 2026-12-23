"""A submission's run in the worker: read it, find what is missing, then match it (IR-1454).

The person can close the page: everything is in the submission's state. Each step
starts only while the submission is there and still being worked on, so deleting it
or letting it time out stops the run before its next paid call.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.ai.models import MatchRun, ProfileItem, UniLinkSubmission, WorkProfile
from apps.ai.models.unilink import StepState

from . import profiles
from .formats import BUSY, NO_LONGER_ALLOWED, StepFailed
from .prompts import PROMPT_VERSION
from .reading import STEP as READ_STEP
from .service import analyse
from .submissions import OPEN_STATES, State
from .types import Work

logger = logging.getLogger(__name__)

#: Longer than any one step, retries included.
RUN_TIMEOUT = timedelta(minutes=30)

TIMED_OUT = "timed_out"
UNEXPECTED = "unexpected_error"
#: Until IR-1456 is merged: the gaps are shown, and no match was looked for.
MATCHING_UNAVAILABLE = "matching_unavailable"


def run(submission_id, *, last_try: bool = True) -> bool:
    """Work on one queued submission. ``False`` means it is queued again, for later."""
    if not settings.AI_UNILINK_ENABLED or not _advance(submission_id, State.QUEUED, State.EXTRACTING):
        return True
    submission = UniLinkSubmission.objects.filter(pk=submission_id).first()
    if submission is None:
        return True
    try:
        read = _read_proposal if submission.proposal_id else _read_text
        read(submission)
        if _advance(submission_id, State.EXTRACTING, State.MATCHING):
            raise StepFailed("match", MATCHING_UNAVAILABLE)
    except StepFailed as exc:
        if exc.reason == BUSY and not last_try and _requeue(submission_id):
            return False
        _fail(submission_id, exc.reason)
    except Exception:
        _fail(submission_id, UNEXPECTED)
        raise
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


def _still_open(submission_id) -> bool:
    """Asked before every send. It also shows the run is alive, so it isn't timed out."""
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
    analysis = analyse(
        submission.owner_id, Work(submission.title, submission.text),
        run_key=f"unilink-submission:{submission.pk}", usage=usage,
        still_open=lambda: _still_open(submission.pk),
    )
    with transaction.atomic():
        # Locked, so a delete at this moment leaves nothing behind.
        if not _open(submission.pk).select_for_update().first():
            raise StepFailed(READ_STEP, NO_LONGER_ALLOWED)
        profile = WorkProfile.objects.create(
            submission=submission, text_hash=hashlib.sha256(
                f"{submission.title}\n\n{submission.text}".encode()).hexdigest(),
            problem=analysis.reading.problem_plain, model_name=usage[READ_STEP]["model"][:100],
            prompt_version=str(PROMPT_VERSION), usage=usage, state=StepState.DONE,
        )
        items = list(profiles.offers_and_needs(analysis))
        for position, item in enumerate(items):
            item.profile, item.position = profile, position
        ProfileItem.objects.bulk_create(items)
    return profile


# -- ending what died ----------------------------------------------------------


def expire_stuck() -> int:
    """End every run nothing has touched for `RUN_TIMEOUT`, with a reason."""
    ended = {"state": State.FAILED, "reason": TIMED_OUT, "updated_at": timezone.now()}
    since = timezone.now() - RUN_TIMEOUT
    count = UniLinkSubmission.objects.filter(state__in=OPEN_STATES, updated_at__lt=since).update(**ended)
    MatchRun.objects.filter(
        state__in=[StepState.QUEUED, StepState.RUNNING], updated_at__lt=since,
    ).exclude(submission__state__in=OPEN_STATES).update(**ended)
    return count
