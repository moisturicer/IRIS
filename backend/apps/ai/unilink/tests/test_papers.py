"""Published papers a project could build on (IR-1456). Real rows, scripted vendors."""

import json

import pytest

from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.indexing import _checked_space
from apps.ai.models import PaperLink, UniLinkSubmission
from apps.ai.providers.errors import ErrorKind
from apps.ai.providers.fakes import DeterministicEmbeddingProvider
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.providers.voyage import VoyageError
from apps.ai.tests.corpus import DIMENSIONS, make_user, seed_record_vector
from apps.ai.unilink.formats import BAD_REPLY, MODEL_UNAVAILABLE, NO_LONGER_ALLOWED, StepFailed
from apps.ai.unilink.index import index_profile
from apps.ai.unilink.matching import link_papers, similar_projects
from apps.ai.unilink.papers import MAX_OPEN_ENDS
from apps.records.models import Record

from .builders import add_item, needing, open_proposal, profile_of, published_paper
from .fakes import ScriptedModel
from .test_search import Embedder, Reranker

pytestmark = pytest.mark.django_db

PLAN = "We will validate the forecast against observed water levels."
ABSTRACT = "We forecast floods from observed rain."
FUTURE = "Future work should add live river water levels."


def paper(title, abstract=ABSTRACT, leaves_open=(), indexed=True, **fields):
    """A published paper with its summary vector, and what its text leaves open."""
    record = published_paper(title, abstract, **fields)
    embedder = DeterministicEmbeddingProvider(dimensions=DIMENSIONS)
    if indexed:
        seed_record_vector(record=record, space=_checked_space(embedder), model_name="fake",
                           embedding=embedder.embed_documents([f"{title}. {abstract}"])[0])
    if leaves_open:
        profile = profile_of(paper=record)
        for sentence in leaves_open:
            add_item(profile, "open_end", "What is left", sentence, found_by="stated")
        if indexed:
            index_profile(profile.pk, embedder=embedder)
    return record


class Labeller(ScriptedModel):
    """Labels each paper by its title: ``(label, paper quote)``, or none."""

    def __init__(self, says=None, during=None, project_quote=PLAN):
        super().__init__()
        self.says, self.during, self.project_quote = says or {}, during, project_quote

    def generate(self, system, user):
        self.calls.append((system, user))
        if self.during:
            self.during()
        self.shown = [json.loads(line) for line in user.splitlines() if line.startswith('{"paper": "p')]
        links = []
        for row in self.shown:
            label, quote = self.says.get(row["title"], ("none", ""))
            links.append({"paper": row["paper"], "label": label, "paper_quote": quote,
                          "project_quote": self.project_quote, "reason": "Tests it on live levels."})
        return json.dumps({"links": links})


@pytest.fixture
def asker():
    return make_user("asker@iris.test")


@pytest.fixture
def idea(asker):
    typed = UniLinkSubmission.objects.create(owner=asker, kind="text", title="Flood forecast", text=PLAN)
    return profile_of(submission=typed)


def link(profile, model, *, embedder=None, **kwargs):
    with use_composition_root(CompositionRoot(llm=model, embedder=embedder or Embedder(), reranker=Reranker())):
        link_papers(profile, **kwargs)
    subject = {"submission": profile.submission} if profile.submission_id else {"proposal": profile.proposal}
    return list(PaperLink.objects.filter(**subject))


def test_a_paper_whose_open_end_the_project_does_is_one_to_build_on(idea, asker):
    old = paper("Old forecast", leaves_open=[FUTURE])
    [saved] = link(idea, Labeller({"Old forecast": ("builds_on", FUTURE)}), user=asker)
    assert (saved.paper_id, saved.label) == (old.pk, "builds_on")
    assert (saved.project_quote, saved.paper_quote) == (PLAN, FUTURE)
    assert saved.reason == "Tests it on live levels."
    # A suggestion is never the link from a paper to the Proposal it grew from.
    old.refresh_from_db()
    assert old.derived_from_id is None


