"""One adapter for every vendor that speaks the OpenAI chat format (ADR-036).

Keyed on the protocol, not the vendor; differences live in `dialects.py`. An
absent key raises rather than degrading to a mock or a local model. No retries or
breaking here: those compose around the port in `apps/ai/resilience/`.
"""

from __future__ import annotations

from typing import Any, Iterator, Optional, Sequence

from django.conf import settings

from apps.ai.admission.scope import mark_sent, report_usage

from .deadline import bounded, time_left
from .dialects import DEFAULT_DIALECT, VendorDialect
from .errors import ClassifiedError, ErrorKind, classify_message, classify_status_code
from .ports import StreamDelta
from .vision import ImageDescribingLLM, data_url
from .tool_calling import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolCall,
    ToolCallingLLM,
    ToolCompletion,
    ToolDefinition,
    ToolResultMessage,
    UserMessage,
)


class LLMUnavailable(RuntimeError):
    """The model could not answer.

    One exception for every vendor failure, so callers never learn a vendor's
    hierarchy. `kind` says why.
    """

    def __init__(self, message: str, kind: ErrorKind = ErrorKind.UNKNOWN) -> None:
        super().__init__(message)
        self.kind = kind


class DeadlineExceeded(LLMUnavailable):
    """The run's own deadline passed, before or during a call.

    Kind `timeout`, but not the vendor's fault: retry, fallback and the breaker leave
    it alone.
    """

    counts_against_circuit = False

    def __init__(self, message: str) -> None:
        super().__init__(message, kind=ErrorKind.TIMEOUT)


def is_configured() -> bool:
    """Whether this adapter has what it needs to reach a vendor; which setting that is,
    only the adapter knows.
    """
    return bool(getattr(settings, "LLM_API_KEY", ""))


def _classify(exc: Exception) -> ClassifiedError:
    """Classify a raw client failure, from the SDK's exception hierarchy first and the
    message only as a fallback.
    """
    import openai

    if isinstance(exc, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return ClassifiedError(ErrorKind.AUTH, exc)
    if isinstance(exc, openai.RateLimitError):
        return ClassifiedError(ErrorKind.RATE_LIMIT, exc)
    if isinstance(exc, openai.APITimeoutError):
        return ClassifiedError(ErrorKind.TIMEOUT, exc)
    if isinstance(exc, openai.APIConnectionError):
        return ClassifiedError(ErrorKind.NETWORK, exc)
    if isinstance(exc, openai.APIStatusError):
        kind = classify_status_code(
            exc.status_code, getattr(exc, "code", None), str(exc)
        )
        return ClassifiedError(kind, exc)
    return ClassifiedError(classify_message(str(exc)), exc)


def _wire(message: Message) -> dict[str, Any]:
    """One message in the OpenAI chat format."""
    if isinstance(message, SystemMessage):
        return {"role": "system", "content": message.content}
    if isinstance(message, UserMessage):
        return {"role": "user", "content": message.content}
    if isinstance(message, ToolResultMessage):
        return {
            "role": "tool",
            "tool_call_id": message.tool_call_id,
            "content": message.content,
        }
    if isinstance(message, AssistantMessage):
        wire: dict[str, Any] = {"role": "assistant", "content": message.text or None}
        for artifact in message.continuation:
            wire[artifact.field] = artifact.payload
        if message.tool_calls:
            wire["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {"name": call.name, "arguments": call.arguments},
                }
                for call in message.tool_calls
            ]
        return wire
    raise TypeError(f"not a message: {type(message).__name__}")


def _report(response) -> None:
    """Report usage to admission; without it the attempt stays charged at its reservation."""
    usage = getattr(response, "usage", None)
    prompt = getattr(usage, "prompt_tokens", None)
    completion = getattr(usage, "completion_tokens", None)
    report_usage(
        input_tokens=prompt if isinstance(prompt, int) else None,
        output_tokens=completion if isinstance(completion, int) else None,
        model=getattr(response, "model", None) if isinstance(getattr(response, "model", None), str) else None,
    )


def _deadline_passed() -> "DeadlineExceeded":
    return DeadlineExceeded("the run's deadline has passed")


