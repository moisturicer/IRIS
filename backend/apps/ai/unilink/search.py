"""Finding who has what a text needs, and who needs what it offers (IR-1456).

Only other teams' open Proposals are searched. A published paper never fills a need
(ADR-082 decision 1), and the asker's own and co-owned Proposals are left out.

Access is read again before every send and never remembered, so a Proposal that
closes part way drops out of the search instead of ending it.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from typing import Callable, Iterable, Optional, Protocol, Sequence, TypeVar

from django.contrib.auth import get_user_model
from django.db.models import QuerySet

from apps.ai.admission.errors import AdmissionDenied
from apps.ai.composition import composition_root
from apps.ai.grants.reads import open_proposals
from apps.ai.indexing import _checked_space
from apps.ai.models.unilink import ProfileItem, WorkProfile
from apps.ai.retrieval.fusion import fuse_by_rank
from apps.records.models import Record, RecordOwner

from .formats import NO_LONGER_ALLOWED, StepFailed, denial, sending_while
from .index import by_meaning, by_words, main_items, own_words
from .quotes import find_quote

logger = logging.getLogger(__name__)

T = TypeVar("T")
F = TypeVar("F")

STEP = "search"
#: The most candidates one need or offer may have, and how many of them are judged.
MAX_CANDIDATES = 50
MAX_JUDGED = 8

Kind = ProfileItem.Kind


@dataclass(frozen=True)
class Found:
    """Another team's offer or need, with that team's own title and abstract as they are now."""

    item_id: int
    proposal_id: int
    what: str
    quote: str
    title: str
    abstract: str
    #: Both Areas are known and differ. An unknown Area is never called another field.
    other_field: bool = False


@dataclass(frozen=True)
class SearchResult:
    """What each stage of one search returned, best first."""

    words: tuple[int, ...] = ()
    meaning: tuple[int, ...] = ()
    merged: tuple[Found, ...] = ()
    ranked: tuple[Found, ...] = ()

    @property
    def best(self) -> tuple[Found, ...]:
        """The ones to judge."""
        return self.ranked[:MAX_JUDGED]


class OtherTeams:
    """Other teams' open Proposals, as one reader may use them right now."""

    def __init__(self, reader_id: int, profile: WorkProfile) -> None:
        self._reader_id = reader_id
        self._own_id = profile.proposal_id
        own = Record.objects.filter(pk=profile.proposal_id).first() if profile.proposal_id else None
        self._field = own.classification_id if own else None

    def proposals(self) -> QuerySet:
        reader = get_user_model().objects.filter(pk=self._reader_id).first()
        if reader is None:
            return Record.objects.none()
        found = open_proposals(reader).exclude(owners__user=reader).exclude(added_by=reader)
        if self._own_id is not None:
            team = RecordOwner.objects.filter(record_id=self._own_id).values("user_id")
            found = found.exclude(pk=self._own_id).exclude(owners__user__in=team)
        return found

    def items(self, kind: str) -> QuerySet:
        return main_items(kind).filter(profile__proposal__in=self.proposals().values("pk"))

    def load(self, item_ids: Sequence[int]) -> tuple[Found, ...]:
        """These items in the order given, without any whose Proposal can't be used."""
        items = ProfileItem.objects.in_bulk(item_ids)
        rows = dict(ProfileItem.objects.filter(pk__in=item_ids).values_list("pk", "profile__proposal_id"))
        return self.still_open(
            Found(pk, rows[pk], items[pk].text, items[pk].quote, "", "")
            for pk in item_ids if rows.get(pk) is not None)

    def still_open(self, found: Iterable[Found]) -> tuple[Found, ...]:
        """``found`` read again: closed Proposals and removed sentences gone, texts as they are now."""
        found = tuple(found)
        records = self.proposals().in_bulk({one.proposal_id for one in found})
        now = (self._as_it_is(one, records.get(one.proposal_id)) for one in found)
        return tuple(one for one in now if one is not None)

    def _as_it_is(self, one: Found, record: Optional[Record]) -> Optional[Found]:
        if record is None:
            return None
        work = own_words(record)
        if find_quote(one.quote, work.title, work.text) is None:
            return None
        known = self._field is not None and record.classification_id is not None
        return replace(one, title=work.title, abstract=work.text,
                       other_field=known and record.classification_id != self._field)


