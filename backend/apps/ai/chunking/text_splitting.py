"""Sentence, clause, word and grapheme splitting: the cascade's later stages.

``unicodedata.combining`` is enough for the one property citations need: a
combining mark is never cut from its base.
"""

import re
import unicodedata

from .packing import assembled, assembled_fits
from .tokens import count_tokens

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")

# The stage between a sentence and a word.
_CLAUSE_BOUNDARY = re.compile(r"(?<=[,;])\s+")


def split_into_sentences(text: str) -> list[str]:
    """Split into sentences, terminator attached."""
    text = text.strip()
    if not text:
        return []
    return [s for s in _SENTENCE_BOUNDARY.split(text) if s]


def split_into_clauses(text: str) -> list[str]:
    """Split into clauses on `,`/`;`."""
    text = text.strip()
    if not text:
        return []
    return [c for c in _CLAUSE_BOUNDARY.split(text) if c]


def split_into_token_groups(text: str, max_tokens: int) -> list[str]:
    """Split into whitespace-word runs of at most ``max_tokens`` tokens.

    Splitting on whitespace never lands inside a grapheme cluster. The budget
    is counted, since words per token vary widely (LaTeX). A single oversized
    word is returned alone. Quadratic in run length, but only the cascade's
    last resort reaches it; a faster offset-based cut was left out to keep the
    ceiling obviously correct.
    """
    words = text.split()
    if not words:
        return []
    max_tokens = max(1, max_tokens)

    groups: list[str] = []
    current: list[str] = []
    for word in words:
        if current and not assembled_fits(current + [word], max_tokens):
            groups.append(assembled(current))
            current = [word]
        else:
            current.append(word)
    if current:
        groups.append(assembled(current))
    return groups


def grapheme_safe_split(text: str, max_chars: int) -> tuple[str, ...]:
    """Hard-split into pieces near ``max_chars``, never before a combining mark,
    so a piece may run slightly past it."""
    if not text:
        return ()
    max_chars = max(1, max_chars)

    pieces: list[str] = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + max_chars, length)
        while end < length and unicodedata.combining(text[end]):
            end += 1
        if end <= start:
            end = start + 1
        pieces.append(text[start:end])
        start = end
    return tuple(pieces)


def split_to_fit(text: str, max_tokens: int, max_word_chars: int | None = None) -> list[str]:
    """Split until every piece fits, coarsest boundary first.

    ``max_word_chars`` also treats a longer whitespace-free run as too big.
    """
    text = text.strip()
    if not text:
        return []
    if _fits(text, max_tokens, max_word_chars):
        return [text]
    for pieces in (split_into_sentences(text), split_into_clauses(text)):
        if len(pieces) > 1:
            return [p for piece in pieces for p in split_to_fit(piece, max_tokens, max_word_chars)]
    groups = split_into_token_groups(text, max_tokens)
    if len(groups) > 1:
        return [p for g in groups for p in split_to_fit(g, max_tokens, max_word_chars)]
    words = text.split()
    if len(words) > 1:
        return [p for w in words for p in split_to_fit(w, max_tokens, max_word_chars)]
    # A token is never shorter than one character, so this always fits.
    budget = max(1, min(max_word_chars or max_tokens, max_tokens))
    return list(grapheme_safe_split(text, max_chars=budget))


def _fits(text: str, max_tokens: int, max_word_chars: int | None) -> bool:
    if max_word_chars is not None and max((len(w) for w in text.split()), default=0) > max_word_chars:
        return False
    return count_tokens(text) <= max_tokens
