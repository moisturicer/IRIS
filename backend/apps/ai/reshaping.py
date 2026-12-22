"""Shaping stored reads again after a shaping rule changes (IR-1439, ADR-067).

Works from ``PdfExtraction.raw_result``, so no paper goes back to the vendor.
Re-chunking then re-embeds the changed passages and rewrites the AI Overview,
which are paid, so the plan prices the embedding before anything is stored.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

EXTRACTOR = "unstructured"


@dataclass(frozen=True)
class ReshapeItem:
    record_id: int
    #: Figures whose stored caption changes.
    captions: int
    chunks: int
    embed_tokens: int


@dataclass(frozen=True)
class ReshapePlan:
    items: tuple[ReshapeItem, ...]
    unchanged: int
    cost_per_million: float

    @property
    def embed_tokens(self) -> int:
        return sum(i.embed_tokens for i in self.items)

    @property
    def embed_usd(self) -> float:
        return self.embed_tokens * self.cost_per_million / 1_000_000


def _stored_reads(record_ids: Optional[Sequence[int]]):
    from apps.documents.models import DocumentKind, PdfExtraction

    reads = PdfExtraction.objects.filter(
        kind=DocumentKind.MANUSCRIPT, extractor=EXTRACTOR, status="done", record__is_deleted=False,
    ).exclude(raw_result={}).order_by("record_id")
    return reads.filter(record_id__in=list(record_ids)) if record_ids else reads


def _shape(extraction):
    from apps.ai.extraction.shaping_unstructured import shape_unstructured

    return shape_unstructured(extraction.raw_result, extraction.pdf_evidence or None)


def _changed_captions(extraction, document) -> dict[int, str]:
    """Stored Figures whose caption differs from the document's, by row id."""
    captions = {e.figure: e.text for e in document.elements if e.kind == "image" and e.figure}
    return {
        pk: captions[name]
        for pk, name, caption in extraction.figures.filter(
            source_revision=extraction.source_revision).values_list("pk", "name", "caption")
        if name in captions and captions[name] != caption
    }


def _owed(extraction, document) -> tuple[int, int]:
    """Passages the active set does not hold, and an upper bound on their tokens."""
    from apps.ai.chunking import chunk_text_hash
    from apps.ai.figure_descriptions import with_descriptions
    from apps.ai.formula_transcriptions import with_formulas
    from apps.ai.ingestion.pipeline import build_chunk_set, default_chunking_options
    from apps.ai.models import DocumentChunk
    from apps.ai.providers.batching import estimate_tokens

    document = with_formulas(with_descriptions(document, extraction), extraction)
    held = set(DocumentChunk.objects.filter(
        record_id=extraction.record_id, chunk_set__is_active=True, deleted_at__isnull=True,
    ).values_list("text_hash", flat=True))
    new = [c for c in build_chunk_set(document, default_chunking_options()).chunks
           if chunk_text_hash(c) not in held]
    return len(new), sum(estimate_tokens(c.text) for c in new)


def plan_reshape(record_ids: Optional[Sequence[int]] = None) -> ReshapePlan:
    """Every stored read whose shape would change, and what embedding it costs."""
    from apps.ai.backfill import cost_per_million
    from apps.ai.extraction import extraction_hash

    items, unchanged = [], 0
    for extraction in _stored_reads(record_ids).iterator(chunk_size=1):
        document = _shape(extraction)
        if extraction_hash(document) == extraction.content_hash:
            unchanged += 1
            continue
        chunks, tokens = _owed(extraction, document)
        items.append(ReshapeItem(
            record_id=extraction.record_id, captions=len(_changed_captions(extraction, document)),
            chunks=chunks, embed_tokens=tokens,
        ))
    return ReshapePlan(tuple(items), unchanged, cost_per_million())


def reshape(plan: ReshapePlan) -> int:
    """Store each planned read's new shape and Figure captions together, and queue
    its re-chunk. The old ChunkSet stays active until the new one swaps in."""
    from django.db import transaction

    from apps.ai.extraction import document_to_json, extraction_hash, flatten_for_search
    from apps.documents.tasks import _locked_extraction, _queue_chunk_extraction

    done = 0
    for item in plan.items:
        with transaction.atomic():
            row = _stored_reads([item.record_id]).only("pk").first()
            extraction = _locked_extraction(row.pk) if row else None
            # Read again under the lock: a new upload or read since the plan wins.
            if extraction is None or not _stored_reads([item.record_id]).filter(pk=extraction.pk).exists():
                continue
            document = _shape(extraction)
            digest = extraction_hash(document)
            if digest == extraction.content_hash:
                continue
            for pk, caption in _changed_captions(extraction, document).items():
                extraction.figures.filter(pk=pk).update(caption=caption)
            extraction.structure = document_to_json(document)
            extraction.extracted_text = flatten_for_search(document)
            extraction.content_hash = digest
            extraction.save(update_fields=["structure", "extracted_text", "content_hash"])
            _queue_chunk_extraction(
                extraction.pk, str(extraction.source_revision) if extraction.source_revision else None)
            done += 1
    return done
