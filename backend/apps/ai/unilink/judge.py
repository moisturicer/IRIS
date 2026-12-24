"""Rating one need against up to eight offers, and one offer against up to eight needs (IR-1456, call 4).

The model rates; code decides what counts. A pair with no real quote from both texts is
dropped. A "partial" is asked about again in a new order, and the lower of the two stands.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field, replace
from functools import partial
from typing import Callable, Optional, Sequence

from apps.ai.admission.errors import AdmissionDenied
from apps.ai.composition import composition_root
from apps.ai.inference import InferenceTask
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.providers.ports import LLMProvider

from .formats import MODEL_UNAVAILABLE, StepFailed, ask, denial, parse_verdicts
from .prompts import JUDGE_NEEDS_SYSTEM, JUDGE_OFFERS_SYSTEM, judge_prompt
from .quotes import find_quote
from .search import Found, OtherTeams, send_with_open
from .types import Coverage, Verdict, Work

STEP = "judge"
#: How much of a long typed text goes with its need, around the sentence that shows it.
CONTEXT_CHARS = 6_000


@dataclass(frozen=True)
class Asked:
    """Our side: one need or one offer, and the text it came from."""

    what: str
    quote: str
    work: Work
    #: Ours is the need, so theirs are offers. False the other way round.
    is_need: bool = True


@dataclass(frozen=True)
class Judged:
    """One pair's standing verdict, and every verdict given, in order."""

    found: Found
    verdict: Verdict
    judgements: tuple[dict, ...] = field(default=())

    @property
    def coverage(self) -> Coverage:
        return self.verdict.coverage


def judge_model() -> LLMProvider:
    try:
        return composition_root().llm_for(InferenceTask.UNILINK_JUDGE)
    except LLMUnavailable as exc:
        raise StepFailed(STEP, MODEL_UNAVAILABLE) from exc


def judge(
    asked: Asked,
    found: Sequence[Found],
    *,
    llm: LLMProvider,
    teams: OtherTeams,
    allowed: Callable[[], bool],
    rng: Optional[random.Random] = None,
) -> list[Judged]:
    """Every pair's verdict, ``none`` included, in the order given. Raises `StepFailed`.

    A Proposal that closes meanwhile is missing from the result.
    """
    rng = rng or random.Random()
    rate_them = partial(rate, asked, llm=llm, allowed=allowed, rng=rng)
    first = _send(found, teams, allowed, rate_them)
    if not first:
        return []
    doubtful = [one.found for one in first if one.coverage is Coverage.PARTIAL]
    shown = first[0].judgements[0]["order"]
    second = _send(doubtful, teams, allowed, partial(rate_them, not_in_order=shown))
    again = {one.found.item_id: one for one in second}
    asked_twice = {one.item_id for one in doubtful}
    return [
        _lower(one, again[one.found.item_id]) if one.found.item_id in again else one
        for one in first if one.found.item_id not in asked_twice or one.found.item_id in again
    ]


def _send(found: Sequence[Found], teams: OtherTeams, allowed: Callable[[], bool], rate_them) -> list[Judged]:
    try:
        return send_with_open(found, teams, allowed, rate_them)[1] or []
    except AdmissionDenied as exc:
        raise StepFailed(STEP, denial(exc.reason)) from exc


def _lower(first: Judged, second: Judged) -> Judged:
    """``first`` was partial, so only "none" is lower."""
    verdict = second.verdict if second.coverage is Coverage.NONE else first.verdict
    return replace(first, verdict=verdict, judgements=first.judgements + second.judgements)


def rate(
    asked: Asked,
    found: Sequence[Found],
    *,
    llm: LLMProvider,
    allowed: Callable[[], bool],
    rng: random.Random,
    not_in_order: Sequence[int] = (),
) -> list[Judged]:
    """One call: every one of ``found`` rated once, in a shuffled order that is recorded."""
    order = _shuffled(found, rng, not_in_order)
    labels = {f"c{place}": one for place, one in enumerate(order, 1)}
    name = "offer" if asked.is_need else "need"
    headings = ("NEED", "OFFERS") if asked.is_need else ("OFFER", "NEEDS")
    replies = ask(
        llm, STEP, JUDGE_OFFERS_SYSTEM if asked.is_need else JUDGE_NEEDS_SYSTEM,
        judge_prompt(
            *headings, {"what": asked.what, "quote": asked.quote}, _around(asked.work, asked.quote),
            ({name: label, "what": one.what, "title": one.title, "text": one.abstract} for label, one in labels.items()),
        ),
        partial(parse_verdicts, name=name, labels=labels), allowed=allowed,
    )
    rated = {}
    shown = [one.item_id for one in order]
    for label, one in labels.items():
        verdict = _checked(replies.get(label, Verdict()), asked, one)
        rated[one.item_id] = Judged(one, verdict, ({"order": shown, "verdict": verdict.coverage.value},))
    return [rated[one.item_id] for one in found]


def _shuffled(found: Sequence[Found], rng: random.Random, not_in_order: Sequence[int]) -> list[Found]:
    """A random order, never the one ``not_in_order`` showed them in if there is another."""
    before = [item_id for item_id in not_in_order if item_id in {one.item_id for one in found}]
    order = list(found)
    rng.shuffle(order)
    if len(order) > 1 and [one.item_id for one in order] == before:
        order.append(order.pop(0))
    return order


def _checked(verdict: Verdict, asked: Asked, one: Found) -> Verdict:
    """``verdict`` with its quotes tidied, or none if either isn't in its text."""
    ours, theirs = (asked.work.title, asked.work.text), (one.title, one.abstract)
    need_text, offer_text = (ours, theirs) if asked.is_need else (theirs, ours)
    need_quote = find_quote(verdict.need_quote, *need_text)
    offer_quote = find_quote(verdict.offer_quote, *offer_text)
    if verdict.coverage is Coverage.NONE or not need_quote or not offer_quote:
        return Verdict()
    return replace(verdict, need_quote=need_quote, offer_quote=offer_quote)


def _around(work: Work, quote: str) -> Work:
    """``work`` cut to `CONTEXT_CHARS` around ``quote``, in whole words."""
    text = " ".join(work.text.split())
    if len(text) <= CONTEXT_CHARS:
        return Work(work.title, work.text)
    middle = max(text.find(quote), 0) + len(quote) // 2
    start = min(max(middle - CONTEXT_CHARS // 2, 0), len(text) - CONTEXT_CHARS)
    cut = text[start:start + CONTEXT_CHARS]
    if start:
        cut = cut.partition(" ")[2]
    if start + CONTEXT_CHARS < len(text):
        cut = cut.rpartition(" ")[0]
    return Work(work.title, cut)
