import logging

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

logger = logging.getLogger(__name__)


def _send_to_ai_if_permitted(record_id: int) -> None:
    from apps.ai.indexing import default_permits
    from apps.ai.overview.service import overview_for
    from apps.records.models import Record

    from apps.documents.sources import read_awaiting

    record = Record.objects.get(pk=record_id)
    if default_permits(record):
        read_awaiting(record_id)
        index_record.delay(record_id)
        overview_for(record, retry=True)


def send_to_ai_on_commit(record_id: int) -> None:
    """Once this transaction commits, send a paper on to the AI if the gate allows.

    For an act that may have just opened the gate. The paper's upload was refused
    while it was a draft with no answer and no consent, and a refused paper is
    never tried again, so without this it would stay out of Ask IRIS, with its AI
    Overview stuck on the "unavailable" stored at upload (ADR-052 §Consequences).
    Both are safe to repeat: indexing embeds only what is missing, and an overview
    that is ready or generating stays as it is.

    ``robust``: the act has committed by then, so a broker outage must not turn it
    into an error for the person who just did it.
    """
    transaction.on_commit(lambda: _send_to_ai_if_permitted(record_id), robust=True)


def _claim_job(task, record_id: int):
    """Mark this record's newest ``EmbeddingJob`` running, if it has one.

    Optional by design: a job row exists when a person asked for indexing
    through the API, and does not when a backfill or a chunking run queued
    the work itself. The task must do the same thing either way.
    """
    from apps.ai.models import EmbeddingJob

    job = (
        EmbeddingJob.objects.filter(record_id=record_id)
        .order_by("-created_at")
        .first()
    )
    if job:
        job.status = "running"
        job.celery_task_id = task.request.id
        job.save(update_fields=["status", "celery_task_id"])
    return job


def _finish_job(job, outcome) -> None:
    """Close a job out, recording a policy refusal as a refusal.

    A refused record is not a failure to retry — the gate will say the same
    thing in sixty seconds — but it is not a success either, and a job that
    reported ``done`` on it would leave an unindexed record looking indexed.
    """
    if not job:
        return
    if outcome.refused:
        job.status = "failed"
        job.error = outcome.reason
        job.save(update_fields=["status", "error"])
        return
    job.status = "done"
    job.completed_at = timezone.now()
    job.save(update_fields=["status", "completed_at"])


def _fail_job(job, exc: Exception) -> None:
    if not job:
        return
    job.status = "failed"
    job.error = str(exc)
    job.save(update_fields=["status", "error"])


@shared_task(bind=True, max_retries=3)
def embed_record(self, record_id: int, *, skip_existing: bool = False):
    """Embed a record's title and abstract in-process (ADR-024).

    The gateway hop this used to make is gone: it posted to a route the
    gateway never registered, at an endpoint that returns no vector field, so
    it had never once produced a vector. ``apps.ai.indexing`` owns the work
    now and this task owns only the bookkeeping around it.
    """
    from apps.ai.indexing import embed_record_summary

    job = _claim_job(self, record_id)
    try:
        outcome = embed_record_summary(record_id, skip_existing=skip_existing)
    except Exception as exc:
        _fail_job(job, exc)
        raise self.retry(exc=exc, countdown=60)

    _finish_job(job, outcome)
    return outcome.as_dict()


@shared_task(bind=True, max_retries=3)
def embed_chunk_set(self, record_id: int, *, force: bool = False, chunk_set_id=None, source_revision=None):
    """Embed the chunks of a record's active chunk set (IR-281).

    Separate from ``embed_record`` rather than folded into it: they write
    different tables, serve different stages of ADR-013's two-stage
    retrieval, and fail for different reasons. A record whose summary
    embedded fine and whose chunks did not is a state an operator needs to be
    able to see, and one task reporting one status cannot show it.
    """
    from apps.ai.indexing import embed_active_chunk_set

    if chunk_set_id is not None:
        from apps.ai.models import ChunkSet
        if not ChunkSet.objects.filter(pk=chunk_set_id, record_id=record_id, is_active=True,
                                       source_revision=source_revision).exists():
            return None

    try:
        pinned = {"chunk_set_id": chunk_set_id, "source_revision": source_revision} if chunk_set_id is not None else {}
        outcome = embed_active_chunk_set(record_id, force=force, **pinned)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

    return outcome.as_dict()


