"""Looking for other teams' offers and needs, in both directions (IR-1456).

Real rows, a word-hashing embedder and a word-counting reranker, no vendor.
"""

import pytest

from apps.ai.admission.errors import AdmissionDenied
from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.models import ProfileItem, ProfileItemEmbedding, UniLinkSubmission
from apps.ai.providers.errors import ErrorKind
from apps.ai.providers.fakes import DeterministicEmbeddingProvider, ScriptedReranker
from apps.ai.providers.voyage import VoyageError
from apps.ai.tests.corpus import DIMENSIONS, make_user
from apps.ai.unilink.formats import NO_LONGER_ALLOWED, StepFailed
from apps.ai.unilink.index import index_profile
from apps.ai.unilink.search import MAX_CANDIDATES, MAX_JUDGED, OtherTeams, Searcher
from apps.records.models import Record, RecordOwner

from .builders import add_item, needing, offering, open_proposal, profile_of, published_paper

pytestmark = pytest.mark.django_db

PLAN = "We will validate the forecast against observed water levels."
LEVELS = "We record hourly water levels at stations R1 and R2."
IDEAL = "We record hourly river levels at eight stations."


class Embedder(DeterministicEmbeddingProvider):
    def __init__(self, during=None, fails=None):
        super().__init__(dimensions=DIMENSIONS)
        self.asked, self.during, self.fails = [], during, fails

    def embed_query(self, text):
        self.asked.append(text)
        if self.fails:
            raise self.fails
        if self.during:
            self.during()
        return super().embed_query(text)


class Reranker(ScriptedReranker):
    def __init__(self, fails=None, scores=None):
        self.sent, self.fails, self.scores = [], fails, scores

    def rerank(self, query, candidates):
        self.sent.append((query, list(candidates)))
        if self.fails:
            raise self.fails
        ranked = super().rerank(query, candidates)
        if self.scores is not None:
            ranked = [type(one)(one.index, one.text, self.scores) for one in ranked]
        return ranked


@pytest.fixture
def asker():
    return make_user("asker@iris.test")


@pytest.fixture
def need(asker):
    """What a typed idea is missing. A typed idea has no Area."""
    idea = UniLinkSubmission.objects.create(owner=asker, kind="text", title="Floods", text=PLAN)
    return add_item(profile_of(submission=idea), "need", "Observed water levels", PLAN, ideal_offer=IDEAL)


def searcher_for(item, user, allowed=lambda: True):
    return Searcher(OtherTeams(user.pk, item.profile), allowed=allowed)


def search(item, user, embedder=None, reranker=None, **kwargs):
    root = CompositionRoot(embedder=embedder or Embedder(), reranker=reranker or Reranker())
    with use_composition_root(root):
        for profile in set(ProfileItem.objects.filter(
                profile__proposal__isnull=False, embeddings__isnull=True).values_list("profile_id", flat=True)):
            index_profile(profile, embedder=DeterministicEmbeddingProvider(dimensions=DIMENSIONS))
        finder = searcher_for(item, user, **kwargs)
        return finder.offers_for(item) if item.kind == "need" else finder.needs_for(item)


def ids(found):
    return [one.item_id for one in found]


# -- both directions -----------------------------------------------------------


def test_a_need_finds_another_teams_offer(need, asker):
    offer, _ = offering("River sensors", LEVELS), offering("Kites", "We will lend our weather kites to schools.")
    embedder, reranker = Embedder(), Reranker()
    result = search(need, asker, embedder, reranker)
    assert ids(result.best)[0] == offer.pk
    assert result.best[0].abstract == LEVELS and result.best[0].quote == LEVELS
    # The imagined offer is only searched with: the reranker compares the real words.
    assert embedder.asked == [IDEAL]
    assert reranker.sent[0][0] == f"Observed water levels. {PLAN}"


