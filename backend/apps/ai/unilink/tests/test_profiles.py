"""Saved readings of open Proposals and published papers (IR-1455, ADR-081).

Real rows, the real access rules and a scripted model. Nothing is sent or paid for.
"""

import json
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.db import transaction
from django.utils import timezone

from apps.accounts.ai_answer import include_papers
from apps.ai.admission import scope
from apps.ai.admission.llm import AdmittedLLMProvider
from apps.ai.admission.tests.support import MeteredAdapter, enforce
from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.inference.tests.test_unilink_tasks import configured  # noqa: F401  (a fixture)
from apps.ai.models import ChunkSet, DocumentChunk, ProviderReservation
from apps.ai.models.unilink import ProfileItem, WorkProfile
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.tasks import build_work_profile
from apps.ai.tests.corpus import make_user, released_for_ai
from apps.ai.tests.test_open_proposals import a_proposal
from apps.ai.unilink import profiles
from apps.ai.unilink.profile_plan import plan_profiles
from apps.ai.unilink.profiles import CLAIM_TIMEOUT, Outcome, build
from apps.ai.unilink.tests.fakes import ScriptedModel
from apps.records.embargo import release_embargo
from apps.records.ip_release import release_ip
from apps.records.models import Record, RecordOwner
from apps.records.proposal_visibility import set_visibility
from core.enums import PipelineStatus, ProposalVisibility

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

FLOOD = ("We want to forecast river floods in the city with machine learning. "
         "We will validate the forecast against observed water levels.")
FORECAST, VALIDATE = (f"{sentence.rstrip('.')}." for sentence in FLOOD.split(". "))
EMPTY = {"offers": [], "stated_needs": [], "likely_offers": [], "open_ends": []}
READ = {
    "problem": "Forecast river floods", "problem_plain": "Predict when a level passes a danger point", **EMPTY,
    "offers": [{"type": "method", "what": "Flood forecast model", "quote": FORECAST},
               {"type": "data", "what": "Ten years of levels", "quote": "We share ten years of levels."}],
    "likely_offers": [{"type": "software", "what": "Forecast code", "quote": FORECAST}],
}
GAPS = {"requirements": [{"type": "data", "what": "Observed water levels", "implied_by": VALIDATE,
                          "covered_by": None, "seen_in": []}],
        "usual_needs": [], "general_needs": [{"what": "Someone to keep it running"}]}
EDIT = {"gaps": [{"from": [0], "importance": "critical",
                  "question": "Where will the observed water levels come from?",
                  "plain": "Measurements of the thing predicted", "ideal_offer": "We record hourly river levels."}],
        "usual": [], "general": [{"from": [1], "question": "Who will keep it running?"}]}

FUTURE = "Future work should add live river levels."
PAPER_READ = {"problem": "Old floods", "problem_plain": "Old floods", **EMPTY,
              "offers": [{"type": "data", "what": "A map", "quote": FUTURE}],
              "open_ends": [{"type": "data", "what": "Live river levels", "quote": FUTURE}]}


@pytest.fixture(autouse=True)
def unilink_on(settings):
    settings.AI_UNILINK_ENABLED = True


@pytest.fixture
def queued(monkeypatch):
    sent = []
    monkeypatch.setattr(build_work_profile, "delay", sent.append)
    return sent


def flood_proposal(**fields):
    return a_proposal(abstract=FLOOD, **fields)


def a_paper(text=f"We mapped old floods. {FUTURE}", status=PipelineStatus.PUBLISHED, cleared=True):
    record = Record.objects.create(title="Flood maps", abstract="Maps.", pipeline_status=status)
    if cleared:
        released_for_ai(record)
    if text:
        give_text(record, text)
    return record


def give_text(record, text):
    ChunkSet.objects.filter(record=record).update(is_active=False)
    chunk_set = ChunkSet.objects.create(
        record=record, extraction_hash=f"{len(text):064d}", strategy_id="test", options={},
        content_hash=f"{len(text):064d}", is_active=True)
    DocumentChunk.objects.create(
        chunk_set=chunk_set, record=record, sequence=0, max_sequence=1, content=text, text_hash=f"{len(text):064d}",
        token_count=10)


