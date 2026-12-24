"""
The declared expected-access table (IR-615).

Keyed by app, then URL name, then HTTP method. Every route
`routes.enumerate_routes()` finds must appear here, or in a namespace
`routes.OUT_OF_SCOPE_NAMESPACES` names; anything
else fails `test_access_matrix` with the route's name.

**Never edit a row to make a failing route pass** (IR-611). A row says what
the route should do, from the ADRs and from the decisions written into the
code it governs. A route that does otherwise is a bug, filed with the
`area-security` label and marked `KnownDefect` in its cell, which keeps the
correct outcome and fails the day the bug is fixed.

Each row lists one outcome per role, in `world.ROLES` order:

    anon  other  owner  adviser  seated  unseated  coordinator  rdco  admin  sysadmin

`anon` has no credentials; `other` is a Student with no claim on anything;
`owner` owns every record in the world; `adviser` advises them; `seated`
holds an opened ITSO seat on `record` and `revising`; `unseated` is an ITSO
pool member and `coordinator` an ITSO coordinator, neither seated; `rdco` is
RDCO, seated nowhere; `admin` is the role-less superuser; `sysadmin` is the
System Admin, which holds no workflow access and so mostly reads like `admin`. Each role's
relation to an object is the world's (see `world.build_world`), so on
`at_adviser`, which no office holds yet, `seated` is one more ITSO member.
"""

from __future__ import annotations

from dataclasses import dataclass

from .cells import (
    ANON, DENY, HIDE, OK, Call, Case, Ref, Upload, row,

)

# -- shorthands -------------------------------------------------------------

#: Any signed-in account; the anonymous caller is refused before lookup.
SIGNED_IN = row(ANON, OK, OK, OK, OK, OK, OK, OK, OK, OK)
#: The System Admin alone (`IsSystemAdmin`, ADR-051 §3): the Audit Log, system
#: settings and the coordinator flag. RDCO and a role-less superuser are refused.
SYSTEM_ADMIN_ONLY = row(ANON, DENY, DENY, DENY, DENY, DENY, DENY, DENY, DENY, OK)
#: RDCO or the System Admin (`IsAccountAdmin`): the Users page and role changes,
#: where `role_change_refusal` then says who may give which role.
ACCOUNT_ADMINS = row(ANON, DENY, DENY, DENY, DENY, DENY, DENY, OK, DENY, OK)
#: RDCO alone: `IsAdmin` / `IsRDCO`, a role gate before any lookup.
RDCO_ONLY = row(ANON, DENY, DENY, DENY, DENY, DENY, DENY, OK, DENY, DENY)
#: Office staff alone (`IsStaff`): KTTO, RDCO, ITSO, IERC.
OFFICE_ONLY = row(ANON, DENY, DENY, DENY, OK, OK, OK, OK, DENY, DENY)
#: `record` read through `visible_to()`: owner, Adviser, every office.
READS_RECORD = row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE)
#: Notes and highlights on `record`, which is in review (IR-1326, ADR-064 and
#: ADR-065 as amended 2026-11-24): only a published paper takes them, so every
#: account, its owner included, gets the 404 of a missing Record.
UNPUBLISHED_ANNOTATION = row(ANON, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE)
#: `record`, an owner's act: visible non-owners are refused, others hidden.
OWNER_ACTS = row(ANON, HIDE, OK, DENY, DENY, DENY, DENY, DENY, HIDE, HIDE)
# ADR-052 §5 as amended for IR-882: the Adviser or RDCO date an embargo, and no
# owner or other office does. The same people as a release.
SETS_EMBARGO = row(ANON, HIDE, DENY, OK, DENY, DENY, DENY, OK, HIDE, HIDE)
# ADR-052 §6: the Adviser or RDCO release one, and never a student owner.
RELEASES_EMBARGO = row(ANON, HIDE, DENY, OK, DENY, DENY, DENY, OK, HIDE, HIDE)
# ADR-052 §11 as amended by IR-1355: ITSO alone releases an IP mark, whether
# or not seated. The world's paper is unmarked, so ITSO is answered 400, which
# still counts as allowed; the release itself is `records/test_ip_release.py`.
RELEASES_IP = row(ANON, HIDE, DENY, DENY, OK, OK, OK, DENY, HIDE, HIDE)
#: `record`, the seated ITSO reviewer's act alone.
SEAT_ACTS = row(ANON, HIDE, DENY, DENY, OK, DENY, DENY, DENY, HIDE, HIDE)
#: `feed`, a reader's private saved feed (IR-577): its owner alone; everyone
#: else cannot know it exists.
OWNS_FEED = row(ANON, HIDE, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE)
#: `saved_reply`, a person's private saved reply (IR-877): the same shape.
OWNS_SAVED_REPLY = OWNS_FEED
#: `folder`, a reader's own folder (IR-572): the same shape.
OWNS_FOLDER = OWNS_FEED
#: The AI runtime alone, which proves itself with the service secret (IR-1440).
RUNTIME_ONLY = row(HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE)
#: `record`'s documents: owner or office staff (`owns_or_staffs_record`, IR-153).
DOCUMENTS = row(ANON, DENY, OK, DENY, OK, OK, OK, OK, DENY, DENY)
#: Reading them: the same, plus the record's Adviser, who reads and downloads
#: but never uploads or deletes (`may_read_record_documents`, IR-1200,
#: ADR-022 §Amendment 6).
READS_DOCUMENTS = row(ANON, DENY, OK, OK, OK, OK, OK, OK, DENY, DENY)

#: ADR-022 Â§Amendment 4 point 4, recorded 2026-09-24: `authorize_record_documents`
#: answers 403 even to a caller who cannot see the Record, because the Record id
#: is the caller's own parameter. The documents app's upload and listing routes
#: only; every other route follows the 404 convention.
DOCUMENTS_EXCEPTION = (
    "ADR-022 Â§Amendment 4 point 4: authorize_record_documents answers 403 to a caller "
    "who cannot see the Record, whose id they supplied (IR-153)"
)


@dataclass(frozen=True)
class Entry:
    """A route's declared access: one or more cases per method."""

    methods: dict[str, Case | list[Case]]
    #: Cited reason this route may answer a hidden object unlike a missing one.
    waiver: str = ""

    def cases(self, method: str) -> list[Case]:
        declared = self.methods[method]
        return declared if isinstance(declared, list) else [declared]


@dataclass(frozen=True)
class Shadowed:
    """A route no request can reach: an earlier pattern matches its path first."""

    by: str
    why: str


def _case(cells, **call) -> Case:
    return Case(Call(**call), cells)


RECORD = {"pk": Ref("record")}
ROUTE_TO_IERC = {"to": [{"party": "ierc"}], "reason": "Human participants."}

