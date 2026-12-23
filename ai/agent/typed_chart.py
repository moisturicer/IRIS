"""Charts drawn with text characters, which the AGENT is told never to write (IR-1448, ADR-049).

Code is skipped when an answer's numbers are checked, so a chart typed inside a
code block would state numbers nobody checked.
"""

from __future__ import annotations

import re

from ai.domain.answer_text import CODE, spans

REMOVED = "IRIS removed a chart drawn with text characters, because it could not check the values in it."

_BLOCKS = re.compile(r"[\u2580-\u259f]{2,}")
_COMMENT = re.compile(r"\s*(?:#|//|/\*|\*|--|;|%)")
_BAR = r"(?:([#*■▪●▮])\1{2,}|={4,})"
_NUMBER = r"[-+]?\d[\d,]*(?:\.\d+)?\s?[^\s\d]{0,6}"
#: A labelled bar with its number after it, or before it.
_LABELLED = (re.compile(rf"\s*\S.*?[\s|:┤]\s*{_BAR}\s*\(?{_NUMBER}\)?\s*"),
             re.compile(rf"\s*\S.*?\d\S{{0,6}}\s*[|:┤]?\s*{_BAR}\s*"))
#: A value on a drawn axis, as in "0.8 ┤".
_AXIS = re.compile(r"\d\s*[┤┼]")


def _drawn(code: str) -> list[str]:
    """The lines of a code block that draw a chart."""
    lines = code.split("\n")[1:]
    blocks = [line for line in lines if _BLOCKS.search(line)]
    if blocks:
        return blocks
    bars = [line for line in lines if not _COMMENT.match(line) and any(p.fullmatch(line) for p in _LABELLED)]
    axis = [line for line in lines if _AXIS.search(line)]
    return next((found for found in (bars, axis) if len(found) > 1), [])


def drawings(text: str) -> list[str]:
    """The first drawn line of each typed chart in `text`."""
    found = []
    for part in spans(text):
        lines = _drawn(part.text) if part.kind == CODE and part.block else [
            line for line in part.text.split("\n") if _BLOCKS.search(line)]
        if lines:
            found.append(" ".join(lines[0].split()))
    return found


def without(text: str) -> str:
    """`text` with every typed chart taken out and one line saying so.

    Outside a code block only the bars go: numbers there are checked like any other.
    """
    if not drawings(text):
        return text
    out, said = [], False
    for part in spans(text):
        if part.kind == CODE and part.block and _drawn(part.text):
            out.append("" if said else REMOVED)
            said = True
        else:
            out.append(re.sub(r"[ \t]*" + _BLOCKS.pattern, "", part.text))
    kept = re.sub(r"\n{3,}", "\n\n", "".join(out)).strip()
    return kept if said else f"{kept}\n\n{REMOVED}".strip()
