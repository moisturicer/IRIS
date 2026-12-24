"""A Proposal opens: its matches, and one notice to each team (IR-1454, ADR-082 §10).

Real rows and scripted vendors.
"""

from datetime import timedelta
from threading import Barrier, Thread

import pytest
from celery.exceptions import Retry
from django.db import connection
from django.utils import timezone

from apps.ai import tasks
from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.models import Match, MatchPair, MatchRun, PairNotice, ProfileItemEmbedding, UniLinkSubmission
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.tests.corpus import make_user
from apps.ai.unilink import opening
from apps.notifications.models import Notification
from apps.records.embargo import release_embargo
from apps.records.models import Author, Record
from core.enums import RoleName

from .builders import add_item, open_proposal, profile_of
from .fakes import ScriptedModel
from .test_matching import LEVELS, PLAN, Judge
from .test_search import Embedder, Reranker
from .test_submission_api import proposal

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]


@pytest.fixture(autouse=True)
def unilink_on(settings):
    settings.AI_UNILINK_ENABLED = True


def person(email, first, last):
    user = make_user(email)
    user.first_name, user.last_name = first, last
    user.save()
    return user


@pytest.fixture
def ana():
    return person("ana@iris.test", "Ana", "Reyes")


@pytest.fixture
def ben():
    return person("ben@iris.test", "Ben", "Uy")


@pytest.fixture
def flood(ana):
    """Ana's Proposal, which has just been read: it needs water levels."""
    record = open_proposal("Flood forecast", PLAN, owners=[ana])
    add_item(profile_of(proposal=record), "need", "Observed water levels", PLAN, ideal_offer=LEVELS)
    return record


def stations(*owners, title="River stations"):
    record = open_proposal(title, LEVELS, owners=owners)
    add_item(profile_of(proposal=record), "offer", "Water levels", LEVELS)
    return record


def opened(record, model=None):
    model = model or Judge(**{"River stations": "full"})
    with use_composition_root(CompositionRoot(llm=model, embedder=Embedder(), reranker=Reranker())):
        tasks.match_open_proposal(record.pk)
    return model


def notices():
    return {notice.recipient.email: notice for notice in Notification.objects.select_related("recipient")}


def test_both_teams_are_told_who_to_write_to(flood, ana, ben):
    cara = person("cara@iris.test", "Cara", "Lim")
    river = stations(ben, cara)
    Author.objects.create(record=river, name="Ben Uy")
    Author.objects.create(record=river, name="Cara Lim")
    opened(flood)
    sent = notices()
    assert set(sent) == {ana.email, ben.email, cara.email}
    assert sent[ana.email].message == (
        "Your proposal and 'River stations' by Ben Uy, Cara Lim may help each other. "
        "Contact: Ben Uy, ben@iris.test.")
    assert sent[cara.email].message == sent[ben.email].message == (
        "Your proposal and 'Flood forecast' by Ana Reyes may help each other. "
        "Contact: Ana Reyes, ana@iris.test.")
    # Each opens from their own Proposal, since the other isn't theirs to open.
    assert (sent[ana.email].record, sent[ben.email].record) == (flood, river)


def test_a_notice_holds_no_quote_no_reason_and_no_other_email(flood, ben):
    cara = make_user("cara@iris.test")  # no name saved
    cara.first_name = cara.last_name = ""
    cara.save()
    stations(ben, cara)
    opened(flood)
    for notice in notices().values():
        assert LEVELS not in notice.message and PLAN not in notice.message and "Because" not in notice.message
        assert "cara@iris.test" not in notice.message


def test_no_email_address_reaches_the_model(flood, ben):
    stations(ben)
    model = opened(flood)
    assert model.calls and "@iris.test" not in str(model.calls)


def test_a_newcomer_hears_of_three_teams_at_most(flood, ana):
    for number in range(5):
        stations(make_user(f"team{number}@iris.test"), title=f"Stations {number}")
    opened(flood, Judge(**{f"Stations {number}": "full" for number in range(5)}))
    told = Notification.objects.exclude(recipient=ana)
    assert Notification.objects.filter(recipient=ana).count() == told.count() <= 3
    assert told.count() >= 1


def test_a_new_text_does_not_buy_three_more(flood, ana):
    for number in range(6):
        stations(make_user(f"team{number}@iris.test"), title=f"Stations {number}")
    for round_ in (range(3), range(3, 6)):
        flood.proposal_profiles.all().delete()
        add_item(profile_of(proposal=flood), "need", "Observed water levels", PLAN, ideal_offer=LEVELS)
        opened(flood, Judge(**{f"Stations {number}": "full" for number in round_}))
    assert PairNotice.objects.count() <= 3


