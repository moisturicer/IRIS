"""Titles are checked as titles and quotations as quotations (IR-1156, ADR-049 §15).

A recording model scripts every reply, so these tests show what is refused, what
the model is told and what is delivered, never how a real model answers.
"""

import dataclasses
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from ai.agent import assurance  # noqa: E402
from ai.agent.assurance import QUALIFIER  # noqa: E402
from ai.agent.executor import AgentExecutor  # noqa: E402
from ai.agent.tools import Investigation  # noqa: E402
from ai.research.tools import PassageRef, Source  # noqa: E402
from .test_ai_runtime_agent_loop_contract import (  # noqa: E402
    FLOOD, PIN, POND, PROFILES, call, context, handle, recording, reply, run, tools,
)
from .test_ai_runtime_context_contract import RESERVES  # noqa: E402
from .test_ai_runtime_recent_contract import Dated  # noqa: E402

PIN_17 = dataclasses.replace(PIN, prompt_version="agent-research-17", tool_version="research-15")
PIN_18 = dataclasses.replace(PIN_17, prompt_version="agent-research-18")
P1, P2 = f"[{handle('P', 1)}]", f"[{handle('P', 2)}]"
#: A title of the proxy corpus, whose formula reads the same however it is typed.
FORMULA = r"Diverse Metallicities in Protoclusters at $z \sim 3.4$ detected by Deep Learning"


def read():
    """An investigation that read one passage of each of two papers."""
    source = Source(1, 11, "e1")
    return Investigation(None, reads=1, papers={1: (handle("R", 1), "Flood forecasting"), 3: (handle("R", 3), FORMULA)},
                         passages={handle("P", 1): PassageRef(handle("P", 1), 1, 4, "Methods", FLOOD, source),
                                   handle("P", 2): PassageRef(handle("P", 2), 2, 2, "Methods", POND, source)})


def answered(pin, *drafts):
    provider = recording(tools(call("a", "search", query="flood")), *(reply(d) for d in drafts))
    result = run(AgentExecutor(provider, pin, RESERVES, profiles=PROFILES).answer(
        "Which paper predicts floods?", Dated(), context()))
    return provider.requests, result


@pytest.mark.parametrize("draft", [
    f"Gauges \"fed a neural network\" {P1}.",
    f"Gauges “fed a Neural network.” {P1} Ponds were sampled weekly {P2}.",
    f"It says \"rainfall gauges … predicted 87 floods\" {P1}.",
    f"The paper calls this \"a neural network\" and the other \"brackish water\" {P1} {P2}.",
    f"Its *neural* network predicted floods {P1}.",
    f"«Flood forecasting» predicted floods {P1}.",
    f"The paper titled «Flood forecasting» predicted floods {P1}.",
    f"The paper titled \"Flood forecasting\" predicted floods {P1}.",
    f"«{FORMULA}» is another match.",
    r"«Diverse Metallicities in Protoclusters at z ~ 3.4 detected by Deep Learning» is another match.",
])
def test_a_correct_quotation_an_italic_phrase_and_a_known_title_raise_no_finding(draft):
    assert assurance.findings(draft, read()) == {}


@pytest.mark.parametrize("draft, quoted", [
    (f"Gauges \"fed a decision tree\" {P1}.", "fed a decision tree"),
    # Said by a passage this run read, but not by the one its sentence cites.
    (f"Gauges \"fed a neural network\" {P2}.", "fed a neural network"),
    (f"Gauges \"fed a neural network\". Ponds were sampled weekly {P2}.", "fed a neural network"),
    ("Gauges “fed a neural network”.", "fed a neural network"),
    # An omission keeps the order the source has, and a word is matched whole.
    (f"It says \"predicted 87 floods … rainfall gauges\" {P1}.", "predicted 87 floods … rainfall gauges"),
    (f"It says \"rain\" {P1}.", "rain"),
])
def test_quoted_words_that_no_passage_cited_beside_them_holds_are_refused_as_a_quotation(draft, quoted):
    assert assurance.findings(draft, read()) == {"unknown_quotation": [quoted]}


@pytest.mark.parametrize("draft, title", [
    (f"«A paper nobody read» predicted floods {P1}.", "A paper nobody read"),
    (f"The paper titled \"A paper nobody read\" predicted floods {P1}.", "A paper nobody read"),
    (f"«Diverse Metallicities in Protoclusters at $z \\sim 6.2$ detected by Deep Learning» predicted floods {P1}.",
     r"Diverse Metallicities in Protoclusters at $z \sim 6.2$ detected by Deep Learning"),
])
def test_a_title_the_run_never_saw_is_still_an_unknown_title(draft, title):
    found = assurance.findings(draft, read())
    assert found["unknown_title"] == [title] and "unknown_quotation" not in found


def test_a_correct_quotation_is_delivered_without_a_repair():
    requests, result = answered(PIN_18, f"Gauges \"fed a neural network\" {P1}.")
    assert len(requests) == 2
    assert result.answer == "Gauges \"fed a neural network\" [1]."


def test_a_correct_quotation_is_never_marked_beside_a_sentence_that_fails_every_repair():
    draft = f"Gauges \"fed a neural network\" {P1}. It says \"no gauge was used\" {P1}."
    _, result = answered(PIN_18, draft, draft, draft)
    assert result.answer == f"Gauges \"fed a neural network\" [1]. It says \"no gauge was used\" [1]. {QUALIFIER}"


def repair_text(pin):
    requests, _ = answered(pin, f"It says \"no gauge was used\" {P1}.", f"It predicted 87 floods {P1}.")
    return requests[-1]["messages"][-1]["content"]


def test_the_repair_says_to_quote_exactly_or_drop_the_marks_and_keep_correct_quotations():
    told = repair_text(PIN_18)
    assert "no gauge was used" in told
    assert "Quote the source exactly" in told and "drop the quotation marks" in told
    assert "Keep every quotation not listed here" in told
    assert "not titles of papers" not in told and "unknown_quotation" not in told


def test_an_earlier_pin_keeps_its_repair_text():
    told = repair_text(PIN_17)
    assert "These are not titles of papers you read: 'no gauge was used'." in told
    assert "quotation" not in told


def test_both_pins_open_with_the_same_instructions_and_tools():
    old, new = (answered(pin, f"It predicted 87 floods {P1}.")[0][0] for pin in (PIN_17, PIN_18))
    assert old["messages"] == new["messages"] and old["tools"] == new["tools"]
