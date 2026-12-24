"""
The people and objects the authorization matrix acts on (IR-615).

Built once for the whole matrix, from the shapes `seed_demo` already builds:
its six role accounts and its role-less superuser keep their emails, and the
in-review record is driven through the real acts -- `enter_at_adviser`, the
Adviser's `accept_and_route`, ITSO opening its seat -- exactly as
`seed_demo._scenario_new_model_at_rdco` does, stopping while ITSO reviews.
Nothing is written into a workflow table by hand that a real act would have
written, so a cell's outcome is the outcome a real record in that state gets.

Three accounts are added to seed_demo's, because the matrix needs a role in
more than one relation to the record: a second Student with no claim on
anything, a second ITSO member sitting in the pool unseated, and an ITSO
coordinator who is seated nowhere.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.documents.models import (
    DocumentKind, ExtractionFigure, PdfExtraction, RecordFile, RecordUpload, UploadSlot, UploadStatus,
)
from apps.documents.testing import real_pdf_bytes
from apps.documents.requests import ItemSpec, create_request, requesting_party
from apps.library.models import LibraryFolder, SavedFeed
from apps.records.management.commands.seed_demo import ADMIN_EMAIL, ROLE_ACCOUNTS
from apps.records.models import Classification, DeleteRequest, DownloadRequest, Record, RecordOwner, RecordType
from apps.reviews import revisions, seats
from apps.reviews.models import ReviewComment, ReviewerSeat, SavedReply
from apps.reviews.routing import accept_and_route, enter_at_adviser, route
from core.enums import CallStatus, Party, PipelineStatus, RecordTypeName, RequestStatus, RoleName, ThreadSeverity

#: The matrix's columns, in the order every table row lists them.
ROLES = (
    "anon",         # no credentials at all
    "other",        # a signed-in Student with no claim on anything here
    "owner",        # the Student who owns the record
    "adviser",      # the record's assigned Adviser, who routed it to ITSO
    "seated",       # an ITSO reviewer holding an open, opened seat on it
    "unseated",     # an ITSO member in the pool, with no seat on it
    "coordinator",  # an ITSO coordinator, seated nowhere
    "rdco",         # RDCO, which administers people's accounts, seated nowhere
    "admin",        # a Django superuser with no application role (IR-165)
    "sysadmin",     # the System Admin, which runs IRIS and holds no workflow access (IR-781)
)

#: An id no fixture has. Every object route is also fired with each of its ids
#: replaced by this one, and a refusal must read exactly like that response.
MISSING_PK = 2_000_000_000

PDF_BYTES = real_pdf_bytes()


def pdf(name="paper.pdf") -> SimpleUploadedFile:
    """A fresh upload each call: a request consumes the file it is sent."""
    return SimpleUploadedFile(name, PDF_BYTES, content_type="application/pdf")


@dataclass
class World:
    users: dict[str, User | None]
    objects: dict[str, object] = field(default_factory=dict)

    def value(self, name: str, attr: str = "pk"):
        return getattr(self.objects[name], attr)

    def record_of(self, name: str) -> Record:
        """The Record whose visibility governs knowing `name` exists."""
        obj = self.objects[name]
        if isinstance(obj, Record):
            return obj
        if isinstance(obj, ReviewerSeat):
            return obj.assignment.record
        if hasattr(obj, "record"):
            return obj.record
        if isinstance(obj, ExtractionFigure):
            return obj.extraction.record
        return obj.request.record   # a document-request item

    def restore_files(self) -> None:
        """
        Put back any fixture file a request removed from storage.

        A cell's database writes are rolled back, but a file deleted from disk
        is not: once an office's `DELETE files/<id>/` has run, the row comes
        back and its file does not, and every later read of it is a 500.
        """
        from django.core.files.base import ContentFile
        from django.db.models.fields.files import FieldFile

        for obj in self.objects.values():
            for model_field in obj._meta.concrete_fields:
                value = getattr(obj, model_field.attname, None)
                if isinstance(value, FieldFile) and value.name and not value.storage.exists(value.name):
                    value.storage.save(value.name, ContentFile(PDF_BYTES))

    def can_see(self, role: str, name: str) -> bool:
        """Is `name`'s Record in `visible_to()` for `role`? (IR-153)"""
        user = self.users[role]
        obj = self.objects[name]
        from apps.ai.models import AskRun, ChatAttachment, Conversation, ResearchRun, UniLinkSubmission
        from apps.notifications.models import Notification
        if isinstance(obj, (AskRun, Conversation, ResearchRun)):
            return user is not None and obj.user_id == user.pk
        if isinstance(obj, Notification):
            return user is not None and Notification.objects.visible_to(user).filter(pk=obj.pk).exists()
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
        if isinstance(obj, OutstandingToken):
            return role == "rdco"
        if isinstance(obj, User):
            return role == "rdco"
        from apps.accounts.models import RoleRequest
        if isinstance(obj, RoleRequest):
            return role == "rdco"
        from apps.accounts.models import AccountDeletionRequest
        if isinstance(obj, AccountDeletionRequest):
            return role == "sysadmin"   # ADR-051 §8 (IR-785)
        from apps.opportunities.models import Opportunity
        if isinstance(obj, Opportunity):
            return user is not None
        if isinstance(obj, (ChatAttachment, LibraryFolder, SavedFeed, SavedReply, UniLinkSubmission)):
            return user is not None and obj.owner_id == user.pk
        # A record type and its listed Requirements are on Guidelines for
        # anyone signed in (ADR-063 decision 7, IR-971).
        # An Area is on every picker and Discover's filter (IR-1397).
        if isinstance(obj, (RecordType, Classification)) or (isinstance(obj, UploadSlot) and obj.record_id is None):
            return user is not None
        # An Adviser's shown Templates, likewise (ADR-063 decision 8, IR-975).
        from apps.documents.models import AdviserTemplate
        if isinstance(obj, AdviserTemplate):
            return user is not None
        return Record.objects.visible_to(user).filter(pk=self.record_of(name).pk).exists()


