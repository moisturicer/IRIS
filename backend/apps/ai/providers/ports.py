"""The vendor ports for the query lane, synchronous because Django owns retrieval
(ADR-014).

Deliberately narrow: batching, retries, rate limits and keys are not part of the
contract.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterator, Sequence


class EmbeddingProvider(ABC):
    """Text in, vectors out.

    `embed_documents` and `embed_query` are separate methods because the models are
    asymmetric (ADR-015): identical text embeds differently.
    """

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Vector width, to check against the active `EmbeddingSpace`."""

    @property
    def model_id(self) -> "str | None":
        """The model this provider asks for, or None. A build into a pending space refuses a
        provider that cannot name it.
        """
        return None

    @abstractmethod
    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed standalone corpus texts, one vector each, in order. For chunks use
        `embed_document_chunks`.
        """

    @abstractmethod
    def embed_document_chunks(
        self, documents: Sequence[Sequence[str]]
    ) -> list[list[list[float]]]:
        """Embed chunks grouped by document; the result mirrors the shape.

        The grouping is the contract: `voyage-context-4` embeds a chunk with its siblings
        in view, and nothing downstream can detect a flattened, context-free vector.
        """

    @abstractmethod
    def embed_query(self, text: str) -> list[float]:
        """Embed a question."""


@dataclass(frozen=True)
class RerankedCandidate:
    """One candidate after reranking; `index` is its position in the input."""

    index: int
    text: str
    score: float


class Reranker(ABC):
    """Reorder candidates by how well they answer the question. Reads text only, so
    turning one on needs no re-indexing.
    """

    # Whether reranking sends candidate text outside the deployment, which decides
    # whether the disclosure gate applies.
    transmits_externally: bool = True

    @abstractmethod
    def rerank(
        self, query: str, candidates: Sequence[str]
    ) -> list[RerankedCandidate]:
        """Return every candidate in descending score order, none dropped, duplicated or
        rewritten. Trimming is the caller's decision.
        """


@dataclass(frozen=True)
class LLMCapabilities:
    """Vendor abilities beyond text: a reasoning summary, and artifacts to echo back."""

    display_summary: bool = False
    continuation_artifacts: bool = False


NO_CAPABILITIES = LLMCapabilities()


def capabilities_of(provider: object) -> LLMCapabilities:
    """A provider's capabilities, read from `dialect`, which every decorator forwards."""
    return getattr(getattr(provider, "dialect", None), "capabilities", NO_CAPABILITIES)


@dataclass(frozen=True)
class StreamDelta:
    """One increment of a streamed answer; `text` and `reasoning` are independent."""

    text: str = ""
    reasoning: str = ""


class LLMProvider(ABC):
    """Text in, text out, whole or streamed.

    The caller assembles the prompt; this port only transports it.
    """

    @abstractmethod
    def generate(self, system: str, user: str) -> str:
        """Answer `user` under `system`.

        Kept separate so an injection in an uploaded document does not outrank the
        system prompt.
        """

    def stream(self, system: str, user: str) -> Iterator[StreamDelta]:
        """Answer as `StreamDelta` chunks. By default the whole `generate` answer arrives as
        one delta; a provider that can stream overrides this.
        """
        yield StreamDelta(text=self.generate(system, user))
