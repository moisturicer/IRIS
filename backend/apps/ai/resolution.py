"""`Q:`/`A:` lines for a stored Turn window, shared by personal-data export and
citation prompts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Sequence

if TYPE_CHECKING:
    from apps.ai.models import Turn


def turn_qa_lines(turns: Sequence["Turn"]) -> list[str]:
    lines: list[str] = []
    for turn in turns:
        lines.append(f"Q: {turn.question}")
        if turn.answer:
            lines.append(f"A: {turn.answer}")
    return lines
