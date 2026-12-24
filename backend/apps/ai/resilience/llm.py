"""Retry, circuit-breaker and fallback decorators around the `LLMProvider` port.

Behaviour follows `ErrorKind`, not exception type:

* `network`/`timeout`: retried once on the same provider, then switch-worthy.
* `rate_limit`: never retried (it spends a budget already gone), always switch-worthy.
* `auth`/`context_overflow`/`unknown`: give up at once. A misconfigured key is never
  silently retried (ADR-036).

Fallback is a list of models on one vendor account, never a second vendor
(ADR-008 and ADR-036, amended).
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from typing import Callable, Dict, Iterator, Optional, Sequence, Tuple

from apps.ai.providers.dialects import DEFAULT_DIALECT, VendorDialect
from apps.ai.providers.errors import ErrorKind
from apps.ai.providers.openai_compatible import DeadlineExceeded
from apps.ai.providers.ports import LLMProvider, StreamDelta
from apps.ai.providers.tool_calling import (
    Message,
    ToolCallingLLM,
    ToolCompletion,
    ToolDefinition,
)

from apps.ai.providers.vision import ImageDescribingLLM, require_image_describing

from .circuit import CircuitBreaker, CircuitOpen
from .retry import retry_with_backoff

logger = logging.getLogger(__name__)

# One retry only: a person is waiting on this answer.
INTERACTIVE_RETRY_ATTEMPTS = 2

# These fail the same way again, so only `network` and `timeout` are retried.
_GIVE_UP_ON_RETRY = (
    ErrorKind.AUTH,
    ErrorKind.RATE_LIMIT,
    ErrorKind.CONTEXT_OVERFLOW,
    ErrorKind.UNKNOWN,
)

#: A spent run deadline cannot be fixed by trying again.
_GIVE_UP_ON = (DeadlineExceeded,)

# `auth` and `context_overflow` are absent on purpose: another model on the same
# account cannot fix them.
_SWITCH_KINDS = (ErrorKind.RATE_LIMIT, ErrorKind.NETWORK, ErrorKind.TIMEOUT)


def is_switchable_failure(exc: BaseException) -> bool:
    """Whether `FallbackLLMProvider` should try the next model for `exc`.

    An open circuit always qualifies.
    """
    if isinstance(exc, CircuitOpen):
        return True
    if getattr(exc, "counts_against_circuit", True) is False:
        return False
    return getattr(exc, "kind", None) in _SWITCH_KINDS


def require_tool_calling(provider: object) -> ToolCallingLLM:
    """`provider` as a `ToolCallingLLM`, or a loud refusal.

    Falling back to `generate` would quietly turn a routing decision into text.
    """
    if not isinstance(provider, ToolCallingLLM):
        raise TypeError(
            f"{type(provider).__name__} does not implement ToolCallingLLM; "
            "a tool-calling decision cannot be carried through it"
        )
    return provider


# Streaming: retry and failover are permitted only before the first delta is
# yielded, or the reader would see text repeated. `_open_stream` draws that line.


def _open_stream(
    make_stream: Callable[[], Iterator[StreamDelta]],
) -> Tuple[Optional[StreamDelta], Iterator[StreamDelta]]:
    """Start a stream and take its first delta, or ``None`` if it was empty."""
    iterator = iter(make_stream())
    try:
        return next(iterator), iterator
    except StopIteration:
        return None, iter(())


def _yield_from_opened(
    opened: Tuple[Optional[StreamDelta], Iterator[StreamDelta]],
) -> Iterator[StreamDelta]:
    first, rest = opened
    if first is not None:
        yield first
    yield from rest


class RetryingLLMProvider(LLMProvider, ToolCallingLLM, ImageDescribingLLM):
    """Retries a transient failure on the same provider, `attempts` tries in total.

    `sleep` is injectable so a test need not wait.
    """

    def __init__(
        self,
        provider: LLMProvider,
        attempts: int = INTERACTIVE_RETRY_ATTEMPTS,
        sleep: Optional[Callable[[float], None]] = None,
    ) -> None:
        self._provider = provider
        self._attempts = attempts
        self._sleep = sleep

    @property
    def model(self) -> str:
        return getattr(self._provider, "model", "unknown")

    @property
    def dialect(self) -> VendorDialect:
        return getattr(self._provider, "dialect", DEFAULT_DIALECT)

    def generate(self, system: str, user: str) -> str:
        kwargs = {} if self._sleep is None else {"sleep": self._sleep}
        return retry_with_backoff(
            lambda: self._provider.generate(system, user),
            attempts=self._attempts,
            give_up_on=_GIVE_UP_ON,
            give_up_on_kind=_GIVE_UP_ON_RETRY,
            **kwargs,
        )

    def describe_image(self, system: str, user: str, image: bytes, media_type: str) -> str:
        kwargs = {} if self._sleep is None else {"sleep": self._sleep}
        return retry_with_backoff(
            lambda: require_image_describing(self._provider).describe_image(system, user, image, media_type),
            attempts=self._attempts,
            give_up_on=_GIVE_UP_ON,
            give_up_on_kind=_GIVE_UP_ON_RETRY,
            **kwargs,
        )

    def stream(self, system: str, user: str) -> Iterator[StreamDelta]:
        """The same retry, around opening the stream only."""
        kwargs = {} if self._sleep is None else {"sleep": self._sleep}
        yield from _yield_from_opened(
            retry_with_backoff(
                lambda: _open_stream(lambda: self._provider.stream(system, user)),
                attempts=self._attempts,
                give_up_on=_GIVE_UP_ON,
                give_up_on_kind=_GIVE_UP_ON_RETRY,
                **kwargs,
            )
        )

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        kwargs = {} if self._sleep is None else {"sleep": self._sleep}
        return retry_with_backoff(
            lambda: require_tool_calling(self._provider).complete_with_tools(
                system, user, tools, timeout_seconds=timeout_seconds
            ),
            attempts=self._attempts,
            give_up_on=_GIVE_UP_ON,
            give_up_on_kind=_GIVE_UP_ON_RETRY,
            **kwargs,
        )

    def converse_with_tools(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        kwargs = {} if self._sleep is None else {"sleep": self._sleep}
        return retry_with_backoff(
            lambda: require_tool_calling(self._provider).converse_with_tools(
                messages, tools, timeout_seconds=timeout_seconds
            ),
            attempts=self._attempts,
            give_up_on=_GIVE_UP_ON,
            give_up_on_kind=_GIVE_UP_ON_RETRY,
            **kwargs,
        )


class CircuitBreakingLLMProvider(LLMProvider, ToolCallingLLM, ImageDescribingLLM):
    """Refuses to call a provider whose circuit is open.

    Production passes the shared breaker from `breaker_for`; an omitted one is private
    to this instance and never trips, which only a test can use.
    """

    def __init__(
        self, provider: LLMProvider, breaker: Optional[CircuitBreaker] = None
    ) -> None:
        self._provider = provider
        self._breaker = breaker or CircuitBreaker()

    @property
    def model(self) -> str:
        return getattr(self._provider, "model", "unknown")

    @property
    def dialect(self) -> VendorDialect:
        return getattr(self._provider, "dialect", DEFAULT_DIALECT)

    @property
    def last_model_used(self) -> Optional[str]:
        """Proxies `FallbackLLMProvider.last_model_used`; None for a lone provider."""
        return getattr(self._provider, "last_model_used", None)

    @property
    def last_attempted_model(self) -> Optional[str]:
        """Proxies `FallbackLLMProvider.last_attempted_model`."""
        return getattr(self._provider, "last_attempted_model", None)

    def generate(self, system: str, user: str) -> str:
        return self._breaker.call(lambda: self._provider.generate(system, user))

    def describe_image(self, system: str, user: str, image: bytes, media_type: str) -> str:
        return self._breaker.call(
            lambda: require_image_describing(self._provider).describe_image(system, user, image, media_type)
        )

    def stream(self, system: str, user: str) -> Iterator[StreamDelta]:
        """Guards opening the stream, not consuming it.

        A generator returns before producing anything, so wrapping consumption in `call`
        would record success too early.
        """
        yield from _yield_from_opened(
            self._breaker.call(
                lambda: _open_stream(lambda: self._provider.stream(system, user))
            )
        )

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        return self._breaker.call(
            lambda: require_tool_calling(self._provider).complete_with_tools(
                system, user, tools, timeout_seconds=timeout_seconds
            )
        )

    def converse_with_tools(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        return self._breaker.call(
            lambda: require_tool_calling(self._provider).converse_with_tools(
                messages, tools, timeout_seconds=timeout_seconds
            )
        )


class FallbackLLMProvider(LLMProvider, ToolCallingLLM, ImageDescribingLLM):
    """Tries each model in order, switching only on a switch-worthy failure.

    Every entry is the same vendor account (ADR-008 amendment). `last_model_used`
    names the model that answered, so an evaluation run can detect a silent fallback
    (ADR-023). `last_attempted_model` is set before every attempt, so a failure can
    name its model.
    """

    def __init__(
        self,
        providers: Sequence[LLMProvider],
        switch_on: Callable[[BaseException], bool] = is_switchable_failure,
    ) -> None:
        if not providers:
            raise ValueError("FallbackLLMProvider needs at least one provider")
        self._providers = list(providers)
        self._switch_on = switch_on
        self.last_model_used: Optional[str] = None
        self.last_attempted_model: Optional[str] = None

    @property
    def model(self) -> str:
        return self.last_model_used or getattr(self._providers[0], "model", "unknown")

    @property
    def dialect(self) -> VendorDialect:
        """Every entry is the same vendor, so the first one's dialect stands for all."""
        return getattr(self._providers[0], "dialect", DEFAULT_DIALECT)

    def generate(self, system: str, user: str) -> str:
        return self._walk(lambda provider: provider.generate(system, user))

    def describe_image(self, system: str, user: str, image: bytes, media_type: str) -> str:
        return self._walk(
            lambda provider: require_image_describing(provider).describe_image(system, user, image, media_type)
        )

    def _walk(self, call: Callable[[LLMProvider], str]) -> str:
        failure: Optional[BaseException] = None
        for provider in self._providers:
            self.last_attempted_model = getattr(provider, "model", None)
            try:
                text = call(provider)
            except Exception as exc:
                if not self._switch_on(exc):
                    raise
                failure = exc
                self._log_switch(provider, exc)
                continue
            self.last_model_used = self.last_attempted_model
            return text
        assert failure is not None
        raise failure

    def stream(self, system: str, user: str) -> Iterator[StreamDelta]:
        """The same walk down the list, switching only while the stream has produced nothing."""
        failure: Optional[BaseException] = None
        for provider in self._providers:
            self.last_attempted_model = getattr(provider, "model", None)
            try:
                opened = _open_stream(lambda p=provider: p.stream(system, user))
            except Exception as exc:
                if not self._switch_on(exc):
                    raise
                failure = exc
                self._log_switch(provider, exc)
                continue
            self.last_model_used = self.last_attempted_model
            yield from _yield_from_opened(opened)
            return
        assert failure is not None
        raise failure

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        """`generate`'s walk and `last_model_used` bookkeeping, for a tool call."""
        failure: Optional[BaseException] = None
        for provider in self._providers:
            self.last_attempted_model = getattr(provider, "model", None)
            try:
                completion = require_tool_calling(provider).complete_with_tools(
                    system, user, tools, timeout_seconds=timeout_seconds
                )
            except Exception as exc:
                if not self._switch_on(exc):
                    raise
                failure = exc
                self._log_switch(provider, exc)
                continue
            self.last_model_used = self.last_attempted_model
            return completion
        assert failure is not None
        raise failure

    def converse_with_tools(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        """The same walk as `complete_with_tools`, over a message list."""
        failure: Optional[BaseException] = None
        for provider in self._providers:
            self.last_attempted_model = getattr(provider, "model", None)
            try:
                completion = require_tool_calling(provider).converse_with_tools(
                    messages, tools, timeout_seconds=timeout_seconds
                )
            except Exception as exc:
                if not self._switch_on(exc):
                    raise
                failure = exc
                self._log_switch(provider, exc)
                continue
            self.last_model_used = self.last_attempted_model
            return completion
        assert failure is not None
        raise failure

    def _log_switch(self, provider: LLMProvider, exc: BaseException) -> None:
        logger.warning(
            "LLM provider %s unavailable (%s); trying the next "
            "configured provider",
            getattr(provider, "model", "?"),
            getattr(exc, "kind", type(exc).__name__),
        )


_breakers: Dict[str, CircuitBreaker] = {}
_breakers_lock = threading.Lock()


def breaker_for(key: str) -> CircuitBreaker:
    """The shared breaker for the provider identified by `key`.

    Process-wide because a new `CompositionRoot` is built on most requests, and a
    per-root breaker would never trip.
    """
    with _breakers_lock:
        breaker = _breakers.get(key)
        if breaker is None:
            breaker = CircuitBreaker()
            _breakers[key] = breaker
        return breaker


def reset_llm_breakers() -> None:
    """Test-only: clear every breaker so one test's trip cannot leak into the next."""
    with _breakers_lock:
        _breakers.clear()


@dataclass(frozen=True)
class LLMProviderConfig:
    """One candidate provider, and its `breaker_for` identity."""

    base_url: Optional[str] = None
    api_key: Optional[str] = None
    model: Optional[str] = None
    # `None` inherits `LLM_REASONING_EFFORT`; `""` sends no reasoning configuration.
    reasoning_effort: Optional[str] = None
    # Which vendor dialect shapes requests; `None` takes the default.
    vendor: Optional[str] = None
    # The rest of the model list, for a vendor that resolves it in one request. Empty
    # for a vendor IRIS loops over.
    fallback_models: tuple[str, ...] = ()
    # Completion cap for `generate`, `None` for the vendor's own.
    max_tokens: Optional[int] = None
    # OpenRouter providers this config may reach, or empty for any.
    provider_only: tuple[str, ...] = ()
    # Admission lane charged when no workload names one.
    lane: str = "chat"
    # Ask the vendor to retain nothing; OpenRouter only.
    zero_retention: bool = False

    @property
    def key(self) -> str:
        return f"{self.base_url or ''}::{self.model or ''}"


def _build_retrying(config: LLMProviderConfig) -> LLMProvider:
    """The adapter `config` describes, retried but not yet circuit-broken."""
    from apps.ai.admission.limits import enforcing, output_cap
    from apps.ai.providers.dialects import dialect_for
    from apps.ai.providers.openai_compatible import OpenAICompatibleAdapter

    # Admission sits inside the retry, so every retry and fallback model is admitted as
    # its own attempt, and no request may exceed the admitted completion cap.
    admitted = enforcing()
    max_tokens = config.max_tokens
    if admitted:
        cap = output_cap()
        max_tokens = cap if not max_tokens or cap is None else min(max_tokens, cap)
    adapter = OpenAICompatibleAdapter(
        base_url=config.base_url or None,
        api_key=config.api_key or None,
        model=config.model or None,
        reasoning_effort=config.reasoning_effort,
        dialect=dialect_for(config.vendor, config.provider_only, config.zero_retention),
        fallback_models=config.fallback_models,
        max_tokens=max_tokens,
        bounded_attempts=admitted,
    )
    if admitted:
        from apps.ai.admission.llm import AdmittedLLMProvider

        return RetryingLLMProvider(AdmittedLLMProvider(adapter, lane=config.lane))
    return RetryingLLMProvider(adapter)


def build_task_llm(
    configs: Sequence[LLMProviderConfig], breaker_key: str
) -> LLMProvider:
    """Each config retried, combined into a fallback list when there is more than one,
    under one circuit breaker keyed by `breaker_key`.

    Keyed on the task, not a model, so two tasks on one model do not share a breaker,
    and only exhausting the whole list counts against it.
    """
    if not configs:
        raise ValueError("build_task_llm needs at least one provider config")

    candidates = [_build_retrying(config) for config in configs]
    combined = candidates[0] if len(candidates) == 1 else FallbackLLMProvider(candidates)
    return CircuitBreakingLLMProvider(combined, breaker=breaker_for(breaker_key))


def _configured_providers() -> list[LLMProviderConfig]:
    """The single provider the flat `LLM_*` settings describe."""
    from django.conf import settings

    return [
        LLMProviderConfig(
            base_url=getattr(settings, "LLM_BASE_URL", None),
            api_key=getattr(settings, "LLM_API_KEY", None),
            model=getattr(settings, "LLM_MODEL", None),
        )
    ]


def any_provider_reachable() -> bool:
    """Whether the `answer` task's breaker is not open. Calls no vendor.

    Check the task's breaker key, not `LLMProviderConfig.key`: production never trips
    a `base_url::model` breaker, so that would report True forever.
    """
    from apps.ai.inference.tasks import InferenceTask
    from apps.ai.resilience.circuit import CircuitState

    return breaker_for(InferenceTask.ANSWER.breaker_key).state is not CircuitState.OPEN
