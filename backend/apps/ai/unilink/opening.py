"""A Proposal that just opened: find its matches and tell both teams once (IR-1454, ADR-082 §10).

`build_work_profile` queues this once the Proposal has been read, whichever of
ADR-081's conditions was the last one met. A typed idea never comes here, so it
tells nobody.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import timedelta

from django.conf import settings
from django.db import connection, transaction
from django.db.models import Count, Q
from django.utils import timezone

from apps.ai.models import Match, MatchRun, PairNotice, WorkProfile
from apps.ai.models.unilink import StepState
from apps.ai.policy import decision_for_proposal
from apps.notifications.services import tell_teams_of_match
from apps.records.models import Record

from .formats import MODEL_UNAVAILABLE, StepFailed
from .matching import find_matches, link_papers
from .results import still_holds

logger = logging.getLogger(__name__)

#: Noted on the run once everything about it is done. A run without it is picked up again.
FINISHED = "finished"
#: Noted too, so telling the teams again doesn't pay for the papers again.
PAPERS_LINKED = "papers_linked"
#: How often `unfinished` has picked it up.
TRIES = "tries"
MAX_TRIES = 5
#: Longer than the job's own retries take.
LEFT_ALONE = timedelta(minutes=30)
#: A Proposal hears of this many teams at most, however often its text changes.
MAX_TOLD = 3
_LOCK_NAMESPACE = 1454 << 16


def match_and_tell(proposal_id: int) -> None:
    """Match one open Proposal's saved reading, send the notices and find its papers. Safe to repeat.

    Raises `StepFailed` when any of it has to be tried again.
    """
    if not settings.AI_UNILINK_ENABLED:
        return
    with _alone(proposal_id) as alone:
        profile = alone and WorkProfile.objects.filter(
            proposal_id=proposal_id, state=StepState.DONE).order_by("-pk").first()
        if not profile:
            return
        # Nobody else is on it, so one still "running" lost its worker.
        run = profile.runs.filter(submission=None, state=StepState.DONE).order_by("-pk").first()
        run = run or find_matches(profile)
        if run.settings.get(FINISHED):
            return
        untold = [match for match in run.matches.order_by("rank") if not _told(proposal_id, match)]
        if not run.settings.get(PAPERS_LINKED):
            link_papers(profile)
            _note(run, PAPERS_LINKED, True)
        if untold:
            raise StepFailed("tell", MODEL_UNAVAILABLE)
        _note(run, FINISHED, True)


@contextmanager
def _alone(proposal_id: int):
    """Two jobs for one Proposal must not both pay for a search. The database lets go if a worker dies."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s, %s)", [_LOCK_NAMESPACE, proposal_id])
        alone = cursor.fetchone()[0]
    try:
        yield alone
    finally:
        if alone:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s, %s)", [_LOCK_NAMESPACE, proposal_id])


def _note(run: MatchRun, name: str, value) -> None:
    run.settings[name] = value
    MatchRun.objects.filter(pk=run.pk).update(settings=run.settings, updated_at=timezone.now())


def _told(proposal_id: int, match: Match) -> bool:
    """``False`` only when telling them failed. The other pairs are still told."""
    try:
        _tell_once(proposal_id, match)
    except Exception:
        logger.exception("UniLink could not tell the teams of records %s and %s", proposal_id, match.proposal_id)
        return False
    return True


def _tell_once(proposal_id: int, match: Match) -> None:
    first, second = sorted((proposal_id, match.proposal_id))
    with transaction.atomic():
        # Both, lowest first: two Proposals opening together wait here instead of both telling.
        pair = list(
            Record.objects.select_for_update(of=("self",), no_key=True).select_related("record_type")
            .filter(pk__in=(first, second)).order_by("pk")
        )
        if len(pair) != 2 or not all(decision_for_proposal(record) for record in pair):
            return
        other = next(record for record in pair if record.pk == match.proposal_id)
        if not Match.objects.filter(pk=match.pk).exists() or not still_holds(match, other):
            return
        heard_of = PairNotice.objects.filter(Q(first_id=proposal_id) | Q(second_id=proposal_id))
        if heard_of.count() >= MAX_TOLD or heard_of.filter(first_id=first, second_id=second).exists():
            return
        if tell_teams_of_match(*pair):
            PairNotice.objects.create(first_id=first, second_id=second)


def unfinished() -> list[int]:
    """Proposals whose matching or notices stopped partway and whose job is gone. Each is given up in time."""
    left = (
        WorkProfile.objects.filter(proposal__isnull=False, state=StepState.DONE)
        .annotate(searches=Count("runs", filter=Q(runs__submission=None)))
        .filter(searches__gt=0)
    )
    found = []
    for profile in left:
        run = profile.runs.filter(submission=None).order_by("-pk").first()
        tries = run.settings.get(TRIES, 0)
        if (
            run.settings.get(FINISHED) or run.state not in (StepState.DONE, StepState.FAILED)
            or run.updated_at > timezone.now() - LEFT_ALONE or profile.searches + tries >= MAX_TRIES
        ):
            continue
        _note(run, TRIES, tries + 1)
        found.append(profile.proposal_id)
    return found