def read(record, *replies):
    model = replies[0] if len(replies) == 1 and isinstance(replies[0], ScriptedModel) else ScriptedModel(*replies)
    with use_composition_root(CompositionRoot(llm=model)):
        return build(record.pk), model


def items(record):
    return {(item.kind, item.section, item.text): item
            for item in ProfileItem.objects.filter(profile__in=WorkProfile.objects.filter(proposal=record))}


class TestWhatIsSaved:
    def test_an_open_proposal_yields_offers_and_needs(self):
        proposal = flood_proposal()
        result, _ = read(proposal, READ, GAPS, EDIT)
        assert result.outcome is Outcome.SAVED
        profile = WorkProfile.objects.get(proposal=proposal)
        assert (profile.state, profile.problem) == ("done", "Predict when a level passes a danger point")
        saved = items(proposal)
        assert set(saved) == {
            ("offer", "main", "Flood forecast model"),
            ("need", "main", "Observed water levels"),
            ("offer", "more", "Forecast code"),
            ("need", "more", "Someone to keep it running"),
        }
        need = saved["need", "main", "Observed water levels"]
        assert (need.quote, need.found_by, need.importance) == (VALIDATE, "implied", "critical")
        assert need.question == "Where will the observed water levels come from?"
        assert need.ideal_offer == "We record hourly river levels."
        assert saved["offer", "more", "Forecast code"].found_by == "likely"

    def test_only_the_title_and_abstract_are_sent(self):
        proposal = flood_proposal()
        give_text(proposal, "The secret method is in the manuscript.")
        _, model = read(proposal, READ, GAPS, EDIT)
        assert all("secret method" not in user for _, user in model.calls)

    def test_a_published_paper_yields_its_open_ends_and_nothing_else(self):
        paper = a_paper()
        result, model = read(paper, PAPER_READ)
        assert (result.outcome, len(model.calls)) == (Outcome.SAVED, 1)
        item = ProfileItem.objects.get(profile__paper=paper)
        assert (item.kind, item.section, item.quote) == ("open_end", "main", FUTURE)

    def test_tokens_and_cost_are_kept_by_step(self):
        class Reporting(ScriptedModel):
            model = "vendor/model"

            def generate(self, system, user):
                scope.report_usage(input_tokens=100, output_tokens=10, cost_usd=0.5)
                return super().generate(system, user)

        proposal = flood_proposal()
        read(proposal, Reporting(READ, GAPS, EDIT))
        profile = WorkProfile.objects.get(proposal=proposal)
        assert profile.model_name == "vendor/model"
        assert profile.usage["read"] == {
            "model": "vendor/model", "replies": 1, "input_tokens": 100, "output_tokens": 10, "cost_usd": 0.5}
        assert (profile.usage["gaps"]["replies"], profile.usage["gaps"]["cost_usd"]) == (2, 1.0)


