"""Greedy window packing over (text, element) pieces.

Callers hand in pieces that already fit on their own.
"""

from typing import Any, Iterable

from .document import FORMULA
from .tokens import count_tokens

Piece = tuple[str, Any]

#: Shared so that what is counted and what is emitted cannot drift apart.
JOIN = " "


def reader_form(text: str, element: Any) -> str:
    """``text`` as a reader sees it: a whole formula element as displayed LaTeX.

    Content only, never ``text``.
    """
    if getattr(element, "kind", None) != FORMULA or text != element.text:
        return text
    if "$" in text:
        return text
    return f"\n\n$$\n{text.strip()}\n$$\n\n"


def reader_content(window: list[Piece]) -> str:
    return JOIN.join(reader_form(text, element) for text, element in window).strip()


def assembled(parts: Iterable[str]) -> str:
    return JOIN.join(part for part in parts if part).strip()


def assembled_fits(parts: Iterable[str], max_tokens: int) -> bool:
    """Whether ``parts``, once joined, stay within ``max_tokens``.

    Counted as assembled, never summed (IR-287): token counts are not additive
    across a join, and a sum can undercount past the ceiling.
    """
    return count_tokens(assembled(parts)) <= max_tokens


def pack_pieces(pieces: list[Piece], max_tokens: int) -> list[list[Piece]]:
    """Greedily fill windows without exceeding ``max_tokens``.

    A piece is never split here: an oversized one gets its own window.
    """
    windows: list[list[Piece]] = []
    current: list[Piece] = []

    for piece in pieces:
        text = piece[0]
        if current and not assembled_fits([t for t, _ in current] + [text], max_tokens):
            windows.append(current)
            current = []
        current.append(piece)

    if current:
        windows.append(current)
    return windows
