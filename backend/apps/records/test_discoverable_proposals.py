"""
The Discoverable setting and Discover's Proposals section (ADR-032 §8, IR-1453).

**Seam: the API.** A card is a summary, never a read, so every test that lists a
Proposal to a stranger also holds the Record itself shut.
"""

from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.audit.models import AuditEvent
from core.enums import PipelineStatus, RecordTypeName, RoleName

from .models import Author, Classification, Record, RecordOwner, RecordType
from .proposal_visibility import CONSENT_TEXT, CONSENT_WORDING
from .tests import make_user

PROPOSALS = "/api/v1/records/proposals/"
CARD = {"id", "title", "abstract", "classification_name", "authors", "pipeline_status", "status_label"}


class ConsentWordingTests(SimpleTestCase):
    def test_the_consent_is_the_accepted_text(self):
        """ADR-032 §8 as amended 2026-10-31. ADR-081 decision 11 replaces it once Accepted."""
        self.assertEqual(
            CONSENT_TEXT,
            "Other IRIS users can see your title, abstract and names, and IRIS's AI will compare your proposal "
            "with other open proposals to suggest collaborators, and IRIS will share your proposal's contact "
            "person's email with the owners of a similar open proposal.",
        )
        self.assertEqual(CONSENT_WORDING, "adr-032-2026-10-31")


class DiscoverableBase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = make_user("find-owner@iris.test", RoleName.STUDENT)
        cls.co_owner = make_user("find-co-owner@iris.test", RoleName.STUDENT)
        cls.adviser = make_user("find-adviser@iris.test", RoleName.ADVISER)
        cls.rdco = make_user("find-rdco@iris.test", RoleName.RDCO)
        cls.stranger = make_user("find-stranger@iris.test", RoleName.STUDENT)
        cls.sysadmin = make_user("find-admin@iris.test", RoleName.SYSTEM_ADMIN)
        cls.rivers = Classification.objects.create(name="Rivers IR-1453")
        cls.health = Classification.objects.create(name="Health IR-1453")

    def proposal(self, title="Flood forecast", *, status=PipelineStatus.IN_REVIEW, visibility="private",
                 kind=RecordTypeName.PROPOSAL, **fields):
        fields.setdefault("classification", self.rivers)
        record = Record.objects.create(
            title=title, abstract="We forecast river floods.", added_by=self.owner, adviser=self.adviser,
            record_type=RecordType.objects.get_or_create(name=kind)[0],
            pipeline_status=status, proposal_visibility=visibility, **fields,
        )
        RecordOwner.objects.create(record=record, user=self.owner, is_primary=True)
        RecordOwner.objects.create(record=record, user=self.co_owner)
        Author.objects.create(record=record, name="Ana Reyes")
        return record

    def set(self, user, record, value="discoverable", **body):
        self.client.force_authenticate(user)
        return self.client.put(reverse("record-visibility", args=[record.pk]),
                               body or {"proposal_visibility": value}, format="json")

    def cards(self, user=None, **query):
        self.client.force_authenticate(user or self.stranger)
        response = self.client.get(PROPOSALS, query)
        self.assertEqual(response.status_code, 200)
        return response.data["results"]

    def ids(self, **query):
        return {card["id"] for card in self.cards(**query)}