class OpenAICompatibleAdapter(ToolCallingLLM, ImageDescribingLLM):
    """`LLMProvider` and `ToolCallingLLM` over any OpenAI-compatible
    chat-completions endpoint."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        client: Any = None,
        temperature: Optional[float] = None,
        reasoning_effort: Optional[str] = None,
        dialect: Optional[VendorDialect] = None,
        fallback_models: Sequence[str] = (),
        max_tokens: Optional[int] = None,
        timeout_seconds: Optional[float] = None,
        bounded_attempts: bool = False,
    ) -> None:
        self._max_tokens = max_tokens
        # Under admission every attempt must be admitted and bounded, so the SDK's own
        # retries are off and tool calls carry the cap too.
        self._bounded_attempts = bounded_attempts
        self._timeout_seconds = timeout_seconds
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._client = client
        self._temperature = temperature
        self._reasoning_effort = reasoning_effort
        # Set only for a vendor whose dialect resolves a model list itself; otherwise
        # `FallbackLLMProvider` walks it.
        self._fallback_models = tuple(fallback_models)
        self.dialect: VendorDialect = dialect or DEFAULT_DIALECT

    @property
    def model(self) -> str:
        return self._model or getattr(settings, "LLM_MODEL", "")

    @property
    def models(self) -> tuple[str, ...]:
        """The model list to offer a dialect; empty unless there are fallbacks."""
        if not self._fallback_models:
            return ()
        return (self.model, *self._fallback_models)

    @property
    def max_tokens(self) -> Optional[int]:
        """The completion cap every request carries, or ``None``."""
        return self._max_tokens or None

    @property
    def account(self) -> str:
        """A digest naming the vendor account this adapter spends (IR-545)."""
        from apps.ai.admission.ledger import account_for

        return account_for(self._api_key or getattr(settings, "LLM_API_KEY", "") or "")

    def call_timeout(self, explicit: Optional[float] = None) -> float:
        """The timeout the next call will use; see `_call_timeout`."""
        return self._call_timeout(explicit)

    def _cap(self) -> dict[str, int]:
        """The completion cap as this model's request field, or nothing."""
        if not self._max_tokens:
            return {}
        field = "max_completion_tokens" if self.model == "openai/gpt-6-luna" else "max_tokens"
        return {field: self._max_tokens}

    def _resolved_reasoning_effort(self) -> str:
        """The effort to send, or `""` for none. `None` falls back to the flat setting; an
        explicit `""` switches reasoning off.
        """
        if self._reasoning_effort is not None:
            return self._reasoning_effort
        return getattr(settings, "LLM_REASONING_EFFORT", "") or ""

    def _temperature_kwargs(self) -> dict[str, float]:
        # Luna does not list temperature among its chat completion parameters.
        if self.model == "openai/gpt-6-luna":
            return {}
        return {
            "temperature": (
                self._temperature
                if self._temperature is not None
                else getattr(settings, "LLM_TEMPERATURE", 0.1)
            )
        }

    def _call_timeout(self, explicit: Optional[float] = None) -> float:
        """The timeout for one vendor call, capped by the run's deadline; raises without
        calling once it has passed.
        """
        if explicit is None:
            explicit = self._timeout_seconds
        if explicit is None:
            explicit = settings.LLM_TIMEOUT_SECONDS
        seconds = bounded(explicit)
        if seconds <= 0:
            raise _deadline_passed()
        return seconds

    def _resolved_key(self) -> str:
        key = self._api_key or getattr(settings, "LLM_API_KEY", "")
        if not key:
            raise LLMUnavailable(
                "LLM_API_KEY is not set. There is no unauthenticated lane and no "
                "local model to fall back to (ADR-008, ADR-036), so this fails "
                "rather than defaulting silently.",
                kind=ErrorKind.AUTH,
            )
        return key

    def _build_client(self):
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover - dependency is declared
            raise LLMUnavailable(
                "the openai package is not installed; it is the client for every "
                "OpenAI-compatible vendor, not only OpenAI (ADR-036)"
            ) from exc

        extra = {"max_retries": 0} if self._bounded_attempts else {}
        return OpenAI(
            api_key=self._resolved_key(),
            base_url=self._base_url or getattr(settings, "LLM_BASE_URL", None),
            **extra,
        )

    def generate(self, system: str, user: str) -> str:
        return self.dialect.normalize_citation_markers(self._complete([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]))

    def describe_image(self, system: str, user: str, image: bytes, media_type: str) -> str:
        return self._complete([
            {"role": "system", "content": system},
            {"role": "user", "content": [
                {"type": "text", "text": user},
                {"type": "image_url", "image_url": {"url": data_url(image, media_type)}},
            ]},
        ])

    def _complete(self, messages: list) -> str:
        timeout = self._call_timeout()
        # Only the real client needs a key; an injected one is already configured.
        client = self._client or self._build_client()

        extra = self.dialect.request_extras(
            self._resolved_reasoning_effort(), self.models
        )
        extra["timeout"] = timeout
        extra.update(self._cap())

        try:
            mark_sent(model=self.model)
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                **self._temperature_kwargs(),
                **extra,
            )
        except LLMUnavailable:
            raise
        except Exception as exc:
            classified = _classify(exc)
            raise LLMUnavailable(
                f"{type(exc).__name__}: {exc}", kind=classified.kind
            ) from exc

        _report(response)
        choices = getattr(response, "choices", None) or []
        if not choices:
            raise LLMUnavailable("the model returned no choices")

        content = getattr(choices[0].message, "content", None)
        if not content or not content.strip():
            # An empty string would render as an empty answer with no sign of failure.
            raise LLMUnavailable("the model returned an empty message")
        return content

    def stream(self, system: str, user: str) -> Iterator[StreamDelta]:
        """Streaming for a model behind this account.

        The timeout bounds each read; the run's deadline is also checked between chunks,
        so a trickling stream still stops in time.
        """
        timeout = self._call_timeout()
        client = self._client or self._build_client()

        extra = self.dialect.request_extras(
            self._resolved_reasoning_effort(), self.models
        )
        extra["timeout"] = timeout
        extra.update(self._cap())

        if self._bounded_attempts:
            # Without this a stream reports no usage and every streamed answer is charged its
            # worst case.
            extra["stream_options"] = {"include_usage": True}
        try:
            mark_sent(model=self.model)
            chunks = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                **self._temperature_kwargs(),
                stream=True,
                **extra,
            )
        except LLMUnavailable:
            raise
        except Exception as exc:
            classified = _classify(exc)
            raise LLMUnavailable(
                f"{type(exc).__name__}: {exc}", kind=classified.kind
            ) from exc

        received_any = False
        try:
            for chunk in chunks:
                left = time_left()
                if left is not None and left <= 0:
                    raise _deadline_passed()
                # Vendors that report a stream's usage put it on a chunk.
                _report(chunk)
                choices = getattr(chunk, "choices", None) or []
                if not choices:
                    continue
                delta = choices[0].delta
                text = self.dialect.read_text(delta)
                reasoning = self.dialect.read_reasoning(delta)
                if not text and not reasoning:
                    continue
                received_any = True
                yield StreamDelta(text=text, reasoning=reasoning)
        except LLMUnavailable:
            raise
        except Exception as exc:
            classified = _classify(exc)
            raise LLMUnavailable(
                f"{type(exc).__name__}: {exc}", kind=classified.kind
            ) from exc

        if not received_any:
            raise LLMUnavailable("the model returned no choices")

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        """One buffered call with `tools` on offer (ADR-035)."""
        return self.converse_with_tools(
            [SystemMessage(system), UserMessage(user)],
            tools,
            timeout_seconds=timeout_seconds,
        )

    def converse_with_tools(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        """One buffered call continuing `messages`, with `tools` on offer.

        Nothing is normalised or refused for being empty: that is the caller's to
        classify. Only a transport failure raises.
        """
        timeout = self._call_timeout(timeout_seconds)
        client = self._client or self._build_client()

        extra = self.dialect.request_extras(
            self._resolved_reasoning_effort(), self.models
        )
        extra["timeout"] = timeout
        if self._bounded_attempts:
            extra.update(self._cap())

        try:
            mark_sent(model=self.model)
            response = client.chat.completions.create(
                model=self.model,
                messages=[_wire(message) for message in messages],
                **self._temperature_kwargs(),
                tools=[
                    {
                        "type": "function",
                        "function": {
                            "name": tool.name,
                            "description": tool.description,
                            "parameters": tool.parameters,
                        },
                    }
                    for tool in tools
                ],
                tool_choice="auto",
                **extra,
            )
        except LLMUnavailable:
            raise
        except Exception as exc:
            classified = _classify(exc)
            raise LLMUnavailable(
                f"{type(exc).__name__}: {exc}", kind=classified.kind
            ) from exc

        choices = getattr(response, "choices", None) or []
        if not choices:
            raise LLMUnavailable("the model returned no choices")

        message = choices[0].message
        _report(response)
        usage = getattr(response, "usage", None)
        return ToolCompletion(
            text=getattr(message, "content", None) or "",
            reasoning=self.dialect.read_reasoning(message),
            provider_summary=self.dialect.read_provider_summary(message),
            continuation=self.dialect.read_continuation(message),
            tool_calls=tuple(
                ToolCall(
                    name=getattr(getattr(call, "function", None), "name", "") or "",
                    arguments=getattr(getattr(call, "function", None), "arguments", "")
                    or "",
                    id=getattr(call, "id", "") or f"call_{position}",
                )
                for position, call in enumerate(
                    getattr(message, "tool_calls", None) or []
                )
            ),
            input_tokens=getattr(usage, "prompt_tokens", None),
            output_tokens=getattr(usage, "completion_tokens", None),
        )