def test_nobody_is_told_of_a_match_the_other_team_no_longer_states(flood, ben):
    river = stations(ben)
    opened_run = MatchRun.objects.create(profile=flood.proposal_profiles.get(), state="done")
    match = Match.objects.create(run=opened_run, proposal=river, rank=1)
    MatchPair.objects.create(
        match=match, need=flood.proposal_profiles.get().items.get(), offer=river.proposal_profiles.get().items.get(),
        direction="they_offer", verdict="full", need_quote=PLAN, offer_quote=LEVELS)
    Record.objects.filter(pk=river.pk).update(abstract="We changed our plan.")
    opened(flood, ScriptedModel())
    assert not Notification.objects.exists() and not PairNotice.objects.exists()


def test_a_pair_is_told_once_whatever_happens_next(flood, ben):
    river = stations(ben)
    opened(flood)
    opened(flood, ScriptedModel())  # the job delivered twice asks no model
    opened(river, Judge(**{"Flood forecast": "full"}))  # the other side finds it too
    # Closed and opened again: read and matched afresh.
    flood.proposal_profiles.all().delete()
    add_item(profile_of(proposal=flood), "need", "Observed water levels", PLAN, ideal_offer=LEVELS)
    opened(flood)
    assert MatchRun.objects.filter(profile__proposal=flood).count() == 1
    assert Notification.objects.count() == 2
    assert PairNotice.objects.count() == 1


def test_its_papers_are_found_once(flood, monkeypatch):
    asked = []
    monkeypatch.setattr(opening, "link_papers", asked.append)
    opened(flood, ScriptedModel())
    opened(flood, ScriptedModel())  # the Proposal saved again, unchanged
    assert asked == [flood.proposal_profiles.get()]


def test_nobody_is_told_when_the_other_proposal_closed_since(flood, ben):
    river = stations(ben)
    run = MatchRun.objects.create(profile=flood.proposal_profiles.get(), state="done")
    Match.objects.create(run=run, proposal=river, rank=1)
    Record.objects.filter(pk=river.pk).update(proposal_visibility="private")
    opened(flood, ScriptedModel())
    assert not Notification.objects.exists() and not PairNotice.objects.exists()


def test_nobody_is_told_without_an_active_contact_person(flood, ben):
    stations(ben)
    ben.is_active = False
    ben.save()
    opened(flood)
    assert not Notification.objects.exists() and not PairNotice.objects.exists()


def test_a_failed_notice_leaves_the_pair_untold_so_it_is_tried_again(flood, ben, monkeypatch):
    stations(ben)
    real = Notification.objects.create

    def fail(**fields):
        if fields["recipient"] == ben:
            raise RuntimeError("the database blinked")
        return real(**fields)

    monkeypatch.setattr(Notification.objects, "create", fail)
    with pytest.raises(Retry):
        opened(flood)
    assert not Notification.objects.exists() and not PairNotice.objects.exists()
    monkeypatch.setattr(Notification.objects, "create", real)
    opened(flood, ScriptedModel())
    assert Notification.objects.count() == 2


def test_a_model_outage_is_tried_again_later(flood, ben):
    stations(ben)
    with pytest.raises(Retry):
        opened(flood, ScriptedModel(LLMUnavailable("down")))
    assert not Notification.objects.exists()


def test_a_typed_idea_tells_nobody(ana, ben):
    from apps.ai.unilink.matching import find_matches

    stations(ben)
    idea = UniLinkSubmission.objects.create(owner=ana, kind="text", title="Floods", text=PLAN)
    mine = profile_of(submission=idea)
    add_item(mine, "need", "Observed water levels", PLAN, ideal_offer=LEVELS)
    with use_composition_root(CompositionRoot(
            llm=Judge(**{"River stations": "full"}), embedder=Embedder(), reranker=Reranker())):
        run = find_matches(mine, user=ana, submission=idea)
    assert run.matches.count() == 1
    assert not Notification.objects.exists()


# -- when it runs ----------------------------------------------------------------


@pytest.fixture
def jobs(monkeypatch):
    queued = []
    monkeypatch.setattr("apps.ai.tasks.build_work_profile.delay", lambda pk: queued.append(("read", pk)))
    monkeypatch.setattr("apps.ai.tasks.index_work_profile.delay", lambda pk: queued.append(("index", pk)))
    monkeypatch.setattr("apps.ai.tasks.match_open_proposal.delay", lambda pk: queued.append(("match", pk)))
    return queued


def test_the_advisers_release_is_what_starts_it(ana, jobs, django_capture_on_commit_callbacks):
    adviser = make_user("adviser@iris.test", RoleName.ADVISER)
    with django_capture_on_commit_callbacks(execute=True):
        record = proposal(ana, opened=False, adviser=adviser, ai_consent=True)
    assert jobs == []
    with django_capture_on_commit_callbacks(execute=True):
        release_embargo(record, actor=adviser)
    assert ("read", record.pk) in jobs