class Source(Protocol[F]):
    """Where found texts come from: `OtherTeams`, or `papers.Papers`."""

    def still_open(self, found: Iterable[F]) -> tuple[F, ...]:
        """``found`` as it is now, without anything that may no longer be used."""


def send_with_open(
    found: Sequence[F], teams: Source[F], allowed: Callable[[], bool], send: Callable[[tuple[F, ...]], T],
) -> tuple[tuple[F, ...], Optional[T]]:
    """``send`` the texts that are open, and which those were.

    If one closes or changes before the request leaves, it is sent again without it.
    If ``allowed`` ends, the asker's own text may no longer be sent, and that ends the run.
    """
    while True:
        found = teams.still_open(found)
        if not found:
            return (), None
        try:
            with sending_while(lambda: allowed() and teams.still_open(found) == found):
                return found, send(found)
        except (AdmissionDenied, StepFailed) as exc:
            if exc.reason != NO_LONGER_ALLOWED or not allowed():
                raise


def ask_about(step: str, found, source, allowed: Callable[[], bool], ask: Callable) -> list:
    """`send_with_open` for a model's step: any refusal ends it as `StepFailed`."""
    try:
        return send_with_open(found, source, allowed, ask)[1] or []
    except AdmissionDenied as exc:
        raise StepFailed(step, denial(exc.reason)) from exc


def give_up_or_raise(exc: Exception) -> None:
    """Return if the search can go on without the vendor. Its text is never logged."""
    if isinstance(exc, AdmissionDenied):
        if exc.reason == NO_LONGER_ALLOWED:
            raise StepFailed(STEP, NO_LONGER_ALLOWED) from exc
    elif not composition_root().vendor_unavailable(exc):
        raise exc
    logger.warning("UniLink search goes on without the vendor: %s", type(exc).__name__)


class Searcher:
    """The searches of one run. After Voyage fails once, the rest go by keyword."""

    def __init__(self, teams: OtherTeams, *, allowed: Callable[[], bool]) -> None:
        self._teams, self._allowed = teams, allowed
        self.meaning_failed = False
        self.reranking_failed = False

    def offers_for(self, need: ProfileItem) -> SearchResult:
        """Other teams' offers that might fill ``need``, looked up with its imagined ideal offer."""
        return self._search(
            self._teams.items(Kind.OFFER), words=f"{need.text} {need.ideal_offer}",
            meaning=need.ideal_offer or _described(need), asked=_described(need))

    def needs_for(self, offer: ProfileItem) -> SearchResult:
        """Other teams' needs that ``offer`` might fill."""
        said = _described(offer)
        return self._search(self._teams.items(Kind.NEED), words=said, meaning=said, asked=said)

    def _search(self, items: QuerySet, *, words: str, meaning: str, asked: str) -> SearchResult:
        by_word = by_words(items, words, MAX_CANDIDATES)
        near = self._near(items, meaning)
        merged = self._teams.load(fuse_by_rank((near, by_word), key=lambda pk: pk)[:MAX_CANDIDATES])
        return SearchResult(tuple(by_word), tuple(near), merged, self._reranked(asked, merged))

    def _near(self, items: QuerySet, text: str) -> list[int]:
        if self.meaning_failed or not items.exists():
            return []
        embedder = composition_root().embedder()
        space = _checked_space(embedder)
        try:
            with sending_while(self._allowed):
                vector = embedder.embed_query(text)
        except Exception as exc:
            give_up_or_raise(exc)
            self.meaning_failed = True
            return []
        return by_meaning(items, vector, space, MAX_CANDIDATES)

    def _reranked(self, asked: str, found: tuple[Found, ...]) -> tuple[Found, ...]:
        if self.reranking_failed or not found:
            return found
        reranker = composition_root().reranker()
        try:
            found, scores = send_with_open(
                found, self._teams, self._allowed,
                lambda sent: {one.index: one.score for one in reranker.rerank(asked, [_said(f) for f in sent])})
        except Exception as exc:
            give_up_or_raise(exc)
            self.reranking_failed = True
            return self._teams.still_open(found)
        order = sorted(range(len(found)), key=lambda n: (-scores[n], not found[n].other_field, n))
        return tuple(found[n] for n in order)


def _described(item: ProfileItem) -> str:
    return f"{item.text}. {item.quote}"


def _said(one: Found) -> str:
    return f"{one.what}. {one.quote}"
