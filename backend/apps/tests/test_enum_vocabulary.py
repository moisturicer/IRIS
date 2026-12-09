"""
IR-135: the workflow vocabulary is defined once, in `core.enums`.

Three guarantees, and they fail for different reasons:

1. **The enums match the database.** Every `TextChoices` value equals what the
   corresponding model field actually stores. This is what makes the refactor a
   source-only change -- a value renamed in the enum fails here before a
   migration is ever written. (IR-274 did retire `rdco_intake` in favour of
   `intake`, and wrote the data migration that rewrites the stored rows.)

2. **No bare vocabulary literal remains in application source.** The scan is
   AST-based rather than textual, so a status word appearing in a comment or a
   docstring is not a finding -- only an actual string constant is. That matters
   here because these modules are heavily commented and half the prose mentions
   the statuses by name.

3. **`ktto_review` is absent.** It was already absent when IR-135 started (the
   grep returned nothing); this pins it so it cannot come back. The frontend's
   `StatusBadge.tsx` still carries the key, which is the drift that prompted the
   ticket -- out of scope here, since labels come from the API (P1-05).

The scan deliberately skips migrations and tests. **Migrations are frozen
history**: a data migration that wrote `"approved"` in April must keep saying
`"approved"`, because it describes what happened then, and CLAUDE.md forbids
editing an applied migration anyway. **Tests keep their literals on purpose**:
a test asserting `response.data["pipeline_status"] == "draft"` is pinning the
wire format, and rewriting it to `PipelineStatus.DRAFT` would make it pass
through any future rename -- exactly the regression this suite should catch.
"""

import ast
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase

from testing.source_files import python_sources

from core.enums import (
    AssignmentState,
    ClearanceStatus,
    DocumentRequestItemState,
    DocumentRequestState,
    IpFiling,
    IpKind,
    Office,
    PipelineStatus,
    DELETE_REVIEW_STATUSES,
    PUBLICLY_VISIBLE_STATUSES,
    ReadingStatus,
    RecordTypeName,
    RequestStatus,
    ReviewDecision,
    ReviewStage,
    RoleName,
    SessionEndReason,
    TrackerPartyState,
    WorkflowState,
)

APPS_DIR = Path(settings.BASE_DIR) / "apps"

#: Every enum whose values must not appear as bare literals in app source.
GOVERNED_ENUMS = (
    PipelineStatus,
    ReviewStage,
    ReviewDecision,
    ClearanceStatus,
    Office,
    RequestStatus,
    # IR-1356 replaced IPType with the IP document kinds. Their filing states
    # (IpFiling) are not governed: "reviewed" and "approved" are ordinary words
    # across the evaluation tools.
    IpKind,
    RecordTypeName,
    RoleName,
    # IR-256: governed from the start, so IR-257 onward cannot write
    # `"active"` by hand. `ResubmissionRequestState` was left out because its
    # `"resubmitted"` was also the review-queue row's response key; IR-268
    # deleted that row, so governing it now is a change of its own.
    # Its `"withdrawn"` is still governed, through `AssignmentState`.
    AssignmentState,
    # IR-258: the derived tracker vocabulary. Never stored, but the frontend
    # branches on these values, so a hand-typed copy is the same drift risk.
    WorkflowState,
    TrackerPartyState,
    # IR-262's document-request vocabulary, governed by IR-347. Its "open",
    # "uploaded" and "missing" also mean unrelated things in six modules.
    # Those files are allowed one by one below, rather than exempting a value
    # everywhere -- but an allowed file is exempt from *every* governed value,
    # so each entry's reason has to hold for the whole file.
    DocumentRequestState,
    DocumentRequestItemState,
    # IR-645: why a sign-in ended. Its "locked" was also `LockUserView`'s
    # response wording, rewritten there rather than allowing the whole module.
    SessionEndReason,
    # IR-566: a reader's status on a saved Record (ADR-044 §2), governed from
    # the start. Its "completed" collides only with `ai/models/shadow.py`,
    # already allowed below as a Celery job's own lifecycle.
    ReadingStatus,
    # `EmbargoState` (IR-811) is left out on purpose: its "active" and "released"
    # mean unrelated things in more than twenty places, and each of those files
    # would be exempted from every other governed value to allow them.
)

GOVERNED_VALUES = {str(member.value) for enum in GOVERNED_ENUMS for member in enum}

