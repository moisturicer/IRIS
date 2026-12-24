"""The Unstructured cutover plans, prices and refuses before it reads (IR-988, ADR-067)."""

import uuid
from datetime import timedelta
from datetime import date
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.ai.extraction.tests.fixtures import FIXTURES, pdf_bytes
from apps.ai.reextraction import plan_cutover
from apps.documents.models import DocumentKind, PdfExtraction
from apps.records.models import Record, RecordType
from core.enums import PipelineStatus

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

FIXTURE = next(f for f in FIXTURES.values() if len(f.pages) > 1)
PDF = pdf_bytes(FIXTURE)
PAGES = len(FIXTURE.pages)

PRICE = {"AI_ADMISSION_EXTRACTION_UNSTRUCTURED_USD_PER_PAGE": "0.03"}
PER_PAGE = Decimal("0.03")


@pytest.fixture
def priced(settings):
    for name, value in PRICE.items():
        setattr(settings, name, value)


def _record(title="A thesis", *, consent=True, embargo=None, released=True, extractor="docling"):
    record = Record.objects.create(
        title=title, pipeline_status=PipelineStatus.PUBLISHED,  # read only once published (IR-1252)
        record_type=RecordType.objects.get_or_create(name="Thesis")[0],
        abstract_file=SimpleUploadedFile("thesis.pdf", PDF),
        # Embargoed by default (IR-882): released only when asked, and never with a date.
        is_embargoed=not (released and embargo is None),
        embargo_released_at=timezone.now() if released and embargo is None else None,
        embargoed_until=embargo,
        embargo_date_set_at=timezone.now() if embargo is not None else None,
        ai_consent=True if consent else None,
        manuscript_revision=uuid.uuid4(),
    )
    PdfExtraction.objects.create(
        record=record, kind=DocumentKind.MANUSCRIPT, status="done", extractor=extractor,
        source_revision=record.manuscript_revision, source_file=record.abstract_file.name,
    )
    return record


def test_the_plan_prices_permitted_papers_and_names_why_the_rest_are_skipped(priced):
    permitted = _record("Permitted")
    _record("No consent", consent=False)
    _record("Embargoed", embargo=date(2030, 1, 1))
    _record("Never released", released=False)
    _record("Already read", extractor="unstructured")

    plan = plan_cutover()

    assert [item.record_id for item in plan.to_read] == [permitted.pk]
    assert plan.pages == PAGES
    assert plan.usd == PAGES * PER_PAGE
    assert sorted(item.reason for item in plan.skipped) == [
        "already read by Unstructured",
        "awaiting consent or release",
        "awaiting consent or release",
        "awaiting consent or release",
    ]


def test_a_llamaparse_read_is_read_again(priced):
    stale = _record("LlamaParse", extractor="llamaparse")

    plan = plan_cutover()

    assert [item.record_id for item in plan.to_read] == [stale.pk]


def test_an_unset_price_refuses_the_plan(settings):
    from apps.ai.admission.limits import NotConfigured

    settings.AI_ADMISSION_EXTRACTION_UNSTRUCTURED_USD_PER_PAGE = ""
    _record()
    with pytest.raises(NotConfigured, match="UNSTRUCTURED_USD_PER_PAGE"):
        plan_cutover()


# -- the command ---------------------------------------------------------

# Set by name: production code may not read the setting (test_selection).
BACKEND = "EXTRACTION_" + "BACKEND"

from io import StringIO

from django.core.management import CommandError, call_command

from apps.ai.extraction import InMemoryExtractor, use_extractor
from apps.ai.models import ChunkSet, DocumentChunk
from apps.documents import tasks
from apps.documents.phases import ExtractionPhase


@pytest.fixture
def queued(monkeypatch, settings):
    calls = []
    monkeypatch.setattr(tasks.extract_manuscript_text, "delay", lambda *args: calls.append(args))
    setattr(settings, BACKEND, "unstructured")
    with use_extractor(InMemoryExtractor(None, leaves_campus=True)):
        yield calls


def _run(*args):
    out = StringIO()
    call_command("reextract_manuscripts", *args, stdout=out)
    return out.getvalue()


@pytest.mark.django_db(transaction=True)
def test_a_dry_run_prints_the_bill_and_queues_nothing(priced, queued):
    _record()

    output = _run("--dry-run")

    assert queued == []
    assert f"pages                {PAGES}" in output
    assert f"US${PAGES * PER_PAGE:,.2f}" in output
    assert "Unstructured cutover" in output
    assert "Dry run" in output


@pytest.mark.django_db(transaction=True)
def test_a_real_run_needs_a_stated_ceiling(priced, queued):
    _record()
    with pytest.raises(CommandError, match="--max-cost"):
        _run()
    assert queued == []


@pytest.mark.django_db(transaction=True)
def test_a_run_over_the_ceiling_sends_nothing(priced, queued):
    _record()
    with pytest.raises(CommandError, match="over the ceiling"):
        _run("--max-cost", str(PAGES * PER_PAGE - Decimal("0.01")))
    assert queued == []


