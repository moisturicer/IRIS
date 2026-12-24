"""A made-up model for rehearsing UniLink's evaluation for free (IR-1457). It measures nothing.

It answers every prompt in the right form and copies real sentences, so the checks on
quotes run and the rating sheets have content.
"""

from __future__ import annotations

import json
import re

from apps.ai.providers.ports import LLMProvider
from apps.ai.unilink import prompts

from .unilink_run import MARK_SYSTEM

SAYS = "Made-up reason for a rehearsal"


def _first(text: str) -> str:
    """The first sentence, which is really in the text."""
    return re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]


def _last(text: str) -> str:
    return re.split(r"(?<=[.!?])\s", text.strip())[-1]


def _blocks(user: str) -> dict[str, str]:
    return {label: body for label, _, body in re.findall(r"BEGIN (.+) (\w+)\n(.*?)\nEND \1 \2", user, re.S)}


def _rows(block: str) -> list[dict]:
    return [json.loads(line) for line in block.splitlines() if line.startswith("{")]


class RehearsalModel(LLMProvider):
    model = "made-up"

    def generate(self, system: str, user: str) -> str:
        answers = {MARK_SYSTEM: self._mark, prompts.READ_SYSTEM: self._read, prompts.GAPS_SYSTEM: self._gaps,
                   prompts.EDIT_SYSTEM: self._edit, prompts.LINK_SYSTEM: self._links,
                   prompts.JUDGE_OFFERS_SYSTEM: self._judge, prompts.JUDGE_NEEDS_SYSTEM: self._judge}
        return json.dumps(answers.get(system, self._one_prompt)(user))

    def _mark(self, user):
        return {"named": False}

    def _one_prompt(self, user):
        ours, *theirs = [_first(text.split("\n\n", 1)[-1]) for text in
                         re.findall(r"<text>(.*?)</text>", user.partition("\n\nPAPERS\n")[0], re.S)]
        return {"offers": [{"type": "data", "what": "Made-up offer for a rehearsal", "quote": ours}],
                "gaps": [{"type": "data", "what": "Made-up gap for a rehearsal", "quote": ours, "question": "?"}],
                "teams": [{"number": i, "gap": 1, "reason": SAYS, "input_quote": ours, "their_quote": theirs[i - 1]}
                          for i in range(1, min(3, len(theirs)) + 1)],
                "papers": [{"number": 1, "reason": SAYS}]}

    def _read(self, user):
        text = _blocks(user)["TEXT"]
        return {"problem": "Made up", "problem_plain": "Made up", "stated_needs": [], "likely_offers": [], "open_ends": [],
                "offers": [{"type": "data", "what": "Made-up offer for a rehearsal", "quote": _first(text)}]}

    def _gaps(self, user):
        return {"usual_needs": [], "general_needs": [{"what": "Made-up general need"}], "requirements": [
            {"type": "data", "what": "Made-up gap for a rehearsal", "implied_by": _last(_blocks(user)["PLAN"]),
             "covered_by": None, "seen_in": []}]}

    def _edit(self, user):
        return {"usual": [], "general": [{"from": [1], "question": "Made-up question?"}],
                "gaps": [{"from": [0], "importance": "critical", "question": "Made-up question?",
                          "plain": "Made up", "ideal_offer": "Made-up offer for a rehearsal."}]}

    def _judge(self, user):
        """The first is full, the second partial and so asked about again, the rest none."""
        blocks = _blocks(user)
        side = "offer" if "THE OFFERS" in blocks else "need"
        [ours] = _rows(blocks["THE NEED" if side == "offer" else "THE OFFER"])
        verdicts = []
        for number, one in enumerate(_rows(blocks[f"THE {side.upper()}S"])):
            quotes = {"offer": ours["quote"], "need": ours["quote"], side: _first(one["text"])}
            verdicts.append({side: one[side], "coverage": ("full", "partial", "none")[min(number, 2)],
                             "need_quote": quotes["need"], "offer_quote": quotes["offer"], "reason": SAYS, "concern": ""})
        return {"verdicts": verdicts}

    def _links(self, user):
        blocks = _blocks(user)
        ours = _first(blocks["THE PROJECT"].split("\n\n", 1)[-1])
        return {"links": [
            {"paper": one["paper"], "label": "related" if number else "builds_on", "reason": SAYS,
             "paper_quote": _first(one["text"]), "project_quote": ours}
            for number, one in enumerate(_rows(blocks["THE PAPERS"]))]}