#: Sites where a bare literal is correct and must stay. Each entry needs a
#: reason -- an allowlist without one is just a silenced test.
ALLOWED = {
    # IR-831: ExtractionPhase declares processing vocabulary. Its "reading"
    # is Docling reading a PDF, not a person's ReadingStatus on a saved paper.
    # Keep the exemption on this narrow declaration module, not the task body.
    "documents/phases.py",
    # IR-833: declares the author's field-source decisions for Publish. Its
    # "accepted" is an author taking a value the PDF offered, not a workflow
    # request's RequestStatus.ACCEPTED. Declaration only; no workflow state.
    "records/metadata_sources.py",
    # (IR-227) Replaces the entry for the deleted `seed_test_users.py`. Every
    # *workflow* value in this seeder is an enum member -- it drives the real
    # services, so it has to be. The two literals here are the demo students'
    # **surnames**: "Sam Student" and "Ana Adviser", carried over from the
    # seed_demo_users.py script this command absorbed, so the logins keep
    # reading the way people already know them. Same shape as the
    # embedding_space.py entry below: two concepts, one string. Renaming the
    # humans to satisfy a workflow guard would be the tail wagging the dog.
    "records/management/commands/seed_demo.py",
    # Declares its own `EmbeddingSpaceStatus` for a backfill state machine
    # (pending/active/retired). The word "pending" collides with
    # RequestStatus.PENDING and means something unrelated -- an embedding space
    # awaiting backfill, not a person's request awaiting a decision. Two
    # concepts, one string; pointing this file at core.enums would be wrong.
    "ai/models/embedding_space.py",
    # (IR-561) A submission identity's transport response is pending while
    # its original answer is still running. This is not RequestStatus.PENDING
    # (a workflow request awaiting a decision); importing that enum would
    # couple chat retries to institutional workflow. This module contains
    # no workflow states, only claim/replay handling for one chat request.
    "ai/submissions.py",
    # (IR-956) "declined" is a key in the answer-quality grader's frozen JSON
    # rubric: the grader saying an answer refused to answer. It is not a
    # review decision; renaming it would change the frozen set's lock.
    "ai/evaluation/answer_quality.py",
    # (IR-406) Declares its own `SuggestionState` for the Publish dialog's
    # prefill (pending/ready/failed/unsupported, IR-374 spec §4.5): the
    # manuscript *extraction's* status restated for one client -- the same
    # ingestion vocabulary as `PdfExtraction.STATUS`, which core.enums
    # deliberately excludes. Its "pending" collides with RequestStatus.PENDING
    # and means something unrelated: Docling has not finished reading a PDF,
    # not a person's request awaiting a decision. Same shape as the
    # embedding_space.py entry.
    "records/metadata_suggestions.py",
    # (IR-464) "published" here is a word a reader might type in a question --
    # one entry in the `document_reference` rule's English term list, beside
    # "paper", "thesis" and "preprint". It is not a stored value and it is not
    # `PipelineStatus.PUBLISHED`: pointing it at core.enums would tie the
    # vocabulary a human types to the workflow's internal spelling, so renaming
    # the status would silently change what the detector recognises. Same shape
    # as the embedding_space.py entry: two concepts, one string.
    "ai/evidence/rules.py",
    # (IR-466) A Celery job's own lifecycle (pending/.../completed), not a
    # person's request or a Record's stage. Same shape as embedding_space.py.
    "ai/models/shadow.py",
    # (IR-347) The entries below exist because `DocumentRequestState` and
    # `DocumentRequestItemState` became governed. None of them is a document
    # request or an item; each is another concept spelled the same way.
    #
    # `CircuitState.OPEN`: a circuit breaker that has tripped, not a request
    # awaiting documents. Same shape as embedding_space.py.
    "ai/resilience/circuit.py",
    # `IngestionState.UPLOADED`: the first step of the ingestion pipeline, a
    # file that has arrived but not been extracted -- not an owner's answer to
    # a requested item. Same shape as embedding_space.py.
    "ai/ingestion/lifecycle.py",
    # "missing" is a report key: the count of shadow rows recorded but never
    # decided. A number, not an item's state.
    "ai/evidence/shadow.py",
    # "missing" is a report key, twice over: the count of eligible rows with
    # no completed result, and the list of fields a sample plan has not yet
    # declared. Neither is an item's state.
    "ai/evaluation/pilot_report.py",
    # "missing" reads the sample plan's undeclared-fields list built by
    # pilot_report.py above, to name them in the refusal.
    "ai/management/commands/report_evidence_pilot.py",
    # "open" is record detail's response key for the list of open *revision*
    # requests (ADR-032 §5, IR-272), which Paper View reads by that name. It
    # names a list, not a stored state: neither `DocumentRequestState.OPEN`
    # nor `ResubmissionRequestState.OPEN`. Renaming a wire key is out of
    # IR-347's scope. This is a workflow module, so the cost is real: a bare
    # governed value added here later goes unseen. Renaming the key is the fix.
    "reviews/revisions.py",
    # (IR-600) Four more files that IR-549's work added while IR-347 was in
    # review, so IR-347's own list could not include them. Same shape as
    # embedding_space.py: each is another concept spelled the same way.
    #
    # `OPEN`: a paid provider reservation not yet settled (IR-545, ADR-041),
    # a spending record's state, not a request awaiting documents.
    "ai/models/admission.py",
    # "missing" is a stop-word dropped from a comparison heading match, not
    # an item's state.
    "ai/comparison/service.py",
    # "missing" is a report key, three times: cases with no reported count,
    # no assessment and no latency. A list, not an item's state.
    "ai/evaluation/milestone.py",
    # (IR-606) "missing" labels unreported usage in replay evidence;
    # "open" is a provider reservation awaiting settlement. Neither is a
    # document-request item or request state.
    "ai/evaluation/replay.py",
    # (IR-740) The same labels for the dedicated runtime's rows, plus that
    # service's own run states ("completed", "cancelled"), which Django cannot
    # import from the `ai` package. A runtime run is not a request's state.
    "ai/evaluation/runtime_replay.py",
    # "missing" reads that report key from milestone.py to print it.
    "ai/management/commands/eval_pilot_milestone.py",
    # (IR-500) A research tool call's outcome: "rejected" means a malformed
    # model call, not a clearance decision. Same shape as embedding_space.py.
    "ai/research/results.py",
    # (IR-546) A listing candidate's state ("pending" until screened). Not a
    # person's request awaiting a decision. Same shape as embedding_space.py.
    "ai/answers/events.py",
    # (IR-688) `RequestStatus.CANCELLED` is a reader withdrawing a download
    # request. Each file below spells a queued Ask IRIS question's own
    # `cancelled` (an `AskRun` the asker stopped, ADR-040), which predates it:
    # another concept, one string. Same shape as embedding_space.py.
    "ai/controller/loop.py",
    "ai/durable.py",
    "ai/evaluation/capacity.py",
    "ai/models/queued.py",
    "ai/public.py",
}