class TestTextIsReadOnce:
    def test_unchanged_text_is_skipped(self):
        proposal = flood_proposal()
        read(proposal, READ, GAPS, EDIT)
        result, model = read(proposal)
        assert (result.outcome, model.calls) == (Outcome.UNCHANGED, [])

    def test_changed_text_is_read_again_and_the_old_quotes_go(self):
        proposal = flood_proposal()
        read(proposal, READ, GAPS, EDIT)
        proposal.abstract = "We now study landslides in the mountains instead."
        proposal.save()
        result, _ = read(proposal, LLMUnavailable("down"))
        assert (result.outcome, result.reason) == (Outcome.FAILED, "model_unavailable")
        profile = WorkProfile.objects.get(proposal=proposal)
        assert (profile.state, profile.reason, profile.items.count()) == ("failed", "model_unavailable", 0)

    def test_a_failed_reading_is_tried_again(self):
        proposal = flood_proposal()
        read(proposal, LLMUnavailable("down"))
        assert read(proposal, READ, GAPS, EDIT)[0].outcome is Outcome.SAVED
        assert WorkProfile.objects.get(proposal=proposal).state == "done"

    def test_new_instructions_read_the_same_text_again(self, monkeypatch):
        proposal = flood_proposal()
        read(proposal, READ, GAPS, EDIT)
        monkeypatch.setattr(profiles, "PROMPT_VERSION", 99)
        assert read(proposal, READ, GAPS, EDIT)[0].outcome is Outcome.SAVED
        assert WorkProfile.objects.get(proposal=proposal).prompt_version == "99"

    def test_a_second_job_leaves_a_running_reading_alone_until_it_is_lost(self):
        proposal = flood_proposal()
        running = WorkProfile.objects.create(
            proposal=proposal, state="running", prompt_version="1",
            text_hash=profiles.source_of(proposal.pk).text_hash)
        result, model = read(proposal)
        assert (result.outcome, model.calls) == (Outcome.IN_PROGRESS, [])
        WorkProfile.objects.filter(pk=running.pk).update(
            updated_at=timezone.now() - CLAIM_TIMEOUT - timedelta(minutes=1))
        assert read(proposal, READ, GAPS, EDIT)[0].outcome is Outcome.SAVED

    def test_a_long_reading_that_is_still_sending_is_not_taken_over(self):
        proposal = flood_proposal()
        late = timezone.now() - CLAIM_TIMEOUT - timedelta(minutes=1)
        second = []

        class Slow(ScriptedModel):
            def generate(self, system, user):
                second.append(build(proposal.pk).outcome)
                WorkProfile.objects.update(updated_at=late)  # this call took a long time
                return super().generate(system, user)

        assert read(proposal, Slow(READ, GAPS, EDIT))[0].outcome is Outcome.SAVED
        assert second == [Outcome.IN_PROGRESS] * 3


class Interrupted(ScriptedModel):
    """Runs ``act`` while answering call number ``during``."""

    def __init__(self, act, during, *replies):
        super().__init__(*replies)
        self.act, self.during = act, during

    def generate(self, system, user):
        reply = super().generate(system, user)
        if len(self.calls) == self.during:
            self.act()
        return reply


CLOSING = {
    "made private": {"proposal_visibility": ProposalVisibility.PRIVATE},
    "embargoed again": {"is_embargoed": True, "embargo_released_at": None},
    "marked as IP": {"is_ip": True},
    "consent withdrawn": {"ai_consent": False},
    "accepted": {"pipeline_status": PipelineStatus.APPROVED},
    "deleted": {"is_deleted": True},
}


class TestTheAccessRule:
    @pytest.mark.parametrize("change", CLOSING.values(), ids=CLOSING)
    def test_a_proposal_that_is_not_cleared_is_never_sent(self, change):
        proposal = flood_proposal()
        Record.objects.filter(pk=proposal.pk).update(**change)
        result, model = read(proposal)
        assert (result.outcome, model.calls) == (Outcome.NOT_ALLOWED, [])
        assert not WorkProfile.objects.exists()

    @pytest.mark.parametrize("fields", [
        {"cleared": False}, {"status": PipelineStatus.DRAFT}, {"status": PipelineStatus.IN_REVIEW}, {"text": ""},
    ])
    def test_a_paper_that_is_not_cleared_or_has_no_text_is_never_sent(self, fields):
        result, model = read(a_paper(**fields))
        assert (result.outcome, model.calls) == (Outcome.NOT_ALLOWED, [])

    @pytest.mark.parametrize("during", [1, 2, 3])
    @pytest.mark.parametrize("change", CLOSING.values(), ids=CLOSING)
    def test_closing_part_way_stops_the_next_send_and_keeps_nothing(self, change, during):
        proposal = flood_proposal()
        model = Interrupted(
            lambda: Record.objects.filter(pk=proposal.pk).update(**change), during, READ, GAPS, EDIT)
        result, _ = read(proposal, model)
        assert (result.outcome, len(model.calls)) == (Outcome.NOT_ALLOWED, during)
        assert not WorkProfile.objects.exists()

    def test_editing_the_abstract_stops_sending_the_old_words(self):
        proposal = flood_proposal()
        model = Interrupted(
            lambda: Record.objects.filter(pk=proposal.pk).update(abstract="Withdrawn."), 1, READ, GAPS, EDIT)
        assert read(proposal, model)[0].outcome is Outcome.NOT_ALLOWED
        assert len(model.calls) == 1

    def test_a_long_paper_put_back_under_embargo_stops_at_its_next_section(self):
        paper = a_paper(text="Floods are old. " * 1000)
        model = Interrupted(
            lambda: Record.objects.filter(pk=paper.pk).update(is_embargoed=True, embargo_released_at=None),
            1, PAPER_READ, PAPER_READ)
        assert read(paper, model)[0].outcome is Outcome.NOT_ALLOWED
        assert len(model.calls) == 1

    def test_with_unilink_off_nothing_is_read_or_queued(
            self, settings, queued, django_capture_on_commit_callbacks):
        settings.AI_UNILINK_ENABLED = False
        with django_capture_on_commit_callbacks(execute=True):
            proposal = flood_proposal()
        result, model = read(proposal)
        assert (result.outcome, model.calls, queued) == (Outcome.NOT_ALLOWED, [], [])


