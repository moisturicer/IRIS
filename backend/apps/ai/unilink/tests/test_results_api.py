"""What a person sees of a finished search, over HTTP (IR-1454, ADR-081 §8, ADR-082 §8)."""

import json

import pytest
from django.urls import reverse

from apps.ai.models import Match, MatchPair, MatchRun, PaperLink, ProfileItem, UniLinkSubmission, WorkProfile
from apps.ai.tests.corpus import make_user, released_for_ai
from apps.records.models import Author, Record, RecordType
from core.enums import PipelineStatus, RecordTypeName, RoleName

from .test_submission_api import IDEA, client_for, detail, proposal

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

LEVELS = "We will check the forecast against observed water levels."
FORECAST = "We want to forecast river floods."
STATIONS = "We record hourly river levels at eight stations."
WARNING = "We hope to warn villages before the river rises."
THEIRS = f"{STATIONS} {WARNING}"
#: What the AI worked out about the other team. None of it may be returned.
SECRET = "SECRET-GUESS"


@pytest.fixture(autouse=True)
def unilink_on(settings):
    settings.AI_UNILINK_ENABLED = True


@pytest.fixture
def owner():
    return make_user("owner@iris.test")


@pytest.fixture
def other():
    return make_user("other@iris.test")


def item(profile, kind, text, quote, *, section="main", found_by="stated", **fields):
    return ProfileItem.objects.create(
        profile=profile, kind=kind, text=text, quote=quote, section=section, found_by=found_by,
        **{"type": "data", **fields})


def paper(title="River gauges of Cebu", **fields):
    record = Record.objects.create(
        title=title, abstract="A public paper. Gauge records are public.", pipeline_status=PipelineStatus.PUBLISHED, year_accomplished=2024,
        record_type=RecordType.objects.get_or_create(name=RecordTypeName.THESIS_RESEARCH)[0], **fields)
    Author.objects.create(record=record, name="Lina Cruz")
    return released_for_ai(record)


@pytest.fixture
def found(owner, other):
    """An idea whose finished search matched one team in both directions and one paper."""
    submission = UniLinkSubmission.objects.create(owner=owner, kind="text", title="Floods", text=IDEA, state="done")
    mine = WorkProfile.objects.create(submission=submission, text_hash="a", state="done")
    project = proposal(other, title="River stations")
    Record.objects.filter(pk=project.pk).update(abstract=THEIRS)
    project.refresh_from_db()
    theirs = WorkProfile.objects.create(proposal=project, text_hash="b", state="done")
    run = MatchRun.objects.create(profile=mine, submission=submission, state="done")
    match = Match.objects.create(run=run, proposal=project, rank=1, other_field=True)
    need = item(mine, "need", "Observed water levels", LEVELS, found_by="implied", importance="critical",
                question="Where will the levels come from?", plain="Regular measurements", ideal_offer="IMAGINED")
    offer = item(mine, "offer", "Flood forecast", FORECAST, type="method")
    MatchPair.objects.create(
        match=match, need=need, offer=item(theirs, "offer", SECRET, STATIONS), direction="they_offer",
        verdict="full", need_quote=LEVELS, offer_quote=STATIONS, reason="They measure it.", concern="Cebu only.",
        judgements=[SECRET])
    MatchPair.objects.create(
        match=match, need=item(theirs, "need", SECRET, WARNING, found_by="implied", question=SECRET, plain=SECRET),
        offer=offer, direction="they_need", verdict="partial", need_quote=WARNING, offer_quote=FORECAST,
        reason=SECRET, concern=SECRET)
    PaperLink.objects.create(submission=submission, paper=paper(), label="builds_on", project_quote=LEVELS,
                             paper_quote="Gauge records are public.", reason="It publishes gauge data.")
    submission.project, submission.mine, submission.match = project, mine, match
    return submission


def read(user, submission):
    response = client_for(user).get(detail(submission.pk))
    assert response.status_code == 200
    return response.json()


# -- what is shown --------------------------------------------------------------


