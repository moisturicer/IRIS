"""Voyage as the embedding and reranking provider (ADR-015).

No retries, breaking, rate limiting or caching: those compose around the ports.
Nothing here decides whether content may be sent; the caller applies the
disclosure gate first.
"""

from __future__ import annotations

from typing import Any, Callable, Optional, Sequence

import httpx
from django.conf import settings

from .batching import batch_documents_by_token_budget, estimate_tokens
from .errors import ClassifiedError, ErrorKind, classify_status_code
from .ports import EmbeddingProvider, RerankedCandidate, Reranker
from .deadline import bounded

_BASE_URL = "https://api.voyageai.com/v1"

# ADR-015: 32,000 input tokens per request without auto-chunking, which is not
# requested because it would re-split passages whose regions are persisted. Held
# ~3% below, since the exact count excludes whatever wrapping Voyage adds and going
# over is a 400.
_VENDOR_TOKEN_CAP = 32_000
_EMBED_TOKEN_BUDGET = 31_000

# `voyage-context-4` is served from the contextualized endpoint. The flat
# `/embeddings` one would discard the sibling-chunk context (ADR-015).
_CONTEXTUALIZED_PATH = "/contextualizedembeddings"

# Voyage's asymmetric input types (ADR-015 rule 3).
_DOCUMENT = "document"
_QUERY = "query"

Transport = Callable[[str, dict[str, Any]], dict[str, Any]]


class VoyageError(RuntimeError):
    """A Voyage call failed; `kind` says why."""

    def __init__(self, message: str, kind: ErrorKind = ErrorKind.UNKNOWN) -> None:
        super().__init__(message)
        self.kind = kind


def _api_key() -> str:
    key = getattr(settings, "VOYAGE_API_KEY", "")
    if not key:
        raise VoyageError(
            "VOYAGE_API_KEY is not set. Per CLAUDE.md's environment rule the "
            "application must fail on a missing required secret rather than "
            "defaulting silently -- there is no unauthenticated Voyage mode "
            "and no local model to fall back to (ADR-008, ADR-015).",
            kind=ErrorKind.AUTH,
        )
    return key


def _classify_transport_error(exc: httpx.HTTPError) -> ClassifiedError:
    """Classify a failure that never got a response."""
    if isinstance(exc, httpx.TimeoutException):
        return ClassifiedError(ErrorKind.TIMEOUT, exc)
    return ClassifiedError(ErrorKind.NETWORK, exc)


def _classify_response(response: httpx.Response) -> ErrorKind:
    """Classify an error status by the code alone: Voyage's error body is undocumented
    and guessing at it risks mis-typing a failure.
    """
    return classify_status_code(response.status_code, None, response.text)


