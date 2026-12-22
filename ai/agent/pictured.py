"""Values an answer reads off a Figure, and the words that must go with them (IR-1440, ADR-049).

A chart's value is an estimate no passage states. An answer may give one only in a
sentence that names the opened Figure it was read from and says it is approximate.
A later answer may repeat it only with the same words, so an estimate never becomes a fact.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Iterable, Optional

#: "Figure 3", "Fig. 4.2", "Figure A1(b)"; the panel letter is not part of the label.
_LABEL = r"(?P<label>[A-Za-z]?\d+(?:[.\-]\d+)*)(?:\s?\([a-z]\)|[a-z])?(?!\w)"
_REF = re.compile(
    r"\bfig(?:ures?|s?\.)?\s*" + _LABEL
    + r"|\b(?:figure|chart|graph|plot|diagram|image)\s+on\s+page\s+(?P<page>\d+)(?!\w)", re.I)
_CAPTION = re.compile(r"\W*(?:figure|fig\.?)\s*" + _LABEL, re.I)
_READ = re.compile(r"\bread(?:ing)?\s+(?:off|from)\b[^;\n]{0,200}$", re.I)
#: The word must stand beside the value: "about the model, accuracy is 85%" approximates nothing.
_APPROXIMATE = re.compile(
    r"(?:\b(?:approximate(?:ly)?|approx\.?|about|around|roughly|nearly|almost|close to"
    r"|just (?:over|under|above|below))(?!\w)|[≈~]|\\(?:approx|sim)(?![A-Za-z]))[^\d,;:\n]{0,24}?"
    r"(?:\d|\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|hundred|thousand)\b)", re.I)
_SHORT = re.compile(r"\bfigs?\.[ \t]*(?=[A-Za-z]?\d)", re.I)


def spelled(text: str) -> str:
    """`text` with "Fig. 3" as "Figure 3", whose full stop would read as the end of a sentence."""
    return _SHORT.sub("Figure ", text)


def label(caption: str) -> Optional[str]:
    """The number a printed caption opens with, such as "3" or "4.2"."""
    found = _CAPTION.match(caption or "")
    return found["label"].casefold() if found else None


def caption_text(caption: str) -> str:
    """A printed caption without the label it opens with."""
    found = _CAPTION.match(caption or "")
    return (caption[found.end():] if found else caption or "").strip(" .:-–—")


def keys(page: int, caption: str) -> set[tuple[str, str]]:
    """How an answer may name a Figure: by its printed label, or by its page."""
    printed = label(caption)
    return {("page", str(page)), *({("figure", printed)} if printed else ())}


def _key(ref: re.Match) -> tuple[str, str]:
    return ("figure", ref["label"].casefold()) if ref["label"] else ("page", ref["page"])


def read_from(sentence: str) -> set[tuple[str, str]]:
    """The Figures `sentence` says its values were read from; none unless it also says approximately."""
    if not _APPROXIMATE.search(sentence):
        return set()
    return {_key(ref) for ref in _REF.finditer(sentence) if _READ.search(sentence[:ref.start()])}


def unnamed(sentence: str, known) -> str:
    """`sentence` without the label or page of a known Figure, which is a name and not a value."""
    return _REF.sub(lambda ref: "the figure" if _key(ref) in known else ref.group(), sentence)


def remembered(sentences: Iterable[str], numbers) -> dict[tuple[str, str], set[Decimal]]:
    """Each Figure earlier answers read values from -> the numbers those sentences gave."""
    kept: dict[tuple[str, str], set[Decimal]] = {}
    for sentence in sentences:
        for key in read_from(sentence):
            kept.setdefault(key, set()).update(numbers(sentence))
    return kept
