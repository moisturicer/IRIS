"""Deterministic stand-ins for the vendor ports: real implementations, not mocks.

No network, so the retrieval security tests run without a paid key.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Callable, Iterator, Optional, Sequence, Union

from .ports import EmbeddingProvider, LLMProvider, RerankedCandidate, Reranker, StreamDelta
from .tool_calling import (
    Message,
    SystemMessage,
    ToolCall,
    ToolCallingLLM,
    ToolCompletion,
    ToolDefinition,
    UserMessage,
)


# The dimension carrying the document/query marker: enough to keep the two
# embeddings different (ADR-015 rule 3) without destroying similarity.
_MARKER_DIMENSION = 0
_MARKER_WEIGHT = 0.05


def _feature_vector(text: str, dimensions: int, marker: float, salt: str = "") -> list[float]:
    """A hashed bag-of-words vector: deterministic across processes, and texts sharing
    words land close together.
    """
    values = [0.0] * dimensions
    for token in text.lower().split():
        digest = hashlib.sha256((salt + token).encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % dimensions
        # Sign from a second byte, so unrelated tokens can cancel.
        values[index] += 1.0 if digest[4] % 2 else -1.0

    values[_MARKER_DIMENSION] += marker

    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


class DeterministicEmbeddingProvider(EmbeddingProvider):
    """Embeds by hashing. Documents and queries carry opposite markers, so embedding a
    query as a document shows, as it would with Voyage.
    """

    def __init__(self, dimensions: int = 1024, model_id: Optional[str] = None) -> None:
        self._dimensions = dimensions
        self._model_id = model_id

    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def model_id(self) -> Optional[str]:
        return self._model_id

    @property
    def _salt(self) -> str:
        # A named identity lands in its own region, so two can be told apart in a test.
        return f"{self._model_id}:" if self._model_id else ""

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [
            _feature_vector(t, self._dimensions, _MARKER_WEIGHT, self._salt) for t in texts
        ]

    def embed_document_chunks(
        self, documents: Sequence[Sequence[str]]
    ) -> list[list[list[float]]]:
        """Contextualized in shape, not in effect: a vector depends on its own chunk only,
        so this cannot test that context changes a vector.
        """
        return [self.embed_documents(document) for document in documents]

    def embed_query(self, text: str) -> list[float]:
        return _feature_vector(text, self._dimensions, -_MARKER_WEIGHT, self._salt)


class ScriptedReranker(Reranker):
    #: A test double makes no outbound call.
    transmits_externally = False

    """Scores by word overlap with the query.

    A fixed, explainable rule rather than a random one: a test can predict
    which candidate should win and assert it, which is what makes the
    with-and-without-reranking comparison in IR-133 meaningful before a vendor
    is wired in.
    """

    def rerank(
        self, query: str, candidates: Sequence[str]
    ) -> list[RerankedCandidate]:
        wanted = set(query.lower().split())
        scored = [
            RerankedCandidate(
                index=i,
                text=text,
                score=len(wanted & set(text.lower().split())) / (len(wanted) or 1),
            )
            for i, text in enumerate(candidates)
        ]
        # Ties keep input order.
        return sorted(scored, key=lambda c: (-c.score, c.index))


class ScriptedLLM(LLMProvider):
    """Echoes a citation marker back, so the whole answer path runs with no key."""

    def __init__(
        self,
        reply: str = "Based on the sources, yes [1].",
        stream_deltas: Optional[Sequence[StreamDelta]] = None,
    ):
        self._reply = reply
        # None falls through to the port's default `stream()`.
        self._stream_deltas = stream_deltas
        self.calls: list[tuple[str, str]] = []

    def generate(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        return self._reply

    def stream(self, system: str, user: str) -> Iterator[StreamDelta]:
        if self._stream_deltas is None:
            yield from super().stream(system, user)
            return
        self.calls.append((system, user))
        yield from self._stream_deltas


@dataclass(frozen=True)
class ToolRequest:
    """One `complete_with_tools` call as it was sent."""

    system: str
    user: str
    tools: tuple[ToolDefinition, ...]
    timeout_seconds: Optional[float]


@dataclass(frozen=True)
class ConversationRequest:
    """One `converse_with_tools` call as it was actually sent."""

    messages: tuple[Message, ...]
    tools: tuple[ToolDefinition, ...]
    timeout_seconds: Optional[float]


# A scripted step: a completion, an exception, or a function of the request.
ToolScriptStep = Union[ToolCompletion, BaseException]
ToolScript = Union[
    Sequence[ToolScriptStep], Callable[[ToolRequest], ToolScriptStep]
]


class ScriptedToolCallingLLM(ScriptedLLM, ToolCallingLLM):
    """A scripted tool-calling provider. A sequence raises when exhausted rather than
    repeating, which would hide an extra call.
    """

    def __init__(self, script: ToolScript = (), **kwargs) -> None:
        super().__init__(**kwargs)
        self._script = script
        self._position = 0
        self.tool_requests: list[ToolRequest] = []
        self.conversation_requests: list[ConversationRequest] = []

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        request = ToolRequest(system, user, tuple(tools), timeout_seconds)
        self.tool_requests.append(request)
        return self._next(request)

    def converse_with_tools(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolDefinition],
        *,
        timeout_seconds: Optional[float] = None,
    ) -> ToolCompletion:
        """Shares the script; a callable script gets the last user message as `user`."""
        self.conversation_requests.append(
            ConversationRequest(tuple(messages), tuple(tools), timeout_seconds)
        )
        system = next((m.content for m in messages if isinstance(m, SystemMessage)), "")
        user = next(
            (m.content for m in reversed(messages) if isinstance(m, UserMessage)), ""
        )
        return self._next(ToolRequest(system, user, tuple(tools), timeout_seconds))

    def _next(self, request: ToolRequest) -> ToolCompletion:
        if callable(self._script):
            step = self._script(request)
        else:
            if self._position >= len(self._script):
                raise AssertionError(
                    f"ScriptedToolCallingLLM was called {self._position + 1} "
                    f"times but scripted {len(self._script)}"
                )
            step = self._script[self._position]
            self._position += 1
        if isinstance(step, BaseException):
            raise step
        return step

    @staticmethod
    def calling(
        name: str = "search_corpus",
        arguments: str = "",
        call_id: str = "",
        **fields,
    ) -> ToolCompletion:
        return ToolCompletion(
            tool_calls=(ToolCall(name, arguments, call_id),), **fields
        )

    @staticmethod
    def calling_twice(
        name: str = "search_corpus", other: Optional[str] = None
    ) -> ToolCompletion:
        return ToolCompletion(
            tool_calls=(ToolCall(name), ToolCall(other or name))
        )

    @staticmethod
    def answering(text: str = "A direct answer.", **fields) -> ToolCompletion:
        return ToolCompletion(text=text, **fields)

    @staticmethod
    def empty() -> ToolCompletion:
        return ToolCompletion()