def _post(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    timeout = bounded(getattr(settings, "VOYAGE_TIMEOUT_SECONDS", 60))
    if timeout <= 0:
        # A spent application deadline is not a failure of the vendor.
        from .openai_compatible import DeadlineExceeded

        raise DeadlineExceeded("the research run's deadline has passed")
    key = _api_key()
    # One admitted attempt per request. Imported here because the ledger needs the app
    # registry and tests import this module without one.
    import json

    from apps.ai.admission.ledger import Request, account_for, provider_attempt
    from apps.ai.admission.ledger import estimate_tokens as upper_bound_tokens
    from apps.ai.admission.scope import mark_sent, report_usage

    rerank = path == "/rerank"
    with provider_attempt(lambda: Request(
        operation="rerank" if rerank else "embed",
        default_lane="reranking" if rerank else "embedding",
        account=account_for(key),
        models=(str(payload.get("model", "")),),
        input_tokens=upper_bound_tokens(json.dumps(payload, ensure_ascii=False)),
        output_tokens=0,
        timeout_seconds=timeout,
    )):
        try:
            mark_sent(model=str(payload.get("model", "")))
            response = httpx.post(
                f"{_BASE_URL}{path}",
                json=payload,
                headers={"Authorization": f"Bearer {key}"},
                timeout=timeout,
            )
        except VoyageError:
            raise
        except httpx.HTTPError as exc:
            classified = _classify_transport_error(exc)
            raise VoyageError(
                f"Voyage request to {path} failed: {exc}", kind=classified.kind
            ) from exc
        if response.status_code >= 400:
            raise VoyageError(
                f"Voyage returned {response.status_code} at {path}: {response.text[:300]}",
                kind=_classify_response(response),
            )
        body = response.json()
        usage = body.get("usage") if isinstance(body, dict) else None
        if isinstance(usage, dict) and isinstance(usage.get("total_tokens"), int):
            report_usage(input_tokens=usage["total_tokens"], output_tokens=0)
        return body


class VoyageEmbeddingProvider(EmbeddingProvider):
    """`voyage-context-4`, 1024 dimensions (ADR-015). `transport` is injectable for tests."""

    def __init__(
        self,
        model: Optional[str] = None,
        dimensions: Optional[int] = None,
        transport: Optional[Transport] = None,
    ) -> None:
        self._model = model or getattr(settings, "VOYAGE_EMBED_MODEL", "voyage-context-4")
        # Not a setting: what Voyage is asked to emit and what the vector columns hold must
        # be one number. Explicit `dimensions` is for tests.
        from apps.ai.models import VECTOR_COLUMN_DIMENSIONS

        self._dimensions = dimensions or VECTOR_COLUMN_DIMENSIONS
        self._post = transport or _post

    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def model_id(self) -> str:
        return self._model

    def _embed_grouped(
        self, documents: Sequence[Sequence[str]], input_type: str
    ) -> list[list[list[float]]]:
        """The one request shape for every embedding call. `inputs` is a list of documents,
        each a list of its chunks.
        """
        grouped = [list(document) for document in documents]
        vectors: list[list[list[float]]] = []
        for batch in batch_documents_by_token_budget(
            grouped, _EMBED_TOKEN_BUDGET, estimate_tokens
        ):
            payload = {
                "model": self._model,
                "inputs": batch,
                "input_type": input_type,
                "output_dimension": self._dimensions,
            }
            body = self._post(_CONTEXTUALIZED_PATH, payload)
            data = body.get("data") or []
            if len(data) != len(batch):
                raise VoyageError(
                    f"Voyage returned {len(data)} document groups for "
                    f"{len(batch)} inputs. Groups are matched to documents "
                    "positionally, so a short response would attach one "
                    "document's vectors to another."
                )
            for group, document in zip(data, batch):
                items = group.get("data") or []
                if len(items) != len(document):
                    raise VoyageError(
                        f"Voyage returned {len(items)} vectors for a document "
                        f"of {len(document)} chunks. Vectors are matched to "
                        "chunks positionally, so a short response would attach "
                        "the wrong vector to the wrong chunk."
                    )
                vectors.append([item["embedding"] for item in items])
        return vectors

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []          # no empty request to a metered API
        # Each text is its own one-chunk document: bundling unrelated records would
        # contextualize them against each other.
        grouped = self._embed_grouped([[text] for text in texts], _DOCUMENT)
        return [vectors[0] for vectors in grouped]

    def embed_document_chunks(
        self, documents: Sequence[Sequence[str]]
    ) -> list[list[list[float]]]:
        non_empty = [list(document) for document in documents]
        if not non_empty or not any(non_empty):
            return [[] for _ in non_empty]
        if not all(non_empty):
            raise VoyageError(
                "A document with no chunks was passed to embed_document_chunks. "
                "The endpoint would return no group for it, and the result "
                "would silently shift every later document's vectors by one."
            )
        return self._embed_grouped(non_empty, _DOCUMENT)

    def embed_query(self, text: str) -> list[float]:
        return self._embed_grouped([[text]], _QUERY)[0][0]


class VoyageReranker(Reranker):
    """`rerank-3` by default (ADR-015). Reads text, never a vector."""

    def __init__(
        self, model: Optional[str] = None, transport: Optional[Transport] = None
    ) -> None:
        self._model = model or getattr(settings, "VOYAGE_RERANK_MODEL", "rerank-3")
        self._post = transport or _post
        #: Tokens Voyage billed for the last rerank, as it reported them.
        self.last_usage: Optional[int] = None

    def rerank(
        self, query: str, candidates: Sequence[str]
    ) -> list[RerankedCandidate]:
        if not candidates:
            return []
        body = self._post(
            "/rerank",
            {"model": self._model, "query": query, "documents": list(candidates)},
        )
        self.last_usage = (body.get("usage") or {}).get("total_tokens")
        results = body.get("data") or []
        if len(results) != len(candidates):
            raise VoyageError(
                f"Voyage reranked {len(results)} of {len(candidates)} candidates. "
                "The port promises every candidate back; dropping one silently "
                "removes a passage the caller may have needed."
            )
        ranked = [
            RerankedCandidate(
                index=item["index"],
                text=candidates[item["index"]],
                score=float(item["relevance_score"]),
            )
            for item in results
        ]
        return sorted(ranked, key=lambda c: (-c.score, c.index))