@shared_task(bind=True, max_retries=3)
def build_embedding_space(
    self, space_id: int, *, max_records: int = 0, token_budget: int = 0
):
    """One bounded slice of a pending Embedding Space build (IR-752).

    Redelivery and retry are safe by construction: the slice embeds only what
    the space still owes, so a duplicate delivery costs queries, and a worker
    holding a record makes the other skip it. An admission refusal or a bound
    ends the slice normally -- the report says why -- rather than retrying into
    the same ledger. Nothing here can activate a space.
    """
    from apps.ai.space_build import BuildRefused, build_pending_space

    try:
        report = build_pending_space(
            space_id, max_records=max_records, token_budget=token_budget
        )
    except BuildRefused:
        raise
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)
    return report.as_dict()


@shared_task(bind=True, max_retries=3, ignore_result=True)
def describe_extraction_figures(self, extraction_id: int, source_revision=None):
    """Describe a read's Figures for retrieval, then re-chunk (IR-852).
    A retry resends only the Figures still undescribed."""
    from apps.ai.figure_descriptions import DescriptionsOwed, describe_figures

    try:
        describe_figures(extraction_id, source_revision)
    except DescriptionsOwed as exc:
        raise self.retry(exc=exc, countdown=300 * (self.request.retries + 1))


@shared_task(bind=True, max_retries=3, ignore_result=True)
def transcribe_extraction_formulas(self, extraction_id: int, source_revision=None):
    """Transcribe a read's Formula crops to LaTeX (IR-1102).
    A retry resends only the formulas no reply was read for."""
    from apps.ai.formula_transcriptions import TranscriptionsOwed, transcribe_formulas

    try:
        transcribe_formulas(extraction_id, source_revision)
    except TranscriptionsOwed as exc:
        raise self.retry(exc=exc, countdown=300 * (self.request.retries + 1))


@shared_task(bind=True, max_retries=2)
def generate_record_overview(
    self, record_id: int, chunk_set_id: int, content_hash: str, prompt_version: int
):
    """Generate the record's whole-paper overview away from the HTTP request."""
    from apps.ai.models import RecordOverview
    from apps.ai.overview.service import generate_overview

    try:
        generate_overview(record_id, chunk_set_id, content_hash, prompt_version)
    except Exception as exc:
        if self.request.retries >= self.max_retries:
            RecordOverview.objects.filter(
                record_id=record_id,
                state="generating",
                content_hash=content_hash,
                prompt_version=prompt_version,
            ).update(state="unavailable")
            raise
        raise self.retry(exc=exc, countdown=60)


@shared_task
def generate_paper_brief(brief_id: int, claim: str):
    """Read a claimed paper on the Overview's existing background queue."""
    from apps.ai.briefs.service import generate_brief

    generate_brief(brief_id, claim)


@shared_task(bind=True, max_retries=5)
def build_work_profile(self, record_id: int):
    """Read one open Proposal or published paper for UniLink (IR-1455)."""
    from apps.ai.admission import scope
    from apps.ai.unilink.profiles import Outcome, build

    # Retries keep the id, so they share one spending limit.
    with scope.run(scope.new_run(f"unilink-profile:{self.request.id}")):
        result = build(record_id)
    if result.try_later and self.request.retries < self.max_retries:
        raise self.retry(countdown=60 * 2 ** self.request.retries)
    if result.outcome in (Outcome.SAVED, Outcome.UNCHANGED):
        index_work_profile.delay(record_id)
        match_open_proposal.delay(record_id)
    return {"record_id": record_id, "outcome": result.outcome.value, "reason": result.reason}


