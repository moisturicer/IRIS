"""What the database itself enforces for UniLink (IR-1453)."""

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.accounts.deletion import registry
from apps.ai.models import (
    EmbeddingSpace,
    Match,
    MatchPair,
    MatchRun,
    PairNotice,
    PaperLink,
    ProfileItem,
    ProfileItemEmbedding,
    UniLinkSubmission,
    VECTOR_COLUMN_DIMENSIONS,
    WorkProfile,
)
from apps.records.models import Record, RecordType
from core.enums import RecordTypeName

pytestmark = pytest.mark.django_db

QUOTE = "We will validate the forecast against observed water levels."
VECTOR = [0.1] * VECTOR_COLUMN_DIMENSIONS


@pytest.fixture
def owner():
    return get_user_model().objects.create_user(email="unilink-owner@iris.test", password="x")


@pytest.fixture
def proposals(owner):
    kind = RecordType.objects.get_or_create(name=RecordTypeName.PROPOSAL)[0]
    return [Record.objects.create(title=title, record_type=kind, added_by=owner)
            for title in ("Flood forecast", "River sensors")]


@pytest.fixture
def paper(owner):
    kind = RecordType.objects.get_or_create(name=RecordTypeName.THESIS_RESEARCH)[0]
    return Record.objects.create(title="An older forecast", record_type=kind, added_by=owner)


@pytest.fixture
def idea(owner):
    return UniLinkSubmission.objects.create(owner=owner, kind="text", title="Floods", text=QUOTE)


@pytest.fixture
def space():
    return EmbeddingSpace.objects.first() or pytest.fail("migrations seed one embedding space")


def refused(call):
    with pytest.raises(IntegrityError), transaction.atomic():
        call()


def item(profile, **changes):
    fields = {"kind": "need", "type": "data", "text": "Observed water levels", "quote": QUOTE,
              "found_by": "implied", "section": "main", **changes}
    return ProfileItem.objects.create(profile=profile, **fields)


# -- submissions -------------------------------------------------------------


def test_a_submission_is_typed_text_or_a_proposal_never_both(owner, proposals):
    UniLinkSubmission.objects.create(owner=owner, kind="proposal", proposal=proposals[0])
    for fields in (
        {"kind": "text", "text": ""},
        {"kind": "text", "text": QUOTE, "proposal": proposals[0]},
        {"kind": "proposal"},
        {"kind": "proposal", "proposal": proposals[0], "text": QUOTE},
    ):
        refused(lambda: UniLinkSubmission.objects.create(owner=owner, **fields))


def test_a_failure_always_says_why(owner, idea):
    refused(lambda: UniLinkSubmission.objects.filter(pk=idea.pk).update(state="failed"))
    refused(lambda: WorkProfile.objects.create(submission=idea, text_hash="a", state="failed"))
    profile = WorkProfile.objects.create(submission=idea, text_hash="a")
    refused(lambda: MatchRun.objects.create(profile=profile, state="failed"))


# -- profiles ----------------------------------------------------------------


def test_a_profile_belongs_to_exactly_one_thing(idea, proposals, paper):
    subjects = {"submission": idea, "proposal": proposals[0], "paper": paper}
    for name, subject in subjects.items():
        WorkProfile.objects.create(text_hash="a", **{name: subject})
    refused(lambda: WorkProfile.objects.create(text_hash="b"))
    names = list(subjects)
    for left, right in ((0, 1), (0, 2), (1, 2)):
        both = {names[i]: subjects[names[i]] for i in (left, right)}
        refused(lambda: WorkProfile.objects.create(text_hash="b", **both))
    refused(lambda: WorkProfile.objects.create(text_hash="b", **subjects))


def test_a_profile_is_unique_per_text_version(idea, proposals, paper):
    for subject in ({"submission": idea}, {"proposal": proposals[0]}, {"paper": paper}):
        WorkProfile.objects.create(text_hash="a", **subject)
        WorkProfile.objects.create(text_hash="b", **subject)
        refused(lambda: WorkProfile.objects.create(text_hash="a", **subject))


def test_a_main_result_has_a_quote_and_is_not_a_guess(idea):
    profile = WorkProfile.objects.create(submission=idea, text_hash="a")
    item(profile)
    refused(lambda: item(profile, quote=""))
    for guess in ("likely", "similar", "general"):
        refused(lambda: item(profile, found_by=guess))
        item(profile, found_by=guess, section="more")


def test_an_item_type_comes_from_the_closed_list(idea):
    profile = WorkProfile.objects.create(submission=idea, text_hash="a")
    for name in ProfileItem.Type.values:
        item(profile, type=name)
    refused(lambda: item(profile, type="money"))
    refused(lambda: item(profile, type=""))
    item(profile, type="", quote="", found_by="general", section="more")


# -- vectors -----------------------------------------------------------------


