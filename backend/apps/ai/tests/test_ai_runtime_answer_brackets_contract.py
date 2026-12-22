"""Square brackets in formulas and code are never taken for citations (IR-1437)."""

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from ai.agent.assurance import QUALIFIER  # noqa: E402
from apps.ai.answer_text import in_prose, normalize_math  # noqa: E402
from apps.ai.answers.citations import parse_citations  # noqa: E402
from apps.ai.overview.pages import parse_page_citations  # noqa: E402
from apps.ai.providers.dialects import GroqDialect  # noqa: E402
from .test_ai_runtime_agent_loop_contract import ask, call, handle, recording, reply, tools  # noqa: E402
from .test_overview_page_citations import PAPER  # noqa: E402

CITE = f"[{handle('P', 1)}]"
CASES = json.loads((REPO / "ai/tests/fixtures/answer_text_cases.json").read_text("utf-8"))


def delivered(*drafts):
    """The answer after `drafts`, and how many model turns it took."""
    provider = recording(tools(call("a", "search", query="flood")), *(reply(d) for d in drafts))
    result, _ = ask(provider)
    return result, len(provider.requests)


def test_both_copies_of_the_rule_are_the_same_file():
    # Django and the AI runtime ship separately, so neither can import the other's.
    assert (REPO / "ai/domain/answer_text.py").read_text("utf-8") == \
        (REPO / "backend/apps/ai/answer_text.py").read_text("utf-8")


@pytest.mark.parametrize("formula", [
    r"$\sqrt[87]{v}$", r"$x \in [87, 87]$", r"$\left[ a + b \right]$", "`x[0]`", "`x[i]`",
])
def test_a_formula_or_code_is_delivered_as_written_with_no_repair(formula):
    result, turns = delivered(f"It predicted 87 floods with {formula} {CITE}.")
    assert (result.answer, turns) == (f"It predicted 87 floods with {formula} [1].", 2)


def test_code_may_state_numbers_no_source_gives():
    code = "```python\ny = x[0] * 0.5  # there are 12\n\n\nz = y[3]\n```"
    result, turns = delivered(f"It predicted 87 floods {CITE}:\n\n{code}")
    assert (result.answer, turns) == (f"It predicted 87 floods [1]:\n\n{code}", 2)


def test_a_formula_is_kept_when_another_sentence_fails():
    draft = (f"Inputs lie in $x \\in [0,1]$ and $\\sqrt[3]{{v}}$ {CITE}. An invented source [9] agrees. "
             "Some 40 more agree.")
    result, _ = delivered(draft, draft, draft)
    assert "$x \\in [0,1]$ and $\\sqrt[3]{v}$" in result.answer
    assert "[9]" not in result.answer
    assert f"Some 40 more agree. {QUALIFIER}" in result.answer


def test_a_formulas_number_still_needs_a_source():
    draft = f"It predicted 87 floods, so $n = 512$ {CITE}."
    result, turns = delivered(draft, draft, draft)
    assert turns == 4
    assert result.answer == f"It predicted 87 floods, so $n = 512$ [1]. {QUALIFIER}"


@pytest.mark.parametrize("formula", [
    r"$\sqrt[3]{v}$", r"$x \in [0,1]$", r"$\frac{1}{2} m v^2$", r"$y = 2x + 3$", r"$x > 0$",
    r"$\sum_{i=1}^{10} w_i = 1$", r"$A = \frac{c}{N} \times 100\%$",
])
def test_an_ordinary_constant_in_a_formula_needs_no_source(formula):
    result, turns = delivered(f"It predicted 87 floods with {formula} {CITE}.")
    assert (result.answer, turns) == (f"It predicted 87 floods with {formula} [1].", 2)


@pytest.mark.parametrize("formula", [
    "$n = 5$", "$5$", r"$n \approx 100\%$", r"$k = 5, m = 87$", r"$n = 5\,\text{layers}$", "$p < 0.05$", "$h_{512}$",
])
def test_a_value_a_formula_states_needs_a_source_however_small(formula):
    draft = f"It predicted 87 floods with {formula} {CITE}."
    result, _ = delivered(draft, draft, draft)
    assert result.answer == f"It predicted 87 floods with {formula} [1]. {QUALIFIER}"


@pytest.mark.parametrize("draft", [
    f"The count is {CITE}:\n\n$$\nn = 87\n$$\n\nIt rose later.",
    f"The count is:\n\n$$\nn = 87\n$$\n\nHere $n$ counts floods {CITE}.",
    f"The count is:\n$$\nn = 87\n$$ {CITE}",
    f"The count is:\n$$\nn = 87 {CITE}\n$$",
])
def test_a_block_formula_is_supported_by_the_sentence_beside_it(draft):
    result, turns = delivered(draft)
    assert turns == 2
    assert "$$\nn = 87\n$$" in result.answer
    assert "[1]" in result.answer and len(result.citations) == 1


def test_a_block_formula_far_from_its_citation_is_marked_below_and_still_renders():
    draft = f"It predicted floods {CITE}.\n\nThe count follows.\n\n$$\nn = 87\n$$\n\nIt rose later."
    result, _ = delivered(draft, draft, draft)
    assert result.answer == (
        f"It predicted floods [1].\n\nThe count follows.\n\n$$\nn = 87\n$$\n\n{QUALIFIER}\n\nIt rose later.")


def test_latex_delimiters_reach_the_page_as_dollars():
    result, _ = delivered(f"Here \\(x[k]\\) counts 87 floods {CITE}:\n\\[ n = 87 \\]")
    assert result.answer == "Here $x[k]$ counts 87 floods [1]:\n\n$$\nn = 87\n$$"


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_django_reads_the_shared_cases_alike(case):
    assert normalize_math(case["written"]) == case["shown"]
    answer, citations = parse_citations(case["written"], PAPER)
    assert [c.marker for c in citations] == case["markers"]
    assert all(text in answer for text in case["protected"])


def test_an_overview_keeps_its_formulas_and_code():
    written = "Inputs lie in $x \\in [0,1]$ and $\\sqrt[20]{v}$ [p. 3].\n\n```\nif x[0] :\n    y  =  1\n```"
    answer, citations = parse_page_citations(written, PAPER)
    assert answer == written.replace("[p. 3]", "[3]")
    assert [c.marker for c in citations] == [3]


def test_a_vendors_marker_habit_is_not_applied_to_formulas():
    assert GroqDialect().normalize_citation_markers("In $[0,1]$ 【1†L1-L5】") == "In $[0,1]$ [1]"
    assert in_prose("", str.strip) == ""
