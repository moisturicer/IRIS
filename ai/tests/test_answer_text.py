"""Formulas and code are told apart from ordinary text (IR-1437)."""

import json
import re
from pathlib import Path

import pytest

from ai.domain.answer_text import PROSE, in_prose, normalize_math, spans

CASES = json.loads((Path(__file__).parent / "fixtures" / "answer_text_cases.json").read_text("utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_shared_case(case):
    shown = normalize_math(case["written"])
    assert shown == case["shown"]
    assert normalize_math(shown) == shown
    parts = spans(shown)
    assert "".join(p.text for p in parts) == shown
    held = [p.text for p in parts if p.kind != PROSE]
    assert len(held) == len(case["protected"])
    assert all(want in got for want, got in zip(case["protected"], held))
    prose = "".join(p.text for p in parts if p.kind == PROSE)
    assert [int(n) for n in re.findall(r"\[(\d+)\]", prose)] == case["markers"]


def test_an_edit_reaches_ordinary_text_only():
    text = "Keep `x[1]` and $y[1]$, drop [1]."
    assert in_prose(text, lambda prose: prose.replace("[1]", "it")) == "Keep `x[1]` and $y[1]$, drop it."


def test_a_long_unclosed_run_is_read_quickly():
    text = "`a $b " * 20_000
    assert "".join(p.text for p in spans(text)) == text
