"""Admission around one chat-model adapter (ADR-041).

Inside the retry and fallback decorators, so every physical attempt is admitted.
A refusal raises `AdmissionDenied`, which they neither retry nor fail over on.
"""

from __future__ import annotations

import json
import time
from typing import Callable, Iterator, Optional, Sequence

from apps.ai.providers.dialects import DEFAULT_DIALECT, VendorDialect
from apps.ai.providers.ports import LLMProvider, StreamDelta
from apps.ai.providers.tool_calling import (
    Message,
    ToolCallingLLM,
    ToolCompletion,
    ToolDefinition,
)

from apps.ai.providers.vision import ImageDescribingLLM, data_url

from . import scope
from .ledger import Request, admit, estimate_tokens, provider_attempt
from .limits import enforcing

DEFAULT_LANE = "chat"


def _message_text(message: Message) -> str:
    return json.dumps(getattr(message, "__dict__", str(message)), default=str, ensure_ascii=False)


class AdmittedLLMProvider(LLMProvider, ToolCallingLLM, ImageDescribingLLM):
    def __init__(
        self,
        adapter,
        *,
        lane: str = DEFAULT_LANE,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._adapter = adapter
        self._lane = lane
        self._clock = clock

    @property
    def model(self) -> str:
        return getattr(self._adapter, "model", "unknown")

    @property
    def dialect(self) -> VendorDialect:
        return getattr(self._adapter, "dialect", DEFAULT_DIALECT)

    def _request(self, texts: Sequence[str], timeout: Optional[float] = None) -> Request:
        adapter = self._adapter
        return Request(
            operation="llm",
            default_lane=self._lane,
            account=adapter.account,
            models=tuple(adapter.models) or (adapter.model,),
            input_tokens=estimate_tokens(*texts),
            output_tokens=adapter.max_tokens,
            # Raises `DeadlineExceeded` before anything is reserved once the
            # run's deadline has passed.
            timeout_seconds=adapter.call_timeout(timeout),
        )

    def generate(self, system: str, user: str) -> str:
        with provider_attempt(lambda: self._request((system, user))):
            return self._adapter.generate(system, user)

    def describe_image(self, system: str, user: str, image: bytes, media_type: str) -> str:
        # The image is reserved at its encoded size: an upper bound on its tokens.
        with provider_attempt(lambda: self._request((system, user, data_url(image, media_type)))):
            return self._adapter.describe_image(system, user, image, media_type)

    def stream(self, system: str, user: str) -> Iterator[StreamDelta]:
        if not enforcing():
            yield from self._adapter.stream(system, user)
            return
        ticket = admit(self._request((system, user)))
        usage = scope.AttemptUsage()
        # Entered around each pull, not across the yields: the next may run on another
        # thread.
        deltas = scope.stepwise(
            self._adapter.stream(system, user), lambda: scope.attempt_usage(usage)
        )
        try:
            # The lease is the read timeout plus grace; renewing after half the grace keeps a
            # whole read timeout ahead of every delta.
            every = ticket.grace_seconds / 2
            renewed = self._clock()
            for delta in deltas:
                if self._clock() - renewed >= every:
                    ticket.renew()
                    renewed = self._clock()
                yield delta
        finally:
            # Close the vendor stream before its slot is returned; one closed early settles at
            # what was reported.
            deltas.close()
            ticket.settle(usage)

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        schema = json.dumps([tool.__dict__ for tool in tools], default=str, ensure_ascii=False)
        with provider_attempt(lambda: self._request((system, user, schema), timeout_seconds)):
            return self._adapter.complete_with_tools(
                system, user, tools, timeout_seconds=timeout_seconds
            )

    def converse_with_tools(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        texts = [_message_text(message) for message in messages]
        texts.append(json.dumps([tool.__dict__ for tool in tools], default=str, ensure_ascii=False))
        with provider_attempt(lambda: self._request(texts, timeout_seconds)):
            return self._adapter.converse_with_tools(
                messages, tools, timeout_seconds=timeout_seconds
            )