class TestWhenItIsRead:
    @pytest.fixture
    def actor(self):
        return make_user("actor@iris.test")

    @pytest.mark.parametrize("missing, last_act", [
        ({"proposal_visibility": "private"}, lambda r, a: set_visibility(r, "discoverable", actor=a)),
        ({"released": False}, lambda r, a: release_embargo(r, actor=a)),
        ({"is_ip": True}, lambda r, a: release_ip(r, actor=a)),
        ({"ai_consent": False}, lambda r, a: include_papers(a, papers="all")),
        ({"pipeline_status": PipelineStatus.PENDING_DELETE}, lambda r, a: _back_in_review(r)),
    ], ids=["discoverable", "embargo", "ip", "consent", "review"])
    def test_a_proposal_is_queued_by_whichever_condition_comes_last(
            self, actor, queued, django_capture_on_commit_callbacks, missing, last_act):
        proposal = flood_proposal(**missing)
        RecordOwner.objects.create(record=proposal, user=actor, is_primary=True)
        with django_capture_on_commit_callbacks(execute=True):
            last_act(proposal, actor)
        assert queued == [proposal.pk]

    def test_an_act_that_leaves_it_closed_queues_nothing(self, actor, queued, django_capture_on_commit_callbacks):
        proposal = flood_proposal(released=False, proposal_visibility="private")
        with django_capture_on_commit_callbacks(execute=True):
            set_visibility(proposal, "discoverable", actor=actor)
        assert queued == []

    def test_an_edited_abstract_is_queued_and_an_unrelated_save_is_not(
            self, queued, django_capture_on_commit_callbacks):
        proposal = flood_proposal()
        with django_capture_on_commit_callbacks(execute=True):
            proposal.save(update_fields=["updated_at"])
        assert queued == []
        proposal.abstract = "We now study landslides."
        with django_capture_on_commit_callbacks(execute=True):
            proposal.save(update_fields=["abstract", "updated_at"])
        assert queued == [proposal.pk]

    def test_a_paper_is_queued_when_it_is_published(self, queued, django_capture_on_commit_callbacks):
        paper = a_paper(status=PipelineStatus.IN_REVIEW)
        paper.pipeline_status = PipelineStatus.PUBLISHED
        with django_capture_on_commit_callbacks(execute=True):
            paper.save(update_fields=["pipeline_status", "updated_at"])
        assert queued == [paper.pk]

    def test_nothing_is_queued_when_the_act_is_undone(self, queued, django_capture_on_commit_callbacks):
        proposal = flood_proposal(proposal_visibility="private")
        with django_capture_on_commit_callbacks(execute=True):
            with pytest.raises(RuntimeError), transaction.atomic():
                set_visibility(proposal, "discoverable", actor=make_user("a@iris.test"))
                raise RuntimeError
        assert queued == []

    def job(self, record, *replies):
        """Runs the job with its retries, without waiting between them."""
        model = ScriptedModel(*replies)
        with use_composition_root(CompositionRoot(llm=model)):
            return build_work_profile.apply(args=[record.pk]).get(), len(model.calls)

    def test_the_job_tries_again_when_the_model_is_down(self):
        result, calls = self.job(a_paper(), LLMUnavailable("down"), PAPER_READ)
        assert (result["outcome"], calls) == ("saved", 2)

    def test_the_job_gives_up_after_five_more_tries(self):
        result, calls = self.job(a_paper(), *[LLMUnavailable("down")] * 6)
        assert (result["outcome"], result["reason"], calls) == ("failed", "model_unavailable", 6)

    def test_the_job_does_not_pay_again_for_a_reply_it_cannot_use(self):
        result, calls = self.job(a_paper(), "not JSON", "not JSON")
        assert (result["reason"], calls) == ("bad_reply", 2)


