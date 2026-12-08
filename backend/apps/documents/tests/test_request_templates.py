"""
A requester's own Template on a requested document (IR-1381, ADR-022
Amendment 11).

Whoever asks for a document may attach its Template: a file sent with the
request, or one of their own My Templates. Each item keeps its own copy, under
My Templates' file rules and malware scan, and only those who may read the
request can download it. Who may call the download route is the access
matrix's; these pin what it serves.
"""

import json
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status

from apps.documents.models import AdviserTemplate, DocumentRequest, DocumentRequestItem
from apps.documents.scanning import FakeScanner, use_scanner
from apps.documents.tests.test_document_requests import DocumentRequestTestBase
from apps.records.test_tracker import make_user
from core.enums import RecordTypeName, RoleName

DOCX = b"PK\x03\x04" + b"\x00" * 26
PDF = b"%PDF-1.4\n% the endorsement form\n"
MARKER = b"%IRIS-TEST-MALWARE"


def template_url(item_id):
    return f"/api/v1/document-requests/items/{item_id}/template/"


def form(name="endorsement-form.docx", content=DOCX, content_type="application/octet-stream"):
    return SimpleUploadedFile(name, content, content_type=content_type)


class RequestTemplateTestBase(DocumentRequestTestBase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media_root = tempfile.mkdtemp(prefix="iris-test-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root)
        cls._media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        scanner = use_scanner(FakeScanner(marker=MARKER))
        scanner.__enter__()
        self.addCleanup(scanner.__exit__, None, None, None)

    def ask_with_files(self, record, actor, items, files, message="Please fill this in."):
        """Multipart, as the dialog sends a file: `items` as JSON, each file as `template_<index>`."""
        self.client.force_authenticate(actor)
        return self.client.post(
            self.requests_url(record),
            {"message": message, "items": json.dumps(items), **files},
            format="multipart",
        )

    def download(self, item_id, viewer):
        self.client.force_authenticate(viewer)
        return self.client.get(template_url(item_id))

    def body(self, response):
        return b"".join(response.streaming_content)

    def my_template(self, owner, content=PDF, name="Proposal endorsement.pdf"):
        return AdviserTemplate.objects.create(
            owner=owner, title="Endorsement", file_name=name,
            file=SimpleUploadedFile(name, content, content_type="application/pdf"),
        )

    def adviser_record(self):
        return self.submitted(RecordTypeName.THESIS_RESEARCH, requested_itso=True)


class AFileSentWithTheRequestTests(RequestTemplateTestBase):

    def test_the_owner_downloads_the_requesters_file_once_the_request_is_sent(self):
        record = self.at_parallel_review()
        ethics = self.slot(record, "Ethics Clearance")

        response = self.ask_with_files(
            record, self.ierc, [{"slot": ethics.pk}, {"label": "Consent form"}],
            {"template_1": form("consent form.docx")},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        data = self.send_drafts(record, self.ierc, response.data)

        listed, other = data["items"]
        self.assertIsNone(listed["template_name"])
        self.assertEqual(other["template_name"], "consent form.docx")
        download = self.download(other["id"], self.owner)
        self.assertEqual(download.status_code, status.HTTP_200_OK)
        self.assertEqual(self.body(download), DOCX)
        self.assertIn('filename="consent form.docx"', download["Content-Disposition"])
        self.assertIn("attachment", download["Content-Disposition"])

    def test_a_file_my_templates_would_refuse_is_refused_and_nothing_is_asked(self):
        record = self.at_parallel_review()
        for name, content in (("notes.txt", b"plain text"), ("form.pdf", b"MZ\x90 a program"),
                              ("form.pdf", PDF + MARKER)):
            with self.subTest(name=name):
                response = self.ask_with_files(
                    record, self.ierc, [{"label": "Consent form"}], {"template_0": form(name, content)},
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertFalse(DocumentRequest.objects.filter(record=record).exists())

    def test_a_request_sent_as_json_still_works_and_carries_no_template(self):
        record = self.at_parallel_review()

        data = self.drafted(record, self.ierc, [{"label": "Consent form"}])

        self.assertIsNone(data["items"][0]["template_name"])


class OneOfMyTemplatesTests(RequestTemplateTestBase):

    def test_the_item_keeps_its_own_copy_when_my_templates_changes(self):
        record = self.adviser_record()
        mine = self.my_template(self.adviser)

        data = self.requested(record, self.adviser, [{"label": "Endorsement", "my_template": mine.pk}])
        [item] = data["items"]
        mine.file.delete(save=False)
        mine.delete()

        self.assertEqual(item["template_name"], "Proposal endorsement.pdf")
        download = self.download(item["id"], self.owner)
        self.assertEqual(download.status_code, status.HTTP_200_OK)
        self.assertEqual(self.body(download), PDF)

    def test_someone_elses_template_is_refused_and_nothing_is_asked(self):
        record = self.adviser_record()
        theirs = self.my_template(make_user("other-adviser@cit.edu", RoleName.ADVISER))

        response = self.request_documents(
            record, self.adviser, [{"label": "Endorsement", "my_template": theirs.pk}],
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertEqual(response.data["detail"], "That template is not one of your My Templates.")
        self.assertFalse(DocumentRequest.objects.filter(record=record).exists())

    def test_a_file_and_a_template_on_one_item_is_refused(self):
        record = self.adviser_record()
        mine = self.my_template(self.adviser)

        response = self.ask_with_files(
            record, self.adviser, [{"label": "Endorsement", "my_template": mine.pk}],
            {"template_0": form()},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertFalse(DocumentRequest.objects.filter(record=record).exists())


class WhoDownloadsTests(RequestTemplateTestBase):

    def drafted_with_template(self):
        record = self.at_parallel_review()
        response = self.ask_with_files(record, self.ierc, [{"label": "Consent form"}], {"template_0": form()})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        return record, response.data

    def test_an_unsent_draft_is_its_askers_alone(self):
        record, data = self.drafted_with_template()
        item = data["items"][0]["id"]

        self.assertEqual(self.download(item, self.ierc).status_code, status.HTTP_200_OK)
        self.assertEqual(self.download(item, self.owner).status_code, status.HTTP_404_NOT_FOUND)

    def test_someone_who_cannot_read_the_request_gets_a_404(self):
        record, data = self.drafted_with_template()
        self.send_drafts(record, self.ierc, data)
        stranger = make_user("template-stranger@cit.edu", RoleName.STUDENT)

        self.assertEqual(
            self.download(data["items"][0]["id"], stranger).status_code, status.HTTP_404_NOT_FOUND,
        )

    def test_an_item_with_no_template_is_a_404(self):
        record = self.at_parallel_review()
        data = self.requested(record, self.ierc, [{"label": "Consent form"}])

        self.assertEqual(
            self.download(data["items"][0]["id"], self.owner).status_code, status.HTTP_404_NOT_FOUND,
        )

    def test_removing_an_unsent_request_deletes_its_template_file(self):
        record, data = self.drafted_with_template()
        stored = DocumentRequestItem.objects.get(pk=data["items"][0]["id"]).template
        storage, name = stored.storage, stored.name
        self.assertTrue(storage.exists(name))

        self.client.force_authenticate(self.ierc)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                f"/api/v1/document-requests/{data['id']}/", {"action": "withdraw"}, format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT, response.data)
        self.assertFalse(storage.exists(name))
