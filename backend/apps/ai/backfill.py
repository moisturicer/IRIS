"""Planning a corpus-wide embedding run before paying for it.

The plan is computed before anything is sent, apart from the command that prints
it. Its token estimate is an upper bound: for a spend guard an undercount costs
money.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional, Sequence

# Every stub upload in the development database is exactly these bytes. Stubs never
# chunk, so they are skipped anyway; this lets the report say why.
STUB_PDF_BYTES = b"%PDF-1.7 fake bytes"

# A file at or under this size cannot be a real submission. Used only to label a
# skip.
STUB_SIZE_LIMIT = 256


@dataclass(frozen=True)
class RecordPlan:
    record_id: int
    title: str
    pending_chunks: int
    total_chunks: int
    estimated_tokens: int
    # A record with embedded chunks but no summary vector is invisible to stage 1, so
    # pending chunks alone would never plan it again.
    needs_summary: bool = False
    reason: str = ""

    @property
    def has_work(self) -> bool:
        return self.pending_chunks > 0 or self.needs_summary


@dataclass(frozen=True)
class BackfillPlan:
    """The whole run, before any vendor call. `skipped` is kept so an operator can tell
    done, never chunked and stubs apart.
    """

    records: tuple[RecordPlan, ...]
    space_id: Optional[int] = None
    space_model: str = ""
    stub_records: int = 0
    cost_per_million: float = 0.0

    @property
    def to_embed(self) -> tuple[RecordPlan, ...]:
        return tuple(plan for plan in self.records if plan.has_work)

    @property
    def skipped(self) -> tuple[RecordPlan, ...]:
        return tuple(plan for plan in self.records if not plan.has_work)

    @property
    def chunk_count(self) -> int:
        return sum(plan.pending_chunks for plan in self.to_embed)

    @property
    def summary_count(self) -> int:
        return sum(1 for plan in self.to_embed if plan.needs_summary)

    @property
    def estimated_tokens(self) -> int:
        return sum(plan.estimated_tokens for plan in self.to_embed)

    @property
    def estimated_cost(self) -> float:
        """Approximate: vendor pricing is not under this repository's control."""
        return self.estimated_tokens * self.cost_per_million / 1_000_000

    def exceeds(self, ceiling: int) -> bool:
        return ceiling > 0 and self.estimated_tokens > ceiling


def _is_stub(file_field) -> bool:
    """Whether the file is a placeholder, by stored size so thousands of rows stay cheap."""
    if not file_field:
        return False
    try:
        return file_field.size <= STUB_SIZE_LIMIT
    except (OSError, ValueError):
        # A missing file is not a stub, and not this function's call.
        return False


def record_has_only_stub_documents(record) -> bool:
    """True when every document on `record` is a placeholder. No documents at all means
    unsubmitted, not a stub.
    """
    files = [upload.file for upload in record.uploads.all()]
    if getattr(record, "abstract_file", None):
        files.append(record.abstract_file)
    files = [f for f in files if f]
    return bool(files) and all(_is_stub(f) for f in files)


def plan_records(
    records: Iterable,
    *,
    space_id: int,
    space_model: str = "",
    cost_per_million: float = 0.0,
    include_summaries: bool = True,
    summary_space_id: Optional[int] = None,
) -> BackfillPlan:
    """Cost every record against embedding space `space_id`.

    One `pending_chunks` call per record, so the plan cannot disagree with the run.

    `include_summaries` is off for a pending space, since `RecordEmbedding` has no
    space key. `summary_space_id` plans a pending space's summaries from the
    space-keyed table, where a changed text hash is owed again.
    """
    from apps.ai.indexing import (
        active_chunks,
        estimate_pending_tokens,
        pending_chunks,
        record_source_hash,
    )
    from apps.ai.models import RecordEmbedding, RecordSpaceEmbedding

    plans: list[RecordPlan] = []
    stub_records = 0
    # One query for the whole run.
    summarised = (
        set(
            RecordEmbedding.objects.filter(model_name=space_model).values_list(
                "record_id", flat=True
            )
        )
        if include_summaries and space_model and summary_space_id is None
        else set()
    )
    keyed = (
        dict(
            RecordSpaceEmbedding.objects.filter(space_id=summary_space_id).values_list(
                "record_id", "source_hash"
            )
        )
        if include_summaries and summary_space_id is not None
        else {}
    )

    for record in records:
        chunks = pending_chunks(record.id, space_id)
        total = active_chunks(record.id).count()
        # Only records with chunks: one without is not in the corpus, and owing it a summary
        # would walk every placeholder back into the run.
        if summary_space_id is not None:
            needs_summary = (
                include_summaries
                and total > 0
                and keyed.get(record.id) != record_source_hash(record)
            )
        else:
            needs_summary = (
                include_summaries
                and bool(space_model)
                and total > 0
                and record.id not in summarised
            )

        reason = ""
        if not chunks and not needs_summary:
            if total:
                reason = "already embedded in this space"
            elif record_has_only_stub_documents(record):
                reason = "placeholder upload, never extracted"
                stub_records += 1
            else:
                reason = "no active chunk set"

        plans.append(
            RecordPlan(
                record_id=record.id,
                title=record.title,
                pending_chunks=len(chunks),
                total_chunks=total,
                estimated_tokens=(
                    estimate_pending_tokens(record.id, space_id) if chunks else 0
                ),
                needs_summary=needs_summary,
                reason=reason,
            )
        )

    return BackfillPlan(
        records=tuple(plans),
        space_id=space_id,
        space_model=space_model,
        stub_records=stub_records,
        cost_per_million=cost_per_million,
    )


@dataclass
class RunReport:
    """What a run did, appended per record so it is meaningful if the run stops halfway."""

    embedded_records: int = 0
    embedded_chunks: int = 0
    skipped_records: int = 0
    refused: list[tuple[int, str]] = field(default_factory=list)
    failed: list[tuple[int, str]] = field(default_factory=list)

    def record_outcome(self, outcome) -> None:
        if outcome.refused:
            self.refused.append((outcome.record_id, outcome.reason))
        elif outcome.embedded:
            self.embedded_records += 1
            self.embedded_chunks += outcome.embedded
        else:
            self.skipped_records += 1

    def record_failure(self, record_id: int, error: Exception) -> None:
        self.failed.append((record_id, str(error)))


def default_ceiling() -> int:
    from django.conf import settings

    return getattr(settings, "AI_EMBEDDING_TOKEN_CEILING", 0)


def cost_per_million() -> float:
    from django.conf import settings

    return getattr(settings, "AI_EMBEDDING_COST_PER_MILLION_TOKENS", 0.0)


def records_to_consider(record_ids: Optional[Sequence[int]] = None):
    """The records a run walks, oldest first, so `--limit` means the same on a resume."""
    from apps.records.models import Record

    queryset = Record.objects.all().order_by("pk")
    if record_ids:
        queryset = queryset.filter(pk__in=list(record_ids))
    return queryset