RECORDS: dict[str, Entry | Shadowed] = {
    # -- the catalogue and the reader's own lists ------------------------
    "record-list": Entry({
        "GET": _case(SIGNED_IN),
        # Authors only: Student or Adviser (IR-165, AUTHOR_ROLES).
        "POST": _case(
            row(ANON, OK, OK, OK, DENY, DENY, DENY, DENY, DENY, DENY),
            data={"title": "A disclosure", "abstract": "x"},
        ),
    }),
    "api-root": Shadowed(
        by="record-list",
        why="RecordViewSet is registered at the router's empty prefix, so its list "
            "matches /records/ before DefaultRouter's root view",
    ),
    "record-facets": Entry({"GET": _case(SIGNED_IN)}),
    "record-for-you": Entry({"GET": _case(SIGNED_IN)}),
    "record-interests": Entry({
        "GET": _case(SIGNED_IN),
        "PUT": _case(SIGNED_IN, data={}),
        "DELETE": _case(SIGNED_IN),
    }),
    # IR-576: dismiss only a readable Record; Undo deletes only one's own
    # feedback and returns the same empty success for hidden or missing ids.
    "record-not-interested": Entry({
        "POST": _case(READS_RECORD, kwargs=RECORD, data={}),
        "DELETE": _case(SIGNED_IN, kwargs=RECORD),
    }),
    # Summary cards of Discoverable Proposals (ADR-032 §8, IR-1453).
    "record-proposals": Entry({"GET": _case(SIGNED_IN)}),
    "record-mine": Entry({"GET": _case(SIGNED_IN)}),

    # -- one record ------------------------------------------------------
    "record-detail": Entry({
        "GET": _case(READS_RECORD, kwargs=RECORD),
        # Details, submission and deletion are an owner's alone (IR-507, IR-508).
        "PUT": _case(OWNER_ACTS, kwargs=RECORD, data={"title": "Renamed"}),
        "PATCH": _case(OWNER_ACTS, kwargs=RECORD, data={"title": "Renamed"}),
        "DELETE": _case(OWNER_ACTS, kwargs=RECORD),
    }),
    "record-submit": Entry({"POST": _case(OWNER_ACTS, kwargs=RECORD, data={})}),
    "record-embargo-set": Entry({"POST": _case(
        SETS_EMBARGO, kwargs=RECORD, data={"embargoed_until": "2099-01-01"},
    )}),
    "record-embargo-release": Entry({"POST": _case(RELEASES_EMBARGO, kwargs=RECORD)}),
    "record-ip-release": Entry({"POST": _case(RELEASES_IP, kwargs=RECORD)}),
    # ADR-051 §10 (IR-797): RDCO alone replaces an Adviser, adds an owner to,
    # or withdraws a paper in review. A role gate before the lookup; an empty
    # body is refused with a 400 for RDCO, so the call changes nothing.
    "record-replace-adviser": Entry({"POST": _case(RDCO_ONLY, kwargs=RECORD, data={})}),
    "record-add-owner": Entry({"POST": _case(RDCO_ONLY, kwargs=RECORD, data={})}),
    "record-withdraw": Entry({"POST": _case(RDCO_ONLY, kwargs=RECORD, data={})}),
    # ADR-047 §10 (IR-878): RDCO alone publishes an Unlisted paper later. A role
    # gate before the lookup; `record` is in review, not Unlisted, so RDCO gets
    # a 400 and the call changes nothing.
    "record-publish-unlisted": Entry({"POST": _case(RDCO_ONLY, kwargs=RECORD, data={})}),
    # ADR-051 decision 27 (IR-801): any owner names the Contact person, and no
    # office, Adviser or RDCO does. An empty body is a 400 for the owner, so the
    # call changes nothing.
    "record-contact-person": Entry({"POST": _case(OWNER_ACTS, kwargs=RECORD, data={})}),
    # ADR-032 §8 (IR-1453): an owner makes their Proposal Discoverable. `record`
    # is a Thesis, so the owner gets a 400 and the call changes nothing.
    "record-visibility": Entry({"PUT": _case(
        OWNER_ACTS, kwargs=RECORD, data={"proposal_visibility": "discoverable"},
    )}),
    "record-continue-as": Entry({"POST": _case(
        OWNER_ACTS, kwargs=RECORD, data={"record_type": Ref("record", "record_type_id")},
    )}),
    "record-manuscript": Entry({"GET": _case(READS_RECORD, kwargs=RECORD)}),
    # Discover's first-page image is read as the paper is (IR-1241): anyone
    # signed in for a published paper, readers of the record for one in review.
    "record-first-page": Entry({
        "GET": [
            Case(Call(kwargs={"pk": Ref("published")}), SIGNED_IN, label="a published record"),
            Case(Call(kwargs=RECORD), READS_RECORD, label="a record in review"),
        ],
    }),
    # A Figure is read as the paper is (IR-845).
    "record-figure": Entry({
        "GET": _case(READS_RECORD, kwargs={"pk": Ref("record"), "figure_id": Ref("figure")}),
    }),
    # The list of those Figures, for an answer that points at one (IR-293).
    "record-figures": Entry({"GET": _case(READS_RECORD, kwargs=RECORD)}),
    # Earlier versions are review material: participants, or the pool of a
    # party with an active assignment (IR-479). ADR-047 makes RDCO active on `record`.
    "record-version-manuscript": Entry({
        "GET": _case(
            row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE),
            kwargs={"pk": Ref("record"), "number": Ref("version", "number")},
        ),
    }),
    # A Version's review text is review material too (ADR-058 §4, IR-871).
    "record-version-text": Entry({
        "GET": _case(
            row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE),
            kwargs={"pk": Ref("record"), "number": Ref("version", "number")},
        ),
    }),
    # Comparing two Versions is review material too (ADR-058 §3 and §4,
    # IR-873). The world's record has one Version, so a reader it admits gets
    # the 400 that says there is nothing to compare: still not a refusal.
    "record-version-compare": Entry({
        "GET": _case(row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE), kwargs=RECORD),
    }),
    # A Viewed mark (IR-877, ADR-032 §7 Conveniences) is the caller's own, on
    # a comparison only the review's readers see: the same readers, and the
    # one-Version world record is the same non-refusing 400.
    "record-version-compare-viewed": Entry({
        "POST": _case(row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE), kwargs=RECORD,
                      data={"from": 1, "to": 2, "side": "to", "key": "introduction", "viewed": True}),
    }),
    # The response to reviewers is review material (ADR-032 §7, IR-876).
    "record-response-letters": Entry({
        "GET": _case(row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE), kwargs=RECORD),
    }),
    "record-similar": Entry({"GET": _case(READS_RECORD, kwargs=RECORD)}),
    # UniLink's papers and Proposals (IR-1454): whoever can open the Record.
    "record-build-on": Entry({"GET": _case(READS_RECORD, kwargs=RECORD)}),
    # ADR-029: novelty results belong only to the Proposal's owner.
    "record-related-research": Entry({
        "GET": _case(row(ANON, HIDE, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE), kwargs=RECORD),
    }),
    "record-tracker": Entry({"GET": _case(READS_RECORD, kwargs=RECORD)}),
    "record-increment-access": Entry({"POST": _case(READS_RECORD, kwargs=RECORD, data={})}),
    # The manuscript's own text, for the person publishing it (IR-406).
    "record-metadata-suggestions": Entry({
        "GET": _case(row(ANON, HIDE, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE), kwargs=RECORD),
    }),
    # IR-832: only an owner may inspect or acknowledge candidates for Publish.
    "record-duplicate-matches": Entry({
        "GET": _case(row(ANON, HIDE, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE), kwargs=RECORD),
    }),
    "record-acknowledge-duplicates": Entry({
        "POST": _case(row(ANON, HIDE, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE), kwargs=RECORD,
                      data={"candidate_ids": []}),
    }),
    # IR-831: only an owner can explicitly retry the current Manuscript.
    "record-retry-extraction": Entry({
        "POST": _case(row(ANON, HIDE, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE),
                      kwargs=RECORD, data={}),
    }),
    # Any office, on any record it can see (decided 2026-10-11). A role gate
    # before lookup, so a non-office caller's 403 is the same for a missing id.
    "record-tags": Entry({"PATCH": _case(OFFICE_ONLY, kwargs=RECORD, data={"is_ip": True})}),
    # A paper's IP documents (IR-1356, ADR-077): read as its documents are, once
    # the paper is visible; any ITSO member sets a status, seated or not. The
    # world's slot is no IP document, so ITSO is answered 400, still allowed.
    "record-ip-documents": Entry({"GET": _case(row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE), kwargs=RECORD)}),
    "record-ip-document": Entry({"PUT": _case(
        row(ANON, HIDE, DENY, DENY, OK, OK, OK, DENY, HIDE, HIDE),
        kwargs={"pk": Ref("record"), "slot_id": Ref("slot")}, data={"state": "filed"},
    )}),

    # -- document requests (ADR-022 Â§5, Â§Amendment 5) --------------------
    # Read by participation, never by role: the owner, and anyone who can
    # staff a party that took part -- the Adviser, ITSO's whole pool. RDCO
    # took no part in `record`, so sees it but not its requests.
    "record-document-requests": Entry({
        "GET": _case(row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE), kwargs=RECORD),
        # Asked by an active assignment the caller can staff and holds a seat
        # on (IR-1226): ITSO's seated reviewer here; the pool, the coordinator
        # and RDCO, seated nowhere, are refused.
        "POST": _case(
            row(ANON, HIDE, DENY, DENY, OK, DENY, DENY, DENY, HIDE, HIDE), kwargs=RECORD,
            data={"message": "Please attach it.", "items": [{"label": "Endorsement"}]},
        ),
    }),
    "record-document-request-slots": Entry({"GET": _case(READS_RECORD, kwargs=RECORD)}),

    # -- "Also published in" (IR-1387, ADR-076) ---------------------------
    # Read as the paper is (the approved entries to anyone, all to owners and
    # RDCO); an owner adds one. An owner or RDCO edits or removes one; RDCO
    # alone sees the queue and approves or declines.
    "record-external-publications": Entry({
        "GET": _case(READS_RECORD, kwargs=RECORD),
        "POST": _case(OWNER_ACTS, kwargs=RECORD, data={
            "kind": "journal", "venue": "ACM Digital Library", "year": 2026, "doi": "10.1145/1",
        }),
    }),
    "publication-entries": Entry({"GET": _case(RDCO_ONLY)}),
    "publication-entry": Entry({
        "PATCH": _case(
            row(ANON, DENY, OK, DENY, DENY, DENY, DENY, OK, DENY, DENY),
            kwargs={"pk": Ref("publication_entry")}, data={"venue": "Matrix Journal of Things"},
        ),
        "DELETE": _case(
            row(ANON, DENY, OK, DENY, DENY, DENY, DENY, OK, DENY, DENY),
            kwargs={"pk": Ref("publication_entry")},
        ),
    }),
    "publication-entry-approve": Entry({"POST": _case(
        RDCO_ONLY, kwargs={"pk": Ref("publication_entry")}, data={},
    )}),
    "publication-entry-decline": Entry({"POST": _case(
        RDCO_ONLY, kwargs={"pk": Ref("publication_entry")}, data={"reason": "The DOI does not resolve."},
    )}),

    # -- the review acts (ADR-032) -----------------------------------------
    # At the Adviser's step: only the record's Adviser accepts and routes, or decides.
    "record-accept-and-route": Entry({
        "POST": _case(
            row(ANON, HIDE, DENY, OK, DENY, DENY, DENY, DENY, HIDE, HIDE),
            kwargs={"pk": Ref("at_adviser")},
            data={"to": [{"party": "rdco"}], "reason": "Possible IP."},
        ),
    }),
    "record-decide": Entry({
        "POST": _case(
            row(ANON, HIDE, DENY, OK, DENY, DENY, DENY, DENY, HIDE, HIDE),
            kwargs={"pk": Ref("at_adviser")},
            data={"outcome": "reject", "comment": "Out of scope.", "token": "stale"},
        ),
    }),
    # Past it: an office seat holder routes onward, clears, or asks for a revision.
    "record-route": Entry({"POST": _case(SEAT_ACTS, kwargs=RECORD, data=ROUTE_TO_IERC)}),
    "record-route-options": Entry({"GET": _case(SEAT_ACTS, kwargs=RECORD)}),
    "record-office-review": Entry({
        "POST": _case(SEAT_ACTS, kwargs=RECORD, data={"outcome": "cleared", "comment": ""}),
    }),
    "record-request-revision": Entry({
        "POST": _case(SEAT_ACTS, kwargs=RECORD, data={"reason": "Cite the prior art."}),
    }),
    # On `revising`, which ITSO's seat holder asked to be revised.
    "record-withdraw-revision-request": Entry({
        "POST": _case(
            SEAT_ACTS, data={},
            kwargs={"pk": Ref("revising"), "request_id": Ref("revision_request")},
        ),
    }),
    "record-new-version": Entry({
        "POST": _case(OWNER_ACTS, kwargs={"pk": Ref("revising")}, data={}),
    }),
    # Owner only. On `revising` nothing is unsent, so the owner is authorized
    # and told so (400), the way `new-version/` is (IR-1047).
    "record-discard-revised-manuscript": Entry({
        "POST": _case(OWNER_ACTS, kwargs={"pk": Ref("revising")}, data={}),
    }),
    # *Submit added documents* (ADR-022 Amendment 8, IR-1322): owner only. On
    # `record` the owner holds nothing, so is authorized and told so (400). A
    # held upload is the owners' alone, a 404 to anyone else: the world's upload
    # is sent, and `documents/tests/test_held_uploads.py` covers a held one.
    "record-send-documents": Entry({
        "POST": _case(OWNER_ACTS, kwargs=RECORD, data={}),
    }),
    # The review discussion (IR-419, ADR-032 §7): read under `may_read_review`
    # (participants, and the pool of a party holding the record now), written by
    # participants alone, so ITSO's unseated pool reads and is refused. RDCO
    # holds an assignment from the Adviser’s send (ADR-047), but this account has no Seat. An edit is its author’s.
    # The Adviser's seat on `record` is done, so since IR-1226 (2026-11-19) they
    # still write in Conversation but start, resolve and reopen no thread.
    "record-review-comments": Entry({
        "GET": _case(row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE), kwargs=RECORD),
        "POST": [
            _case(
                row(ANON, HIDE, OK, DENY, OK, DENY, DENY, DENY, HIDE, HIDE),
                kwargs=RECORD, data={"body": "Which version is this?"},
            ),
            _case(
                row(ANON, HIDE, OK, OK, OK, DENY, DENY, DENY, HIDE, HIDE),
                kwargs=RECORD, data={"body": "Which version is this?", "kind": "discussion"},
            ),
        ],
    }),
    # Whom a writer may mention (IR-877): the writers of the discussion only,
    # so a pool member who reads it is refused, as POST above refuses them.
    "record-review-mentionable": Entry({
        "GET": _case(row(ANON, HIDE, OK, OK, OK, DENY, DENY, DENY, HIDE, HIDE), kwargs=RECORD),
    }),
    "record-review-comment": Entry({
        "PATCH": _case(
            row(ANON, HIDE, OK, DENY, DENY, DENY, DENY, DENY, HIDE, HIDE),
            kwargs={"pk": Ref("record"), "comment_id": Ref("review_comment")},
            data={"body": "Is the signed endorsement enough?"},
        ),
        # A writer deletes only their own draft (IR-874). The owner's comment
        # is sent, so the owner is authorized and then told so (400).
        "DELETE": _case(
            OWNER_ACTS, kwargs={"pk": Ref("record"), "comment_id": Ref("review_comment")},
        ),
    }),
    # Review threads (ADR-032 §7, IR-874): read under `may_read_review`, acted on
    # by participants. On ITSO's sent Must fix: its seated reviewer alone changes
    # its severity, the owner answers it but may not resolve it, and a
    # participant resolves it. On the owner's own thread any participant resolves.
    "record-review-thread-act": Entry({"POST": [
        _case(
            row(ANON, HIDE, OK, DENY, OK, DENY, DENY, DENY, HIDE, HIDE),
            kwargs={"pk": Ref("record"), "comment_id": Ref("review_comment"), "act": "resolve"},
        ),
        _case(
            row(ANON, HIDE, DENY, DENY, OK, DENY, DENY, DENY, HIDE, HIDE),
            kwargs={"pk": Ref("record"), "comment_id": Ref("review_thread"), "act": "resolve"},
        ),
        _case(
            row(ANON, HIDE, OK, DENY, OK, DENY, DENY, DENY, HIDE, HIDE),
            kwargs={"pk": Ref("record"), "comment_id": Ref("review_thread"), "act": "reopen"},
        ),
        _case(
            SEAT_ACTS,
            kwargs={"pk": Ref("record"), "comment_id": Ref("review_thread"), "act": "severity"},
            data={"severity": "suggestion"},
        ),
        _case(
            OWNER_ACTS,
            kwargs={"pk": Ref("record"), "comment_id": Ref("review_thread"), "act": "answer"},
            data={"answer": "addressed", "note": "Section 4."},
        ),
    ]}),
    # Finish review (IR-874): an open Seat holder alone. The Adviser's part on
    # `record` is over and RDCO holds no seat there, so both are refused.
    "record-finish-review": Entry({
        "POST": _case(
            SEAT_ACTS, kwargs=RECORD, data={"verdict": "comment_only", "summary": "Read it through."},
        ),
    }),

    # -- bulk import: RDCO alone publishes legacy imports (ADR-047, IR-1390) --
    "record-import-excel": Entry({"POST": _case(RDCO_ONLY, data={}, format="multipart")}),
    "record-download-template": Entry({"GET": _case(RDCO_ONLY)}),
    # Research performance by college and department (IR-1388): counts only,
    # the System Admin alone; RDCO and the role-less superuser are refused.
    "research-performance": Entry({"GET": _case(SYSTEM_ADMIN_ONLY)}),

    # -- download requests ------------------------------------------------
    "download-requests": Entry({
        "GET": _case(RDCO_ONLY),
        "POST": _case(SIGNED_IN, data={"record": Ref("published"), "note": "For my thesis."}),
    }),
    # IR-743: every reader's own requests; anyone else's are never listed.
    "download-requests-mine": Entry({"GET": _case(SIGNED_IN)}),
    "download-request-detail": Entry({
        "GET": _case(RDCO_ONLY, kwargs={"pk": Ref("download_request")}),
        "PATCH": _case(
            RDCO_ONLY, kwargs={"pk": Ref("download_request")},
            data={"action": "decline", "note": "Not now."},
        ),
    }),
    "download-request-approve": Entry({
        "POST": _case(RDCO_ONLY, kwargs={"pk": Ref("download_request")}, data={}),
    }),
    "download-request-decline": Entry({
        "POST": _case(RDCO_ONLY, kwargs={"pk": Ref("download_request")}, data={"note": "Not now."}),
    }),
    # IR-688: RDCO ends `other`'s live grant, with a note.
    "download-request-revoke": Entry({
        "POST": _case(RDCO_ONLY, kwargs={"pk": Ref("download_grant")}, data={"note": "Misused."}),
    }),
    # IR-688: only the requester (`other`) cancels their own pending request;
    # everyone else's lookup is narrowed to their own, so it is hidden.
    "download-request-cancel": Entry({
        "POST": _case(
            row(ANON, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE),
            kwargs={"pk": Ref("download_request")}, data={},
        ),
    }),
    # Comments on a published paper (IR-690): anyone signed in reads and
    # writes; a paper in review answers like a hidden record, even to those
    # who may read it. Only a comment's writer edits or deletes it.
    "record-comments": Entry({
        "GET": [
            Case(Call(kwargs={"pk": Ref("published")}), row(ANON, OK, OK, OK, OK, OK, OK, OK, OK, OK),
                 label="a published record"),
            Case(Call(kwargs=RECORD), row(ANON, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE),
                 label="a record in review"),
        ],
        "POST": _case(row(ANON, OK, OK, OK, OK, OK, OK, OK, OK, OK),
                      kwargs={"pk": Ref("published")}, data={"body": "Did you test it in the rain?"}),
    }),
    # Anyone signed in reports someone else's Comment; its writer may not (IR-691).
    "record-comment-reports": Entry({
        "POST": _case(row(ANON, OK, DENY, OK, OK, OK, OK, OK, OK, OK),
                      kwargs={"pk": Ref("published"), "comment_id": Ref("public_comment")},
                      data={"reason": "spam"}),
    }),
    "record-comment": Entry({
        "PATCH": _case(row(ANON, DENY, OK, DENY, DENY, DENY, DENY, DENY, DENY, DENY),
                       kwargs={"pk": Ref("published"), "comment_id": Ref("public_comment")},
                       data={"body": "Thanks for reading!"}),
        "DELETE": _case(row(ANON, DENY, OK, DENY, DENY, DENY, DENY, DENY, DENY, DENY),
                        kwargs={"pk": Ref("published"), "comment_id": Ref("public_comment")}),
    }),
    # Exempt readers and grant holders (ADR-048). `other` holds a grant on
    # `published`; the role-less superuser holds none and is exempt from nothing.
    "record-download": Entry({
        "GET": [
            Case(Call(kwargs={"pk": Ref("published")}), row(ANON, OK, OK, OK, OK, OK, OK, OK, DENY, DENY),
                 label="a published record"),
            Case(Call(kwargs=RECORD), READS_RECORD, label="a record in review"),
        ],
    }),

    # -- delete requests: raised by DELETE /records/<id>/, decided by RDCO ---
    "delete-requests": Entry({"GET": _case(RDCO_ONLY)}),
    # IR-1138: the count beside each tab.
    "delete-requests-counts": Entry({"GET": _case(RDCO_ONLY)}),
    "delete-request-detail": Entry({"GET": _case(RDCO_ONLY, kwargs={"pk": Ref("delete_request")})}),
    "delete-request-approve": Entry({
        "POST": _case(RDCO_ONLY, kwargs={"pk": Ref("delete_request")}, data={}),
    }),
    "delete-request-decline": Entry({
        "POST": _case(RDCO_ONLY, kwargs={"pk": Ref("delete_request")}, data={}),
    }),

    # -- reference data and the dashboard ---------------------------------
    "classifications": Entry({"GET": _case(SIGNED_IN)}),
    "psced": Entry({"GET": _case(SIGNED_IN)}),
    "record-types": Entry({"GET": _case(SIGNED_IN)}),
    "dashboard-stats": Entry({"GET": _case(SIGNED_IN)}),
    # IR-1138: the sidebar's counts for RDCO's three queues.
    # RDCO's queues, plus the Reported comments queue both roles share (IR-691).
    "dashboard-queue-counts": Entry({"GET": _case(ACCOUNT_ADMINS)}),
    # -- Comment reports and moderation (IR-691, decision 2026-11-15) ------
    "comment-moderation": Entry({"GET": _case(ACCOUNT_ADMINS)}),
    "comment-moderation-remove": Entry({
        "POST": _case(ACCOUNT_ADMINS, kwargs={"comment_id": Ref("public_comment")},
                      data={"reason": "Off-topic advertising."}),
    }),
    "comment-moderation-dismiss": Entry({
        "POST": _case(ACCOUNT_ADMINS, kwargs={"comment_id": Ref("reported_comment")}),
    }),
}


