"""Asking a model for JSON, and refusing anything else (IR-1455).

A reply of the wrong shape gets one retry, then its step fails with a reason.
One bad item doesn't cost a retry: it is left out, or kept without its type.
Nothing here checks a quote; `quotes.find_quote` does.
"""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from typing import Callable, Collection, Iterator, Optional, TypeVar

from apps.ai.admission import errors, scope
from apps.ai.admission.errors import AdmissionDenied
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.providers.ports import LLMProvider
from apps.ai.resilience.circuit import CircuitOpen

from .types import (
    Coverage, EditReply, EditedGap, EditedIdea, GeneralNeed, Importance, ItemType, Link,
    QuotedItem, ReadReply, Relation, Requirement, RequirementsReply, UsualNeed, Verdict,
)

T = TypeVar("T")

BAD_REPLY = "bad_reply"
MODEL_UNAVAILABLE = "model_unavailable"
SPENDING_REFUSED = "spending_refused"
BUSY = "busy"
NO_LONGER_ALLOWED = "no_longer_allowed"

_FENCED = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```")


class BadReply(ValueError):
    """The reply isn't the agreed JSON. Says what is wrong, never the text."""


class StepFailed(Exception):
    """A step ended without a result. ``reason`` is one of the codes above."""

    def __init__(self, step: str, reason: str) -> None:
        super().__init__(f"UniLink step {step!r} failed: {reason}")
        self.step = step
        self.reason = reason


class _NoLongerAllowed(AdmissionDenied):
    def __init__(self) -> None:
        super().__init__(NO_LONGER_ALLOWED)


@contextmanager
def sending_while(allowed: Callable[[], bool]) -> Iterator[None]:
    """Refuse to send unless ``allowed()``, asked now and before every physical attempt."""
    def check(_model=None) -> None:
        if not allowed():
            raise _NoLongerAllowed()

    check()
    with scope.before_send(check):
        yield


def ask(
    llm: LLMProvider,
    step: str,
    system: str,
    user: str,
    parse: Callable[[str], T],
    *,
    allowed: Callable[[], bool],
) -> T:
    """The parsed reply, after at most one retry, or `StepFailed`.

    ``allowed`` is asked before each call, and again by the provider just
    before every physical attempt, its own retries and fallbacks included.
    """
    for last_try in (False, True):
        try:
            with sending_while(allowed):
                reply = llm.generate(system, user)
        except AdmissionDenied as exc:
            raise StepFailed(step, denial(exc.reason)) from exc
        except (LLMUnavailable, CircuitOpen) as exc:
            raise StepFailed(step, MODEL_UNAVAILABLE) from exc
        try:
            return parse(reply)
        except BadReply as exc:
            if last_try:
                raise StepFailed(step, BAD_REPLY) from exc
    raise AssertionError("unreachable")


def denial(reason: str) -> str:
    """The step's reason for one admission refusal."""
    if reason == NO_LONGER_ALLOWED:
        return NO_LONGER_ALLOWED
    if reason in (errors.LANE_BUSY, errors.ACCOUNT_BUSY):
        return BUSY
    return SPENDING_REFUSED


# -- the replies --------------------------------------------------------------


def parse_read(reply: str, *, need_problem: bool = True) -> ReadReply:
    raw = _object(reply)
    names = ("offers", "stated_needs", "likely_offers", "open_ends")
    listed = {name: _list(raw, name) for name in names}
    read = {name: tuple(filter(None, map(_quoted_item, items))) for name, items in listed.items()}
    problem = _text(raw.get("problem"))
    if problem is None and need_problem:
        raise BadReply("problem is missing")
    return ReadReply(
        problem=problem or "",
        problem_plain=_text(raw.get("problem_plain")) or problem or "",
        unchecked_needs=tuple(
            what for item, what in _named(raw, "stated_needs") if _quoted_item(item) is None
        ),
        malformed=sum(len(listed[name]) - len(read[name]) for name in names),
        **read,
    )


def parse_requirements(reply: str) -> RequirementsReply:
    raw = _object(reply)
    return RequirementsReply(
        requirements=tuple(
            Requirement(
                type=_item_type(item.get("type")), what=what,
                implied_by=_text(item.get("implied_by")) or "",
                covered_by=_text(item.get("covered_by")), seen_in=_numbers(item.get("seen_in")),
            )
            for item, what in _named(raw, "requirements")
        ),
        usual_needs=tuple(
            UsualNeed(what, _text(item.get("relates_to")) or "", _numbers(item.get("seen_in")),
                      _item_type(item.get("type")))
            for item, what in _named(raw, "usual_needs")
        ),
        general_needs=tuple(GeneralNeed(what) for _, what in _named(raw, "general_needs")),
    )


def parse_edit(reply: str) -> EditReply:
    raw = _object(reply)
    entries = [item for name in ("gaps", "usual", "general") for item in _objects(raw, name)]
    if entries and not any(_numbers(item.get("from")) for item in entries):
        raise BadReply("no entry says which ideas it came from")
    return EditReply(
        gaps=tuple(
            EditedGap(
                sources=_numbers(item.get("from")),
                importance=(
                    Importance.CRITICAL if item.get("importance") == Importance.CRITICAL.value
                    else Importance.HELPFUL
                ),
                question=_text(item.get("question")) or "",
                plain=_text(item.get("plain")) or "",
                ideal_offer=_text(item.get("ideal_offer")) or "",
            )
            for item in _objects(raw, "gaps")
        ),
        usual=_ideas(raw, "usual"),
        general=_ideas(raw, "general"),
    )


def parse_verdicts(reply: str, name: str, labels: Collection[str]) -> dict[str, Verdict]:
    """Each label's verdict, unchecked. ``name`` is ``offer`` or ``need``.

    A label rated twice gets nothing, because the reply contradicts itself, and one
    left out is missing here. A reply that rates none of them is refused.
    """
    rated: dict[str, Verdict] = {}
    entries = [item for item in _objects(_object(reply), "verdicts") if _known(item.get(name), labels)]
    if not entries:
        raise BadReply("no verdict for anything that was asked about")
    for item in entries:
        label = item[name]
        rated[label] = Verdict() if label in rated else Verdict(
            _coverage(item.get("coverage")), _text(item.get("need_quote")) or "", _text(item.get("offer_quote")) or "",
            _text(item.get("reason")) or "", _text(item.get("concern")) or "")
    return rated


def parse_links(reply: str, labels: Collection[str]) -> dict[str, Link]:
    """Each paper's label, unchecked. One left out, or labelled twice, has none.

    An empty list is an answer: no paper is close.
    """
    entries = _objects(_object(reply), "links")
    known = [item for item in entries if _known(item.get("paper"), labels)]
    if entries and not known:
        raise BadReply("no label for any paper that was asked about")
    linked: dict[str, Link] = {}
    for item in known:
        label = item["paper"]
        linked[label] = Link() if label in linked else Link(
            _relation(item.get("label")), _text(item.get("project_quote")) or "",
            _text(item.get("paper_quote")) or "", _text(item.get("reason")) or "")
    return linked


# -- the parts ----------------------------------------------------------------


def _object(reply: str) -> dict:
    fenced = _FENCED.fullmatch(reply.strip())
    try:
        raw = json.loads(fenced.group(1) if fenced else reply)
    except (ValueError, RecursionError) as exc:
        raise BadReply("not JSON") from exc
    if not isinstance(raw, dict):
        raise BadReply("not a JSON object")
    return raw


def _list(raw: dict, name: str) -> list:
    value = raw.get(name)
    if not isinstance(value, list):
        raise BadReply(f"{name} is not a list")
    return value


def _objects(raw: dict, name: str) -> list[dict]:
    return [item for item in _list(raw, name) if isinstance(item, dict)]


def _named(raw: dict, name: str) -> list[tuple[dict, str]]:
    """Each object in the list that says what it is about, with those words."""
    named = [(item, _text(item.get("what"))) for item in _objects(raw, name)]
    return [(item, what) for item, what in named if what is not None]


def _ideas(raw: dict, name: str) -> tuple[EditedIdea, ...]:
    return tuple(
        EditedIdea(_numbers(item.get("from")), _text(item.get("question")) or "")
        for item in _objects(raw, name)
    )


def _quoted_item(item: object) -> Optional[QuotedItem]:
    if not isinstance(item, dict):
        return None
    kind, what, quote = _item_type(item.get("type")), _text(item.get("what")), _text(item.get("quote"))
    if kind is None or what is None or quote is None:
        return None
    return QuotedItem(kind, what, quote)


def _item_type(value: object) -> Optional[ItemType]:
    try:
        return ItemType(value)
    except ValueError:
        return None


def _coverage(value: object) -> Coverage:
    try:
        return Coverage(value)
    except ValueError:
        return Coverage.NONE


def _relation(value: object) -> Relation:
    try:
        return Relation(value)
    except ValueError:
        return Relation.NONE


def _known(label: object, labels: Collection[str]) -> bool:
    return isinstance(label, str) and label in labels


def _text(value: object) -> Optional[str]:
    if not isinstance(value, str):
        return None
    # Half a surrogate pair can't be sent, and PostgreSQL refuses NUL.
    return value.encode("utf-8", "ignore").decode().replace("\x00", "").strip() or None


def _numbers(value: object) -> tuple[int, ...]:
    """The whole numbers in a list, once each. ``True`` is not a number here."""
    if not isinstance(value, list):
        return ()
    return tuple(dict.fromkeys(item for item in value if type(item) is int))
