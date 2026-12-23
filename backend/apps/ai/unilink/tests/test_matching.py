"""A whole matching run and the rows it saves (IR-1456). Real rows, scripted vendors."""

import json
import re

import pytest

from apps.ai.admission.errors import AdmissionDenied
from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.models import MatchPair, MatchRun, ProfileItem, UniLinkSubmission
from apps.ai.providers.errors import ErrorKind
from apps.ai.providers.fakes import DeterministicEmbeddingProvider
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.providers.voyage import VoyageError
from apps.ai.tests.corpus import DIMENSIONS, make_user
from apps.ai.unilink.formats import MODEL_UNAVAILABLE, NO_LONGER_ALLOWED, SPENDING_REFUSED, StepFailed
from apps.ai.unilink.index import index_profile
from apps.ai.unilink.matching import find_matches
from apps.records.models import Record

from .builders import add_item, needing, offering, profile_of, published_paper
from .fakes import ScriptedModel
from .test_search import Embedder, Reranker

pytestmark = pytest.mark.django_db

PLAN = "We will validate the forecast against observed water levels."
CODE = "The forecast must run on a small computer in the field."
LEVELS = "We record hourly water levels at stations R1 and R2."
BOARDS = "Our team builds small computer boards for field work."


class Judge(ScriptedModel):
    """Rates each project by its title, quoting both sides truly. ``says`` defaults to none."""

    def __init__(self, during=None, **says):
        super().__init__()
        self.says, self.during = says, during

    def generate(self, system, user):
        self.calls.append((system, user))
        if self.during:
            self.during()
        rows = [json.loads(line) for line in user.splitlines() if re.match(r'\{"(offer|need)": "c', line)]
        name = "offer" if "offer" in rows[0] else "need"
        ours = json.loads(re.search(r'^\{"what".*$', user, re.M)[0])["quote"]
        verdicts = []
        for row in rows:
            theirs = row["text"]
            says = self.says.get(row["title"], "none")
            says = says.get(ours, "none") if isinstance(says, dict) else says
            verdicts.append({
                name: row[name], "coverage": says, "reason": "Because.", "concern": "Two stations only.",
                "offer_quote": theirs if name == "offer" else ours,
                "need_quote": ours if name == "offer" else theirs})
        return json.dumps({"verdicts": verdicts})


@pytest.fixture
def asker():
    return make_user("asker@iris.test")


@pytest.fixture
def idea(asker):
    typed = UniLinkSubmission.objects.create(owner=asker, kind="text", title="Floods", text=f"{PLAN} {CODE}")
    profile = profile_of(submission=typed)
    add_item(profile, "need", "Observed water levels", PLAN, ideal_offer=LEVELS)
    return typed


def match(profile, model, *, embedder=None, reranker=None, **kwargs):
    root = CompositionRoot(llm=model, embedder=embedder or Embedder(), reranker=reranker or Reranker())
    with use_composition_root(root):
        return find_matches(profile, **kwargs)


def of(submission):
    return ProfileItem.objects.filter(profile__submission=submission).first().profile


def titles(run):
    return [one.proposal.title for one in run.matches.all()]


def test_a_typed_idea_gets_a_match_with_both_quotes(idea, asker):
    offer = offering("Sensors", LEVELS)
    run = match(of(idea), Judge(Sensors="full"), user=asker, submission=idea)
    assert run.state == "done" and run.submission_id == idea.pk and titles(run) == ["Sensors"]
    pair = MatchPair.objects.get(match__run=run)
    assert (pair.offer_id, pair.direction, pair.verdict) == (offer.pk, "they_offer", "full")
    assert (pair.need_quote, pair.offer_quote) == (PLAN, LEVELS)
    assert pair.concern == "Two stations only."
    assert pair.judgements == [{"order": [offer.pk], "verdict": "full"}]
    # An open Proposal nobody has indexed yet is indexed by the run itself.
    assert offer.embeddings.exists()


def test_nothing_passes_is_a_finished_run_with_no_match(idea, asker):
    offer = offering("Kites", "We lend our weather kites to schools.")
    run = match(of(idea), Judge(), user=asker, submission=idea)
    assert run.state == "done" and titles(run) == []
    [[_, judged, verdicts]] = run.settings["verdicts"]
    assert (judged, verdicts) == (offer.pk, ["none"])


def test_no_open_proposal_means_no_call(idea, asker):
    model = Judge()
    assert match(of(idea), model, user=asker).state == "done" and model.calls == []


def test_repeats_that_disagree_keep_both_verdicts(idea, asker):
    class Wavers(Judge):
        def generate(self, system, user):
            self.says = {"Sensors": "none" if self.calls else "partial"}
            return super().generate(system, user)

    offering("Sensors", LEVELS)
    run = match(of(idea), Wavers(), user=asker)
    assert titles(run) == [] and run.settings["verdicts"][0][2] == ["partial", "none"]


def test_three_teams_do_not_all_fill_the_same_need(idea, asker):
    add_item(of(idea), "need", "A small computer", CODE, ideal_offer=BOARDS)
    for number in range(1, 4):
        offering(f"Sensors{number}", LEVELS)
    offering("Boards", BOARDS)
    run = match(of(idea), Judge(
        Sensors1={PLAN: "full"}, Sensors2={PLAN: "full"}, Sensors3={PLAN: "full"}, Boards={CODE: "partial"},
    ), user=asker)
    assert len(titles(run)) == 3 and "Boards" in titles(run)[:2]