ON_RECORD = {"record": Ref("record")}
SLOT_UPLOAD = {"record": Ref("record"), "slot": Ref("slot"), "file": Upload("new.pdf")}
UPLOAD = {"pk": Ref("upload")}
RECORD_FILE = {"pk": Ref("record_file")}

RECORD_TYPE = {"pk": Ref("record_type")}
SLOT = {"pk": Ref("slot")}
ADVISER_TEMPLATE = {"pk": Ref("adviser_template")}
#: The Adviser alone (`IsAdviser`, before any lookup): My Templates is the
#: Adviser's own (ADR-063 decision 8, IR-975). RDCO is refused like anyone else.
ADVISER_ONLY = row(ANON, DENY, DENY, OK, DENY, DENY, DENY, DENY, DENY, DENY)

DOCUMENTS_APP: dict[str, Entry | Shadowed] = {
    "upload-slots": Entry({"GET": _case(SIGNED_IN)}),
    # -- Guidelines: what each record type needs, read by anyone signed in (decision 7, IR-974) --
    "guidelines": Entry({"GET": _case(SIGNED_IN)}),

    # -- Templates, downloaded by anyone signed in (ADR-063 decisions 7-8) --
    "upload-slot-template": Entry({"GET": _case(SIGNED_IN, kwargs=SLOT)}),
    "record-type-manuscript-template": Entry({"GET": _case(SIGNED_IN, kwargs=RECORD_TYPE)}),

    # -- RDCO's Setup (ADR-063 decision 9, IR-971): a role gate before lookup --
    # RDCO adds a record type of its own (IR-1380).
    # RDCO's Areas (IR-1397): RDCO alone lists, adds, renames and retires them.
    "setup-areas": Entry({
        "GET": _case(RDCO_ONLY),
        "POST": _case(RDCO_ONLY, data={"name": "Access Matrix Area"}),
    }),
    "setup-area": Entry({
        "PATCH": _case(RDCO_ONLY, kwargs={"pk": Ref("area")}, data={"name": "Matrix Area Renamed"}),
    }),
    "setup-record-types": Entry({
        "GET": _case(RDCO_ONLY),
        "POST": _case(RDCO_ONLY, data={"name": "Access Matrix Type"}),
    }),
    "setup-record-type": Entry({
        "PATCH": _case(RDCO_ONLY, kwargs=RECORD_TYPE, data={"description": "Needs a Proposal first."}),
    }),
    "setup-manuscript-template": Entry({
        "PUT": _case(RDCO_ONLY, kwargs=RECORD_TYPE, data={"file": Upload("format.pdf")},
                     format="multipart"),
        "DELETE": _case(RDCO_ONLY, kwargs=RECORD_TYPE),
    }),
    "setup-requirements": Entry({
        "POST": _case(RDCO_ONLY, kwargs=RECORD_TYPE,
                      data={"name": "Adviser's Endorsement", "is_required": False}),
    }),
    "setup-requirement-order": Entry({
        "PUT": _case(RDCO_ONLY, kwargs=RECORD_TYPE, data={"order": Ref("record_type", "requirement_order")}),
    }),
    "setup-requirement": Entry({
        "PATCH": _case(RDCO_ONLY, kwargs=SLOT, data={"is_required": True}),
        "DELETE": _case(RDCO_ONLY, kwargs=SLOT),
    }),
    "setup-requirement-template": Entry({
        "PUT": _case(RDCO_ONLY, kwargs=SLOT, data={"file": Upload("form.pdf")}, format="multipart"),
        "DELETE": _case(RDCO_ONLY, kwargs=SLOT),
    }),

    # -- My Templates (ADR-063 decision 8, IR-975): the Adviser's own --
    "my-templates": Entry({
        "GET": _case(ADVISER_ONLY),
        "POST": _case(ADVISER_ONLY, data={"title": "Chapter 1 format", "file": Upload("format.pdf")},
                      format="multipart"),
    }),
    "my-template-order": Entry({
        "PUT": _case(ADVISER_ONLY, data={"order": Ref("adviser_template", "order")}),
    }),
    "my-template": Entry({
        "PATCH": _case(ADVISER_ONLY, kwargs=ADVISER_TEMPLATE, data={"title": "Renamed"}),
        "DELETE": _case(ADVISER_ONLY, kwargs=ADVISER_TEMPLATE),
    }),
    "my-template-file": Entry({"GET": _case(ADVISER_ONLY, kwargs=ADVISER_TEMPLATE)}),
    # ...shown to, and downloaded by, anyone signed in
    "adviser-templates": Entry({"GET": _case(SIGNED_IN)}),
    "adviser-template-file": Entry({"GET": _case(SIGNED_IN, kwargs=ADVISER_TEMPLATE)}),

    # -- a record's documents, named by the caller (the recorded exception) --
    "document-submit": Entry(
        {"POST": _case(DOCUMENTS, data=SLOT_UPLOAD, format="multipart")},
        waiver=DOCUMENTS_EXCEPTION,
    ),
    "record-upload-create-legacy": Entry(
        {"POST": _case(DOCUMENTS, data=SLOT_UPLOAD, format="multipart")},
        waiver=DOCUMENTS_EXCEPTION,
    ),
    "record-slot-list": Entry({"GET": _case(READS_DOCUMENTS, kwargs={"pk": Ref("record")})},
                              waiver=DOCUMENTS_EXCEPTION),
    "record-uploads": Entry({"GET": _case(READS_DOCUMENTS, query=ON_RECORD)}, waiver=DOCUMENTS_EXCEPTION),
    "record-files": Entry({"GET": _case(READS_DOCUMENTS, query=ON_RECORD)}, waiver=DOCUMENTS_EXCEPTION),
    "record-files-download-all": Entry({"GET": _case(READS_DOCUMENTS, query=ON_RECORD)},
                                       waiver=DOCUMENTS_EXCEPTION),

    # -- one upload or file, named by its own id: the 404 convention ------
    "record-upload-download": Entry({
        "GET": _case(
            row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE),
            kwargs=UPLOAD,
        ),
    }),
    # Who may open a version may mark it seen, for themselves (IR-1338).
    "record-upload-seen": Entry({
        "POST": _case(
            row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE),
            kwargs=UPLOAD,
        ),
    }),
    "record-upload-delete": Entry({
        "DELETE": _case(
            row(ANON, HIDE, OK, DENY, OK, OK, OK, OK, HIDE, HIDE),
            kwargs=UPLOAD,
        ),
    }),
    "record-file-download": Entry({
        "GET": _case(
            row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE),
            kwargs=RECORD_FILE,
        ),
    }),
    # The office that filed it, while it takes part (IR-476), from a seat on
    # it (IR-1226): ITSO's seated reviewer, not its unseated pool or coordinator.
    "record-file-delete": Entry({
        "DELETE": _case(row(ANON, HIDE, DENY, DENY, OK, DENY, DENY, DENY, HIDE, HIDE), kwargs=RECORD_FILE),
    }),

    # -- office acts on documents ----------------------------------------
    # An office taking part files its own supplementary file (IR-474), from a
    # seat on its assignment (IR-1226): RDCO's assignment is active by ADR-047,
    # but `rdco` is seated nowhere, so it is refused like ITSO's unseated pool.
    "record-file-upload": Entry(
        {"POST": _case(
            row(ANON, DENY, DENY, DENY, OK, DENY, DENY, DENY, DENY, DENY),
            data={"record": Ref("record"), "file": Upload("note.pdf")}, format="multipart",
        )},
        waiver=DOCUMENTS_EXCEPTION,
    ),

    # -- deciding a document request (ADR-022 Â§Amendment 4) -------------
    # 404 off a visible Record; 403 to a visible reader who is not the
    # requesting party; the party, not the person, but from a seat on it
    # (IR-1226, ADR-022 Amendment 7): ITSO's seated reviewer, not its pool.
    "document-request-detail": Entry({
        "PATCH": _case(
            row(ANON, HIDE, DENY, DENY, OK, DENY, DENY, DENY, HIDE, HIDE),
            kwargs={"pk": Ref("document_request")}, data={"action": "withdraw"},
        ),
    }),
    # The requester's own Template on one requested document (IR-1381): read
    # by whoever may read the request, exactly as the list above; everyone
    # else gets the 404 of a missing item, never a 403 that confirms it.
    "document-request-item-template": Entry({
        "GET": _case(
            row(ANON, HIDE, OK, OK, OK, OK, OK, OK, HIDE, HIDE),
            kwargs={"pk": Ref("document_request_item")},
        ),
    }),
}

