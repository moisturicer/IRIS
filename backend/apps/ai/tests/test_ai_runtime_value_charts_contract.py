"""Tables the page may draw, and charts typed with text characters (IR-1448, IR-1449, ADR-049).

A recording model scripts every reply, so these tests show what the model is told,
what is refused and what is stored, never how a real model answers.
"""

import dataclasses
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from ai.agent import typed_chart, value_chart  # noqa: E402
from ai.agent.executor import AgentExecutor  # noqa: E402
from ai.agent.prompts import ATTACHMENTS_INSTRUCTIONS, CHARTS_INSTRUCTIONS, PROMPTS  # noqa: E402
from ai.research.tools import PassageRef  # noqa: E402
from ai.runs.executor import Citation  # noqa: E402
from ai.runs.store import shown_facts  # noqa: E402
from .test_ai_runtime_agent_loop_contract import (  # noqa: E402
    PIN, PROFILES, call, context, handle, recording, reply, run, tools,
)
from .test_ai_runtime_context_contract import RESERVES  # noqa: E402
from .test_ai_runtime_recent_contract import Dated  # noqa: E402

PIN_19 = dataclasses.replace(PIN, prompt_version="agent-research-19", tool_version="research-16")
PIN_20 = dataclasses.replace(PIN_19, prompt_version="agent-research-20")
P1 = f"[{handle('P', 1)}]"
#: An invented passage, worded as a results section states several comparisons at once.
SPEEDUPS = (
    "At the lowest load, RiverNet predicts floods with speedups of 1.31× over GaugeOne and 1.47× over GaugeTwo. "
    "At the highest load these increase to 1.48× and 1.58×. Against DamWatch the speedup rises from 1.56× to 3.30×. "
    "Each run took 12ms on 40 gauges with GPT-4o and accuracy was 91.2% in 2019, 93.0% in 2020 and 95.5% in 2021. "
    "The dataset holds 1,024 storms.")
HEAD = "| Compared with | Lowest load | Highest load |\n|---|---:|---:|\n"
TABLE = HEAD + ("| GaugeOne {c} | 1.31× | 1.48× |\n| GaugeTwo {c} | 1.47× | 1.58× |\n| DamWatch {c} | 1.56× | 3.30× |")
BARS = "```text\nGaugeOne  1.31×  █████████████\nDamWatch  3.30×  █████████████████████\n```"
ASKED = "Reported speedups:\n\n"


class Speedups(Dated):
    def __init__(self):
        super().__init__()
        title, source, passage = self.papers[1]
        self.papers[1] = (title, source, PassageRef(passage.handle, 1, 9, "Results", SPEEDUPS, source))


def answered(pin, *drafts, research=True):
    first = [tools(call("a", "search", query="floods"))] if research else []
    provider = recording(*first, *(reply(d) for d in drafts))
    result = run(AgentExecutor(provider, pin, RESERVES, profiles=PROFILES).answer(
        "Chart the speedups", Speedups(), context()))
    return provider.requests, result


def charts(result):
    return [f for f in result.facts if f["kind"] == value_chart.KIND]


def chart(table, *passages):
    """The chart of one delivered table whose [n] cites the nth of `passages`."""
    cites = [Citation(record_id=1, quote=text, page=1, revision="r") for text in passages or (SPEEDUPS,)]
    found, _ = value_chart.read(table.replace("{c}", "[1]"), cites)
    return found[0] if found else None


def grid(*rows, head="| System | Speedup |"):
    return "\n".join([head, "|" + "---|" * (head.count("|") - 1), *rows])


# --- The new pin -------------------------------------------------------------

def test_agent_research_20_adds_one_paragraph_to_agent_research_19_and_no_tool():
    assert PROMPTS[("agent-research-20", "research-16")] is CHARTS_INSTRUCTIONS
    start = CHARTS_INSTRUCTIONS.index("Charts. The page can draw")
    end = CHARTS_INSTRUCTIONS.index("Papers. When the reader names a paper")
    assert CHARTS_INSTRUCTIONS[:start] + CHARTS_INSTRUCTIONS[end:] == ATTACHMENTS_INSTRUCTIONS
    assert value_chart.CHART_ONLY in CHARTS_INSTRUCTIONS[start:end]
    old, new = (answered(pin, f"It predicts floods {P1}.")[0][0]["tools"] for pin in (PIN_19, PIN_20))
    assert old == new


