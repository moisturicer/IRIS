"""
A paper's IP documents and where each application stands (IR-1356, ADR-077),
at the HTTP seam.

RDCO marks a Requirement with an IP kind in Setup. ITSO moves each sent IP
document through For Application, Reviewed, Filed, Approved or Disapproved.
The public IP label and Discover's filter come from Filed or Approved
documents only, and RDCO is warned before publishing while one is in
application. Who may call each route is the access matrix's.
"""

from django.urls import reverse
from rest_framework.test import APITestCase

from apps.audit.models import AuditEvent
from apps.documents.models import IpDocumentStatus, RecordUpload, UploadSlot
from apps.records.models import Record, RecordOwner, RecordType
from apps.reviews.test_decisions import DecisionTestBase
from apps.reviews.workflow_test_helpers import make_user
from core.enums import IpFiling, IpKind, PipelineStatus, RecordTypeName, RoleName

FILED, APPROVED = IpFiling.FILED.value, IpFiling.APPROVED.value


class IpDocumentTestBase(APITestCase):
    def setUp(self):
        self.owner = make_user("ip-owner@cit.edu", RoleName.STUDENT)
        self.reader = make_user("ip-reader@cit.edu", RoleName.STUDENT)
        self.itso = make_user("ip-itso@cit.edu", RoleName.ITSO)
        self.ktto = make_user("ip-ktto@cit.edu", RoleName.KTTO)
        self.rdco = make_user("ip-rdco@cit.edu", RoleName.RDCO)
        self.thesis = RecordType.objects.get(name=RecordTypeName.THESIS_RESEARCH)
        # Marked by documents/0034 from the names IPAMS seeded.
        self.patent = UploadSlot.objects.get(record_type=self.thesis, record__isnull=True, name="Patent Draft")
        self.trademark = UploadSlot.objects.get(record_type=self.thesis, record__isnull=True, name="Trademark")
        self.paper = self.make_paper()

    def make_paper(self, status=PipelineStatus.PUBLISHED):
        paper = Record.objects.create(
            title="A patentable sensor", record_type=self.thesis, pipeline_status=status,
            is_ip=True, added_by=self.owner,
        )
        RecordOwner.objects.create(record=paper, user=self.owner, is_primary=True)
        return paper

    def send(self, slot, paper=None, version=1):
        return RecordUpload.objects.create(
            record=paper or self.paper, slot=slot, file="documents/ip.pdf", uploaded_by=self.owner, version=version,
        )

    def put(self, user, slot, state, paper=None):
        self.client.force_authenticate(user)
        return self.client.put(
            reverse("record-ip-document", args=[(paper or self.paper).pk, slot.pk]), {"state": state}, format="json",
        )

    def shown(self, user, paper=None):
        self.client.force_authenticate(user)
        return self.client.get(reverse("record-ip-documents", args=[(paper or self.paper).pk]))

    def label(self, user, paper=None):
        self.client.force_authenticate(user)
        return self.client.get(reverse("record-detail", args=[(paper or self.paper).pk])).data["ip_kinds"]


class MarkingIpDocumentsTests(IpDocumentTestBase):

    def test_the_seeded_ip_requirements_carry_their_kind_and_the_others_none(self):
        kinds = dict(UploadSlot.objects.filter(record_type=self.thesis, record__isnull=True)
                     .values_list("name", "ip_kind"))
        self.assertEqual(kinds["Patent Draft"], IpKind.PATENT)
        self.assertEqual(kinds["Industrial Design"], IpKind.INDUSTRIAL_DESIGN)
        self.assertEqual(kinds["Patent Search Report"], "")
        self.assertEqual(kinds["Ethics Clearance"], "")

    def test_rdco_marks_a_requirement_as_an_ip_document_in_setup(self):
        self.client.force_authenticate(self.rdco)
        url = reverse("setup-requirement", args=[self.trademark.pk])
        self.assertEqual(self.client.patch(url, {"ip_kind": ""}, format="json").status_code, 200)
        self.assertEqual(self.client.patch(url, {"ip_kind": "trade_secret"}, format="json").status_code, 400)
        response = self.client.patch(url, {"ip_kind": IpKind.COPYRIGHT}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["ip_kind"], IpKind.COPYRIGHT)