@pytest.mark.parametrize("paper_quote, project_quote", [
    ("Future work should add satellites.", PLAN), (FUTURE, "We will use live levels."), ("", ""),
])
def test_without_both_real_quotes_it_is_only_related(idea, asker, paper_quote, project_quote):
    paper("Old forecast", leaves_open=[FUTURE])
    [saved] = link(idea, Labeller({"Old forecast": ("builds_on", paper_quote)}, project_quote=project_quote),
                   user=asker)
    assert saved.label == "related" and saved.reason == ""
    assert saved.paper_quote in ("", FUTURE) and saved.project_quote in ("", PLAN)


def test_another_papers_sentence_does_not_count(idea, asker):
    paper("Old forecast", leaves_open=[FUTURE])
    paper("Rain study")
    saved = link(idea, Labeller({"Rain study": ("builds_on", FUTURE)}), user=asker)
    assert [(one.paper.title, one.label) for one in saved] == [("Rain study", "related")]


def test_the_eight_closest_are_judged_in_one_call_and_three_are_kept(idea, asker):
    for number in range(9):
        paper(f"Forecast {number}")
    far = paper("Kites", "Weather kites for schools.")
    model = Labeller({f"Forecast {number}": ("related", "") for number in range(9)} | {
        "Forecast 7": ("builds_on", ABSTRACT)})
    # Eight forecasts are left that may be read, all nearer than the kites.
    Record.objects.filter(title="Forecast 8").update(pipeline_status="in_review")
    saved = link(idea, model, user=asker)
    assert len(model.calls) == 1 and len(model.shown) == 8
    assert far.title not in {row["title"] for row in model.shown}
    assert [one.label for one in saved] == ["builds_on", "related", "related"]
    assert saved[0].paper.title == "Forecast 7" and [one.position for one in saved] == [0, 1, 2]


@pytest.mark.parametrize("fields", [
    {"pipeline_status": "in_review"}, {"is_embargoed": True, "embargo_released_at": None}, {"ai_consent": False},
], ids=["not published", "embargoed", "no consent"])
def test_a_paper_the_reader_cannot_open_or_ai_cannot_read_is_never_sent(idea, asker, fields):
    hidden = paper("Hidden", leaves_open=[FUTURE])
    Record.objects.filter(pk=hidden.pk).update(**fields)
    model = Labeller({"Hidden": ("related", "")})
    assert link(idea, model, user=asker) == [] and model.calls == []


def test_a_published_proposal_is_not_a_paper(idea, asker):
    open_proposal("A proposal", ABSTRACT, pipeline_status="published")
    model = Labeller()
    assert link(idea, model, user=asker) == [] and model.calls == []


def test_no_close_paper_saves_nothing(idea, asker):
    paper("Kites", "Weather kites for schools.")
    assert link(idea, Labeller(), user=asker) == []
    assert link(idea, ScriptedModel({"links": []}), user=asker) == []


def test_no_paper_at_all_sends_nothing(idea, asker):
    model, embedder = Labeller(), Embedder()
    assert link(idea, model, embedder=embedder, user=asker) == []
    assert model.calls == [] and embedder.asked == []


def test_a_paper_is_found_by_what_it_leaves_open(idea, asker):
    """Its summary is about something else, so only that sentence brings it up."""
    for number in range(8):
        paper(f"Forecast {number}", "We validate a forecast.")
    paper("Kites", "Weather kites for schools.", leaves_open=[PLAN])
    model = Labeller()
    link(idea, model, user=asker)
    assert "Kites" in {row["title"] for row in model.shown}


def test_a_paper_read_but_not_indexed_yet_is_indexed_by_the_run(idea, asker):
    read = paper("Old forecast", leaves_open=[FUTURE], indexed=False)
    [saved] = link(idea, Labeller({"Old forecast": ("builds_on", FUTURE)}), user=asker)
    assert saved.paper_id == read.pk
    assert read.paper_profiles.get().items.get().embeddings.exists()