def test_only_a_proposal_or_paper_item_may_have_a_vector(idea, proposals, paper, space):
    def embed(profile):
        return ProfileItemEmbedding.objects.create(
            item=item(profile), space=space, embedding=VECTOR, source_hash="a")

    embed(WorkProfile.objects.create(proposal=proposals[0], text_hash="a"))
    embed(WorkProfile.objects.create(paper=paper, text_hash="a"))
    private = WorkProfile.objects.create(submission=idea, text_hash="a")
    refused(lambda: embed(private))
    refused(lambda: ProfileItemEmbedding.objects.bulk_create(
        [ProfileItemEmbedding(item=item(private), space=space, embedding=VECTOR, source_hash="a")]))


def test_a_vector_cannot_reach_a_private_item_by_moving_things(idea, proposals, space):
    private = WorkProfile.objects.create(submission=idea, text_hash="a")
    public = WorkProfile.objects.create(proposal=proposals[0], text_hash="a")
    mine, theirs = item(private), item(public)
    vector = ProfileItemEmbedding.objects.create(item=theirs, space=space, embedding=VECTOR, source_hash="a")
    refused(lambda: ProfileItemEmbedding.objects.filter(pk=vector.pk).update(item=mine))
    refused(lambda: ProfileItem.objects.filter(pk=theirs.pk).update(profile=private))
    refused(lambda: WorkProfile.objects.filter(pk=public.pk).update(proposal=None, submission=idea))
    # Every other change to a profile or an item still works.
    WorkProfile.objects.filter(pk=public.pk).update(state="done")
    ProfileItem.objects.filter(pk=theirs.pk).update(plain="River heights")


def test_one_vector_per_item_and_space(proposals, space):
    need = item(WorkProfile.objects.create(proposal=proposals[0], text_hash="a"))
    ProfileItemEmbedding.objects.create(item=need, space=space, embedding=VECTOR, source_hash="a")
    refused(lambda: ProfileItemEmbedding.objects.create(item=need, space=space, embedding=VECTOR, source_hash="b"))


# -- matches, notices and paper links ----------------------------------------


@pytest.fixture
def matched(idea, proposals, paper):
    """A finished submission with a match and a paper link."""
    need = item(WorkProfile.objects.create(submission=idea, text_hash="a"))
    offer = item(WorkProfile.objects.create(proposal=proposals[1], text_hash="a"), kind="offer", found_by="stated")
    run = MatchRun.objects.create(profile=need.profile, submission=idea)
    match = Match.objects.create(run=run, proposal=proposals[1], rank=1)
    pair = MatchPair.objects.create(match=match, need=need, offer=offer, direction="they_offer", verdict="full",
                                    need_quote=QUOTE, offer_quote="We record hourly water levels.")
    PaperLink.objects.create(submission=idea, paper=paper, label="related")
    return pair


def test_a_match_pair_has_both_quotes(matched):
    refused(lambda: MatchPair.objects.filter(pk=matched.pk).update(offer_quote=""))
    refused(lambda: MatchPair.objects.filter(pk=matched.pk).update(need_quote=""))


def test_a_proposal_is_matched_once_per_run(matched, proposals):
    run = matched.match.run
    refused(lambda: Match.objects.create(run=run, proposal=proposals[1], rank=2))
    refused(lambda: Match.objects.create(run=run, proposal=proposals[0], rank=1))


def test_deleting_a_submission_deletes_everything_under_it(matched, idea, proposals):
    idea.delete()
    for model in (UniLinkSubmission, MatchRun, Match, MatchPair, PaperLink):
        assert not model.objects.exists(), model.__name__
    # The other team's own profile stays.
    assert WorkProfile.objects.get().proposal == proposals[1]
    assert ProfileItem.objects.get().kind == "offer"


def test_deleting_an_offer_removes_it_from_the_match(matched, proposals):
    WorkProfile.objects.filter(proposal=proposals[1]).delete()
    assert not MatchPair.objects.exists()


def test_a_pair_is_told_once_in_either_order(proposals):
    first, second = sorted(proposals, key=lambda proposal: proposal.pk)
    PairNotice.objects.create(first=first, second=second)
    refused(lambda: PairNotice.objects.create(first=first, second=second))
    refused(lambda: PairNotice.objects.create(first=second, second=first))
    refused(lambda: PairNotice.objects.create(first=first, second=first))


def test_a_paper_link_has_one_subject_and_builds_on_needs_both_quotes(idea, proposals, paper):
    refused(lambda: PaperLink.objects.create(paper=paper, label="related"))
    refused(lambda: PaperLink.objects.create(submission=idea, proposal=proposals[0], paper=paper, label="related"))
    refused(lambda: PaperLink.objects.create(proposal=proposals[0], paper=paper, label="builds_on", paper_quote="x"))
    PaperLink.objects.create(proposal=proposals[0], paper=paper, label="builds_on", paper_quote="x", project_quote="y")
    refused(lambda: PaperLink.objects.create(proposal=proposals[0], paper=paper, label="related"))


def test_an_account_deletion_takes_the_persons_ideas():
    assert registry.RELATIONS["ai.UniLinkSubmission.owner"].action == registry.DELETE