class SettingAStatusTests(IpDocumentTestBase):

    def test_itso_moves_a_sent_document_and_it_is_audited(self):
        self.send(self.patent)
        response = self.put(self.itso, self.patent, IpFiling.REVIEWED)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual((response.data["state"], response.data["state_label"]), ("reviewed", "Reviewed"))
        [event] = AuditEvent.objects.filter(event_type=AuditEvent.IP_DOCUMENT_STATUS_SET)
        self.assertEqual(event.metadata["changes"], {"state": [None, "reviewed"]})
        self.assertEqual(event.metadata["slot_name"], "Patent Draft")

    def test_only_itso_sets_one(self):
        self.send(self.patent)
        for user in (self.owner, self.ktto, self.rdco):
            with self.subTest(user=user.email):
                self.assertEqual(self.put(user, self.patent, FILED).status_code, 403)
        self.assertFalse(IpDocumentStatus.objects.exists())

    def test_a_document_must_be_an_ip_document_that_was_sent(self):
        ethics = UploadSlot.objects.get(record_type=self.thesis, record__isnull=True, name="Ethics Clearance")
        self.send(ethics)
        self.assertEqual(self.put(self.itso, ethics, FILED).status_code, 400)
        unsent = self.put(self.itso, self.patent, FILED)
        self.assertEqual(unsent.status_code, 400)
        self.assertIn("No Patent Draft has been sent", str(unsent.data))
        self.send(self.patent)
        self.assertEqual(self.put(self.itso, self.patent, "pending").status_code, 400)

    def test_a_draft_takes_no_status(self):
        draft = self.make_paper(status=PipelineStatus.DRAFT)
        self.send(self.patent, draft)
        self.assertIn(self.put(self.itso, self.patent, FILED, draft).status_code, (400, 404))

    def test_each_document_has_its_own_status_kept_across_new_versions(self):
        self.send(self.patent)
        self.send(self.trademark)
        self.put(self.itso, self.patent, FILED)
        self.put(self.itso, self.trademark, IpFiling.FOR_APPLICATION)
        self.send(self.patent, version=2)  # a corrected file

        shown = {d["name"]: d["state"] for d in self.shown(self.owner).data}
        self.assertEqual(shown["Patent Draft"], "filed")
        self.assertEqual(shown["Trademark"], "for_application")
        self.assertEqual(shown["Copyright"], None)


class WhoSeesTests(IpDocumentTestBase):

    def test_the_owner_and_offices_read_the_statuses_and_a_reader_does_not(self):
        self.send(self.patent)
        self.put(self.itso, self.patent, IpFiling.REVIEWED)

        self.assertEqual(self.shown(self.owner).status_code, 200)
        self.assertEqual(self.shown(self.ktto).status_code, 200)
        self.assertEqual(self.shown(self.reader).status_code, 403)

    def test_the_public_label_shows_only_filed_or_approved_kinds(self):
        self.send(self.patent)
        self.send(self.trademark)
        self.put(self.itso, self.patent, IpFiling.REVIEWED)
        self.put(self.itso, self.trademark, IpFiling.DISAPPROVED)
        self.assertEqual(self.label(self.reader), [])

        self.put(self.itso, self.patent, FILED)
        self.assertEqual(self.label(self.reader), ["patent"])
        self.put(self.itso, self.trademark, APPROVED)
        self.assertEqual(self.label(self.reader), ["patent", "trademark"])

    def test_discover_filters_by_a_filed_kind(self):
        other = self.make_paper()
        self.send(self.patent)
        self.send(self.patent, other)
        self.put(self.itso, self.patent, FILED)
        self.put(self.itso, self.patent, IpFiling.FOR_APPLICATION, other)

        self.client.force_authenticate(self.reader)
        found = self.client.get(reverse("record-list"), {"ip_type": IpKind.PATENT}).data["results"]
        self.assertEqual([r["id"] for r in found], [self.paper.pk])

    def test_the_ip_kind_is_no_longer_set_by_hand(self):
        self.client.force_authenticate(self.ktto)
        response = self.client.patch(reverse("record-tags", args=[self.paper.pk]), {"ip_type": "patent"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("isn't set by hand", str(response.data))


class RdcoWarningTests(DecisionTestBase):
    """RDCO's decision data names IP documents still in application; nobody else's does."""

    def test_rdco_is_warned_before_publishing_while_an_ip_document_is_in_application(self):
        record = self.at_rdco()
        patent = UploadSlot.objects.get(record_type=record.record_type, record__isnull=True, name="Patent Draft")
        trademark = UploadSlot.objects.get(record_type=record.record_type, record__isnull=True, name="Trademark")
        for slot in (patent, trademark):
            RecordUpload.objects.create(record=record, slot=slot, file="documents/ip.pdf")
        self.client.force_authenticate(self.itso)
        for slot, state in ((patent, IpFiling.REVIEWED), (trademark, FILED)):
            url = reverse("record-ip-document", args=[record.pk, slot.pk])
            self.assertEqual(self.client.put(url, {"state": state}, format="json").status_code, 200)

        self.assertEqual(self.detail(record, self.rdco)["decision"]["ip_in_application"], ["Patent Draft"])
        self.assertEqual(self.detail(record, self.owner)["decision"]["ip_in_application"], [])
        # A warning, never a block: RDCO still publishes.
        self.decided(record, self.rdco, "publish")