# --- Charts typed with text characters ------------------------------------------

@pytest.mark.parametrize("drawing", [
    BARS,
    "```\nJan | ████████████ 12\nFeb | ███████████████████ 19\n```",
    "```\nRESS\n0.8 ┤ ████████  ≈ 0.8\n0.0 ┼────────\n```",
    "```\nJan | ############ 12\nFeb | ################### 19\n```",
    "```\nJan: ==== 4\nFeb: ======= 7 ms\n```",
    "```\nJan 12 | ************\nFeb 19 | *******************\n```",
    "```\n3 ┤    ╭──\n2 ┤  ╭─╯\n1 ┼──╯\n```",
    "Speedups ▁▂▃▅▇ by load",
])
def test_a_drawing_is_recognised(drawing):
    assert len(typed_chart.drawings(f"Here it is.\n\n{drawing}\n\nDone.")) == 1


@pytest.mark.parametrize("text", [
    "```python\n# ==== 1\n# ==== 2\nif a == 1 or b == 2:\n    return 3 ** 2\n```",
    "```js\nreturn a === 1\nreturn b === 2\n```",
    "```\nsrc\n├── gauge.py\n└── river.py\n```",
    "```\n┌────┬────┐\n│ 12 │ 14 │\n├────┼────┤\n│ 15 │ 16 │\n└────┴────┘\n```",
    "```\n| System | Speedup |\n|--------|---------|\n| A | 1.3 |\n```",
    "#### 1. Setup\n\n***\n\n" + TABLE,
    "A single █ marks the end.",
])
def test_ordinary_code_trees_and_tables_are_no_drawing(text):
    assert typed_chart.drawings(text) == []
    assert typed_chart.without(text) == text


def test_a_draft_with_typed_bars_is_sent_back_and_the_table_is_delivered():
    requests, result = answered(PIN_20, f"{ASKED}{BARS}\n\nFrom the paper {P1}.", ASKED + TABLE.replace("{c}", P1))
    feedback = requests[-1]["messages"][-1]["content"]
    assert "draws a chart with text characters: 'GaugeOne 1.31× █" in feedback
    assert "as a table" in feedback
    assert result.answer == ASKED + TABLE.replace("{c}", "[1]")
    assert len(charts(result)) == 1


def test_bars_still_there_after_both_corrections_are_removed_and_said_so():
    draft = f"Speedups are stated {P1}.\n\n{BARS}\n\nThey rise with load {P1}."
    requests, result = answered(PIN_20, draft, draft, draft)
    assert len(requests) == 4
    assert result.answer == f"Speedups are stated [1].\n\n{typed_chart.REMOVED}\n\nThey rise with load [1]."


def test_a_question_answered_without_research_is_checked_too():
    _, result = answered(PIN_20, *[f"Invented sales:\n\n{BARS}"] * 3, research=False)
    assert "█" not in result.answer and typed_chart.REMOVED in result.answer


def test_an_earlier_pin_keeps_its_behaviour():
    draft = f"{BARS}\n\n{TABLE.replace('{c}', P1)}"
    requests, result = answered(PIN_19, draft)
    assert len(requests) == 2
    assert "█" in result.answer and not charts(result)


def test_bars_outside_code_go_and_the_words_stay():
    assert typed_chart.without("| Jan | ████ | 12 |") == f"| Jan | | 12 |\n\n{typed_chart.REMOVED}"


# --- Tables whose values are checked ----------------------------------------------

def test_a_checked_table_is_stored_with_its_answer():
    _, result = answered(PIN_20, ASKED + TABLE.replace("{c}", P1))
    [fact] = charts(result)
    assert fact == {
        "kind": "stated_values", "row_name": "Compared with", "columns": ["Lowest load", "Highest load"],
        "unit": "×", "chart_only": False, "rows": [
            {"label": "GaugeOne", "values": ["1.31", "1.48"], "citations": [1]},
            {"label": "GaugeTwo", "values": ["1.47", "1.58"], "citations": [1]},
            {"label": "DamWatch", "values": ["1.56", "3.30"], "citations": [1]}]}
    assert shown_facts([fact]) == [fact]


