"""The closed set of Inference tasks (IR-378, ADR-036 §Amendment).

Task names, defined here and nowhere else. A caller asks for a task rather
than for "the LLM", and an unrecognised name raises instead of falling
through to a default -- ADR-036's no-silent-fall-through rule, which the
amendment says matters more now that configuration is per task.

``task`` alone is avoided in shared code because Celery owns that word.
"""

from __future__ import annotations

from enum import Enum
from typing import Union


class InferenceTask(Enum):
    """What a model is being asked to do.

    ``DESCRIBE_FIGURE`` writes retrieval-only Figure descriptions (IR-852,
    ADR-056 §10), reached only through ``CompositionRoot.figure_describer``.
    ``TRANSCRIBE_FORMULA`` reads a Formula crop as LaTeX (IR-1102, ADR-067
    §Amendment), reached only through ``CompositionRoot.formula_transcriber``.
    ``UNILINK_READ``, ``UNILINK_GAPS`` and ``UNILINK_JUDGE`` read a proposal,
    find what it is missing and judge possible matches (IR-1455, ADR-082).
    """

    ANSWER = "answer"
    BRIEF = "brief"
    RESOLVE = "resolve"
    ROUTE = "route"
    PLAN = "plan"
    SCREEN = "screen"
    SUMMARY = "summary"
    DESCRIBE_FIGURE = "describe_figure"
    TRANSCRIBE_FORMULA = "transcribe_formula"
    UNILINK_READ = "unilink_read"
    UNILINK_GAPS = "unilink_gaps"
    UNILINK_JUDGE = "unilink_judge"

    @property
    def settings_prefix(self) -> str:
        """The settings namespace for this task, e.g. ``LLM_ANSWER``."""
        return f"LLM_{self.name}"

    @property
    def breaker_key(self) -> str:
        """This task's key into the circuit breaker registry (IR-386).

        A task's own namespace, distinct from `LLMProviderConfig.key`'s
        `base_url::model` -- two tasks pointed at the same vendor and model
        would otherwise share a breaker, so one task's rate limiting could
        stop an unrelated task from answering.
        """
        return f"inference-task::{self.value}"


class UnknownInferenceTask(ValueError):
    """A name outside the closed task set."""


def inference_task(name: Union[InferenceTask, str]) -> InferenceTask:
    """Coerce a task name to its ``InferenceTask``, or raise."""
    if isinstance(name, InferenceTask):
        return name
    try:
        return InferenceTask(name)
    except ValueError as exc:
        known = ", ".join(task.value for task in InferenceTask)
        raise UnknownInferenceTask(
            f"{name!r} is not an Inference task. The set is closed: {known}."
        ) from exc
