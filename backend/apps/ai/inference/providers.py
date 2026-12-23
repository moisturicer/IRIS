"""Building the `LLMProvider` a Profile describes (IR-378, IR-385, IR-386).

One adapter per protocol (ADR-036), so a Profile is a `base_url`, an
`api_key` and a model list -- and the list is walked by the same resilience
stack every task shares, `apps.ai.resilience.llm.build_task_llm`.

**Who walks the list depends on the vendor** (IR-385). Both routes stay inside
one account, which is the only kind of fallback ADR-008 §Amendment permits:

* a vendor with no native multi-model field -- Groq -- is looped here: one
  config per model, wrapped in `FallbackLLMProvider`, which moves to the next
  model only on a failure another model could fix (`network`, `timeout`,
  `rate_limit`);
* OpenRouter's native `models` field is used only when the list has no
  per-model provider pins. A pinned list is tried one model per request, so
  each model receives its own endpoint restriction.

**Cross-vendor failover is gone, not switched off** (IR-385). The
`LLM_FALLBACK_*` second vendor IR-321 shipped -- a second key, a second
company receiving IRIS text -- was the contradiction ADR-008 recorded by name.
Its settings and the config they built are deleted, so a Profile's fallback
list is the only fallback there is.

**One circuit breaker for the whole list, keyed on the task (IR-386).**
`build_task_llm`, not a per-model breaker: the latter would let two tasks
sharing a vendor and model share a breaker too -- a busy `summary` tripping
it would stop `answer` for a reason that has nothing to do with answering.
Keying on `profile.task.breaker_key` instead means each task's breaker only
opens once every model in *its own* list has failed a call, not on the first
one.
"""

from __future__ import annotations

from typing import Optional

from apps.ai.providers.dialects import dialect_for
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.providers.ports import LLMProvider
from apps.ai.resilience.llm import LLMProviderConfig, build_task_llm

from .profiles import DataPolicy, Profile
from .tasks import InferenceTask

BRIEF_OUTPUT_TOKENS = 4096

#: The admission lane each task's attempts are charged to when no workload
#: names one (IR-545). A workload -- research, ingestion -- overrides it.
_TASK_LANES = {
    InferenceTask.ANSWER: "chat",
    InferenceTask.BRIEF: "research",
    InferenceTask.RESOLVE: "chat",
    InferenceTask.ROUTE: "chat",
    InferenceTask.PLAN: "research",
    InferenceTask.SCREEN: "research",
    InferenceTask.SUMMARY: "overview",
    InferenceTask.DESCRIBE_FIGURE: "ingestion",
    InferenceTask.TRANSCRIBE_FORMULA: "ingestion",
    InferenceTask.UNILINK_READ: "unilink",
    InferenceTask.UNILINK_GAPS: "unilink",
    InferenceTask.UNILINK_JUDGE: "unilink",
}


def task_lane(task: InferenceTask) -> str:
    return _TASK_LANES[task]


def build_profile_llm(
    profile: Profile,
    breaker_key: Optional[str] = None,
    max_tokens: Optional[int] = None,
    lane: Optional[str] = None,
    application_fallbacks: bool = False,
) -> LLMProvider:
    """The provider `profile`'s task reaches its model through.

    `breaker_key` defaults to the task's own. The evidence shadow passes its
    own key (IR-466), so its failures never open the reader's breaker.
    `max_tokens` caps each completion (IR-481); `None` sends no cap except
    for brief, whose completion is always bounded by BRIEF_OUTPUT_TOKENS, and
    for a Profile with its own `max_output_tokens`, which a caller can only lower.
    """
    if not profile.is_configured:
        prefix = (
            InferenceTask.ANSWER.settings_prefix
            if profile.task is InferenceTask.BRIEF
            else profile.task.settings_prefix
        )
        raise LLMUnavailable(
            f"the {profile.task.value!r} Inference task has no model. Set "
            f"{prefix}_MODEL, or leave the task off; "
            "there is no shared default to fall through to (ADR-036)."
        )

    if profile.task is InferenceTask.BRIEF:
        max_tokens = (
            BRIEF_OUTPUT_TOKENS
            if max_tokens is None
            else min(max_tokens, BRIEF_OUTPUT_TOKENS)
        )

    if profile.max_output_tokens is not None:
        max_tokens = min(max_tokens or profile.max_output_tokens, profile.max_output_tokens)

    # A task whose Reasoning is not shown sends no reasoning configuration at
    # all (IR-380), rather than inheriting `LLM_REASONING_EFFORT`: there is no
    # live-typing moment to show the working in, and the tokens are paid for
    # either way. `None` keeps the inherited setting for the tasks that do.
    reasoning_effort = None if profile.reasoning_visible else ""

    pins = dict(profile.model_provider_pins)

    def config(model: str, fallback_models: tuple[str, ...] = ()) -> LLMProviderConfig:
        # GLM 5.3 Flash always reasons and accepts low/high/max. The shared
        # setting may be empty or "medium", so use its supported high setting.
        model_effort = "high" if model == "z-ai/glm-5.3-flash" else reasoning_effort
        return LLMProviderConfig(
            base_url=profile.base_url,
            api_key=profile.api_key,
            model=model,
            reasoning_effort=model_effort,
            vendor=profile.vendor.value,
            fallback_models=fallback_models,
            max_tokens=max_tokens,
            provider_only=pins.get(model, profile.provider_only),
            lane=lane or task_lane(profile.task),
            zero_retention=profile.data_policy is DataPolicy.ZERO_RETENTION,
        )

    if pins or profile.task is InferenceTask.BRIEF or application_fallbacks:
        configs = [config(model) for model in profile.models]
    elif dialect_for(profile.vendor.value).resolves_fallback:
        configs = [config(profile.model, profile.fallback_models)]
    else:
        configs = [config(model) for model in profile.models]

    return build_task_llm(configs, breaker_key=breaker_key or profile.task.breaker_key)
