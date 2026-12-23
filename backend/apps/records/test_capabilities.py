"""
IR-418: Record detail's `capabilities` against the endpoints that own them.

ADR-032 §10 and §12: the list is a rendering hint and the server stays
authoritative, so "for each role × state" it must match the action endpoints'
own refusals -- one table-driven test, so the hint cannot drift from the
authority. This is that test.

Every row is a record state and a viewer. For each row it checks:

1. the exact set of capabilities Record detail offers that viewer;
2. **offered => not refused for who you are.** Each capability's own endpoint,
   called for real, answers anything but 403 or 404. A blocked action may
   still be offered so its reason can be shown, so a 400 or 409 is allowed;
3. **not offered => the endpoint would not carry it out.** The same call
   answers anything but 2xx.

Every probe runs inside a savepoint that is rolled back, so no probe changes
the state the next one sees. `cite` and `replace_manuscript` have no endpoint
of their own (`replace_manuscript` rides on the owner's record update and is
offered exactly with `create_version`), so they are checked by set only.
`discard_revised_manuscript` is offered on top of them while an upload waits. The
three delete keys share `DELETE /records/<id>/` (IR-508), so each is probed only
in the statuses whose act it names.

**No capability is waived.** The record update and `submit/` were wider than
any offer until IR-507 narrowed them to owners, and an owner's edit to where
`edit_details` is offered; rule 3 was waived for those two until then.
"""

import shutil
import tempfile

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.records.models import ExternalPublication, Record
from apps.records.testing import released_embargo
from apps.reviews.models import RecordAssignment, ReviewerSeat
from apps.reviews.test_decisions import DecisionTestBase
from core.enums import AssignmentState, Party, RecordTypeName, ResubmissionRequestState, SeatState
from core.permissions import DELETE_CAPABILITY

# Keys ADR-032 names that no endpoint serves yet, plus `decide`, the legacy
# decision form IR-260 removed. The server must never offer one.
UNBUILT = {"comment_public", "decide"}


def _rolled_back(call):
    """`call()`'s response, with everything it wrote undone."""
    with transaction.atomic():
        response = call()
        transaction.set_rollback(True)
    return response