def test_the_reader_is_sent_only_the_named_keys():
    fact = chart(TABLE)
    leaky = {**fact, "secret": 1, "rows": [{**row, "secret": 1} for row in fact["rows"]]}
    assert shown_facts([leaky]) == [fact]


def test_two_rows_are_enough_when_they_hold_three_values():
    assert chart("| Load | Over GaugeOne | Over GaugeTwo |\n|---|---|---|\n"
                 "| Lowest load [1] | 1.31x | 1.47x |\n| Highest load [1] | 1.48x | 1.58x |")["unit"] == "×"
    assert chart(grid("| GaugeOne [1] | 1.31× |", "| GaugeTwo [1] | 1.47× |")) is None


@pytest.mark.parametrize("cell", ["1.31x", "1.31 ×", r"$1.31\times$", "**1.31×**", "1.31× [1]"])
def test_a_value_is_read_however_it_is_typed(cell):
    fact = chart(grid(f"| RiverNet vs. GaugeOne [1] | {cell} |", "| GaugeTwo [1] | 1.47× |", "| DamWatch [1] | 1.56× |"))
    assert fact["rows"][0]["values"] == ["1.31"] and fact["unit"] == "×"


@pytest.mark.parametrize("row, why", [
    ("| GaugeOne [1] | 1.32× |", "a value the passage does not state"),
    ("| GaugeOne | 1.31× |", "no citation in the row"),
    ("| GaugeOne [7] | 1.31× |", "a citation of nothing"),
    ("| CreekBox [1] | 1.31× |", "a name the passage does not use"),
    ("| GaugeOne [1] | ≈1.31× |", "an estimate"),
    ("| GaugeOne [1] | Read from Figure 3, approximately 1.31× |", "a value read off a figure"),
    ("| GaugeOne [1] | — |", "a missing value"),
    ("| GaugeOne [1] | 1.31–1.48× |", "a range"),
    ("| GaugeOne [1] | 91.2% |", "another unit"),
    ("| GaugeOne [1] | `1.31×` and more |", "words in the cell"),
])
def test_one_failing_row_leaves_the_table_a_table(row, why):
    good = ["| GaugeTwo [1] | 1.47× |", "| DamWatch [1] | 1.56× |"]
    assert chart(grid("| GaugeOne [1] | 1.31× |", *good)), "the same table with a good row is drawn"
    assert chart(grid(row, *good)) is None, why


def test_a_row_is_checked_against_its_own_citation_only():
    table = grid("| GaugeOne [1] | 1.31× |", "| GaugeTwo [2] | 1.47× |", "| DamWatch [1] | 1.56× |")
    assert chart(table, SPEEDUPS, SPEEDUPS)
    assert chart(table, SPEEDUPS, "GaugeTwo was not timed.") is None


@pytest.mark.parametrize("passage, drawn", [
    ("Alpha 12ms, Beta 15 ms, Gamma 1,024 ms", True),
    ("Latency (ms): Alpha 12, Beta 15, Gamma 1024", True),
    ("Alpha 12 s, Beta 15 s, Gamma 1024 s", False),
    ("Alpha-12, Beta 15, Gamma 1024", False),
    ("Alpha 12.5, Beta 15, Gamma 1024", False),
])
def test_a_passage_states_a_value_with_its_unit_attached_apart_or_in_a_heading(passage, drawn):
    table = grid("| Alpha [1] | 12 |", "| Beta [1] | 15 |", "| Gamma [1] | 1,024 |", head="| Method | Latency (ms) |")
    assert bool(chart(table, passage)) is drawn