class SettingTests(DiscoverableBase):
    def test_a_proposal_starts_private(self):
        record = self.proposal()
        self.assertEqual(Record._meta.get_field("proposal_visibility").default, "private")
        self.assertEqual(Record.objects.get(pk=record.pk).proposal_visibility, "private")
        self.assertEqual(self.ids(), set())

    def test_any_owner_turns_it_on_and_off(self):
        record = self.proposal()
        for user, value in ((self.owner, "discoverable"), (self.co_owner, "private")):
            response = self.set(user, record, value)
            self.assertEqual((response.status_code, response.data), (200, {"proposal_visibility": value}))
            self.assertEqual(self.ids(), {record.pk} if value == "discoverable" else set())

    def test_nobody_but_an_owner_sets_it(self):
        record = self.proposal()
        for user, code in ((self.adviser, 403), (self.rdco, 403), (self.stranger, 404), (self.sysadmin, 404),
                           (None, 401)):
            with self.subTest(user=user):
                self.assertEqual(self.set(user, record).status_code, code)
        record.refresh_from_db()
        self.assertEqual(record.proposal_visibility, "private")

    def test_only_a_proposal_in_review(self):
        for status in PipelineStatus.values:
            if status == PipelineStatus.IN_REVIEW:
                continue
            with self.subTest(status=status):
                record = self.proposal(status=status)
                self.assertEqual(self.set(self.owner, record).status_code, 400)
        for kind in (RecordTypeName.THESIS_RESEARCH, RecordTypeName.PROJECT):
            with self.subTest(kind=kind):
                self.assertEqual(self.set(self.owner, self.proposal(kind=kind)).status_code, 400)
        self.assertFalse(Record.objects.filter(proposal_visibility="discoverable").exists())

    def test_a_deleted_proposal_is_a_404(self):
        self.assertEqual(self.set(self.owner, self.proposal(is_deleted=True)).status_code, 404)

    def test_only_the_two_values(self):
        record = self.proposal()
        for value in ("public", "", None, True, ["discoverable"], {"a": 1}):
            with self.subTest(value=value):
                self.assertEqual(self.set(self.owner, record, value).status_code, 400)

    def test_editing_details_cannot_set_it(self):
        record = self.proposal(status=PipelineStatus.DRAFT)
        self.client.force_authenticate(self.owner)
        response = self.client.patch(reverse("record-detail", args=[record.pk]),
                                     {"title": "New", "proposal_visibility": "discoverable"}, format="json")
        self.assertEqual(response.status_code, 200)
        record.refresh_from_db()
        self.assertEqual((record.title, record.proposal_visibility), ("New", "private"))

    def test_each_change_is_audited_with_the_wording_agreed_to(self):
        record = self.proposal()
        for value in ("discoverable", "discoverable", "private"):
            self.set(self.owner, record, value)
        events = AuditEvent.objects.filter(event_type="PROPOSAL_VISIBILITY_SET", record=record).order_by("id")
        self.assertEqual([event.user for event in events], [self.owner, self.owner])
        self.assertEqual([event.metadata for event in events], [
            {"previous": "private", "visibility": "discoverable", "consent_wording": CONSENT_WORDING},
            {"previous": "discoverable", "visibility": "private", "consent_wording": None},
        ])

    def test_an_owner_reads_the_setting_and_its_text_and_nobody_else_does(self):
        record = self.proposal(visibility="discoverable")
        for user, expected in ((self.owner, ("discoverable", CONSENT_TEXT)), (self.adviser, (None, None)),
                               (self.rdco, (None, None))):
            self.client.force_authenticate(user)
            detail = self.client.get(reverse("record-detail", args=[record.pk])).data
            self.assertEqual((detail["proposal_visibility"], detail["visibility_consent"]), expected)
        self.client.force_authenticate(self.owner)
        thesis = self.client.get(reverse("record-detail", args=[self.proposal(kind="Thesis / Research").pk])).data
        self.assertIsNone(thesis["proposal_visibility"])


class PrivacyActTests(DiscoverableBase):
    def test_accepting_the_data_privacy_act_is_not_this_consent(self):
        record = self.proposal(dpa_accepted_at=timezone.now(), dpa_accepted_by=self.owner, ai_consent=True)
        self.assertEqual(record.proposal_visibility, "private")
        self.assertEqual(self.ids(), set())

    def test_this_consent_is_not_the_data_privacy_act_or_the_ai_answer(self):
        record = self.proposal()
        self.set(self.owner, record)
        record.refresh_from_db()
        self.assertEqual((record.dpa_accepted_at, record.dpa_accepted_by, record.ai_consent), (None, None, None))


