"""Research bounds and the run allowance's answer reserve (IR-728, ADR-049 §12, §14, §16).

Gathering stops while the final answer and one repair still fit. Every
bound is required; none here is a production value.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, fields
from typing import Mapping, Optional

from ai.admission.limits import Price, micros
from ai.runs.config import DEPTHS


@dataclass(frozen=True)
class Bounds:
    #: Model turns that may gather evidence.
    max_steps: int
    max_tool_calls: int
    #: Consecutive gathering turns that found nothing new.
    max_no_progress: int
    #: Time held back for the final answer and one repair.
    final_seconds: float
    #: Earlier Turns carried into the Conversation.
    history_turns: int

    def __post_init__(self):
        for f in fields(self):
            value = getattr(self, f.name)
            if f.name == "history_turns" and value == 0:
                continue
            if not (isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0):
                raise ValueError(f"bound {f.name} must be positive")


def profiles(by_depth: Mapping[str, Bounds]) -> dict[str, Bounds]:
    """One configured profile per depth; "deep" is the more thorough one."""
    if set(by_depth) != set(DEPTHS):
        raise ValueError(f"profiles are required for exactly {', '.join(DEPTHS)}")
    return dict(by_depth)


class Budget:
    """What the run has spent and whether planned requests still fit its allowance."""

    def __init__(self, allowance: Mapping, price: Optional[Price]):
        self.max_input = int(allowance["max_input_tokens"])
        self.max_output = int(allowance["max_output_tokens"])
        self.max_cost = micros(float(allowance["max_cost_usd"]))
        #: None bills nothing.
        self.price = price
        self.input = 0
        self.output = 0
        self.reported = 0
        #: Micro-dollars, each call at the price its own prompt size sets (IR-1447).
        self.cost = 0.0
        #: Physical attempts sent; admission enforces the allowance's count (IR-725).
        self.attempts = 0

    def restore(self, input_tokens: int = 0, output_tokens: int = 0, reported: int = 0,
                attempts: int = 0, cost_micros: int = 0) -> None:
        """Continue from what the run already spent, never below it (IR-724).

        ``cost_micros`` is the ledger's charge. Tokens alone are priced at the base price:
        a total over many calls says nothing of how long any one of them was (IR-1447).
        """
        self.input = max(self.input, int(input_tokens))
        self.output = max(self.output, int(output_tokens))
        self.reported = max(self.reported, int(reported))
        self.attempts = max(self.attempts, int(attempts))
        base = 0.0 if self.price is None else self.input * self.price.input + self.output * self.price.output
        self.cost = max(self.cost, float(cost_micros), base)

    def _cost(self, input_tokens: int, output_tokens: int) -> float:
        if self.price is None:
            return 0.0
        price = self.price.at(input_tokens)
        return input_tokens * price.input + output_tokens * price.output

    def spend(self, turn, estimated_input: int, cap: int) -> None:
        """Missing usage counts at its estimate and cap, never as zero."""
        self.attempts += 1
        used_in = estimated_input if turn.input_tokens is None else turn.input_tokens
        used_out = cap if turn.output_tokens is None else turn.output_tokens
        self.input += used_in
        self.output += used_out
        self.cost += self._cost(used_in, used_out)
        self.reported += (turn.input_tokens or 0) + (turn.output_tokens or 0)

    def fits(self, planned) -> bool:
        tokens_in = self.input + sum(i for i, _ in planned)
        tokens_out = self.output + sum(o for _, o in planned)
        if tokens_in > self.max_input or tokens_out > self.max_output:
            return False
        # Rounded first, so float noise cannot add a micro-dollar.
        return math.ceil(round(self.cost + sum(self._cost(i, o) for i, o in planned), 6)) <= self.max_cost

    def can_gather(self, occupancy: int, cap: int, reserves) -> bool:
        """This gathering turn, then a final answer and one repair after its result."""
        final = occupancy + cap + reserves.next_result_tokens
        return self.fits([(occupancy, cap), (final, cap), (final + cap + reserves.repair_tokens, cap)])

    def can_finish(self, occupancy: int, cap: int, reserves) -> bool:
        return self.fits([(occupancy, cap), (occupancy + cap + reserves.repair_tokens, cap)])