@pytest.mark.parametrize("head, first, second, drawn", [
    ("| Method | Time (ms) | Speedup |", "12", "15", False),
    ("| Method | Time | Storms |", "12", "15", False),
    ("| Method | F1 | Recall |", "0.12", "0.15", True),
    ("| Method | F1 (%) | Recall (%) |", "12", "15", True),
])
def test_several_columns_need_one_stated_unit_or_shares_of_one(head, first, second, drawn):
    passage = "Alpha 12 and 15, Beta 12 and 15. Alpha 0.12 and 0.15, Beta 0.12 and 0.15."
    table = grid(f"| Alpha [1] | {first} | {second} |", f"| Beta [1] | {first} | {second} |", head=head)
    assert bool(chart(table, passage)) is drawn


def test_a_unitless_column_that_names_no_measure_is_not_drawn():
    rows = ("| Storms [1] | 1,024 |", "| Gauges [1] | 40 |", "| Lowest [1] | 1.31 |")
    assert chart(grid(*rows, head="| Detail | Value |")) is None


def test_years_and_increasing_rows_carry_their_position():
    years = grid("| 2019 [1] | 91.2% |", "| 2020 [1] | 93.0% |", "| 2021 [1] | 95.5% |", head="| Year | Accuracy |")
    assert [row["at"] for row in chart(years)["rows"]] == ["2019", "2020", "2021"]
    assert "at" not in chart(TABLE)["rows"][0]


def test_sizes_outside_the_limits_stay_tables():
    text = " ".join(f"System{n} 1.{n:02}×" for n in range(20))
    rows = [f"| System{n} [1] | 1.{n:02}× |" for n in range(13)]
    assert chart(grid(*rows[:12]), text) and chart(grid(*rows), text) is None
    wide = "| A | B | C | D | E |"
    assert chart(grid(*[f"| System{n} [1] |" + f" 1.{n:02}× |" * 4 for n in range(3)], head=wide), text) is None
    assert chart(grid(rows[0], rows[0], rows[1]), text) is None, "two rows with one name"


def test_a_citation_column_belongs_to_its_row_and_code_and_lists_are_not_tables():
    assert chart(grid("| GaugeOne | 1.31× | [1] |", "| GaugeTwo | 1.47× | [1] |", "| DamWatch | 1.56× | [1] |",
                      head="| System | Speedup | Source |"))["columns"] == ["Speedup"]
    assert chart(f"```\n{TABLE}\n```") is None
    assert chart("> " + TABLE.replace("\n", "\n> ")) is None


def test_at_most_two_charts_and_the_one_asked_for_alone_is_among_them():
    cites = [Citation(record_id=1, quote=SPEEDUPS, page=1, revision="r")]
    answer = "\n\n".join([TABLE.replace("{c}", "[1]")] * 3)
    assert [c["chart_only"] for c in value_chart.read(answer, cites)[0]] == [False, False]
    assert [c["chart_only"] for c in value_chart.read(answer, cites, frozenset({2}))[0]] == [False, True]


# --- Only the chart -----------------------------------------------------------------

def test_a_chart_asked_for_alone_keeps_its_table_in_the_answer():
    _, result = answered(PIN_20, f"{ASKED}<!-- chart only -->\n{TABLE.replace('{c}', P1)}")
    assert result.answer == ASKED + TABLE.replace("{c}", "[1]")
    assert charts(result)[0]["chart_only"] is True


def test_a_chart_asked_for_alone_that_fails_its_check_is_a_table_and_says_so():
    # The bad unit fails only the chart's check: 1.31 is stated in the passage.
    draft = f"{ASKED}<!-- Chart only -->\n\n{TABLE.replace('{c}', P1).replace('1.31×', '1.31%')}"
    _, result = answered(PIN_20, draft)
    assert "<!--" not in result.answer and "| GaugeOne [1] | 1.31% |" in result.answer
    assert result.answer.endswith(value_chart.NOT_DRAWN) and not charts(result)


def test_the_mark_marks_only_the_table_just_below_it_and_never_reaches_the_reader():
    text = f"<!-- chart only -->\n\nWords.\n\n{TABLE}\n\n`<!-- chart only -->`"
    kept, alone = value_chart.unmarked(text)
    assert not alone and kept == f"Words.\n\n{TABLE}\n\n`<!-- chart only -->`"
    assert value_chart.unmarked(TABLE) == (TABLE, frozenset())