@shared_task(bind=True, max_retries=3)
def index_record(self, record_id: int, *, force: bool = False):
    """Both halves of one record's indexing, under one job (IR-282).

    The backfill's unit of work. Summary and chunk vectors are separate
    tasks for the day-to-day paths, because they are triggered by different
    events; a corpus run is the one caller for which "this record" is the
    unit, and giving it one ``EmbeddingJob`` per record is what lets an
    operator answer "which records failed, and why" from a table rather than
    from worker logs.

    ``skip_existing`` is forced on for the summary and pending-only for the
    chunks: a run that crashes at record 3,000 must not start from zero, and
    re-embedding what a previous run already paid for is exactly the bill
    this ticket exists to bound.
    """
    from apps.ai.indexing import (
        EmbeddingOutcome,
        embed_active_chunk_set,
        embed_record_summary,
    )

    job = _claim_job(self, record_id)
    try:
        summary = embed_record_summary(
            record_id, skip_existing=not force
        )
        chunks = embed_active_chunk_set(record_id, force=force)
    except Exception as exc:
        _fail_job(job, exc)
        raise self.retry(exc=exc, countdown=60)

    # A refusal on either half is a refusal for the record: half a record's
    # vectors is the half-indexed state promotion exists to refuse.
    combined = EmbeddingOutcome(
        record_id=record_id,
        space_id=chunks.space_id,
        embedded=summary.embedded + chunks.embedded,
        skipped=summary.skipped + chunks.skipped,
        refused=summary.refused or chunks.refused,
        reason=summary.reason or chunks.reason,
        partial_context=chunks.partial_context,
        windows=chunks.windows,
    )
    _finish_job(job, combined)
    return combined.as_dict() | {
        # The split matters to an operator reading a failed run: a record
        # whose summary embedded and whose chunks did not is a different
        # problem from one that never started.
        "summary_embedded": summary.embedded,
        "chunks_embedded": chunks.embedded,
    }


def _run_ingestion(self, extraction, force: bool) -> dict:
    """Chunk ``extraction`` and make the result the record's active chunk set.

    ``IngestionError`` is not retried: it means the extraction has no
    structure to chunk, which four more attempts will not change.
    """
    from apps.ai.ingestion.pipeline import IngestionError, ingest_extraction
    from apps.ai.repositories import DjangoChunkRepository
    from apps.ai.models import ChunkSet

    # Two different original files may normalize to identical text. An old
    # ingestion key cannot stand in for a chunk set bound to this new source.
    needs_source_binding = extraction.source_revision is not None and not ChunkSet.objects.filter(
        record_id=extraction.resolved_record_id, is_active=True,
        source_revision=extraction.source_revision,
    ).exists()

    try:
        outcome = ingest_extraction(
            extraction, repository=DjangoChunkRepository(), force=force or needs_source_binding
        )
    except IngestionError:
        raise
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

    # A chunking run that wrote a new active chunk set leaves vectors owing,
    # and IR-281's whole point is that an upload reaches them with no manual
    # step. Queued rather than computed here: chunking runs on the `default`
    # queue and embedding is metered, so they belong on separate queues with
    # separate budgets. `embed_chunk_set` re-reads what is pending, so a
    # queued message that arrives after another worker has already embedded
    # the record costs one query and no vendor call.
    if outcome.wrote_anything:
        from apps.ai.overview.service import queue_overview_for_chunk_set

        queue_overview_for_chunk_set(outcome.chunk_set_id)
        from django.db import transaction
        pinned = str(extraction.source_revision) if extraction.source_revision else None
        ChunkSet.objects.filter(pk=outcome.chunk_set_id).update(source_revision=extraction.source_revision)
        from apps.ai.unilink.profiles import queue_on_commit

        queue_on_commit(outcome.record_id)
        transaction.on_commit(lambda: embed_chunk_set.delay(
            outcome.record_id, chunk_set_id=outcome.chunk_set_id, source_revision=pinned,
        ))

    return {
        "record_id": outcome.record_id,
        "chunk_set_id": outcome.chunk_set_id,
        "chunk_count": outcome.chunk_count,
        "duplicate": outcome.duplicate,
        "unchanged": outcome.unchanged,
        "to_embed": outcome.to_embed,
        "reused": outcome.reused,
        "soft_deleted": outcome.soft_deleted,
    }