def test_a_match_shows_the_need_who_fills_it_and_both_quotes(found, owner):
    body = read(owner, found)
    gap, offer = body["gaps"][0], body["offers"][0]
    assert (gap["text"], gap["quote"], gap["importance"]) == ("Observed water levels", LEVELS, "critical")
    match, = body["matches"]
    assert match["other_field"] is True
    assert set(match["proposal"]) == {
        "id", "title", "abstract", "classification_name", "authors", "pipeline_status", "status_label"}
    assert match["pairs"] == [
        {"direction": "they_offer", "item": gap["id"], "verdict": "full", "your_quote": LEVELS,
         "their_quote": STATIONS, "reason": "They measure it.", "concern": "Cebu only."},
        {"direction": "they_need", "item": offer["id"], "verdict": "partial", "your_quote": FORECAST,
         "their_quote": WARNING, "reason": "", "concern": ""}]


def test_nothing_the_ai_worked_out_about_the_other_team_is_returned(found, owner, other):
    text = json.dumps(read(owner, found))
    assert SECRET not in text
    assert other.email not in text
    # The imagined offer is only ever searched with (ADR-082 §12).
    assert "IMAGINED" not in text and "ideal_offer" not in text


def test_a_pair_resting_on_a_guess_about_the_other_team_is_left_out(found, owner):
    ProfileItem.objects.filter(profile__proposal=found.project, kind="offer").update(
        section="more", found_by="likely")
    assert [pair["direction"] for pair in read(owner, found)["matches"][0]["pairs"]] == ["they_need"]


def test_a_paper_shows_both_quotes(found, owner):
    link, = read(owner, found)["papers"]
    assert link["label"] == "builds_on" and link["paper_quote"] == "Gauge records are public."
    assert link["paper"]["abstract"] and "classification_name" in link["paper"]
    assert (link["paper"]["title"], link["paper"]["authors"], link["paper"]["year"]) == (
        "River gauges of Cebu", ["Lina Cruz"], 2024)


def test_more_to_consider_names_only_projects_the_reader_can_open(found, owner):
    seen, hidden = paper("Seen"), paper("Hidden")
    Record.objects.filter(pk=hidden.pk).update(pipeline_status=PipelineStatus.IN_REVIEW)
    item(found.mine, "need", "Rainfall", "", section="more", found_by="similar",
         question="Do you have it?", seen_in=[seen.pk, hidden.pk])
    more, = read(owner, found)["more"]
    assert more["seen_in"] == [{"id": seen.pk, "title": "Seen"}]


# -- before it is finished -------------------------------------------------------


def test_the_gaps_show_before_the_matches(found, owner):
    MatchRun.objects.update(state="running")
    UniLinkSubmission.objects.update(state="matching")
    body = read(owner, found)
    assert len(body["gaps"]) == 1
    assert (body["matches"], body["papers"]) == (None, None)


def test_nothing_shows_before_the_gaps(found, owner):
    WorkProfile.objects.filter(pk=found.mine.pk).update(state="running")
    MatchRun.objects.all().delete()
    body = read(owner, found)
    assert [body[part] for part in ("gaps", "offers", "more", "matches", "papers")] == [None] * 5


def test_no_match_is_an_empty_list(found, owner):
    Match.objects.all().delete()
    PaperLink.objects.all().delete()
    body = read(owner, found)
    assert (body["matches"], body["papers"]) == ([], [])


# -- access that changed between the search and the read ---------------------------


@pytest.mark.parametrize("closed", [
    {"proposal_visibility": "private"},
    {"ai_consent": False},
    {"is_embargoed": True, "embargo_released_at": None},
    {"is_ip": True},
    {"pipeline_status": PipelineStatus.APPROVED},
    {"is_deleted": True},
])
def test_a_proposal_that_closed_is_gone_from_the_next_read(found, owner, closed):
    Record.objects.filter(pk=found.project.pk).update(**closed)
    body = read(owner, found)
    assert body["matches"] == []
    assert "River stations" not in json.dumps(body)


