"""
"Also published in" (IR-1387, ADR-076), at the REST seam: an owner lists
where else a paper appeared, RDCO checks each entry before it is public.
One test per acceptance criterion; who may call each route is the access matrix.
"""

from django.urls import reverse
from rest_framework.test import APITestCase

from apps.notifications.models import Notification
from apps.records.models import ExternalPublication, Record, RecordOwner, RecordType
from apps.reviews.workflow_test_helpers import make_user
from core.enums import PipelineStatus, RecordTypeName, RoleName

ENTRY = {"kind": "journal", "venue": "ACM Digital Library", "year": 2026, "doi": "10.1145/3600000"}


class ExternalPublicationTests(APITestCase):
    def setUp(self):
        self.owner = make_user("owner@cit.edu", RoleName.STUDENT)
        self.co_owner = make_user("co@cit.edu", RoleName.STUDENT)
        self.reader = make_user("reader@cit.edu", RoleName.STUDENT)
        self.rdco = make_user("rdco@cit.edu", RoleName.RDCO)
        self.paper = self.record(RecordTypeName.THESIS_RESEARCH)

    def record(self, type_name, status=PipelineStatus.PUBLISHED):
        record = Record.objects.create(
            title=f"A {type_name}", record_type=RecordType.objects.get_or_create(name=type_name)[0],
            pipeline_status=status,
        )
        RecordOwner.objects.create(record=record, user=self.owner, is_primary=True)
        RecordOwner.objects.create(record=record, user=self.co_owner)
        return record

    def as_(self, user):
        self.client.force_authenticate(user)
        return self.client

    def add(self, record=None, data=ENTRY, user=None):
        url = reverse("record-external-publications", args=[(record or self.paper).pk])
        return self.as_(user or self.owner).post(url, data, format="json")

    def listed(self, user, record=None):
        url = reverse("record-external-publications", args=[(record or self.paper).pk])
        return self.as_(user).get(url).json()

    def act(self, user, entry_id, verb, data=None):
        return self.as_(user).post(reverse(f"publication-entry-{verb}", args=[entry_id]), data or {}, format="json")

    # -- AC: which papers -------------------------------------------------------

    def test_a_thesis_project_or_added_type_takes_entries_and_a_proposal_does_not(self):
        added = RecordType.objects.create(name="Capstone Report")
        for record in (self.paper, self.record(RecordTypeName.PROJECT), self.record(added.name)):
            self.assertEqual(self.add(record).status_code, 201, record.record_type.name)
        proposal = self.record(RecordTypeName.PROPOSAL, status=PipelineStatus.APPROVED)
        response = self.add(proposal)
        self.assertEqual(response.status_code, 400)
        self.assertIn("proposal", response.json()["detail"].lower())

    # -- AC: the fields ----------------------------------------------------------

    def test_an_entry_needs_a_doi_or_a_link_and_takes_an_optional_level(self):
        no_way_to_find_it = {k: v for k, v in ENTRY.items() if k != "doi"}
        self.assertIn("DOI or a link", self.add(data=no_way_to_find_it).json()["detail"])
        self.assertEqual(self.add(data={**no_way_to_find_it, "url": "ftp://x"}).status_code, 400)
        self.assertEqual(self.add(data={**ENTRY, "year": 1800}).status_code, 400)
        self.assertEqual(self.add(data={**ENTRY, "kind": "blog"}).status_code, 400)
        made = self.add(data={**no_way_to_find_it, "url": "https://dl.acm.org/x", "level": "international"})
        self.assertEqual(made.status_code, 201)
        self.assertEqual(made.json()["level_label"], "International")
        self.assertEqual(self.add(data={**ENTRY, "doi": "https://doi.org/10.1/a"}).json()["doi"], "10.1/a")

    # -- AC: a new entry waits, seen only by the owners --------------------------

    def test_a_new_entry_waits_for_rdco_and_only_owners_and_rdco_see_it(self):
        entry = self.add().json()
        self.assertEqual(entry["state"], "waiting")
        self.assertEqual(len(self.listed(self.co_owner)), 1)
        self.assertEqual(len(self.listed(self.rdco)), 1)
        self.assertEqual(self.listed(self.reader), [])
        self.assertEqual([e["id"] for e in self.as_(self.rdco).get(reverse("publication-entries")).json()],
                         [entry["id"]])

    def test_someone_who_does_not_own_the_paper_cannot_add_to_it(self):
        self.assertEqual(self.add(user=self.reader).status_code, 403)
        self.assertEqual(self.add(user=self.rdco).status_code, 403)

    # -- AC: RDCO approves or declines -----------------------------------------

    def test_approving_makes_it_public_with_no_review_fields(self):
        entry = self.add().json()
        self.assertEqual(self.act(self.rdco, entry["id"], "approve").status_code, 200)
        public = self.listed(self.reader)
        self.assertEqual([e["venue"] for e in public], ["ACM Digital Library"])
        self.assertNotIn("state", public[0])
        self.assertEqual(self.as_(self.rdco).get(reverse("publication-entries")).json(), [])

    def test_declining_needs_a_reason_which_the_owners_see_and_are_told(self):
        entry = self.add().json()
        self.assertEqual(self.act(self.rdco, entry["id"], "decline").status_code, 400)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.act(self.rdco, entry["id"], "decline", {"reason": "The DOI does not resolve."})
        self.assertEqual(response.status_code, 200)
        seen = self.listed(self.owner)[0]
        self.assertEqual((seen["state"], seen["decline_reason"]), ("declined", "The DOI does not resolve."))
        self.assertEqual(self.listed(self.reader), [])
        told = Notification.objects.filter(record=self.paper).values_list("recipient", flat=True)
        self.assertEqual(set(told), {self.owner.pk, self.co_owner.pk})
        self.assertIn("The DOI does not resolve.", Notification.objects.first().message)

    def test_only_waiting_entries_can_be_decided(self):
        entry = self.add().json()
        self.act(self.rdco, entry["id"], "approve")
        self.assertEqual(self.act(self.rdco, entry["id"], "approve").status_code, 400)

    # -- AC: editing an approved entry -----------------------------------------

    def test_an_owners_change_to_an_approved_entry_waits_while_the_approved_one_stays_public(self):
        entry = self.add().json()
        self.act(self.rdco, entry["id"], "approve")
        url = reverse("publication-entry", args=[entry["id"]])
        changed = self.as_(self.owner).patch(url, {"venue": "IEEE Xplore"}, format="json").json()
        self.assertEqual((changed["venue"], changed["proposed"]["venue"]), ("ACM Digital Library", "IEEE Xplore"))
        self.assertEqual([e["venue"] for e in self.listed(self.reader)], ["ACM Digital Library"])
        self.act(self.rdco, entry["id"], "approve")
        self.assertEqual([e["venue"] for e in self.listed(self.reader)], ["IEEE Xplore"])

    def test_declining_a_change_keeps_the_approved_entry(self):
        entry = self.add().json()
        self.act(self.rdco, entry["id"], "approve")
        self.as_(self.owner).patch(reverse("publication-entry", args=[entry["id"]]), {"year": 2025}, format="json")
        self.act(self.rdco, entry["id"], "decline", {"reason": "It appeared in 2026."})
        seen = self.listed(self.owner)[0]
        self.assertEqual((seen["state"], seen["year"], seen["proposed"]), ("approved", 2026, None))
        self.assertEqual(seen["decline_reason"], "It appeared in 2026.")
        self.assertEqual(len(self.listed(self.reader)), 1)

    def test_editing_a_declined_entry_sends_it_back_to_rdco(self):
        entry = self.add().json()
        self.act(self.rdco, entry["id"], "decline", {"reason": "Wrong DOI."})
        url = reverse("publication-entry", args=[entry["id"]])
        again = self.as_(self.owner).patch(url, {"doi": "10.1145/3600001"}, format="json").json()
        self.assertEqual((again["state"], again["decline_reason"]), ("waiting", None))

    # -- AC: removing, and RDCO's own edits -------------------------------------

    def test_an_owner_removes_an_entry_at_once(self):
        entry = self.add().json()
        self.act(self.rdco, entry["id"], "approve")
        response = self.as_(self.co_owner).delete(reverse("publication-entry", args=[entry["id"]]))
        self.assertEqual(response.status_code, 204)
        self.assertFalse(ExternalPublication.objects.exists())

    def test_rdcos_edit_stands_at_once_and_a_reader_cannot_edit(self):
        entry = self.add().json()
        url = reverse("publication-entry", args=[entry["id"]])
        self.assertEqual(self.as_(self.reader).patch(url, {"venue": "Mine"}, format="json").status_code, 403)
        edited = self.as_(self.rdco).patch(url, {"venue": "ACM DL"}, format="json").json()
        self.assertEqual((edited["state"], edited["venue"]), ("approved", "ACM DL"))
        self.assertEqual(self.as_(self.rdco).delete(url).status_code, 204)

    # -- AC: the record export -----------------------------------------------

    # -- IR-1412: added while publishing, it goes with the submission ----------

    def draft(self):
        """A draft, as Publish makes it: its creator is the owner (a draft is its creator's alone)."""
        record = self.record(RecordTypeName.THESIS_RESEARCH, status=PipelineStatus.DRAFT)
        Record.objects.filter(pk=record.pk).update(added_by=self.owner)
        record.refresh_from_db()
        return record

    def submitted_with_adviser(self, record):
        from apps.reviews import routing

        adviser = make_user("adviser@cit.edu", RoleName.ADVISER)
        record.adviser = adviser
        record.save(update_fields=["adviser"])
        routing.enter_at_adviser(record, self.owner)
        record.refresh_from_db()
        return adviser

    def test_an_entry_added_on_a_draft_skips_rdcos_queue_and_its_reviewers_see_it(self):
        draft = self.draft()
        entry = self.add(draft).json()
        self.assertEqual(entry["state"], "with_submission")
        self.assertEqual(entry["state_label"], "Public once the paper is published")
        adviser = self.submitted_with_adviser(draft)

        self.assertEqual(self.as_(self.rdco).get(reverse("publication-entries")).json(), [])
        seen = self.listed(adviser, draft)
        self.assertEqual([(e["id"], e["state"]) for e in seen], [(entry["id"], "with_submission")])
        self.assertEqual(len(self.listed(self.rdco, draft)), 1)
        # Nothing to approve or decline: RDCO reviews it with the paper.
        self.assertEqual(self.act(self.rdco, entry["id"], "approve").status_code, 400)

    def test_it_is_public_once_the_paper_is_published_with_no_further_act(self):
        draft = self.draft()
        entry = self.add(draft).json()
        Record.objects.filter(pk=draft.pk).update(pipeline_status=PipelineStatus.PUBLISHED)

        public = self.listed(self.reader, draft)
        self.assertEqual([e["venue"] for e in public], ["ACM Digital Library"])
        self.assertNotIn("state", public[0])
        self.assertEqual(self.listed(self.owner, draft)[0]["state"], "approved")
        # From then on it is an approved entry: an owner's change waits for RDCO.
        self.as_(self.owner).patch(reverse("publication-entry", args=[entry["id"]]), {"venue": "IEEE Xplore"}, format="json")
        self.assertEqual(self.listed(self.reader, draft)[0]["venue"], "ACM Digital Library")
        self.assertEqual([e["id"] for e in self.as_(self.rdco).get(reverse("publication-entries")).json()], [entry["id"]])

    def test_an_owners_change_before_publication_stays_with_the_submission(self):
        draft = self.draft()
        entry = self.add(draft).json()
        self.submitted_with_adviser(draft)
        changed = self.as_(self.owner).patch(reverse("publication-entry", args=[entry["id"]]), {"venue": "IEEE Xplore"}, format="json").json()
        self.assertEqual((changed["venue"], changed["state"]), ("IEEE Xplore", "with_submission"))
        self.assertEqual(self.as_(self.rdco).get(reverse("publication-entries")).json(), [])

    def test_an_entry_added_after_submitting_still_waits_for_rdco(self):
        draft = self.draft()
        self.submitted_with_adviser(draft)
        entry = self.add(draft).json()
        self.assertEqual(entry["state"], "waiting")
        Record.objects.filter(pk=draft.pk).update(pipeline_status=PipelineStatus.PUBLISHED)
        self.assertEqual([e["id"] for e in self.as_(self.rdco).get(reverse("publication-entries")).json()], [entry["id"]])
        self.assertEqual(self.listed(self.reader, draft), [])

    def test_the_owners_personal_data_export_lists_the_entries(self):
        from apps.accounts.personal_data.export import papers_owned

        self.add()
        entries = [e for paper in papers_owned(self.owner) for e in paper["also_published_in"]]
        self.assertEqual([(e["venue"], e["state"]) for e in entries], [("ACM Digital Library", "waiting")])