def _user(email, role_name, first="Test", last="User", **extra) -> User:
    role = Role.objects.get_or_create(name=role_name)[0] if role_name else None
    return User.objects.create_user(
        email=email, password="IrisDemo123!", first_name=first, last_name=last,
        role=role, is_verified=True, consent_given=True, **extra,
    )


def _users() -> dict[str, User | None]:
    seeded = {
        role: _user(email, role, first, last) for email, first, last, role in ROLE_ACCOUNTS
    }
    admin = _user(ADMIN_EMAIL, None, "Iris", "Admin", is_staff=True, is_superuser=True)
    return {
        "anon": None,
        "other": _user("other-student@cit.edu", RoleName.STUDENT),
        "owner": seeded[RoleName.STUDENT],
        "adviser": seeded[RoleName.ADVISER],
        "seated": seeded[RoleName.ITSO],
        "unseated": _user("itso-pool@cit.edu", RoleName.ITSO),
        "coordinator": _user("itso-coordinator@cit.edu", RoleName.ITSO, is_office_coordinator=True),
        "rdco": seeded[RoleName.RDCO],
        "routing_officer": _user("rdco-routing@cit.edu", RoleName.RDCO),
        "admin": admin,
        "sysadmin": _user("matrix-sysadmin@cit.edu", RoleName.SYSTEM_ADMIN),
    }


def _user_with_photo(email) -> User:
    """A Student who has an account photo (IR-695), for the route that serves one."""
    import io

    from django.core.files.base import ContentFile
    from PIL import Image

    user = _user(email, RoleName.STUDENT, "Photo", "Person")
    jpeg = io.BytesIO()
    Image.new("RGB", (8, 8), "gray").save(jpeg, "JPEG")
    user.photo.save("photo.jpg", ContentFile(jpeg.getvalue()), save=False)
    user.photo_version = 1
    user.save(update_fields=["photo", "photo_version"])
    return user


def _record(title, owner, adviser=None, *, status=PipelineStatus.DRAFT, **extra) -> Record:
    record = Record.objects.create(
        title=title, abstract="A" * 60,
        record_type=RecordType.objects.get_or_create(name=RecordTypeName.THESIS_RESEARCH)[0],
        added_by=owner, adviser=adviser, pipeline_status=status,
        abstract_file=pdf(), **extra,
    )
    RecordOwner.objects.create(record=record, user=owner, is_primary=True)
    return record


def _fingerprint(*records: Record) -> None:
    """Give each record, and its versions, the SHA-256 of the file they hold."""
    digest = hashlib.sha256(PDF_BYTES).hexdigest()
    for record in records:
        Record.objects.filter(pk=record.pk).update(manuscript_sha256=digest)
        record.versions.update(manuscript_sha256=digest)
        record.manuscript_sha256 = digest


