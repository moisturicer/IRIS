"""What a model reply must look like, and what happens when it doesn't (IR-1455)."""

import json

import pytest

from apps.ai.admission.errors import AdmissionDenied
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.unilink.formats import (
    BadReply, StepFailed, ask, parse_edit, parse_read, parse_requirements,
)
from apps.ai.unilink.types import Importance, ItemType, QuotedItem

from .fakes import ScriptedModel

READ = {
    "problem": "Forecast river floods in the city",
    "problem_plain": "Predict when a measured level will pass a danger point",
    "offers": [{"type": "method", "what": "Flood forecast model",
                "quote": "We want to forecast river floods in the city with machine learning."}],
    "stated_needs": [], "likely_offers": [], "open_ends": [],
}


class ReadReplyTests:
    def test_the_agreed_format_is_read(self):
        reply = parse_read(json.dumps(READ))
        assert reply.problem == "Forecast river floods in the city"
        assert reply.problem_plain == "Predict when a measured level will pass a danger point"
        assert reply.offers == (QuotedItem(
            ItemType.METHOD, "Flood forecast model",
            "We want to forecast river floods in the city with machine learning."),)
        assert reply.stated_needs == reply.likely_offers == reply.open_ends == ()

    def test_a_code_fence_around_the_json_is_accepted(self):
        assert parse_read(f"```json\n{json.dumps(READ)}\n```") == parse_read(json.dumps(READ))

    def test_the_item_types_are_a_closed_list(self):
        assert {kind.value for kind in ItemType} == {
            "data", "equipment", "method", "expertise", "access", "software", "channel"}

    @pytest.mark.parametrize("item", [
        {"type": "funding", "what": "Money", "quote": "We need money for this."},
        {"type": ["data"], "what": "Levels", "quote": "We record hourly river levels."},
        {"type": "data", "what": " ", "quote": "We record hourly river levels."},
        {"type": "data", "what": "Levels"},
        "Levels",
    ])
    def test_an_item_of_an_unknown_type_or_with_a_missing_part_is_left_out_and_counted(self, item):
        reply = parse_read(json.dumps({**READ, "offers": [item, *READ["offers"]]}))
        assert [offer.what for offer in reply.offers] == ["Flood forecast model"]
        assert reply.malformed == 1

    @pytest.mark.parametrize("raw", [
        "", "Here is the list you asked for.", '{"problem": "Forecast', "[]", "null",
        json.dumps({key: value for key, value in READ.items() if key != "offers"}),
        json.dumps({**READ, "offers": {"type": "method"}}),
        json.dumps({**READ, "problem": ""}),
    ])
    def test_a_reply_that_is_not_the_agreed_json_is_refused(self, raw):
        with pytest.raises(BadReply):
            parse_read(raw)


class RequirementsReplyTests:
    RAW = {
        "requirements": [{"type": "data", "what": "Observed water levels",
                          "implied_by": "We will validate the forecast against observed water levels.",
                          "covered_by": None, "seen_in": [12, 40]}],
        "usual_needs": [{"type": "data", "what": "Past floods to test the warnings on",
                         "relates_to": "We want to forecast river floods.", "seen_in": [12, "40", True]}],
        "general_needs": [{"what": "Someone to keep the system running"}],
    }

    def test_the_agreed_format_is_read(self):
        reply = parse_requirements(json.dumps(self.RAW))
        (need,), (usual,), (general,) = reply.requirements, reply.usual_needs, reply.general_needs
        assert (need.type, need.what, need.covered_by, need.seen_in) == (
            ItemType.DATA, "Observed water levels", None, (12, 40))
        assert (usual.relates_to, usual.seen_in) == ("We want to forecast river floods.", (12,))
        assert general.what == "Someone to keep the system running"

    def test_a_requirement_of_an_unknown_type_is_kept_without_one(self):
        """It can't be a main gap, but the author may still find it useful."""
        raw = {**self.RAW, "requirements": [{**self.RAW["requirements"][0], "type": "funding"}]}
        (need,) = parse_requirements(json.dumps(raw)).requirements
        assert need.type is None

    def test_a_missing_list_is_refused(self):
        with pytest.raises(BadReply, match="general_needs"):
            parse_requirements(json.dumps({"requirements": [], "usual_needs": []}))


