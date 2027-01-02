"""One matching run for one saved reading (IR-1456, ADR-082).

The jobs in IR-1454 call `find_matches` and read the rows it writes.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from decimal import Decimal
from typing import Callable, Iterator, Optional

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.ai.admission import scope
from apps.ai.models.unilink import (
    Match, MatchPair, MatchRun, PaperLink, ProfileItem, StepState, UniLinkSubmission, WorkProfile,
)
from apps.ai.policy import decision_for_proposal
from apps.records.models import Record

from .formats import NO_LONGER_ALLOWED, StepFailed
from .index import index_missing, own_words
from .judge import Asked, Judged, judge, judge_model
from .papers import Linked, Papers, best_links, checked, relate
from .prompts import JUDGE_PROMPT_VERSION
from .quotes import find_quote
from .ranking import Rated, Suggestion, choose
from .search import MAX_CANDIDATES, MAX_JUDGED, OtherTeams, Searcher
from .submissions import typed_words
from .types import SimilarProject, Work

STEP = "match"
UNEXPECTED = "unexpected_error"
#: How many of our offers look for a team that needs them. Needs are already at most five.
MAX_OFFERS = 5

Kind, Section = ProfileItem.Kind, ProfileItem.Section
Direction = MatchPair.Direction


def find_matches(
    profile: WorkProfile, *, user=None, submission: Optional[UniLinkSubmission] = None,
    still_open: Callable[[], bool] = lambda: True,
) -> MatchRun:
    """Search, judge and choose up to three open Proposals, and save them as one run.

    ``user`` is who asked; without one, the Proposal's Contact person stands in.
    ``still_open`` is the caller's own condition, asked before every send. A finished run
    with no matches means "No match yet". Raises `StepFailed` if it can't finish, with the
    run marked failed and nothing saved under it.
    """
    asker = _Asker(profile, user, still_open)
    run = MatchRun.objects.create(profile=profile, submission=submission, state=StepState.RUNNING)
    timer: dict[str, int] = {}
    with scope.run(scope.new_run(f"unilink-match:{run.pk}")), scope.observe_usage() as reports:
        try:
            details = _match(run, asker, timer)
        except Exception as exc:
            reason = exc.reason if isinstance(exc, StepFailed) else UNEXPECTED
            _finish(run, reports, timer, state=StepState.FAILED, reason=reason)
            raise
    _finish(run, reports, timer, state=StepState.DONE, settings=details)
    return run


def link_papers(
    profile: WorkProfile, *, user=None, submission: Optional[UniLinkSubmission] = None,
    still_open: Callable[[], bool] = lambda: True,
) -> None:
    """Save up to three published papers the project could build on, or that are related.

    They belong to the typed idea, or to the Proposal itself whoever asked, and replace
    the ones from last time. Raises `StepFailed`, and then last time's stay.
    ``submission`` only keeps the call the same as `find_matches`.
    """
    asker = _Asker(profile, user, still_open)
    with scope.run(scope.new_run()):
        _require(asker.allowed)
        llm, papers = judge_model(), Papers(asker.reader_id)
        index_missing(papers.records())
        found = papers.closest(asker.work, allowed=asker.allowed)
        linked = relate(asker.work, found, llm=llm, papers=papers, allowed=asker.allowed)
    subject = {"submission_id": profile.submission_id, "proposal_id": profile.proposal_id}
    with transaction.atomic():
        asker.lock()
        _require(asker.allowed)
        # A paper withdrawn or read again meanwhile: its quote is checked once more.
        now = {one.record_id: one for one in papers.still_open(one.paper for one in linked)}
        linked = [Linked(now[one.paper.record_id], checked(one.link, asker.work, now[one.paper.record_id]))
                  for one in linked if one.paper.record_id in now]
        PaperLink.objects.filter(**subject).delete()
        PaperLink.objects.bulk_create(
            PaperLink(paper_id=one.paper.record_id, label=one.link.relation.value, position=position,
                      project_quote=one.link.project_quote, paper_quote=one.link.paper_quote,
                      reason=one.link.reason, **subject)
            for position, one in enumerate(best_links(linked)))


def similar_projects(
    user, title: str, text: str, *, still_open: Callable[[], bool] = lambda: True,
) -> list[SimilarProject]:
    """Published papers close to a text, for `service.analyse` to compare its plan with."""
    found = Papers(user.pk).closest(Work(title, text).without_emails(), allowed=still_open)
    return [SimilarProject(one.record_id, one.title, one.abstract) for one in found if one.abstract]


class _Asker:
    """Whoever a run is for, and whether their text may still be sent."""

    def __init__(self, profile: WorkProfile, user, still_open: Callable[[], bool]) -> None:
        if profile.paper_id:
            raise ValueError("a published paper is never matched with a team (ADR-082 decision 1)")
        self.profile, self._still_open = profile, still_open
        self.reader_id = user.pk if user is not None else self._stand_in()
        self.work = self._text()
        items = list(profile.items.filter(section=Section.MAIN))
        self.needs = [item for item in items if item.kind == Kind.NEED]
        self.offers = [item for item in items if item.kind == Kind.OFFER][:MAX_OFFERS]

    def _stand_in(self) -> Optional[int]:
        if self.profile.submission_id:
            return self.profile.submission.owner_id
        owners = self.profile.proposal.owners.filter(user__is_active=True).order_by("-is_primary", "pk")
        return owners.values_list("user_id", flat=True).first()

    def _text(self) -> Optional[Work]:
        """The text as it is now, or ``None`` if it may not be sent for this reader."""
        if not get_user_model().objects.filter(pk=self.reader_id, is_active=True).exists():
            return None
        if not WorkProfile.objects.filter(pk=self.profile.pk, state=StepState.DONE).exists():
            return None
        if self.profile.submission_id:
            typed = UniLinkSubmission.objects.filter(
                pk=self.profile.submission_id, owner_id=self.reader_id).first()
            return typed_words(typed) if typed else None
        record = Record.objects.select_related("record_type").filter(pk=self.profile.proposal_id).first()
        if record is None or not decision_for_proposal(record).allowed:
            return None
        return own_words(record)

    def lock(self) -> None:
        """Hold what the result belongs to, until the transaction ends."""
        if self.profile.submission_id:
            UniLinkSubmission.objects.select_for_update(no_key=True).filter(pk=self.profile.submission_id).first()
        else:
            Record.objects.select_for_update(no_key=True).filter(pk=self.profile.proposal_id).first()

    def allowed(self) -> bool:
        """Asked before every send. An edited text ends the run: what was read in it is out of date."""
        return self.work is not None and self._still_open() and self._text() == self.work


def _match(run: MatchRun, asker: _Asker, timer: dict[str, int]) -> dict:
    _require(asker.allowed)
    llm = judge_model()
    teams = OtherTeams(asker.reader_id, asker.profile)
    with _timed(timer, "index"):
        index_missing(Record.objects.filter(
            Q(pk__in=teams.proposals().values("pk")) | Q(pk=asker.profile.proposal_id)))
    searcher = Searcher(teams, allowed=asker.allowed)
    judged: list[tuple[ProfileItem, Judged]] = []
    for item in (*asker.needs, *asker.offers):
        # A sentence the text no longer has can't be shown, so it isn't searched with.
        if find_quote(item.quote, asker.work.title, asker.work.text) is None:
            continue
        is_need = item.kind == Kind.NEED
        with _timed(timer, "search"):
            found = (searcher.offers_for if is_need else searcher.needs_for)(item).best
        with _timed(timer, "judge"):
            judged += [(item, one) for one in judge(
                Asked(item.text, item.quote, asker.work, is_need), found,
                llm=llm, teams=teams, allowed=asker.allowed)]
    _save(run, asker, teams, judged)
    return {
        "judge_prompt": JUDGE_PROMPT_VERSION, "candidates": MAX_CANDIDATES, "judged_each": MAX_JUDGED,
        "searched_by_meaning": not searcher.meaning_failed, "reranked": not searcher.reranking_failed,
        # Every pair, dropped ones too: ours, theirs, and its verdicts in order.
        "verdicts": [[item.pk, one.found.item_id, [said["verdict"] for said in one.judgements]]
                     for item, one in judged],
    }


# -- choosing and saving -------------------------------------------------------


def _save(run: MatchRun, asker: _Asker, teams: OtherTeams, judged: list[tuple[ProfileItem, Judged]]) -> None:
    """Choose among the Proposals still open, and save them, in one transaction."""
    with transaction.atomic():
        # Removing or re-reading a Proposal takes the same locks, so no pair outlives its items.
        if asker.profile.submission_id:
            asker.lock()
        proposals = {one.found.proposal_id for _, one in judged} | {asker.profile.proposal_id} - {None}
        list(Record.objects.select_for_update(no_key=True).filter(pk__in=proposals).order_by("pk"))
        _require(asker.allowed)
        judged = _still_true(teams, judged)
        needs = {item.pk: item for item, _ in judged} | _their_needs(judged)
        pairs = {(item.pk, one.found.item_id): one for item, one in judged}
        rated: dict[bool, list[Rated]] = {True: [], False: []}
        for item, one in judged:
            ours_is_need = item.kind == Kind.NEED
            need, offer = (item.pk, one.found.item_id) if ours_is_need else (one.found.item_id, item.pk)
            rated[ours_is_need].append(Rated(
                one.found.proposal_id, need, offer, one.coverage,
                critical=needs[need].importance == ProfileItem.Importance.CRITICAL,
                other_field=one.found.other_field))
        for rank, suggestion in enumerate(choose(rated[True], rated[False]), 1):
            _save_match(run, rank, suggestion, pairs)


def _still_true(teams: OtherTeams, judged):
    """Without any pair whose Proposal closed, or whose quoted sentence has gone."""
    now = {one.item_id: one for one in teams.load(list(dict.fromkeys(one.found.item_id for _, one in judged)))}

    def holds(item: ProfileItem, one: Judged) -> bool:
        current = now.get(one.found.item_id)
        said = one.verdict.offer_quote if item.kind == Kind.NEED else one.verdict.need_quote
        return current is not None and find_quote(said, current.title, current.abstract) is not None

    return [(item, one) for item, one in judged if holds(item, one)]


def _their_needs(judged) -> dict[int, ProfileItem]:
    return ProfileItem.objects.in_bulk([one.found.item_id for item, one in judged if item.kind == Kind.OFFER])


def _save_match(run: MatchRun, rank: int, suggestion: Suggestion, pairs: dict[tuple[int, int], Judged]) -> None:
    match = Match.objects.create(
        run=run, proposal_id=suggestion.team, rank=rank, other_field=suggestion.other_field)
    for direction, chosen in (
        (Direction.THEY_OFFER, suggestion.they_offer), (Direction.THEY_NEED, suggestion.they_need),
    ):
        for pair in chosen.values():
            ours = (pair.need, pair.offer) if direction == Direction.THEY_OFFER else (pair.offer, pair.need)
            one = pairs[ours]
            MatchPair.objects.create(
                match=match, need_id=pair.need, offer_id=pair.offer, direction=direction,
                verdict=pair.coverage.value, judgements=list(one.judgements),
                need_quote=one.verdict.need_quote, offer_quote=one.verdict.offer_quote,
                reason=one.verdict.reason, concern=one.verdict.concern)


# -- the run's own row ---------------------------------------------------------


def _require(allowed: Callable[[], bool]) -> None:
    if not allowed():
        raise StepFailed(STEP, NO_LONGER_ALLOWED)


@contextmanager
def _timed(timer: dict[str, int], step: str) -> Iterator[None]:
    started = time.monotonic()
    try:
        yield
    finally:
        timer[step] = timer.get(step, 0) + round((time.monotonic() - started) * 1000)


def _finish(run: MatchRun, reports: list, timer: dict[str, int], **changes) -> None:
    """Save how the run ended, and what the vendors said it used. A deleted run stays deleted."""
    changes |= {
        "input_tokens": sum(report.input_tokens or 0 for report in reports),
        "output_tokens": sum(report.output_tokens or 0 for report in reports),
        # Voyage reports no price, so this is the language model's cost alone.
        "cost_usd": Decimal(str(round(sum(report.cost_usd or 0 for report in reports), 6))),
        "step_ms": timer, "updated_at": timezone.now(),
    }
    MatchRun.objects.filter(pk=run.pk).update(**changes)
    for name, value in changes.items():
        setattr(run, name, value)
