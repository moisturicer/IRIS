"""A Proposal that just opened: find its matches and tell both teams once (IR-1454, ADR-082 §10).

`build_work_profile` queues this once the Proposal has been read, whichever of
ADR-081's conditions was the last one met. A typed idea never comes here, so it
tells nobody.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.db import transaction

from apps.ai.models import Match, MatchRun, PairNotice, WorkProfile
from apps.ai.models.unilink import StepState
from apps.ai.policy import decision_for_proposal
from apps.notifications.services import tell_teams_of_match
from apps.records.models import Record

from .matching import find_matches, link_papers

logger = logging.getLogger(__name__)

#: Noted on the run, so saving the Proposal again doesn't pay for its papers again.
PAPERS_LINKED = "papers_linked"


def match_and_tell(proposal_id: int) -> None:
    """Match one open Proposal's saved reading, send the notices and find its papers. Safe to repeat.

    Raises `StepFailed` when the search can't finish.
    """
    if not settings.AI_UNILINK_ENABLED:
        return
    profile = WorkProfile.objects.filter(
        proposal_id=proposal_id, state=StepState.DONE).order_by("-pk").first()
    if profile is None:
        return
    run = MatchRun.objects.filter(
        profile=profile, submission=None, state__in=[StepState.RUNNING, StepState.DONE]).order_by("-pk").first()
    run = run or find_matches(profile)
    if run.state != StepState.DONE:
        return
    for match in run.matches.all():
        try:
            _tell_once(proposal_id, match)
        except Exception:
            # The other pairs are still told, and the next run tries this one again.
            logger.exception("UniLink could not tell the teams of records %s and %s", proposal_id, match.proposal_id)
    if not run.settings.get(PAPERS_LINKED):
        link_papers(profile)
        MatchRun.objects.filter(pk=run.pk).update(settings={**run.settings, PAPERS_LINKED: True})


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
        if not Match.objects.filter(pk=match.pk).exists():
            return
        if PairNotice.objects.filter(first_id=first, second_id=second).exists():
            return
        if tell_teams_of_match(*pair):
            PairNotice.objects.create(first_id=first, second_id=second)
