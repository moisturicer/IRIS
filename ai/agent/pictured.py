"""Values an answer reads off a Figure, and the words that must go with them (IR-1440, ADR-049).

A chart's value is an estimate no passage states. An answer may give one only in a
sentence that names the opened Figure it was read from and says it is approximate.
A later answer may repeat it only with the same words, so an estimate never becomes a fact.
The reader's own images follow the same rule, named as "your image" (IR-1444, ADR-080).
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


_NTH = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")
_ORDER = {**{word: n for n, word in enumerate(_NTH, start=1)},
          **{f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n, 'th')}": n for n in range(1, 11)}}
_ORDINAL = r"(?:" + "|".join(_ORDER) + r")\b"
_NTHS = _ORDINAL + r"(?:(?:\s*,\s*|\s+)(?:and\s+)?" + _ORDINAL + r")*"
_PICTURE = (r"(?:images?|photos?|photographs?|pictures?|screenshots?|scans?|drawings?|sketch(?:es)?|diagrams?"
            r"|charts?|graphs?|plots?|slides?|posters?)\b(?:\s+(?P<{0}>\d+)(?!\w))?")
#: "your second image", "your earlier photo", "the first chart you attached".
_YOURS = re.compile(
    r"\byour\s+(?P<adjectives>(?:(?:own|attached|uploaded|earlier|previous)\s+)*)(?:(?P<nth>" + _NTHS + r")\s+)?"
    r"(?P<noun>" + _PICTURE.format("number") + r")"
    r"|\bthe\s+(?:(?P<nth_sent>" + _NTHS + r")\s+)?(?P<noun_sent>" + _PICTURE.format("number_sent") + r")\s+"
    r"(?:that\s+)?you\s+(?:just\s+)?(?:attached|uploaded|sent|shared|provided|added)\b", re.I)
#: The one kind an image of the reader's has across Turns, whatever its number was.
YOURS = "image"
ANY, ALL, EARLIER = "", "*", "earlier"


def _yours(ref: re.Match) -> tuple[str, str]:
    nth = re.findall(_ORDINAL, ref["nth"] or ref["nth_sent"] or "", re.I)
    number = ref["number"] or ref["number_sent"]
    noun = (ref["noun"] or ref["noun_sent"]).split()[0].casefold()
    if number or len(nth) == 1:
        return (YOURS, str(int(number) if number else _ORDER[nth[0].casefold()]))
    if nth or noun.endswith("s"):
        return (YOURS, ALL)
    return (YOURS, EARLIER if re.search(r"earlier|previous", ref["adjectives"] or "", re.I) else ANY)


def your_keys(attached: int, reopened) -> set[tuple[str, str]]:
    """How an answer may name the reader's images it was shown: by number, or alone when only one fits."""
    again = set(reopened)
    if not (attached or again):
        return set()
    keys = {(YOURS, ALL), *((YOURS, str(n)) for n in range(1, attached + 1)), *((YOURS, str(n)) for _, n in again)}
    if attached == 1 or not attached and len(again) == 1:
        keys.add((YOURS, ANY))
    if len(again) == 1:
        keys.add((YOURS, EARLIER))
    return keys


def names_yours(sentence: str) -> bool:
    """Whether `sentence` names an image of the reader's."""
    return _YOURS.search(sentence) is not None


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
    return {key(ref) for pattern, key in ((_REF, _key), (_YOURS, _yours)) for ref in pattern.finditer(sentence)
            if _READ.search(sentence[:ref.start()])}


def unnamed(sentence: str, known) -> str:
    """`sentence` without the label or page of a known Figure, which is a name and not a value."""
    sentence = _YOURS.sub(lambda ref: "the image" if _yours(ref) in known else ref.group(), sentence)
    return _REF.sub(lambda ref: "the figure" if _key(ref) in known else ref.group(), sentence)


def recalled(key: tuple[str, str]) -> tuple[str, str]:
    """`key` as a later answer finds it: a reader's image is numbered anew in each question."""
    return (YOURS, ANY) if key[0] == YOURS else key


def remembered(sentences: Iterable[str], numbers) -> dict[tuple[str, str], set[Decimal]]:
    """Each Figure earlier answers read values from -> the numbers those sentences gave."""
    kept: dict[tuple[str, str], set[Decimal]] = {}
    for sentence in sentences:
        for key in map(recalled, read_from(sentence)):
            kept.setdefault(key, set()).update(numbers(sentence))
    return kept
