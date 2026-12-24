"""When a Proposal or paper closes, what UniLink stored about it is deleted (IR-1454, ADR-081 §9)."""

import pytest
from django.db import transaction

from apps.accounts.deletion.service import confirm_deletion, request_deletion
from apps.ai import tasks
from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.models import (
    Match, MatchPair, MatchRun, PairNotice, PaperLink, ProfileItem, ProfileItemEmbedding, UniLinkSubmission,
    WorkProfile,
)
from apps.ai.tests.corpus import make_user
from apps.ai.unilink import profiles
from apps.ai.unilink.index import index_profile
from apps.notifications.models import Notification
from apps.records.models import Record, RecordOwner
from core.enums import PipelineStatus, RoleName

from .builders import add_item, open_proposal, profile_of, published_paper
from .test_matching import LEVELS, PLAN, Judge
from .test_opening import opened
from .test_search import Embedder, Reranker
from .test_submission_api import client_for, detail

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

GAUGES = "Gauge records for ten rivers are public."


@pytest.fixture(autouse=True)
def unilink_on(settings):
    settings.AI_UNILINK_ENABLED = True


@pytest.fixture
def ana():
    return make_user("ana@iris.test")


@pytest.fixture
def ben():
    return make_user("ben@iris.test")


@pytest.fixture
def flood(ana):
    record = open_proposal("Flood forecast", PLAN, owners=[ana])
    add_item(profile_of(proposal=record), "need", "Observed water levels", PLAN, ideal_offer=LEVELS)
    return record


@pytest.fixture
def river(ben):
    record = open_proposal("River stations", LEVELS, owners=[ben])
    profile = profile_of(proposal=record)
    add_item(profile, "offer", "Water levels", LEVELS)
    index_profile(profile.pk, embedder=Embedder())
    return record


@pytest.fixture
def gauges(flood):
    paper = published_paper("River gauges", GAUGES)
    add_item(profile_of(paper=paper), "open_end", "Live levels", GAUGES)
    PaperLink.objects.create(
        proposal=flood, paper=paper, label="builds_on", project_quote=PLAN, paper_quote=GAUGES)
    return paper


@pytest.fixture
def told(flood, river):
    """Ana's Proposal opened, matched Ben's, and both teams were told."""
    opened(flood)
    assert MatchPair.objects.count() == 1 and Notification.objects.count() == 2


def close(record, **changes):
    """As every act in IRIS does it: change the Record and save it."""
    for name, value in changes.items():
        setattr(record, name, value)
    with transaction.atomic():
        record.save()


CLOSINGS = [
    {"proposal_visibility": "private"},
    {"ai_consent": False},
    {"is_embargoed": True, "embargo_released_at": None},
    {"is_ip": True, "ip_released_at": None},
    {"pipeline_status": PipelineStatus.REJECTED},
    {"is_deleted": True},
]


@pytest.mark.parametrize("changes", CLOSINGS)
def test_each_way_of_closing_deletes_what_was_stored(told, flood, river, changes):
    assert ProfileItemEmbedding.objects.filter(item__profile__proposal=river).exists()
    close(river, **changes)
    assert not WorkProfile.objects.filter(proposal=river).exists()
    assert not ProfileItemEmbedding.objects.filter(item__profile__proposal=river).exists()
    assert not Match.objects.exists() and not MatchPair.objects.exists()
    # The other team's own reading and search stay.
    assert WorkProfile.objects.filter(proposal=flood).exists()
    assert MatchRun.objects.filter(profile__proposal=flood).exists()


def test_a_notice_already_sent_stays_and_is_never_sent_again(told, flood, river):
    close(river, proposal_visibility="private")
    assert Notification.objects.count() == 2
    close(river, proposal_visibility="discoverable")
    add_item(profile_of(proposal=river), "offer", "Water levels", LEVELS)
    opened(river, Judge(**{"Flood forecast": "full"}))
    assert Match.objects.filter(proposal=flood).exists()
    assert Notification.objects.count() == 2 and PairNotice.objects.count() == 1


def test_the_owners_own_submission_about_it_ends_and_says_why(flood, gauges, ana):
    mine = UniLinkSubmission.objects.create(owner=ana, kind="proposal", proposal=flood, state="done")
    MatchRun.objects.create(profile=flood.proposal_profiles.get(), submission=mine, state="done")
    close(flood, proposal_visibility="private")
    body = client_for(ana).get(detail(mine.pk)).json()
    assert (body["state"], body["reason"], body["gaps"], body["papers"]) == (
        "failed", "no_longer_allowed", None, None)
    assert not MatchRun.objects.exists() and not PaperLink.objects.exists()