class CapabilitiesMatchTheEndpoints(DecisionTestBase):
    """ADR-032 §12: `capabilities` for each role × state matches the endpoints."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # An attached file is written to disk; never into the checkout's media.
        cls._media_root = tempfile.mkdtemp(prefix="iris-test-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root)
        cls._media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)
        super().tearDownClass()

    # --- the states ------------------------------------------------------------------

    def draft(self):
        # Embargoed, as every paper starts (IR-882); submitting needs no answer.
        return self.make_record()

    def with_adviser_unopened(self):
        return self.new_model()

    def with_adviser_open(self):
        return self.at_adviser()

    def itso_pool(self):
        return self.routed(Party.ITSO)

    def itso_open(self):
        record = self.routed(Party.ITSO)
        self.opened_seat(record, Party.ITSO, self.itso)
        return record

    def revision_asked_by_itso(self):
        record = self.itso_open()
        self.asked(record, self.itso)
        return record

    def revision_asked_and_revised(self):
        """
        ITSO asked, and the owner has uploaded a revised manuscript no version
        carries yet (IR-1047): the one state that offers `discard_revised_manuscript`.
        """
        record = self.revision_asked_by_itso()
        Record.objects.filter(pk=record.pk).update(abstract_file="manuscripts/revised-unsent.pdf")
        record.refresh_from_db()
        return record

    def rdco_open(self):
        return self.at_rdco()

    def published(self):
        record = self.at_adviser()
        self.publish_via_rdco(record)
        return record

    def under_embargo(self):
        """Published once released, then held again with a date (IR-812)."""
        record = self.published()
        Record.objects.filter(pk=record.pk).update(
            is_embargoed=True, embargo_released_at=None, embargo_released_by=None,
            embargo_date_set_at=timezone.now(), embargoed_until="2099-01-01",
        )
        return record

    def unlisted_embargoed(self):
        """RDCO kept it unlisted while it was embargoed (ADR-047 §10, IR-878)."""
        record = self.at_adviser()
        self.accepted_to(record, Party.RDCO)
        self.opened_seat(record, Party.RDCO, self.rdco)
        self.decided(record, self.rdco, "keep_unlisted")
        return record

    def unlisted_released(self):
        """Kept unlisted, then released by its Adviser: RDCO may publish it now."""
        record = self.unlisted_embargoed()
        released_embargo(record.pk)
        return record

    def proposal_with_adviser(self):
        return self.at_adviser(RecordTypeName.PROPOSAL)

    def accepted_proposal(self):
        record = self.at_adviser(RecordTypeName.PROPOSAL)
        self.decided(record, self.adviser, "accept")
        return record

    def continued_proposal(self):
        record = self.accepted_proposal()
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("record-continue-as", args=[record.pk]),
            {"record_type": self._thesis_type_id()}, format="json",
        )
        assert response.status_code == 201, response.data
        return record

    def _thesis_type_id(self):
        from apps.records.models import RecordType

        return RecordType.objects.get_or_create(name=RecordTypeName.THESIS_RESEARCH)[0].pk

    # --- the probes: one real call per capability -------------------------------------

    def _call(self, user, method, url, body=None, fmt="json"):
        self.client.force_authenticate(user)
        return _rolled_back(lambda: getattr(self.client, method)(url, body or {}, format=fmt))

    def _decide(self, outcome):
        def probe(record, user, detail):
            token = ((detail or {}).get("decision") or {}).get("token") or "none"
            return self._call(user, "post", reverse("record-decide", args=[record.pk]), {
                "outcome": outcome, "comment": "Reason for the decision.", "token": token,
            })
        return probe

    def _probes(self):
        def url(name, record, *extra):
            return reverse(name, args=[record.pk, *extra])

        def attach(record, user, detail):
            pdf = SimpleUploadedFile("note.pdf", b"%PDF-1.4\n%%EOF\n", content_type="application/pdf")
            return self._call(
                user, "post", reverse("record-file-upload"),
                {"record": record.pk, "file": pdf}, fmt="multipart",
            )

        def withdraw(record, user, detail):
            mine = ((detail or {}).get("revision") or {}).get("withdrawable")
            open_ids = [r.pk for r in record.resubmission_requests.filter(state=ResubmissionRequestState.OPEN)]
            request_id = mine or (open_ids[0] if open_ids else None)
            if request_id is None:
                return None
            return self._call(user, "post", url("record-withdraw-revision-request", record, request_id))

        def add_reviewer(record, user, detail):
            assignments = RecordAssignment.objects.filter(
                record=record, state=AssignmentState.ACTIVE,
            ).exclude(party=Party.ADVISER)
            responses = [
                self._call(user, "get", reverse("assignment-add-reviewer", args=[a.pk]))
                for a in assignments
            ]
            ok = [r for r in responses if r.status_code < 300]
            return (ok or responses or [None])[0]

        def delete_as(act):
            # The three delete keys share `DELETE /records/<id>/`, which does
            # the act of the record's status (IR-508). A key is probed only in
            # the statuses whose act it names; elsewhere it is not this key's
            # call, and the key that does name it is probed instead.
            def probe(record, user, detail):
                if DELETE_CAPABILITY.get(record.pipeline_status) != act:
                    return None
                return self._call(user, "delete", url("record-detail", record))
            return probe

        def open_review(record, user, detail):
            seat = ReviewerSeat.objects.filter(
                assignment__record=record, reviewer=user, state=SeatState.ASSIGNED,
            ).first()
            if seat is None:
                return None
            return self._call(user, "post", reverse("seat-open", args=[seat.pk]))

        return {
            "tag_ip": lambda r, u, d: self._call(u, "patch", url("record-tags", r), {"ip_type": "patent"}),
            "attach_file": attach,
            "send_to_rdco": lambda r, u, d: self._call(u, "post", url("record-accept-and-route", r), {
                "to": [{"party": Party.RDCO}], "reason": "Institutional review.",
            }),
            "route": lambda r, u, d: self._call(u, "post", url("record-route", r), {
                "to": [{"party": Party.KTTO}], "reason": "Commercial potential.",
            }),
            "office_review": lambda r, u, d: self._call(
                u, "post", url("record-office-review", r), {"outcome": "cleared", "comment": ""},
            ),
            "request_revision": lambda r, u, d: self._call(
                u, "post", url("record-request-revision", r), {"reason": "Please revise."},
            ),
            "withdraw_revision": withdraw,
            "request_document": lambda r, u, d: self._call(
                u, "post", url("record-document-requests", r),
                {"message": "Please attach it.", "items": [{"label": "Consent form"}]},
            ),
            "accept_publish": self._decide("publish"),
            "keep_unlisted": self._decide("keep_unlisted"),
            "reject": self._decide("reject"),
            "accept_proposal": self._decide("accept"),
            "add_reviewer": add_reviewer,
            "edit_details": lambda r, u, d: self._call(
                u, "patch", url("record-detail", r), {"title": "An edited title"},
            ),
            # With consent given, so a 400 is a refusal, not a missing tick.
            "continue_draft": lambda r, u, d: self._call(
                u, "post", url("record-submit", r), {"dpa_accepted": True},
            ),
            "create_version": lambda r, u, d: self._call(u, "post", url("record-new-version", r)),
            "discard_revised_manuscript": lambda r, u, d: self._call(
                u, "post", url("record-discard-revised-manuscript", r),
            ),
            "continue_as": lambda r, u, d: self._call(
                u, "post", url("record-continue-as", r), {"record_type": self._thesis_type_id()},
            ),
            "open_review": open_review,
            "comment_review": lambda r, u, d: self._call(
                u, "post", url("record-review-comments", r),
                {"body": "A question on section 3.", "kind": "discussion"},
            ),
            # A thread on a passage: an owner's, or an open seat's (IR-1226). A
            # 400 for a passage this test paper lacks is still an offer kept.
            "start_thread": lambda r, u, d: self._call(
                u, "post", url("record-review-comments", r),
                {"body": "Is this the response rate?", "anchor": {"version": 1, "page": 1, "quote": "respondents"}},
            ),
            # A thread on no passage: a reviewer's alone (ADR-032 §7, IR-1194).
            "open_general_thread": lambda r, u, d: self._call(
                u, "post", url("record-review-comments", r), {"body": "Section 3 needs a source."},
            ),
            # Comment only: the one verdict no other key already probes (IR-874).
            "finish_review": lambda r, u, d: self._call(
                u, "post", url("record-finish-review", r),
                {"verdict": "comment_only", "summary": "Read through section 3."},
            ),
            "set_embargo": lambda r, u, d: self._call(
                u, "post", url("record-embargo-set", r), {"embargoed_until": "2099-06-01"},
            ),
            "release_embargo": lambda r, u, d: self._call(u, "post", url("record-embargo-release", r)),
            # RDCO publishes an Unlisted paper later (ADR-047 §10, IR-878).
            "publish_unlisted": lambda r, u, d: self._call(u, "post", url("record-publish-unlisted", r)),
            "release_ip": lambda r, u, d: self._call(u, "post", url("record-ip-release", r)),
            # A paper's IP documents (IR-1356): read as its documents are; ITSO sets them.
            "read_ip_documents": lambda r, u, d: self._call(u, "get", url("record-ip-documents", r)),
            "set_ip_status": lambda r, u, d: self._call(
                u, "put", reverse("record-ip-document", args=[r.pk, 2_000_000_000]), {"state": "filed"},
            ),
            # "Also published in" (IR-1387): an owner adds an entry; RDCO decides one.
            "add_publication_entry": lambda r, u, d: self._call(
                u, "post", url("record-external-publications", r),
                {"kind": "journal", "venue": "ACM Digital Library", "year": 2026, "doi": "10.1145/1"},
            ),
            "manage_publication_entries": lambda r, u, d: self._call(
                u, "post", reverse("publication-entry-approve", args=[ExternalPublication.objects.create(
                    record=r, kind="journal", venue="Probe", year=2026, doi="10.1/probe",
                ).pk]),
            ),
            # RDCO's three acts on a paper in review (IR-797).
            "replace_adviser": lambda r, u, d: self._call(
                u, "post", url("record-replace-adviser", r), {"adviser": self.other_adviser.pk},
            ),
            "add_owner": lambda r, u, d: self._call(
                u, "post", url("record-add-owner", r), {"email": self.reader.email},
            ),
            # Naming the sole owner again: an owner is answered 400 ("already the
            # Contact person"), anyone else 403 or 404 (IR-801, IR-803).
            "change_contact_person": lambda r, u, d: self._call(
                u, "post", url("record-contact-person", r), {"owner": self.owner.pk},
            ),
            "set_visibility": lambda r, u, d: self._call(
                u, "put", url("record-visibility", r), {"proposal_visibility": "discoverable"},
            ),
            "withdraw_paper": lambda r, u, d: self._call(
                u, "post", url("record-withdraw", r), {"reason": "Withdrawn by RDCO."},
            ),
            "delete_record": delete_as("delete_record"),
            "withdraw_submission": delete_as("withdraw_submission"),
            "request_deletion": delete_as("request_deletion"),
        }

    # --- the table ---------------------------------------------------------------------

    def viewers(self):
        return {
            "owner": self.owner, "adviser": self.adviser, "itso": self.itso,
            "ierc": self.ierc, "rdco": self.rdco, "stranger": self.stranger,
        }

    # (state, viewer) -> the exact offer, or None where the record is a 404.
    # Office staff are offered `tag_ip` on every record they can see (decided
    # 2026-10-11: the offer follows `tags/`, not published records alone).
    OFFICE = {"tag_ip"}
    # The review discussion is its participants', on a submitted record
    # (ADR-032 §7, IR-419). A reviewer whose part is done still writes in
    # Conversation and replies, so the Adviser keeps that after routing, ITSO
    # after clearing and RDCO after deciding; starting a thread takes an open
    # seat (IR-1226, 2026-11-19). An owner starts threads on a passage only;
    # an open seat on no passage too (IR-1194).
    TAKES_PART = {"comment_review"}
    OPENS_THREADS = {"comment_review", "start_thread", "open_general_thread"}
    # Every paper starts embargoed (ADR-052, IR-882). Once it is submitted, the
    # Adviser and RDCO may date it, and release it while it is held (§5-6 as
    # amended). Owners and the other offices never do either.
    EMBARGO_ACTS = {"set_embargo", "release_embargo"}
    ADVISER_TAKES_PART = TAKES_PART | EMBARGO_ACTS
    # An open seat finishes a review (ADR-032 §7, IR-874): every verdict it
    # carries is its own key as well.
    SEATED = {"finish_review"}
    ADVISER_AT_ENTRY = {
        "open_review", "send_to_rdco", "reject",
        "request_document", "request_revision",
    } | OPENS_THREADS | EMBARGO_ACTS | SEATED
    ITSO_SEATED = {
        "tag_ip", "attach_file", "request_document", "open_review",
        "office_review", "add_reviewer", "route",
    } | OPENS_THREADS | SEATED
    # Any owner names the Contact person, on every paper in every state, and
    # nobody else does (ADR-051 decision 27, IR-801; offered since IR-803).
    NAMES_CONTACT = {"change_contact_person"}
    # An owner is offered the one delete its record's status names (IR-508).
    OWNER_TALK = {"comment_review", "start_thread"}
    OWNER_IN_REVIEW = {"withdraw_submission"} | OWNER_TALK | NAMES_CONTACT
    OWNER_AFTER_REVIEW = {"request_deletion"} | OWNER_TALK | NAMES_CONTACT
    # RDCO publishes only a released paper (ADR-052 §14 as amended), so while
    # these are held it keeps them unlisted or rejects them. Record detail still
    # offers *publish* to the seated RDCO, held with the embargo's reason, so the
    # footer can say why it waits (IR-1139); `decide/` refuses it.
    RDCO_UNSEATED = OFFICE | EMBARGO_ACTS
    # IR-797: RDCO may add an owner to, or withdraw, any paper in review, and
    # replace the Adviser while the Adviser's review is still open.
    RDCO_ACTS = {"add_owner", "withdraw_paper"}
    RDCO_ADVISER_OPEN = RDCO_UNSEATED | RDCO_ACTS | {"replace_adviser"}
    RDCO_SEATED = {"tag_ip", "attach_file", "request_document", "open_review",
                   "add_reviewer", "route", "request_revision",
                   "keep_unlisted", "reject", "accept_publish"} | OPENS_THREADS | EMBARGO_ACTS | SEATED | RDCO_ACTS
    # A citation is for published work (IR-1305): only a `published` paper
    # offers `cite`. A Proposal, a draft, a paper in review or kept unlisted
    # never does.
    CITE = {"cite"}
    # "Also published in" (IR-1387, ADR-076): any owner adds entries, and RDCO
    # manages them, on every paper but a Proposal. Added to each such cell below.
    OWNER_ENTRIES = {"add_publication_entry"}
    RDCO_ENTRIES = {"manage_publication_entries"}
    EXPECTED = {
        # A draft is its owner's alone (IR-1227, ADR-009 decision 6): its
        # Adviser and every office get the 404 a missing record gets.
        "draft": {
            "owner": {"continue_draft", "edit_details", "delete_record"} | NAMES_CONTACT, "adviser": None,
            "itso": None, "ierc": None, "rdco": None, "stranger": None,
        },
        "with_adviser_unopened": {
            "owner": OWNER_IN_REVIEW, "adviser": ADVISER_AT_ENTRY,
            "itso": OFFICE, "ierc": OFFICE, "rdco": RDCO_ADVISER_OPEN, "stranger": None,
        },
        "with_adviser_open": {
            "owner": OWNER_IN_REVIEW, "adviser": ADVISER_AT_ENTRY,
            "itso": OFFICE, "ierc": OFFICE, "rdco": RDCO_ADVISER_OPEN, "stranger": None,
        },
        # ITSO's pool: an unseated ITSO member reads it as any office does.
        # Filing and asking for documents take a seat since IR-1226, as
        # opening, clearing and routing already did.
        "itso_pool": {
            "owner": OWNER_IN_REVIEW, "adviser": ADVISER_TAKES_PART,
            "itso": OFFICE,
            "ierc": OFFICE, "rdco": RDCO_SEATED, "stranger": None,
        },
        "itso_open": {
            "owner": OWNER_IN_REVIEW, "adviser": ADVISER_TAKES_PART, "itso": ITSO_SEATED | {"request_revision"},
            "ierc": OFFICE, "rdco": RDCO_SEATED, "stranger": None,
        },
        # ITSO asked once, so it is offered the withdrawal, not a second ask.
        "revision_asked_by_itso": {
            "owner": OWNER_IN_REVIEW | {"create_version", "replace_manuscript", "edit_details"},
            "adviser": ADVISER_TAKES_PART, "itso": ITSO_SEATED | {"withdraw_revision"},
            "ierc": OFFICE, "rdco": RDCO_SEATED, "stranger": None,
        },
        # The owner has an upload waiting, so only they may throw it away (IR-1047).
        "revision_asked_and_revised": {
            "owner": OWNER_IN_REVIEW | {
                "create_version", "replace_manuscript", "edit_details", "discard_revised_manuscript",
            },
            "adviser": ADVISER_TAKES_PART, "itso": ITSO_SEATED | {"withdraw_revision"},
            "ierc": OFFICE, "rdco": RDCO_SEATED, "stranger": None,
        },
        # RDCO decides, and -- seated on an office party -- may add a colleague.
        "rdco_open": {
            "owner": OWNER_IN_REVIEW, "adviser": ADVISER_TAKES_PART, "itso": OFFICE | TAKES_PART,
            "ierc": OFFICE, "rdco": RDCO_SEATED, "stranger": None,
        },
        # Published once its Adviser released it, so nothing is left to release.
        # Only a published paper offers `cite`, to everyone who reads it (IR-1305).
        "published": {
            "owner": OWNER_AFTER_REVIEW | CITE,
            "adviser": TAKES_PART | {"set_embargo"} | CITE,
            "itso": OFFICE | CITE, "ierc": OFFICE | CITE,
            "rdco": OFFICE | {"comment_review", "set_embargo"} | CITE,
            "stranger": CITE,
        },
        # A stranger reading the paper learns nothing of its embargo.
        "under_embargo": {
            "owner": OWNER_AFTER_REVIEW | CITE,
            "adviser": ADVISER_TAKES_PART | CITE,
            "itso": OFFICE | CITE, "ierc": OFFICE | CITE,
            "rdco": OFFICE | {"comment_review"} | EMBARGO_ACTS | CITE, "stranger": CITE,
        },
        # Unlisted (IR-878): any RDCO member is offered the later publish, held
        # back while the embargo is Active so its reason can be shown.
        "unlisted_embargoed": {
            "owner": OWNER_AFTER_REVIEW,
            "adviser": ADVISER_TAKES_PART,
            "itso": OFFICE, "ierc": OFFICE,
            "rdco": OFFICE | {"comment_review", "publish_unlisted"} | EMBARGO_ACTS, "stranger": None,
        },
        "unlisted_released": {
            "owner": OWNER_AFTER_REVIEW,
            "adviser": TAKES_PART | {"set_embargo"},
            "itso": OFFICE, "ierc": OFFICE,
            "rdco": OFFICE | {"comment_review", "set_embargo", "publish_unlisted"}, "stranger": None,
        },
        # A Proposal's Adviser accepts it or rejects it; it is never routed.
        # Its owner may make it Discoverable while it is in review (IR-1453).
        "proposal_with_adviser": {
            "owner": OWNER_IN_REVIEW | {"set_visibility"},
            "adviser": {
                "open_review", "accept_proposal", "reject",
                "request_document", "request_revision",
            } | OPENS_THREADS | EMBARGO_ACTS | SEATED,
            "itso": OFFICE, "ierc": OFFICE, "rdco": RDCO_ADVISER_OPEN, "stranger": None,
        },
        # An accepted Proposal's owner may continue it once (ADR-032 §6, IR-417).
        "accepted_proposal": {
            "owner": OWNER_AFTER_REVIEW | {"continue_as"},
            "adviser": ADVISER_TAKES_PART,
            "itso": OFFICE, "ierc": OFFICE, "rdco": RDCO_UNSEATED, "stranger": None,
        },
        "continued_proposal": {
            "owner": OWNER_AFTER_REVIEW,
            "adviser": ADVISER_TAKES_PART,
            "itso": OFFICE, "ierc": OFFICE, "rdco": RDCO_UNSEATED, "stranger": None,
        },
    }
    for _state, _row in EXPECTED.items():
        if "proposal" not in _state:
            _row["owner"] = _row["owner"] | OWNER_ENTRIES
            if _row["rdco"] is not None:
                _row["rdco"] = _row["rdco"] | RDCO_ENTRIES
    # A paper's IP documents (IR-1356, ADR-077): whoever reads its documents
    # (owners, its Adviser, every office) reads them; ITSO sets them once submitted.
    for _state, _row in EXPECTED.items():
        for _viewer in ("owner", "adviser", "itso", "ierc", "rdco"):
            if _row[_viewer] is not None:
                _row[_viewer] = _row[_viewer] | {"read_ip_documents"}
        if _row["itso"] is not None and _state != "draft":
            _row["itso"] = _row["itso"] | {"set_ip_status"}
    del _state, _row

    def _offer(self, record, user):
        self.client.force_authenticate(user)
        response = self.client.get(reverse("record-detail", args=[record.pk]))
        return response.status_code, (response.data if response.status_code == 200 else None)

    @pytest.mark.slow
    def test_each_role_and_state_matches_the_endpoints(self):
        probes = self._probes()
        for state, row in self.EXPECTED.items():
            record = getattr(self, state)()
            for name, user in self.viewers().items():
                with self.subTest(state=state, viewer=name):
                    # One cell's probes are a matrix, not a person: start each with
                    # no request counts, as the access runner does (IR-999).
                    cache.clear()
                    code, detail = self._offer(record, user)
                    expected = row[name]
                    if expected is None:
                        self.assertEqual(code, 404)
                        offered = set()
                    else:
                        self.assertEqual(code, 200)
                        offered = set(detail["capabilities"])
                        self.assertEqual(offered, expected)
                        self.assertFalse(offered & UNBUILT)
                    for capability, probe in probes.items():
                        response = probe(record, user, detail)
                        if response is None:
                            continue
                        got = (capability, response.status_code)
                        if capability in offered:
                            self.assertNotIn(response.status_code, (403, 404), got)
                        else:
                            self.assertGreaterEqual(response.status_code, 300, got)

    def test_edit_and_submit_refuse_what_is_not_offered(self):
        """
        IR-507: the record update and `submit/` were `IsOwnerOrStaff`, so office
        staff edited and submitted records that were not theirs, and owners
        edited in every state. Pinned here as a strict xfail until the
        endpoints were narrowed; the table above now holds them to rule 3 as
        well, and this stays as the named regression.
        """
        probes = self._probes()
        for state in ("draft", "itso_open", "published"):
            record = getattr(self, state)()
            for name, user in self.viewers().items():
                _, detail = self._offer(record, user)
                offered = set(detail["capabilities"]) if detail else set()
                for capability in sorted({"edit_details", "continue_draft"} - offered):
                    status_code = probes[capability](record, user, detail).status_code
                    assert status_code >= 300, (state, name, capability, status_code)