def test_an_offer_finds_another_teams_need(asker):
    idea = UniLinkSubmission.objects.create(owner=asker, kind="text", text=LEVELS)
    offer = add_item(profile_of(submission=idea), "offer", "Hourly water levels", LEVELS)
    their_need, _ = needing("Flood forecast", PLAN), offering("River sensors", LEVELS)
    assert ids(search(offer, asker).best) == [their_need.pk]


# -- who may be found ----------------------------------------------------------


def test_papers_ideas_and_closed_proposals_are_never_found(need, asker):
    paper = published_paper("Old levels", LEVELS)
    add_item(profile_of(paper=paper), "offer", "Water levels", LEVELS)
    other = UniLinkSubmission.objects.create(owner=make_user("b@iris.test"), kind="text", text=LEVELS)
    add_item(profile_of(submission=other), "offer", "Water levels", LEVELS)
    # Read and indexed while they were open, then closed.
    embedder = DeterministicEmbeddingProvider(dimensions=DIMENSIONS)
    for closed in ({"proposal_visibility": "private"}, {"is_embargoed": True, "embargo_released_at": None}):
        offer = offering("Closed", LEVELS)
        index_profile(offer.profile_id, embedder=embedder)
        Record.objects.filter(pk=offer.profile.proposal_id).update(**closed)
    assert search(need, asker).merged == ()


def test_the_askers_own_and_co_owned_proposals_are_left_out(need, asker):
    friend = make_user("friend@iris.test")
    offering("Mine", LEVELS, owners=[asker])
    offering("Ours", LEVELS, owners=[friend, asker])
    theirs = offering("Theirs", LEVELS, owners=[friend])
    assert ids(search(need, asker).merged) == [theirs.pk]


def test_a_proposal_is_not_matched_with_its_co_owners_other_work():
    lead, partner = make_user("lead@iris.test"), make_user("partner@iris.test")
    mine = needing("Flood forecast", PLAN, owners=[lead, partner])
    add_item(mine.profile, "offer", "Water levels", PLAN)
    offering("The partner's other proposal", LEVELS, owners=[partner])
    theirs = offering("Theirs", LEVELS)
    assert ids(search(mine, lead).merged) == [theirs.pk]


def test_a_deactivated_asker_finds_nothing(need, asker):
    offering("River sensors", LEVELS)
    type(asker).objects.filter(pk=asker.pk).update(is_active=False)
    assert search(need, asker).merged == ()


# -- fields --------------------------------------------------------------------


def test_another_field_is_marked_and_the_same_field_is_allowed(asker):
    mine = needing("Flood forecast", PLAN, area="Computing", owners=[asker])
    same = offering("Same", LEVELS, area="Computing")
    other = offering("Other", LEVELS, area="Civil Engineering")
    unknown = offering("No Area", LEVELS)
    marked = {one.item_id: one.other_field for one in search(mine, asker).best}
    assert marked == {same.pk: False, other.pk: True, unknown.pk: False}


def test_another_field_wins_a_tie_but_not_a_better_score(asker):
    mine = needing("Flood forecast", PLAN, area="Computing", owners=[asker])
    same = offering("Same", LEVELS, area="Computing")
    other = offering("Other", LEVELS, area="Civil Engineering")
    assert ids(search(mine, asker, reranker=Reranker(scores=0.5)).best) == [other.pk, same.pk]
    better = offering("Better", "The forecast gets observed water levels.", area="Computing")
    assert ids(search(mine, asker).best)[0] == better.pk


def test_a_typed_idea_has_no_area_so_nothing_is_called_another_field(need, asker):
    offering("Other", LEVELS, area="Civil Engineering")
    assert [one.other_field for one in search(need, asker).best] == [False]


# -- how many ------------------------------------------------------------------


def test_at_most_fifty_are_candidates_and_eight_are_judged(need, asker):
    for number in range(MAX_CANDIDATES + 5):
        offering(f"Sensors {number}", LEVELS)
    reranker = Reranker()
    result = search(need, asker, reranker=reranker)
    assert len(result.merged) == 50 and len(reranker.sent[0][1]) == 50
    assert len(result.best) == MAX_JUDGED == 8


