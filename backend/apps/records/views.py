import logging
from io import BytesIO

from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.settings import api_settings
from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.db import transaction
from django.db.models import Count
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter

from core.enums import (
    DELETE_REVIEW_STATUSES,
    PUBLICLY_VISIBLE_STATUSES,
    EmbargoState,
    PipelineStatus,
    RecordTypeName,
    RequestStatus,
)
from . import embargo, ip_release, lifecycle, rdco_acts, unlisted
from core.permissions import (
    IsAdmin,
    IsAuthor,
    IsRDCO,
    IsRecordOwner,
    IsStaff,
    IsSystemAdmin,
    MayReleaseEmbargo,
    MayReleaseIp,
    may_read_record_documents,
    MaySetEmbargo,
)
from .download_service import (
    DownloadRequestAlreadyDecided,
    GrantNotLive,
    NoteRequired,
    OwnDownloadRequest,
    cancel_download_request,
    clean_note,
    decide_download_request,
    revoke_download_grant,
)
# PUBLICLY_VISIBLE_STATUSES is imported from core.enums above, not from
# .models: IR-153 added it to this line while IR-135 moved the definition into
# core.enums, and taking it from both was a redefinition. The models module
# still re-exports it, so either import resolves -- the canonical one wins.
from .models import Record, DownloadRequest, DeleteRequest
from .public_comments import CommentPostBurstThrottle, CommentPostThrottle
from .serializers import (
    RecordListSerializer,
    RecordDetailSerializer,
    MyResearchSerializer,
    RecordWriteSerializer,
    DownloadRequestSerializer,
    DeleteRequestSerializer,
)
from .completion import with_completion_year
from .filters import RecordFilter, RecordOrderingFilter
from .services import ImportChoices, check_import_pdf, check_import_row, soft_delete_record, parse_excel_import
from apps.notifications.services import (
    notify_new_record,
    notify_download_request,
    notify_delete_approved,
    notify_delete_declined,
)
from apps.audit.services import create_audit_event
from apps.reviews.routing import RoutingError, enter_at_adviser

logger = logging.getLogger(__name__)


def _request_fields(request):
    """
    A document request's body as plain fields, and the files sent with it.

    JSON as it always was; or multipart (IR-1381), where `items` arrives as a
    JSON string beside each item's Template as `template_<index>`. Anything
    that is not valid JSON is left for the serializer to refuse.
    """
    import json

    if not request.FILES and not isinstance(request.data.get("items"), str):
        return request.data, {}
    fields = {key: request.data.get(key) for key in ("message", "party") if key in request.data}
    items = request.data.get("items")
    try:
        fields["items"] = json.loads(items) if isinstance(items, str) else items
    except ValueError:
        fields["items"] = items
    return fields, request.FILES



#: Said when anyone tries to set the IP kind by hand (IR-1356, ADR-077).
IP_KIND_IS_DERIVED = (
    "The IP kind isn't set by hand any more: it shows once ITSO marks the paper's IP document Filed."
)

