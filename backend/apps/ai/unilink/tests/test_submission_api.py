"""Submitting an idea or a Proposal to UniLink, over HTTP (IR-1454, ADR-082 §5, §6, §9)."""

import uuid

import pytest
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from apps.ai.models import UniLinkSubmission
from apps.ai.tests.corpus import make_user, released_for_ai
from apps.ai.unilink import submissions
from apps.records.models import Record, RecordOwner, RecordType
from core.enums import PipelineStatus, ProposalVisibility, RecordTypeName, RoleName

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

IDEA = "We want to forecast river floods. We will check the forecast against observed water levels."


@pytest.fixture(autouse=True)
def unilink_on(settings):
    settings.AI_UNILINK_ENABLED = True
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def queued(monkeypatch):
    """The ids handed to the worker."""
    ids = []
    monkeypatch.setattr("apps.ai.tasks.run_unilink_submission.delay", ids.append)
    return ids


@pytest.fixture
def owner():
    return make_user("owner@iris.test")


@pytest.fixture
def stranger():
    return make_user("stranger@iris.test")


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def submit(user, **body):
    return client_for(user).post(reverse("ai-unilink-submissions"), body, format="json")


def detail(submission_id):
    return reverse("ai-unilink-submission", args=[submission_id])


def proposal(owner, *, title="Flood forecast", opened=True, kind=RecordTypeName.PROPOSAL, **fields):
    record = Record.objects.create(
        title=title, abstract=IDEA, record_type=RecordType.objects.get_or_create(name=kind)[0],
        added_by=owner, pipeline_status=PipelineStatus.IN_REVIEW,
        proposal_visibility=ProposalVisibility.DISCOVERABLE, **fields)
    RecordOwner.objects.create(record=record, user=owner, is_primary=True)
    if opened:
        released_for_ai(record)
    return record


# -- typed text --------------------------------------------------------------