def test_the_nearest_open_ends_are_sent_and_no_more_than_eight(idea, asker):
    paper("Old forecast", leaves_open=[PLAN, *(f"Kites number {n} are left for later." for n in range(12))])
    model = Labeller()
    link(idea, model, user=asker)
    [row] = model.shown
    assert len(row["leaves_open"]) == MAX_OPEN_ENDS and row["leaves_open"][0] == PLAN


def test_papers_are_found_by_word_while_voyage_is_down(idea, asker):
    paper("Old forecast", indexed=False)
    paper("Rivers", "Nothing in common.", leaves_open=[FUTURE], indexed=False)
    paper("Kites", "For schools.", indexed=False)
    model = Labeller({"Old forecast": ("related", "")})
    down = Embedder(fails=VoyageError("down", kind=ErrorKind.TIMEOUT))
    assert len(link(idea, model, embedder=down, user=asker)) == 1
    assert {row["title"] for row in model.shown} == {"Old forecast", "Rivers"}


def test_a_proposal_keeps_its_links_whoever_asked_and_a_paper_lists_it():
    lead = make_user("lead@iris.test")
    mine = needing("Flood forecast", PLAN, owners=[lead]).profile
    old = paper("Old forecast", leaves_open=[FUTURE])
    asked = UniLinkSubmission.objects.create(owner=lead, kind="proposal", proposal=mine.proposal)
    model = {"Old forecast": ("builds_on", FUTURE)}
    [saved] = link(mine, Labeller(model), user=lead, submission=asked)
    assert saved.submission_id is None
    # Started by the Proposal's opening, with nobody asking: replaced, not doubled.
    [again] = link(mine, Labeller(model))
    assert again.pk != saved.pk
    typed = UniLinkSubmission.objects.create(owner=lead, kind="text", text=PLAN)
    link(profile_of(submission=typed), Labeller(model), user=lead)
    # The other direction: from the paper to Proposals. A private idea names none.
    assert list(old.linked_from.filter(proposal__isnull=False).values_list("proposal", flat=True)) == [
        mine.proposal_id]


@pytest.mark.parametrize("change, left", [
    (lambda old: Record.objects.filter(pk=old.pk).update(pipeline_status="in_review"), []),
    (lambda old: old.paper_profiles.all().delete(), ["related"]),
], ids=["withdrawn", "read again"])
def test_a_paper_that_changes_while_it_is_judged(idea, asker, change, left):
    old = paper("Old forecast", leaves_open=[FUTURE])
    model = Labeller({"Old forecast": ("builds_on", FUTURE)}, during=lambda: change(old))
    assert [one.label for one in link(idea, model, user=asker)] == left


def test_an_idea_that_changes_part_way_saves_nothing(idea, asker):
    paper("Old forecast")
    model = Labeller({"Old forecast": ("related", "")},
                     during=lambda: UniLinkSubmission.objects.update(text="Something else."))
    with pytest.raises(StepFailed) as failed:
        link(idea, model, user=asker)
    assert failed.value.reason == NO_LONGER_ALLOWED and not PaperLink.objects.exists()


@pytest.mark.parametrize("replies, reason", [
    ([LLMUnavailable("down")], MODEL_UNAVAILABLE),
    (["not JSON", {"links": [{"paper": "p9", "label": "related"}]}], BAD_REPLY),
])
def test_a_failed_call_keeps_the_links_from_last_time(idea, asker, replies, reason):
    paper("Old forecast")
    before = link(idea, Labeller({"Old forecast": ("related", "")}), user=asker)
    with pytest.raises(StepFailed) as failed:
        link(idea, ScriptedModel(*replies), user=asker)
    assert failed.value.reason == reason and list(PaperLink.objects.all()) == before


def test_similar_projects_are_the_closest_readable_papers(asker):
    old = paper("Old forecast")
    Record.objects.filter(pk=paper("Hidden").pk).update(pipeline_status="in_review")
    with use_composition_root(CompositionRoot(embedder=Embedder())):
        found = similar_projects(asker, "Flood forecast", PLAN)
    assert [(one.number, one.title, one.text) for one in found] == [(old.pk, "Old forecast", ABSTRACT)]