def _back_in_review(record):
    record.pipeline_status = PipelineStatus.IN_REVIEW
    record.save(update_fields=["pipeline_status", "updated_at"])


@pytest.mark.django_db(databases=["default", "admission"])
class TestTheCommand:
    @pytest.fixture(autouse=True)
    def priced(self, configured):  # noqa: F811
        """US$1 for each million tokens, and at most 4,000 tokens a reply."""

    def run(self, *args, model=None):
        out = StringIO()
        with use_composition_root(CompositionRoot(llm=model or ScriptedModel())):
            call_command("build_unilink_profiles", *args, stdout=out)
        return out.getvalue()

    def test_a_dry_run_prints_the_price_and_sends_nothing(self):
        flood_proposal()
        a_paper()
        flood_proposal(released=False)
        out = self.run("--dry-run")
        assert "open proposals to read     1" in out
        assert "published papers to read   1" in out
        assert "model calls                4" in out
        assert "nothing was sent" in out
        assert "skipped      1  not open to the AI" in out
        assert not WorkProfile.objects.exists()

    def price(self, record):
        out = self.run("--dry-run", "--record", str(record.pk))
        return float(out.split("up to about US$")[1].split(",")[0])

    def test_the_price_covers_every_reply_at_its_limit(self):
        # One call: 4,000 tokens out, and at least the paper's own bytes in.
        assert 0.004 < self.price(a_paper()) < 0.007
        # Three calls out (12,000), and earlier replies sent on again (4,000 + 8,000).
        assert 0.024 < self.price(flood_proposal()) < 0.036

    @pytest.mark.parametrize("args, message", [
        ((), "--max-cost"), (("--max-cost", "0"), "--max-cost"), (("--max-cost", "much"), "must be a number"),
        (("--max-cost", "0.001"), "over the ceiling"),
    ])
    def test_a_real_run_needs_a_ceiling_it_fits_under(self, args, message):
        flood_proposal()
        with pytest.raises(CommandError, match=message):
            self.run(*args)
        assert not WorkProfile.objects.exists()

    @pytest.mark.parametrize("name, value", [
        ("AI_UNILINK_ENABLED", False), ("AI_PROVIDER_ADMISSION", "off")])
    def test_a_real_run_is_refused_while_unilink_or_the_spending_limit_is_off(self, settings, name, value):
        flood_proposal()
        setattr(settings, name, value)
        with pytest.raises(CommandError, match=name):
            self.run("--max-cost", "1")

    @pytest.mark.parametrize("name, value", [
        ("AI_ADMISSION_CAMPAIGN", ""), ("LLM_UNILINK_READ_MAX_OUTPUT_TOKENS", ""),
        ("LLM_UNILINK_READ_MODEL", ""), ("AI_ADMISSION_PRICES", '{"other/model": {"input": 1, "output": 1}}')])
    def test_with_no_price_it_says_what_is_missing(self, settings, name, value):
        flood_proposal()
        setattr(settings, name, value)
        with pytest.raises(CommandError, match="can't be worked out"):
            self.run("--dry-run")

    def test_a_real_run_reads_then_a_second_finds_nothing_to_do(self):
        flood_proposal()
        assert "1 saved" in self.run("--max-cost", "1", model=ScriptedModel(READ, GAPS, EDIT))
        out = self.run("--max-cost", "1")
        assert "already read, text unchanged" in out
        assert "nothing to read" in out


    def test_a_failure_is_named_and_the_rest_still_run(self):
        first, _ = flood_proposal(), a_paper()
        with pytest.raises(CommandError, match=f"record {first.pk}: model_unavailable"):
            self.run("--max-cost", "1", model=ScriptedModel(LLMUnavailable("down"), PAPER_READ))
        assert WorkProfile.objects.filter(state="done").count() == 1


