"""One collaborator per vendor, behind the one OpenAI-compatible adapter
(IR-382, ADR-036 §Amendment).

Vendors that speak the same wire protocol still differ: what extra fields a
request carries, which attribute a reasoning token arrives on, and what
citation markers the models behind that vendor habitually emit. Today that
knowledge is written into `openai_compatible.py` as Groq's shape, applied to
every vendor -- which works only because Groq is the sole vendor in real use.

A **dialect** is that knowledge, named and separable. The adapter keeps its
HTTP, streaming and error-classification logic written **once**; a dialect
shapes the request and reads the response, and is unit-testable with no
vendor account and no network.

**Parameterised, not subclassed.** There is no `GroqAdapter`: the adapter is
handed a dialect. A subclass per vendor would re-inherit the transport every
time and give each vendor its own place for transport bugs to diverge.

**Groq is the default, deliberately.** An adapter built with no dialect gets
Groq's, which is exactly what `openai_compatible.py` sent before this module
existed -- so this refactor is invisible to every existing caller. OpenRouter
now has its own dialect too (IR-384): its own reasoning shape, a data policy
sent on every request, and the native `models` field its fallback ticket
(IR-385) consumes -- see `OpenRouterDialect` below.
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

    #: Matches `Vendor`'s value in `apps/ai/inference/profiles.py`. A string
    #: rather than that enum because `apps/ai/inference/` imports this
    #: package, and the reverse would close the loop.
    name: str = ""

    #: Whether this vendor tries a model list itself, through a native
    #: request field, rather than IRIS looping a separate request per model
    #: (IR-384). False for every dialect until one claims otherwise: it is
    #: what every vendor does today, and what a dialect with no opinion on
    #: fallback should keep doing. `apps/ai/inference/providers.py` still
    #: loops for a dialect that leaves this False -- switching that off for a
    #: dialect that says True is IR-385's, not this one's.
    resolves_fallback: bool = False

    #: What this vendor can return beyond text (IR-595).
    capabilities: LLMCapabilities = NO_CAPABILITIES

    @abstractmethod
    def request_extras(
        self, reasoning_effort: str, models: tuple[str, ...] = ()
    ) -> dict[str, Any]:
        """Extra keyword arguments for `chat.completions.create`.

        Empty when the vendor needs nothing beyond the common fields, which
        is the whole non-reasoning case.

        `models` is a Profile's full ordered model list (primary, then its
        fallbacks) -- offered to every dialect for a uniform call site, but
        only meaningful to one that sets `resolves_fallback`. A dialect with
        no native multi-model field ignores it, the same as it ignores any
        other request shape it has no opinion on.
        """

    def read_text(self, delta: Any) -> str:
        """The answer text on one streamed delta."""
        return getattr(delta, "content", None) or ""

    def read_reasoning(self, delta: Any) -> str:
        """The reasoning text on one streamed delta, on its own channel.

        Separate from `read_text` because IR-327's separation depends on the
        two never being concatenated -- a vendor that interleaves reasoning
        into `content` would need its own dialect, not a wider `read_text`.
        """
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
        """Rewrite this vendor's marker variants to the canonical `[n]`.

        Nothing by default: a marker habit belongs to the models behind a
        vendor, and inventing one for a vendor nobody has observed would be
        rewriting text on a guess.
        """
        return text


#: Variant markers observed from `openai/gpt-oss-120b`, Groq's configured
#: default: the CJK lenticular form `【1】`, the fullwidth form `［1］`, and
#: either of those or a plain bracket carrying an OpenAI-style file/line
#: suffix -- `【1†L1-L5】`. Each resolves to the same source the prompt
#: numbered; only the characters around the digits differ.
#:
#: The grammar itself lives in `apps/ai/citation_markers.py`, shared with the
#: parser that reads markers back. One definition rather than two that agree
#: today: the suffix bound and the bracket set were both widened after a live
#: failure, and a copy that missed either widening would normalise a marker
#: into a form the parser then dropped.
#:
#: `_MARKER` in `apps/ai/answers/citations.py` matches these variants too, and
#: stays that way: it is the net for any provider reached without a dialect,
#: and it is where the parser's own correctness is tested. This normalises
#: *before* parsing so what is stored, logged and read back is canonical
#: rather than whatever the model happened to type.


def _canonical(match: re.Match) -> str:
    return "".join(f"[{n}]" for n in numbers_in(match))


class GroqDialect(VendorDialect):
    """Groq: `openai/gpt-oss-120b` and the reasoning extension it answers to."""

    name = "groq"

    def request_extras(
        self, reasoning_effort: str, models: tuple[str, ...] = ()
    ) -> dict[str, Any]:
        """`reasoning_effort` and `include_reasoning`, or nothing.

        A Groq extension the `openai` SDK does not type, so it travels in
        `extra_body`. `include_reasoning` is what puts a reasoning model's
        thinking on `delta.reasoning` instead of interleaving it into
        `delta.content` (IR-327). Sent only when an effort is configured --
        an unset effort means no reasoning configuration at all, not a
        default one.

        `models` is accepted, and ignored: Groq has no native multi-model
        field, so `resolves_fallback` stays False and IRIS keeps looping a
        request per model for this vendor (IR-384).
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
    """OpenRouter: many models behind one account, so its dialect owns a
    request shape Groq's does not need (IR-384, ADR-036 §Amendment).

    No citation-marker normalisation here, unlike Groq's: that habit belongs
    to the specific model behind a vendor account, and OpenRouter routes to
    whichever one a deployment names. Nobody has observed what any of them
    do, so there is nothing to encode yet -- inventing a marker habit on a
    guess is the mistake `VendorDialect.normalize_citation_markers` already
    warns against.
    """

    name = "openrouter"

    def __init__(self, provider_only: tuple[str, ...] = (), zero_retention: bool = False) -> None:
        # The hosting rule (IR-485 #6, IR-489): an allow-list of OpenRouter
        # provider slugs, so a provider nobody vetted is never used.
        self.provider_only = tuple(provider_only)
        self.zero_retention = zero_retention

    #: OpenRouter tries `models` itself, in one request, in order -- see
    #: `request_extras`. IR-385 is what stops `apps/ai/inference/providers.py`
    #: looping a request per model once this is true.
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
        """The data policy on every request, reasoning in OpenRouter's own
        shape, and the native fallback field when a Profile has one.

        The data policy is unconditional -- it is not part of the
        reasoning branch below, because it applies "uniformly", per the
        ticket this dialect exists for, not only when reasoning is asked
        for. `"deny"` excludes any provider behind OpenRouter that would
        retain what it is sent to train on, rather than merely asking one
        not to.

        Reasoning does not stay silent the way Groq's does on an unset
        effort: a model reached through OpenRouter may reason unprompted,
        so a task with hidden Reasoning (IR-380) must say `exclude` rather
        than simply not asking -- an absent parameter is not a promise a
        model reasons only when told to, the way it is for Groq's own
        extension.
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
            # The Profile's model is already `model` on the outer request
            # (sent unconditionally by the adapter); `models` is the full
            # ordered list OpenRouter reads to resolve fallback on its own
            # side, in the one request, rather than IRIS looping (IR-385).
            extra_body["models"] = list(models)
        return {"extra_body": extra_body}


OPENROUTER = OpenRouterDialect()

#: What an adapter built with no dialect uses. Groq's, because Groq is the
#: default vendor and because this is what the adapter sent unconditionally
#: before dialects existed -- see the module docstring.
DEFAULT_DIALECT: VendorDialect = GROQ

_DIALECTS: dict[str, VendorDialect] = {GROQ.name: GROQ, OPENROUTER.name: OPENROUTER}


def dialect_for(
    vendor: str | None, provider_only: tuple[str, ...] = (), zero_retention: bool = False
) -> VendorDialect:
    """The dialect for `vendor`, or the default when it has none yet.

    Non-raising, unlike `profiles.vendor()`: a base URL is also how a
    self-hosted vLLM or Ollama is reached, and neither has a dialect of its
    own. Both reach the default, which is the vendor-neutral request every
    one of them already receives -- refusing them here would break
    deployments this refactor promised not to touch.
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
