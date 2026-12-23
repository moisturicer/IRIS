"""Reading a text into offers, needs and open ends (IR-1455, model call 1)."""

from __future__ import annotations

import re
from functools import partial
from typing import Callable

from apps.ai.providers.ports import LLMProvider

from .formats import ask, parse_read
from .prompts import READ_SYSTEM, read_prompt
from .quotes import find_quote
from .types import QuotedItem, Reading, Work

#: About 3,000 tokens of English. An abstract is one section.
SECTION_CHARS = 12_000

STEP = "read"


def read_work(work: Work, llm: LLMProvider, *, allowed: Callable[[], bool]) -> Reading:
    """What ``work`` says, one section at a time. Raises `StepFailed`."""
    # Only the first section must name the problem: a later one may be references.
    replies = [
        ask(llm, STEP, READ_SYSTEM, read_prompt(work.title, section),
            partial(parse_read, need_problem=number == 0), allowed=allowed)
        for number, section in enumerate(split_sections(work.text))
    ]
    kept: dict[str, tuple[QuotedItem, ...]] = {}
    refused = sum(reply.malformed for reply in replies)
    for name in ("offers", "stated_needs", "likely_offers", "open_ends"):
        items = [item for reply in replies for item in getattr(reply, name)]
        checked = [_checked(item, work) for item in items]
        refused += checked.count(None)
        kept[name] = tuple(dict.fromkeys(item for item in checked if item is not None))
    unchecked = [what for reply in replies for what in reply.unchecked_needs] + [
        need.what for reply in replies for need in reply.stated_needs if _checked(need, work) is None
    ]
    return Reading(
        replies[0].problem, replies[0].problem_plain,
        unchecked_needs=tuple(dict.fromkeys(unchecked)), refused=refused, **kept,
    )


def _checked(item: QuotedItem, work: Work) -> QuotedItem | None:
    quote = find_quote(item.quote, work.title, work.text)
    return QuotedItem(item.type, item.what, quote) if quote else None


def split_sections(text: str, limit: int = SECTION_CHARS) -> tuple[str, ...]:
    """``text`` in pieces of at most ``limit``, cut between paragraphs if it can.

    A longer paragraph is cut after a sentence, else after a word, else anywhere.
    """
    text = text.strip()
    pieces = []
    while len(text) > limit:
        window = text[: limit + 1]
        cut = (
            _last(r"\n\s*\n", window) or _last(r"(?<=[.!?])\s+", window) or _last(r"\s+", window) or limit
        )
        pieces.append(text[:cut].strip())
        text = text[cut:].strip()
    return (*pieces, text)


def _last(pattern: str, window: str) -> int:
    """Where the last match starts, or 0."""
    return max((match.start() for match in re.finditer(pattern, window)), default=0)
