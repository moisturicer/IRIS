"""Storing and searching what Proposals and papers offer and need (IR-1456).

Real rows and vectors, a word-hashing embedder, no vendor.
"""

import random

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.db import DataError, connection
from pgvector.django import CosineDistance

from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.index_health import exact_scan, index_scan, measure_index_recall
from apps.ai.models import EmbeddingSpace, ProfileItem, ProfileItemEmbedding, UniLinkSubmission, WorkProfile
from apps.ai.providers.errors import ErrorKind
from apps.ai.providers.fakes import DeterministicEmbeddingProvider
from apps.ai.providers.voyage import VoyageError
from apps.ai.tests.corpus import DIMENSIONS, make_user
from apps.ai.unilink.formats import MODEL_UNAVAILABLE, NO_LONGER_ALLOWED, StepFailed
from apps.ai.unilink.index import by_meaning, by_words, index_missing, index_profile, main_items
from apps.records.models import Record

from .builders import add_item, needing, offering, open_proposal, profile_of, published_paper

pytestmark = pytest.mark.django_db

LEVELS = "We record hourly water levels at stations R1 and R2."
KITES = "We will lend our weather kites to schools."


class Embedder(DeterministicEmbeddingProvider):
    """Remembers what it was sent, and can do something while it answers."""

    def __init__(self, dimensions=DIMENSIONS, during=None, fails=None):
        super().__init__(dimensions=dimensions)
        self.sent, self.during, self.fails = [], during, fails

    def embed_documents(self, texts):
        self.sent += texts
        if self.fails:
            raise self.fails
        vectors = super().embed_documents(texts)
        if self.during:
            self.during()
        return vectors


@pytest.fixture
def space():
    found = EmbeddingSpace.objects.filter(state="active").first()
    return found or pytest.fail("migrations seed one active embedding space")


def vectors_of(item):
    return ProfileItemEmbedding.objects.filter(item__profile=item.profile)


# -- searching ----------------------------------------------------------------


def test_an_offer_is_found_by_one_shared_word():
    levels, kites = offering("River sensors", LEVELS), offering("Kites", KITES)
    offers = main_items("offer")
    assert by_words(offers, "observed water levels for a flood forecast", 10) == [levels.pk]
    assert by_words(offers, "kite", 10) == [kites.pk]


@pytest.mark.parametrize("text", ["", "  ", "the of and", "!!! & | ( '"])
def test_words_that_say_nothing_find_nothing(text):
    offering("River sensors", LEVELS)
    assert by_words(main_items("offer"), text, 10) == []


def test_an_offer_is_found_by_meaning(space):
    embedder = Embedder()
    levels, kites = offering("River sensors", LEVELS), offering("Kites", KITES)
    for item in (levels, kites):
        assert index_profile(item.profile_id, embedder=embedder) == 1
    nearest = by_meaning(main_items("offer"), embedder.embed_query("hourly water levels at stations"), space, 10)
    assert nearest == [levels.pk, kites.pk]


def test_only_finished_main_items_of_the_asked_kind_are_searched():
    offer, need = offering("River sensors", LEVELS), needing("Flood forecast", LEVELS)
    add_item(offer.profile, "offer", "Water levels, perhaps", LEVELS, found_by="likely", section="more")
    unfinished = profile_of(proposal=open_proposal("Half read", LEVELS), state="failed")
    add_item(unfinished, "offer", "Water levels", LEVELS)
    assert by_words(main_items("offer"), "water levels", 10) == [offer.pk]
    assert by_words(main_items("need"), "water levels", 10) == [need.pk]


def test_a_paper_is_found_by_its_open_ends():
    paper = published_paper("An older forecast", "Future work should add live river levels.")
    end = add_item(profile_of(paper=paper), "open_end", "Live river levels", paper.abstract)
    assert by_words(main_items("open_end"), "river levels", 10) == [end.pk]


# -- the vector index against an exact scan -----------------------------------


def test_the_vector_index_agrees_with_an_exact_scan(space):
    profile = profile_of(proposal=open_proposal("Many offers", "x"))
    # Random, because vectors at equal distances have no true order to agree with.
    numbers = random.Random(0)
    ProfileItemEmbedding.objects.bulk_create(
        ProfileItemEmbedding(item=add_item(profile, "offer", f"Offer {n}", "a b c"), space=space, source_hash="a",
                             embedding=[numbers.gauss(0, 1) for _ in range(DIMENSIONS)])
        for n in range(120))
    result = measure_index_recall(ProfileItemEmbedding, space_id=space.pk, probes=20)
    assert result.used_index and result.recall >= 0.99


