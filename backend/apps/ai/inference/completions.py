"""One structured completion record per model call, success or failure.

No record content, question, answer or reasoning text: only which model answered
and whether reasoning arrived. Token counts and cost are IR-330's. Wraps at
`CompositionRoot.llm_for`, so `build_profile_llm`'s return type is unchanged.
"""

from __future__ import annotations

import logging
from typing import Iterator, Optional, Sequence

from apps.ai.providers.dialects import DEFAULT_DIALECT, VendorDialect
from apps.ai.providers.ports import LLMProvider, StreamDelta
from apps.ai.providers.tool_calling import (
    Message,
    ToolCallingLLM,
    ToolCompletion,
    ToolDefinition,
)
from apps.ai.resilience.circuit import CircuitOpen
from apps.ai.providers.vision import ImageDescribingLLM, require_image_describing
from apps.ai.resilience.llm import require_tool_calling

from .profiles import Profile

LOGGER_NAME = "apps.ai.inference.completions"
logger = logging.getLogger(LOGGER_NAME)

# `error_kind` for a call the breaker refused before it was made.
CIRCUIT_OPEN = "circuit_open"


class CompletionLoggingLLMProvider(LLMProvider, ToolCallingLLM, ImageDescribingLLM):
    """One structured completion record per call to `profile`'s provider."""

    def __init__(self, provider: LLMProvider, profile: Profile) -> None:
        self._provider = provider
        self._profile = profile

    @property
    def model(self) -> str:
        return getattr(self._provider, "model", self._profile.model)

    @property
    def dialect(self) -> VendorDialect:
        return getattr(self._provider, "dialect", DEFAULT_DIALECT)

    @property
    def last_model_used(self) -> str:
        """The model that answered the last clean call (IR-1102)."""
        return self._model_used()

    def _model_used(self) -> str:
        """Which model answered a clean call; `.model` for a lone provider."""
        return getattr(self._provider, "last_model_used", None) or getattr(
            self._provider, "model", self._profile.model
        )

    def _model_attempted(self) -> str:
        """Which model raised the failure. `last_model_used` is set only on success, so
        `last_attempted_model` is read first.
        """
        return (
            getattr(self._provider, "last_attempted_model", None)
            or getattr(self._provider, "last_model_used", None)
            or getattr(self._provider, "model", self._profile.model)
        )

    @staticmethod
    def _error_kind(exc: BaseException) -> str:
        if isinstance(exc, CircuitOpen):
            return CIRCUIT_OPEN
        kind = getattr(exc, "kind", None)
        return kind.value if kind is not None else "unknown"

    def _record(
        self, *, model: str, reasoning_present: bool, error_kind: Optional[str]
    ) -> None:
        fallback_fired = model != self._profile.model
        logger.info(
            "inference completion task=%s vendor=%s model=%s "
            "fallback_fired=%s reasoning_present=%s error_kind=%s",
            self._profile.task.value,
            self._profile.vendor.value,
            model,
            fallback_fired,
            reasoning_present,
            error_kind or "",
            extra={
                "inference_task": self._profile.task.value,
                "vendor": self._profile.vendor.value,
                "model": model,
                "fallback_fired": fallback_fired,
                "reasoning_present": reasoning_present,
                "error_kind": error_kind,
            },
        )

    def generate(self, system: str, user: str) -> str:
        return self._logged(lambda: self._provider.generate(system, user))

    def describe_image(self, system: str, user: str, image: bytes, media_type: str) -> str:
        return self._logged(
            lambda: require_image_describing(self._provider).describe_image(system, user, image, media_type)
        )

    def _logged(self, call) -> str:
        try:
            text = call()
        except Exception as exc:
            self._record(
                model=self._model_attempted(),
                reasoning_present=False,
                error_kind=self._error_kind(exc),
            )
            raise
        # `generate()` returns text only; reasoning is `stream()`'s channel.
        self._record(model=self._model_used(), reasoning_present=False, error_kind=None)
        return text

    def stream(self, system: str, user: str) -> Iterator[StreamDelta]:
        reasoning_present = False
        try:
            for delta in self._provider.stream(system, user):
                if delta.reasoning:
                    reasoning_present = True
                yield delta
        except Exception as exc:
            self._record(
                model=self._model_attempted(),
                reasoning_present=reasoning_present,
                error_kind=self._error_kind(exc),
            )
            raise
        else:
            self._record(
                model=self._model_used(),
                reasoning_present=reasoning_present,
                error_kind=None,
            )

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        """As `generate`; completion content is read for presence only, never written."""
        try:
            completion = require_tool_calling(self._provider).complete_with_tools(
                system, user, tools, timeout_seconds=timeout_seconds
            )
        except Exception as exc:
            self._record(
                model=self._model_attempted(),
                reasoning_present=False,
                error_kind=self._error_kind(exc),
            )
            raise
        self._record(
            model=self._model_used(),
            reasoning_present=bool(completion.reasoning),
            error_kind=None,
        )
        return completion

    def converse_with_tools(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        try:
            completion = require_tool_calling(self._provider).converse_with_tools(
                messages, tools, timeout_seconds=timeout_seconds
            )
        except Exception as exc:
            self._record(
                model=self._model_attempted(),
                reasoning_present=False,
                error_kind=self._error_kind(exc),
            )
            raise
        self._record(
            model=self._model_used(),
            reasoning_present=bool(completion.reasoning),
            error_kind=None,
        )
        return completion