@shared_task(bind=True, max_retries=3)
def chunk_extraction(self, extraction_id: int, source_revision=None, *, force: bool = False):
    """Chunk one extraction and make the result its record's active chunk set.

    Keyed on the extraction, not on the record or the upload it hangs off
    (IR-239). IR-195's two tasks were keyed on those, which made the
    manuscript/supplementary split a property of *which task you called* --
    and left a manuscript attached to an ``UploadSlot`` unreachable, since
    that row's ``record`` column is null. The caller decides what belongs in
    the corpus by reading ``PdfExtraction.kind``; this task's only job is to
    chunk what it is handed.
    """
    from django.db import transaction
    from apps.documents.tasks import _locked_extraction

    with transaction.atomic():
        extraction = _locked_extraction(extraction_id)
        if not extraction or str(extraction.source_revision) != str(source_revision):
            return None
        if extraction.status != "done":
            from apps.ai.ingestion.pipeline import IngestionError
            raise IngestionError("Extraction must complete before chunking.")
        return _run_ingestion(self, extraction, force)


#: For unexpected errors only; a vendor failure is a recorded fallback route.
@shared_task
def metadata_extraction_task(document_id):
    pass

@shared_task
def embedding_generation_task(document_id):
    pass


@shared_task(ignore_result=True)
def answer_queued_question(run_id: str):
    """Ends a Django question still queued at the switch (IR-957).

    Django stopped answering, so a message dispatched before the switch ends
    its run `failed` with reason `retired` instead of answering it.
    """
    from apps.ai.durable import retire

    retire(run_id)


#: How long an attached image waits to be sent (ADR-080 decision 7).
UNSENT_ATTACHMENT_HOURS = 24


@shared_task(ignore_result=True)
def delete_unsent_attachments():
    """Delete images a reader attached and never sent (IR-1444)."""
    from datetime import timedelta

    from apps.ai.models import ChatAttachment

    ChatAttachment.objects.filter(
        conversation_id__isnull=True, created_at__lt=timezone.now() - timedelta(hours=UNSENT_ATTACHMENT_HOURS),
    ).delete()


@shared_task(bind=True, max_retries=5, ignore_result=True)
def run_unilink_submission(self, submission_id: str):
    """Read one submitted idea or Proposal and find its matches (IR-1454)."""
    from apps.ai.unilink.running import run

    if not run(submission_id, last_try=self.request.retries >= self.max_retries):
        raise self.retry(countdown=60)


@shared_task(ignore_result=True)
def expire_stuck_unilink_runs():
    """End UniLink runs whose worker died, and pick up matching that stopped partway (IR-1454)."""
    from apps.ai.unilink.opening import unfinished
    from apps.ai.unilink.running import expire_stuck

    expire_stuck()
    for record_id in unfinished():
        match_open_proposal.delay(record_id)


@shared_task(bind=True, max_retries=3, ignore_result=True)
def index_work_profile(self, record_id: int):
    """Give a saved reading its search vectors, so other teams' searches can find it by meaning (IR-1454)."""
    from apps.ai.models import WorkProfile
    from apps.ai.unilink.formats import BUSY, MODEL_UNAVAILABLE, NO_LONGER_ALLOWED, StepFailed
    from apps.ai.unilink.index import index_profile

    if not settings.AI_UNILINK_ENABLED:
        return
    profile = WorkProfile.objects.filter(
        Q(proposal_id=record_id) | Q(paper_id=record_id), state="done").order_by("-pk").first()
    if profile is None:
        return
    try:
        index_profile(profile.pk)
    except StepFailed as exc:
        if exc.reason in (BUSY, MODEL_UNAVAILABLE) and self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * 2 ** self.request.retries)
        if exc.reason != NO_LONGER_ALLOWED:
            logger.warning("UniLink could not index record %s: %s", record_id, exc.reason)


@shared_task(bind=True, max_retries=3, ignore_result=True)
def match_open_proposal(self, record_id: int):
    """Find the matches of a Proposal that just opened, and tell both teams (IR-1454)."""
    from apps.ai.unilink.formats import BUSY, MODEL_UNAVAILABLE, NO_LONGER_ALLOWED, StepFailed
    from apps.ai.unilink.opening import match_and_tell

    try:
        match_and_tell(record_id)
    except StepFailed as exc:
        if exc.reason in (BUSY, MODEL_UNAVAILABLE) and self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * 2 ** self.request.retries)
        if exc.reason != NO_LONGER_ALLOWED:
            logger.warning("UniLink could not match record %s: %s", record_id, exc.reason)


@shared_task(ignore_result=True)
def forget_closed_unilink_records():
    """Delete what UniLink kept about anything that closed without a signal (IR-1454)."""
    from apps.ai.unilink.forgetting import sweep

    sweep()
