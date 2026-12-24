"""A submission's run in the worker (IR-1454). Real rows, a scripted model, no vendor."""

from datetime import timedelta

import pytest
from celery.exceptions import Retry
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.ai import tasks
from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.models import MatchRun, ProfileItem, UniLinkSubmission, WorkProfile
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.tests.corpus import make_user
from apps.ai.unilink import formats, running
from apps.ai.unilink.tests.fakes import ScriptedModel
from apps.records.models import Record

from .builders import offering
from .test_matching import Judge
from .test_papers import Labeller, paper
from .test_search import Embedder, Reranker
from .test_submission_api import IDEA, client_for, detail, proposal

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

LEVELS = "We will check the forecast against observed water levels."
READ = {"problem": "Forecast river floods.", "problem_plain": "Predict when a level passes a danger point.",
        "offers": [{"type": "method", "what": "Flood forecast", "quote": "We want to forecast river floods."}],
        "stated_needs": [], "likely_offers": [], "open_ends": []}
GAPS = {"requirements": [{"type": "data", "what": "Observed water levels", "implied_by": LEVELS,
                          "covered_by": None, "seen_in": []}],
        "usual_needs": [], "general_needs": [{"what": "Someone to keep it running"}]}
EDIT = {"gaps": [{"from": [0], "importance": "critical", "question": "Where will the levels come from?",
                  "plain": "Regular measurements", "ideal_offer": "We record hourly river levels."}],
        "usual": [], "general": [{"from": [1], "question": "Who will keep it running?"}]}


@pytest.fixture(autouse=True)
def unilink_on(settings):
    settings.AI_UNILINK_ENABLED = True


@pytest.fixture
def owner():
    return make_user("owner@iris.test")


@pytest.fixture
def idea(owner):
    return UniLinkSubmission.objects.create(owner=owner, kind="text", title="Floods", text=IDEA)


def work(submission, *replies, model=None):
    model = model or ScriptedModel(*(replies or (READ, GAPS, EDIT)))
    with use_composition_root(CompositionRoot(llm=model, embedder=Embedder(), reranker=Reranker())):
        tasks.run_unilink_submission(str(submission.pk))
    submission.refresh_from_db()
    return model


class Meanwhile(ScriptedModel):
    """Something happens while the model answers call number ``during``."""

    def __init__(self, act, during, *replies):
        super().__init__(*replies)
        self.act, self.during = act, during

    def generate(self, system, user):
        reply = super().generate(system, user)
        if len(self.calls) == self.during:
            self.act()
        return reply


def test_an_idea_is_read_and_its_gaps_are_saved(idea):
    work(idea)
    profile = idea.profiles.get()
    assert profile.state == "done"
    main = profile.items.filter(section="main")
    assert [(item.kind, item.text, item.quote) for item in main] == [
        ("offer", "Flood forecast", "We want to forecast river floods."),
        ("need", "Observed water levels", LEVELS)]
    assert profile.items.filter(section="more").get().question == "Who will keep it running?"
    assert (idea.state, idea.reason) == ("done", "")


RECORDS = "We record hourly river levels at eight stations."
GAUGES = "Gauge records for ten rivers are public."


class Everything(ScriptedModel):
    """Reads the idea, then judges the teams found, then labels the papers found."""

    def __init__(self, papers=None):
        super().__init__(READ, GAPS, EDIT)
        self.judge = Judge(**{"River stations": "full"})
        self.papers = papers or Labeller({"River gauges": ("builds_on", GAUGES)}, project_quote=LEVELS)

    def generate(self, system, user):
        if len(self.calls) < 3:
            return super().generate(system, user)
        self.calls.append((system, user))
        return (self.papers if '"paper": "p1"' in user else self.judge).generate(system, user)


@pytest.fixture
def others():
    """Another team's open Proposal, and a published paper."""
    team = make_user("team@iris.test")
    return offering("River stations", RECORDS, owners=[team]), paper("River gauges", GAUGES)


def test_a_whole_run_finds_a_team_and_a_paper(idea, owner, others):
    work(idea, model=Everything())
    assert idea.state == "done"
    body = client_for(owner).get(detail(idea.pk)).json()
    match, = body["matches"]
    assert match["proposal"]["title"] == "River stations"
    assert match["pairs"][0]["your_quote"] == LEVELS and match["pairs"][0]["their_quote"] == RECORDS
    link, = body["papers"]
    assert (link["paper"]["title"], link["label"], link["paper_quote"]) == ("River gauges", "builds_on", GAUGES)


def test_when_only_the_papers_fail_the_team_is_still_shown(idea, owner, others):
    work(idea, model=Everything(papers=ScriptedModel(LLMUnavailable("down"))))
    assert (idea.state, idea.reason) == ("failed", formats.MODEL_UNAVAILABLE)
    body = client_for(owner).get(detail(idea.pk)).json()
    assert len(body["gaps"]) == len(body["matches"]) == 1 and body["papers"] is None


def test_deleting_it_while_a_team_is_judged_leaves_nothing(idea, owner, others):
    model = Everything()
    model.judge.during = lambda: client_for(owner).delete(detail(idea.pk))
    with use_composition_root(CompositionRoot(llm=model, embedder=Embedder(), reranker=Reranker())):
        tasks.run_unilink_submission(str(idea.pk))
    assert not MatchRun.objects.exists() and not UniLinkSubmission.objects.exists()


def test_no_email_address_is_sent(idea, owner):
    UniLinkSubmission.objects.update(text=f"{IDEA} Write to lina.cruz@example.test for the plan.")
    idea.refresh_from_db()
    model = work(idea)
    sent = " ".join(part for call in model.calls for part in call)
    assert "Write to [email] for the plan." in sent
    assert owner.email not in sent and "lina.cruz" not in sent


