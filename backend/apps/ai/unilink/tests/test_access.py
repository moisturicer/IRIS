"""Who can use UniLink's routes, and what happens when access ends during a run (IR-1454).

The ten-role table is `apps/tests/access/table.py`. This holds what one shared
world can't: a real open Proposal, real sign-in tokens and a run partway through.
"""

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from apps.ai import tasks
from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.models import Match, MatchRun, PaperLink, UniLinkSubmission, WorkProfile
from apps.ai.tests.corpus import make_user
from apps.ai.unilink.profiles import source_of
from apps.ai.unilink.prompts import PROMPT_VERSION
from apps.records.models import Record
from core.enums import RoleName

from .builders import add_item, offering, profile_of
from .test_matching import LEVELS, PLAN, Judge
from .test_papers import paper
from .test_search import Embedder, Reranker
from .test_submission_api import IDEA, client_for, detail, proposal

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

LOGIN = "/api/v1/auth/login/"
GAUGES = "Gauge records for ten rivers are public."
OFFICES = [RoleName.ITSO, RoleName.KTTO, RoleName.IERC, RoleName.RDCO]


@pytest.fixture(autouse=True)
def unilink_on(settings, monkeypatch):
    settings.AI_UNILINK_ENABLED = True
    monkeypatch.setattr("apps.ai.tasks.run_unilink_submission.delay", lambda pk: None)
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def owner():
    return make_user("owner@iris.test")


@pytest.fixture
def adviser():
    return make_user("adviser@iris.test", RoleName.ADVISER)


@pytest.fixture
def flood(owner, adviser):
    """The owner's open Proposal, with its own finished search and one paper to build on."""
    record = proposal(owner, adviser=adviser)
    add_item(profile_of(proposal=record), "need", "Observed water levels", IDEA, ideal_offer=LEVELS)
    PaperLink.objects.create(
        proposal=record, paper=paper("River gauges", GAUGES), label="builds_on",
        project_quote="We want to forecast river floods.", paper_quote=GAUGES, reason="Why.")
    return record


@pytest.fixture
def mine(owner, flood):
    return UniLinkSubmission.objects.create(owner=owner, kind="proposal", proposal=flood, state="done")


def routes(submission, record):
    return [
        ("post", reverse("ai-unilink-submissions"), {"proposal": record.pk}),
        ("get", reverse("ai-unilink-submissions"), None),
        ("get", detail(submission.pk), None),
        ("get", reverse("record-build-on", args=[record.pk]), None),
        ("delete", detail(submission.pk), None),
    ]


def answers(client, submission, record):
    return [getattr(client, method)(url, body, format="json").status_code
            for method, url, body in routes(submission, record)]


def test_the_owner_can_use_every_route(mine, flood, owner):
    assert answers(client_for(owner), mine, flood) == [202, 200, 200, 200, 204]


@pytest.mark.parametrize("role", [RoleName.ADVISER, *OFFICES])
def test_whoever_reviews_the_proposal_sees_its_papers_but_not_the_search(mine, flood, adviser, role):
    reader = adviser if role == RoleName.ADVISER else make_user("office@iris.test", role)
    client = client_for(reader)
    # Naming a Proposal that isn't theirs answers like a missing one, and their own list is empty.
    assert answers(client, mine, flood) == [404, 200, 404, 200, 404]
    assert client.get(reverse("ai-unilink-submissions")).json()["results"] == []
    papers = client.get(reverse("record-build-on", args=[flood.pk])).json()["papers"]
    assert [one["reason"] for one in papers] == [""]
    assert UniLinkSubmission.objects.filter(pk=mine.pk).exists()


@pytest.mark.parametrize("role", [RoleName.STUDENT, RoleName.SYSTEM_ADMIN])
def test_a_stranger_and_an_administrator_get_a_missing_ones_answer(mine, flood, role):
    client = client_for(make_user("stranger@iris.test", role))
    assert answers(client, mine, flood) == [404, 200, 404, 404, 404]
    missing = client.get(detail("00000000-0000-4000-8000-000000000000"))
    assert client.get(detail(mine.pk)).content == missing.content


def test_signed_out_gets_nothing(mine, flood):
    assert answers(APIClient(), mine, flood) == [401] * 5


def test_a_deactivated_owner_is_signed_out_of_every_route(mine, flood, owner):
    owner.set_password("a-Password-1454")
    owner.save()
    signed_in = APIClient().post(
        LOGIN, {"email": owner.email, "password": "a-Password-1454"}, format="json").json()
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {signed_in['access']}")
    assert client.get(detail(mine.pk)).status_code == 200
    get_user_model().objects.filter(pk=owner.pk).update(is_active=False)
    assert answers(client, mine, flood) == [401] * 5
    assert UniLinkSubmission.objects.filter(pk=mine.pk).exists()


# -- access that ends during a run -------------------------------------------------


def judged_while(submission, act):
    """Run ``submission``, and do ``act`` once while the other team's offer is being judged."""
    done = []

    def during():
        if not done:
            done.append(True)
            act()

    model = Judge(during=during, **{"River stations": "full"})
    with use_composition_root(CompositionRoot(llm=model, embedder=Embedder(), reranker=Reranker())):
        tasks.run_unilink_submission(str(submission.pk))
    assert done
    submission.refresh_from_db()
    return model


@pytest.fixture
def running_one(owner):
    """The owner's Proposal, already read, with another team's offer to judge."""
    record = proposal(owner)
    Record.objects.filter(pk=record.pk).update(abstract=PLAN)
    record.refresh_from_db()
    offering("River stations", LEVELS, owners=[make_user("team@iris.test")])
    source = source_of(record.pk)
    read = profile_of(proposal=record)
    WorkProfile.objects.filter(pk=read.pk).update(
        text_hash=source.text_hash, prompt_version=str(PROMPT_VERSION))
    add_item(read, "need", "Observed water levels", PLAN, ideal_offer=LEVELS)
    return UniLinkSubmission.objects.create(owner=owner, kind="proposal", proposal=record)


@pytest.mark.parametrize("changes", [{"proposal_visibility": "private"}, {"ai_consent": False}])
def test_withdrawing_during_a_run_stops_it_and_keeps_nothing(running_one, owner, changes):
    def withdraw():
        record = Record.objects.get(pk=running_one.proposal_id)
        for name, value in changes.items():
            setattr(record, name, value)
        record.save()

    judged_while(running_one, withdraw)
    assert (running_one.state, running_one.reason) == ("failed", "no_longer_allowed")
    assert not Match.objects.exists() and not PaperLink.objects.exists()
    assert not WorkProfile.objects.filter(proposal=running_one.proposal_id).exists()
    body = client_for(owner).get(detail(running_one.pk)).json()
    assert body["gaps"] is None and body["matches"] is None


def test_deactivating_the_owner_during_matching_stops_it(running_one, owner):
    judged_while(running_one, lambda: get_user_model().objects.filter(pk=owner.pk).update(is_active=False))
    assert (running_one.state, running_one.reason) == ("failed", "no_longer_allowed")
    assert not Match.objects.exists()
    assert not MatchRun.objects.filter(state="done").exists()