class ProposalsSectionTests(DiscoverableBase):
    def test_a_card_is_exactly_the_summary(self):
        record = self.proposal(visibility="discoverable", is_ip=True)
        [card] = self.cards()
        self.assertEqual(set(card), CARD)
        self.assertEqual(dict(card), {
            "id": record.pk, "title": "Flood forecast", "abstract": "We forecast river floods.",
            "classification_name": "Rivers IR-1453", "authors": ["Ana Reyes"], "pipeline_status": "in_review",
            "status_label": "Proposal · In development — not institutionally approved research",
        })

    def test_only_discoverable_proposals_in_review_are_listed(self):
        shown = self.proposal(visibility="discoverable")
        self.proposal("Private")
        self.proposal("A thesis", kind=RecordTypeName.THESIS_RESEARCH, visibility="discoverable")
        self.proposal("Deleted", visibility="discoverable", is_deleted=True)
        for status in PipelineStatus.values:
            if status != PipelineStatus.IN_REVIEW:
                self.proposal(status, status=status, visibility="discoverable")
        self.assertEqual(self.ids(), {shown.pk})

    def test_the_card_goes_when_the_proposal_leaves_review(self):
        record = self.proposal(visibility="discoverable")
        for status in PipelineStatus.values:
            Record.objects.filter(pk=record.pk).update(pipeline_status=status)
            with self.subTest(status=status):
                self.assertEqual(self.ids(), {record.pk} if status == PipelineStatus.IN_REVIEW else set())

    def test_it_is_listed_before_its_embargo_is_released(self):
        """ADR-032 §8: IRIS users may see it; the AI may not (ADR-081)."""
        record = self.proposal(visibility="discoverable")
        self.assertTrue(record.is_embargoed)
        self.assertEqual(self.ids(), {record.pk})

    def test_search_by_word_and_area(self):
        flood = self.proposal(visibility="discoverable")
        clinic = self.proposal("Clinic queues", visibility="discoverable", classification=self.health)
        self.assertEqual(self.ids(search="clinic"), {clinic.pk})
        self.assertEqual(self.ids(search="floods"), {flood.pk, clinic.pk})
        self.assertEqual(self.ids(search="reyes"), {flood.pk, clinic.pk})
        self.assertEqual(self.ids(classification=self.rivers.pk), {flood.pk})
        self.assertEqual(self.ids(classification=f"{self.rivers.pk},{self.health.pk}"), {flood.pk, clinic.pk})
        self.assertEqual(self.ids(search="clinic", classification=self.rivers.pk), set())

    def test_no_filter_tells_a_stranger_about_an_ip_mark(self):
        marked = self.proposal(visibility="discoverable", is_ip=True)
        self.assertEqual(self.ids(is_ip="false"), {marked.pk})

    def test_it_needs_a_signed_in_user(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(PROPOSALS).status_code, 401)

    def test_listing_does_not_cost_a_query_per_card(self):
        self.proposal(visibility="discoverable")
        self.cards()
        with self.assertNumQueries(3):
            self.cards()
        for number in range(5):
            self.proposal(f"Proposal {number}", visibility="discoverable")
        with self.assertNumQueries(3):
            self.assertEqual(len(self.cards()), 6)


class StillShutTests(DiscoverableBase):
    def test_a_stranger_still_cannot_open_it(self):
        record = self.proposal(visibility="discoverable")
        self.assertEqual(self.ids(), {record.pk})
        self.client.force_authenticate(self.stranger)
        for name in ("record-detail", "record-manuscript", "record-tracker", "record-first-page",
                     "record-figures", "record-version-text", "record-comments"):
            args = [record.pk, 1] if name == "record-version-text" else [record.pk]
            with self.subTest(route=name):
                self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 404)
        self.assertNotIn(record, Record.objects.visible_to(self.stranger))
        self.assertNotIn(record, Record.objects.publicly_visible())

    def test_discover_and_its_filters_do_not_list_it(self):
        self.proposal(visibility="discoverable")
        self.client.force_authenticate(self.stranger)
        self.assertEqual(self.client.get(reverse("record-list")).data["count"], 0)
