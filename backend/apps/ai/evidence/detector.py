"""Detecting whether a question requires corpus evidence (IR-464, ADR-035 §5).

Runs on the raw and the Resolved question, combined by OR: a rewrite must never
weaken a requirement, and the Resolved question is untrusted, since a resolver
reads prior answers that may carry injected text.

It cannot express a refusal, read a Record or user, or answer. Pure.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from .rules import REASON_CODES, SCOPE_RECORD, RuleSet, normalize

#: `scope` is the structural rule, which has no text behind it.
SOURCE_SCOPE = "scope"
SOURCE_RAW = "raw"
SOURCE_RESOLVED = "resolved"
SOURCES = (SOURCE_SCOPE, SOURCE_RAW, SOURCE_RESOLVED)


@dataclass(frozen=True)
class RuleHit:
    """One rule firing on one source, and the phrases that raised it."""

    code: str
    source: str
    matched: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "source": self.source, "matched": list(self.matched)}


@dataclass(frozen=True)
class Verdict:
    """Whether this question requires corpus evidence, and why.

    `undetermined` is the fail-safe for unreadable text: a pointless retrieval
    is cheaper than answering without passages (ADR-035 §3). No field can be
    read as "refuse".
    """

    evidence_required: bool
    hits: tuple[RuleHit, ...] = ()
    rule_set_digest: str = ""
    undetermined: bool = False

    @property
    def codes(self) -> tuple[str, ...]:
        """The reason codes that fired, in ADR-035 §5's order."""
        fired = {hit.code for hit in self.hits}
        return tuple(code for code in REASON_CODES if code in fired)

    def codes_from(self, source: str) -> tuple[str, ...]:
        fired = {hit.code for hit in self.hits if hit.source == source}
        return tuple(code for code in REASON_CODES if code in fired)

    def fired(self, code: str) -> bool:
        return code in self.codes

    def as_dict(self) -> dict[str, Any]:
        return {
            "evidence_required": self.evidence_required,
            "codes": list(self.codes),
            "undetermined": self.undetermined,
            "rule_set_digest": self.rule_set_digest,
            "hits": [hit.as_dict() for hit in self.hits],
        }


def _lexical_hits(rule_set: RuleSet, text: str, source: str) -> tuple[RuleHit, ...]:
    normalized = normalize(text)
    return tuple(
        RuleHit(code=rule.code, source=source, matched=matched)
        for rule in rule_set.rules
        if (matched := rule.matches(normalized))
    )


def _readable(text: Optional[str]) -> bool:
    """Judged on the normalized form, so "???" fails safe to a requirement."""
    return bool(text) and bool(normalize(str(text)).strip())


class EvidenceDetector:
    """The deterministic half of the evidence decision. Stateless."""

    def __init__(self, rule_set: RuleSet) -> None:
        self._rules = rule_set

    @property
    def rule_set(self) -> RuleSet:
        return self._rules

    def detect(
        self,
        question: Optional[str],
        *,
        resolved_question: Optional[str] = None,
        record_scoped: bool = False,
    ) -> Verdict:
        """``record_scoped`` comes from the request, never from a model."""
        hits: list[RuleHit] = []
        if record_scoped:
            hits.append(RuleHit(code=SCOPE_RECORD, source=SOURCE_SCOPE))

        if _readable(question):
            hits.extend(_lexical_hits(self._rules, str(question), SOURCE_RAW))
        if _readable(resolved_question):
            hits.extend(
                _lexical_hits(self._rules, str(resolved_question), SOURCE_RESOLVED)
            )

        undetermined = (
            not record_scoped
            and not _readable(question)
            and not _readable(resolved_question)
        )
        return Verdict(
            evidence_required=bool(hits) or undetermined,
            hits=tuple(hits),
            rule_set_digest=self._rules.digest,
            undetermined=undetermined,
        )

    def detect_lane(
        self, question: Optional[str], *, source: str, record_scoped: bool = False
    ) -> Verdict:
        """One lane alone, so an over-fire or miss can be attributed."""
        if source == SOURCE_RAW:
            return self.detect(question, record_scoped=record_scoped)
        if source == SOURCE_RESOLVED:
            return self.detect(None, resolved_question=question, record_scoped=record_scoped)
        raise ValueError(f"a lane is {SOURCE_RAW} or {SOURCE_RESOLVED}, not {source!r}")
