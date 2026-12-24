"""Choosing which teams to suggest. Plain arithmetic, no model (IR-1456, ADR-082 decision 2).

A full fill scores 1 and a partial one 0.5, doubled when the need is critical. The team
that fills the most is picked first, then the one that adds the most to what is still open.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Hashable, Sequence

from .types import Coverage

MAX_SUGGESTIONS = 3
_FILLS = {Coverage.FULL: 1.0, Coverage.PARTIAL: 0.5, Coverage.NONE: 0.0}
_CRITICAL = 2


@dataclass(frozen=True)
class Rated:
    """How well one team's offer fills one need, or one offer of ours fills a team's need."""

    team: Hashable
    need: Hashable
    offer: Hashable
    coverage: Coverage
    critical: bool = False
    other_field: bool = False

    @property
    def score(self) -> float:
        return _FILLS[self.coverage] * (_CRITICAL if self.critical else 1)


@dataclass
class Suggestion:
    """One team, with its best pair for each need."""

    team: Hashable
    other_field: bool = False
    #: They have what we need.
    they_offer: dict[Hashable, Rated] = field(default_factory=dict)
    #: They need what we have.
    they_need: dict[Hashable, Rated] = field(default_factory=dict)


def choose(
    they_offer: Sequence[Rated], they_need: Sequence[Rated] = (), limit: int = MAX_SUGGESTIONS,
) -> list[Suggestion]:
    """Up to ``limit`` teams, best first. Give the pairs in search order: it settles a full tie.

    Once nothing we need is still open, the places left go to teams that need what we
    offer, and then to other teams for a need already filled, in case the first says no.
    """
    waiting = _by_team(they_offer, they_need)
    filled: dict[Hashable, float] = {}
    chosen: list[Suggestion] = []

    def adds(team: Suggestion) -> float:
        return sum(max(0.0, pair.score - filled.get(need, 0.0)) for need, pair in team.they_offer.items())

    def place(team: Suggestion):
        gives, wants = _total(team.they_offer), _total(team.they_need)
        if adds(team):
            return (-adds(team), not team.other_field, -wants, -gives)
        return (0, -wants, -gives, not team.other_field)

    while waiting and len(chosen) < limit:
        # `min` keeps the first of equals, so the same pairs always give the same teams.
        best = min(waiting, key=place)
        waiting.remove(best)
        chosen.append(best)
        for need, pair in best.they_offer.items():
            filled[need] = max(filled.get(need, 0.0), pair.score)
    return chosen


def _total(pairs: dict[Hashable, Rated]) -> float:
    return sum(pair.score for pair in pairs.values())


def _by_team(they_offer: Sequence[Rated], they_need: Sequence[Rated]) -> list[Suggestion]:
    teams: dict[Hashable, Suggestion] = {}
    for name, pairs in (("they_offer", they_offer), ("they_need", they_need)):
        for pair in pairs:
            if pair.coverage is Coverage.NONE:
                continue
            team = teams.setdefault(pair.team, Suggestion(pair.team, pair.other_field))
            held = getattr(team, name)
            if pair.need not in held or pair.score > held[pair.need].score:
                held[pair.need] = pair
    return list(teams.values())