def test_a_quote_the_other_team_removed_is_gone(found, owner):
    Record.objects.filter(pk=found.project.pk).update(abstract=WARNING)
    assert [pair["their_quote"] for pair in read(owner, found)["matches"][0]["pairs"]] == [WARNING]
    Record.objects.filter(pk=found.project.pk).update(abstract="Something else entirely.")
    assert read(owner, found)["matches"] == []


@pytest.mark.parametrize("closed", [
    {"pipeline_status": PipelineStatus.IN_REVIEW}, {"is_embargoed": True, "embargo_released_at": None}, {"is_deleted": True}])
def test_a_paper_that_closed_is_gone_from_the_next_read(found, owner, closed):
    Record.objects.filter(title="River gauges of Cebu").update(**closed)
    assert read(owner, found)["papers"] == []


def test_your_own_closed_proposal_shows_nothing(owner):
    own = proposal(owner)
    submission = UniLinkSubmission.objects.create(owner=owner, kind="proposal", proposal=own, state="done")
    item(WorkProfile.objects.create(proposal=own, text_hash="c", state="done"), "offer", "Forecast", FORECAST)
    assert len(read(owner, submission)["offers"]) == 1
    Record.objects.filter(pk=own.pk).update(proposal_visibility="private")
    assert read(owner, submission)["offers"] is None


# -- papers and proposals from a Record's page ---------------------------------------


@pytest.fixture
def continued(other):
    """An open Proposal that could build on a paper."""
    project, source = proposal(other, title="River stations"), paper()
    return PaperLink.objects.create(proposal=project, paper=source, label="builds_on", project_quote=FORECAST,
                                    paper_quote="Gauge records are public.", reason=SECRET)


def build_on(user, record):
    return client_for(user).get(reverse("record-build-on", args=[record.pk]))


def test_a_proposals_own_team_sees_the_papers_and_why(continued, other):
    link, = build_on(other, continued.proposal).json()["papers"]
    assert (link["paper"]["title"], link["reason"]) == ("River gauges of Cebu", SECRET)


def test_someone_else_who_can_open_the_proposal_sees_no_ai_reason(continued):
    link, = build_on(make_user("rdco@iris.test", RoleName.RDCO), continued.proposal).json()["papers"]
    assert (link["project_quote"], link["reason"]) == (FORECAST, "")


def test_a_paper_lists_open_proposals_as_cards_only(continued, owner):
    body = build_on(owner, continued.paper).json()
    card, = body["proposals"]
    assert list(card) == ["proposal"] and card["proposal"]["title"] == "River stations"
    assert SECRET not in json.dumps(body) and FORECAST not in json.dumps({**card["proposal"], "abstract": ""})


@pytest.mark.parametrize("changed", ["proposal", "paper"])
def test_a_quote_that_was_taken_out_takes_the_link_with_it(continued, owner, other, changed):
    Record.objects.filter(pk=getattr(continued, changed).pk).update(abstract="Something else now.")
    assert build_on(owner, continued.paper).json() == {"proposals": []}
    assert build_on(other, continued.proposal).json() == {"papers": []}


def test_a_related_paper_is_not_one_to_build_on(continued, owner, other):
    PaperLink.objects.update(label="related")
    assert build_on(other, continued.proposal).json() == {"papers": []}
    assert build_on(owner, continued.paper).json() == {"proposals": []}


def test_a_closed_proposal_leaves_both_pages(continued, owner, other):
    Record.objects.filter(pk=continued.proposal_id).update(proposal_visibility="private")
    assert build_on(owner, continued.paper).json() == {"proposals": []}
    assert build_on(other, continued.proposal).json() == {"papers": []}


def test_someone_who_cannot_open_the_proposal_gets_a_missing_ones_404(continued, owner):
    assert build_on(owner, continued.proposal).status_code == 404


def test_the_page_is_missing_while_unilink_is_off(continued, owner, settings):
    settings.AI_UNILINK_ENABLED = False
    assert build_on(owner, continued.paper).status_code == 404
