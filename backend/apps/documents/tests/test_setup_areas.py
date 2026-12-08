"""
RDCO adds, renames, retires and restores Areas in Setup (IR-1397, ADR-050
amendment 2026-12-08).

An Area is one list shared by papers, Calls, readers' interests, Discover and
Ask IRIS. A rename shows everywhere at once. A retired Area leaves every
picker, while what already carries it keeps it. Who may call Setup is the
access matrix's.
"""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from apps.audit.models import AuditEvent
from apps.opportunities.models import Opportunity
from apps.records.models import Classification, Record, RecordOwner
from apps.records.services import ImportChoices
from core.enums import CallStatus, PipelineStatus

from .test_setup_requirements import BASE, SetupBase

AREAS = f"{BASE}/setup/areas/"


class AreaTestBase(SetupBase):
    def setUp(self):
        super().setUp()
        self.ai = Classification.objects.create(name="Artificial Intelligence")
        self.iot = Classification.objects.create(name="Internet of Things")

    def change(self, area, **fields):
        return self.client.patch(f"{AREAS}{area.pk}/", fields, format="json")

    def listed(self):
        return {a["name"]: a for a in self.client.get(AREAS).data}

    def draft(self, area=None):
        record = Record.objects.create(
            title="A draft", record_type=self.thesis, pipeline_status=PipelineStatus.DRAFT, classification=area,
            added_by=self.student,
        )
        RecordOwner.objects.create(record=record, user=self.student, is_primary=True)
        return record

    def call(self, area):
        call = Opportunity.objects.create(
            opportunity_type=Opportunity.TYPE_CONFERENCE, title="A conference", description="Papers.",
            due_date=timezone.localdate() + timedelta(days=20), location="Cebu City",
            external_url="https://example.org/c", status=CallStatus.CONFIRMED, posted_by=self.rdco,
        )
        call.areas.set([area])
        return call


class AddingAndRenamingTests(AreaTestBase):

    def test_rdco_adds_an_area_with_its_name_tidied(self):
        response = self.client.post(AREAS, {"name": "  Clean   Energy "}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data, {"id": response.data["id"], "name": "Clean Energy",
                                         "retired": False, "papers": 0, "calls": 0})
        [event] = AuditEvent.objects.filter(event_type=AuditEvent.AREA_ADDED)
        self.assertEqual(event.metadata["area_name"], "Clean Energy")
        names = [a["name"] for a in self.client.get(reverse("classifications")).data["results"]]
        self.assertIn("Clean Energy", names)

    def test_a_name_is_required_and_unique_whatever_the_case_or_spacing(self):
        for name in ("", "   ", "artificial intelligence", "Internet  of   THINGS"):
            with self.subTest(name=name):
                self.assertEqual(self.client.post(AREAS, {"name": name}, format="json").status_code, 400)
        self.assertEqual(self.change(self.iot, name="ARTIFICIAL intelligence").status_code, 400)
        self.assertEqual(Classification.objects.count(), 2)

    def test_a_rename_shows_on_every_paper_and_call_that_uses_it(self):
        record, call = self.draft(self.ai), self.call(self.ai)

        response = self.change(self.ai, name="Machine Learning")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(Record.objects.get(pk=record.pk).classification.name, "Machine Learning")
        self.assertEqual(list(call.areas.values_list("name", flat=True)), ["Machine Learning"])
        [event] = AuditEvent.objects.filter(event_type=AuditEvent.AREA_RENAMED)
        self.assertEqual(event.metadata["changes"], {"name": ["Artificial Intelligence", "Machine Learning"]})

    def test_setup_says_how_many_papers_and_calls_carry_each_area(self):
        self.draft(self.ai)
        self.call(self.ai)
        self.assertEqual((self.listed()["Artificial Intelligence"]["papers"],
                          self.listed()["Artificial Intelligence"]["calls"]), (1, 1))

    def test_only_rdco_changes_the_list(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.post(AREAS, {"name": "Robotics"}, format="json").status_code, 403)
        self.assertEqual(self.change(self.ai, retired=True).status_code, 403)


class RetiringTests(AreaTestBase):

    def retire(self, area):
        response = self.change(area, retired=True)
        self.assertEqual(response.status_code, 200, response.data)
        area.refresh_from_db()

    def test_a_retired_area_is_listed_as_retired_and_can_be_restored(self):
        self.retire(self.ai)
        shown = {a["name"]: a["retired"] for a in self.client.get(reverse("classifications")).data["results"]}
        self.assertEqual(shown, {"Artificial Intelligence": True, "Internet of Things": False})

        self.assertEqual(self.change(self.ai, retired=False).data["retired"], False)
        self.assertEqual(
            list(AuditEvent.objects.filter(event_type__startswith="AREA_").order_by("pk").values_list("event_type", flat=True)),
            [AuditEvent.AREA_RETIRED, AuditEvent.AREA_RESTORED],
        )

    def test_a_paper_keeps_a_retired_area_but_cannot_newly_take_one(self):
        kept, other = self.draft(self.ai), self.draft(self.iot)
        self.retire(self.ai)
        self.client.force_authenticate(self.student)

        keep = self.client.patch(reverse("record-detail", args=[kept.pk]), {"title": "Renamed draft",
                                 "classification": self.ai.pk}, format="json")
        self.assertEqual(keep.status_code, 200, keep.data)
        take = self.client.patch(reverse("record-detail", args=[other.pk]), {"classification": self.ai.pk}, format="json")
        self.assertEqual(take.status_code, 400)
        self.assertIn("retired", str(take.data["classification"]))

    def test_a_call_keeps_a_retired_area_but_cannot_newly_take_one(self):
        call = self.call(self.ai)
        self.retire(self.ai)
        url = reverse("opportunity-detail", args=[call.pk])

        keep = self.client.patch(url, {"title": "Still a conference", "areas": [self.ai.pk]}, format="json")
        self.assertEqual(keep.status_code, 200, keep.data)
        other = self.call(self.iot)
        take = self.client.patch(reverse("opportunity-detail", args=[other.pk]),
                                 {"areas": [self.iot.pk, self.ai.pk]}, format="json")
        self.assertEqual(take.status_code, 400)
        self.assertIn("retired", str(take.data["areas"]))

    def test_a_reader_cannot_newly_choose_a_retired_interest_but_keeps_one(self):
        url = reverse("record-interests")
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.put(url, {"classification_ids": [self.ai.pk], "psced_ids": []},
                                         format="json").status_code, 200)
        self.client.force_authenticate(self.rdco)
        self.retire(self.ai)
        self.retire(self.iot)
        self.client.force_authenticate(self.student)

        self.assertEqual(self.client.put(url, {"classification_ids": [self.ai.pk], "psced_ids": []},
                                         format="json").status_code, 200)
        self.assertEqual(self.client.put(url, {"classification_ids": [self.iot.pk], "psced_ids": []},
                                         format="json").status_code, 400)

    def test_an_import_does_not_accept_a_retired_area(self):
        self.retire(self.ai)
        self.assertEqual(set(ImportChoices().classifications), {"internet of things"})