REVIEW_DEADLINES: dict[str, Entry | Shadowed] = {
    # ADR-043 Â§6: only this office's coordinator, with the same hidden-id
    # convention as seats. The document request supplies its assignment id.
    "assignment-extend": Entry({
        "POST": _case(
            row(ANON, HIDE, DENY, DENY, DENY, DENY, OK, DENY, HIDE, HIDE),
            kwargs={"pk": Ref("document_request", "assignment_id")},
            data={"due_at": "2099-12-31T23:59:00+08:00", "reason": "Committee unavailable"},
        ),
    }),
    # IR-623: the coordinator console names no object, so nothing is hidden:
    # every signed-in caller but ITSO's coordinator is refused outright.
    "reviews-office": Entry({
        "GET": _case(
            row(ANON, DENY, DENY, DENY, DENY, DENY, OK, DENY, DENY, DENY),
            query={"office": "itso"},
        ),
    }),
}

# IR-616: every remaining app is declared; there is no pending exemption.
PUBLIC = row(OK, OK, OK, OK, OK, OK, OK, OK, OK, OK)
PRIVATE = row(ANON, HIDE, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE)
COORDINATOR = row(ANON, HIDE, DENY, DENY, DENY, DENY, OK, DENY, HIDE, HIDE)
REVIEWER = row(ANON, DENY, DENY, OK, OK, OK, OK, OK, DENY, DENY)
POSTER = row(ANON, DENY, DENY, OK, DENY, DENY, DENY, OK, DENY, DENY)

