from django.db import models
import uuid
from pathlib import Path
from django.utils import timezone

from core.enums import DocumentRequestItemState, DocumentRequestState, IpFiling, IpKind, Party
from .phases import ExtractionPhase


def attachment_path(instance, filename):
    return f"documents/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def figure_path(instance, filename):
    return f"figures/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def template_path(instance, filename):
    """A Template's stored name (ADR-063 decision 8): random, keeping only the extension."""
    return f"templates/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def formula_path(instance, filename):
    return f"formulas/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class UploadSlot(models.Model):
    """
    A Requirement: a document a record type asks for (ADR-063 decision 1).

    RDCO edits the list on Setup (`apps.documents.setup`, IR-971). `is_required`
    is a label and never blocks submitting (ADR-063 decision 3).

    `record` is set only on an **ad-hoc** slot: one made for a document request's
    free-text "Other" item (ADR-022 §3), so the file still belongs to a slot
    rather than being a loose `RecordFile`. An ad-hoc slot is that record's
    alone and is never on its type's list.

    `hidden_at` is set when RDCO removes a requirement some Record has used
    (ADR-063 decision 5): it leaves every list, and the files stay on their
    papers under its name.
    """
    name        = models.CharField(max_length=200)
    record_type = models.ForeignKey(
        "records.RecordType", on_delete=models.CASCADE, related_name="upload_slots"
    )
    is_required = models.BooleanField(default=True)
    record      = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, null=True, blank=True,
        related_name="adhoc_slots",
    )
    #: Plain text; line breaks kept, links made clickable by the screen (decision 10).
    description = models.TextField(blank=True, default="")
    #: Its place in the record type's list, after the Manuscript.
    position    = models.PositiveIntegerField(default=0)
    #: The one current Template (decision 8). Only the newest is ever offered.
    template      = models.FileField(upload_to=template_path, blank=True, default="")
    template_name = models.CharField(max_length=255, blank=True, default="")
    hidden_at   = models.DateTimeField(null=True, blank=True)
    #: The kind of IP this Requirement is a document for, set by RDCO in Setup
    #: (IR-1356, ADR-077). Blank for every other Requirement.
    ip_kind     = models.CharField(max_length=20, choices=IpKind.choices, blank=True, default="")

    def __str__(self):
        return f"{self.record_type.name} | {self.name}"


class AdviserTemplate(models.Model):
    """
    A proposal Template an Adviser shares on My Templates (ADR-063 decision 8, IR-975).

    The Adviser's own: only its `owner` changes or removes it, RDCO included
    (`apps.documents.adviser_templates`). It shows to everyone signed in only
    while the owner is an active Adviser (`shown_templates`). Separate from
    RDCO's requirements: no paper ever points at one.
    """
    owner       = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="adviser_templates",
    )
    title       = models.CharField(max_length=200)
    #: Plain text; line breaks kept, links made clickable by the screen (decision 10).
    description = models.TextField(blank=True, default="")
    #: The one current file. Only the newest is ever offered (decision 8).
    file        = models.FileField(upload_to=template_path)
    file_name   = models.CharField(max_length=255)
    #: Its place in the owner's list.
    position    = models.PositiveIntegerField(default=0)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "pk"]
        indexes = [models.Index(fields=["owner", "position"])]

    def __str__(self):
        return self.title


class IpDocumentStatus(models.Model):
    """
    Where one of a paper's IP documents stands (IR-1356, ADR-077): one row per
    paper and IP Requirement, set by ITSO. It belongs to the document, not to
    one uploaded version, so a corrected file keeps it.
    """

    record  = models.ForeignKey("records.Record", on_delete=models.CASCADE, related_name="ip_documents")
    slot    = models.ForeignKey(UploadSlot, on_delete=models.CASCADE, related_name="ip_statuses")
    state   = models.CharField(max_length=20, choices=IpFiling.choices)
    set_by  = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )
    set_at  = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["record", "slot"], name="one_ip_status_per_document")]

    def __str__(self):
        return f"{self.slot.name}: {self.state} (record {self.record_id})"


class UploadStatus(models.Model):
    """Seed: Pending, For Application, Reviewed, Filed, Disapproved, Approved."""
    name = models.CharField(max_length=100, unique=True)
    def __str__(self): return self.name


