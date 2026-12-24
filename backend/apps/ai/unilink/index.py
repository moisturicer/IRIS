"""Finding stored offers, needs and open ends, by word and by meaning (IR-1456).

Only main items are searched: a guess in "More to consider" never starts a match
(ADR-082 decision 4). A typed idea's items are never given a vector (decision 6);
the database refuses one too.

The callers choose which items may be searched. Nothing here checks who may read them.
"""

from __future__ import annotations

import hashlib
import logging
import re
from typing import Optional

from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db import transaction
from django.db.models import F, FloatField, Q, QuerySet, Value
from django.db.models.expressions import ExpressionWrapper
from django.utils import timezone
from pgvector.django import CosineDistance

from apps.ai.admission.errors import AdmissionDenied
from apps.ai.admission.scope import charged_to
from apps.ai.composition import composition_root
from apps.ai.indexing import _checked_space, _hold_space
from apps.ai.models.unilink import ProfileItem, ProfileItemEmbedding, StepState, WorkProfile
from apps.ai.policy import decision_for_proposal
from apps.ai.providers.ports import EmbeddingProvider
from apps.records.models import Record
from core.enums import PUBLICLY_VISIBLE_STATUSES

from .formats import MODEL_UNAVAILABLE, NO_LONGER_ALLOWED, StepFailed, denial, sending_while
from .quotes import find_quote
from .types import Work

logger = logging.getLogger(__name__)

STEP = "index"
CONFIG = "english"
#: Enough for any need and its imagined offer; it bounds the query, not the search.
MAX_QUERY_WORDS = 100


def item_text(item: ProfileItem) -> str:
    """What an item is found by: what it is, and the sentence it came from."""
    return f"{item.text}\n{item.quote}"


def own_words(record: Record) -> Work:
    """A Record's title and abstract as they may be sent and quoted: with no email address."""
    return Work(record.title, record.abstract or "").without_emails()


def main_items(kind: str) -> QuerySet:
    """Every finished reading's main items of one kind, whoever they belong to."""
    return ProfileItem.objects.filter(
        kind=kind, section=ProfileItem.Section.MAIN, profile__state=StepState.DONE)


# -- storing vectors -----------------------------------------------------------


@charged_to("ingestion")
def index_profile(profile_id: int, *, embedder: Optional[EmbeddingProvider] = None) -> int:
    """Give a Proposal's or paper's main items their vectors. Returns how many were written.

    Safe to repeat: an unchanged item is not paid for again. A typed idea's profile
    is left alone. Raises `StepFailed` if the vendor is out or the text may no longer
    be sent; the items can still be found by word.
    """
    profile = WorkProfile.objects.filter(
        pk=profile_id, state=StepState.DONE, submission__isnull=True).first()
    if profile is None:
        return 0
    embedder = embedder or composition_root().embedder()
    space = _checked_space(embedder)
    items = _without_a_vector(profile, space)
    if not items:
        return 0
    try:
        with sending_while(lambda: _may_be_sent(profile, items)):
            vectors = embedder.embed_documents([item_text(item) for item in items])
    except AdmissionDenied as exc:
        raise StepFailed(STEP, denial(exc.reason)) from exc
    except Exception as exc:
        if not composition_root().vendor_unavailable(exc):
            raise
        raise StepFailed(STEP, MODEL_UNAVAILABLE) from exc
    return _store(profile, space, items, vectors)


def index_missing(records: QuerySet, limit: int = 20) -> None:
    """Index these Proposals' or papers' readings that have none yet, as after an outage or a new space.

    Best effort: whatever is still missing is found by word.
    """
    space = _checked_space(composition_root().embedder())
    held = ProfileItemEmbedding.objects.filter(space=space).values("item_id")
    ids = records.values("pk")
    waiting = ProfileItem.objects.filter(
        Q(profile__proposal__in=ids) | Q(profile__paper__in=ids),
        section=ProfileItem.Section.MAIN, profile__state=StepState.DONE).exclude(pk__in=held)
    done = 0
    for profile_id in waiting.order_by("profile_id").values_list("profile_id", flat=True).distinct():
        if done == limit:
            return
        try:
            index_profile(profile_id)
            done += 1
        except StepFailed as exc:
            # One that may not be sent costs nothing, so it doesn't use up the limit.
            if exc.reason != NO_LONGER_ALLOWED:
                logger.warning("UniLink left some readings without vectors: %s", exc.reason)
                return


