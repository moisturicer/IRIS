"""Stored reads take a new shaping rule without a new vendor read (IR-1439)."""

import uuid
from io import StringIO

import pytest
from django.core.files.base import ContentFile
from django.core.management import CommandError, call_command
from django.utils import timezone

from apps.ai.extraction import document_to_json, extraction_hash
from apps.ai.extraction.shaping_unstructured import shape_unstructured
from apps.ai.ingestion.pipeline import ingest_extraction
from apps.ai.models import DocumentChunk
from apps.ai.repositories import DjangoChunkRepository
from apps.documents import tasks
from apps.documents.models import DocumentKind, ExtractionFigure, PdfExtraction
from apps.records.models import Record
from core.enums import PipelineStatus

CAPTION = "Figure 5. Error against the ensemble size."
LAYOUT = {"system": "PixelSpace", "layout_width": 2125, "layout_height": 2750}


def _element(kind, text, top, bottom, name):
    return {"type": kind, "element_id": name, "text": text, "metadata": {
        "page_number": 1,
        "coordinates": {"points": [[250, top], [250, bottom], [1000, bottom], [1000, top]], **LAYOUT},
    }}


RAW = {"elements": [
    _element("Title", "Results", 100, 150, "h"),
    _element("NarrativeText", "The error falls as the ensemble grows.", 200, 300, "body"),
    _element("Image", "0 10 20", 500, 1000, "img"),
    _element("NarrativeText", CAPTION, 1020, 1060, "cap"),
]}


def _without_the_rule(monkeypatch):
    """The document as it was stored before IR-1439."""
    with monkeypatch.context() as patch:
        patch.setattr("apps.ai.extraction.shaping_unstructured._numbered_captions", lambda elements: elements)
        return shape_unstructured(RAW)


@pytest.fixture
def paper(db, monkeypatch, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    revision = uuid.uuid4()
    record = Record.objects.create(
        title="Paper", abstract="An abstract.", is_ip=False, ai_consent=True, is_embargoed=False,
        pipeline_status=PipelineStatus.PUBLISHED, embargo_released_at=timezone.now(),
        abstract_file="paper.pdf", manuscript_revision=revision,
    )
    old = _without_the_rule(monkeypatch)
    extraction = PdfExtraction.objects.create(
        record=record, kind=DocumentKind.MANUSCRIPT, status="done", extractor="unstructured",
        source_revision=revision, source_file="paper.pdf", raw_result=RAW,
        structure=document_to_json(old), content_hash=extraction_hash(old),
    )
    ExtractionFigure.objects.create(
        extraction=extraction, source_revision=revision, page=1, bbox={"x": 72}, name="img",
        media_type="image/png", image=ContentFile(b"png", name="f.png"), description="A falling line.",
    )
    ingest_extraction(extraction, repository=DjangoChunkRepository())
    return extraction


@pytest.fixture
def queued(monkeypatch):
    calls = []
    monkeypatch.setattr(tasks, "_queue_chunk_extraction", lambda *args: calls.append(args))
    return calls


def _run(*args):
    out = StringIO()
    call_command("reshape_manuscripts", *args, stdout=out)
    return out.getvalue()


def test_a_dry_run_prices_the_changed_passages_and_stores_nothing(paper, queued):
    out = _run("--dry-run")

    assert f"record {paper.record_id}: 1 caption(s), 2 passage(s)" in out
    assert "nothing was stored or sent" in out
    before = paper.content_hash
    paper.refresh_from_db()
    assert paper.content_hash == before and paper.figures.get().caption == ""
    assert queued == []


def test_a_run_gives_the_figure_its_caption_and_keeps_its_image_and_description(paper, queued):
    image = paper.figures.get().image.name

    _run("--max-cost", "1")

    paper.refresh_from_db()
    figure = paper.figures.get()
    assert (figure.caption, figure.description, figure.image.name) == (CAPTION, "A falling line.", image)
    assert queued == [(paper.pk, str(paper.source_revision))]


def test_the_stored_caption_equals_the_figure_passages_content(paper, queued):
    _run("--max-cost", "1")
    paper.refresh_from_db()
    ingest_extraction(paper, repository=DjangoChunkRepository())

    active = DocumentChunk.objects.filter(
        record_id=paper.record_id, chunk_set__is_active=True, deleted_at__isnull=True)
    holding = list(active.filter(content__contains="Figure 5.").values_list("content", flat=True))
    assert holding == [paper.figures.get().caption]


def test_a_second_run_changes_nothing(paper, queued):
    _run("--max-cost", "1")
    queued.clear()

    assert "papers changed       0 (1 unchanged)" in _run("--max-cost", "1")
    assert queued == []


@pytest.mark.parametrize("args, message", [
    ((), "--max-cost"), (("--max-cost", "x"), "must be a number"), (("--max-cost", "0.0000001"), "over the ceiling"),
])
def test_a_real_run_needs_a_ceiling_the_estimate_fits(paper, queued, settings, args, message):
    settings.AI_EMBEDDING_COST_PER_MILLION_TOKENS = 0.12
    with pytest.raises(CommandError, match=message):
        _run(*args)
    paper.refresh_from_db()
    assert paper.figures.get().caption == "" and queued == []


@pytest.mark.parametrize("change", [
    {"extractor": "docling"}, {"status": "failed"}, {"raw_result": {}},
])
def test_only_a_finished_unstructured_read_is_shaped_again(paper, queued, change):
    PdfExtraction.objects.filter(pk=paper.pk).update(**change)

    assert "papers changed       0 (0 unchanged)" in _run("--max-cost", "1")


def test_a_read_replaced_after_the_plan_is_left_alone(paper, queued):
    from apps.ai import reshaping

    plan = reshaping.plan_reshape()
    PdfExtraction.objects.filter(pk=paper.pk).update(status="queued")

    assert reshaping.reshape(plan) == 0
    assert queued == []