def test_an_idea_is_saved_and_handed_to_the_worker(owner, queued, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        response = submit(owner, title="Flood warnings", text=IDEA)
    assert response.status_code == 202
    body = response.json()
    assert (body["kind"], body["state"], body["title"], body["proposal"]) == ("text", "queued", "Flood warnings", None)
    assert queued == [body["id"]]
    stored = UniLinkSubmission.objects.get(pk=body["id"])
    assert (stored.owner, stored.text) == (owner, IDEA)


@pytest.mark.parametrize("text", [
    "", "   ", "We want to forecast river floods.", "We want to forecast river floods",
    "Dr. Santos wants to forecast river floods, e.g. in Cebu.",
    "Floods. Rivers. Sensors.",
    "We want to forecast river\nfloods in Cebu.",
    "We study U.S. river floods.",
])
def test_less_than_two_sentences_is_refused_and_says_so(owner, queued, text):
    response = submit(owner, text=text)
    assert response.status_code == 400
    assert response.json()["text"] == ["Write at least two sentences about your idea."]
    assert not UniLinkSubmission.objects.exists()


@pytest.mark.parametrize("text", [
    IDEA,
    "we want to forecast floods. we will use sensors",
    "How do rivers flood? We will measure it!",
    "Forecast river floods in Cebu\nCheck them against water levels",
    "We measure rain, wind, etc. We will forecast floods.",
    "The local office said no. We will build a sensor.",
    "Sensors answer within 50 ms. We need more of them.",
    "We forecast floods.We need water levels.",
])
def test_two_sentences_are_enough(owner, queued, text):
    assert submit(owner, text=text).status_code == 202


def test_text_and_title_have_a_limit(owner, queued):
    long = submit(owner, text="We study floods. " + "x" * 10_000)
    assert long.status_code == 400 and "10,000" in long.json()["text"][0]
    title = submit(owner, title="x" * 501, text=IDEA)
    assert title.status_code == 400 and "500" in title.json()["title"][0]


def test_it_is_text_or_a_proposal_never_both_or_neither(owner, queued):
    mine = proposal(owner)
    assert submit(owner).status_code == 400
    assert submit(owner, text=IDEA, proposal=mine.pk).status_code == 400
    assert submit(owner, title="Mine", proposal=mine.pk).status_code == 400
    assert not UniLinkSubmission.objects.exists()


def test_the_same_idea_sent_twice_starts_one_run(owner, stranger, queued, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        first = submit(owner, title="Floods", text=IDEA)
        again = submit(owner, title="Floods", text=IDEA)
        other = submit(stranger, title="Floods", text=IDEA)
    assert again.status_code == 202
    assert again.json()["id"] == first.json()["id"]
    assert queued == [first.json()["id"], other.json()["id"]]
    # Once it has finished, asking again is a new run: other Proposals may have opened.
    UniLinkSubmission.objects.update(state="done")
    assert submit(owner, title="Floods", text=IDEA).json()["id"] != first.json()["id"]


# -- your own Proposal -------------------------------------------------------


def test_a_run_starts_from_your_own_open_proposal(owner, queued):
    mine = proposal(owner)
    response = submit(owner, proposal=mine.pk)
    assert response.status_code == 202
    assert response.json()["proposal"] == {"id": mine.pk, "title": "Flood forecast"}
    # Nothing is copied from the Record.
    stored = UniLinkSubmission.objects.get()
    assert (stored.title, stored.text) == ("", "")


def test_your_own_proposal_is_refused_until_it_is_open_and_every_reason_is_named(owner, queued):
    waiting = proposal(owner, opened=False)
    response = submit(owner, proposal=waiting.pk)
    assert response.status_code == 400
    assert response.json()["proposal"] == ["UniLink can't read this proposal yet."]
    assert response.json()["reasons"] == ["not_released", "no_consent"]
    assert not UniLinkSubmission.objects.exists()


def test_your_own_thesis_is_not_a_proposal(owner, queued):
    thesis = proposal(owner, kind=RecordTypeName.THESIS_RESEARCH)
    response = submit(owner, proposal=thesis.pk)
    assert response.status_code == 400
    assert response.json()["proposal"] == ["UniLink starts from a proposal. This is not one."]


def test_someone_elses_proposal_answers_like_one_that_does_not_exist(owner, stranger, queued):
    theirs = proposal(owner)
    adviser = make_user("adviser@iris.test", RoleName.ADVISER)
    Record.objects.filter(pk=theirs.pk).update(adviser=adviser)
    missing = submit(stranger, proposal=2_000_000_000)
    for person in (stranger, adviser):
        response = submit(person, proposal=theirs.pk)
        assert (response.status_code, response.content) == (404, missing.content)


# -- whose it is -------------------------------------------------------------


def test_only_its_owner_can_open_list_or_delete_it(owner, stranger, queued):
    mine = submit(owner, text=IDEA).json()["id"]
    missing = client_for(stranger).get(detail(uuid.uuid4()))
    for method in ("get", "delete"):
        response = getattr(client_for(stranger), method)(detail(mine))
        assert (response.status_code, response.content) == (404, missing.content)
    assert client_for(stranger).get(reverse("ai-unilink-submissions")).json()["results"] == []

    listed = client_for(owner).get(reverse("ai-unilink-submissions")).json()["results"]
    assert [row["id"] for row in listed] == [mine]
    assert client_for(owner).get(detail(mine)).json()["text"] == IDEA
    assert client_for(owner).delete(detail(mine)).status_code == 204
    assert client_for(owner).get(detail(mine)).status_code == 404
    assert not UniLinkSubmission.objects.exists()


def test_office_staff_and_the_system_admin_are_strangers_too(owner, queued):
    mine = submit(owner, text=IDEA).json()["id"]
    for role in (RoleName.RDCO, RoleName.ITSO, RoleName.SYSTEM_ADMIN):
        assert client_for(make_user(f"{role}@iris.test", role)).get(detail(mine)).status_code == 404


def test_a_draft_that_names_you_looks_missing(owner, stranger, queued):
    draft = proposal(stranger)
    Record.objects.filter(pk=draft.pk).update(pipeline_status=PipelineStatus.DRAFT, proposal_visibility="private")
    RecordOwner.objects.create(record=draft, user=owner)
    assert submit(owner, proposal=draft.pk).status_code == 404


def test_signed_out_is_refused(queued):
    anyone = APIClient()
    assert anyone.post(reverse("ai-unilink-submissions"), {"text": IDEA}, format="json").status_code == 401
    assert anyone.get(reverse("ai-unilink-submissions")).status_code == 401
    assert anyone.get(detail(uuid.uuid4())).status_code == 401
    assert anyone.delete(detail(uuid.uuid4())).status_code == 401


def test_leaving_a_proposals_team_takes_its_submission_away(owner, stranger, queued):
    mine = proposal(owner)
    submitted = submit(owner, proposal=mine.pk).json()["id"]
    RecordOwner.objects.filter(record=mine).delete()
    RecordOwner.objects.create(record=mine, user=stranger, is_primary=True)
    assert client_for(owner).get(detail(submitted)).status_code == 404
    assert client_for(owner).get(reverse("ai-unilink-submissions")).json()["results"] == []


def test_the_list_is_newest_first_and_shows_only_a_start_of_the_text(owner, queued):
    submit(owner, title="First", text=IDEA)
    submit(owner, title="Second", text="We study floods. " + "word " * 300)
    rows = client_for(owner).get(reverse("ai-unilink-submissions")).json()["results"]
    assert [row["title"] for row in rows] == ["Second", "First"]
    assert len(rows[0]["excerpt"]) <= 201 and rows[0]["excerpt"].startswith("We study floods.")
    assert "text" not in rows[0]


# -- limits ------------------------------------------------------------------


def rates(monkeypatch, **changes):
    from rest_framework.throttling import SimpleRateThrottle

    monkeypatch.setattr(SimpleRateThrottle, "THROTTLE_RATES", {**SimpleRateThrottle.THROTTLE_RATES, **changes})


@pytest.mark.parametrize("scope", ["unilink_submission", "unilink_submission_day"])
def test_over_the_limit_is_refused_and_reading_still_works(owner, stranger, queued, monkeypatch, scope):
    rates(monkeypatch, **{scope: "2/day"})
    for number in range(2):
        assert submit(owner, title=str(number), text=IDEA).status_code == 202
    assert submit(owner, title="3", text=IDEA).status_code == 429
    assert client_for(owner).get(reverse("ai-unilink-submissions")).status_code == 200
    assert submit(stranger, text=IDEA).status_code == 202


def test_only_accepted_submissions_count(owner, queued, monkeypatch):
    rates(monkeypatch, unilink_submission="1/day", unilink_submission_day="2/day")
    submit(owner, text="One sentence only.")
    assert submit(owner, text=IDEA).status_code == 202
    for _ in range(3):
        assert submit(owner, title="again", text=IDEA).status_code == 429
    # The hourly refusals used none of the day's allowance.
    rates(monkeypatch, unilink_submission="9/day", unilink_submission_day="2/day")
    assert submit(owner, title="later", text=IDEA).status_code == 202


def test_the_limits_are_ten_an_hour_and_a_daily_one(settings):
    configured = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    assert configured["unilink_submission"] == "10/hour"
    assert configured["unilink_submission_day"] == "30/day"


# -- the details beside an idea (IR-1469) --------------------------------------

DETAILS = {
    "keywords": "Floods, Sensors", "have": "We have twelve rain gauges.", "need": "We need observed water levels.",
    "proponents": "Mia Sample, Juan Sample", "adviser": "Ana Sample",
}


def test_the_details_are_kept_for_the_owners_page(owner, queued):
    body = submit(owner, title="Floods", text=IDEA, **DETAILS).json()
    page = client_for(owner).get(detail(body["id"])).json()
    assert {name: page[name] for name in DETAILS} == DETAILS
    assert not set(DETAILS) & set(body)


def test_a_model_reads_what_you_have_and_need_and_no_name(owner, queued):
    body = submit(owner, title="Floods", text=IDEA, **DETAILS).json()
    read = submissions.typed_words(UniLinkSubmission.objects.get(pk=body["id"]))
    assert all(DETAILS[name] in read.text for name in ("keywords", "have", "need")) and IDEA in read.text
    assert "Sample" not in f"{read.title} {read.text}"


def test_an_idea_with_no_details_is_read_as_before(owner, queued):
    body = submit(owner, title="Floods", text=IDEA).json()
    read = submissions.typed_words(UniLinkSubmission.objects.get(pk=body["id"]))
    assert (read.title, read.text) == ("Floods", IDEA)


def test_the_same_idea_with_a_new_need_is_a_new_search(owner, queued):
    first = submit(owner, text=IDEA, need="We need water levels.")
    assert submit(owner, text=IDEA, need="We need a drone.").json()["id"] != first.json()["id"]


def test_what_is_read_together_shares_one_limit(owner, queued):
    response = submit(owner, text=IDEA, have="x" * 6_000, need="y" * 6_000)
    assert response.status_code == 400 and "10,000" in response.json()["text"][0]


def test_a_proposal_takes_no_details_and_shows_its_own(owner, queued):
    mine = proposal(owner, adviser=make_user("adviser@iris.test"))
    assert submit(owner, proposal=mine.pk, need="We need a drone.").status_code == 400
    page = client_for(owner).get(detail(submit(owner, proposal=mine.pk).json()["id"])).json()
    assert page["proposal"]["abstract"] == IDEA and page["proposal"]["adviser"]