@pytest.mark.parametrize("changes", [
    {"pipeline_status": PipelineStatus.IN_REVIEW}, {"is_deleted": True},
    {"is_embargoed": True, "embargo_released_at": None}])
def test_a_withdrawn_or_embargoed_paper_is_forgotten(gauges, changes):
    close(gauges, **changes)
    assert not WorkProfile.objects.filter(paper=gauges).exists()
    assert not PaperLink.objects.exists()


def test_a_change_that_closes_nothing_deletes_nothing(told, gauges, flood, river):
    before = (WorkProfile.objects.count(), MatchPair.objects.count(), PaperLink.objects.count())
    close(river, access_count=5)
    close(gauges, access_count=5)
    assert before == (WorkProfile.objects.count(), MatchPair.objects.count(), PaperLink.objects.count())


def test_closing_while_it_is_being_matched_leaves_nothing(flood, river):
    def during():
        if Record.objects.get(pk=river.pk).proposal_visibility == "discoverable":
            close(Record.objects.get(pk=river.pk), proposal_visibility="private")

    opened(flood, Judge(during=during, **{"River stations": "full"}))
    assert not Match.objects.exists() and not Notification.objects.exists()
    assert not WorkProfile.objects.filter(proposal=river).exists()


def test_closing_while_it_is_being_read_stops_the_reading(ana):
    from .test_submission_run import EDIT, GAPS, READ, Meanwhile

    record = open_proposal("Floods", "We want to forecast river floods. " + PLAN, owners=[ana])
    model = Meanwhile(
        lambda: close(Record.objects.get(pk=record.pk), proposal_visibility="private"), 1, READ, GAPS, EDIT)
    with use_composition_root(CompositionRoot(llm=model, embedder=Embedder(), reranker=Reranker())):
        assert profiles.build(record.pk).outcome == profiles.Outcome.NOT_ALLOWED
    assert len(model.calls) == 1 and not WorkProfile.objects.exists()


def test_a_new_text_marks_the_finished_search_out_of_date(flood, ana, settings):
    from .test_submission_run import EDIT, GAPS, READ, ScriptedModel

    mine = UniLinkSubmission.objects.create(owner=ana, kind="proposal", proposal=flood, state="done")
    close(flood, abstract="We want to forecast river floods. We will check the forecast against observed water levels.")
    with use_composition_root(CompositionRoot(
            llm=ScriptedModel(READ, GAPS, EDIT), embedder=Embedder(), reranker=Reranker())):
        assert profiles.build(flood.pk).outcome == profiles.Outcome.SAVED
    mine.refresh_from_db()
    assert (mine.state, mine.reason) == ("failed", profiles.OUT_OF_DATE)


@pytest.mark.parametrize("on", [True, False])
def test_the_safety_net_finds_what_closed_without_a_signal(told, gauges, flood, river, settings, on):
    settings.AI_UNILINK_ENABLED = on
    Record.objects.filter(pk__in=[river.pk, gauges.pk]).update(is_deleted=True)
    assert WorkProfile.objects.filter(proposal=river).exists()
    tasks.forget_closed_unilink_records()
    assert not WorkProfile.objects.filter(proposal=river).exists()
    assert not WorkProfile.objects.filter(paper=gauges).exists()
    assert WorkProfile.objects.filter(proposal=flood).exists()
    assert not Match.objects.exists() and not PaperLink.objects.exists()


def test_deleting_an_account_deletes_its_ideas_and_their_results(ana, river, gauges):
    idea = UniLinkSubmission.objects.create(owner=ana, kind="text", title="Floods", text=PLAN, state="done")
    mine = profile_of(submission=idea)
    need = add_item(mine, "need", "Observed water levels", PLAN)
    run = MatchRun.objects.create(profile=mine, submission=idea, state="done")
    MatchPair.objects.create(
        match=Match.objects.create(run=run, proposal=river, rank=1), need=need,
        offer=ProfileItem.objects.get(profile__proposal=river), direction="they_offer", verdict="full",
        need_quote=PLAN, offer_quote=LEVELS)
    PaperLink.objects.create(submission=idea, paper=gauges, label="related")
    RecordOwner.objects.filter(user=ana).delete()  # an open review would hold the deletion up
    with transaction.atomic():
        confirm_deletion(request_deletion(ana).pk, make_user("admin@iris.test", RoleName.SYSTEM_ADMIN))
    assert not UniLinkSubmission.objects.exists() and not Match.objects.exists()
    assert not WorkProfile.objects.filter(submission__isnull=False).exists()
    assert not PaperLink.objects.filter(submission__isnull=False).exists()
    # Ben's own reading is his.
    assert WorkProfile.objects.filter(proposal=river).exists()