def _at_itso(title, users) -> Record:
    """A Thesis the Adviser accepted and routed to ITSO, whose reviewer opened it."""
    owner, adviser, itso = users["owner"], users["adviser"], users["seated"]
    record = _record(
        title, owner, adviser, requested_itso=True,
        ai_consent=True,
    )
    entry = enter_at_adviser(record, owner)
    seats.open_review(entry.seats.get(), adviser)
    rdco = users["routing_officer"]
    accept_and_route(record, adviser, to=[{"party": "rdco", "nominees": [rdco.pk]}], reason="Institutional review.")
    rdco_seat = ReviewerSeat.objects.get(assignment__record=record, assignment__party="rdco", reviewer=rdco)
    seats.open_review(rdco_seat, rdco)
    route(record, rdco, to=[{"party": Party.ITSO, "nominees": [itso.pk]}], reason="The method may be patentable.")
    seat = ReviewerSeat.objects.get(
        assignment__record=record, assignment__party=Party.ITSO, reviewer=itso,
    )
    seats.open_review(seat, itso)
    record.refresh_from_db()
    return record


def _figure(record) -> ExtractionFigure:
    """A stored Figure of the served Manuscript (IR-845)."""
    import uuid

    from django.core.files.base import ContentFile

    if record.manuscript_revision is None:
        # The submitted version and the stored file are one revision.
        record.manuscript_revision = uuid.uuid4()
        record.save(update_fields=["manuscript_revision"])
        record.versions.update(manuscript_revision=record.manuscript_revision)
    extraction, _ = PdfExtraction.objects.get_or_create(record=record, defaults={
        "kind": DocumentKind.MANUSCRIPT, "source_revision": record.manuscript_revision,
    })
    figure = ExtractionFigure(extraction=extraction, source_revision=record.manuscript_revision,
                              page=1, media_type="image/png")
    figure.image.save("figure.png", ContentFile(b"\x89PNG\r\n\x1a\n"), save=True)
    return figure