def _is_docstring_node(node, parents):
    """True when this string constant is a module/class/function docstring."""
    parent = parents.get(id(node))
    if not isinstance(parent, ast.Expr):
        return False
    grandparent = parents.get(id(parent))
    if not isinstance(grandparent, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    return grandparent.body and grandparent.body[0] is parent


#: Assignment targets whose string members name *model fields*, not values.
FIELD_LIST_TARGETS = {
    "fields", "read_only_fields", "exclude", "ordering", "ordering_fields",
    "search_fields", "filterset_fields", "list_display", "list_filter",
}

#: Queryset methods whose string arguments are field paths, not values.
FIELD_PATH_CALLS = {
    "select_related", "prefetch_related", "only", "defer",
    "values", "values_list", "order_by", "distinct",
}


def _ancestors(node, parents, limit=6):
    seen = []
    current = parents.get(id(node))
    while current is not None and len(seen) < limit:
        seen.append(current)
        current = parents.get(id(current))
    return seen


def _is_orm_field_path(node, parents):
    """
    True when this string names a model field rather than a stored value.

    `"adviser"` is both `ReviewStage.ADVISER` and a `Record` field, and
    `fields = ("adviser", "added_by", ...)` means the latter. Rewriting those to
    `ReviewStage.ADVISER` would be actively wrong -- it happens to produce the
    same string, so nothing would break until someone relabelled the stage and
    the serializer quietly started asking for a field that does not exist.
    Field paths and stored values are two namespaces that share spellings.
    """
    for ancestor in _ancestors(node, parents):
        if isinstance(ancestor, ast.Assign):
            for target in ancestor.targets:
                if isinstance(target, ast.Name) and target.id in FIELD_LIST_TARGETS:
                    return True
        # `fields=[...]` in a constraint or an index names fields, like the
        # `fields = (...)` assignments above (IR-877: `ViewedMark.reading`).
        if isinstance(ancestor, ast.keyword) and ancestor.arg in ("update_fields", "fields"):
            return True
        if isinstance(ancestor, ast.Call):
            func = ancestor.func
            if isinstance(func, ast.Attribute) and func.attr in FIELD_PATH_CALLS:
                return True
    return False


def _bare_vocabulary_literals(path):
    """Every governed value appearing as a real string constant in `path`."""
    tree = ast.parse(path.read_text(encoding="utf-8"))

    parents = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[id(child)] = parent

    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        if node.value not in GOVERNED_VALUES:
            continue
        if _is_docstring_node(node, parents):
            continue
        if _is_orm_field_path(node, parents):
            continue
        found.append((node.lineno, node.value))
    return found


def _scanned_files():
    for path in python_sources(APPS_DIR):
        rel = path.relative_to(APPS_DIR).as_posix()
        if "/migrations/" in f"/{rel}":
            continue
        if "test" in path.name or "/tests/" in f"/{rel}":
            continue
        if rel in ALLOWED:
            continue
        yield rel, path


class VocabularyIsSingleSourcedTests(SimpleTestCase):
    """No module may spell a workflow value out by hand."""

    def test_no_bare_vocabulary_literals_in_app_source(self):
        offenders = {}
        for rel, path in _scanned_files():
            found = _bare_vocabulary_literals(path)
            if found:
                offenders[rel] = found

        self.assertEqual(
            offenders, {},
            "bare workflow literals remain -- import the value from core.enums "
            f"instead:\n{_format(offenders)}",
        )

    def test_the_scan_actually_scans_something(self):
        """
        A guard on the guard. If the walk stops finding files -- a moved `apps/`
        directory, a changed BASE_DIR -- the test above passes vacuously, which
        is the failure mode that made a green suite meaningless twice before
        (IR-163, IR-165).
        """
        scanned = list(_scanned_files())
        self.assertGreater(len(scanned), 30, "the vocabulary scan found almost no files to read")
        self.assertGreater(len(GOVERNED_VALUES), 30, "the governed vocabulary looks truncated")

    def test_the_retired_pipeline_vocabulary_is_absent_from_app_source(self):
        """
        **Updated deliberately by IR-274.** The fixed pipeline's five stage
        statuses, the stored `declined` and the `rdco_intake` stage left the
        enums, so they also left `GOVERNED_VALUES` -- and the scan above would
        no longer notice one typed back in by hand. This scan bans them as
        string constants in live app source instead.

        `declined` is still a review decision, a clearance and a request
        status, so only its *pipeline* meaning is asserted gone (from the enum,
        below). `list_unassigned_intake` is allowed: it is IR-260's cutover
        preflight, run against a database that has not migrated yet, and it
        reads the stored values that database still holds.
        """
        retired = {
            "adviser_review", "rdco_intake", "itso_review", "parallel_review", "rdco_review",
        }
        self.assertFalse(retired & set(PipelineStatus.values))
        self.assertNotIn("declined", PipelineStatus.values)
        self.assertNotIn("rdco_intake", ReviewStage.values)

        allowed = {"records/management/commands/list_unassigned_intake.py"}
        hits = []
        for path in sorted(APPS_DIR.rglob("*.py")):
            rel = path.relative_to(APPS_DIR).as_posix()
            if "/migrations/" in f"/{rel}" or "test" in path.name or "/tests/" in f"/{rel}":
                continue
            if rel in allowed:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and node.value in retired:
                    hits.append((rel, node.lineno, node.value))
        self.assertEqual(hits, [], f"retired pipeline vocabulary is back: {hits}")

    def test_ktto_review_is_absent_from_live_backend_code(self):
        """
        Never a current backend value. It survives in the frontend's StatusBadge
        map, which is the drift IR-135 was written from.

        **Migrations are exempt and must stay exempt.** `records/0001_initial`
        names `ktto_review` in its `choices` because that is what the field
        genuinely looked like when the migration was written. History is a
        record of what was, not a place to assert what should be, and CLAUDE.md
        forbids editing an applied migration. Excluding them is the point of
        this test, not a hole in it.
        """
        self.assertNotIn("ktto_review", {str(s.value) for s in PipelineStatus})

        hits = []
        for path in python_sources(settings.BASE_DIR):
            rel = path.relative_to(settings.BASE_DIR).as_posix()
            if "/migrations/" in f"/{rel}":
                continue
            # Tests too, and this file most of all: it has to name the value it
            # is banning in order to ban it.
            if "test" in path.name or "/tests/" in f"/{rel}":
                continue
            if "ktto_review" in path.read_text(encoding="utf-8"):
                hits.append(rel)
        self.assertEqual(hits, [], f"'ktto_review' is back in live backend code: {hits}")


class EnumsMatchTheDatabaseTests(TestCase):
    """
    The values are the stored values. IR-135 renames nothing, and this is what
    proves it -- read off the model fields rather than restated by hand.
    """

    def test_pipeline_status_choices_come_from_the_enum(self):
        from apps.records.models import Record

        field = Record._meta.get_field("pipeline_status")
        self.assertEqual(list(field.choices), list(PipelineStatus.choices))
        self.assertEqual(field.default, PipelineStatus.DRAFT)

    def test_reading_status_choices_come_from_the_enum(self):
        from apps.library.models import SavedRecord

        field = SavedRecord._meta.get_field("reading_status")
        self.assertEqual(list(field.choices), list(ReadingStatus.choices))
        self.assertTrue(field.null)

    def test_review_choices_come_from_the_enums(self):
        from apps.reviews.models import Review

        self.assertEqual(
            list(Review._meta.get_field("stage").choices), list(ReviewStage.choices)
        )
        self.assertEqual(
            list(Review._meta.get_field("status").choices), list(ReviewDecision.choices)
        )

    def test_clearance_choices_come_from_the_enums(self):
        from apps.reviews.models import RecordClearance

        self.assertEqual(
            list(RecordClearance._meta.get_field("office").choices), list(Office.choices)
        )
        self.assertEqual(
            list(RecordClearance._meta.get_field("status").choices), list(ClearanceStatus.choices)
        )
        self.assertEqual(
            RecordClearance._meta.get_field("status").default, ClearanceStatus.PENDING
        )

    def test_request_status_is_shared_by_all_three_request_models(self):
        from apps.accounts.models import RoleRequest
        from apps.records.models import DeleteRequest, DownloadRequest

        for model in (DownloadRequest, DeleteRequest, RoleRequest):
            with self.subTest(model=model.__name__):
                field = model._meta.get_field("status")
                self.assertEqual(list(field.choices), list(RequestStatus.choices))
                self.assertEqual(field.default, RequestStatus.PENDING)

    def test_session_end_reason_choices_come_from_the_enum(self):
        from apps.accounts.models import UserSession

        field = UserSession._meta.get_field("ended_reason")
        self.assertEqual(list(field.choices), list(SessionEndReason.choices))
        self.assertTrue(field.null)

    def test_ip_choices_come_from_the_enums(self):
        # IR-1356: `Record.ip_type` is gone; the kind is on the Requirement and
        # the filing state on the paper's IP document.
        from apps.documents.models import IpDocumentStatus, UploadSlot

        self.assertEqual(list(UploadSlot._meta.get_field("ip_kind").choices), list(IpKind.choices))
        self.assertEqual(list(IpDocumentStatus._meta.get_field("state").choices), list(IpFiling.choices))

    def test_publicly_visible_statuses_are_pipeline_statuses(self):
        """
        The tuple IR-153's visibility predicate filters on. It must stay a subset
        of the pipeline vocabulary -- a typo here silently empties Discover.
        """
        self.assertTrue(set(PUBLICLY_VISIBLE_STATUSES) <= {s.value for s in PipelineStatus})
        # Rule change, IR-264 (ADR-021 §13): 3 -> 1. Published only; approved and
        # completed Proposals left the public catalogue. Changed deliberately --
        # a Proposal status creeping back in here would put it in Discover and
        # Ask IRIS again.
        self.assertEqual(tuple(PUBLICLY_VISIBLE_STATUSES), (PipelineStatus.PUBLISHED,))

    def test_delete_review_statuses_still_cover_accepted_proposals(self):
        """
        IR-264 decoupled deletion from visibility. If this set ever shrank back
        to the public one, an owner could soft-delete an approved or completed
        Proposal with no RDCO review.
        """
        self.assertEqual(
            set(DELETE_REVIEW_STATUSES),
            {PipelineStatus.PUBLISHED, PipelineStatus.APPROVED, PipelineStatus.COMPLETED},
        )

    def test_seeded_role_names_exist(self):
        """`RoleName` claims to mirror rows migration accounts/0003 seeds."""
        from apps.accounts.models import Role

        seeded = set(Role.objects.values_list("name", flat=True))
        missing = {r.value for r in RoleName} - seeded
        self.assertEqual(missing, set(), f"RoleName names no seeded Role: {missing}")

    def test_seeded_record_type_names_exist(self):
        """`RecordTypeName` claims to mirror rows migration records/0002 seeds."""
        from apps.records.models import RecordType

        seeded = set(RecordType.objects.values_list("name", flat=True))
        missing = {t.value for t in RecordTypeName} - seeded
        self.assertEqual(missing, set(), f"RecordTypeName names no seeded RecordType: {missing}")


def _format(offenders):
    return "\n".join(
        f"  {rel}:{line}  {value!r}"
        for rel, found in sorted(offenders.items())
        for line, value in found
    )