def test_no_email_address_typed_in_an_abstract_is_sent(from_proposal):
    Record.objects.update(abstract=f"{IDEA} Write to lina.cruz@example.test for the plan.")
    sent = " ".join(part for call in work(from_proposal).calls for part in call)
    assert "Write to [email] for the plan." in sent and "lina.cruz" not in sent


@pytest.mark.parametrize("during", [1, 2])
def test_deleting_it_stops_the_run_at_its_next_step_and_leaves_nothing(idea, owner, during):
    def delete():
        assert client_for(owner).delete(detail(idea.pk)).status_code == 204

    model = Meanwhile(delete, during, READ, GAPS, EDIT)
    with use_composition_root(CompositionRoot(llm=model, embedder=Embedder(), reranker=Reranker())):
        tasks.run_unilink_submission(str(idea.pk))
    assert len(model.calls) == during
    for table in (UniLinkSubmission, WorkProfile, ProfileItem):
        assert not table.objects.exists()


def test_deactivating_the_owner_stops_it(idea, owner):
    def deactivate():
        get_user_model().objects.filter(pk=owner.pk).update(is_active=False)

    model = work(idea, model=Meanwhile(deactivate, 1, READ, GAPS, EDIT))
    assert len(model.calls) == 1
    assert (idea.state, idea.reason) == ("failed", formats.NO_LONGER_ALLOWED)
    assert not WorkProfile.objects.exists()


def test_a_failed_step_is_recorded_with_its_reason(idea):
    work(idea, LLMUnavailable("down"))
    assert (idea.state, idea.reason) == ("failed", formats.MODEL_UNAVAILABLE)


def test_an_unexpected_error_is_recorded_and_raised(idea):
    with pytest.raises(RuntimeError):
        work(idea, RuntimeError("bug"))
    idea.refresh_from_db()
    assert (idea.state, idea.reason) == ("failed", "unexpected_error")


def test_a_second_delivery_of_the_job_does_nothing(idea):
    work(idea)
    assert work(idea, "unused").calls == []


def test_a_run_whose_worker_died_ends_with_a_reason(idea, owner):
    long_ago = timezone.now() - running.RUN_TIMEOUT - timedelta(minutes=1)
    alive = UniLinkSubmission.objects.create(owner=owner, kind="text", text=IDEA, state="extracting")
    waiting = UniLinkSubmission.objects.create(owner=owner, kind="text", text=IDEA)
    finished = UniLinkSubmission.objects.create(owner=owner, kind="text", text=IDEA, state="done")
    search = MatchRun.objects.create(
        profile=WorkProfile.objects.create(submission=idea, text_hash="a"), submission=idea, state="running")
    MatchRun.objects.update(updated_at=long_ago)
    UniLinkSubmission.objects.filter(pk__in=[idea.pk, waiting.pk, finished.pk]).update(updated_at=long_ago)
    UniLinkSubmission.objects.filter(pk=idea.pk).update(state="matching")
    tasks.expire_stuck_unilink_runs()
    for row in (idea, alive, waiting, finished, search):
        row.refresh_from_db()
    assert (idea.state, idea.reason) == ("failed", running.TIMED_OUT)
    assert (search.state, search.reason) == ("failed", running.TIMED_OUT)
    # A job behind a long indexing queue still has its worker to come.
    assert (alive.state, waiting.state, finished.state) == ("extracting", "queued", "done")


def test_a_job_that_never_arrived_ends_too(idea):
    UniLinkSubmission.objects.update(updated_at=timezone.now() - running.QUEUE_TIMEOUT - timedelta(minutes=1))
    tasks.expire_stuck_unilink_runs()
    idea.refresh_from_db()
    assert (idea.state, idea.reason) == ("failed", running.TIMED_OUT)


def test_a_timed_out_run_that_wakes_up_sends_nothing_more(idea):
    def expire():
        UniLinkSubmission.objects.update(updated_at=timezone.now() - running.RUN_TIMEOUT * 2)
        tasks.expire_stuck_unilink_runs()

    model = work(idea, model=Meanwhile(expire, 1, READ, GAPS, EDIT))
    assert len(model.calls) == 1
    assert (idea.state, idea.reason) == ("failed", running.TIMED_OUT)


# -- starting from a Proposal --------------------------------------------------


@pytest.fixture
def from_proposal(owner):
    return UniLinkSubmission.objects.create(owner=owner, kind="proposal", proposal=proposal(owner))


def test_a_proposal_is_read_once_whoever_asks(from_proposal, owner):
    assert len(work(from_proposal).calls) == 3
    profile = WorkProfile.objects.get()
    assert (profile.proposal, profile.submission) == (from_proposal.proposal, None)
    again = UniLinkSubmission.objects.create(owner=owner, kind="proposal", proposal=from_proposal.proposal)
    assert work(again, "unused").calls == []
    assert WorkProfile.objects.get() == profile


def test_a_proposal_that_closed_before_the_run_is_never_sent(from_proposal):
    Record.objects.update(proposal_visibility="private")
    assert work(from_proposal, "unused").calls == []
    assert (from_proposal.state, from_proposal.reason) == ("failed", formats.NO_LONGER_ALLOWED)


def test_a_proposal_another_job_is_reading_is_tried_again_later(from_proposal):
    source = running.profiles.source_of(from_proposal.proposal_id)
    WorkProfile.objects.create(proposal=from_proposal.proposal, text_hash=source.text_hash, state="running")
    with pytest.raises(Retry):
        work(from_proposal, "unused")
    from_proposal.refresh_from_db()
    assert from_proposal.state == "queued"


def test_nothing_runs_while_unilink_is_off(idea, settings):
    settings.AI_UNILINK_ENABLED = False
    assert work(idea, "unused").calls == []
