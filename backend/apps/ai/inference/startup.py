"""Refusing to start on a misconfigured Inference task (IR-379).

Per-task configuration multiplies the number of things that can be mistyped,
which is why ADR-036 §Amendment makes its no-silent-fall-through rule *more*
important rather than less. Two mistakes take the deployment down here:

* an **unknown task name** -- `LLM_ANWSER_MODEL` configures nothing, and
  without this check reads as a feature that was never switched on;
* a **configured task with no key** -- which would otherwise surface days
  later as a failed answer on a reader's question.

One thing is deliberately not a mistake: a task **nobody configured** is off.
That is how a developer with a single Groq key runs IRIS with no OpenRouter
account.

**Configured means an operator set a model, in the environment.** Not "a model
resolved from somewhere": `answer` inherits the flat `LLM_MODEL`, which *ships
with a default*, so a Profile carrying a model does not mean anybody chose one
-- and refusing on the shipped default would make a vendor account a
precondition for running IRIS at all, including its test suite. Setting
`LLM_MODEL` **does** count, inherited or not, so the long-standing flat
configuration is checked like any other.

Split like ``config.settings.validation``: the rules are pure functions over
values they are handed, and the caller raises. That is the only way a fail-fast
path gets verified without booting Django once per broken environment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterable, Mapping, Optional

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.ai.admission.limits import Limits, NotConfigured, enforcing, read_limits

from .profiles import (
    Profile,
    UnknownVendor,
    Vendor,
    api_key_variables,
    model_variables,
    profile_for,
)
from .providers import task_lane
from .tasks import InferenceTask

#: The tasks UniLink cannot run without (IR-1455).
UNILINK_TASKS = (
    InferenceTask.UNILINK_READ, InferenceTask.UNILINK_GAPS, InferenceTask.UNILINK_JUDGE,
)

#: The per-task suffixes a Profile reads. A variable shaped
#: ``LLM_<SEGMENT>_<SUFFIX>`` is claiming to configure a task called SEGMENT.
PROFILE_SUFFIXES = (
    "VENDOR",
    "BASE_URL",
    "API_KEY",
    "MODEL",
    "FALLBACK_MODELS",
    "REASONING",
    "PROVIDER_ONLY",
    "PROVIDER_PINS",
    "CONTEXT_WINDOWS",
    "MAX_OUTPUT_TOKENS",
)

#: Segments that no longer configure anything, and what to do instead. A
#: refusal is the point in both cases: the value such a variable still holds
#: is the one that caused the failure its replacement exists to fix, and
#: ignoring it silently would let that survive a redeploy.
#:
#: `FALLBACK` was reserved until IR-385 -- it configured IR-321's cross-vendor
#: entry, which is now deleted rather than disabled, so a key left here buys a
#: second vendor nothing and only looks like insurance.
RENAMED_SEGMENTS = {
    "RESOLUTION": (
        "question resolution moved onto the `resolve` Inference task in "
        "IR-383. Move its value to LLM_RESOLVE_MODEL and remove {name}. "
        "Leaving it set is how a withdrawn model survives a redeploy and "
        "fails every follow-up."
    ),
    "FALLBACK": (
        "cross-vendor failover was removed in IR-385, which ADR-008 rejects "
        "a second vendor for. A fallback list is per Inference task now: put "
        "its models in LLM_<TASK>_FALLBACK_MODELS, on the account that task "
        "already reaches, and remove {name}. Leaving it set reads as a "
        "second vendor still being tried; none is."
    ),
}

_PREFIX = "LLM_"


@dataclass(frozen=True)
class TaskKeyState:
    """One task's key situation, as the pure rule needs to see it.

    ``model_variable`` is the variable that configures the task, or empty when
    nobody configured it -- carried rather than a bare flag so the refusal can
    name the variable that turned the task on as well as the one that is
    missing. For `answer` it may be the inherited flat ``LLM_MODEL``.
    """

    task: InferenceTask
    model_variable: str
    api_key: str
    key_variables: tuple[str, ...]

    @property
    def configured(self) -> bool:
        return bool(self.model_variable)


def _task_segment(name: str) -> Optional[str]:
    """The task a variable name claims to configure, or ``None``.

    Longest suffix first, so ``LLM_ANSWER_FALLBACK_MODELS`` is read as
    `answer`'s fallback list rather than as a task called ANSWER_FALLBACK.
    """
    if not name.startswith(_PREFIX):
        return None
    rest = name[len(_PREFIX) :]
    for suffix in sorted(PROFILE_SUFFIXES, key=len, reverse=True):
        if rest.endswith(f"_{suffix}"):
            segment = rest[: -len(suffix) - 1]
            return segment or None
    return None


def unknown_task_problems(names: Iterable[str]) -> tuple[str, ...]:
    """What is wrong with these variable names, by task name.

    One problem per mistyped segment rather than per variable: a typo repeated
    across a task's four variables is one mistake.
    """
    offenders: dict[str, str] = {}

    for name in names:
        segment = _task_segment(name)
        if segment is None:
            continue
        if segment.lower() in {task.value for task in InferenceTask}:
            continue
        offenders.setdefault(segment, name)

    return tuple(
        _unknown_task_problem(segment, name)
        for segment, name in sorted(offenders.items())
    )


def _unknown_task_problem(segment: str, name: str) -> str:
    known = ", ".join(task.value for task in InferenceTask)
    retired = RENAMED_SEGMENTS.get(segment)
    if retired:
        # Naming the replacement rather than the whole set: this variable was
        # correct configuration until a named ticket moved it, so the operator
        # needs a rename, not a lesson about the task set.
        return f"{name} no longer configures anything: " + retired.format(name=name)
    return (
        f"{name} configures {segment.lower()!r}, which is not an Inference "
        f"task. The set is closed and lives in code: {known}. Fix the name or "
        f"remove the variable -- it currently configures nothing, so the "
        f"feature it looks like it enables is off."
    )


def missing_key_problems(states: Iterable[TaskKeyState]) -> tuple[str, ...]:
    """Which configured tasks cannot reach their vendor.

    Every problem, never the first: a deployment that fixes one variable per
    restart is a bad afternoon.
    """
    problems = []
    for state in states:
        if not state.configured or state.api_key.strip():
            continue
        where = " or ".join(state.key_variables)
        problems.append(
            f"The {state.task.value!r} Inference task is configured "
            f"({state.model_variable} is set) but has no vendor key. Set "
            f"{where}, or unset {state.model_variable} to leave the task off. "
            f"A task with no key is a deployment mistake, not an off switch: "
            f"every question routed to it would fail."
        )
    return tuple(problems)


def provider_pin_problems(profiles: Iterable[Profile]) -> tuple[str, ...]:
    """Tasks pinned to providers their vendor cannot route between (IR-489).

    A pin only OpenRouter honours; elsewhere it would read as protection.
    """
    profiles = tuple(profiles)
    problems = []
    for profile in profiles:
        pins = dict(profile.model_provider_pins)
        if pins and profile.provider_only:
            problems.append(
                f"{profile.task.settings_prefix}_PROVIDER_PINS and "
                "_PROVIDER_ONLY cannot both be set."
            )
        if pins and profile.vendor is not Vendor.OPENROUTER:
            problems.append(f"{profile.task.settings_prefix}_PROVIDER_PINS requires OpenRouter.")
        if pins and (set(pins) != set(profile.models)):
            problems.append(
                f"{profile.task.settings_prefix}_PROVIDER_PINS must name "
                "every configured model, and no other model."
            )
        if (
            profile.task is InferenceTask.ANSWER
            and profile.is_configured
            and profile.vendor is Vendor.OPENROUTER
        ):
            if profile.fallback_models and not pins:
                problems.append(
                    "LLM_ANSWER_PROVIDER_PINS must restrict each OpenRouter "
                    "answer model and fallback to a verified US/EU endpoint "
                    "(IR-485 #6)."
                )
            elif not pins and not profile.provider_only:
                problems.append(
                    "LLM_ANSWER_PROVIDER_ONLY is required for OpenRouter "
                    "answers: choose providers with verified US/EU hosting "
                    "(IR-485 #6)."
                )
    return tuple(problems) + tuple(
        f"{profile.task.settings_prefix}_PROVIDER_ONLY is set, but the "
        f"{profile.task.value!r} task is at {profile.vendor.value}, which has "
        "no provider routing. Move the task to openrouter or remove the pin."
        for profile in profiles
        if profile.provider_only and profile.vendor is not Vendor.OPENROUTER
    )


def unilink_problems(
    *, enabled: bool, enforcing: bool, limits: Optional[Limits], unset_limits: str,
    profiles: Iterable[Profile],
) -> tuple[str, ...]:
    """What UniLink still needs before it may be on (IR-1455, ADR-082).

    ``profiles`` are the `UNILINK_TASKS` Profiles. ``limits`` is ``None`` when
    some are unset, which ``unset_limits`` names. Off, nothing is needed.
    """
    if not enabled:
        return ()
    profiles = tuple(profiles)
    problems = []
    for profile in profiles:
        prefix = profile.task.settings_prefix
        needed = {
            f"{prefix}_MODEL": profile.model,
            f"{prefix}_API_KEY": profile.api_key,
            f"{prefix}_MAX_OUTPUT_TOKENS": profile.max_output_tokens,
            # Unpublished text goes only to hosts someone has checked.
            f"{prefix}_PROVIDER_ONLY (or _PROVIDER_PINS)":
                profile.provider_only or profile.model_provider_pins,
        }
        problems += [
            f"AI_UNILINK_ENABLED is on but {name} is not set."
            for name, value in needed.items() if not value
        ]
    if not enforcing:
        problems.append(
            "AI_UNILINK_ENABLED is on but AI_PROVIDER_ADMISSION is not 'enforce', "
            "so nothing limits what UniLink spends."
        )
    elif limits is None:
        problems.append(f"AI_UNILINK_ENABLED is on but these limits are not set: {unset_limits}.")
    else:
        # Admission refuses an unknown lane or an unpriced model on every call.
        problems += [
            f"AI_UNILINK_ENABLED is on but AI_ADMISSION_LANE_CONCURRENCY has no {lane!r} lane."
            for lane in sorted({task_lane(profile.task) for profile in profiles} - set(limits.lanes))
        ]
        used = {model for profile in profiles for model in profile.models if model}
        problems += [
            f"AI_UNILINK_ENABLED is on but AI_ADMISSION_PRICES has no price for {model!r}."
            for model in sorted(used - set(limits.prices))
        ]
    return tuple(problems)


def _unilink_problems_now() -> tuple[str, ...]:
    enabled = bool(getattr(settings, "AI_UNILINK_ENABLED", False))
    limits, unset = None, ""
    if enabled and enforcing():
        try:
            limits = read_limits()
        except NotConfigured as exc:
            unset = str(exc)
    return unilink_problems(
        enabled=enabled, enforcing=enforcing(), limits=limits, unset_limits=unset,
        profiles=(profile_for(task) for task in UNILINK_TASKS),
    )


def inference_configuration_problems(
    *, names: Iterable[str], keys: Iterable[TaskKeyState]
) -> tuple[str, ...]:
    """Everything wrong with this Inference configuration."""
    return unknown_task_problems(names) + missing_key_problems(keys)


def configured_environment() -> Mapping[str, str]:
    """Where a task name can be mistyped: the process environment and ``.env``.

    Both, because either can carry the typo and neither sees the other's. A
    mistyped name never becomes a Django setting -- nothing reads it -- so
    scanning ``settings`` would find nothing to complain about.
    """
    environment = dict(os.environ)
    for name, value in _dotenv_values().items():
        environment.setdefault(name, value)
    return environment


def _dotenv_values() -> Mapping[str, str]:
    """``backend/.env`` as python-decouple already parsed it, or nothing.

    Reached through the loaded repository rather than by re-reading the file:
    one parser, and no second opinion about quoting or comments.
    """
    try:
        from decouple import config

        return dict(config.config.repository.data)
    except (ImportError, AttributeError, TypeError):
        # A repository that is not a parsed file, or none loaded yet. Narrow
        # on purpose: swallowing everything here would turn a real fault into
        # silently reduced coverage, which is the failure this module exists
        # to prevent.
        return {}


def task_key_states(environment: Mapping[str, str]) -> tuple[TaskKeyState, ...]:
    """Each task's key situation, resolved through its Profile."""
    return tuple(
        TaskKeyState(
            task=task,
            model_variable=_model_variable_set_in(environment, task),
            api_key=profile_for(task).api_key,
            key_variables=api_key_variables(task),
        )
        for task in InferenceTask
    )