class RecordUploadQuerySet(models.QuerySet):
    """
    Held and sent uploads (ADR-022 Amendment 8, IR-1322). An owner's upload to
    a submitted Record is *held* (`sent_at` null) until *Submit new version*
    or *Submit added documents* sends it; until then it is the owners' alone.
    """

    def sent(self):
        return self.filter(sent_at__isnull=False)

    def held(self):
        return self.filter(sent_at__isnull=True)

    def visible_to(self, user, record):
        """The one predicate: every upload for an owner, the sent ones for anyone else."""
        from core.permissions import is_record_owner

        return self if is_record_owner(user, record) else self.sent()


class RecordUpload(models.Model):
    """
    A versioned file uploaded to a specific UploadSlot for a Record.
    Each new upload to the same slot auto-increments the version number.
    """
    record      = models.ForeignKey("records.Record", on_delete=models.CASCADE, related_name="uploads")
    slot        = models.ForeignKey(UploadSlot, on_delete=models.CASCADE, related_name="uploads")
    file        = models.FileField(upload_to=attachment_path)
    version     = models.PositiveIntegerField(default=1)
    status      = models.ForeignKey(
        UploadStatus, on_delete=models.SET_NULL, null=True, blank=True, related_name="uploads"
    )
    uploaded_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, related_name="uploaded_documents"
    )
    created_at  = models.DateTimeField(auto_now_add=True)
    #: When it reached the reviewers (ADR-022 Amendment 8, IR-1322). Null while
    #: an owner's upload to a submitted Record is held, unsent. Sent unless
    #: `create_upload` holds it, so a file stored any other way (seed_demo, a
    #: test) is never hidden from reviewers by accident.
    sent_at     = models.DateTimeField(null=True, blank=True, default=timezone.now)

    objects = RecordUploadQuerySet.as_manager()

    @property
    def held(self) -> bool:
        return self.sent_at is None

    class Meta:
        ordering = ["-version"]
        # Version is auto-set in documents.services -- do not set manually
        unique_together = ("record", "slot", "version")

    def __str__(self):
        return f"{self.record_id} | {self.slot.name} v{self.version}"


class UploadReview(models.Model):
    """
    A reviewer's comment + status change on a specific RecordUpload version.
    Replaces CheckedUpload.
    """
    upload      = models.ForeignKey(RecordUpload, on_delete=models.CASCADE, related_name="reviews")
    reviewed_by = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="document_reviews"
    )
    status      = models.ForeignKey(
        UploadStatus, on_delete=models.SET_NULL, null=True, related_name="upload_reviews"
    )
    comment     = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review of upload {self.upload_id} by {self.reviewed_by_id}"


class DocumentKind(models.TextChoices):
    """What kind of document an extraction holds — the RAG corpus boundary.

    [ADR-013](docs/adr/013-chunk-level-rag-pipeline.md) §Decision
    ("Retrieval scope," amended 2026-09-08) draws this as a document-*type*
    distinction, explicitly not an endpoint one: whatever feeds the chunker
    "must key off 'is this the manuscript,' not off which upload path was
    used to attach the file."

    It lives here rather than in ``core.enums`` for the reason that module's
    own "What is not here" note gives about ``PdfExtraction.STATUS``: this is
    ingestion-pipeline vocabulary, and shares no value with the workflow's.
    """

    MANUSCRIPT = "manuscript", "Manuscript"
    SUPPLEMENTARY = "supplementary", "Supplementary"


