"""
RDCO adds, renames, retires and restores record types (IR-1380, ADR-063
amendment 2026-12-08).

Proposal, Thesis / Research and Project are the defaults: the workflow finds
them by name, so they can't be renamed or retired. A type RDCO adds follows the
Thesis / Research rules; a retired one takes no new paper, while the papers
already filed under it keep it. Who may call Setup is the access matrix's.
"""

from rest_framework import status

from apps.audit.models import AuditEvent
from apps.records.models import Record, RecordOwner, RecordType
from apps.records.lifecycle import follows_research_rules
from core.enums import RecordTypeName

from .test_setup_requirements import BASE, SetupBase

TYPES = f"{BASE}/setup/record-types/"


class AddingARecordTypeTests(SetupBase):

    def test_rdco_adds_a_type_that_lists_like_the_others(self):
        response = self.client.post(TYPES, {"name": "  Capstone Project ", "description": "A final project."}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        added = self._setup()["Capstone Project"]
        self.assertEqual((added["description"], added["default"], added["retired"]), ("A final project.", False, False))
        self.assertEqual(added["requirements"], [])
        [event] = self._events(AuditEvent.RECORD_TYPE_ADDED)
        self.assertEqual(event.metadata["record_type_name"], "Capstone Project")

    def test_rdco_can_then_list_its_requirements(self):
        self.client.post(TYPES, {"name": "Capstone Project"}, format="json")
        capstone = RecordType.objects.get(name="Capstone Project")

        self.assertEqual(self._add("Client Sign-off", record_type=capstone).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self._listed_names(capstone), ["Client Sign-off"])

    def test_a_name_is_required_and_unique_whatever_the_case(self):
        for name in ("", "   ", "thesis / research", "PROJECT"):
            with self.subTest(name=name):
                response = self.client.post(TYPES, {"name": name}, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertEqual(RecordType.objects.count(), 3)

    def test_only_rdco_adds_one(self):
        self.client.force_authenticate(self.student)

        self.assertEqual(self.client.post(TYPES, {"name": "Capstone"}, format="json").status_code,
                         status.HTTP_403_FORBIDDEN)

    def test_an_added_type_follows_the_thesis_rules_and_a_proposal_does_not(self):
        self.assertTrue(follows_research_rules("Capstone Project"))
        self.assertTrue(follows_research_rules(RecordTypeName.THESIS_RESEARCH))
        self.assertFalse(follows_research_rules(RecordTypeName.PROPOSAL))
        self.assertFalse(follows_research_rules(""))


class ChangingATypeTests(SetupBase):

    def setUp(self):
        super().setUp()
        self.capstone = RecordType.objects.create(name="Capstone Project")
        self.url = f"{TYPES}{self.capstone.pk}/"

    def test_rdco_renames_its_own_type(self):
        response = self.client.patch(self.url, {"name": "Capstone"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.capstone.refresh_from_db()
        self.assertEqual(self.capstone.name, "Capstone")
        [event] = self._events(AuditEvent.RECORD_TYPE_RENAMED)
        self.assertEqual(event.metadata["changes"], {"name": ["Capstone Project", "Capstone"]})

    def test_the_defaults_cant_be_renamed_or_retired(self):
        for change in ({"name": "Thesis"}, {"retired": True}):
            with self.subTest(change=change):
                response = self.client.patch(f"{TYPES}{self.thesis.pk}/", change, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.thesis.refresh_from_db()
        self.assertEqual((self.thesis.name, self.thesis.retired_at), (RecordTypeName.THESIS_RESEARCH, None))
        self.assertTrue(self._setup()["Thesis / Research"]["default"])

    def test_retiring_hides_it_from_new_papers_and_keeps_old_ones(self):
        paper = Record.objects.create(title="Filed before", record_type=self.capstone, added_by=self.student)
        RecordOwner.objects.create(record=paper, user=self.student, is_primary=True)

        response = self.client.patch(self.url, {"retired": True}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertTrue(response.data["retired"])
        paper.refresh_from_db()
        self.assertEqual(paper.record_type, self.capstone)
        self.assertEqual(len(self._events(AuditEvent.RECORD_TYPE_RETIRED)), 1)
        # Guidelines no longer shows it; the public list still names it, marked.
        shown = [rt["name"] for rt in self.client.get(f"{BASE}/guidelines/").data]
        self.assertNotIn("Capstone Project", shown)
        listed = {rt["name"]: rt["retired"] for rt in self.client.get("/api/v1/records/record-types/").data["results"]}
        self.assertTrue(listed["Capstone Project"])

    def test_a_new_paper_cant_use_a_retired_type_but_an_old_one_keeps_it(self):
        old = Record.objects.create(title="Filed before", record_type=self.capstone, added_by=self.student)
        RecordOwner.objects.create(record=old, user=self.student, is_primary=True)
        self.client.patch(self.url, {"retired": True}, format="json")
        draft = self._paper()
        self.client.force_authenticate(self.student)

        moved = self.client.patch(f"/api/v1/records/{draft.pk}/", {"record_type": self.capstone.pk}, format="json")
        kept = self.client.patch(f"/api/v1/records/{old.pk}/", {"record_type": self.capstone.pk, "title": "Still filed"}, format="json")

        self.assertEqual(moved.status_code, status.HTTP_400_BAD_REQUEST, moved.data)
        self.assertEqual(kept.status_code, status.HTTP_200_OK, kept.data)

    def test_rdco_restores_a_retired_type(self):
        self.client.patch(self.url, {"retired": True}, format="json")

        response = self.client.patch(self.url, {"retired": False}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.capstone.refresh_from_db()
        self.assertIsNone(self.capstone.retired_at)
        self.assertEqual(len(self._events(AuditEvent.RECORD_TYPE_RESTORED)), 1)

    def test_retiring_twice_records_it_once(self):
        self.client.patch(self.url, {"retired": True}, format="json")
        self.client.patch(self.url, {"retired": True}, format="json")

        self.assertEqual(len(self._events(AuditEvent.RECORD_TYPE_RETIRED)), 1)
