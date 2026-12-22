"""Which parts of an answer are ordinary text, and which are formulas or code (IR-1437).

A square bracket in ordinary text may be a citation; in a formula or code it
never is. `in_prose` is how anything that edits an answer's citations keeps to
the ordinary text.

Django and the AI runtime ship separately, so this file exists twice, byte for
byte: `ai/domain/answer_text.py` and `backend/apps/ai/answer_text.py`. The page
follows its own Markdown parser. All three pass
`ai/tests/fixtures/answer_text_cases.json`.
"""

from __future__ import annotations

import re
from typing import Callable, NamedTuple

PROSE, MATH, CODE = "prose", "math", "code"

_FENCE = re.compile(r"[ \t]*(`{3,}|~{3,})")
_DISPLAY = re.compile(r"([ \t]*)\$\$(?!\$)")
_RUN = {"`": re.compile(r"`+"), "$": re.compile(r"\$+")}
#: Where a paragraph ends, so a formula or code span opened inside it cannot reach further.
_BLANK = re.compile(r"\n[ \t]*(?:\n|$)")
_NEXT_BLOCK = re.compile(r"\n[ \t]*(?:\n|$|#{1,6}[ \t]|[-*+][ \t]|\d+[.)][ \t]|>|\||`{3}|~{3}|\$\$)")
_CELL = re.compile(r"(?<!\\)\||\n")
#: A sum of money, as in "$5 to $10", not the start of a formula.
_MONEY = re.compile(r"(?<![\\$])\$(?=\d)")
_LATEX = {"(": "\\)", "[": "\\]"}
#: One private character stands for each formula or code part; none is a letter, a digit or a space.
_FIRST, _MOST = 0x100000, 0xFFFD
_HELD = re.compile("[\U00100000-\U0010fffd]")


class Span(NamedTuple):
    kind: str
    text: str
    #: A formula or code that stands on lines of its own.
    block: bool = False


def spans(text: str) -> list[Span]:
    """`text` cut into ordinary text, formulas and code; joined, the parts are `text` again."""
    parts: list[Span] = []
    start = at = 0

    def take(end: int, kind: str, block: bool = False) -> int:
        nonlocal start
        if at > start:
            parts.append(Span(PROSE, text[start:at]))
        parts.append(Span(kind, text[at:end], block))
        start = end
        return end

    while at < len(text):
        if at == 0 or text[at - 1] == "\n":
            fence = _FENCE.match(text, at)
            if fence:
                at = take(_fence_end(text, fence), CODE, True)
                continue
            display = _DISPLAY.match(text, at)
            if display:
                line = _line_end(text, at)
                close = text.find("$$", display.end())
                if close < 0:
                    # The page reads an unclosed formula to the end.
                    at = take(len(text), MATH, True)
                    continue
                if close >= line or not text[close + 2:line].strip():
                    at = take(close + 2, MATH, True)
                    continue
        char = text[at]
        if char == "\\":
            close = _LATEX.get(text[at + 1:at + 2])
            end = text.find(close, at + 2, _limit(text, at, _BLANK)) if close else -1
            at = take(end + 2, MATH) if end > at + 2 else at + 2
        elif char in _RUN:
            end = _run_end(text, at, _RUN[char])
            if end is None:
                at = _RUN[char].match(text, at).end()
            else:
                at = take(end, CODE if char == "`" else MATH)
        else:
            at += 1
    if start < len(text):
        parts.append(Span(PROSE, text[start:]))
    return parts


def _line_end(text: str, at: int) -> int:
    end = text.find("\n", at)
    return len(text) if end < 0 else end


def _fence_end(text: str, fence: re.Match) -> int:
    mark = fence.group(1)
    closing = re.compile(rf"^[ \t]*{re.escape(mark[0])}{{{len(mark)},}}[ \t]*$", re.M)
    found = closing.search(text, _line_end(text, fence.end()))
    return found.end() if found else len(text)


def _limit(text: str, at: int, ending: re.Pattern) -> int:
    if text[text.rfind("\n", 0, at) + 1:at + 1].lstrip().startswith("|"):
        ending = _CELL  # A table cell is read on its own.
    found = ending.search(text, at + 1)
    return found.start() if found else len(text)


def _run_end(text: str, at: int, run: re.Pattern):
    """The end of the span the run of marks at `at` opens, or None when nothing closes it."""
    opening = run.match(text, at)
    for mark in run.finditer(text, opening.end(), _limit(text, at, _NEXT_BLOCK)):
        if len(mark.group()) == len(opening.group()):
            money = _MONEY.match(text, at) and _MONEY.match(text, mark.start())
            return None if money else mark.end()
    return None


class Held:
    """`text` with one character in place of each formula or code part, for editing or splitting."""

    def __init__(self, text: str):
        self._parts: list[Span] = []
        self.text = "".join(self._hold(part) for part in spans(_HELD.sub("", text)))

    def _hold(self, part: Span) -> str:
        if part.kind == PROSE or len(self._parts) >= _MOST:
            return part.text
        self._parts.append(part)
        return chr(_FIRST + len(self._parts) - 1)

    def parts(self, text: str) -> list[Span]:
        """The formulas and code in `text`, a piece of `self.text`, in order."""
        return [self._parts[ord(char) - _FIRST] for char in _HELD.findall(text)]

    def block(self, line: str):
        """The formula or code that is all of `line`, or None."""
        parts = self.parts(line) if len(line.strip()) == 1 else []
        return parts[0] if parts and parts[0].block else None

    def restore(self, text: str) -> str:
        return _HELD.sub(lambda m: self._parts[ord(m.group()) - _FIRST].text, text)


def words(text: str) -> str:
    """Text from a `Held` with a space where each formula or code part was."""
    return _HELD.sub(" ", text)


def in_prose(text: str, edit: Callable[[str], str]) -> str:
    """`text` with `edit` applied to its ordinary text; formulas and code come back as written."""
    held = Held(text)
    return held.restore(edit(held.text))


def normalize_math(text: str) -> str:
    r"""`text` with every formula in the page's delimiters: `$..$` in a sentence, `$$` lines around a block.

    Models write `\(..\)` and `\[..\]` whatever they are asked for, and close a `$$`
    block on a line that goes on, which the page would read as formula to the end.
    Two sums of money are escaped, so the page does not read what lies between as a formula.
    """
    out: list[str] = []
    parts = spans(text)
    for index, (kind, part, block) in enumerate(parts):
        if kind == PROSE:
            out.append(_MONEY.sub(r"\\$", part) if len(_MONEY.findall(part)) > 1 else part)
        elif kind == CODE:
            out.append(part)
        elif part.startswith("\\") and "$" not in part:
            line = "".join(out).rpartition("\n")[2]
            if part[1] == "(" or line.lstrip().startswith("|"):
                out.append(f"${part[2:-2].strip()}$")
            else:
                out.append(f"\n$$\n{part[2:-2].strip()}\n$$\n")
        elif block and "\n" in part and part.rstrip().endswith("$$"):
            indent = part[:len(part) - len(part.lstrip())]
            body = part.strip()[2:-2].strip("\n").rstrip()
            out.append(f"{indent}$$\n{body}\n{indent}$$")
            following = parts[index + 1].text if index + 1 < len(parts) else "\n"
            if following.split("\n", 1)[0].strip():
                out.append("\n")
        else:
            out.append(part)
    return "".join(out)