def _without_a_vector(profile: WorkProfile, space) -> list[ProfileItem]:
    held = dict(ProfileItemEmbedding.objects.filter(
        item__profile=profile, space=space).values_list("item_id", "source_hash"))
    items = profile.items.filter(section=ProfileItem.Section.MAIN)
    return [item for item in items if held.get(item.pk) != _digest(item)]


def _digest(item: ProfileItem) -> str:
    return hashlib.sha256(item_text(item).encode()).hexdigest()


def _may_be_sent(profile: WorkProfile, items: list[ProfileItem]) -> bool:
    record = Record.objects.select_related("record_type").filter(
        pk=profile.proposal_id or profile.paper_id).first()
    if record is None:
        return False
    if profile.paper_id:
        return (record.pipeline_status in PUBLICLY_VISIBLE_STATUSES
                and bool(composition_root().vendor_permits()(record)))
    # A sentence its owner has since removed isn't theirs to send any more.
    now = own_words(record)
    return decision_for_proposal(record).allowed and all(find_quote(item.quote, now.title, now.text) for item in items)


def _store(profile: WorkProfile, space, items: list[ProfileItem], vectors: list[list[float]]) -> int:
    with transaction.atomic():
        # A new reading or a removal takes this lock too, so no vector outlives its item.
        Record.objects.with_deleted().select_for_update(no_key=True).filter(
            pk=profile.proposal_id or profile.paper_id).first()
        if not _hold_space(space):
            return 0
        kept = set(ProfileItem.objects.filter(pk__in=[item.pk for item in items]).values_list("pk", flat=True))
        rows = [
            ProfileItemEmbedding(item=item, space=space, embedding=vector, source_hash=_digest(item),
                                 updated_at=timezone.now())
            for item, vector in zip(items, vectors, strict=True) if item.pk in kept
        ]
        ProfileItemEmbedding.objects.bulk_create(
            rows, update_conflicts=True, unique_fields=["item", "space"],
            update_fields=["embedding", "source_hash", "updated_at"])
    return len(rows)


# -- searching -----------------------------------------------------------------


def any_word(text: str) -> Optional[SearchQuery]:
    """A search for any of the first words of ``text``, or ``None`` if it has none."""
    words = list(dict.fromkeys(re.findall(r"\w+", text.lower())))[:MAX_QUERY_WORDS]
    return SearchQuery(" | ".join(words), search_type="raw", config=CONFIG) if words else None


def by_words(items: QuerySet, text: str, limit: int) -> list[int]:
    """Ids of the ``items`` that share words with ``text``, best first.

    Any shared word counts. Asking for all of them, as Ask IRIS does, would find
    nothing: a need and the offer that fills it are written by different teams.
    """
    query = any_word(text)
    if query is None:
        return []
    vector = SearchVector("text", "quote", config=CONFIG)
    return list(
        items.annotate(words=vector).filter(words=query)
        .annotate(rank=SearchRank(F("words"), query))
        .order_by("-rank", "pk").values_list("pk", flat=True)[:limit]
    )


def by_meaning(items: QuerySet, vector: list[float], space, limit: int) -> list[int]:
    """Ids of the ``items`` whose vectors are nearest to ``vector``, nearest first.

    Always compares every item. The approximate index looks at the nearest rows of
    any kind first and filters afterwards, so a few open Proposals among thousands
    of paper items could be missed. ``+ 0`` keeps the planner off it.
    """
    distance = ExpressionWrapper(CosineDistance("embedding", vector) + Value(0.0), output_field=FloatField())
    return list(
        ProfileItemEmbedding.objects.filter(space=space, item__in=items.order_by().values("pk"))
        .annotate(distance=distance).order_by("distance", "item_id")
        .values_list("item_id", flat=True)[:limit]
    )
