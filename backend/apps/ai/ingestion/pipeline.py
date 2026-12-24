"""The ingestion pipeline: extraction in, active chunk set out.

Normalize, chunk, persist; embedding is not spent here. ``build_chunk_set`` is
pure and ``ingest_extraction`` the Django half. The key is claimed before the
document is read, so a retry storm costs one lookup. A failure marks the job
``Failed`` and propagates; the chunk set swap is one transaction.

Two limitations:

- The idempotency key omits ``ChunkingOptions``, so changing ``max_tokens``
  reports a duplicate; ``force=True`` is the way past.
- A chunk set is per record but uploads are per slot, so whichever extraction
  finished last replaces the previous one's chunks. Fixing it needs a schema
  decision ADR-013 has not taken.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from apps.ai.chunking import (
    DEFAULT_STRATEGY,
    ChunkingOptions,
    ChunkSet,
    build_chunker,
    normalize,
)
from apps.ai.chunking.document import NormalizedDocument
from apps.ai.chunking.registry import require_ingestion_strategy

if TYPE_CHECKING:  # pragma: no cover - typing only
    from apps.ai.repositories import ChunkRepository


class IngestionError(Exception):
    """The input is missing (failed or pre-structured extraction), so retrying
    does not help."""


@dataclass(frozen=True)
class IngestionOutcome:
    """What one ingestion run did.

    ``duplicate``: the key says this work completed. ``unchanged``: it chunks
    to the already active hash. Neither writes.
    """

    record_id: int
    chunk_set_id: object | None
    chunk_count: int
    duplicate: bool
    unchanged: bool
    to_embed: int = 0
    reused: int = 0
    soft_deleted: int = 0

    @property
    def wrote_anything(self) -> bool:
        return not (self.duplicate or self.unchanged)


def default_chunking_options() -> ChunkingOptions:
    """Options from settings, so the chosen ceiling is a deployment decision."""
    from django.conf import settings

    return ChunkingOptions(
        # Blank means the domain default, so the id is not duplicated here.
        strategy=settings.AI_CHUNK_STRATEGY or DEFAULT_STRATEGY,
        max_tokens=settings.AI_CHUNK_MAX_TOKENS,
        target_tokens=settings.AI_CHUNK_TARGET_TOKENS,
        min_tokens=settings.AI_CHUNK_MIN_TOKENS,
        context_path_max_tokens=settings.AI_CHUNK_CONTEXT_PATH_MAX_TOKENS,
        exclude_sections=tuple(settings.AI_CHUNK_EXCLUDE_SECTIONS),
        index_formulas=settings.AI_FORMULA_TEXT_INDEXED,
        figure_passages=settings.AI_CHUNK_FIGURE_PASSAGES,
        sibling_merge_floor=settings.AI_CHUNK_SIBLING_MERGE_FLOOR,
    )


def build_chunk_set(
    document: NormalizedDocument, options: ChunkingOptions
) -> ChunkSet:
    """Normalize ``document`` and chunk it. Pure and deterministic."""
    options = _options_for_document(document, options)
    return build_chunker(options).chunk(normalize(document, options), options)


def _options_for_document(document, options):
    """One strategy for every extractor; an evaluation baseline is refused."""
    require_ingestion_strategy(options.strategy)
    return options


def _record_failure(extraction, error: Exception) -> Exception:
    """Write ``error`` onto the extraction row and return it, for raising.

    Some failures happen before a job can be keyed. ``status`` is left alone:
    extraction itself succeeded.
    """
    extraction.error = f"chunking: {error}"
    extraction.save(update_fields=["error"])
    return error


def ingest_extraction(
    extraction,
    *,
    repository: "ChunkRepository",
    options: Optional[ChunkingOptions] = None,
    force: bool = False,
) -> IngestionOutcome:
    """Chunk ``extraction`` (a ``documents.PdfExtraction``) and make the result
    the record's active chunk set."""
    from apps.ai.ingestion.jobs import claim_ingestion_job, complete_ingestion_job
    from apps.ai.ingestion.lifecycle import IngestionState
    from apps.ai.models import get_active_embedding_space

    options = options or default_chunking_options()
    record_id = extraction.resolved_record_id

    document = extraction.as_normalized_document()
    if document is None:
        raise _record_failure(
            extraction,
            IngestionError(
                f"Extraction {extraction.pk} has no stored structure to chunk "
                f"(status={extraction.status!r}). Extraction must succeed first."
            ),
        )
    from apps.ai.figure_descriptions import with_descriptions
    from apps.ai.formula_transcriptions import with_formulas

    document = with_descriptions(document, extraction)
    document = with_formulas(document, extraction)
    options = _options_for_document(document, options)
    if not extraction.content_hash:
        raise _record_failure(
            extraction,
            IngestionError(
                f"Extraction {extraction.pk} has no content hash, so an "
                f"ingestion job cannot be keyed and a re-run could not be "
                f"recognised."
            ),
        )

    space = get_active_embedding_space()
    claim = claim_ingestion_job(
        record_id=record_id,
        extraction_hash=extraction.content_hash,
        strategy_id=options.strategy,
        space_id=space.id,
    )
    if claim.is_duplicate and not force:
        active = repository.get_active(record_id)
        return IngestionOutcome(
            record_id=record_id,
            chunk_set_id=active.id if active else None,
            chunk_count=active.chunk_count if active else 0,
            duplicate=True,
            unchanged=True,
        )

    job = claim.job
    try:
        chunk_set = build_chunk_set(document, options)
        outcome = repository.rechunk(
            record_id=record_id,
            extraction_hash=extraction.content_hash,
            chunk_set=chunk_set,
        )
        complete_ingestion_job(job, content_hash=chunk_set.content_hash)
    except Exception as exc:
        job.transition_to(IngestionState.FAILED, error=str(exc))
        job.save(update_fields=["state", "error", "updated_at"])
        _record_failure(extraction, exc)
        raise

    return IngestionOutcome(
        record_id=record_id,
        chunk_set_id=outcome.chunk_set.id,
        chunk_count=outcome.chunk_set.chunk_count,
        duplicate=False,
        unchanged=outcome.unchanged,
        to_embed=outcome.to_embed_count,
        reused=outcome.reused,
        soft_deleted=outcome.soft_deleted,
    )