class RecordViewSet(viewsets.ModelViewSet):
    """
    GET    /records/           -- published records (anyone authenticated)
    POST   /records/           -- create (student/adviser+)
    GET    /records/<id>/      -- detail
    PATCH  /records/<id>/      -- update (owner only, not yet approved)
    DELETE /records/<id>/      -- soft delete / create DeleteRequest
    """
    # Restrict pk lookups to integers so that sub-paths like record-types/,
    # classifications/, etc. are not consumed by this ViewSet's detail route.
    lookup_value_regex = r'\d+'
    filter_backends  = [DjangoFilterBackend, SearchFilter, RecordOrderingFilter]
    filterset_class  = RecordFilter
    search_fields    = ["title", "abstract", "authors__name"]
    ordering_fields  = ["created_at", "year_accomplished", "title", "access_count"]
    ordering         = ["-created_at"]

    def get_queryset(self):
        # One visibility predicate, applied on EVERY action (IR-153). This
        # previously filtered only on "list" and returned the bare manager for
        # everything else, so GET /records/<id>/ served any record -- including
        # unpublished drafts -- to any authenticated account.
        #
        # Filtering here rather than raising in a permission class is what makes
        # the refusal a 404: DRF's get_object() looks the record up in this
        # queryset, so "not yours" and "does not exist" produce the same
        # response and the API never confirms someone else's draft exists.
        qs = Record.objects.visible_to(self.request.user).select_related(
            "classification", "psced", "record_type", "adviser", "ai_overview"
        ).prefetch_related("owners__user", "authors")

        if self.action in ("metadata_suggestions", "retry_extraction", "related_research", "duplicate_matches", "acknowledge_duplicates"):
            # The Publish dialog's prefill is the manuscript's own text, offered
            # to the person publishing it (IR-406; IR-374 spec Appendix D:
            # "the owner through visible_to(), with a 404 otherwise").
            # visible_to() also admits office staff, the assigned adviser and,
            # on a published record, every signed-in user; narrowing here makes
            # their refusal the same 404 as a missing record.
            qs = qs.filter(owners__user=self.request.user)

        if self.action in ("list", "facets"):
            # Discover is a public catalogue, not an authorization boundary, so
            # it narrows further. visible_to() is wider than the catalogue --
            # it also admits your own drafts and, for staff, everything -- and
            # browse must not surface either. Own records live at
            # /records/mine/ (MyRecordsViewSet). This filter only ever removes
            # rows from what visible_to() already allowed. `facets` offers the
            # filter choices for exactly this catalogue (IR-560).
            qs = qs.filter(pipeline_status__in=PUBLICLY_VISIBLE_STATUSES)

        if self.action == "list":
            # distinct=True on the count: the college/department filters join
            # through owners.
            qs = qs.annotate(file_count=Count("files", distinct=True))
        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return RecordListSerializer
        if self.action in ("create", "update", "partial_update"):
            return RecordWriteSerializer
        return RecordDetailSerializer

    def get_permissions(self):
        # "submit" belongs here too: it transitions someone's draft into the
        # review pipeline, which is exactly the kind of object-level action
        # update/partial_update/destroy are already gated on. It was missing --
        # any authenticated user (not just the owner or staff) could submit
        # another user's draft. Found while wiring the Submit Disclosure wizard
        # (IR-88); see apps/records/tests.py::SubmitOwnershipTests.
        # Creation is role-gated: the SRS names the actor of "Create IP
        # Disclosure Draft" as "Record Owner (Student or Adviser)". There was no
        # gate at all here -- any authenticated user, including the offices that
        # later clear the record, could author one (IR-165).
        if self.action == "create":
            return [IsAuthenticated(), IsAuthor()]
        # Editing details and submitting are an owner's alone (IR-507, ADR-032
        # §10 Amendment): no office edits or submits a record that is not
        # theirs, so submission's consent is always an owner's. When an owner
        # may edit is `update()`'s question (`versions.details_editable`).
        # Deleting is an owner's too (IR-508): no office deletes a student's
        # draft or files a delete request in their name. What a delete does in
        # each state is `perform_destroy`'s, and `destroy()` refuses a second one.
        # Naming the Contact person is an owner's alone (ADR-051 decision 27,
        # IR-801): RDCO, the Adviser and the offices have no say.
        if self.action in ("update", "partial_update", "submit", "destroy", "duplicate_matches",
                           "acknowledge_duplicates", "contact_person", "visibility"):
            return [IsAuthenticated(), IsRecordOwner()]
        if self.action == "embargo_set":
            return [IsAuthenticated(), MaySetEmbargo()]
        if self.action == "embargo_release":
            return [IsAuthenticated(), MayReleaseEmbargo()]
        if self.action == "ip_release":
            return [IsAuthenticated(), MayReleaseIp()]
        # RDCO's three acts on a paper in review (ADR-051 §10, IR-797): a role
        # gate before any lookup, so a refusal reads the same for a paper that
        # does not exist. What each does, and the lock it takes, is `rdco_acts`.
        if self.action in ("replace_adviser", "add_owner", "rdco_withdraw", "publish_unlisted"):
            return [IsAuthenticated(), IsRDCO()]
        if self.action == "tags":
            # Staff-only per the action's own docstring -- ownership is not
            # enough here. Same dead-permission_classes-kwarg bug as "submit"
            # (see the comment above and apps/records/tests.py::TagsPermissionTests).
            return [IsAuthenticated(), IsStaff()]
        # super(), not a hardcoded [IsAuthenticated()], so that an @action's own
        # permission_classes kwarg is actually honoured -- that's what consults
        # it. Hardcoding the fallback silently killed the IsStaff on
        # import_excel and download_template (any authenticated user could bulk-
        # import straight-to-published records, bypassing review entirely).
        # Identical behaviour for actions without a kwarg: DEFAULT_PERMISSION_CLASSES
        # is exactly [IsAuthenticated]. See tests.py::DeadPermissionKwargSweepTests.
        return super().get_permissions()

    @transaction.atomic
    def perform_create(self, serializer):
        from .models import RecordOwner
        record = serializer.save(
            added_by=self.request.user, pipeline_status=lifecycle.INITIAL_STATUS
        )
        # Add the creator as the primary owner automatically
        RecordOwner.objects.create(record=record, user=self.request.user, is_primary=True)
        # The paper keeps its Contact person's AI answer from here on (ADR-054
        # decisions 9-10, IR-791). The creator is the Contact person.
        from .ai_answer import store_on_new_draft
        store_on_new_draft(record, self.request.user)
        # Record starts as draft — notification fires only when the owner calls /submit/
        self._queue_manuscript_extraction_if_present(serializer, record)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        """
        An owner edits only a `draft`, or a record awaiting their revision
        (IR-507, ADR-032 §10 Amendment). Refused here, before the body is
        validated, so "not now" is what the owner hears first. A 400, not a
        403: the owner is the right person at the wrong moment, as with
        `submit/` on a non-draft. What may change is the serializer's question.
        `partial_update` comes through here too.
        """
        from .versions import details_editable

        record = self.get_object()
        Record.objects.select_for_update().get(pk=record.pk)
        record = self.get_object()
        if not details_editable(record):
            return Response(
                {"detail": "This record's details can be edited only while it is a draft "
                           f"or a revision is asked for, and it is '{record.pipeline_status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        record = serializer.save()
        self._queue_manuscript_extraction_if_present(serializer, record)

    def _queue_manuscript_extraction_if_present(self, serializer, record):
        # The canonical writer removes unchanged bytes from validated_data.
        # A changed revision is extracted only at the submission boundary.
        if "abstract_file" not in serializer.validated_data:
            return

        from apps.documents.sources import reset_manuscript
        from .versions import manuscript_awaits_submission

        reset_manuscript(record, defer=manuscript_awaits_submission(record))

    @action(detail=True, methods=["get"], url_path="duplicate-matches")
    def duplicate_matches(self, request, pk=None):
        """Current owner-visible likely matches for Publish's Details and Review."""
        from .duplicates import acknowledgement_basis, exact_matches, likely_matches

        record = self.get_object()
        exact = exact_matches(request.user, record.pk, record.manuscript_sha256)
        likely = likely_matches(request.user, record)
        return Response({"exact": exact, "likely": likely,
                         "acknowledged": bool(likely) and record.duplicate_acknowledgement == acknowledgement_basis(record, likely)})

    @action(detail=True, methods=["post"], url_path="acknowledge-duplicates")
    @transaction.atomic
    def acknowledge_duplicates(self, request, pk=None):
        from .duplicates import ExactDuplicate, acknowledgement_basis, exact_matches, likely_matches

        record = self.get_object()
        Record.objects.select_for_update().get(pk=record.pk)
        record.refresh_from_db()
        exact = exact_matches(request.user, record.pk, record.manuscript_sha256)
        if exact:
            raise ExactDuplicate(exact)
        likely = likely_matches(request.user, record)
        ids = sorted(item["id"] for item in likely)
        supplied = request.data.get("candidate_ids", [])
        if not isinstance(supplied, list) or any(type(item) is not int for item in supplied) or sorted(supplied) != ids:
            return Response({"code": "acknowledgement_required", "detail": "Review the current likely matches.", "matches": likely}, status=409)
        record.duplicate_acknowledgement = acknowledgement_basis(record, likely) if likely else ""
        record.save(update_fields=["duplicate_acknowledgement"])
        return Response({"acknowledged": bool(likely), "matches": likely})

    def destroy(self, request, *args, **kwargs):
        """
        A record already awaiting a delete decision is not deleted again
        (IR-508). A soft delete is legal from every status, so without this a
        second DELETE removed the record outright and skipped RDCO's decision,
        leaving its request pending against a deleted record. A 400: the owner
        is the right person at the wrong moment, as with the record update.
        """
        record = self.get_object()
        if record.pipeline_status == PipelineStatus.PENDING_DELETE:
            return Response(
                {"detail": "A delete decision is already pending for this record."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    def perform_destroy(self, instance):
        """
        The owner's delete, by status (IR-508), and who is told (IR-517).

        Accepted work goes through the delete request flow (RDCO review);
        DELETE_REVIEW_STATUSES, not the public set -- see core.enums (IR-264).
        Anything else is soft-deleted now, which withdraws a record in review
        (`reviews.withdrawal`). The notices go after commit and never raise.
        """
        from apps.notifications.services import (
            notify_delete_requested,
            notify_record_deleted,
            notify_record_withdrawn,
        )
        from apps.reviews.withdrawal import open_review_work

        actor = self.request.user
        with transaction.atomic():
            if instance.pipeline_status in DELETE_REVIEW_STATUSES:
                delete_request = DeleteRequest.objects.create(
                    record=instance,
                    requested_by=actor,
                    previous_pipeline_status=instance.pipeline_status,
                )
                lifecycle.apply(instance, lifecycle.WorkflowEvent.REQUEST_DELETE, actor)
                transaction.on_commit(
                    lambda: notify_delete_requested(delete_request, requested_by=actor)
                )
                return

            in_review = instance.pipeline_status == PipelineStatus.IN_REVIEW
            # A draft's co-owners never saw it (IR-1227), so its deletion is
            # news to nobody; a rejected record's owners are told.
            draft = instance.pipeline_status == PipelineStatus.DRAFT
            # Read before the withdrawal closes it: whose work is ending.
            work = open_review_work(instance) if in_review else None
            soft_delete_record(instance, deleted_by=actor)
            if in_review:
                transaction.on_commit(lambda: notify_record_withdrawn(
                    instance, withdrawn_by=actor,
                    seats=work.seats, requesting_parties=work.requesting_parties,
                ))
            elif not draft:
                transaction.on_commit(lambda: notify_record_deleted(instance, deleted_by=actor))

    # get_permissions() below is a full override with no super() fallback, so a
    # permission_classes kwarg here would never actually run -- that's exactly
    # how this action ended up unprotected despite looking otherwise. Real
    # enforcement is the "submit" branch in get_permissions().
    @action(detail=True, methods=["post"])
    @transaction.atomic
    def submit(self, request, pk=None):
        """
        POST /records/<id>/submit/

        Transition a new draft record into the pipeline.
        Every record type enters review at its assigned Adviser.

        Rules:
          - Record must be in 'draft' status.
          - An Adviser must be assigned and cannot own the record.
          - record_type must be set.

        Revised work uses the dedicated resubmission action.
        """
        record = self.get_object()  # enforces IsRecordOwner object permission
        Record.objects.select_for_update().get(pk=record.pk)
        record = self.get_object()

        if record.pipeline_status != PipelineStatus.DRAFT:
            return Response(
                {"detail": f"Record is in '{record.pipeline_status}' status and cannot be submitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not record.record_type:
            return Response(
                {"detail": "A record type must be selected before the record can be submitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not record.adviser_id:
            return Response(
                {"detail": "An adviser must be assigned before a record can be submitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if record.derived_from_id and not record.abstract_file:
            return Response(
                {"abstract_file": "Upload the full manuscript before submitting this continuation."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if record.owners.filter(user_id=record.adviser_id).exists():
            return Response(
                {"detail": "A record's adviser cannot also be one of its owners."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from .duplicates import acknowledgement_basis, enforce_exact, likely_matches, lock_digest
        lock_digest(record.manuscript_sha256)
        enforce_exact(request.user, record.pk, record.manuscript_sha256)
        likely = likely_matches(request.user, record)
        if likely and record.duplicate_acknowledgement != acknowledgement_basis(record, likely):
            return Response({"code": "acknowledgement_required", "detail": "Review and acknowledge the likely matches before submitting.", "matches": likely}, status=409)
        try:
            # Assignment, entry seat and v1 commit together. Submitting asks for
            # no consent and stamps none (ADR-054 decision 1, IR-791): the paper
            # already carries its Contact person's answer from its draft.
            with transaction.atomic():
                enter_at_adviser(record, actor=request.user)
        except RoutingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        # Notify the correct party — never raises (wrapped inside the service)
        notify_new_record(record, submitted_by=request.user)

        # Nothing is sent to AI from here (ADR-054 decision 16, IR-791): the
        # paper's answer is stored with its draft, so the gate decided at upload
        # and an act that opens it later (an embargo or IP release, or the
        # owner's No-to-Yes choice) queues the paper itself.

        return Response(
            {"detail": "Record submitted successfully. The adviser has been notified."},
            status=status.HTTP_200_OK,
        )

    def _paper_under_lock(self):
        record = self.get_object()  # a 404 for a paper they can't see, then a 403
        Record.objects.select_for_update().get(pk=record.pk)
        return self.get_object()

    def _submitted_paper_under_lock(self):
        record = self._paper_under_lock()
        if record.pipeline_status == PipelineStatus.DRAFT:
            raise serializers.ValidationError({"detail": embargo.NOT_SUBMITTED})
        return record

    @action(detail=True, methods=["post"], url_path="embargo-set")
    @transaction.atomic
    def embargo_set(self, request, pk=None):
        """
        POST /records/<id>/embargo-set/  {"embargoed_until": date}

        The Adviser or RDCO gives a submitted paper's embargo a review date,
        moves it, or embargoes a released paper again (ADR-052 §5 as amended for
        IR-882, IR-812). Owners can't. The date is required, so this never blanks
        one; a date is a reminder and ends nothing.
        """
        record = self._submitted_paper_under_lock()
        until = embargo.until_from(request.data)
        return Response(embargo.set_embargo(record, until, actor=request.user))

    @action(detail=True, methods=["post"], url_path="embargo-release")
    @transaction.atomic
    def embargo_release(self, request, pk=None):
        """
        POST /records/<id>/embargo-release/

        The Adviser or RDCO ends an active embargo and sends the paper on to the
        AI (ADR-052 §6, §10, IR-812). Who may ask is checked before where the
        embargo stands, so a refusal says nothing about it.
        """
        record = self._submitted_paper_under_lock()
        if record.embargo_state != EmbargoState.ACTIVE:
            return Response(
                {"detail": embargo.NOTHING_TO_RELEASE}, status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(embargo.release_embargo(record, actor=request.user))

    @action(detail=True, methods=["post"], url_path="ip-release")
    @transaction.atomic
    def ip_release(self, request, pk=None):
        """
        POST /records/<id>/ip-release/

        ITSO releases an IP-marked paper for the AI and sends it on (ADR-052 §11,
        IR-813; ITSO since IR-1355). The mark stays. Who may ask is checked before whether there is a
        mark to release, so a refusal says nothing about the paper.
        """
        record = self._paper_under_lock()
        refused = ip_release.why_not_releasable(record)
        if refused is not None:
            return Response({"detail": refused}, status=status.HTTP_400_BAD_REQUEST)
        return Response(ip_release.release_ip(record, actor=request.user))

    @action(detail=True, methods=["post"], url_path="replace-adviser")
    @transaction.atomic
    def replace_adviser(self, request, pk=None):
        """
        POST /records/<id>/replace-adviser/  {"adviser": <user id>, "reason": optional}

        RDCO names another account holding the Adviser role on a paper whose
        Adviser review is open (ADR-051 §10, IR-797). The old Adviser's seat is
        withdrawn and the new one is seated; both are told in-app.
        """
        record = self._paper_under_lock()
        body = request.data if isinstance(request.data, dict) else {}
        return Response(rdco_acts.replace_adviser(
            record, body.get(rdco_acts.ADVISER_FIELD), actor=request.user,
            reason=body.get("reason", ""),
        ))

    @action(detail=True, methods=["post"], url_path="add-owner")
    @transaction.atomic
    def add_owner(self, request, pk=None):
        """
        POST /records/<id>/add-owner/  {"email": "..."} or {"user": <id>}

        RDCO adds an existing, active, verified account as an owner of a paper
        in review (ADR-051 §10, IR-797). The Contact person does not change.
        `user` is the account the name picker chose (IR-1386).
        """
        record = self._paper_under_lock()
        body = request.data if isinstance(request.data, dict) else {}
        return Response(rdco_acts.add_owner(
            record, body.get("email"), actor=request.user, user=body.get("user"),
        ))

    @action(detail=True, methods=["post"], url_path="contact-person", url_name="contact-person")
    @transaction.atomic
    def contact_person(self, request, pk=None):
        """
        POST /records/<id>/contact-person/  {"owner": <user id>}

        Any owner names another owner of the same paper its Contact person, who
        gets the review emails from then on (ADR-051 decision 27, IR-801). Every
        record type, any time until the paper is deleted. 404 for a paper the
        caller can't see, 403 for one they don't own, 400 for a target who isn't
        an owner, is closed, or already is the Contact person.
        """
        from .contact_person import OWNER_FIELD, change_contact_person

        record = self._paper_under_lock()
        body = request.data if isinstance(request.data, dict) else {}
        return Response(change_contact_person(record, body.get(OWNER_FIELD), actor=request.user))

    @action(detail=True, methods=["put"], url_path="visibility", url_name="visibility")
    @transaction.atomic
    def visibility(self, request, pk=None):
        """
        PUT /records/<id>/visibility/  {"proposal_visibility": "private" | "discoverable"}

        An owner lets other users find their Proposal, or stops that at once,
        while it is in review (ADR-032 §8, IR-1453). 404 for a paper the caller
        can't see, 403 for one they don't own, 400 for any other type or state.
        """
        from .proposal_visibility import FIELD, set_visibility

        record = self._paper_under_lock()
        body = request.data if isinstance(request.data, dict) else {}
        return Response(set_visibility(record, body.get(FIELD), actor=request.user))

    @action(detail=True, methods=["post"], url_path="withdraw", url_name="withdraw")
    @transaction.atomic
    def rdco_withdraw(self, request, pk=None):
        """
        POST /records/<id>/withdraw/  {"reason": "..."}

        RDCO withdraws a paper in review, with a required reason (ADR-051 §10,
        IR-797), by the path an owner's deletion takes: the review ends, and the
        owners and the people whose work ends are told.
        """
        record = self._paper_under_lock()
        body = request.data if isinstance(request.data, dict) else {}
        return Response(rdco_acts.withdraw(record, body.get("reason"), actor=request.user))

    @action(detail=True, methods=["post"], url_path="publish-unlisted")
    @transaction.atomic
    def publish_unlisted(self, request, pk=None):
        """
        POST /records/<id>/publish-unlisted/  {"note": optional}

        RDCO publishes an Unlisted paper once its embargo is released (ADR-047
        §10, IR-878). An embargoed paper is refused with a 400 naming the
        embargo; nothing about its review reopens.
        """
        record = self._paper_under_lock()
        body = request.data if isinstance(request.data, dict) else {}
        return Response(unlisted.publish_unlisted(record, body.get("note", ""), actor=request.user))

    @action(detail=True, methods=["get"])
    def manuscript(self, request, pk=None):
        """
        GET /records/<id>/manuscript/ — the paper itself, for a reader.

        **This replaces a link that has been dead since IR-152** (ADR-031).
        `RecordSerializer` emits `abstract_file` as a `/media/` URL, and
        IR-152 removed both the nginx `/media/` block and Django's `DEBUG`
        `static()` route, so nothing has served that path in any environment.
        Every "View Paper" button and every citation followed to its page hit
        a 404.

        Served inline rather than as an attachment: the reader renders it in
        the page (IR-335), and `as_attachment` would make the browser offer a
        save dialog instead. `Accept-Ranges` is what lets that renderer fetch
        pages rather than the whole file up front.

        `get_object()` resolves through `visible_to(user)`, so a reader
        without access gets the same 404 as a missing record — never a 403,
        which would confirm the record exists.

        While an owner's revised manuscript is not yet submitted, everyone
        else reads the latest version's (`versions.served_manuscript`,
        IR-273): no reviewer is handed a file nobody submitted.
        """
        from .download_service import resolve_served_manuscript

        record = self.get_object()
        handle, filename = resolve_served_manuscript(record, request.user)
        if handle is None:
            return Response(
                {"detail": "No paper has been uploaded for this record."},
                status=status.HTTP_404_NOT_FOUND,
            )

        create_audit_event(
            "DOWNLOAD", request.user, record=record,
            metadata={"source": "manuscript", "inline": True},
        )
        response = FileResponse(
            handle, content_type="application/pdf", as_attachment=False,
            filename=filename,
        )
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        response["Accept-Ranges"] = "bytes"
        response["Cache-Control"] = "private, no-store"
        # The identity of these bytes (IR-583): a highlight names it, and is
        # refused if the paper has been replaced since.
        from .versions import served_manuscript_identity

        revision, _sha256 = served_manuscript_identity(record, request.user)
        if revision is not None:
            response["X-Manuscript-Revision"] = str(revision)
        return response

    @action(detail=True, methods=["get"], url_path="first-page", url_name="first-page")
    def first_page(self, request, pk=None):
        """
        GET /records/<id>/first-page/ -- the small image beside a Discover
        row (IR-1241, `first_page.py`).

        Read as the paper is: `get_object()` resolves through
        `visible_to(user)`, so a reader without access gets the 404 of a
        missing record, and the image is of the file this reader is served.
        It never parses the PDF here and writes no audit event: a thumbnail
        is not a download.

        200 the WebP; 202 `first_page_pending` while a worker draws it;
        404 `no_manuscript`, or `first_page_unavailable` when it can't be drawn.
        """
        from . import first_page

        found = first_page.lookup(self.get_object(), request.user)
        if found.state == first_page.READY:
            response = HttpResponse(found.image, content_type="image/webp")
            response["Content-Disposition"] = "inline"
            response["Cache-Control"] = "private, no-store"
            response["X-Content-Type-Options"] = "nosniff"
            return response
        if found.state == first_page.PENDING:
            return Response(
                {"code": "first_page_pending", "detail": "The first page is being drawn."},
                status=status.HTTP_202_ACCEPTED,
            )
        if found.state == first_page.NO_MANUSCRIPT:
            return Response(
                {"code": "no_manuscript", "detail": "No paper has been uploaded for this record."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {"code": "first_page_unavailable", "detail": "The first page can't be shown."},
            status=status.HTTP_404_NOT_FOUND,
        )

    def _served_figures(self):
        """The Figures of the Manuscript revision this reader is served, or a 404."""
        from apps.documents.models import ExtractionFigure
        from .versions import served_manuscript_revision

        record = self.get_object()
        return ExtractionFigure.objects.filter(
            extraction__record=record,
            source_revision=served_manuscript_revision(record, self.request.user),
        )

    @action(detail=True, methods=["get"], url_path="figures", url_name="figures")
    def figures(self, request, pk=None):
        """
        GET /records/<id>/figures/ -- the paper's captioned Figures (IR-293).

        What an answer that points at a Figure is matched against. Read as the
        image is. The machine description is never sent (ADR-056 decision 10).
        """
        rows = self._served_figures().exclude(caption="").order_by("page", "id")
        response = Response(list(rows.values("id", "page", "caption")))
        response["Cache-Control"] = "private, no-store"
        return response

    @action(detail=True, methods=["get"], url_path=r"figures/(?P<figure_id>[0-9]+)", url_name="figure")
    def figure(self, request, pk=None, figure_id=None):
        """
        GET /records/<id>/figures/<figure_id>/ -- one Figure's image (IR-845).

        A Figure is part of the paper, so it is read as the paper is:
        `get_object()` resolves through `visible_to(user)`, and the Figure
        must belong to this record and to the Manuscript revision this reader
        is served (`versions.served_manuscript_revision`). Every refusal is
        the 404 of a missing record. It takes an id, never a file path.

        Stored images are checked to be what their media type says
        (`documents.figures`); `nosniff` holds the browser to that type.
        """
        figure = self._served_figures().filter(pk=figure_id).first()
        if figure is None:
            raise Http404
        response = FileResponse(figure.image.open("rb"), content_type=figure.media_type)
        response["Content-Disposition"] = "inline"
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        """
        GET /records/<id>/download/ -- save a copy of the manuscript (ADR-048).

        For a reader who is exempt or holds a live grant. Anyone else who can
        see the record gets a 403 whose `code` says why; `get_object()` has
        already given everyone else the 404 of a missing record. The copy is
        marked with who it was made for, or not served at all (IR-676).
        """
        from .download_service import (
            DOWNLOAD_REFUSALS,
            copy_identity,
            download_access,
            resolve_served_manuscript,
        )
        from .watermark import WatermarkFailed, watermark_pdf

        record = self.get_object()
        access = download_access(request.user, record)
        if not access.allowed:
            return Response(
                {"detail": DOWNLOAD_REFUSALS[access.refusal], "code": access.refusal},
                status=status.HTTP_403_FORBIDDEN,
            )
        handle, filename = resolve_served_manuscript(record, request.user)
        if handle is None:
            return Response(
                {"detail": "No paper has been uploaded for this record."},
                status=status.HTTP_404_NOT_FOUND,
            )

        metadata = {"source": access.source}
        if access.request:
            metadata["request"] = access.request.pk
        if access.exemption:
            metadata["exemption"] = access.exemption

        with handle:
            source = handle.read()
        try:
            marked = watermark_pdf(source, copy_identity(request.user, access))
        except WatermarkFailed:
            create_audit_event(
                "DOWNLOAD", request.user, record=record,
                metadata={**metadata, "outcome": "watermark_failed"},
            )
            return Response(
                {
                    "detail": "A copy of this paper could not be prepared. Please contact RDCO.",
                    "code": "watermark_failed",
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        create_audit_event("DOWNLOAD", request.user, record=record, metadata=metadata)
        response = FileResponse(marked, content_type="application/pdf", as_attachment=True, filename=filename)
        response["Cache-Control"] = "private, no-store"  # This copy names one reader
        return response

    @action(
        detail=True, methods=["get"],
        url_path=r"versions/(?P<number>[0-9]+)/manuscript", url_name="version-manuscript",
    )
    def version_manuscript(self, request, pk=None, number=None):
        """
        GET /records/<id>/versions/<n>/manuscript/ -- the manuscript as it
        stood at version n (ADR-032 §5 Amendment, IR-416).

        Earlier versions are review material, so this follows IR-479's rule:
        a viewer who may not read the review gets the same 404 as for a
        version that does not exist, and so does a version with no manuscript.
        `get_object()` has already turned away a viewer who cannot see the
        record at all. Served and audited as `manuscript` is.
        """
        from core.permissions import may_read_review

        from .download_service import manuscript_download_name
        from .models import RecordVersion

        record = self.get_object()
        version = (
            RecordVersion.objects.filter(record=record, number=number).first()
            if may_read_review(request.user, record) else None
        )
        if version is None or not version.manuscript:
            return Response(
                {"detail": "No such version of this paper."},
                status=status.HTTP_404_NOT_FOUND,
            )

        create_audit_event(
            "DOWNLOAD", request.user, record=record,
            metadata={"source": "manuscript", "inline": True, "version": version.number},
        )
        filename = manuscript_download_name(record, version.manuscript.name, version=version.number)
        response = FileResponse(
            version.manuscript.open("rb"), content_type="application/pdf",
            as_attachment=False, filename=filename,
        )
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        response["Accept-Ranges"] = "bytes"
        response["Cache-Control"] = "private, no-store"
        return response

    @action(
        detail=True, methods=["get"],
        url_path=r"versions/(?P<number>[0-9]+)/text", url_name="version-text",
    )
    def version_text(self, request, pk=None, number=None):
        """
        GET /records/<id>/versions/<n>/text/ -- version n's review text, its
        sections and passages (ADR-058 §1 as amended, IR-871).

        Review material, so the same rule as `version_manuscript`: a viewer
        `may_read_review` refuses gets the 404 a missing version gets. A
        version with no text yet answers with its state and message, and no
        sections. Audited as the version's manuscript is (ADR-058 §4).
        """
        from core.permissions import may_read_review

        from .models import RecordVersion
        from .review_text.store import payload

        record = self.get_object()
        version = (
            RecordVersion.objects.select_related("review_text")
            .filter(record=record, number=number).first()
            if may_read_review(request.user, record) else None
        )
        if version is None:
            return Response(
                {"detail": "No such version of this paper."},
                status=status.HTTP_404_NOT_FOUND,
            )
        create_audit_event(
            "DOWNLOAD", request.user, record=record,
            metadata={"source": "review_text", "version": version.number},
        )
        response = Response(payload(version))
        response["Cache-Control"] = "private, no-store"
        return response

    @action(detail=True, methods=["get"], url_path="response-letters", url_name="response-letters")
    def response_letters(self, request, pk=None):
        """
        GET /records/<id>/response-letters/ -- the response to reviewers each
        Version was submitted with, newest first (ADR-032 §7, IR-876). Review
        material: a viewer `may_read_review` refuses gets the 404 a missing
        record gets. Each reviewer reads their own party's answers first.
        """
        from apps.reviews import response_letter

        record = self.get_object()
        try:
            return Response(response_letter.letters_payload(record, request.user))
        except response_letter.LetterNotFound:
            raise Http404(f"No {Record._meta.object_name} matches the given query.")

    @action(
        detail=True, methods=["get"],
        url_path=r"versions/compare", url_name="version-compare",
    )
    def version_compare(self, request, pk=None):
        """
        GET /records/<id>/versions/compare/?from=N&to=M -- what changed between
        two Versions (ADR-058 §3 as amended 2026-11-08, IR-873). Without
        `from` and `to`: the Version this reviewer last finished a review on
        -> latest, or previous -> latest.

        Review material: a viewer `may_read_review` refuses gets the 404 a
        missing paper gets, before any question about the pair. Its `state`
        is `ready`, `preparing` (a reading is still being made), `unavailable`
        or `no_text`, each with what to tell the reviewer, and never the
        reader. Audited as reading the two Versions' text is.
        """
        from core.permissions import may_read_review

        from apps.reviews import version_comparison

        record = self.get_object()
        if not may_read_review(request.user, record):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            body = version_comparison.payload(
                record, request.user,
                request.query_params.get("from"), request.query_params.get("to"),
            )
        except version_comparison.BadPair as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        create_audit_event(
            "DOWNLOAD", request.user, record=record,
            metadata={"source": "version_comparison", "from": body["from"], "to": body["to"]},
        )
        response = Response(body)
        response["Cache-Control"] = "private, no-store"
        return response

    @action(
        detail=True, methods=["post"],
        url_path=r"versions/compare/viewed", url_name="version-compare-viewed",
    )
    def version_compare_viewed(self, request, pk=None):
        """
        POST /records/<id>/versions/compare/viewed/ -- tick or untick one
        section of a comparison as viewed, for the caller alone (ADR-032 §7
        Conveniences, IR-877; `apps.reviews.viewed`).

        Review material: a viewer `may_read_review` refuses gets the 404 a
        missing paper gets. A mark decides nothing and is never audited.
        """
        from core.permissions import may_read_review

        from apps.reviews import viewed

        record = self.get_object()
        if not may_read_review(request.user, record):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            state = viewed.set_viewed(record, request.user, request.data)
        except viewed.ViewedError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"viewed": state})

    @action(detail=True, methods=["get"])
    def similar(self, request, pk=None):
        """
        GET /records/<id>/similar/ — related institutional works.

        Ranks on **record-level vectors** through `visible_to(user)`
        (ADR-029 §5, §7). It used to rank with record-level full-text search
        filtered by `publicly_visible()`, and was the last caller of the
        narrower second visibility rule — and of the module IR-285 deleted.

        **Empty until the corpus is indexed.** A record with no vector has no
        neighbours, and the disclosure gate refuses a record whose embargo
        hasn't been released (ADR-052). That is a visible behaviour change from keyword
        matching, and it is the intended one — a keyword fallback would hide
        "nothing is indexed" behind plausible results.

        **The answer carries a `state` (IR-568):** `ready`, `no_matches`,
        `not_indexed` or `incompatible`, and a failure is a 503 whose body is
        `{"state": "unavailable", "results": []}`. Only the seed's own coverage is
        ever stated; `no_matches` is identical whether close candidates are
        absent or unreadable (IR-460).
        """
        from apps.ai.presentation import record_card
        from apps.ai.similarity import UNAVAILABLE, related_works

        record = self.get_object()
        try:
            related = related_works(record, request.user)
        except Exception:
            # A temporary failure, said as one (IR-568). Nothing about the
            # cause reaches the reader, and it is not an empty list.
            logger.exception("Related works failed for record %s", record.pk)
            return Response(
                {"state": UNAVAILABLE, "results": []},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({
            "state": related.state,
            "results": [record_card(m.record, m.score) for m in related.matches],
        })

    @action(detail=True, methods=["get"], url_path="build-on")
    def build_on(self, request, pk=None):
        """
        GET /records/<id>/build-on/ -- UniLink's papers and Proposals (IR-1454).

        On a Proposal, `papers` it could build on. On a paper, `proposals` that
        could continue it, as summary cards. 404 while UniLink is off.
        """
        from apps.ai.unilink import require_enabled, results

        require_enabled()
        record = self.get_object()
        if record.record_type and record.record_type.name == RecordTypeName.PROPOSAL:
            return Response({"papers": results.papers_for(record, request.user)})
        return Response({"proposals": results.proposals_building_on(record, request.user)})

    @action(detail=True, methods=["get"], url_path="related-research")
    def related_research(self, request, pk=None):
        """
        GET /records/<id>/related-research/ -- the Novelty check (IR-312).

        Published work close to this Proposal, shown to its owner as "Related
        published research" (ADR-029 §2, amendment item 9), recomputed on
        every request. **Owner-only**, through `get_queryset()`: anyone else
        gets the same 404 as a missing record (IR-153). A record that is not a
        Proposal, or has no vector yet, answers `checked: false`.
        """
        from apps.ai.presentation import record_card
        from apps.ai.similarity import related_published_research

        matches = related_published_research(self.get_object(), request.user)
        # `checked` is False when no comparison ran -- not a Proposal, or not
        # indexed yet -- so "nothing close" is never shown for an unchecked one.
        return Response({
            "checked": matches is not None,
            "results": [record_card(m.record, m.score) for m in matches or []],
            "threshold": settings.AI_NOVELTY_MIN_SIMILARITY,
        })

    @action(detail=True, methods=["get"])
    def tracker(self, request, pk=None):
        """
        GET /records/<id>/tracker/ -- the Review & Routing Tracker (IR-258).

        ADR-021 §14. `get_object()` looks the record up in `visible_to()`, so a
        viewer without access gets the same 404 as a missing record (IR-153).
        """
        from apps.reviews.tracker import tracker_payload

        return Response(tracker_payload(self.get_object(), request.user))

    def _public_comment_response(self, act, success=status.HTTP_200_OK):
        """
        Run a Comments act (ADR-032 §7, IR-690). 404 for a paper the caller may
        not read, one that is not published, or a comment not on it -- the
        same body `get_object()` gives a missing record -- 403 for someone
        else's comment, 400 for what cannot be done.
        """
        from apps.records import public_comments

        try:
            result = act(public_comments)
        except public_comments.CommentNotFound:
            raise Http404(f"No {Record._meta.object_name} matches the given query.")
        except public_comments.CommentRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except public_comments.CommentError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=success) if result is None else Response(result, status=success)

    @action(
        detail=True, methods=["get", "post"], url_path="comments", url_name="comments",
        throttle_classes=[*api_settings.DEFAULT_THROTTLE_CLASSES, CommentPostBurstThrottle, CommentPostThrottle],
    )
    def comments(self, request, pk=None):
        """
        GET  /records/<id>/comments/ -- a published paper's Comments, oldest first, and their count.
        POST /records/<id>/comments/ `{"body": str, "reply_to"?: id}` -- 201 with the comment.

        Any signed-in account, on a published paper only (`apps.records.public_comments`).
        Posting has its own request budget.
        """
        record = self.get_object()
        if request.method == "GET":
            return self._public_comment_response(lambda c: c.thread(record, request.user))
        return self._public_comment_response(
            lambda c: c.post(record, request.user, body=request.data.get("body"),
                             reply_to=request.data.get("reply_to")),
            success=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["patch", "delete"], url_path=r"comments/(?P<comment_id>[0-9]+)", url_name="comment")
    def comment(self, request, pk=None, comment_id=None):
        """
        PATCH  /records/<id>/comments/<comment_id>/ `{"body": str}` -- its writer edits it.
        DELETE /records/<id>/comments/<comment_id>/ -- its writer deletes it (204).
        """
        record = self.get_object()
        if request.method == "DELETE":
            return self._public_comment_response(
                lambda c: c.delete(record, request.user, comment_id), success=status.HTTP_204_NO_CONTENT,
            )
        return self._public_comment_response(
            lambda c: c.edit(record, request.user, comment_id, body=request.data.get("body")),
        )

    @action(
        detail=True, methods=["post"], url_path=r"comments/(?P<comment_id>[0-9]+)/reports",
        url_name="comment-reports",
        throttle_classes=[*api_settings.DEFAULT_THROTTLE_CLASSES, CommentPostBurstThrottle, CommentPostThrottle],
    )
    def comment_reports(self, request, pk=None, comment_id=None):
        """
        POST /records/<id>/comments/<comment_id>/reports/ `{"reason": str, "note"?: str}`
        -- a reader reports someone else's comment (IR-691). 204, a repeat too.
        Spends the posting budget (decision 2026-11-15).
        """
        record = self.get_object()
        return self._public_comment_response(
            lambda c: c.report(record, request.user, comment_id,
                               reason=request.data.get("reason"), note=request.data.get("note")),
            success=status.HTTP_204_NO_CONTENT,
        )

    def _comment_response(self, act, success=status.HTTP_200_OK):
        """
        Run a review-discussion act and answer with its result (IR-419,
        ADR-032 §7). 404 for a record or a discussion the caller may not see,
        403 for one they read but may not act in, 400 for what cannot be done.
        The 404 is `get_object()`'s own for a missing record, word for word: a
        caller who sees the record must not learn it has a discussion (IR-153).
        """
        from apps.reviews import comments

        try:
            return Response(act(comments), status=success)
        except comments.CommentNotFound:
            raise Http404(f"No {Record._meta.object_name} matches the given query.")
        except comments.CommentRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except comments.CommentError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["get", "post"], url_path="review-comments")
    def review_comments(self, request, pk=None):
        """
        GET  /records/<id>/review-comments/ -- the review discussion, oldest first.
        POST /records/<id>/review-comments/
        `{"body": str, "kind"?: "discussion" | "thread", "post_now"?: bool, "reply_to"?: id,
          "severity"?: str, "anchor"?: {...}, "suggestion"?: str, "mentions"?: [user id],
          "document"?: upload id}` -- `document` names a supporting document's upload (IR-1204).

        Read under `may_read_review`; written by the record's participants, on
        a submitted record (`apps.reviews.comments`). A new comment answers 201.
        """
        record = self.get_object()
        if request.method == "GET":
            return self._comment_response(lambda c: c.readable_comments(record, request.user))
        return self._comment_response(
            lambda c: c.comment_payload(c.post_comment(
                record, request.user,
                body=request.data.get("body"), reply_to=request.data.get("reply_to"),
                kind=request.data.get("kind"), post_now=request.data.get("post_now"),
                severity=request.data.get("severity"), anchor=request.data.get("anchor"),
                suggestion=request.data.get("suggestion"), mentioned=request.data.get("mentions"),
                document=request.data.get("document"),
            ), request.user),
            success=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"], url_path="review-mentionable", url_name="review-mentionable")
    def review_mentionable(self, request, pk=None):
        """
        GET /records/<id>/review-mentionable/ -> `{"results": [{"id", "name"}]}`

        Whom the caller may mention in this record's review discussion
        (ADR-032 §7, IR-877): everyone `may_read_review` admits but the caller.
        Only a writer is offered it: 404 to one who may not read the review,
        403 to one who reads it but may not write in it.
        """
        record = self.get_object()
        return self._comment_response(lambda c: {"results": c.mentionable(record, request.user)})

    @action(
        detail=True, methods=["patch", "delete"],
        url_path=r"review-comments/(?P<comment_id>[0-9]+)", url_name="review-comment",
    )
    def review_comment(self, request, pk=None, comment_id=None):
        """
        PATCH  /records/<id>/review-comments/<comment_id>/
               `{"body"?: str, "suggestion"?: str, "mentions"?: [user id]}`
        DELETE /records/<id>/review-comments/<comment_id>/

        Its author edits a comment; a changed body stamps `edited_at`. A
        writer deletes only their own draft (IR-874); a sent comment stays.
        """
        record = self.get_object()
        if request.method == "DELETE":
            return self._comment_response(
                lambda c: c.delete_draft(record, request.user, int(comment_id)),
                success=status.HTTP_204_NO_CONTENT,
            )
        return self._comment_response(lambda c: c.comment_payload(c.edit_comment(
            record, request.user, int(comment_id), body=request.data.get("body"),
            suggestion=request.data.get("suggestion"), mentioned=request.data.get("mentions"),
        ), request.user))

    @action(
        detail=True, methods=["post"],
        url_path=r"review-comments/(?P<comment_id>[0-9]+)/(?P<act>severity|resolve|reopen|answer|post)",
        url_name="review-thread-act",
    )
    def review_thread_act(self, request, pk=None, comment_id=None, act=None):
        """
        POST /records/<id>/review-comments/<comment_id>/severity/ `{"severity": "must_fix" | "suggestion"}`
        POST /records/<id>/review-comments/<comment_id>/resolve/
        POST /records/<id>/review-comments/<comment_id>/reopen/
        POST /records/<id>/review-comments/<comment_id>/answer/ `{"answer": "addressed" | "declined", "note": str}`
        POST /records/<id>/review-comments/<comment_id>/post/ -- its writer sends a draft on its own

        A review thread's acts (ADR-032 §7, IR-874; `apps.reviews.threads`).
        Answers with the thread. 404 for a record, review or thread the caller
        may not see -- another person's draft included -- 403 for one they
        see but may not act on, 400 for what cannot be done now.
        """
        from apps.reviews import comments, threads

        record = self.get_object()
        user, thread_id = request.user, int(comment_id)
        if act == "post":
            # A draft is the comments service's, with its refusals (IR-1194).
            return self._comment_response(
                lambda c: c.comment_payload(c.post_draft(record, user, thread_id), user))
        acts = {
            "severity": lambda: threads.change_severity(
                record, user, thread_id, request.data.get("severity")),
            "resolve": lambda: threads.resolve(record, user, thread_id),
            "reopen": lambda: threads.reopen(record, user, thread_id),
            "answer": lambda: threads.answer(
                record, user, thread_id,
                kind=request.data.get("answer"), note=request.data.get("note")),
        }
        try:
            thread = acts[act]()
        except threads.ThreadNotFound:
            raise Http404(f"No {Record._meta.object_name} matches the given query.")
        except threads.ThreadRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except threads.ThreadError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        thread.refresh_from_db()
        return Response(comments.comment_payload(thread, user))

    @action(detail=True, methods=["post"], url_path="finish-review")
    def finish_review(self, request, pk=None):
        """
        POST /records/<id>/finish-review/
        `{"verdict": str, "summary": str, "to"?: [...], "suggested_offices"?: [...], "token"?: str}`

        A Seat holder sends their draft threads with a summary and a verdict
        (ADR-032 §7, IR-874). `comment_only` is a recorded round with no
        outcome; every other verdict is taken, and refused, by the act that
        owns it, with its status codes: `send_to_rdco` as accept-and-route/,
        `cleared` and `finding` as office-review/, `request_revision` as
        request-revision/, and `accept`, `publish`, `keep_unlisted` and
        `reject` as decide/ (`token`; 409 when stale). Answers with the tracker.
        """
        from apps.reviews import decisions, finish_review, office_review, revisions, routing
        from apps.reviews.tracker import tracker_payload

        record = self.get_object()
        forbidden = (
            finish_review.FinishRefused, revisions.RevisionRefused, routing.RoutingRefused,
            office_review.OfficeReviewRefused, decisions.DecisionRefused,
        )
        invalid = (
            finish_review.FinishError, revisions.RevisionError, routing.RoutingError,
            office_review.OfficeReviewError, decisions.DecisionError,
        )
        try:
            finish_review.finish_review(
                record, request.user,
                verdict=request.data.get("verdict"),
                summary=request.data.get("summary", ""),
                to=request.data.get("to"),
                suggested_offices=request.data.get("suggested_offices"),
                token=request.data.get("token"),
            )
        except finish_review.FinishNotFound:
            raise Http404(f"No {Record._meta.object_name} matches the given query.")
        except forbidden as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except invalid as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except decisions.DecisionStale as exc:
            return Response(
                {"detail": str(exc), "decision": decisions.decision_flags(record, request.user)},
                status=status.HTTP_409_CONFLICT,
            )
        record.refresh_from_db()
        return Response(tracker_payload(record, request.user))

    @action(detail=True, methods=["get"], url_path="metadata-suggestions")
    def metadata_suggestions(self, request, pk=None):
        """
        GET /records/<id>/metadata-suggestions/ -- the manuscript's own title
        and abstract, offered to the Publish dialog (IR-406; IR-374 spec §4.5).

        **Owner-only**, through `get_queryset()`: anyone else gets the same
        404 as a missing record (IR-153).
        """
        from .metadata_suggestions import suggestions_payload

        from apps.publication.status import processing_status

        record = self.get_object()
        payload = suggestions_payload(record)
        payload["runtime_processing"] = processing_status(record)
        return Response(payload)

    @action(detail=True, methods=["post"], url_path="retry-extraction")
    @transaction.atomic
    def retry_extraction(self, request, pk=None):
        from apps.documents.models import PdfExtraction
        from apps.documents.sources import reset_manuscript
        from .metadata_suggestions import suggestions_payload
        from .versions import manuscript_awaits_submission

        record = self.get_object()
        record = Record.objects.select_for_update().get(pk=record.pk)
        if str(request.data.get("manuscript_revision")) != str(record.manuscript_revision):
            return Response({"detail": "The manuscript has changed. Check its status again."}, status=409)
        extraction = PdfExtraction.objects.filter(record=record, status="failed").first()
        if not extraction or manuscript_awaits_submission(record):
            return Response({"detail": "There is no failed extraction to retry."}, status=400)
        reset_manuscript(record, retry=True)
        return Response(suggestions_payload(record), status=202)

    @action(detail=True, methods=["get", "post"], url_path="external-publications",
            url_name="external-publications")
    def external_publications(self, request, pk=None):
        """
        GET  /records/<id>/external-publications/ -- "Also published in" (IR-1387):
             every entry to the owners and RDCO, the approved ones to anyone else.
        POST /records/<id>/external-publications/ -- an owner adds one, waiting for RDCO.

        A paper the caller can't see is a 404; adding to one they don't own, a 403.
        """
        from . import external_publications as entries

        record = self.get_object()
        if request.method == "GET":
            return Response(entries.entries_for(record, request.user))
        try:
            entry = entries.add(record, request.user, request.data)
        except entries.NotYours as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except entries.EntryError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(entries.entry_payload(entry, full=True), status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"], url_path="document-requests")
    def document_requests(self, request, pk=None):
        """
        GET  /records/<id>/document-requests/ -- every request, oldest first
        POST /records/<id>/document-requests/ -- a holder asks the owner for documents

        ADR-022 §5, IR-262. `get_object()` resolves through `visible_to()`, so a
        viewer without access gets a 404 on both. Listing further needs
        participation (`may_read_requests`, IR-349): a visible record the user
        took no part in is a 403. Creating one further needs an
        active assignment the user can staff; a visible record the user does
        not hold is a 403.

        POST body: `{"message": str, "items": [{"slot": id} | {"label": str}],
        "party"?: str}`. `party` is needed only by someone holding the record
        as two parties at once (RDCO as Intake and as RDCO Final). An item may
        name `my_template`, one of the asker's My Templates; to send a file as
        an item's Template, post multipart with `items` as JSON and the file
        as `template_<index>` (IR-1381).

        A new request is a **draft** (ADR-022 Amendment 9, IR-1325): only its
        asker sees it, nobody is told, and their *Finish review* sends it with
        Request changes or Comment only.
        """
        from apps.documents import requests as document_requests
        from apps.documents.request_serializers import (
            DocumentRequestCreateSerializer, first_error, serialize_request, serialize_requests,
        )
        record = self.get_object()

        if request.method == "GET":
            # Internal workflow data (IR-349): a visible Record is not enough.
            if not document_requests.may_read_requests(record, request.user):
                return Response(
                    {"detail": "Only the owner and the parties involved may read these requests."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            return Response(serialize_requests(
                record, request.user, document_requests.requests_for(record, request.user)
            ))

        # Who may ask comes before what they asked: a non-holder is a 403
        # whatever the body says.
        try:
            party = document_requests.requesting_party(
                record, request.user, request.data.get("party")
            )
        except document_requests.NotAHolder as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except document_requests.DocumentRequestError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        fields, files = _request_fields(request)
        body = DocumentRequestCreateSerializer(data=fields, context={"record": record})
        if not body.is_valid():
            return Response(
                {"detail": first_error(body.errors)}, status=status.HTTP_400_BAD_REQUEST
            )
        # Each item's Template (IR-1381), checked and scanned before the
        # request's transaction opens.
        from dataclasses import replace

        from apps.documents.request_templates import template_for

        specs = []
        try:
            for index, (spec, given) in enumerate(zip(body.validated_data["items"], body.initial_data["items"])):
                file, name = template_for(
                    request.user, file=files.get(f"template_{index}"),
                    my_template=given.get("my_template") if isinstance(given, dict) else None,
                )
                specs.append(replace(spec, template=file, template_name=name) if file is not None else spec)
        except document_requests.DocumentRequestError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        try:
            created = document_requests.create_request(
                record, request.user, party=party,
                message=body.validated_data["message"],
                specs=specs,
                draft=True,
            )
        except document_requests.NotAHolder as exc:
            # The party's turn closed after the check above -- a Decision (IR-270).
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)

        created = document_requests.requests_for(record, request.user).get(pk=created.pk)
        return Response(
            serialize_request(created, request.user), status=status.HTTP_201_CREATED
        )

    @action(
        detail=True, methods=["get"],
        url_path="document-requests/slots", url_name="document-request-slots",
    )
    def document_request_slots(self, request, pk=None):
        """
        GET /records/<id>/document-requests/slots/ -- the picklist (ADR-022 §2).

        The record type's upload slots. Served per record, because Record detail
        names its type rather than giving its id, and 404 like the rest.
        """
        from apps.documents.requests import picklist

        return Response([
            {"id": slot.pk, "name": slot.name} for slot in picklist(self.get_object())
        ])

    @staticmethod
    def _routing_refusal(run):
        """
        `(result, None)`, or `(None, a refusal)` when a routing act refuses:
        a 403 for who the caller is, a 400 for what they asked (IR-261).
        """
        from apps.reviews import routing

        try:
            return run(), None
        except routing.RoutingRefused as exc:
            return None, Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except routing.RoutingError as exc:
            return None, Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    def _routing_response(self, request, act):
        """
        Run a routing act on the record and answer with its tracker. ADR-032 §4,
        IR-261. `get_object()` resolves through `visible_to()`, so a record the
        caller cannot see is the same 404 as a missing one (IR-153).
        """
        from apps.reviews.tracker import tracker_payload

        record = self.get_object()
        extra = {"suggested_offices": request.data.get("suggested_offices")} if self.action == "accept_and_route" else {}
        _, refused = self._routing_refusal(lambda: act(
            record, request.user, to=request.data.get("to"), reason=request.data.get("reason"),
            **extra,
        ))
        if refused is not None:
            return refused
        record.refresh_from_db()
        return Response(tracker_payload(record, request.user))

    @action(detail=True, methods=["post"], url_path="accept-and-route")
    def accept_and_route(self, request, pk=None):
        """
        POST /records/<id>/accept-and-route/
        `{"to": [{"party": "rdco", "nominees"?: [user_id, ...]}], "reason": str}`

        The Adviser sends a Thesis/Research or Project to RDCO (ADR-047).
        Optional suggested_offices are hints, never specialist requests.
        Answers with the tracker.
        """
        from apps.reviews import routing

        return self._routing_response(request, routing.accept_and_route)

    @action(detail=True, methods=["post"])
    def route(self, request, pk=None):
        """
        POST /records/<id>/route/  (same body as accept-and-route)

        An office or RDCO seat holder routes the record onward; their own
        assignment stays active (ADR-032 §4). Answers with the tracker.
        """
        from apps.reviews import routing

        return self._routing_response(request, routing.route)

    @action(detail=True, methods=["post"], url_path="office-review")
    def office_review(self, request, pk=None):
        """
        POST /records/<id>/office-review/
        `{"outcome": "cleared", "comment": str}`

        An ITSO, IERC or KTTO seat holder clears the record (ADR-032 §3-§4,
        IR-269). A finding is refused (ADR-078 §6): the office requests changes
        instead. Their seat is done; when it was their office's last, the
        office's clearance settles and, once every office has cleared, RDCO's
        pool opens. Answers
        with the tracker. 404 for a record the caller cannot see, 403 for a
        caller seated for no office here, 400 for what cannot be done now.
        """
        from apps.reviews import office_review
        from apps.reviews.tracker import tracker_payload

        record = self.get_object()
        try:
            office_review.record_office_review(
                record, request.user,
                outcome=request.data.get("outcome"),
                comment=request.data.get("comment", ""),
            )
        except office_review.OfficeReviewRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except office_review.OfficeReviewError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        record.refresh_from_db()
        return Response(tracker_payload(record, request.user))

    def _revision_response(self, request, act):
        """
        Run a revision act on the record and answer with its tracker (IR-272).
        404 for a record the caller cannot see, or a request not on it; 403
        for a caller who may not act; 400 for what cannot be done now.
        """
        from apps.reviews import revisions
        from apps.reviews.models import ResubmissionRequest
        from apps.reviews.tracker import tracker_payload

        record = self.get_object()
        try:
            act(record)
        except ResubmissionRequest.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        except revisions.RevisionRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except revisions.RevisionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        record.refresh_from_db()
        return Response(tracker_payload(record, request.user))

    @action(detail=True, methods=["post"], url_path="request-revision")
    def request_revision(self, request, pk=None):
        """
        POST /records/<id>/request-revision/  `{"reason": str}`

        A holder of an opened seat -- the Adviser, an office reviewer or RDCO
        -- asks the owners to revise the record (ADR-032 §5, IR-272). Their
        seat stays in review; nobody may decide the record until the owner
        submits a new version. One open request per party.
        """
        from apps.reviews import revisions

        return self._revision_response(request, lambda record: revisions.request_revision(
            record, request.user, reason=request.data.get("reason"),
        ))

    @action(
        detail=True, methods=["post"],
        url_path=r"revision-requests/(?P<request_id>[0-9]+)/withdraw",
    )
    def withdraw_revision_request(self, request, pk=None, request_id=None):
        """
        POST /records/<id>/revision-requests/<request_id>/withdraw/

        A seat holder of the party that asked withdraws its open revision
        request. No reason (IR-263's rule for document requests).
        """
        from apps.reviews import revisions

        return self._revision_response(request, lambda record: revisions.withdraw_revision_request(
            record, request.user, int(request_id),
        ))

    @action(detail=True, methods=["post"], url_path="new-version")
    def new_version(self, request, pk=None):
        """
        POST /records/<id>/new-version/  (no body)

        An owner answers every open revision request with the record's next
        version (ADR-032 §5, IR-273). Only the parties that asked review it
        again; under the default policy every other clearance is kept.
        Answers with the tracker. 404 for a record the caller cannot see, 403
        for a caller who does not own it, 400 for what cannot be done now --
        among it, a record that has not changed since the newest request.
        """
        from apps.reviews import new_version
        from apps.reviews.tracker import tracker_payload

        record = self.get_object()
        try:
            new_version.submit_new_version(record, request.user)
        except new_version.NewVersionRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except new_version.NewVersionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        record.refresh_from_db()
        return Response(tracker_payload(record, request.user))

    @action(detail=True, methods=["post"], url_path="documents/send")
    def send_documents(self, request, pk=None):
        """
        POST /records/<id>/documents/send/  (no body)

        *Submit added documents* (ADR-022 Amendment 8, IR-1322): an owner sends
        every upload they are holding, which answers the document requests
        they fulfil, each asking party told once. No Version is written and no
        review round starts. 404 for a record the caller cannot see, 403 for
        a caller who does not own it, 409 while a revision is open (the owner
        sends with *Submit new version*), 400 when nothing is held. Answers
        with how many uploads went and how many requests they fulfilled.
        """
        from django.db import transaction

        from apps.audit.services import create_audit_event
        from apps.documents.models import RecordUpload
        from apps.documents.requests import may_fulfil, send_held_uploads
        from apps.reviews import revisions

        record = self.get_object()
        if not may_fulfil(record, request.user):
            return Response(
                {"detail": "Only the record's owners can send its documents."},
                status=status.HTTP_403_FORBIDDEN,
            )
        with transaction.atomic():
            if revisions.open_requests(record).exists():
                return Response(
                    {"detail": "A revision is asked for, so these go with the new version. "
                               "Use Submit new version."},
                    status=status.HTTP_409_CONFLICT,
                )
            if not RecordUpload.objects.filter(record=record).held().exists():
                return Response(
                    {"detail": "There's nothing to send: upload a document first."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            sent = send_held_uploads(record, request.user)
            # Recorded as an upload event: what reached the reviewers, and when.
            create_audit_event(
                "UPLOAD", request.user, record=record,
                metadata={"sent": sent.uploads, "requests_fulfilled": [r.pk for r in sent.fulfilled]},
            )
        return Response({"sent": sent.uploads, "requests_fulfilled": len(sent.fulfilled)})

    @action(detail=True, methods=["post"], url_path="discard-revised-manuscript")
    def discard_revised_manuscript(self, request, pk=None):
        """
        POST /records/<id>/discard-revised-manuscript/  (no body)

        An owner throws away the revised manuscript they uploaded for the
        next version and have not submitted (IR-1047). The record's
        manuscript is the latest version's again; reviewers never saw the
        upload, so nobody is told. Answers with the record's detail. 404 for a
        record the caller cannot see, 403 for a caller who does not own it, 400
        when no revision is asked for or nothing is waiting to be discarded.
        """
        from apps.reviews import new_version

        record = self.get_object()
        try:
            new_version.discard_revised_manuscript(record, request.user)
        except new_version.NewVersionRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except new_version.NewVersionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        record = self.get_queryset().get(pk=record.pk)
        return Response(
            RecordDetailSerializer(record, context=self.get_serializer_context()).data,
        )

    @action(detail=True, methods=["post"], url_path="continue-as")
    def continue_as(self, request, pk=None):
        """
        POST /records/<id>/continue-as/  {"record_type": <id>}

        An owner of an accepted Proposal starts its continuation: a new Thesis
        or Project `draft` linked back to it (ADR-032 §6, IR-417). Answers 201
        with the draft's detail, which Publish then opens. 404 for a record the
        caller cannot see, 403 for one they do not own, 400 for a record or
        type that cannot be continued, 409 once it already has been.
        """
        from .continuation import ContinuationRefused, continue_proposal
        from .models import RecordType

        proposal = self.get_object()
        record_type = RecordType.objects.filter(pk=request.data.get("record_type")).first() \
            if str(request.data.get("record_type", "")).isdigit() else None
        if record_type is None:
            return Response(
                {"record_type": "Choose Thesis / Research or Project."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            child = continue_proposal(proposal, request.user, record_type)
        except ContinuationRefused as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        child = self.get_queryset().get(pk=child.pk)
        return Response(
            RecordDetailSerializer(child, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        """
        POST /records/<id>/decide/
        `{"outcome": "accept" | "publish" | "keep_unlisted" | "reject",
          "comment": str, "token": str}`

        The record's Adviser, or RDCO's reviewer on the specialist path,
        decides a Thesis/Research or Project (ADR-032 §3, IR-270); a
        Proposal's Adviser alone accepts or rejects it (§2, IR-271). It closes
        every other open assignment, seat and document request. A reject needs
        a comment, its reason. `token` is record detail's `decision.token`.
        Answers with the tracker. 404 for a record the caller cannot see, 403
        for a caller who may not decide it, 400 for what cannot be done now,
        409 for a record that changed since the token was read -- with the
        fresh `decision` block, so the dialog can show what it would close now.
        """
        from apps.reviews import decisions
        from apps.reviews.tracker import tracker_payload

        record = self.get_object()
        try:
            decisions.decide(
                record, request.user,
                outcome=request.data.get("outcome"),
                comment=request.data.get("comment", ""),
                token=request.data.get("token"),
            )
        except decisions.DecisionRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except decisions.DecisionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except decisions.DecisionStale as exc:
            return Response(
                {"detail": str(exc), "decision": decisions.decision_flags(record, request.user)},
                status=status.HTTP_409_CONFLICT,
            )
        record.refresh_from_db()
        return Response(tracker_payload(record, request.user))

    @action(detail=True, methods=["get"], url_path="route-options")
    def route_options(self, request, pk=None):
        """
        GET /records/<id>/route-options/ -- the routing dialog's picklist: the
        offices the caller may route to, the author's hint for each, and who
        may be nominated there. Refused exactly as the routing acts are.
        """
        from apps.reviews import routing

        record = self.get_object()
        options, refused = self._routing_refusal(
            lambda: routing.route_options(record, request.user)
        )
        return refused if refused is not None else Response(options)

    @action(detail=True, methods=["post"])
    def increment_access(self, request, pk=None):
        """POST /records/<id>/increment_access/ -- Paper View's opening of a paper.

        Counts a view only on an account's first opening of a published paper
        it doesn't own, and answers the paper's views either way (IR-369,
        `apps.records.views_count`). A record the caller can't see is still
        the 404 of a missing one (IR-153): `get_object()` reads `visible_to`.
        """
        from . import views_count

        record = self.get_object()
        return Response({"access_count": views_count.record_opening(record, request.user)})

    # See the comment on get_permissions() -- a decorator-level permission_classes
    # kwarg here would be dead code; the "tags" branch there is what enforces this.
    @action(detail=True, methods=["get"], url_path="ip-documents", url_name="ip-documents")
    def ip_documents(self, request, pk=None):
        """
        GET /records/<id>/ip-documents/ -- the paper's IP documents and where
        each application stands (IR-1356, ADR-077). Read as its documents are:
        owners, its Adviser and every office; anyone else who can see the
        paper gets 403, and the public reads only `ip_kinds`.
        """
        from apps.documents.ip_documents import documents

        record = self.get_object()
        if not may_read_record_documents(request.user, record):
            return Response({"detail": "Only those who read this paper's documents see its IP filing."},
                            status=status.HTTP_403_FORBIDDEN)
        return Response(documents(record))

    @action(detail=True, methods=["put"], url_path=r"ip-documents/(?P<slot_id>\d+)", url_name="ip-document")
    def ip_document(self, request, pk=None, slot_id=None):
        """
        PUT /records/<id>/ip-documents/<slot>/ {"state"} -- ITSO moves one IP
        document through For Application, Reviewed, Filed, Approved or
        Disapproved. Any ITSO member; everyone else who can see the paper, 403.
        """
        from apps.documents import ip_documents

        record = self.get_object()
        if not ip_documents.is_itso(request.user):
            return Response({"detail": "Only ITSO sets where an IP application stands."},
                            status=status.HTTP_403_FORBIDDEN)
        body = request.data if isinstance(request.data, dict) else {}
        try:
            shown = ip_documents.set_status(record, slot_id, request.user, body.get("state"))
        except ip_documents.IpStatusError as exc:
            return Response({"state": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(shown)

    @action(detail=True, methods=["patch"])
    def tags(self, request, pk=None):
        """
        PATCH /records/<id>/tags/
        Staff (KTTO, RDCO, ITSO, IERC) may update the IP, commercialization
        and extension flags on any record. `is_ip` can be set and never
        cleared: ITSO releases a marked paper with `ip-release/`.

        Boolean fields (all optional):
          { "is_ip": true, "for_commercialization": false, "community_extension": false }

        The IP kind is no longer set here: it comes from the paper's IP
        documents that ITSO marks Filed or Approved (IR-1356, ADR-077).
        """
        record = self.get_object()

        BOOL_FIELDS   = {"is_ip", "for_commercialization", "community_extension"}
        updates: dict = {}

        if "ip_type" in request.data:
            return Response(
                {"ip_type": [IP_KIND_IS_DERIVED]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field in BOOL_FIELDS:
            if field in request.data:
                value = request.data[field]
                if not isinstance(value, bool):
                    return Response(
                        {"detail": f"'{field}' must be a boolean (true or false)."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                updates[field] = value

        # Only ITSO's release opens the disclosure check for a marked paper
        # (ADR-052 §12, IR-813), so no office clears the mark, ITSO included.
        if updates.get("is_ip") is False and record.is_ip:
            return Response(
                {"is_ip": [ip_release.MARK_CANNOT_BE_CLEARED]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not updates:
            return Response(
                {
                    "detail": (
                        "No valid tag fields provided. "
                        "Use: is_ip, for_commercialization, community_extension."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field, value in updates.items():
            setattr(record, field, value)
        record.save(update_fields=list(updates.keys()) + ["updated_at"])

        create_audit_event(
            "ACCESS", request.user, record=record,
            metadata={"action": "tags_updated", "changes": updates},
        )

        return Response(RecordDetailSerializer(record, context={"request": request}).data)

    @action(detail=False, methods=["get"])
    def facets(self, request):
        """GET /records/facets/ -- the filter choices Discover offers (IR-560).

        Drawn from the whole catalogue `list` serves, so a year held only by
        Records beyond the first page is still offered. The completion year
        is what `year_from`/`year_to` filter on, so every year returns a
        Record. Distinct values only: no count of anything is exposed.
        """
        years = (
            with_completion_year(self.get_queryset())
            .exclude(completion_year__isnull=True)
            .order_by("-completion_year")
            .values_list("completion_year", flat=True)
            .distinct()
        )
        return Response({"years": list(years)})

    @action(detail=False, methods=["get", "put", "delete"], url_path="interests")
    def interests(self, request):
        """The signed-in reader's optional Classification and PSCED Areas.
        DELETE is "Reset my interests": Areas and Not interested both go (IR-576)."""
        from .discovery import get_interests, put_interests, reset_interests

        if request.method == "PUT":
            return put_interests(request.user, request.data)
        if request.method == "DELETE":
            return reset_interests(request.user)
        return get_interests(request.user)

    @action(detail=True, methods=["post", "delete"], url_path="not-interested")
    def not_interested(self, request, pk=None):
        """POST /records/<id>/not-interested/ hides it from the reader's For you;
        DELETE is Undo (IR-576). Only a Record the reader can read is dismissed,
        and undoing names nothing, so it answers 204 either way."""
        from .discovery import dismiss, undo_dismissal

        if request.method == "DELETE":
            return undo_dismissal(request.user, pk)
        return dismiss(request.user, self.get_object())

    @action(detail=False, methods=["get"], url_path="for-you")
    def for_you(self, request):
        """One owner-scoped, stable metadata feed with current visibility."""
        from .discovery import get_feed

        return get_feed(request)

    @action(detail=False, methods=["get"])
    def mine(self, request):
        """GET /records/mine/ -- records the current user owns, newest change
        first. Optional: ?pipeline_status=published,approved  (comma-separated)

        My Library's *My research* list (IR-410), so `MyResearchSerializer`
        rather than Record detail: Record detail cost about 15.6 queries per
        record here. Every row's workflow facts are worked out in one pass, so
        the query count does not grow with the number of records.
        """
        from apps.reviews.clearance_strip import clearance_strips
        from apps.reviews.tracker import workflow_facts
        from .continuation import continuation_drafts

        from django.db.models import Exists, OuterRef

        qs = (
            Record.objects.owned_by(request.user)
            .annotate(has_continuation=Exists(
                Record.objects.filter(derived_from_id=OuterRef("pk"))
            ))
            .select_related("record_type", "adviser")
            .prefetch_related("authors")
            .order_by("-updated_at", "-pk")
        )
        statuses = request.query_params.get("pipeline_status")
        if statuses:
            qs = qs.filter(pipeline_status__in=[s.strip() for s in statuses.split(",")])
        records = list(qs)
        serializer = MyResearchSerializer(
            records, many=True,
            context={
                "request": request,
                "workflow_facts": workflow_facts(records),
                "clearance_strips": clearance_strips(r.pk for r in records),
                "continuation_drafts": continuation_drafts(r.pk for r in records if r.has_continuation),
            },
        )
        return Response(serializer.data)

    @action(detail=False, methods=["post"], permission_classes=[IsAuthenticated, IsAdmin])
    def import_excel(self, request):
        """
        POST /records/import_excel/
        Accepts a multipart upload with key "file" (.xls, .xlsx or UTF-8 .csv)
        and, optionally, "pdfs": the manuscripts the rows name in their File
        Name column (IR-1138). A row naming a PDF gets it as its manuscript,
        which is sent to extraction as any upload is. A record starts
        embargoed, and its owner's answer on AI is unset, so nothing reaches AI
        until RDCO releases it.

        With "check" set, nothing is written: the answer lists every row and
        what is wrong with it, so RDCO sees it all before anything is added.

        Creates published records from each valid row and returns a plaintext log.
        Legacy imports bypass the review pipeline — staff is the implicit reviewer.

        Rows are independent. A row whose values cannot be accepted is skipped
        with every reason (`check_import_row`, IR-638), and a row is saved
        whole or not at all: its Record, primary owner and authors share one
        savepoint, so a failed write leaves nothing of it behind (IR-637).
        """
        from django.db import transaction

        from .models import Author, RecordOwner

        file = request.FILES.get("file")
        if not file:
            return Response(
                {"detail": "No file uploaded.", "log": "Error: no file provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            rows, parse_errors = parse_excel_import(file)
        except Exception as exc:
            return Response(
                {"detail": str(exc), "log": f"Parse error: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        log_lines: list[str] = []
        for err in parse_errors:
            log_lines.append(f"⚠  {err}")

        created = 0
        failed  = len(parse_errors)
        choices = ImportChoices()
        check   = str(request.data.get("check", "")).lower() in ("1", "true", "yes")
        pdfs    = {f.name.lower(): f for f in request.FILES.getlist("pdfs")}
        taken: dict[str, int] = {}
        checked: list[dict] = []

        for row in rows:
            values, problems = check_import_row(row, choices)
            pdf, pdf_problems = check_import_pdf(row, pdfs, taken, user=request.user)
            problems = problems + pdf_problems
            if check:
                checked.append({
                    "row": row["row_num"], "title": row["title"] or "",
                    "file_name": row.get("file_name") or "", "problems": problems,
                })
                continue
            if problems:
                log_lines.append(f"Row {row['row_num']}: skipped — {'; '.join(problems)}.")
                failed += 1
                continue
            try:
                with transaction.atomic():
                    record = Record.objects.create(
                        **values,
                        added_by        = request.user,
                        pipeline_status = lifecycle.LEGACY_IMPORT_STATUS,
                    )
                    RecordOwner.objects.create(record=record, user=request.user, is_primary=True)
                    for author_name in row["authors"]:
                        Author.objects.create(record=record, name=author_name)
                    if pdf is not None:
                        from apps.documents.sources import manuscript_changes, reset_manuscript

                        pdf.seek(0)
                        for field, value in manuscript_changes(None, pdf).items():
                            setattr(record, field, value)
                        record.abstract_file.save(pdf.name, pdf, save=True)
                        reset_manuscript(record)
            except Exception as exc:
                # One line, whatever the database said: its full text can run
                # to several lines and name the schema.
                reason = (str(exc).splitlines() or [type(exc).__name__])[0]
                log_lines.append(f"✗  Row {row['row_num']}: not saved — {row['title'][:70]} — {reason}")
                failed += 1
                continue

            log_lines.append(f"✓  Row {row['row_num']}: created — {record.title[:70]}")
            created += 1

        if check:
            clean = sum(1 for r in checked if not r["problems"])
            unused = sorted(f.name for key, f in pdfs.items() if key not in taken)
            return Response({
                "check":   True,
                "rows":    checked,
                "ok":      clean,
                "skipped": len(checked) - clean + len(parse_errors),
                "errors":  parse_errors,
                "unused_pdfs": unused,
            })

        log_lines.append(f"\n{'─' * 50}")
        log_lines.append(f"Done — {created} record(s) created, {failed} skipped.")
        return Response({
            "log":     "\n".join(log_lines),
            "created": created,
            "skipped": failed,
        })

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated, IsAdmin])
    def download_template(self, request):
        """
        GET /records/download_template/
        Returns the .xlsx import template (IR-639). Uploaded unchanged, it
        imports nothing: the import publishes with no review.

        - "Records", the first sheet and the only one the importer reads,
          holds the header row alone. Staff type one paper per row under it.
        - "How to fill this in" holds the same headers over an example row,
          what each column takes, and the names each named column accepts.
          The names, and those in the example, are read here from
          `ImportChoices`, the importer's own lookup, so they cannot go stale
          or be misspelled, and a copied example imports.
        """
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        except ImportError:
            return Response(
                {"detail": "openpyxl is not installed on the server."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Records"

        HEADERS = [
            "Title",
            "Abstract",
            "Year Accomplished",
            "Year Completed",
            "Record Type",
            "Classification",
            "PSCED Classification",
            "Is IP",
            "For Commercialization",
            "Community Extension",
            "Authors",
            "Origin",
            "Publication Year",
            "File Name",
        ]
        WIDTHS = [55, 65, 18, 16, 22, 28, 36, 10, 22, 22, 45, 24, 20, 30]

        # ---- Header row styling --------------------------------------------
        header_font  = Font(bold=True, color="FFFFFF", size=11)
        header_fill  = PatternFill(start_color="6B0F12", end_color="6B0F12", fill_type="solid")
        header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
        thin_border  = Border(
            bottom=Side(style="thin", color="CCCCCC"),
            right=Side(style="thin",  color="CCCCCC"),
        )

        def write_headers(sheet):
            for col_idx, (header, width) in enumerate(zip(HEADERS, WIDTHS), start=1):
                cell = sheet.cell(row=1, column=col_idx, value=header)
                cell.font      = header_font
                cell.fill      = header_fill
                cell.alignment = header_align
                cell.border    = thin_border
                sheet.column_dimensions[cell.column_letter].width = width
            sheet.row_dimensions[1].height = 30
            sheet.freeze_panes = "A2"

        write_headers(ws)

        # ---- How to fill this in: the same columns, never imported ----------
        guide = wb.create_sheet("How to fill this in")
        write_headers(guide)

        # What each named column accepts, as the importer looks it up.
        choices  = ImportChoices()
        accepted = {
            "Record Type":          choices.record_types,
            "Classification":       choices.classifications,
            "PSCED Classification": choices.psced,
        }
        accepted = {header: sorted((c.name for c in names.values()), key=str.lower) for header, names in accepted.items()}
        accepted["Origin"] = list(Record.Origin.values)

        def example(header, preferred=None):
            """`preferred` when this database has it, else its first name, else blank."""
            names = accepted[header]
            return preferred if preferred in names else (names[0] if names else None)

        # ---- Example data row ----------------------------------------------
        guide.append([
            "Blockchain-Based Verification of Academic Credentials",
            "This study proposes a tamper-proof academic credential system using distributed ledger technology.",
            2024,
            2024,
            example("Record Type", RecordTypeName.THESIS_RESEARCH),
            example("Classification"),
            example("PSCED Classification"),
            "FALSE",
            "FALSE",
            "FALSE",
            "Juan Dela Cruz, Maria Santos",
            "unknown",
            None,
            None,
        ])

        # ---- Notes row (light grey) ----------------------------------------
        notes_fill = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")
        notes_font = Font(italic=True, size=9, color="856404")
        note_row   = [
            "Required",
            "Optional",
            "e.g. 2024",
            "e.g. 2024",
            "One of the names below; blank is Project",
            "Blank, or one of the names below",
            "Blank, or one of the names below",
            "TRUE or FALSE",
            "TRUE or FALSE",
            "TRUE or FALSE",
            "Separated by semicolons or commas",
            "Blank (unknown), or one of the values below",
            "Optional; separate from completion year",
            "Optional; the PDF's name, uploaded with the sheet",
        ]
        guide.append(note_row)
        note_row_idx = guide.max_row
        for col_idx in range(1, len(HEADERS) + 1):
            cell = guide.cell(row=note_row_idx, column=col_idx)
            cell.fill = notes_fill
            cell.font = notes_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        # ---- What each named column accepts, one per row under it ----------
        guide.append([])
        guide.append(["Accepted values: each column below lists every name the import accepts."])
        guide.cell(row=guide.max_row, column=1).font = Font(bold=True)
        first = guide.max_row + 1
        for header, names in accepted.items():
            col_idx = HEADERS.index(header) + 1
            for offset, name in enumerate(names):
                guide.cell(row=first + offset, column=col_idx, value=name)

        # ---- Serialize and return ------------------------------------------
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="iris_import_template.xlsx"'
        return response


class MyRecordsViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET /records/mine/          -- list records I own (with pipeline_status)
    GET /records/mine/<id>/     -- detail with full review history
    """
    serializer_class = RecordDetailSerializer

    def get_queryset(self):
        return Record.objects.owned_by(self.request.user)


class DownloadRequestViewSet(viewsets.ModelViewSet):
    """
    GET    /download-requests/                    -- RDCO: all requests
    POST   /download-requests/                    -- authenticated user requests download
    POST   /download-requests/<id>/approve/       -- RDCO: grant, email requester
    POST   /download-requests/<id>/decline/       -- RDCO: decline with a `note`, notify requester
    PATCH  /download-requests/<id>/               -- RDCO: the same decision, by `action`
    POST   /download-requests/<id>/revoke/        -- RDCO: end a live grant with a `note` (IR-688)
    POST   /download-requests/<id>/cancel/        -- the requester: withdraw their own pending request
    GET    /download-requests/mine/               -- the reader: their own requests (IR-743)
    """
    serializer_class = DownloadRequestSerializer
    queryset         = DownloadRequest.objects.select_related("record", "requested_by")
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        # Anyone may *request* a download; only RDCO acts on the queue. This was
        # IsStaff, which is all four offices -- so ITSO or IERC could approve
        # release of a document from a record routed to neither of them (IR-165).
        if self.action in ("create", "cancel", "mine"):
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsAdmin()]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == "cancel":
            # Only one's own request, whatever one's role: anyone else's is a
            # 404 identical to a missing one (IR-688).
            qs = qs.filter(requested_by=self.request.user)
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs.order_by("-created_at")

    def perform_create(self, serializer):
        record = serializer.validated_data["record"]
        user   = self.request.user
        from rest_framework.exceptions import ValidationError

        from .download_service import download_access

        if DownloadRequest.objects.filter(
            record=record, requested_by=user, status=RequestStatus.PENDING
        ).exists():
            raise ValidationError(
                {"record": ["You already have a pending download request for this record."]}
            )
        if download_access(user, record).source == "grant":
            raise ValidationError(
                {"record": ["You can already download this record."]}
            )
        dr = serializer.save(requested_by=user)
        notify_download_request(dr.record, requested_by=user, request=dr)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        action = request.data.get("action")
        if action not in ("approve", "decline"):
            return Response(
                {"detail": "Provide action: 'approve' or 'decline'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        response = self._refusal(
            decide_download_request, instance, request.user,
            approved=action == "approve", note=request.data.get("note"),
        )
        if response is not None:
            return response
        return Response(self.get_serializer(instance).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        """POST /download-requests/<id>/approve/ — set approved, notify requester with email."""
        response = self._refusal(decide_download_request, self.get_object(), request.user, approved=True)
        return response or Response(
            {"detail": "Download request approved. The requester has been notified."}
        )

    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        """POST /download-requests/<id>/decline/ {note} — set declined, notify requester."""
        response = self._refusal(
            decide_download_request, self.get_object(), request.user,
            approved=False, note=request.data.get("note"),
        )
        return response or Response(
            {"detail": "Download request declined. The requester has been notified."}
        )

    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        """POST /download-requests/<id>/revoke/ {note} — end a live grant, notify the reader."""
        download_request = self.get_object()
        response = self._refusal(
            revoke_download_grant, download_request, request.user, note=request.data.get("note"),
        )
        return response or Response(self.get_serializer(download_request).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """POST /download-requests/<id>/cancel/ — the requester withdraws a pending request."""
        download_request = self.get_object()
        response = self._refusal(cancel_download_request, download_request, request.user)
        return response or Response(self.get_serializer(download_request).data)

    @action(detail=False, methods=["get"])
    def mine(self, request):
        """
        GET /download-requests/mine/ — the reader's own requests, newest first
        (IR-743). Only ever the caller's own, whatever their role, so anyone
        else's request is invisible; RDCO's queue stays the list above.
        """
        from .download_service import reader_request_rows
        return Response(reader_request_rows(request.user))

    @staticmethod
    def _refusal(act, download_request, user, **kwargs):
        """Run `act`; its refusal as a Response, or None once it is done."""
        try:
            act(download_request, user, **kwargs)
        except OwnDownloadRequest as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except NoteRequired as exc:
            return Response({"note": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        except (DownloadRequestAlreadyDecided, GrantNotLive) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return None


class DeleteRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET    /delete-requests/                  -- RDCO: all requests
    GET    /delete-requests/<id>/             -- RDCO: one request
    POST   /delete-requests/<id>/approve/     -- RDCO: soft-delete record, notify owner
    POST   /delete-requests/<id>/decline/     -- RDCO: restore record, notify owner (needs a `note`)

    Read and decided, never written to directly (IR-496). A request comes into
    existence only through `DELETE /records/<id>/` (`RecordViewSet.perform_destroy`),
    which also moves the record to `pending_delete` and records the status to
    restore. The direct POST skipped both, so approve deleted records nobody had
    put on hold and decline refused after already marking the request declined;
    its PATCH could repoint a pending request at another record. Read-only by
    construction, so neither can be wired back in by a URL alone.
    """
    serializer_class = DeleteRequestSerializer
    queryset         = DeleteRequest.objects.select_related("record", "requested_by")

    def get_queryset(self):
        """
        `?status=` narrows the queue (IR-1076, audit WF-02). It was accepted and
        ignored: this view declared no filter, so the Pending tab listed
        declined requests. `pending`, `approved` and `declined` match one
        state; `decided` is everything RDCO has already acted on.
        """
        qs = super().get_queryset()
        status_filter = self.request.query_params.get("status")
        if status_filter == "decided":
            qs = qs.exclude(status=RequestStatus.PENDING)
        elif status_filter and status_filter != "all":
            qs = qs.filter(status=status_filter)
        return qs.order_by("-created_at", "-pk")

    def get_permissions(self):
        if self.action in ("list", "retrieve", "counts"):
            # The Delete Requests queue is RDCO's, matching approve/decline
            # below. IsStaff would have shown the queue to all four offices
            # while only RDCO could act on it (IR-165).
            return [IsAuthenticated(), IsAdmin()]
        if self.action in ("approve", "decline"):
            # Must be explicit here. These two are wired manually in urls.py as
            # as_view({"post": "approve"}) rather than through the router, and a
            # manual as_view() never passes an @action's initkwargs (including
            # permission_classes) to the view at all -- so unlike a router-
            # registered action, even super().get_permissions() cannot recover
            # the IsRDCO the decorator declares. Without this branch, any
            # authenticated user could approve a delete request and soft-delete
            # someone else's record. See tests.py::DeadPermissionKwargSweepTests.
            return [IsAuthenticated(), IsRDCO()]
        return super().get_permissions()

    def counts(self, request):
        """
        GET /delete-requests/counts/ -- how many requests are in each state
        (IR-1138), for the count beside each tab. Never narrowed by `?status=`.
        """
        from django.db.models import Count

        by_status = dict(
            DeleteRequest.objects.values_list("status").annotate(n=Count("pk")).order_by()
        )
        counts = {state.value: by_status.get(state, 0) for state in (
            RequestStatus.PENDING, RequestStatus.APPROVED, RequestStatus.DECLINED,
        )}
        counts["all"] = sum(by_status.values())
        return Response(counts)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsRDCO])
    def approve(self, request, pk=None):
        """
        POST /delete-requests/<id>/approve/
        Marks the request approved, soft-deletes the record, and notifies the requester.
        """
        from django.utils import timezone
        dr = self.get_object()
        # The same row lock `decline` takes: a decision and a rival decision are
        # one decision and one refusal, so an approval cannot soft-delete a
        # record a decline has just restored (IR-1099).
        with transaction.atomic():
            dr = DeleteRequest.objects.select_for_update().get(pk=dr.pk)
            if dr.status != RequestStatus.PENDING:
                return Response(
                    {"detail": f"Request is already '{dr.status}'."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            dr.status      = RequestStatus.APPROVED
            dr.reviewed_by = request.user
            dr.reviewed_at = timezone.now()
            dr.save(update_fields=["status", "reviewed_by", "reviewed_at"])
            soft_delete_record(dr.record, deleted_by=request.user)
        notify_delete_approved(dr, reviewed_by=request.user)
        return Response({"detail": "Delete request approved. The record has been removed."})

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsRDCO])
    def decline(self, request, pk=None):
        """
        POST /delete-requests/<id>/decline/ {note}
        Marks the request declined, restores the record to published, and notifies
        the requester, in-app and by email, with RDCO's note. A decline needs a
        note, as a download request's does; an approval takes none (IR-1099).
        """
        from django.utils import timezone
        dr = self.get_object()
        try:
            note = clean_note(request.data.get("note"))
        except NoteRequired as exc:
            return Response({"note": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        # The row lock makes two simultaneous decisions one decision and one
        # refusal, as `decide_download_request` does, and a restore that cannot
        # happen leaves the request pending rather than declined (IR-1099).
        with transaction.atomic():
            dr = DeleteRequest.objects.select_for_update().get(pk=dr.pk)
            if dr.status != RequestStatus.PENDING:
                return Response(
                    {"detail": f"Request is already '{dr.status}'."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            dr.status      = RequestStatus.DECLINED
            dr.reviewed_by = request.user
            dr.reviewed_at = timezone.now()
            dr.rdco_note   = note
            dr.save(update_fields=["status", "reviewed_by", "reviewed_at", "rdco_note"])
            # Restore the record to its pre-deletion visible state. The fallback
            # for a row predating `previous_pipeline_status` lives in the table's
            # `restore_previous` resolver now, not here.
            lifecycle.apply(
                dr.record,
                lifecycle.WorkflowEvent.RESTORE,
                request.user,
                restore_to=dr.previous_pipeline_status,
            )
        notify_delete_declined(dr, reviewed_by=request.user)
        return Response({"detail": "Delete request declined. The record has been restored."})


class ResearchPerformanceView(APIView):
    """
    GET /records/performance/?year=  -- research performance by college and
    department (IR-1388): counts only, the System Admin alone.
    """
    permission_classes = [IsAuthenticated, IsSystemAdmin]

    def get(self, request):
        from .performance import PerformanceError, research_performance

        try:
            return Response(research_performance(request.query_params))
        except PerformanceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


def _publication_entry(request, pk):
    """The entry, if its paper is one the caller can see; else None, answered as 404."""
    from .models import ExternalPublication

    entry = ExternalPublication.objects.select_related("record").filter(pk=pk).first()
    if entry is None or not Record.objects.visible_to(request.user).filter(pk=entry.record_id).exists():
        return None
    return entry


def _entry_refusal(exc):
    from . import external_publications as entries

    code = status.HTTP_403_FORBIDDEN if isinstance(exc, entries.NotYours) else status.HTTP_400_BAD_REQUEST
    return Response({"detail": str(exc)}, status=code)


class PublicationEntryQueueView(APIView):
    """GET /records/publication-entries/ -- RDCO's list of entries waiting for it (IR-1387)."""
    permission_classes = [IsAuthenticated, IsRDCO]

    def get(self, request):
        from .external_publications import waiting_queue

        return Response(waiting_queue())


class PublicationEntryView(APIView):
    """
    PATCH  /records/publication-entries/<id>/ -- an owner's change goes back to RDCO; RDCO's stands.
    DELETE /records/publication-entries/<id>/ -- an owner or RDCO removes it at once.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        from . import external_publications as entries

        entry = _publication_entry(request, pk)
        if entry is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            entry = entries.edit(entry, request.user, request.data)
        except (entries.NotYours, entries.EntryError) as exc:
            return _entry_refusal(exc)
        return Response(entries.entry_payload(entry, full=True))

    def delete(self, request, pk):
        from . import external_publications as entries

        entry = _publication_entry(request, pk)
        if entry is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            entries.remove(entry, request.user)
        except entries.NotYours as exc:
            return _entry_refusal(exc)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PublicationEntryDecisionView(APIView):
    """
    POST /records/publication-entries/<id>/approve/  -- RDCO makes it (or its change) public.
    POST /records/publication-entries/<id>/decline/  {"reason"} -- RDCO declines; the owners are told.
    """
    permission_classes = [IsAuthenticated, IsRDCO]
    decision = "approve"

    def post(self, request, pk):
        from . import external_publications as entries

        entry = _publication_entry(request, pk)
        if entry is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        body = request.data if isinstance(request.data, dict) else {}
        try:
            if self.decision == "approve":
                entry = entries.approve(entry, request.user)
            else:
                entry = entries.decline(entry, request.user, body.get("reason"))
        except entries.EntryError as exc:
            return _entry_refusal(exc)
        return Response(entries.entry_payload(entry, full=True))
