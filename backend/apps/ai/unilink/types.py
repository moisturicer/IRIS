"""The values UniLink's reading and gap finding pass around (IR-1455)."""

from __future__ import annotations

import hashlib
import re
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
    type: Optional[ItemType] = None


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


# -- what goes in and what comes out, checked against the text ---------------


#: Someone may type one into an idea or an abstract.
_EMAIL = re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+")


@dataclass(frozen=True)
class Work:
    """The text being read: an idea, a proposal or a paper."""

    title: str
    text: str

    @property
    def text_hash(self) -> str:
        return hashlib.sha256(f"{self.title}\n\n{self.text}".encode()).hexdigest()

    def without_emails(self) -> Work:
        """What may be sent to a vendor: no one's email address is (IR-1454)."""
        return Work(*(_EMAIL.sub("[email]", part) for part in (self.title, self.text)))


@dataclass(frozen=True)
class Reading:
    """What a text says. Every item's quote is really in it."""

    problem: str
    problem_plain: str
    offers: tuple[QuotedItem, ...] = ()
    stated_needs: tuple[QuotedItem, ...] = ()
    #: Guesses, for the owner only ("More to consider").
    likely_offers: tuple[QuotedItem, ...] = ()
    open_ends: tuple[QuotedItem, ...] = ()
    #: Needs the model named without a type or a real quote, in its words only.
    unchecked_needs: tuple[str, ...] = ()
    #: Items left out: malformed, or a quote that isn't in the text.
    refused: int = 0


@dataclass(frozen=True)
class SimilarProject:
    number: int
    title: str
    #: What that project says it used, in its own words.
    text: str


class FoundBy(Enum):
    STATED = "stated"  # the authors say they lack it
    IMPLIED = "implied"  # the plan can't work without it
    SIMILAR = "similar"  # similar projects usually need it
    GENERAL = "general"  # most projects need it


@dataclass(frozen=True)
class Gap:
    """One main gap: a concrete thing, with the sentence that shows the need."""

    type: ItemType
    what: str
    quote: str
    importance: Importance
    question: str
    plain: str
    #: An imagined offer, used only to search. Never shown.
    ideal_offer: str
    found_by: FoundBy
    seen_in: tuple[int, ...] = ()


class Backing(Enum):
    SIMILAR_PROJECTS = "similar_projects"
    THIS_TEXT = "this_text"
    GENERAL = "general"  # nothing but the model's general knowledge


@dataclass(frozen=True)
class Consideration:
    """One idea in "More to consider", seen by the owner only."""

    what: str
    question: str
    #: ``None`` only with `FoundBy.GENERAL`.
    type: Optional[ItemType]
    found_by: FoundBy
    quote: Optional[str] = None
    seen_in: tuple[int, ...] = ()

    @property
    def backing(self) -> Backing:
        if self.seen_in:
            return Backing.SIMILAR_PROJECTS
        return Backing.THIS_TEXT if self.quote else Backing.GENERAL


@dataclass(frozen=True)
class GapReport:
    gaps: tuple[Gap, ...] = ()
    more_to_consider: tuple[Consideration, ...] = ()


# -- judging one need against an offer (IR-1456) ------------------------------


class Coverage(Enum):
    """How far an offer fills a need."""

    FULL = "full"
    PARTIAL = "partial"
    NONE = "none"


@dataclass(frozen=True)
class Verdict:
    """One rating. Never full or partial without a quote really in each text."""

    coverage: Coverage = Coverage.NONE
    need_quote: str = ""
    offer_quote: str = ""
    reason: str = ""
    concern: str = ""


# -- relating a project to a published paper (IR-1456) ------------------------


class Relation(Enum):
    BUILDS_ON = "builds_on"
    RELATED = "related"
    NONE = "none"


@dataclass(frozen=True)
class Link:
    """How a project relates to one paper."""

    relation: Relation = Relation.NONE
    project_quote: str = ""
    paper_quote: str = ""
    reason: str = ""
