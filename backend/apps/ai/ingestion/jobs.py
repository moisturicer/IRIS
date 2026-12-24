"""Claiming and completing a chunk-and-embed job: claim before spending, mark
complete after, so a redelivery returns."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.db import transaction

from .keys import ingestion_job_key
from .lifecycle import IngestionState

if TYPE_CHECKING:  # pragma: no cover - typing only
    from apps.ai.models import IngestionJob


@dataclass(frozen=True)
class JobClaim:
    """The result of claiming a key. When ``is_duplicate``, embed nothing."""

    job: "IngestionJob"
    is_duplicate: bool


def claim_ingestion_job(
    *, record_id: int, extraction_hash: str, strategy_id: str, space_id: int
) -> JobClaim:
    """Claim the job for these four parts.

    A failed job is reclaimed, or the record would never be indexed. Only a
    completed one is a duplicate.
    """
    from apps.ai.models import IngestionJob

    key = ingestion_job_key(
        record_id=record_id,
        extraction_hash=extraction_hash,
        strategy_id=strategy_id,
        space_id=space_id,
    )

    with transaction.atomic():
        job, created = IngestionJob.objects.select_for_update().get_or_create(
            idempotency_key=key,
            defaults={
                "record_id": record_id,
                "extraction_hash": extraction_hash,
                "strategy_id": strategy_id,
                "space_id": space_id,
            },
        )
        if created:
            return JobClaim(job=job, is_duplicate=False)

        if job.state == IngestionState.INDEXED:
            return JobClaim(job=job, is_duplicate=True)

        if job.state == IngestionState.FAILED:
            job.transition_to(IngestionState.EXTRACTED)
            job.save(update_fields=["state", "error", "updated_at"])

        return JobClaim(job=job, is_duplicate=False)


def complete_ingestion_job(job: "IngestionJob", *, content_hash: str) -> "IngestionJob":
    """Mark ``job`` indexed with the chunk set hash later runs compare against."""
    with transaction.atomic():
        if job.state == IngestionState.EXTRACTED:
            job.transition_to(IngestionState.CHUNKED)
        job.transition_to(IngestionState.INDEXED)
        job.content_hash = content_hash
        job.save(
            update_fields=[
                "state",
                "error",
                "content_hash",
                "completed_at",
                "updated_at",
            ]
        )
    return job
