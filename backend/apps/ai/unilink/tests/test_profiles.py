"""Saved readings of open Proposals and published papers (IR-1455, ADR-081).

Real rows, the real access rules and a scripted model. Nothing is sent or paid for.
"""

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.db import transaction
from django.utils import timezone

from apps.accounts.ai_answer import include_papers
from apps.ai.admission import scope
from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.inference.tests.test_unilink_tasks import configured  # noqa: F401  (a fixture)
from apps.ai.models import ChunkSet, DocumentChunk
from apps.ai.models.unilink import ProfileItem, WorkProfile
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.tasks import build_work_profile
from apps.ai.tests.corpus import make_user, released_for_ai
from apps.ai.tests.test_open_proposals import a_proposal
from apps.ai.unilink import profiles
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
        result, _ = read(proposal, Reporting(READ, GAPS, EDIT))
        profile = WorkProfile.objects.get(proposal=proposal)
        assert profile.model_name == "vendor/model"
        assert profile.usage["read"] == {
            "model": "vendor/model", "calls": 1, "input_tokens": 100, "output_tokens": 10, "cost_usd": 0.5}
        assert profile.usage["gaps"]["calls"] == 2
        assert result.cost_usd == 1.5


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

    def test_the_job_reads_it_and_waits_when_the_model_is_down(self, monkeypatch):
        proposal = flood_proposal()
        with use_composition_root(CompositionRoot(llm=ScriptedModel(READ, GAPS, EDIT))):
            assert build_work_profile.run(proposal.pk)["outcome"] == "saved"
        paper = a_paper()
        waits = []

        class Waiting(Exception):
            pass

        monkeypatch.setattr(build_work_profile, "retry", lambda countdown: waits.append(countdown) or Waiting())
        with use_composition_root(CompositionRoot(llm=ScriptedModel(LLMUnavailable("down")))):
            with pytest.raises(Waiting):
                build_work_profile.run(paper.pk)
        assert waits == [60]


def _back_in_review(record):
    record.pipeline_status = PipelineStatus.IN_REVIEW
    record.save(update_fields=["pipeline_status", "updated_at"])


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
        assert "at most US$0.0" in out
        assert "nothing was sent" in out
        assert "skipped      1  not open to the AI" in out
        assert not WorkProfile.objects.exists()

    def test_the_price_covers_every_reply_at_its_limit(self):
        paper = a_paper()
        out = self.run("--dry-run", "--record", str(paper.pk))
        price = float(out.split("at most US$")[1].split(",")[0])
        # One call: 4,000 tokens out, and at least the paper's own bytes in.
        assert 0.0040 < price < 0.0070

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

    def test_it_stops_when_repeated_calls_use_up_the_ceiling(self):
        class Dear(ScriptedModel):
            def generate(self, system, user):
                scope.report_usage(input_tokens=1, output_tokens=1, cost_usd=0.9)
                return super().generate(system, user)

        a_paper()
        a_paper()
        with pytest.raises(CommandError, match="stopped at the ceiling with 1 left"):
            self.run("--max-cost", "0.9", model=Dear(PAPER_READ))
        assert WorkProfile.objects.count() == 1

    def test_a_failure_is_named_and_the_rest_still_run(self):
        first, _ = flood_proposal(), a_paper()
        with pytest.raises(CommandError, match=f"record {first.pk}: model_unavailable"):
            self.run("--max-cost", "1", model=ScriptedModel(LLMUnavailable("down"), PAPER_READ))
        assert WorkProfile.objects.filter(state="done").count() == 1