ACCOUNTS = {
    "auth-register": Entry({"POST": _case(PUBLIC, data={})}),
    # IR-1406: registration policy is public so the signup form can validate
    # configured institutional email domains before submission.
    "auth-registration-policy": Entry({"GET": _case(PUBLIC)}),
    # Missing credentials are rejected for every caller, including signed-in users.
    "auth-login": Entry({"POST": _case(row(*([ANON]*10)), data={})}),
    # ADR-072: logout and refresh are first-party only (X-IRIS-Auth); the
    # header is sent so the cell measures who may call them, not the header.
    "auth-logout": Entry({"POST": _case(SIGNED_IN, data={}, headers={"HTTP_X_IRIS_AUTH": "1"})}),
    # ADR-054 (IR-789): the notice is public (registration shows it) and answering
    # is every signed-in account's own act, office staff and System Admin included.
    # An empty body is refused as invalid, which is not an access denial.
    "notice-current": Entry({"GET": _case(PUBLIC)}),
    "notice-answer": Entry({"POST": _case(SIGNED_IN, data={})}),
    # IR-799, IR-972 (ADR-051 decisions 16-17, ADR-063 decision 9): only RDCO
    # reads every version, publishes, and sees the impact count it publishes
    # against; the System Admin reads publications in the Audit Log. An empty
    # body is invalid, not denied.
    "notice-versions": Entry({
        "GET": _case(RDCO_ONLY),
        "POST": _case(RDCO_ONLY, data={}),
    }),
    "notice-impact": Entry({"GET": _case(RDCO_ONLY)}),
    # IR-1138: RDCO's saved draft. A PUT body is checked after the role gate.
    "notice-draft": Entry({
        "GET": _case(RDCO_ONLY),
        "PUT": _case(RDCO_ONLY, data={}),
        "DELETE": _case(RDCO_ONLY),
    }),
    # ADR-072: the token is read from the cookie, never the body; with no cookie
    # every caller is answered 401 no_session, signed in or not.
    "token-refresh": Entry({"POST": _case(row(*([ANON]*10)), data={}, headers={"HTTP_X_IRIS_AUTH": "1"})}),
    "auth-activate": Entry({"GET": _case(PUBLIC, kwargs={"uidb64": "invalid", "token": "invalid"})}),
    "auth-activate-confirm": Entry({"POST": _case(PUBLIC, data={"uid": "invalid", "token": "invalid"})}),
    "password-change": Entry({"POST": _case(SIGNED_IN, data={})}),
    # ADR-045: both recovery endpoints are anonymous and ignore incidental
    # credentials. Confirmation checks the link, not the caller's role.
    "password-reset-request": Entry({"POST": _case(PUBLIC, data={"email": "unknown@cit.edu"})}),
    "password-reset-confirm": Entry({"POST": _case(PUBLIC, data={
        "token": "x" * 43, "new_password": "Recovery-test-42", "confirm_password": "Recovery-test-42",
    })}),
    # IR-643: verification follows the same contract. Neither signs anyone in.
    "verification-resend": Entry({"POST": _case(PUBLIC, data={"email": "unknown@cit.edu"})}),
    "verification-confirm": Entry({"POST": _case(PUBLIC, data={"token": "x" * 43})}),
    "user-list": Entry({"GET": _case(ACCOUNT_ADMINS)}),
    "user-advisers": Entry({"GET": _case(SIGNED_IN)}),
    # IR-785: a person asks about, makes or cancels their own deletion request;
    # nothing is looked up by id, so every signed-in caller acts on their own.
    "user-me-deletion-request": Entry({"GET": _case(SIGNED_IN), "POST": _case(SIGNED_IN, data={}),
                                       "DELETE": _case(SIGNED_IN)}),
    # ADR-051 §8: the System Admin alone decides; RDCO has no access.
    "account-deletion-request-list": Entry({"GET": _case(SYSTEM_ADMIN_ONLY)}),
    "account-deletion-request-confirm": Entry({"POST": _case(
        SYSTEM_ADMIN_ONLY, kwargs={"pk": Ref("deletion_request")}, data={})}),
    "account-deletion-request-reject": Entry({"POST": _case(
        SYSTEM_ADMIN_ONLY, kwargs={"pk": Ref("deletion_request")}, data={"reason": "Matrix check."})}),
    "user-me": Entry({m: _case(SIGNED_IN, **({} if m == "GET" else {"data": {"first_name": "Updated"}}))
                      for m in ("GET", "PUT", "PATCH")}),
    # IR-786: the caller's own data, whoever they are. No id to name, so there is
    # no other person's copy for any role to reach.
    "user-me-data": Entry({"GET": _case(SIGNED_IN)}),
    # IR-791: change one's own AI answer (ADR-054 decisions 11-13). No id to
    # name, so nobody reaches another account's answer. An empty body is refused
    # as invalid, which is not an access denial.
    "user-me-ai-answer": Entry({"POST": _case(SIGNED_IN, data={})}),
    # IR-1342: the signed-in person has been shown one student tour. No id to
    # name: it marks `request.user` and nobody else. Every role may mark one;
    # only a Student is ever shown a tour, which the client decides.
    "user-me-tour-seen": Entry({"POST": _case(SIGNED_IN, kwargs={"key": "discover"})}),
    # IR-1349: the signed-in person's "Don't show tours again". No id to name:
    # it writes `request.user.tours_off` and nothing else, for every role.
    "user-me-tours-off": Entry({"PUT": _case(SIGNED_IN, data={"off": True})}),
    # IR-695: a person's optional profile. Both writes act on `request.user` and
    # name nobody else; the photo is read by any signed-in user, through Django
    # only (MEDIA_URL is not routed). `photo_user` is an account that has one --
    # a person with none answers 404 to everyone, which is not an access outcome.
    "user-me-photo": Entry({
        "PUT": _case(SIGNED_IN, data={}, format="multipart"),
        "DELETE": _case(SIGNED_IN),
    }),
    "user-photo": Entry({"GET": _case(SIGNED_IN, kwargs={"pk": Ref("photo_user")})}),
    "user-interest-suggestions": Entry({"GET": _case(SIGNED_IN, query={"q": "mach"})}),
    # IR-697: Discover people search has the same signed-in audience as profiles.
    "user-search": Entry({"GET": _case(SIGNED_IN, query={"q": "research"})}),
    # IR-696: a person's public profile and its three lists, for any signed-in
    # user. The subject is the one who is read, not an actor: an account the
    # server hides answers the same 404 as a missing id, which is not an access
    # outcome here, so `photo_user` (an active Student) is the target.
    "user-profile": Entry({"GET": _case(SIGNED_IN, kwargs={"pk": Ref("photo_user")})}),
    "user-profile-research": Entry({"GET": _case(SIGNED_IN, kwargs={"pk": Ref("photo_user")})}),
    "user-profile-advised": Entry({"GET": _case(SIGNED_IN, kwargs={"pk": Ref("photo_user")})}),
    "user-profile-collaborators": Entry({"GET": _case(SIGNED_IN, kwargs={"pk": Ref("photo_user")})}),
    "user-detail": Entry({m: _case(ACCOUNT_ADMINS, kwargs={"pk": Ref("target_user")},
                                 **({} if m == "GET" else {"data": {"first_name": "Updated"}}))
                          for m in ("GET", "PUT", "PATCH")}),
    "user-change-role": Entry({"PATCH": _case(ACCOUNT_ADMINS, kwargs={"pk": Ref("target_user")}, data={"role_name": "Adviser"})}),
    "user-coordinator": Entry({"PATCH": _case(SYSTEM_ADMIN_ONLY, kwargs={"pk": Ref("target_user")}, data={"is_office_coordinator": True})}),
    "user-lock": Entry({"PATCH": _case(RDCO_ONLY, kwargs={"pk": Ref("target_user")}, data={})}),
    "user-locked": Entry({"GET": _case(RDCO_ONLY)}),
    "user-unlock": Entry({"POST": _case(RDCO_ONLY, kwargs={"pk": Ref("target_user")}, data={})}),
    "role-request-list": Entry({"GET": _case(RDCO_ONLY)}),
    "role-request-detail": Entry({"PATCH": _case(RDCO_ONLY, kwargs={"pk": Ref("role_request")}, data={"action": "approve"})}),
    "user-sessions": Entry({"GET": _case(RDCO_ONLY)}),
    "user-session-revoke": Entry({"DELETE": _case(RDCO_ONLY, kwargs={"jti": Ref("session_token", "jti")})}),
    "college-list": Entry({"GET": _case(PUBLIC)}),
    "department-list": Entry({"GET": _case(PUBLIC)}),
    "course-list": Entry({"GET": _case(PUBLIC)}),
    "system-setting": Entry({"GET": _case(SYSTEM_ADMIN_ONLY, kwargs={"key": "matrix-setting"}),
                             "PATCH": _case(SYSTEM_ADMIN_ONLY, kwargs={"key": "matrix-setting"}, data={"value": "updated"})}),
    # IR-795: a real retention key, since any other key is a 404 for everyone.
    "retention-preview": Entry({"GET": _case(SYSTEM_ADMIN_ONLY, kwargs={"key": "retention.download_notes_days"},
                                            query={"days": "30"})}),
}