def test_a_team_that_needs_our_offer_is_suggested(idea, asker):
    add_item(of(idea), "offer", "A forecast on a small computer", CODE)
    their_need = needing("Alarm", "We still need a forecast that runs on a small computer.")
    run = match(of(idea), Judge(Alarm="full"), user=asker)
    pair = MatchPair.objects.get(match__run=run)
    assert (pair.need_id, pair.direction) == (their_need.pk, "they_need")
    assert (pair.need_quote, pair.offer_quote) == (their_need.quote, CODE)


def test_an_opened_proposal_is_matched_for_its_contact_person():
    lead = make_user("lead@iris.test")
    mine = needing("Flood forecast", PLAN, owners=[lead], area="Engineering")
    offering("Mine too", LEVELS, owners=[lead])
    offering("Sensors", LEVELS, area="Biology")
    run = match(mine.profile, Judge(**{"Sensors": "full", "Mine too": "full", "Flood forecast": "full"}))
    assert titles(run) == ["Sensors"] and run.submission_id is None
    assert run.matches.get().other_field


def test_a_proposal_with_no_contact_person_is_refused():
    with pytest.raises(StepFailed) as failed:
        match(needing("Flood forecast", PLAN).profile, Judge())
    assert failed.value.reason == NO_LONGER_ALLOWED
    assert MatchRun.objects.get().state == "failed"


def test_a_paper_is_never_matched(asker):
    with pytest.raises(ValueError):
        match(profile_of(paper=published_paper("Old", LEVELS)), Judge(), user=asker)
    assert not MatchRun.objects.exists()


@pytest.mark.parametrize("change", [
    lambda offer: Record.objects.filter(pk=offer.profile.proposal_id).update(proposal_visibility="private"),
    lambda offer: Record.objects.filter(pk=offer.profile.proposal_id).update(abstract="We changed our plans."),
    lambda offer: offer.profile.delete(),
], ids=["made private", "edited", "read again"])
def test_a_proposal_that_changes_while_it_is_judged_is_not_saved(idea, asker, change):
    offer = offering("Sensors", LEVELS)
    run = match(of(idea), Judge(during=lambda: change(offer), Sensors="full"), user=asker)
    assert run.state == "done" and titles(run) == []


@pytest.mark.parametrize("change", [
    lambda idea: UniLinkSubmission.objects.filter(pk=idea.pk).update(text="Something else."),
    lambda idea: type(idea.owner).objects.filter(pk=idea.owner_id).update(is_active=False),
], ids=["edited", "account closed"])
def test_a_run_whose_idea_changes_fails_and_saves_nothing(idea, asker, change):
    offering("Sensors", LEVELS)
    with pytest.raises(StepFailed) as failed:
        match(of(idea), Judge(during=lambda: change(idea), Sensors="full"), user=asker)
    assert failed.value.reason == NO_LONGER_ALLOWED
    run = MatchRun.objects.get()
    assert (run.state, run.reason) == ("failed", NO_LONGER_ALLOWED) and titles(run) == []


def test_a_deleted_idea_leaves_nothing_behind(idea, asker):
    offering("Sensors", LEVELS)
    with pytest.raises(StepFailed):
        match(of(idea), Judge(during=idea.delete, Sensors="full"), user=asker, submission=idea)
    assert not MatchRun.objects.exists()


def test_the_callers_own_condition_stops_the_run(idea, asker):
    offering("Sensors", LEVELS)
    model = Judge(Sensors="full")
    with pytest.raises(StepFailed) as failed:
        match(of(idea), model, user=asker, still_open=lambda: False)
    assert failed.value.reason == NO_LONGER_ALLOWED and model.calls == []


def test_the_run_goes_on_by_keyword_while_voyage_is_down(idea, asker):
    offer = offering("Sensors", LEVELS)
    index_profile(offer.profile_id, embedder=DeterministicEmbeddingProvider(dimensions=DIMENSIONS))
    down = VoyageError("down", kind=ErrorKind.TIMEOUT)
    run = match(of(idea), Judge(Sensors="full"), user=asker,
                embedder=Embedder(fails=down), reranker=Reranker(fails=down))
    assert titles(run) == ["Sensors"]
    assert run.settings["searched_by_meaning"] is False and run.settings["reranked"] is False


@pytest.mark.parametrize("raised, reason", [
    (LLMUnavailable("down"), MODEL_UNAVAILABLE), (AdmissionDenied("campaign_ceiling"), SPENDING_REFUSED),
    (RuntimeError("secret text"), "unexpected_error"),
])
def test_a_failed_model_marks_the_run_failed(idea, asker, raised, reason):
    offering("Sensors", LEVELS)
    with pytest.raises(type(raised) if reason == "unexpected_error" else StepFailed):
        match(of(idea), ScriptedModel(raised, raised), user=asker)
    run = MatchRun.objects.get()
    assert (run.state, run.reason) == ("failed", reason)


def test_the_run_keeps_its_settings_and_times(idea, asker):
    offering("Sensors", LEVELS)
    run = MatchRun.objects.get(pk=match(of(idea), Judge(Sensors="full"), user=asker).pk)
    assert run.settings["judge_prompt"] == 1 and run.settings["judged_each"] == 8
    assert set(run.step_ms) == {"index", "search", "judge"}


def test_a_need_whose_sentence_is_gone_is_not_searched_with(asker):
    typed = UniLinkSubmission.objects.create(owner=asker, kind="text", text=PLAN)
    add_item(profile_of(submission=typed), "need", "Observed water levels", "A sentence that is not there.")
    offering("Sensors", LEVELS)
    model = Judge(Sensors="full")
    assert titles(match(of(typed), model, user=asker)) == [] and model.calls == []