class PdfExtraction(models.Model):
    """
    Tracks the Celery PDF text-extraction task for either a RecordUpload
    (a supplementary document) or a Record's manuscript directly.
    Created immediately when a PDF is submitted; updated by the background task.

    ``structure`` is the document the chunker consumes: element kinds,
    headings, table rows, and the page and bounding-box data a citation is
    highlighted from. Flattening at extraction is irreversible — coordinates
    cannot be recovered by matching chunk text back against a PDF — so
    ``structure`` is persisted alongside ``extracted_text`` rather than
    derived from it later.

    Exactly one of ``upload``/``record`` is set (IR-195, ADR-013's
    2026-09-08 amendment): a supplementary upload has no manuscript to be
    confused with, and the manuscript has no UploadSlot to hang off. Two
    nullable one-to-ones plus a check constraint, rather than a polymorphic
    "owner" field, because the two carry different files and are written by
    different triggers.

    **Which FK is set is not what decides whether this is chunked** (IR-239).
    ``kind`` is, and it is stored rather than derived precisely so that the
    answer survives a path that does not exist yet — a manuscript attached
    through an ``UploadSlot``, say. Deriving it from ``record_id is not None``
    would re-encode the endpoint coincidence ADR-013's amendment blames for
    the original defect.
    """
    STATUS = [
        ("queued",  "Queued"),
        ("running", "Running"),
        ("retrying", "Retrying"),
        ("done",    "Done"),
        ("failed",  "Failed"),
    ]
    upload         = models.OneToOneField(
        RecordUpload, on_delete=models.CASCADE, related_name="pdf_extraction",
        null=True, blank=True,
    )
    record         = models.OneToOneField(
        "records.Record", on_delete=models.CASCADE, related_name="manuscript_extraction",
        null=True, blank=True,
    )
    status         = models.CharField(max_length=10, choices=STATUS, default="queued", db_index=True)
    source_revision = models.UUIDField(null=True, blank=True, editable=False)
    source_file = models.CharField(max_length=255, blank=True, editable=False)
    attempt = models.UUIDField(null=True, blank=True, editable=False)
    phase = models.CharField(max_length=24, choices=ExtractionPhase.choices, default=ExtractionPhase.QUEUED)
    # The RAG corpus boundary, stored on the row the chunker reads (IR-239).
    # Defaults to SUPPLEMENTARY so the failure mode is closed: a row whose
    # creator forgot to say what it holds is left out of the corpus rather
    # than quietly indexed into it. Both production creation sites set it
    # explicitly anyway -- the default is the backstop, not the mechanism.
    kind           = models.CharField(
        max_length=16,
        choices=DocumentKind.choices,
        default=DocumentKind.SUPPLEMENTARY,
        db_index=True,
    )
    extracted_text = models.TextField(blank=True)
    # The serialized NormalizedDocument -- see apps.ai.extraction.serialization
    # for the format, and as_normalized_document() below for the way back.
    structure      = models.JSONField(default=dict, blank=True)
    # Ties a ChunkSet to the extraction it was derived from, so re-running
    # ingestion on an unchanged document is a hash comparison rather than a
    # re-chunk. Indexed because that comparison is the lookup.
    content_hash   = models.CharField(max_length=64, blank=True, db_index=True)
    # Which Extractor, version and options produced the result (IR-838), so
    # the question is answerable from the row rather than from its date.
    extractor      = models.CharField(max_length=32, blank=True)
    extractor_version = models.CharField(max_length=64, blank=True, default="")
    extractor_options = models.JSONField(default=dict, blank=True)
    celery_task_id = models.CharField(max_length=200, blank=True)
    # The reader's message; never an exception or a path (IR-839).
    error          = models.TextField(blank=True)
    # Admin only: pages the Extractor could not read (IR-839).
    warnings       = models.JSONField(default=list, blank=True)
    # The vendor's whole result, kept for shaping without a paid re-read (IR-841).
    # Admin only: it carries watermark text, which only staff see.
    raw_result     = models.JSONField(default=dict, blank=True)
    # IRIS's own reading of the PDF, beside the vendor's (IR-1053, ADR-067 §4):
    # word boxes, fonts, bookmarks, page labels, contents. Manuscripts only.
    # Admin only, like raw_result.
    pdf_evidence   = models.JSONField(default=dict, blank=True)
    pages_read     = models.PositiveIntegerField(null=True, blank=True)
    # Null when the vendor never reported a charge.
    credits        = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    created_at     = models.DateTimeField(auto_now_add=True)
    completed_at   = models.DateTimeField(null=True, blank=True)

    @property
    def reader_message(self):
        """A failed or held extraction's message (IR-839, IR-850); ``warnings`` stay admin-only."""
        shown = self.status == "failed" or self.phase == ExtractionPhase.AWAITING_DISCLOSURE
        return (self.error or None) if shown else None

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(upload__isnull=False, record__isnull=True)
                    | models.Q(upload__isnull=True, record__isnull=False)
                ),
                name="pdfextraction_exactly_one_of_upload_or_record",
            ),
        ]

    def __str__(self):
        return f"PdfExtraction upload={self.upload_id} record={self.record_id} status={self.status}"

    @property
    def resolved_record_id(self):
        """The record this extraction belongs to, however it got here."""
        return self.upload.record_id if self.upload_id else self.record_id

    def as_normalized_document(self):
        """The stored structure as the document the chunker consumes, or
        ``None`` for a row that has not extracted successfully.

        The import is local because ``apps.documents`` has no other reason to
        depend on ``apps.ai``, and ingestion is the one direction that
        dependency may ever run.
        """
        from apps.ai.extraction import read_document

        return read_document(self.structure)

    def as_search_text(self):
        """Search text derived from the same current structure chunking reads."""
        from apps.ai.extraction import flatten_for_search

        document = self.as_normalized_document()
        return flatten_for_search(document) if document is not None else ""


