"""The values UniLink's reading and gap finding pass around (IR-1455)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ItemType(Enum):
    """What one team can give another. A closed list: matching compares these."""

    DATA = "data"
    EQUIPMENT = "equipment"
    METHOD = "method"
    EXPERTISE = "expertise"
    ACCESS = "access"
    SOFTWARE = "software"
    CHANNEL = "channel"


class Importance(Enum):
    CRITICAL = "critical"
    HELPFUL = "helpful"


@dataclass(frozen=True)
class QuotedItem:
    """One offer, stated need or open end, and the sentence it came from."""

    type: ItemType
    what: str
    quote: str


# -- replies: what a model said, in the right shape but not yet checked ------


@dataclass(frozen=True)
class ReadReply:
    problem: str
    problem_plain: str
    offers: tuple[QuotedItem, ...] = ()
    stated_needs: tuple[QuotedItem, ...] = ()
    likely_offers: tuple[QuotedItem, ...] = ()
    open_ends: tuple[QuotedItem, ...] = ()
    #: What a left-out stated need said it was about, if it said so.
    unchecked_needs: tuple[str, ...] = ()
    #: Items left out for an unknown type or a missing part.
    malformed: int = 0


@dataclass(frozen=True)
class Requirement:
    #: ``None`` when the model named a type outside the list.
    type: Optional[ItemType]
    what: str
    implied_by: str
    covered_by: Optional[str] = None
    seen_in: tuple[int, ...] = ()


@dataclass(frozen=True)
class UsualNeed:
    what: str
    relates_to: str
    seen_in: tuple[int, ...] = ()


@dataclass(frozen=True)
class GeneralNeed:
    what: str


@dataclass(frozen=True)
class RequirementsReply:
    requirements: tuple[Requirement, ...] = ()
    usual_needs: tuple[UsualNeed, ...] = ()
    general_needs: tuple[GeneralNeed, ...] = ()


@dataclass(frozen=True)
class EditedGap:
    #: The numbers of the listed ideas this gap was made from.
    sources: tuple[int, ...]
    importance: Importance
    question: str
    plain: str
    ideal_offer: str


@dataclass(frozen=True)
class EditedIdea:
    sources: tuple[int, ...]
    question: str


@dataclass(frozen=True)
class EditReply:
    gaps: tuple[EditedGap, ...] = ()
    usual: tuple[EditedIdea, ...] = ()
    general: tuple[EditedIdea, ...] = ()
