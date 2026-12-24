"""The tool-calling port (ADR-035), separate so the call carrying retrieved text
keeps the narrow `LLMProvider`.

Abstract with no default body: every decorator implements the port methods, so a
default would be bypassed and the feature silently never run.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence, Union


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    parameters: dict[str, Any] = field(
        default_factory=lambda: {"type": "object", "properties": {}}
    )


@dataclass(frozen=True)
class ToolCall:
    """One call the model made, `arguments` unparsed."""

    name: str
    arguments: str = ""
    # The vendor's call id, which a tool result answers.
    id: str = ""


@dataclass(frozen=True)
class ContinuationArtifact:
    """An opaque vendor artifact to send back unchanged; never read or logged."""

    field: str
    payload: Any = field(repr=False, default=None)


@dataclass(frozen=True)
class ToolCompletion:
    """What a tool-offering call returned; `text` and `reasoning` stay separate."""

    text: str = ""
    reasoning: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    #: Vendor-reported token counts, or `None` when the vendor said nothing.
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    # A private candidate for validation, never shown as received.
    provider_summary: str = ""
    #: Opaque artifacts the vendor requires back on the next request.
    continuation: tuple[ContinuationArtifact, ...] = ()


@dataclass(frozen=True)
class SystemMessage:
    content: str


@dataclass(frozen=True)
class UserMessage:
    content: str


@dataclass(frozen=True)
class AssistantMessage:
    """An earlier model turn, fed back. Reasoning is never sent back."""

    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    continuation: tuple[ContinuationArtifact, ...] = ()

    @classmethod
    def from_completion(cls, completion: ToolCompletion) -> "AssistantMessage":
        return cls(text=completion.text, tool_calls=completion.tool_calls,
                   continuation=completion.continuation)


@dataclass(frozen=True)
class ToolResultMessage:
    tool_call_id: str
    content: str


Message = Union[SystemMessage, UserMessage, AssistantMessage, ToolResultMessage]


class ToolCallingLLM(ABC):
    """A provider that can be offered tools and report what it called."""

    @abstractmethod
    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        """Answer `user` under `system`, with `tools` on offer.

        `timeout_seconds` bounds the call so a fallback is reachable. An empty or
        malformed completion is returned, not raised.
        """

    @abstractmethod
    def converse_with_tools(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        """Continue `messages` with `tools` on offer. The caller executes calls and appends
        results.
        """
