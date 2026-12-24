"""Making an Embedding Space live, and refusing when it is not ready.

A half-indexed space answers confidently from half the corpus, and a chunk with no
vector does not score low, it does not exist. So promotion is separate from
backfill, and nothing promotes automatically.
"""

from __future__ import annotations

from dataclasses import dataclass



class PromotionRefused(Exception):
    """The space is not fully indexed, so it may not go live."""


@dataclass(frozen=True)
class Shortfall:
    record_id: int
    title: str
    missing: int
    total: int


def records_missing_vectors(space_id: int, *, limit: int = 0) -> list[Shortfall]:
    """Every record holding an active chunk with no vector in `space_id`, named so an
    operator can act.
    """
    from apps.records.models import Record

    from django.db.models import Count, Q

    queryset = (
        Record.objects.annotate(
            active_chunks=Count(
                "document_chunks",
                filter=Q(
                    document_chunks__chunk_set__is_active=True,
                    document_chunks__deleted_at__isnull=True,
                ),
                distinct=True,
            ),
            embedded_chunks=Count(
                "document_chunks",
                filter=Q(
                    document_chunks__chunk_set__is_active=True,
                    document_chunks__deleted_at__isnull=True,
                    document_chunks__embeddings__space_id=space_id,
                ),
                distinct=True,
            ),
        )
        .filter(active_chunks__gt=0)
        .order_by("pk")
    )

    shortfalls = [
        Shortfall(
            record_id=record.pk,
            title=record.title,
            missing=record.active_chunks - record.embedded_chunks,
            total=record.active_chunks,
        )
        for record in queryset
        if record.embedded_chunks < record.active_chunks
    ]
    return shortfalls[:limit] if limit else shortfalls


def promote(space, *, actor: str = "", provider_factory=None, verify_index: bool = True) -> None:
    """Make `space` the active one, retiring the previous one.

    Delegates to `space_activation`. The old space is retired, not deleted: deleting
    would cascade its vectors and the rollback target. Raises `PromotionRefused`,
    changing nothing.
    """
    from apps.ai.space_activation import activate_space, rollback_target

    target = rollback_target()
    kind = "rollback" if target is not None and target.pk == space.pk else "promote"
    activate_space(
        space.pk, kind=kind, actor=actor,
        provider_factory=provider_factory, verify_index=verify_index,
    )
    space.refresh_from_db()