# -- when things change or fail ------------------------------------------------


@pytest.mark.parametrize("change", [{"proposal_visibility": "private"}, {"abstract": "They removed that sentence."}])
def test_a_proposal_that_closes_during_the_search_is_left_out(need, asker, change):
    closing, staying = offering("Closing", LEVELS), offering("Staying", LEVELS)
    embedder = Embedder(during=lambda: Record.objects.filter(pk=closing.profile.proposal_id).update(**change))
    reranker = Reranker()
    assert ids(search(need, asker, embedder, reranker).best) == [staying.pk]
    assert len(reranker.sent[0][1]) == 1


def test_a_proposal_that_closes_just_before_reranking_is_sent_without(need, asker, monkeypatch):
    """The access check passes, the Proposal closes, and the check before the send catches it."""
    closing, staying = offering("Closing", LEVELS), offering("Staying", LEVELS)
    asked = []
    real = OtherTeams.still_open

    def closes_after_the_second_read(self, found):
        found = real(self, found)
        asked.append(1)
        if len(asked) == 2:
            Record.objects.filter(pk=closing.profile.proposal_id).update(ai_consent=False)
        return found

    monkeypatch.setattr(OtherTeams, "still_open", closes_after_the_second_read)
    reranker = Reranker()
    assert ids(search(need, asker, reranker=reranker).best) == [staying.pk]
    assert [len(sent) for _, sent in reranker.sent] == [1]


@pytest.mark.parametrize("failure", [VoyageError("down", kind=ErrorKind.TIMEOUT), AdmissionDenied("lane_busy")])
def test_with_voyage_down_the_search_still_works_by_keyword(need, asker, failure):
    offer = offering("River sensors", LEVELS)
    embedder, reranker = Embedder(fails=failure), Reranker(fails=failure)
    root = CompositionRoot(embedder=embedder, reranker=reranker)
    with use_composition_root(root):
        finder = searcher_for(need, asker)
        first, second = finder.offers_for(need), finder.offers_for(need)
    assert ids(first.best) == ids(second.best) == [offer.pk]
    assert first.meaning == ()
    assert finder.meaning_failed and finder.reranking_failed
    # A vendor that is down is asked once, not once per need.
    assert len(embedder.asked) == len(reranker.sent) == 1


def test_a_bug_is_not_taken_for_an_outage(need, asker):
    offering("River sensors", LEVELS)
    with pytest.raises(KeyError):
        search(need, asker, Embedder(fails=KeyError("bug")))


def test_nothing_is_sent_once_the_askers_text_may_not_be(need, asker):
    offering("River sensors", LEVELS)
    embedder, reranker = Embedder(), Reranker()
    with pytest.raises(StepFailed) as failed:
        search(need, asker, embedder, reranker, allowed=lambda: False)
    assert failed.value.reason == NO_LONGER_ALLOWED
    assert embedder.asked == [] and reranker.sent == []


def test_searching_with_a_typed_idea_stores_no_vector_of_it(need, asker):
    offering("River sensors", LEVELS)
    search(need, asker)
    assert not ProfileItemEmbedding.objects.filter(item=need).exists()


def test_becoming_a_co_owner_takes_effect_at_once(need, asker):
    offer = offering("River sensors", LEVELS)
    joins = Embedder(during=lambda: RecordOwner.objects.create(record=offer.profile.proposal, user=asker))
    assert search(need, asker, joins).best == ()


def test_no_open_proposal_costs_nothing(need, asker):
    embedder, reranker = Embedder(), Reranker()
    open_proposal("Nothing read in it yet", LEVELS)
    assert search(need, asker, embedder, reranker).best == ()
    assert embedder.asked == [] and reranker.sent == []
