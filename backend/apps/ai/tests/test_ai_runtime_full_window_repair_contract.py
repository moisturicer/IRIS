"""A draft that fails a check when no repair fits the window still reaches the reader (ADR-049 §15, §17).

Taken from seven cross-paper questions of the 2026-12-23 development run: each
ended `context_exhausted` after its draft was written, because the repair
request did not fit. A recording model scripts every reply.
"""

import dataclasses
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from ai.admission.limits import LongPrompt, Price  # noqa: E402
from ai.agent import assurance  # noqa: E402
from ai.agent.assurance import QUALIFIER  # noqa: E402
from ai.agent.tools import Investigation  # noqa: E402
from ai.runs.executor import Unavailable  # noqa: E402
from .test_ai_runtime_agent_loop_contract import (  # noqa: E402
    ALLOWANCE, Corpus, ask, call, context, handle, models, recording, reply, tools,
)
from .test_ai_runtime_context_contract import MILLION  # noqa: E402

CITE = f"[{handle('P', 1)}]"
#: One supported sentence, and one claiming a total no search can support.
DRAFT = f"It predicted 87 floods {CITE}. All papers use gauges {CITE}."
DELIVERED = f"It predicted 87 floods [1]. All papers use gauges [1]. {QUALIFIER}"
SEARCH = tools(call("a", "search", query="flood"))
WINDOW = dataclasses.replace(MILLION, context_tokens=60_000)


def filling(content):
    """A reply whose reasoning, resent with every later request, leaves the window no room."""
    said = reply(content)
    said["choices"][0]["message"]["reasoning_details"] = [{"type": "reasoning.encrypted", "data": "x" * 60_000}]
    return said


def asked(*replies):
    provider = recording(SEARCH, *replies)
    provider.capacities = {"scripted-model": WINDOW}
    result, corpus = ask(provider)
    return result, [m["phase"] for m in models(corpus)]


def test_a_draft_whose_repair_does_not_fit_the_window_is_delivered_with_its_claim_marked():
    result, phases = asked(filling(DRAFT), reply("Never sent."))
    assert result.answer == DELIVERED
    assert [c.record_id for c in result.citations] == [1]
    assert phases == ["gather", "gather"]


def test_the_repaired_draft_is_delivered_when_the_second_repair_does_not_fit():
    repaired = f"It predicted 87 floods {CITE}. Every paper uses gauges {CITE}."
    result, phases = asked(reply(DRAFT), filling(repaired), reply("Never sent."))
    assert result.answer == f"It predicted 87 floods [1]. Every paper uses gauges [1]. {QUALIFIER}"
    assert phases == ["gather", "gather", "repair"]


@pytest.mark.parametrize("tier, answer, phases", [
    (None, "It predicted 87 floods [1].", ["gather", "gather", "repair"]),
    (LongPrompt(50_000, 10.0, 10.0), DELIVERED, ["gather", "gather"]),
])
def test_a_repair_too_dear_at_the_long_prompt_price_keeps_the_draft(tier, answer, phases):
    # IR-1447: it fits the window either way; only its price differs.
    provider = recording(SEARCH, filling(DRAFT), reply(f"It predicted 87 floods {CITE}."))
    provider.capacities = {"scripted-model": MILLION}
    result, corpus = ask(provider, ctx=context(allowance={**ALLOWANCE, "max_cost_usd": 0.3}),
                         price=Price(1.0, 1.0, tier))
    assert result.answer == answer
    assert [m["phase"] for m in models(corpus)] == phases


def test_a_changed_source_still_fences_a_draft_whose_repair_does_not_fit():
    corpus = Corpus()

    def replaced(payload):
        corpus.replaced.add(1)
        return filling(DRAFT)

    provider = recording(SEARCH, replaced, reply("Never sent."))
    provider.capacities = {"scripted-model": WINDOW}
    with pytest.raises(Unavailable) as refused:
        ask(provider, corpus)
    assert refused.value.code == "source_changed"


# --- Saying a search is partial is not claiming it is complete -----------------------

@pytest.mark.parametrize("sentence", [
    "This is not a complete list.",
    "This may not be a complete list; other papers may match.",
    "This isn’t an exhaustive list.",
    "These are matches found, not an exhaustive list.",
    "These are examples rather than a complete list.",
    "I can't establish a complete list of papers.",
    "The passages I read do not establish whether this is a complete list.",
    "The passages do not establish whether there are others.",
    "I cannot say whether these are all the papers that match.",
    "I did not search every paper.",
    "The search did not cover all papers.",
    "I could not confirm that every paper was searched.",
])
def test_a_sentence_saying_the_search_is_partial_raises_no_finding(sentence):
    assert assurance.findings(sentence, searched()) == {}


@pytest.mark.parametrize("sentence", [
    "This is a complete list.",
    "All papers use gauges.",
    "There are papers on floods.",
    "I did not find an error, and all papers use gauges.",
    "I cannot confirm the dates, but all papers use gauges.",
    "The passages do not disagree: every paper uses gauges.",
    "It does not matter which is read since all papers use gauges.",
    "This is not just a complete list of the pond papers.",
    "The list is not short because it is a complete list.",
    "I could not find a paper outside this complete list.",
    "I cannot say this is wrong. All papers use gauges.",
])
def test_a_negative_elsewhere_in_the_sentence_does_not_excuse_a_completeness_claim(sentence):
    assert set(assurance.findings(sentence, searched())) == {"completeness_overclaim"}


def searched():
    """An investigation that read something, so its answer is checked."""
    return Investigation(None, reads=1)
