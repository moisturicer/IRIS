"""Formulas are asked for as LaTeX under agent-research-16 (IR-1438, ADR-049).

A recording model scripts every reply, so these tests show what the model is told
and what is delivered, never how a real model follows it.
"""

import dataclasses
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from ai.agent.executor import AgentExecutor  # noqa: E402
from ai.agent.prompts import DATED_INSTRUCTIONS, LATEX_INSTRUCTIONS, PROMPTS, REPAIR_FEEDBACK  # noqa: E402
from ai.agent.prompts import LATEX_REPAIR_FEEDBACK  # noqa: E402
from .test_ai_runtime_agent_loop_contract import PIN, PROFILES, call, context, handle, recording, reply, run, tools  # noqa: E402
from .test_ai_runtime_context_contract import RESERVES  # noqa: E402
from .test_ai_runtime_recent_contract import Dated  # noqa: E402

PIN_15 = dataclasses.replace(PIN, prompt_version="agent-research-15", tool_version="research-14")
PIN_16 = dataclasses.replace(PIN, prompt_version="agent-research-16", tool_version="research-14")
CITE = f"[{handle('P', 1)}]"
OLD_REPAIR = "use no other brackets"
NEW_REPAIR = "use no other square brackets outside formulas and code"


def answered(pin, *drafts):
    provider = recording(tools(call("a", "search", query="flood")), *(reply(d) for d in drafts))
    result = run(AgentExecutor(provider, pin, RESERVES, profiles=PROFILES).answer(
        "Which paper predicts floods?", Dated(), context()))
    return provider.requests, result


def system(request):
    [message] = [m for m in request["messages"] if m["role"] == "system"]
    return message["content"]


def test_agent_research_16_changes_only_the_formula_and_bracket_rules():
    assert PROMPTS[("agent-research-16", "research-14")] is LATEX_INSTRUCTIONS
    new = LATEX_INSTRUCTIONS
    formulas = new[new.index("Formulas in the text"):new.index("\n\nConversation.")]
    brackets = new[new.index("outside formulas and code"):new.index("Mark paper titles")]
    assert new.replace(formulas, "Formulas in the text were transcribed: describe them as read.").replace(
        brackets, "use no other brackets. ") == DATED_INSTRUCTIONS


def test_the_instructions_ask_for_latex_and_hold_no_contradicting_rule():
    assert "$...$ inside a sentence" in LATEX_INSTRUCTIONS
    assert "$$...$$ on lines of its own" in LATEX_INSTRUCTIONS
    assert "Square brackets are allowed inside formulas and code." in LATEX_INSTRUCTIONS
    assert "Keep citations outside formulas" in LATEX_INSTRUCTIONS
    assert "symbols and numbers as read" in LATEX_INSTRUCTIONS
    assert OLD_REPAIR not in LATEX_INSTRUCTIONS
    assert "describe them as read" not in LATEX_INSTRUCTIONS


def test_no_earlier_version_asks_for_latex():
    # Widened by IR-1440, IR-1156, IR-1444 and IR-1448, whose versions are built on agent-research-16.
    assert {pin for pin, text in PROMPTS.items() if "LaTeX" in text} == {
        ("agent-research-16", "research-14"), ("agent-research-17", "research-15"),
        ("agent-research-18", "research-15"), ("agent-research-19", "research-16"),
        ("agent-research-20", "research-16")}


@pytest.mark.parametrize("pin, instructions, rule, other", [
    (PIN_15, DATED_INSTRUCTIONS, OLD_REPAIR, NEW_REPAIR),
    (PIN_16, LATEX_INSTRUCTIONS, NEW_REPAIR, OLD_REPAIR + "."),
])
def test_a_run_finishes_on_the_text_it_is_pinned_to_repair_included(pin, instructions, rule, other):
    requests, result = answered(pin, "It predicted 87 floods [9].", f"It predicted 87 floods {CITE}.")
    assert result.answer == "It predicted 87 floods [1]."
    assert [system(r) for r in requests] == [instructions] * 3
    feedback = requests[-1]["messages"][-1]["content"]
    assert rule in feedback and other not in feedback


def test_both_versions_are_offered_the_same_tools():
    offered = [json.dumps(answered(pin, f"It predicted 87 floods {CITE}.")[0][0]["tools"]) for pin in (PIN_15, PIN_16)]
    assert offered[0] == offered[1]


def test_only_the_bracket_rule_of_the_repair_changes():
    assert {code for code in REPAIR_FEEDBACK if REPAIR_FEEDBACK[code] != LATEX_REPAIR_FEEDBACK[code]} == {
        "unknown_citation"}
    assert set(LATEX_REPAIR_FEEDBACK) == set(REPAIR_FEEDBACK)


def test_an_answer_written_as_asked_is_delivered_unchanged_without_a_repair():
    draft = (f"It predicted 87 floods for inputs $x \\in [0, 1]$ {CITE}:\n\n"
             "$$\ny = \\sqrt[3]{w[k]}\n$$\n\nHere `w[0]` is the first weight.")
    requests, result = answered(PIN_16, draft)
    assert len(requests) == 2
    assert result.answer == draft.replace(CITE, "[1]")
