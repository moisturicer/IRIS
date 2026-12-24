"""One dialect per vendor, behind the one OpenAI-compatible adapter (ADR-036).

A dialect shapes the request and reads the response: extra fields, where
reasoning arrives, which citation markers to normalise. Transport stays in the
adapter. Parameterised, not subclassed, so transport bugs cannot diverge.
`GroqDialect` is the default.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Any

from apps.ai.answer_text import in_prose
from apps.ai.citation_markers import MARKER, numbers_in
from apps.ai.providers.ports import NO_CAPABILITIES, LLMCapabilities
from apps.ai.providers.tool_calling import ContinuationArtifact


class VendorDialect(ABC):
    """How one vendor's requests are shaped and its responses read."""

    # Matches `Vendor`'s value in `apps/ai/inference/profiles.py`; a string because
    # importing the enum would close an import cycle.
    name: str = ""

    # Whether the vendor tries a model list itself, instead of IRIS looping one request per model.
    resolves_fallback: bool = False

    # What this vendor can return beyond text.
    capabilities: LLMCapabilities = NO_CAPABILITIES

    @abstractmethod
    def request_extras(
        self, reasoning_effort: str, models: tuple[str, ...] = ()
    ) -> dict[str, Any]:
        """Extra keyword arguments for `chat.completions.create`.

        `models` is a Profile's full ordered model list, used only by a dialect that sets
        `resolves_fallback`.
        """

    def read_text(self, delta: Any) -> str:
        """The answer text on one streamed delta."""
        return getattr(delta, "content", None) or ""

    def read_reasoning(self, delta: Any) -> str:
        """The reasoning text on one streamed delta. Never concatenated with `read_text`."""
        return (
            getattr(delta, "reasoning", None)
            or getattr(delta, "reasoning_content", None)
            or ""
        )

    def read_provider_summary(self, message: Any) -> str:
        """The vendor's own reasoning summary, or "" (private candidate only)."""
        return ""

    def read_continuation(self, message: Any) -> tuple[ContinuationArtifact, ...]:
        """Opaque artifacts to echo back; none for a vendor that declares none."""
        return ()

    def normalize_citation_markers(self, text: str) -> str:
        """Rewrite this vendor's marker variants to `[n]`.

        Nothing by default: rewriting text for an unobserved habit is a guess.
        """
        return text


# Variants seen from `openai/gpt-oss-120b`: `【1】`, `［1］`, and a file/line suffix
# such as `【1†L1-L5】`. The grammar is in `apps/ai/citation_markers.py`, shared with
# the parser.


def _canonical(match: re.Match) -> str:
    return "".join(f"[{n}]" for n in numbers_in(match))


class GroqDialect(VendorDialect):
    """Groq: `openai/gpt-oss-120b` and the reasoning extension it answers to."""

    name = "groq"

    def request_extras(
        self, reasoning_effort: str, models: tuple[str, ...] = ()
    ) -> dict[str, Any]:
        """`reasoning_effort` and `include_reasoning`, or nothing when no effort is set.

        A Groq extension the SDK does not type, hence `extra_body`. `include_reasoning`
        keeps thinking on `delta.reasoning`, out of `delta.content`.
        """
        if not reasoning_effort:
            return {}
        return {
            "extra_body": {
                "reasoning_effort": reasoning_effort,
                "include_reasoning": True,
            }
        }

    def normalize_citation_markers(self, text: str) -> str:
        return in_prose(text, lambda prose: MARKER.sub(_canonical, prose))


GROQ = GroqDialect()


class OpenRouterDialect(VendorDialect):
    """OpenRouter: many models behind one account. No marker normalisation: none observed."""

    name = "openrouter"

    def __init__(self, provider_only: tuple[str, ...] = (), zero_retention: bool = False) -> None:
        # An allow-list of OpenRouter providers, so an unvetted one is never used (IR-489).
        self.provider_only = tuple(provider_only)
        self.zero_retention = zero_retention

    resolves_fallback = True

    capabilities = LLMCapabilities(display_summary=True, continuation_artifacts=True)

    def read_provider_summary(self, message: Any) -> str:
        """Only `reasoning.summary` entries; raw text and encrypted blocks stay out."""
        details = getattr(message, "reasoning_details", None) or []
        parts = [d.get("summary") for d in details
                 if isinstance(d, dict) and d.get("type") == "reasoning.summary"]
        return " ".join(p.strip() for p in parts if isinstance(p, str) and p.strip())

    def read_continuation(self, message: Any) -> tuple[ContinuationArtifact, ...]:
        details = getattr(message, "reasoning_details", None)
        return (ContinuationArtifact("reasoning_details", details),) if details else ()

    def request_extras(
        self, reasoning_effort: str, models: tuple[str, ...] = ()
    ) -> dict[str, Any]:
        """The data policy on every request, reasoning in OpenRouter's shape, and the
        fallback field when a Profile has one.

        `"deny"` excludes providers that would train on what they are sent. An unset
        effort must send `exclude`: a model here may reason unprompted.
        """
        # No `zdr`: retention is acceptable when nothing trains on it (IR-485 #2).
        provider: dict[str, Any] = {"data_collection": "deny"}
        if self.provider_only:
            provider["only"] = list(self.provider_only)
        if self.zero_retention:
            provider["zdr"] = True
        extra_body: dict[str, Any] = {
            "provider": provider,
            "reasoning": (
                {"effort": reasoning_effort} if reasoning_effort else {"exclude": True}
            ),
        }
        if models:
            # `models` is the full ordered list; OpenRouter resolves fallback in one request.
            extra_body["models"] = list(models)
        return {"extra_body": extra_body}


OPENROUTER = OpenRouterDialect()

DEFAULT_DIALECT: VendorDialect = GROQ

_DIALECTS: dict[str, VendorDialect] = {GROQ.name: GROQ, OPENROUTER.name: OPENROUTER}


def dialect_for(
    vendor: str | None, provider_only: tuple[str, ...] = (), zero_retention: bool = False
) -> VendorDialect:
    """The dialect for `vendor`, or the default.

    Non-raising, because a self-hosted vLLM or Ollama base URL has no dialect.
    """
    dialect = (
        _DIALECTS.get(str(vendor).strip().lower(), DEFAULT_DIALECT)
        if vendor
        else DEFAULT_DIALECT
    )
    if not provider_only and not zero_retention:
        return dialect
    if dialect is not OPENROUTER:
        # A pin or a retention promise that does nothing would read as protection.
        raise ValueError(
            f"a provider pin or zero retention needs OpenRouter's provider routing; "
            f"{vendor!r} has none (IR-489, IR-852)."
        )
    return OpenRouterDialect(provider_only=provider_only, zero_retention=zero_retention)