ASSIGNMENT = {"pk": Ref("assignment")}
SEAT = {"pk": Ref("seat")}
REVIEWS = {
    **REVIEW_DEADLINES,
    "reviews-mine": Entry({"GET": _case(SIGNED_IN)}),
    # IR-877, ADR-032 §7 Conveniences: a saved reply is the caller's own, so
    # listing and saving are anyone's, and another person's reply is the same
    # 404 as a missing one.
    "saved-replies": Entry({
        "GET": _case(SIGNED_IN),
        "POST": _case(SIGNED_IN, data={"title": "Matrix reply", "body": "Please clarify."}),
    }),
    "saved-reply": Entry({
        "PATCH": _case(OWNS_SAVED_REPLY, kwargs={"reply_id": Ref("saved_reply")}, data={"body": "Edited."}),
        "DELETE": _case(OWNS_SAVED_REPLY, kwargs={"reply_id": Ref("saved_reply")}),
    }),
    "reviews-submit": Entry({"POST": _case(REVIEWER, data={})}),
    "reviews-resubmit": Entry({"POST": _case(SIGNED_IN, data={})}),
    # IR-1216: Workflow analytics moved to RDCO's section, for RDCO alone.
    "reviews-analytics": Entry({"GET": _case(RDCO_ONLY)}),
    "assignment-claim": Entry({"POST": _case(row(ANON, HIDE, DENY, DENY, OK, OK, OK, DENY, HIDE, HIDE), kwargs=ASSIGNMENT, data={})}),
    "assignment-assign": Entry({m: _case(COORDINATOR, kwargs=ASSIGNMENT,
                                       **({} if m == "GET" else {"data": {"reviewer": Ref("reviewer_target")}}))
                               for m in ("GET", "POST")}),
    "assignment-add-reviewer": Entry({m: _case(SEAT_ACTS, kwargs=ASSIGNMENT,
                                             **({} if m == "GET" else {"data": {"reviewer": Ref("reviewer_target")}}))
                                     for m in ("GET", "POST")}),
    "seat-open": Entry({"POST": _case(SEAT_ACTS, kwargs=SEAT, data={})}),
    "seat-reassign": Entry({"POST": _case(COORDINATOR, kwargs=SEAT, data={"reviewer": Ref("reviewer_target")})}),
    "seat-withdraw": Entry({"POST": _case(COORDINATOR, kwargs=SEAT, data={})}),
}