@pytest.mark.django_db(transaction=True)
def test_a_run_queues_each_permitted_paper_once_and_keeps_the_old_chunks_live(priced, queued):
    record = _record()
    _record("Gated", consent=False)
    old = ChunkSet.objects.create(
        record=record, extraction_hash="d", strategy_id="s", options={}, content_hash="d",
        source_revision=record.manuscript_revision, is_active=True,
    )

    _run("--max-cost", "100")
    _run("--max-cost", "100")

    assert queued == [(record.pk, str(record.manuscript_revision))]
    extraction = PdfExtraction.objects.get(record=record)
    assert extraction.phase == ExtractionPhase.QUEUED
    old.refresh_from_db()
    assert old.is_active


@pytest.mark.django_db(transaction=True)
def test_rollback_restores_the_previous_chunk_set_and_its_tombstoned_chunks(priced, queued):
    record = _record(extractor="unstructured")
    previous = ChunkSet.objects.create(
        record=record, extraction_hash="d", strategy_id="s", options={}, content_hash="d",
    )
    chunk = DocumentChunk.objects.create(
        chunk_set=previous, record=record, sequence=0, max_sequence=0, text="t", content="t",
        text_hash="h", token_count=1,
    )
    current = ChunkSet.objects.create(
        record=record, extraction_hash="l", strategy_id="s", options={}, content_hash="l",
        is_active=True,
    )
    DocumentChunk.objects.filter(pk=chunk.pk).update(deleted_at=timezone.now())

    _run("--rollback", "--record", str(record.pk))

    previous.refresh_from_db()
    current.refresh_from_db()
    chunk.refresh_from_db()
    assert previous.is_active and not current.is_active
    assert chunk.deleted_at is None


@pytest.mark.django_db(transaction=True)
def test_a_rollback_has_unilink_read_the_restored_text(priced, queued, settings, monkeypatch):
    settings.AI_UNILINK_ENABLED = True
    read = []
    monkeypatch.setattr("apps.ai.tasks.build_work_profile.delay", read.append)
    record = _record(extractor="unstructured")
    read.clear()
    for number, active in enumerate((False, True)):
        ChunkSet.objects.create(record=record, extraction_hash=str(number), strategy_id="s", options={},
                                content_hash=str(number), is_active=active)

    _run("--rollback", "--record", str(record.pk))

    assert read == [record.pk]


@pytest.mark.django_db(transaction=True)
def test_rollback_names_its_records_and_leaves_an_unread_paper_alone(priced, queued):
    with pytest.raises(CommandError, match="--record"):
        _run("--rollback")

    record = _record(extractor="llamaparse")
    ChunkSet.objects.create(record=record, extraction_hash="a", strategy_id="s", options={}, content_hash="a")
    ChunkSet.objects.create(
        record=record, extraction_hash="b", strategy_id="s", options={}, content_hash="b", is_active=True
    )

    _run("--rollback", "--record", str(record.pk))

    assert list(ChunkSet.objects.filter(record=record, is_active=True).values_list("content_hash", flat=True)) == ["b"]


@pytest.mark.django_db(transaction=True)
def test_rollback_restores_only_what_the_swap_tombstoned(priced, queued):
    record = _record(extractor="unstructured")
    long_ago = timezone.now() - timedelta(days=30)
    previous = ChunkSet.objects.create(
        record=record, extraction_hash="d", strategy_id="s", options={}, content_hash="d",
    )
    kw = dict(chunk_set=previous, record=record, max_sequence=1, text="t", content="t", token_count=1)
    earlier = DocumentChunk.objects.create(sequence=0, text_hash="a", deleted_at=long_ago, **kw)
    swapped = DocumentChunk.objects.create(sequence=1, text_hash="b", **kw)
    ChunkSet.objects.create(
        record=record, extraction_hash="l", strategy_id="s", options={}, content_hash="l", is_active=True,
    )
    DocumentChunk.objects.filter(pk=swapped.pk).update(deleted_at=timezone.now())

    _run("--rollback", "--record", str(record.pk))

    earlier.refresh_from_db()
    swapped.refresh_from_db()
    assert earlier.deleted_at is not None
    assert swapped.deleted_at is None


@pytest.mark.django_db(transaction=True)
def test_rollback_does_not_put_a_paper_back_that_the_gate_refuses(priced, queued):
    record = _record(extractor="unstructured", consent=False)
    ChunkSet.objects.create(record=record, extraction_hash="a", strategy_id="s", options={}, content_hash="a")
    ChunkSet.objects.create(
        record=record, extraction_hash="b", strategy_id="s", options={}, content_hash="b", is_active=True
    )

    _run("--rollback", "--record", str(record.pk))

    assert list(ChunkSet.objects.filter(record=record, is_active=True).values_list("content_hash", flat=True)) == ["b"]
