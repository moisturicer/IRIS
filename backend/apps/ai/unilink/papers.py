"""Published papers a project could build on (IR-1456, call 5, ADR-082 decision 11).

Kept apart from matching teams: a paper never fills a need. The model labels, and
code checks: "could build on" needs a real quote from both texts, or it is "related".
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial
from typing import Callable, Iterable, Optional, Sequence

from django.contrib.auth import get_user_model
from django.contrib.postgres.search import SearchRank
from django.db.models import F, QuerySet

from apps.ai.composition import composition_root
from apps.ai.grants.reads import research_records
from apps.ai.indexing import _checked_space
from apps.ai.models.unilink import ProfileItem
from apps.ai.providers.ports import LLMProvider
from apps.ai.retrieval.fusion import fuse_by_rank
from apps.ai.similarity import nearest_to
from apps.records.models import Record
from core.enums import PUBLICLY_VISIBLE_STATUSES, RecordTypeName

from .formats import ask, parse_links, sending_while
from .index import any_word, by_meaning, by_words, main_items, own_words
from .prompts import LINK_SYSTEM, link_prompt
from .quotes import find_quote
from .search import MAX_CANDIDATES, MAX_JUDGED, ask_about, give_up_or_raise
from .types import Link, Relation, Work

STEP = "papers"
MAX_PAPERS = 3
#: How much of a long typed text is searched with and sent.
PROJECT_CHARS = 20_000
#: Sentences sent from each paper's body, beside its abstract.
MAX_OPEN_ENDS = 8


@dataclass(frozen=True)
class Paper:
    """A published paper as it is now, with sentences saying what it leaves open."""

    record_id: int
    title: str
    abstract: str
    open_ends: tuple[str, ...] = ()


@dataclass(frozen=True)
class Linked:
    paper: Paper
    link: Link


class Papers:
    """The published papers one reader may open and the AI may read, right now."""

    def __init__(self, reader_id: int) -> None:
        self._reader_id = reader_id
        self._nearest_ends: dict[int, int] = {}

    def records(self) -> QuerySet:
        reader = get_user_model().objects.filter(pk=self._reader_id, is_active=True).first()
        if reader is None:
            return Record.objects.none()
        return (
            research_records(reader).filter(pipeline_status__in=PUBLICLY_VISIBLE_STATUSES)
            .exclude(record_type__name=RecordTypeName.PROPOSAL)
        )

    def closest(self, work: Work, *, allowed: Callable[[], bool], limit: int = MAX_JUDGED) -> tuple[Paper, ...]:
        """By what each paper is about and by what it leaves open. By shared words if Voyage is down."""
        text = f"{work.title}\n\n{work.text}"[:PROJECT_CHARS]
        if not self.records().exists():
            return ()
        ends = main_items(ProfileItem.Kind.OPEN_END).filter(profile__paper__in=self.records().values("pk"))
        near = self._by_meaning(ends, text, allowed)
        about, end_ids = near if near is not None else (self._by_words(text), by_words(ends, text, MAX_CANDIDATES))
        self._nearest_ends = {pk: place for place, pk in enumerate(end_ids)}
        paper_of = dict(ProfileItem.objects.filter(pk__in=end_ids).values_list("pk", "profile__paper_id"))
        leaves_open = [paper_of[pk] for pk in end_ids if pk in paper_of]
        merged = fuse_by_rank((about, leaves_open), key=lambda pk: pk)
        return self.still_open(Paper(pk, "", "") for pk in merged)[:limit]

    def _by_meaning(self, ends: QuerySet, text: str, allowed) -> Optional[tuple[list[int], list[int]]]:
        embedder = composition_root().embedder()
        space = _checked_space(embedder)
        try:
            with sending_while(allowed):
                vector = embedder.embed_query(text)
        except Exception as exc:
            give_up_or_raise(exc)
            return None
        about = nearest_to(vector, space, self.records(), MAX_CANDIDATES)
        return [one.record.pk for one in about], by_meaning(ends, vector, space, MAX_CANDIDATES)

    def _by_words(self, text: str) -> list[int]:
        query = any_word(text)
        if query is None:
            return []
        return list(
            self.records().filter(search_vector=query).annotate(rank=SearchRank(F("search_vector"), query))
            .order_by("-rank", "pk").values_list("pk", flat=True)[:MAX_CANDIDATES])

    def still_open(self, found: Iterable[Paper]) -> tuple[Paper, ...]:
        wanted = [one.record_id for one in found]
        permits = composition_root().vendor_permits()
        records = {pk: one for pk, one in self.records().in_bulk(wanted).items() if permits(one)}
        ends: dict[int, list[ProfileItem]] = {}
        for item in main_items(ProfileItem.Kind.OPEN_END).filter(
                profile__paper__in=list(records)).select_related("profile"):
            ends.setdefault(item.profile.paper_id, []).append(item)
        words = {pk: own_words(record) for pk, record in records.items()}
        return tuple(
            Paper(pk, words[pk].title, words[pk].text, self._sentences(ends.get(pk, ())))
            for pk in wanted if pk in words)

    def _sentences(self, items: Iterable[ProfileItem]) -> tuple[str, ...]:
        """The nearest to the project first. A paper says what is left at its end, so later ones win next."""
        far = len(self._nearest_ends)
        ordered = sorted(items, key=lambda one: (self._nearest_ends.get(one.pk, far), -one.position, one.pk))
        return tuple(dict.fromkeys(one.quote for one in ordered))[:MAX_OPEN_ENDS]


def relate(
    work: Work, found: Sequence[Paper], *, llm: LLMProvider, papers: Papers, allowed: Callable[[], bool],
) -> list[Linked]:
    """How ``work`` relates to each paper, ``none`` included, in one call. Raises `StepFailed`."""
    return ask_about(STEP, found, papers, allowed, partial(label, work, llm=llm, allowed=allowed))


def label(
    work: Work, found: Sequence[Paper], *, llm: LLMProvider, allowed: Callable[[], bool],
) -> list[Linked]:
    """The call itself, on plain values."""
    labels = {f"p{place}": one for place, one in enumerate(found, 1)}
    replies = ask(
        llm, STEP, LINK_SYSTEM,
        link_prompt(Work(work.title, work.text[:PROJECT_CHARS]), (
            {"paper": name, "title": one.title, "text": one.abstract, "leaves_open": one.open_ends}
            for name, one in labels.items())),
        partial(parse_links, labels=labels), allowed=allowed,
    )
    return [Linked(one, checked(replies.get(name, Link()), work, one)) for name, one in labels.items()]


def checked(link: Link, work: Work, paper: Paper) -> Link:
    """``link`` with its quotes tidied. "Could build on" without both becomes "related"."""
    if link.relation is Relation.NONE:
        return Link()
    ours = find_quote(link.project_quote, work.title, work.text) or ""
    theirs = find_quote(link.paper_quote, paper.title, paper.abstract, *paper.open_ends) or ""
    if link.relation is Relation.BUILDS_ON and not (ours and theirs):
        # Its reason argued for building on the paper, so it goes too.
        return Link(Relation.RELATED, ours, theirs)
    return replace(link, project_quote=ours, paper_quote=theirs)


def best_links(linked: Sequence[Linked], limit: int = MAX_PAPERS) -> list[Linked]:
    """Up to three: the ones it could build on first, each group closest first."""
    return [
        one for relation in (Relation.BUILDS_ON, Relation.RELATED)
        for one in linked if one.link.relation is relation
    ][:limit]