def test_a_proposal_that_was_read_is_matched_next(flood, jobs, monkeypatch):
    from apps.ai.unilink.profiles import Outcome, Result

    for outcome, queued in ((Outcome.SAVED, 1), (Outcome.UNCHANGED, 1), (Outcome.NOT_ALLOWED, 0)):
        jobs.clear()
        monkeypatch.setattr("apps.ai.unilink.profiles.build", lambda pk, outcome=outcome: Result(outcome))
        tasks.build_work_profile(flood.pk)
        assert jobs == [("index", flood.pk), ("match", flood.pk)] * queued


def test_a_saved_reading_can_be_found_by_meaning(ben):
    river = stations(ben)
    with use_composition_root(CompositionRoot(llm=ScriptedModel(), embedder=Embedder(), reranker=Reranker())):
        tasks.index_work_profile(river.pk)
    assert ProfileItemEmbedding.objects.filter(item__profile__proposal=river).count() == 1


def test_a_closed_proposals_reading_is_not_sent_for_vectors(ben):
    river = stations(ben)
    Record.objects.filter(pk=river.pk).update(proposal_visibility="private")
    with use_composition_root(CompositionRoot(llm=ScriptedModel(), embedder=Embedder(), reranker=Reranker())):
        tasks.index_work_profile(river.pk)
    assert not ProfileItemEmbedding.objects.exists()


def test_one_read_for_its_owners_own_search_is_matched_too(flood, ana, jobs, monkeypatch):
    from apps.ai.unilink import running
    from apps.ai.unilink.profiles import Outcome, Result

    monkeypatch.setattr("apps.ai.unilink.profiles.build", lambda pk: Result(Outcome.SAVED))
    monkeypatch.setattr(running, "_match", lambda submission, profile: None)
    mine = UniLinkSubmission.objects.create(owner=ana, kind="proposal", proposal=flood)
    running.run(mine.pk)
    assert jobs == [("index", flood.pk), ("match", flood.pk)]


def stopped(record, *, state="failed", noted=None):
    run = MatchRun.objects.create(
        profile=record.proposal_profiles.get(), state=state, settings=noted or {},
        reason="timed_out" if state == "failed" else "")
    MatchRun.objects.filter(pk=run.pk).update(updated_at=timezone.now() - timedelta(hours=1))


@pytest.mark.parametrize("state, noted, again", [
    ("failed", {}, 1), ("done", {}, 1), ("done", {"papers_linked": True}, 1),
    ("done", {"finished": True}, 0), ("failed", {"tries": 4}, 0),
])
def test_matching_that_stopped_partway_is_picked_up(flood, jobs, state, noted, again):
    stopped(flood, state=state, noted=noted)
    tasks.expire_stuck_unilink_runs()
    assert jobs == [("match", flood.pk)] * again
    tasks.expire_stuck_unilink_runs()  # and left alone for a while
    assert jobs == [("match", flood.pk)] * again


def test_a_proposal_only_read_is_not_matched_by_the_clean_up(flood, jobs):
    tasks.expire_stuck_unilink_runs()
    assert jobs == []


def test_a_second_job_does_not_pay_for_a_search_already_going(flood, ben):
    stations(ben)
    seen = []
    first = Judge(during=lambda: seen.append(_other_worker(flood.pk)), **{"River stations": "full"})
    opened(flood, first)
    assert seen and not any(seen)


def _other_worker(record_id):
    """Whether a second worker, on its own connection, would get to match it."""
    got = []

    def attempt():
        try:
            with opening._alone(record_id) as alone:
                got.append(alone)
        finally:
            connection.close()

    worker = Thread(target=attempt)
    worker.start()
    worker.join()
    return got[0]


def test_nothing_runs_while_unilink_is_off(flood, ben, settings):
    settings.AI_UNILINK_ENABLED = False
    stations(ben)
    assert opened(flood, ScriptedModel()).calls == []
    assert not MatchRun.objects.exists()


# -- two at once -------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_two_proposals_opening_at_the_same_moment_tell_each_team_once():
    ana, ben = make_user("ana@iris.test"), make_user("ben@iris.test")
    one, two = open_proposal("One", PLAN, owners=[ana]), open_proposal("Two", LEVELS, owners=[ben])
    need = add_item(profile_of(proposal=one), "need", "Water levels", PLAN)
    offer = add_item(profile_of(proposal=two), "offer", "Water levels", LEVELS)
    for mine, other, direction in ((one, two, "they_offer"), (two, one, "they_need")):
        run = MatchRun.objects.create(
            profile=mine.proposal_profiles.get(), state="done", settings={"papers_linked": True})
        MatchPair.objects.create(
            match=Match.objects.create(run=run, proposal=other, rank=1), need=need, offer=offer,
            direction=direction, verdict="full", need_quote=PLAN, offer_quote=LEVELS)
    start = Barrier(2)

    def tell(record):
        try:
            start.wait(timeout=10)
            opening.match_and_tell(record.pk)
        finally:
            connection.close()

    threads = [Thread(target=tell, args=(record,)) for record in (one, two)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert Notification.objects.count() == 2
    assert PairNotice.objects.count() == 1