class EditReplyTests:
    def test_the_agreed_format_is_read(self):
        reply = parse_edit(json.dumps({
            "gaps": [{"from": [0], "importance": "critical",
                      "question": "Where will the observed water levels come from?",
                      "plain": "Regular measurements of the thing being predicted",
                      "ideal_offer": "We record hourly river levels at fixed stations."}],
            "usual": [{"from": [1], "question": "How will you test the warnings on past floods?"}],
            "general": [{"from": [3, "x"], "question": "Who will keep the system running?"}],
        }))
        assert (reply.gaps[0].sources, reply.gaps[0].importance) == ((0,), Importance.CRITICAL)
        assert reply.usual[0].question == "How will you test the warnings on past floods?"
        assert reply.general[0].sources == (3,)

    def test_an_unknown_importance_reads_as_helpful(self):
        """Never as critical: that word tells the author their plan fails."""
        gap = {"from": [0], "importance": "vital", "question": "Q?", "plain": "p", "ideal_offer": "o"}
        reply = parse_edit(json.dumps({"gaps": [gap], "usual": [], "general": []}))
        assert reply.gaps[0].importance is Importance.HELPFUL


class AskTests:
    def _ask(self, model, check=lambda: True):
        return ask(model, "read", "system", "user", parse_read, allowed=check)

    def test_broken_json_gets_one_retry(self):
        model = ScriptedModel("not json", READ)
        assert self._ask(model).offers
        assert len(model.calls) == 2

    def test_a_second_broken_reply_fails_the_step_with_a_reason(self):
        model = ScriptedModel("not json", "still not json")
        with pytest.raises(StepFailed) as failed:
            self._ask(model)
        assert (failed.value.step, failed.value.reason) == ("read", "bad_reply")

    @pytest.mark.parametrize("error, reason", [
        (AdmissionDenied("campaign_exhausted"), "spending_refused"),
        (AdmissionDenied("lane_busy"), "busy"),
        (LLMUnavailable("down"), "model_unavailable"),
    ])
    def test_a_call_that_was_not_answered_fails_once_and_is_not_repeated(self, error, reason):
        model = ScriptedModel(error)
        with pytest.raises(StepFailed) as failed:
            self._ask(model)
        assert failed.value.reason == reason
        assert len(model.calls) == 1

    def test_nothing_is_sent_once_sending_is_no_longer_allowed(self):
        model = ScriptedModel("not json", READ)
        answers = iter([True, False])
        with pytest.raises(StepFailed) as failed:
            self._ask(model, lambda: next(answers))
        assert failed.value.reason == "no_longer_allowed"
        assert len(model.calls) == 1

    def test_the_adapter_is_stopped_too_when_permission_ends_while_it_waits(self):
        """The provider's own retries pass this check, not only UniLink's."""
        from apps.ai.admission import scope

        state = {"allowed": True}

        class Waiting(ScriptedModel):
            def generate(self, system, user):
                state["allowed"] = False
                scope.mark_sent(model="m")
                raise AssertionError("it was sent")

        with pytest.raises(StepFailed) as failed:
            self._ask(Waiting(), lambda: state["allowed"])
        assert failed.value.reason == "no_longer_allowed"

    def test_a_programming_error_is_not_dressed_up_as_a_failed_step(self):
        with pytest.raises(TypeError):
            self._ask(ScriptedModel(TypeError("bug")))


class AwkwardReplyTests:
    def test_a_later_section_may_name_no_problem(self):
        raw = {"problem": "", "offers": [], "stated_needs": [], "likely_offers": [], "open_ends": []}
        with pytest.raises(BadReply):
            parse_read(json.dumps(raw))
        assert parse_read(json.dumps(raw), need_problem=False).problem == ""

    def test_a_stated_need_with_no_usable_type_or_quote_is_kept_apart_in_words(self):
        raw = {"problem": "p", "offers": [], "likely_offers": [], "open_ends": [], "stated_needs": [
            {"type": "money", "what": "A sponsor", "quote": "We lack a sponsor."}, {"type": "data"}]}
        read = parse_read(json.dumps(raw))
        assert (read.stated_needs, read.unchecked_needs, read.malformed) == ((), ("A sponsor",), 2)

    @pytest.mark.parametrize("sources", [["0"], 0, None])
    def test_an_edit_that_points_at_no_idea_at_all_is_refused(self, sources):
        gap = {"from": sources, "importance": "critical", "question": "Where?", "plain": "p", "ideal_offer": "i"}
        with pytest.raises(BadReply):
            parse_edit(json.dumps({"gaps": [gap], "usual": [], "general": []}))

    def test_characters_that_cannot_be_sent_or_stored_are_removed(self):
        raw = '{"problem": "River\\ud83d levels\\u0000", "offers": [], "stated_needs": [], "likely_offers": [], "open_ends": []}'
        assert parse_read(raw).problem == "River levels"