class ExtractionFigure(models.Model):
    """A Figure the Extractor cropped from a Manuscript (IR-845, ADR-056 §9).

    Stored with the Manuscript in storage nothing serves directly, and read
    only through the Figure endpoint, which resolves its Record through
    ``visible_to``. ``source_revision`` is the Manuscript revision it was
    cropped from, so a Figure is never served beside a different file.
    ``bbox`` is the vendor's page-point box. An uncaptioned Figure is kept.
    """

    extraction = models.ForeignKey(PdfExtraction, on_delete=models.CASCADE, related_name="figures")
    source_revision = models.UUIDField(editable=False)
    page = models.PositiveIntegerField()
    bbox = models.JSONField(default=dict, blank=True)
    caption = models.TextField(blank=True)
    media_type = models.CharField(max_length=32)
    image = models.FileField(upload_to=figure_path, max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    # The Extractor's image filename, which its image element also names (IR-852).
    name = models.CharField(max_length=255, blank=True)
    # Retrieval only (IR-852): embedded with the Figure's chunk, never shown.
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["page", "pk"]

    def __str__(self):
        return f"Figure {self.pk} extraction={self.extraction_id} page={self.page}"


class ExtractionFormula(models.Model):
    """One display formula of a Manuscript (IR-1102, ADR-067 §Amendment).

    ``image`` is the box cropped from the stored PDF at ``CROP_DPI``; the
    Extractor's OCR text is never kept as the formula. ``latex`` and
    ``description`` stay empty until the transcription model answers; empty
    ``latex`` means the formula stays its crop. ``model`` is the model that
    replied. Stored like a Figure: nothing serves the image directly.
    """

    CROP_DPI = 300

    extraction = models.ForeignKey(PdfExtraction, on_delete=models.CASCADE, related_name="formulas")
    source_revision = models.UUIDField(editable=False)
    # The Extractor's element id, which the shaped Formula element names.
    name = models.CharField(max_length=255)
    page = models.PositiveIntegerField()
    bbox = models.JSONField(default=dict, blank=True)
    media_type = models.CharField(max_length=32, default="image/png")
    image = models.FileField(upload_to=formula_path, max_length=255)
    latex = models.TextField(blank=True)
    description = models.TextField(blank=True)
    equation_number = models.CharField(max_length=32, blank=True)
    model = models.CharField(max_length=255, blank=True)
    request = models.JSONField(default=dict, blank=True)
    # Set once a reply was read; a refused or unreadable one leaves ``latex`` empty.
    transcribed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["page", "pk"]

    def __str__(self):
        return f"Formula {self.pk} extraction={self.extraction_id} page={self.page}"


class ManuscriptMetadata(models.Model):
    """LlamaExtract's reading of one parsed Manuscript revision (IR-846).

    No longer written or read: LlamaExtract went with LlamaParse (IR-988,
    ADR-067). Rows already stored are kept, as LlamaParse raw results are.

    One row per extraction and source revision, so a replaced Manuscript's
    reading can never be mistaken for the current one: the suggestions read
    only the row whose ``source_revision`` is the Record's current one, and
    the task writes only under that same fence. ``result`` is the vendor's
    values and citations, admin only; nothing reads it but the Publish
    suggestions, which project it.
    """

    QUEUED, RUNNING, DONE, FAILED, REFUSED = "queued", "running", "done", "failed", "refused"
    STATUS = [
        (QUEUED, "Queued"),
        (RUNNING, "Running"),
        (DONE, "Done"),
        # Not read: the vendor failed or admission refused. Publish falls back.
        (FAILED, "Failed"),
        # Not sent: the disclosure gate refused just before sending.
        (REFUSED, "Refused"),
    ]

    extraction = models.ForeignKey(PdfExtraction, on_delete=models.CASCADE, related_name="metadata_readings")
    source_revision = models.UUIDField(editable=False)
    status = models.CharField(max_length=10, choices=STATUS, default=QUEUED)
    attempt = models.UUIDField(null=True, blank=True, editable=False)
    result = models.JSONField(default=dict, blank=True)
    # Null when the vendor never reported a charge.
    credits = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # When a worker claimed it: a reading's budget runs from here, not from
    # the time it waited in the queue behind other parses.
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["extraction", "source_revision"], name="manuscriptmetadata_one_per_revision",
            ),
        ]

    def __str__(self):
        return f"ManuscriptMetadata extraction={self.extraction_id} status={self.status}"