AI = {
    # Django stopped answering in IR-957: these answer 410 to every signed-in reader.
    "ai-ask": Entry({"POST": _case(SIGNED_IN, data={"question": "What is this research?"})}),
    "ai-ask-stream": Entry({"POST": _case(SIGNED_IN, data={"question": "What is this research?"})}),
    "ai-search": Entry({"POST": _case(SIGNED_IN, data={"query": "research"})}),
    "ai-status": Entry({"GET": _case(SIGNED_IN)}),
    "ai-paper-brief": Entry({"POST": _case(READS_RECORD, kwargs=RECORD, data={})}),
    "ai-record-overview": Entry({"GET": _case(READS_RECORD, kwargs=RECORD)}),
    "ai-conversations": Entry({"GET": _case(SIGNED_IN)}),
    "ai-conversation-detail": Entry({m: _case(PRIVATE, kwargs={"pk": Ref("conversation")},
                                            **({} if m in ("GET", "DELETE") else {"data": {"title": "Renamed"}}))
                                    for m in ("GET", "PUT", "PATCH", "DELETE")}),
    "ai-ask-run-stream": Entry({"GET": _case(PRIVATE, kwargs={"pk": Ref("ask_run")})}),
    "ai-ask-run-cancel": Entry({"POST": _case(PRIVATE, kwargs={"pk": Ref("ask_run")}, data={})}),
    "ai-ask-run-retry": Entry({"POST": _case(SIGNED_IN, kwargs={"pk": Ref("ask_run")}, data={})}),
    "ai-ask-run-grant": Entry({"POST": _case(PRIVATE, kwargs={"pk": Ref("ask_run")}, data={})}),
    "ai-ask-run-grant-renew": Entry({"POST": _case(PRIVATE, kwargs={"pk": Ref("ask_run")}, data={})}),
    "ai-runtime-grant": Entry({"POST": _case(SIGNED_IN, data={})}),
    # Invalid scope tests the authentication gate without requiring deployment grant keys.
    # Configured issuance and actual Record visibility are covered by test_runtime_reader_edge.
    "ai-runtime-edge-grant": Entry({"GET": _case(
        SIGNED_IN, headers={"HTTP_X_IRIS_RECORD": "invalid"},
    )}),
    # The AI runtime's own routes (IR-1440): no signed-in account holds the service
    # secret, so all read as missing. Per role with it: `test_runtime_figures.py`.
    "ai-runtime-figures": Entry({"GET": _case(RUNTIME_ONLY, kwargs=RECORD)}),
    "ai-runtime-figure": Entry({"GET": _case(
        RUNTIME_ONLY, kwargs={"pk": Ref("record"), "figure_id": Ref("figure")},
    )}),
    # A reader's own image for a question (IR-1444, ADR-080): `attachment` is the owner's.
    "ai-attachments": Entry({"POST": _case(SIGNED_IN, data={}, format="multipart")}),
    "ai-attachment": Entry({m: _case(PRIVATE, kwargs={"pk": Ref("attachment")}) for m in ("GET", "DELETE")}),
    # UniLink (IR-1454, ADR-082 §5): what a person sends is theirs alone, so office
    # staff and the System Admin get a missing one's 404. Fired with the switch on;
    # off, every route is a 404 (`test_unilink_switch.py`).
    "ai-unilink-submissions": Entry({
        "GET": _case(SIGNED_IN),
        "POST": [
            _case(SIGNED_IN, data={"text": "We study floods. We need river levels."}),
            # `record` is the owner's Thesis: a 400 for them. Its Adviser and the
            # offices can open it, and still can't start from it.
            _case(PRIVATE, data={"proposal": Ref("record")}, objects=("record",)),
        ],
    }),
    "ai-unilink-submission": Entry({
        m: _case(PRIVATE, kwargs={"pk": Ref("unilink_submission")}) for m in ("GET", "DELETE")}),
    "ai-reader-path": Entry({"GET": _case(SIGNED_IN)}),
    "ai-embed-record": Entry({"POST": _case(OFFICE_ONLY, kwargs=RECORD, data={})}),
    "ai-embed-all": Entry({"POST": _case(OFFICE_ONLY, data={})}),
    "ai-embed-jobs": Entry({"GET": _case(OFFICE_ONLY)}),
}