def build_world() -> World:
    users = _users()
    owner, other, itso = users["owner"], users["other"], users["seated"]
    world = World(users=users)
    o = world.objects

    # -- the record under review, and everything hanging off it ----------
    o["record"] = record = _at_itso("Matrix: a Thesis at ITSO", users)
    o["slot"] = slot = UploadSlot.objects.create(
        name="Endorsement", record_type=record.record_type,
        template=pdf("endorsement-form.pdf"), template_name="endorsement-form.pdf",
    )
    # A Manuscript Template to download (ADR-063 decision 4, IR-971).
    record_type = record.record_type
    record_type.manuscript_template.save("manuscript-format.pdf", pdf("manuscript-format.pdf"), save=False)
    record_type.manuscript_template_name = "manuscript-format.pdf"
    record_type.save(update_fields=["manuscript_template", "manuscript_template_name"])
    # Setup's reorder must name every listed requirement once: the cell sends this.
    from apps.documents.setup import listed_slots
    record_type.requirement_order = list(listed_slots(record_type.pk).values_list("pk", flat=True))[::-1]
    o["record_type"] = record_type
    # The Adviser's own proposal Template (ADR-063 decision 8, IR-975); the
    # reorder cell names each of theirs once.
    from apps.documents.models import AdviserTemplate
    o["adviser_template"] = adviser_template = AdviserTemplate.objects.create(
        owner=users["adviser"], title="Proposal format", position=1,
        file=pdf("proposal-format.pdf"), file_name="proposal-format.pdf",
    )
    adviser_template.order = [adviser_template.pk]
    o["upload"] = RecordUpload.objects.create(
        record=record, slot=slot, file=pdf("endorsement.pdf"), uploaded_by=owner,
    )
    o["upload_status"] = UploadStatus.objects.get_or_create(name="Reviewed")[0]
    o["record_file"] = RecordFile.objects.create(
        record=record, file=pdf("itso-note.pdf"), filename="itso-note.pdf",
        uploaded_by=itso, party=Party.ITSO,
    )
    o["document_request"] = document_request = create_request(
        record, itso, party=requesting_party(record, itso, Party.ITSO),
        message="Please attach the signed endorsement.",
        # It carries ITSO's own Template (IR-1381), so that route reads a file.
        specs=[ItemSpec(slot=slot, label="", template=pdf("endorsement-form.pdf"),
                        template_name="endorsement-form.pdf")],
    )
    o["document_request_item"] = document_request.items.get()

    o["version"] = record.versions.get(number=1)
    o["figure"] = _figure(record)
    # The owner's, so only the owner may edit it (IR-419).
    o["review_comment"] = ReviewComment.objects.create(
        record=record, author=owner, body="Is the endorsement enough?", version=o["version"],
    )
    # A sent ITSO Must fix thread (IR-874): ITSO's, so its seated reviewer
    # owns its severity, and the owner answers it rather than resolving it.
    o["review_thread"] = ReviewComment.objects.create(
        record=record, author=itso, body="Cite the prior-art search.", version=o["version"],
        party=Party.ITSO, severity=ThreadSeverity.MUST_FIX,
    )

    # -- a record still at its Adviser's step, with the review opened ----
    # The acts that happen there (accept & route, decide) are fired on this
    # one: on `record` the Adviser's part is over, so a refusal there would
    # say "not now", not "not you".
    o["at_adviser"] = at_adviser = _record(
        "Matrix: a Thesis at its Adviser", owner, users["adviser"], requested_itso=True,
        ai_consent=True,
    )
    seats.open_review(enter_at_adviser(at_adviser, owner).seats.get(), users["adviser"])

    # -- a record ITSO asked to be revised --------------------------------
    o["revising"] = revising = _at_itso("Matrix: a Thesis awaiting revision", users)
    o["revision_request"] = revisions.request_revision(revising, itso, reason="Cite the prior art.")

    # -- the public catalogue and the request queues ---------------------
    o["published"] = published = _record(
        "Matrix: a published Thesis", owner, users["adviser"], status=PipelineStatus.PUBLISHED,
    )
    # The fingerprint an upload through the API stores, which `_record`'s ORM
    # write skips. The first-page image is keyed by it (IR-1241), so without
    # one a permitted reader is told there is nothing to draw.
    _fingerprint(record, published)
    # The owner's Comment on the published paper (IR-690): only its writer edits or deletes it.
    from apps.records.models import PublicComment
    o["public_comment"] = PublicComment.objects.create(record=published, author=owner, body="Thanks for reading.")
    # A Comment `other` reported (IR-691): RDCO or the System Admin dismisses its report.
    from apps.records.models import CommentReport
    o["reported_comment"] = reported = PublicComment.objects.create(
        record=published, author=owner, body="Buy followers here.",
    )
    CommentReport.objects.create(comment=reported, reporter=other, reason="spam", reported_text=reported.body)
    o["download_request"] = DownloadRequest.objects.create(
        record=published, requested_by=other, note="For my thesis.",
    )
    # An "Also published in" entry waiting for RDCO (IR-1387).
    from apps.records.models import ExternalPublication
    o["publication_entry"] = ExternalPublication.objects.create(
        record=published, added_by=owner, kind="journal", venue="Matrix Journal", year=2026,
        doi="10.1000/matrix",
    )
    o["download_grant"] = DownloadRequest.objects.create(
        record=published, requested_by=other, status=RequestStatus.APPROVED, note="For my thesis.",
        grant_expires_at=timezone.now() + timedelta(days=30),
    )
    pending = _record(
        "Matrix: a Thesis its owner asked to delete", owner, users["adviser"],
        status=PipelineStatus.PENDING_DELETE,
    )
    o["delete_request"] = DeleteRequest.objects.create(
        record=pending, requested_by=owner, previous_pipeline_status=PipelineStatus.PUBLISHED,
    )
    from apps.accounts.models import RoleRequest, SystemSetting
    from apps.ai.models import AskRun, ChatAttachment, Conversation, ResearchRun, Turn, UniLinkSubmission
    from apps.notifications.models import Notification, NotificationType
    from apps.opportunities.models import Opportunity
    from rest_framework_simplejwt.tokens import RefreshToken
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
    token = RefreshToken.for_user(other)
    o["session_token"] = OutstandingToken.objects.get(jti=token["jti"])
    o["reviewer_target"] = users["unseated"]
    o["target_user"] = users["other"]
    o["photo_user"] = _user_with_photo("matrix-photo@cit.edu")
    o["role_request"] = RoleRequest.objects.create(user=other, requested_role=users["adviser"].role)
    # IR-785: someone with nothing in review asks to delete their account.
    from apps.accounts.models import AccountDeletionRequest
    leaving = User.objects.create_user(
        email="matrix-leaving@cit.edu", password="unused", first_name="Leaving", last_name="Person",
        role=users["other"].role, is_verified=True,
    )
    o["deletion_request"] = AccountDeletionRequest.objects.create(user=leaving)
    SystemSetting.objects.get_or_create(key="matrix-setting", defaults={"value": "test"})
    o["assignment"] = record.assignments.get(party=Party.ITSO)
    o["seat"] = o["assignment"].seats.get(reviewer=itso)
    o["conversation"] = Conversation.objects.create(user=owner, title="Private matrix conversation")
    o["attachment"] = ChatAttachment.objects.create(
        owner=owner, data=b"image", media_type="image/jpeg", width=1, height=1)
    # IR-1454: an idea sent to UniLink is private to the person who sent it.
    o["unilink_submission"] = UniLinkSubmission.objects.create(
        owner=owner, kind="text", title="Private matrix idea", text="We study floods. We need river levels.")
    o["turn"] = Turn.objects.create(conversation=o["conversation"], question="PRIVATE_TURN_QUESTION",
                                    answer="PRIVATE_TURN_ANSWER", state="no_sources")
    o["ask_run"] = AskRun.objects.create(
        user=owner, conversation=o["conversation"], state="cancelled",
        deadline_at=timezone.now()+timedelta(minutes=1),
    )
    o["research_run"] = ResearchRun.objects.create(user=owner, conversation=o["conversation"])
    o["notification"] = Notification.objects.create(
        recipient=owner, notif_type=NotificationType.objects.first(), message="Private matrix notification",
    )
    o["other_notification"] = Notification.objects.create(
        recipient=other, notif_type=NotificationType.objects.first(), message="Other reader notification",
    )
    o["student_broadcast"] = Notification.objects.create(
        broadcast_to_role=owner.role, notif_type=NotificationType.objects.first(), message="Student broadcast",
    )
    o["office_broadcast"] = Notification.objects.create(
        broadcast_to_role=itso.role, notif_type=NotificationType.objects.first(), message="ITSO broadcast",
    )
    o["opportunity"] = Opportunity.objects.create(
        title="Matrix opportunity", due_date=timezone.now().date()+timedelta(days=10),
        posted_by=users["rdco"], opportunity_type="conference", location="Cebu City",
        external_url="https://example.org/call", description="A matrix call.",
        status=CallStatus.CONFIRMED,
    )
    # A complete Call, so an allowed edit is answered 200, not 400 (IR-760).
    o["area"] = matrix_area = Classification.objects.get_or_create(name="Matrix Area")[0]
    o["opportunity"].areas.set([matrix_area])
    # IR-577: a saved feed is private to its owner, so every other account is
    # refused it as it would a missing one.
    o["feed"] = SavedFeed.objects.create(
        owner=owner, name="Owner fixture feed", query={"q": "flood"},
    )
    # IR-572: a reader's folder is private to its owner in the same way.
    o["folder"] = LibraryFolder.objects.create(owner=owner, name="Owner fixture folder")
    # IR-877: a saved reply is private to its owner in the same way.
    o["saved_reply"] = SavedReply.objects.create(
        owner=owner, title="Owner fixture reply", body="Thank you, this reads well.",
    )
    o["adviser_opportunity"] = Opportunity.objects.create(
        title="Adviser's matrix opportunity", due_date=timezone.now().date()+timedelta(days=10),
        posted_by=users["adviser"], opportunity_type="conference", location="Cebu City",
        external_url="https://example.org/call", description="A matrix call.",
        status=CallStatus.CONFIRMED,
    )
    o["adviser_opportunity"].areas.set([matrix_area])
    # IR-762: an Adviser's Call waiting for RDCO, seen only by its Adviser and RDCO.
    o["pending_opportunity"] = Opportunity.objects.create(
        title="Adviser's waiting call", due_date=timezone.now().date()+timedelta(days=10),
        posted_by=users["adviser"], opportunity_type="conference", location="Cebu City",
        external_url="https://example.org/call", description="A matrix call.",
        status=CallStatus.PENDING,
    )
    o["pending_opportunity"].areas.set([matrix_area])
    return world