class RecordFile(models.Model):
    """
    A supplementary file an office files on a record it takes part in
    (`attach_file`, ADR-032 §10 as amended 2026-10-06). Not tied to an
    UploadSlot: owners file their documents through the slots instead.

    The file belongs to the office in `party`, not to the person who uploaded
    it, and only that office may remove it (ADR-032 §10, IR-476 amendment;
    `attachments.py`).
    """
    record      = models.ForeignKey("records.Record", on_delete=models.CASCADE, related_name="files")
    file        = models.FileField(upload_to=attachment_path)
    filename    = models.CharField(max_length=300)
    uploaded_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, related_name="record_files"
    )
    #: The office that filed it. RDCO files as `rdco`. Null
    #: only on a row backfilled from an uploader who was gone or not an office;
    #: no office may remove such a row, only the superuser in Django admin.
    party       = models.CharField(
        max_length=20, choices=Party.choices,
        null=True, blank=True,
    )
    created_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.filename


# ---------------------------------------------------------------------------
# Document requests (ADR-022, IR-262)
#
# A reviewer asking the owner for specific documents without a resubmission.
# Like ADR-021's tables, nothing deletes from these: a request changes `state`
# and the row is the history. The record's `awaiting_document` state is derived
# from open rows here and never stored.
# ---------------------------------------------------------------------------

class DocumentRequest(models.Model):
    """One party asking the owner for documents. ADR-022 §1."""

    record       = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, related_name="document_requests"
    )
    #: The assignment the request was made under. `party` is stored as well,
    #: because the assignment may close while the request is still open.
    assignment   = models.ForeignKey(
        "reviews.RecordAssignment", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="document_requests",
    )
    party        = models.CharField(
        max_length=20, choices=Party.choices
    )
    requested_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="document_requests_made",
    )
    #: Why, shown to the owner as written. Plain text, never markup.
    message      = models.TextField()
    state        = models.CharField(
        max_length=20, choices=DocumentRequestState.choices,
        default=DocumentRequestState.OPEN,
    )
    created_at   = models.DateTimeField(default=timezone.now)
    closed_at    = models.DateTimeField(null=True, blank=True)
    #: The Decision that withdrew this request, which is its reason (ADR-021
    #: §12, ADR-022 §3; IR-270). Null for a request its party withdrew, which
    #: records no reason (ADR-022 §4), or one that was fulfilled.
    closed_by_decision = models.ForeignKey(
        "reviews.Review", on_delete=models.RESTRICT,
        null=True, blank=True, related_name="closed_document_requests",
    )

    class Meta:
        ordering = ["record", "created_at", "pk"]
        indexes  = [models.Index(fields=["record", "state"])]

    def save(self, *args, **kwargs):
        # Request and clock move together, including fulfillment and a
        # rejected upload reopening a request. Bulk workflow withdrawals
        # close assignments too, so they do not leave a running clock.
        from django.db import transaction
        from apps.records.models import Record
        from apps.reviews.deadlines import sync_document_pause
        from apps.reviews.models import RecordAssignment

        with transaction.atomic():
            Record.objects.select_for_update().get(pk=self.record_id)
            assignment = (
                RecordAssignment.objects.select_for_update().get(pk=self.assignment_id)
                if self.assignment_id else None
            )
            super().save(*args, **kwargs)
            if assignment is not None:
                sync_document_pause(assignment, now=timezone.now())

    def __str__(self):
        return f"Record {self.record_id} | {self.party} | {self.state}"