class Metered(MeteredAdapter):
    """Behind real admission, as the real adapter is. Each reply reports ``tokens`` in and out."""

    def __init__(self, *replies, tokens=1000, **kwargs):
        super().__init__(model="vendor/model", max_tokens=4000, usage=(tokens, tokens), **kwargs)
        self.replies = list(replies)

    def generate(self, system, user):
        super().generate(system, user)
        reply = self.replies.pop(0)
        return reply if isinstance(reply, str) else json.dumps(reply)


@pytest.mark.django_db(transaction=True, databases=["default", "admission"])
class TestSpending:
    """Real reservations in the ledger, at US$1 for each million tokens."""

    @pytest.fixture(autouse=True)
    def enforced(self, configured):  # noqa: F811
        enforce(configured, AI_ADMISSION_PRICES='{"vendor/model": {"input": 1, "output": 1}}',
                AI_ADMISSION_LANE_CONCURRENCY='{"unilink": 1}', AI_ADMISSION_MAX_OUTPUT_TOKENS="4000",
                AI_ADMISSION_RUN_MAX_OUTPUT_TOKENS="80000")

    def command(self, adapter, max_cost):
        out = StringIO()
        with use_composition_root(CompositionRoot(llm=AdmittedLLMProvider(adapter, lane="unilink"))):
            call_command("build_unilink_profiles", "--max-cost", max_cost, stdout=out)
        return out.getvalue()

    def charged(self):
        return sum(ProviderReservation.objects.values_list("charge_cost_micros", flat=True)) / 1_000_000

    def test_a_run_reports_what_the_ledger_charged(self):
        paper = a_paper()
        assert "1 saved. Charged US$0.0020" in self.command(Metered(PAPER_READ), "0.01")
        assert WorkProfile.objects.get(paper=paper).usage["read"]["cost_usd"] == 0.002

    def test_repeated_calls_never_pass_the_ceiling(self):
        for _ in range(2):
            a_paper()
        estimate = plan_profiles().usd
        # US$0.004 a reply. Both papers fit the estimate only if nothing is asked for twice.
        adapter = Metered(*["not JSON"] * 10, tokens=2000)
        with pytest.raises(CommandError, match="spending_refused; stopped at the spending limit"):
            self.command(adapter, str(estimate))
        assert adapter.sent == 2
        assert self.charged() <= estimate

    def test_a_call_that_fails_after_it_was_sent_is_charged_at_its_worst(self):
        a_paper()
        adapter = Metered(fail_after_send=LLMUnavailable("timed out"))
        with pytest.raises(CommandError, match="model_unavailable"):
            self.command(adapter, "0.01")
        assert self.charged() > 0.004

    def test_a_job_and_its_retries_share_one_limit(self, settings):
        settings.AI_ADMISSION_RUN_MAX_ATTEMPTS = "2"
        adapter = Metered(fail_after_send=LLMUnavailable("timed out"))
        with use_composition_root(CompositionRoot(llm=AdmittedLLMProvider(adapter, lane="unilink"))):
            result = build_work_profile.apply(args=[a_paper().pk]).get()
        assert (result["reason"], adapter.sent) == ("spending_refused", 2)

    def test_a_text_that_needs_more_calls_than_the_limit_is_refused_unsent(self, settings):
        settings.AI_ADMISSION_RUN_MAX_ATTEMPTS = "2"
        result, model = read(flood_proposal())
        assert (result.outcome, result.reason, model.calls) == (Outcome.FAILED, "too_long", [])
        assert read(a_paper(), PAPER_READ)[0].outcome is Outcome.SAVED