def test_one_offer_among_many_nearer_paper_items_is_still_found(space, settings):
    """The approximate index filters after it looks, so it would miss this one."""
    settings.AI_HNSW_EF_SEARCH = 10
    embedder = Embedder()
    query = embedder.embed_query("water levels")
    paper = profile_of(paper=published_paper("Levels", "x"))
    near = embedder.embed_documents(["water levels"])[0]
    ends = [add_item(paper, "open_end", "Water levels", "a b c") for _ in range(300)]
    ProfileItemEmbedding.objects.bulk_create(
        ProfileItemEmbedding(item=end, space=space, embedding=near, source_hash="a") for end in ends)
    offer = offering("Kites", KITES)
    index_profile(offer.profile_id, embedder=embedder)

    with index_scan(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL hnsw.ef_search = 10")
        nearest = (ProfileItemEmbedding.objects.filter(space=space)
                   .annotate(d=CosineDistance("embedding", query)).order_by("d"))
        assert offer.pk not in {row.item_id for row in nearest[:10]}
        assert by_meaning(main_items("offer"), query, space, 10) == [offer.pk]
    with exact_scan():
        assert by_meaning(main_items("offer"), query, space, 10) == [offer.pk]


# -- storing ------------------------------------------------------------------


def test_an_unchanged_item_is_not_paid_for_twice():
    item, embedder = offering("River sensors", LEVELS), Embedder()
    assert index_profile(item.profile_id, embedder=embedder) == 1
    assert index_profile(item.profile_id, embedder=embedder) == 0
    assert len(embedder.sent) == 1


def test_replacing_a_profile_leaves_no_old_rows(space):
    old, embedder = offering("River sensors", LEVELS), Embedder()
    index_profile(old.profile_id, embedder=embedder)
    record = old.profile.proposal
    old.profile.delete()
    Record.objects.filter(pk=record.pk).update(abstract=KITES)
    record.refresh_from_db()
    new = add_item(profile_of(proposal=record), "offer", "Kites", KITES)
    index_profile(new.profile_id, embedder=embedder)
    assert list(ProfileItem.objects.values_list("pk", flat=True)) == [new.pk]
    assert list(ProfileItemEmbedding.objects.values_list("item_id", flat=True)) == [new.pk]
    assert by_words(main_items("offer"), "water levels", 10) == []


def test_a_profile_replaced_while_its_vectors_are_made_gets_none():
    item = offering("River sensors", LEVELS)
    embedder = Embedder(during=lambda: WorkProfile.objects.filter(pk=item.profile_id).delete())
    assert index_profile(item.profile_id, embedder=embedder) == 0
    assert not ProfileItemEmbedding.objects.exists()


def test_a_vector_of_the_wrong_size_is_refused_before_sending():
    item, embedder = offering("River sensors", LEVELS), Embedder(dimensions=8)
    with pytest.raises(ImproperlyConfigured):
        index_profile(item.profile_id, embedder=embedder)
    assert embedder.sent == []


def test_a_vector_of_the_wrong_size_is_refused_by_the_database(monkeypatch):
    item, embedder = offering("River sensors", LEVELS), Embedder()
    monkeypatch.setattr(embedder, "embed_documents", lambda texts: [[0.1] * 8 for _ in texts])
    with pytest.raises(DataError):
        index_profile(item.profile_id, embedder=embedder)


# -- what may be sent ---------------------------------------------------------


def test_a_typed_idea_is_never_sent_or_stored():
    idea = UniLinkSubmission.objects.create(owner=make_user("a@iris.test"), kind="text", text=LEVELS)
    item, embedder = add_item(profile_of(submission=idea), "offer", "Water levels", LEVELS), Embedder()
    assert index_profile(item.profile_id, embedder=embedder) == 0
    assert embedder.sent == [] and not vectors_of(item).exists()


@pytest.mark.parametrize("closed", [
    {"proposal_visibility": "private"}, {"is_embargoed": True, "embargo_released_at": None}, {"ai_consent": False},
    {"abstract": "They removed that sentence."},
])
def test_a_proposal_that_closed_or_changed_is_not_sent(closed):
    item, embedder = offering("River sensors", LEVELS), Embedder()
    Record.objects.filter(pk=item.profile.proposal_id).update(**closed)
    with pytest.raises(StepFailed) as failed:
        index_profile(item.profile_id, embedder=embedder)
    assert failed.value.reason == NO_LONGER_ALLOWED
    assert embedder.sent == [] and not vectors_of(item).exists()


def test_only_a_published_and_released_paper_is_sent():
    paper = published_paper("An older forecast", "Future work should add live river levels.")
    item, embedder = add_item(profile_of(paper=paper), "open_end", "Live levels", paper.abstract), Embedder()
    Record.objects.filter(pk=paper.pk).update(ai_consent=False)
    with pytest.raises(StepFailed):
        index_profile(item.profile_id, embedder=embedder)
    Record.objects.filter(pk=paper.pk).update(ai_consent=True)
    assert index_profile(item.profile_id, embedder=embedder) == 1


def test_a_vendor_outage_is_named_and_a_bug_is_not_hidden():
    item = offering("River sensors", LEVELS)
    with pytest.raises(StepFailed) as failed:
        index_profile(item.profile_id, embedder=Embedder(fails=VoyageError("down", kind=ErrorKind.TIMEOUT)))
    assert failed.value.reason == MODEL_UNAVAILABLE
    with pytest.raises(KeyError):
        index_profile(item.profile_id, embedder=Embedder(fails=KeyError("bug")))


def test_the_configured_embedder_is_used_when_none_is_given():
    item, embedder = offering("River sensors", LEVELS), Embedder()
    with use_composition_root(CompositionRoot(embedder=embedder)):
        assert index_profile(item.profile_id) == 1
    assert len(embedder.sent) == 1


# -- catching up ---------------------------------------------------------------


def test_catching_up_skips_refused_readings_without_using_up_its_limit():
    closed, first, second = offering("Closed", LEVELS), offering("Sensors", LEVELS), offering("Kites", KITES)
    Record.objects.filter(pk=closed.profile.proposal_id).update(ai_consent=False)
    with use_composition_root(CompositionRoot(embedder=Embedder())):
        index_missing(Record.objects.all(), limit=1)
        assert vectors_of(first).exists() and not vectors_of(second).exists()
        index_missing(Record.objects.all(), limit=1)
    assert vectors_of(second).exists() and not vectors_of(closed).exists()


def test_catching_up_stops_at_the_first_outage():
    offering("Sensors", LEVELS), offering("Kites", KITES)
    embedder = Embedder(fails=VoyageError("down", kind=ErrorKind.TIMEOUT))
    with use_composition_root(CompositionRoot(embedder=embedder)):
        index_missing(Record.objects.all())
    assert len(embedder.sent) == 1
