"""A model that costs more past a prompt size is reserved, settled and budgeted at that price (IR-1447)."""

import json
from types import SimpleNamespace

import pytest

from ai.admission.ledger import _worst_cost
from ai.admission.limits import LongPrompt, NotConfigured, Price, read
from ai.agent.budget import Budget
from ai.agent.context import Reserves

from .test_agent_profile import AGENT

#: Haiku 5.5 as OpenRouter lists it, in US$ per million tokens.
HAIKU = {"input": 0.1, "output": 0.5, "long_prompt": {"from_tokens": 100_000, "input": 0.5, "output": 2.5}}
PRICE = Price(0.1, 0.5, LongPrompt(100_000, 0.5, 2.5))
ALLOWANCE = dict(max_attempts=14, max_input_tokens=10_000_000, max_output_tokens=1_000_000, max_cost_usd=1)


def limits(**prices):
    return read(SimpleNamespace(**{**AGENT, "AI_ADMISSION_PRICES": json.dumps(prices)}))


def test_a_long_prompt_price_reads_back_and_is_optional():
    prices = limits(haiku=HAIKU, flat={"input": 1, "output": 2}).prices
    assert prices["haiku"] == PRICE
    assert prices["flat"] == Price(1.0, 2.0) and prices["flat"].long_prompt is None


@pytest.mark.parametrize("entry", [
    {**HAIKU, "long_prompt": None},
    {**HAIKU, "long_prompt": {"input": 0.5, "output": 2.5}},
    {**HAIKU, "long_prompt": {"from_tokens": 0, "input": 0.5, "output": 2.5}},
    {**HAIKU, "long_prompt": {"from_tokens": 1.5, "input": 0.5, "output": 2.5}},
    {**HAIKU, "long_prompt": {"from_tokens": True, "input": 0.5, "output": 2.5}},
    {**HAIKU, "long_prompt": {"from_tokens": 100_000, "input": 0.5, "output": "NaN"}},
    # Below the base price it would reserve a long prompt under a short one.
    {**HAIKU, "long_prompt": {"from_tokens": 100_000, "input": 0.05, "output": 2.5}},
    {**HAIKU, "long_prompt": {"from_tokens": 100_000, "input": 0.5, "output": 0.1}},
    # A misspelled tier must not be priced flat in silence.
    {"input": 0.1, "output": 0.5, "long_promt": {"from_tokens": 100_000, "input": 0.5, "output": 2.5}},
])
def test_a_malformed_long_prompt_price_is_refused_and_names_the_model(entry):
    with pytest.raises(NotConfigured, match=r"AI_ADMISSION_PRICES\['haiku'\]"):
        limits(haiku=entry)


@pytest.mark.parametrize("tokens, output, micros", [
    (99_999, 8_000, 14_000),    # 9,999.9 + 4,000, rounded up
    (100_000, 8_000, 70_000),   # 50,000 + 20,000
    (253_500, 8_000, 146_750),  # the most the example window sends
])
def test_the_prompt_size_picks_the_price_of_both_input_and_output(tokens, output, micros):
    assert _worst_cost(limits(haiku=HAIKU), ("haiku",), tokens, output) == micros


def test_the_dearest_model_is_judged_at_this_prompt_size():
    # "flat" is dearer for a short prompt, "haiku" for a long one.
    both = limits(haiku=HAIKU, flat={"input": 0.2, "output": 1.0})
    assert _worst_cost(both, ("flat", "haiku"), 10_000, 0) == 2_000
    assert _worst_cost(both, ("flat", "haiku"), 200_000, 0) == 100_000


def test_each_call_is_budgeted_at_its_own_size_never_at_the_runs_total():
    budget = Budget({**ALLOWANCE, "max_cost_usd": 0.05}, PRICE)
    # 400,000 tokens over five calls of 80,000 are all short: US$0.04.
    assert budget.fits([(80_000, 0)] * 5)
    # One call of 101,000 costs US$0.0505.
    assert not budget.fits([(101_000, 0)])


def test_a_long_call_already_made_stays_charged_at_the_long_price():
    budget = Budget({**ALLOWANCE, "max_cost_usd": 0.1}, PRICE)
    budget.spend(SimpleNamespace(input_tokens=120_000, output_tokens=4_000), 0, 0)  # US$0.07
    assert budget.fits([(99_000, 0)]) and not budget.fits([(100_000, 0)])


def test_a_takeover_restores_what_the_ledger_charged():
    budget = Budget({**ALLOWANCE, "max_cost_usd": 0.1}, PRICE)
    budget.restore(120_000, 4_000, cost_micros=70_000)
    # A checkpoint holds tokens only and never lowers it.
    budget.restore(120_000, 4_000)
    assert budget.fits([(99_000, 0)]) and not budget.fits([(100_000, 0)])


def test_tokens_restored_without_a_cost_are_charged_at_the_base_price():
    budget = Budget({**ALLOWANCE, "max_cost_usd": 0.05}, PRICE)
    budget.restore(400_000, 0)  # US$0.04, over any number of calls
    assert budget.fits([(90_000, 0)]) and not budget.fits([(100_000, 0)])


def test_research_closes_before_a_long_answer_becomes_unaffordable():
    reserves = Reserves(output_tokens=4_000, reasoning_tokens=4_000, next_result_tokens=9_000, repair_tokens=1_500)
    # Three calls near 200 KB, each reserved at the long price, pass US$0.35.
    assert Budget({**ALLOWANCE, "max_cost_usd": 0.35}, Price(0.1, 0.5)).can_gather(200_000, 8_000, reserves)
    assert not Budget({**ALLOWANCE, "max_cost_usd": 0.35}, PRICE).can_gather(200_000, 8_000, reserves)
    assert Budget({**ALLOWANCE, "max_cost_usd": 0.60}, PRICE).can_gather(200_000, 8_000, reserves)