class DocumentRequestItem(models.Model):
    """One document asked for. ADR-022 §1."""

    request    = models.ForeignKey(
        DocumentRequest, on_delete=models.CASCADE, related_name="items"
    )
    #: Chosen from the picklist. Null for a free-text "Other" item.
    slot       = models.ForeignKey(
        UploadSlot, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="request_items",
    )
    #: `slot.name` for a picklist item, the reviewer's words for "Other".
    label      = models.CharField(max_length=200)
    #: The upload that answered it. `SET_NULL`: deleting a file version must
    #: not delete the record that it was asked for.
    upload     = models.ForeignKey(
        RecordUpload, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="request_items",
    )
    state      = models.CharField(
        max_length=20, choices=DocumentRequestItemState.choices,
        default=DocumentRequestItemState.MISSING,
    )
    sort_order = models.PositiveIntegerField(default=0)
    #: The requesting party's reason, the last time it rejected an upload
    #: (ADR-022 §3.4, IR-263). The item itself goes back to `missing`, so this
    #: is what tells the owner why. Plain text, never markup.
    rejection_reason = models.TextField(blank=True, default="")
    #: When the requesting party last accepted or rejected an upload.
    decided_at = models.DateTimeField(null=True, blank=True)
    #: The requester's own Template for this item (IR-1381, ADR-022 Amendment
    #: 11): a file they uploaded or a copy of one from their My Templates, kept
    #: here so a later change to My Templates never changes what was asked for.
    #: Where set, it is offered instead of RDCO's Template for the slot.
    template      = models.FileField(upload_to=template_path, blank=True, default="")
    #: The name it downloads under.
    template_name = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["request", "sort_order", "pk"]

    def __str__(self):
        return f"Request {self.request_id} | {self.label} | {self.state}"


class UploadSeen(models.Model):
    """
    A person opened a supplied document version (ADR-022 Amendment 10,
    IR-1338). Until they do, it shows them as **New**; each reviewer's mark is
    their own. Private: read only for its own `user`, and decides nothing.
    """

    upload  = models.ForeignKey(RecordUpload, on_delete=models.CASCADE, related_name="seen_by")
    user    = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="uploads_seen")
    seen_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["upload", "user"], name="one_seen_mark_per_upload_user"),
        ]


class DocumentRejection(models.Model):
    """
    One rejection of one upload, kept for good (IR-1201, ADR-022 §3.4).
    Nothing is rejected any more (ADR-022 Amendment 10, IR-1338: a sent
    document is supplied); these rows are the history of rejections before.

    `reject_item` sent the item back to `missing`, forgot its upload and
    overwrote `item.rejection_reason`, which the owner's panel reads as "why
    it was sent back". This row is the history: which file was rejected, by
    whom, when and why, however many times the item goes round. Request data
    (ADR-022 §Amendment 5), so it is served only under `may_read_requests`.
    """

    item        = models.ForeignKey(
        DocumentRequestItem, on_delete=models.CASCADE, related_name="rejections"
    )
    #: `RESTRICT`: a rejected file is not deleted on its own, as one that
    #: answered a request is not (`versions.deletion_refused_reason`), but it
    #: goes when its Record does, through the cascade that removes the item.
    upload      = models.ForeignKey(
        RecordUpload, on_delete=models.RESTRICT, related_name="rejections"
    )
    rejected_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="document_rejections",
    )
    #: The requesting party's reason, as written. Plain text, never markup.
    reason      = models.TextField()
    created_at  = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"Upload {self.upload_id} | rejected {self.created_at:%Y-%m-%d}"