def _model_variable_set_in(
    environment: Mapping[str, str], task: InferenceTask
) -> str:
    """Which variable configured ``task``, in the environment, or empty.

    The environment rather than the resolved Profile, because `answer`
    inherits ``LLM_MODEL`` and that setting *ships with a default*: a Profile
    with a model does not mean an operator chose one, and refusing to start on
    the shipped default would make a vendor account a precondition for running
    IRIS at all -- including its test suite.
    """
    for variable in model_variables(task):
        if environment.get(variable, "").strip():
            return variable
    return ""


def verify_inference_configuration() -> None:
    """Refuse to start rather than fail on a reader's question.

    The same posture the rest of IRIS takes toward a missing secret: taking
    the deployment down is louder than serving requests that cannot work.
    """
    environment = configured_environment()
    try:
        keys = task_key_states(environment)
    except UnknownVendor as exc:
        # A vendor outside the sanctioned pair is the same class of typo, and
        # it would otherwise wait for the first call to that task.
        raise ImproperlyConfigured(str(exc)) from exc

    problems = inference_configuration_problems(
        names=environment.keys(), keys=keys
    ) + provider_pin_problems(profile_for(task) for task in InferenceTask)
    problems += tuple(
        f"{name} cannot configure brief independently; the brief task inherits "
        "the answer Profile. Configure LLM_ANSWER_* instead."
        for name, value in sorted(environment.items())
        if (_task_segment(name) or "").lower() == "brief" and value.strip()
    )
    problems += _unilink_problems_now()
    if problems:
        raise ImproperlyConfigured(
            "Inference configuration (IR-379):\n"
            + "\n".join(f"  - {problem}" for problem in problems)
        )