NOTIFICATIONS = {
    "notification-list": Entry({"GET": _case(SIGNED_IN)}),
    "notification-read": Entry({"PATCH": [
        _case(PRIVATE, kwargs={"pk": Ref("notification")}, data={}),
        _case(row(ANON, OK, OK, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE), kwargs={"pk": Ref("student_broadcast")}, data={}),
        _case(row(ANON, HIDE, HIDE, HIDE, OK, OK, OK, HIDE, HIDE, HIDE), kwargs={"pk": Ref("office_broadcast")}, data={}),
    ]}),
    "notification-mark-all-read": Entry({"POST": _case(SIGNED_IN, data={})}),
}
OPPORTUNITIES = {
    "opportunity-list": Entry({"GET": _case(SIGNED_IN), "POST": _case(POSTER, data={"title": "Call"})}),
    # IR-121: an Adviser edits only their own call; RDCO moderates either.
    "opportunity-detail": Entry({m: [
        _case(SIGNED_IN if m == "GET" else RDCO_ONLY, kwargs={"pk": Ref("opportunity")},
              **({"data": {"title": "Updated"}} if m in ("PUT", "PATCH") else {})),
        _case(SIGNED_IN if m == "GET" else POSTER, kwargs={"pk": Ref("adviser_opportunity")},
              **({"data": {"title": "Updated"}} if m in ("PUT", "PATCH") else {})),
        # IR-762: reading a waiting Call is its Adviser's and RDCO's alone. A
        # write is refused on role before lookup (403), the same as for a
        # missing Call, so it reveals nothing.
        _case(row(ANON, HIDE, HIDE, OK, HIDE, HIDE, HIDE, OK, HIDE, HIDE) if m == "GET" else POSTER,
              kwargs={"pk": Ref("pending_opportunity")},
              **({"data": {"title": "Updated"}} if m in ("PUT", "PATCH") else {})),
    ] for m in ("GET", "PUT", "PATCH", "DELETE")}),
    "opportunity-calendar": Entry({"GET": [
        _case(SIGNED_IN, kwargs={"pk": Ref("opportunity")}),
        # IR-762: the calendar serves confirmed Calls only, even to their Adviser.
        _case(row(ANON, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE), kwargs={"pk": Ref("pending_opportunity")}),
    ]}),
    # IR-762, ADR-050 decision 8: a waiting Call is its Adviser's and RDCO's
    # alone; anyone else is answered as if it did not exist.
    "opportunity-requests": Entry({"GET": _case(RDCO_ONLY)}),
    "opportunity-mine": Entry({"GET": _case(POSTER)}),
    "opportunity-confirm": Entry({"POST": _case(RDCO_ONLY, kwargs={"pk": Ref("pending_opportunity")}, data={})}),
    "opportunity-reject": Entry({"POST": _case(
        RDCO_ONLY, kwargs={"pk": Ref("pending_opportunity")}, data={"reason": "Broken link"},
    )}),
    "opportunity-remove": Entry({"POST": _case(
        RDCO_ONLY, kwargs={"pk": Ref("pending_opportunity")}, data={"reason": "Cancelled"},
    )}),
    # IR-649, ADR-050 decision 13: the owner is the caller, so the list is
    # anyone's own. Only a confirmed Call can be saved: a waiting one is the
    # same 404 as a missing one, even to its Adviser and RDCO (owner,
    # 2026-11-16). Unsaving deletes only one's own row and answers 204 alike.
    "opportunity-saved": Entry({"GET": _case(SIGNED_IN)}),
    "opportunity-save": Entry({
        "PUT": [
            _case(SIGNED_IN, kwargs={"pk": Ref("opportunity")}, data={}),
            _case(row(ANON, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE),
                  kwargs={"pk": Ref("pending_opportunity")}, data={}),
        ],
        "DELETE": [
            _case(SIGNED_IN, kwargs={"pk": Ref("opportunity")}),
            _case(SIGNED_IN, kwargs={"pk": Ref("pending_opportunity")}),
        ],
    }),
    "api-root": Shadowed(by="opportunity-list", why="The empty-prefix list matches before the router root."),
}
LIBRARY = {
    # IR-566, ADR-044 §3-§5: the owner is the caller, so the list is anyone's
    # own. Saving rechecks `visible_to()`, so an unreadable Record is the same
    # 404 as a missing one; unsaving deletes only one's own row and answers 204
    # for hidden or missing ids alike.
    "library-saves": Entry({"GET": _case(SIGNED_IN)}),
    "library-save": Entry({
        "PUT": _case(READS_RECORD, kwargs={"record_id": Ref("record")}, data={}),
        "DELETE": _case(SIGNED_IN, kwargs={"record_id": Ref("record")}),
    }),
    # IR-580, ADR-064 §2-§3: a note is the caller's own, so it never differs by
    # role. What the matrix pins is the Record gate: every call, DELETE
    # included, is a 404 for a caller who cannot read the Record, and since
    # IR-1326 for everyone on a Record that isn't published, as `record` isn't.
    "library-note": Entry({
        "GET": _case(UNPUBLISHED_ANNOTATION, kwargs={"record_id": Ref("record")}),
        "PUT": _case(UNPUBLISHED_ANNOTATION, kwargs={"record_id": Ref("record")}, data={"body": "A note", "base_revision": 0}),
        "DELETE": _case(UNPUBLISHED_ANNOTATION, kwargs={"record_id": Ref("record")}),
    }),
    # IR-583, ADR-065: a highlight is the caller's own, so the account list is
    # anyone's own and removing one answers 204 to everybody (it discloses
    # nothing). Reading or saving on a Record is gated by the Record: a caller
    # who cannot read it gets the 404 of a missing one, and since IR-1326 so does
    # everyone on a Record that isn't published, as `record` isn't.
    "library-highlights": Entry({"GET": _case(SIGNED_IN)}),
    "library-record-highlights": Entry({
        "GET": _case(UNPUBLISHED_ANNOTATION, kwargs={"record_id": Ref("record")}),
        "POST": _case(UNPUBLISHED_ANNOTATION, kwargs={"record_id": Ref("record")}, data={
            "manuscript_revision": "00000000-0000-4000-8000-000000000000",
            "page": 1, "quote": "A passage", "regions": [],
        }),
    }),
    "library-highlight": Entry({
        "DELETE": _case(SIGNED_IN, kwargs={"record_id": Ref("record"), "highlight_id": 999_999}),
    }),
    # IR-577: a saved feed is the caller's own, so listing and saving are
    # anyone's, and another account's feed is the same 404 as a missing one.
    "library-feeds": Entry({
        "GET": _case(SIGNED_IN),
        "POST": _case(SIGNED_IN, data={"name": "Matrix feed", "query": {"q": "flood"}}),
    }),
    "library-feed": Entry({
        "PATCH": _case(OWNS_FEED, kwargs={"feed_id": Ref("feed")}, data={"name": "Renamed feed"}),
        "DELETE": _case(OWNS_FEED, kwargs={"feed_id": Ref("feed")}),
    }),
    # IR-572, ADR-070 §4: a folder is the caller's own, so listing and creating
    # are anyone's, and another account's folder is the same 404 as a missing
    # one on a rename or a filing. Filing also rechecks `visible_to()` on the
    # Record. Deleting a folder or a filing removes only the caller's own rows,
    # so it answers 204 to everybody: it is idempotent and discloses nothing.
    "library-folders": Entry({
        "GET": _case(SIGNED_IN),
        "POST": _case(SIGNED_IN, data={"name": "Matrix folder"}),
    }),
    "library-folder": Entry({
        "PATCH": _case(OWNS_FOLDER, kwargs={"folder_id": Ref("folder")}, data={"name": "Renamed folder"}),
        "DELETE": _case(SIGNED_IN, kwargs={"folder_id": Ref("folder")}),
    }),
    "library-folder-record": Entry({
        "PUT": _case(OWNS_FOLDER, kwargs={"folder_id": Ref("folder"), "record_id": Ref("record")}),
        "DELETE": _case(SIGNED_IN, kwargs={"folder_id": Ref("folder"), "record_id": Ref("record")}),
    }),
    # IR-756: reading history and the setting that pauses it are the caller's
    # own, so listing, clearing and changing the setting are anyone's. Recording
    # a visit is gated by the Record: a caller who cannot read it gets the 404 of
    # a missing one. No route reads another account's history.
    "library-history": Entry({
        "GET": _case(SIGNED_IN),
        "DELETE": _case(SIGNED_IN),
    }),
    # IR-1331: removing chosen papers touches only the caller's own rows, so it
    # is anyone's and answers 204 whatever the ids name.
    "library-history-remove": Entry({
        "POST": _case(SIGNED_IN, data={"record_ids": [Ref("record")]}),
    }),
    "library-visit": Entry({
        "PUT": _case(READS_RECORD, kwargs={"record_id": Ref("record")}, data={}),
    }),
    "library-preferences": Entry({
        "GET": _case(SIGNED_IN),
        "PATCH": _case(SIGNED_IN, data={"keep_history": True}),
    }),
    # IR-573: a reading position is the caller's own, in a Record they can
    # read; one they cannot is the 404 of a missing one on both read and write.
    "library-position": Entry({
        "GET": _case(READS_RECORD, kwargs={"record_id": Ref("record")}),
        "PUT": _case(READS_RECORD, kwargs={"record_id": Ref("record")}, data={
            "manuscript_revision": "00000000-0000-4000-8000-000000000000", "page": 1, "fraction": 0,
        }),
    }),
}
TABLE: dict[str, dict[str, Entry | Shadowed]] = {
    "records": RECORDS, "documents": DOCUMENTS_APP, "accounts": ACCOUNTS,
    "reviews": REVIEWS, "ai": AI, "notifications": NOTIFICATIONS,
    "audit": {
        "audit-list": Entry({"GET": _case(SYSTEM_ADMIN_ONLY)}),
        "audit-export": Entry({"GET": _case(SYSTEM_ADMIN_ONLY)}),
        "audit-event-types": Entry({"GET": _case(SYSTEM_ADMIN_ONLY)}),
    },
    "opportunities": OPPORTUNITIES,
    "library": LIBRARY,
    # ADR-073 (IR-1213): the live stream checks its own `Bearer` access token
    # (a plain async view, not DRF), which `force_authenticate` does not reach,
    # so every caller here is answered 401 before a stream opens. Who may open
    # one, with real tokens and sessions, is `apps/live/test_live.py`.
    "live": {
        "live-stream": Entry({"GET": _case(row(*([ANON] * 10)))}),
    },
}
DECLARED = TABLE
