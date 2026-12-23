"""UniLink's three model tasks and their settings (IR-1455). Calls no vendor."""

import pytest
from django.core.exceptions import ImproperlyConfigured

from apps.ai.inference import (
    DataPolicy, InferenceTask, UnknownInferenceTask, build_profile_llm, inference_task,
    profile_for, verify_inference_configuration,
)
from apps.ai.inference.startup import unknown_task_problems
from apps.ai.providers.openai_compatible import LLMUnavailable

pytestmark = pytest.mark.django_required

TASKS = (InferenceTask.UNILINK_READ, InferenceTask.UNILINK_GAPS, InferenceTask.UNILINK_JUDGE)
SETTINGS = {
    "VENDOR": "openrouter", "BASE_URL": "", "API_KEY": "k", "MODEL": "vendor/model",
    "FALLBACK_MODELS": "", "PROVIDER_ONLY": "some-host/us", "PROVIDER_PINS": "", "MAX_OUTPUT_TOKENS": "4000",
}


LIMITS = {
    "CAMPAIGN": "test", "CAMPAIGN_MAX_ATTEMPTS": 10, "CAMPAIGN_MAX_INPUT_TOKENS": 10,
    "CAMPAIGN_MAX_OUTPUT_TOKENS": 10, "CAMPAIGN_MAX_COST_USD": 1, "CAMPAIGN_MAX_ACTIVE_MINUTES": 1,
    "RESERVE_FRACTION": "0.1", "RUN_MAX_ATTEMPTS": 5, "RUN_MAX_INPUT_TOKENS": 5, "RUN_MAX_OUTPUT_TOKENS": 5,
    "RUN_MAX_COST_USD": 1, "ACCOUNT_CONCURRENCY": 1, "MAX_OUTPUT_TOKENS": 100, "QUEUE_DEPTH": 1,
    "QUEUE_PER_USER": 1, "LANE_CONCURRENCY": '{"unilink": 1}',
    "PRICES": '{"vendor/model": {"input": 1, "output": 1}}',
}


@pytest.fixture
def configured(settings):
    for name, value in LIMITS.items():
        setattr(settings, f"AI_ADMISSION_{name}", value)
    settings.AI_UNILINK_ENABLED = True
    settings.AI_PROVIDER_ADMISSION = "enforce"
    for task in TASKS:
        for name, value in SETTINGS.items():
            setattr(settings, f"{task.settings_prefix}_{name}", value)
    return settings


class TaskTests:
    def test_a_task_outside_the_list_is_still_an_error(self):
        with pytest.raises(UnknownInferenceTask):
            inference_task("unilink_guess")

    def test_each_task_has_its_own_model_limit_and_breaker(self, configured):
        for number, task in enumerate(TASKS, start=1):
            setattr(configured, f"{task.settings_prefix}_MODEL", f"vendor/model-{number}")
            setattr(configured, f"{task.settings_prefix}_MAX_OUTPUT_TOKENS", str(number * 1000))
        profiles = [profile_for(task) for task in TASKS]
        assert [p.model for p in profiles] == ["vendor/model-1", "vendor/model-2", "vendor/model-3"]
        assert [p.max_output_tokens for p in profiles] == [1000, 2000, 3000]
        assert all(p.data_policy is DataPolicy.NO_TRAINING for p in profiles)
        assert len({task.breaker_key for task in TASKS}) == 3

    def test_an_unset_task_is_off_and_borrows_no_other_model(self, settings):
        settings.LLM_ANSWER_MODEL = settings.LLM_MODEL = "answer-model"
        for task in TASKS:
            setattr(settings, f"{task.settings_prefix}_MODEL", "")
            with pytest.raises(LLMUnavailable, match=f"{task.settings_prefix}_MODEL"):
                build_profile_llm(profile_for(task))

    def test_the_output_limit_reaches_the_request(self, configured, monkeypatch):
        seen = []
        monkeypatch.setattr("apps.ai.inference.providers.build_task_llm",
                            lambda configs, breaker_key: seen.extend(configs))
        profile = profile_for(InferenceTask.UNILINK_GAPS)
        build_profile_llm(profile)
        build_profile_llm(profile, max_tokens=100)
        build_profile_llm(profile, max_tokens=9000)
        assert [config.max_tokens for config in seen] == [4000, 100, 4000]
        assert seen[0].provider_only == ("some-host/us",)

    @pytest.mark.parametrize("value", ["0", "-1", "many", "1.5"])
    def test_a_limit_that_is_not_a_positive_number_is_refused(self, configured, value):
        configured.LLM_UNILINK_READ_MAX_OUTPUT_TOKENS = value
        with pytest.raises(ImproperlyConfigured, match="LLM_UNILINK_READ_MAX_OUTPUT_TOKENS"):
            profile_for(InferenceTask.UNILINK_READ)


class StartupTests:
    def test_a_complete_configuration_starts(self, configured):
        verify_inference_configuration()

    @pytest.mark.parametrize("task", TASKS)
    @pytest.mark.parametrize("name", ["MODEL", "API_KEY", "MAX_OUTPUT_TOKENS", "PROVIDER_ONLY"])
    def test_with_unilink_on_a_missing_setting_stops_startup(self, configured, task, name):
        setattr(configured, f"{task.settings_prefix}_{name}", "")
        with pytest.raises(ImproperlyConfigured, match=f"{task.settings_prefix}_{name}"):
            verify_inference_configuration()

    def test_with_unilink_on_spending_must_be_limited(self, configured):
        configured.AI_PROVIDER_ADMISSION = "off"
        with pytest.raises(ImproperlyConfigured, match="AI_PROVIDER_ADMISSION"):
            verify_inference_configuration()

    @pytest.mark.parametrize("name, value, says", [
        ("CAMPAIGN_MAX_COST_USD", "", "AI_ADMISSION_CAMPAIGN_MAX_COST_USD"),
        ("LANE_CONCURRENCY", '{"chat": 1}', "unilink"),
        ("PRICES", '{"other/model": {"input": 1, "output": 1}}', "vendor/model"),
    ])
    def test_with_unilink_on_a_limit_that_would_refuse_every_call_stops_startup(
        self, configured, name, value, says
    ):
        setattr(configured, f"AI_ADMISSION_{name}", value)
        with pytest.raises(ImproperlyConfigured, match=says):
            verify_inference_configuration()

    def test_a_mistyped_task_in_an_output_limit_is_caught(self):
        assert unknown_task_problems(["LLM_UNILNK_READ_MAX_OUTPUT_TOKENS"])

    def test_with_unilink_off_nothing_needs_setting(self, configured):
        configured.AI_UNILINK_ENABLED = False
        configured.AI_PROVIDER_ADMISSION = "off"
        for task in TASKS:
            for name in SETTINGS:
                setattr(configured, f"{task.settings_prefix}_{name}", "")
        verify_inference_configuration()
