"""UniLink's one exception to the disclosure gate, and that nothing else shares it (ADR-081, IR-1453).

Real rows, the shipped gates and fake vendors. Each condition is taken away in
turn, in Python and in SQL, so neither copy of the rule can drift. Then an open
Proposal is put to every other AI feature as its own owner, who may read it: a
refusal there is the gate's, not visibility's.
"""

from dataclasses import replace
from itertools import product

import pytest
from django.contrib.auth.models import AnonymousUser
from django.urls import reverse
from django.utils import timezone

from apps.ai.composition import CompositionRoot, use_composition_root
from apps.ai.extraction.gate import NotDisclosed, reading, require_disclosure
from apps.ai.grants.reads import open_proposals, research_records
from apps.ai.indexing import embed_active_chunk_set, embed_record_summary
from apps.ai.models import PaperBrief, RecordOverview
from apps.ai.models.chunk import ChunkEmbedding
from apps.ai.models.embedding import RecordEmbedding, RecordSpaceEmbedding
from apps.ai.policy import (
    OpenProposalInputs, ProposalReason, Reason, decision_for_proposal, decision_for_record, inputs_for_proposal,
    may_read_open_proposal,
)
from apps.ai.providers.fakes import DeterministicEmbeddingProvider, ScriptedLLM, ScriptedReranker
from apps.records.models import Record, RecordType
from core.enums import EmbargoState, PipelineStatus, ProposalVisibility, RecordTypeName

from .corpus import DIMENSIONS, FLOOD_TEXT, make_record, make_user
from .test_ai_disclosure_reads_db import runtime_ids

OPEN = OpenProposalInputs(
    in_review=True, discoverable=True, embargo=EmbargoState.RELEASED, ip_clear=True, consent_given=True,
)
CLOSED = {
    "in_review": (False, ProposalReason.NOT_IN_REVIEW),
    "discoverable": (False, ProposalReason.NOT_DISCOVERABLE),
    "embargo": (EmbargoState.ACTIVE, ProposalReason.NOT_RELEASED),
    "ip_clear": (False, ProposalReason.UNRELEASED_IP),
    "consent_given": (False, ProposalReason.NO_CONSENT),
}


class TestTheRuleOnValues:
    def test_every_condition_met_allows(self):
        assert may_read_open_proposal(OPEN).allowed is True

    def test_nothing_known_refuses_for_every_reason(self):
        decision = may_read_open_proposal(OpenProposalInputs())
        assert not decision
        assert set(decision.reasons) == set(ProposalReason)

    @pytest.mark.parametrize("name", CLOSED)
    def test_each_condition_alone_refuses(self, name):
        value, reason = CLOSED[name]
        for refused in (value, None):
            decision = may_read_open_proposal(replace(OPEN, **{name: refused}))
            assert (decision.allowed, decision.reasons) == (False, (reason,))


def a_proposal(*, kind=RecordTypeName.PROPOSAL, released=True, **fields):
    values = {
        "title": "Flood forecast", "abstract": "We forecast river floods.", "ai_consent": True,
        "pipeline_status": PipelineStatus.IN_REVIEW, "proposal_visibility": ProposalVisibility.DISCOVERABLE,
        "record_type": RecordType.objects.get_or_create(name=kind)[0] if kind else None,
        "is_embargoed": not released, "embargo_released_at": timezone.now() if released else None,
    }
    return Record.objects.create(**{**values, **fields})


@pytest.mark.db_required
@pytest.mark.django_db
class TestTheRuleOnRows:
    @pytest.fixture
    def user(self):
        return make_user("unilink-reader@iris.test")

    def listed(self, user, record):
        """The rule in SQL, checked against the rule in Python on the same row."""
        record = Record.objects.with_deleted().get(pk=record.pk)
        found = open_proposals(user).filter(pk=record.pk).exists()
        assert found is decision_for_proposal(record).allowed
        return found

    def test_an_open_proposal_is_read(self, user):
        assert self.listed(user, a_proposal())
        assert self.listed(user, a_proposal(is_ip=True, ip_released_at=timezone.now()))

    @pytest.mark.parametrize("change, reason", [
        ({"is_deleted": True}, ProposalReason.NOT_IN_REVIEW),
        ({"kind": RecordTypeName.THESIS_RESEARCH}, ProposalReason.NOT_IN_REVIEW),
        ({"kind": RecordTypeName.PROJECT}, ProposalReason.NOT_IN_REVIEW),
        ({"kind": None}, ProposalReason.NOT_IN_REVIEW),
        ({"proposal_visibility": "private"}, ProposalReason.NOT_DISCOVERABLE),
        ({"released": False}, ProposalReason.NOT_RELEASED),
        ({"is_ip": True}, ProposalReason.UNRELEASED_IP),
        ({"ai_consent": False}, ProposalReason.NO_CONSENT),
        ({"ai_consent": None}, ProposalReason.NO_CONSENT),
    ])
    def test_each_condition_taken_away_refuses(self, user, change, reason):
        record = a_proposal(**change)
        assert not self.listed(user, record)
        assert decision_for_proposal(record).reasons == (reason,)

    @pytest.mark.parametrize("status", [s for s in PipelineStatus if s != PipelineStatus.IN_REVIEW])
    def test_only_while_in_review(self, user, status):
        """Published included: a published paper is the other gate's to allow."""
        assert not self.listed(user, a_proposal(pipeline_status=status))

    def test_the_two_copies_of_the_rule_agree_on_every_combination(self, user):
        now = timezone.now()
        found = 0
        for status, visible, released, ip, consent in product(
            (PipelineStatus.IN_REVIEW, PipelineStatus.APPROVED), ("private", "discoverable"), (True, False),
            ({}, {"is_ip": True}, {"is_ip": True, "ip_released_at": now}), (True, False, None),
        ):
            found += self.listed(user, a_proposal(
                pipeline_status=status, proposal_visibility=visible, released=released, ai_consent=consent, **ip,
            ))
        assert found == 2  # no mark, and a released mark

    def test_a_condition_that_stops_holding_closes_it_at_once(self, user):
        record = a_proposal()
        assert self.listed(user, record)
        Record.objects.filter(pk=record.pk).update(is_embargoed=True, embargo_released_at=None)
        assert not self.listed(user, record)

    def test_nobody_signed_out_or_deactivated_reads_one(self, user):
        a_proposal()
        user.is_active = False
        assert not open_proposals(user).exists()
        assert not open_proposals(AnonymousUser()).exists()
        assert not open_proposals(None).exists()

    def test_the_privacy_act_acceptance_is_not_the_ai_answer(self):
        record = a_proposal(ai_consent=None, dpa_accepted_at=timezone.now())
        assert inputs_for_proposal(record).consent_given is False

    def test_it_is_not_what_ask_iris_reads(self, user):
        record = a_proposal()
        assert not research_records(user).filter(pk=record.pk).exists()
        decision = decision_for_record(record)
        assert (decision.allowed, decision.reasons) == (False, (Reason.UNPUBLISHED,))


# --- Every other AI feature still refuses an open Proposal ---------------------------

class _RecordingEmbedder(DeterministicEmbeddingProvider):
    def __init__(self):
        super().__init__(dimensions=DIMENSIONS)
        self.sent = []

    def embed_documents(self, texts):
        self.sent.extend(texts)
        return super().embed_documents(texts)

    def embed_document_chunks(self, documents):
        self.sent.extend(text for document in documents for text in document)
        return super().embed_document_chunks(documents)


def _as_stored(owner, embedder, space, *, published):
    """An open Proposal with a read manuscript. `published` is the control paper."""
    record = make_record(title="Published" if published else "Open", text=FLOOD_TEXT, embedder=embedder,
                         space=space, owner=owner)
    Record.objects.filter(pk=record.pk).update(
        record_type=RecordType.objects.get_or_create(name=RecordTypeName.PROPOSAL)[0],
        pipeline_status=PipelineStatus.PUBLISHED if published else PipelineStatus.IN_REVIEW,
        proposal_visibility="discoverable", ai_consent=True, is_embargoed=False, embargo_released_at=timezone.now(),
    )
    record.refresh_from_db()
    assert decision_for_proposal(record).allowed is not published
    return record


@pytest.fixture
def owner(db):
    return make_user("open-owner@iris.test")


@pytest.mark.db_required
@pytest.mark.django_db
class TestOtherFeaturesStillRefuse:
    @pytest.fixture(autouse=True)
    def queued(self, monkeypatch, settings):
        settings.AI_PAPER_BRIEFS_ENABLED = True
        sent = []
        monkeypatch.setattr("apps.ai.overview.service._enqueue_overview", lambda *args: sent.append(args))
        monkeypatch.setattr("apps.ai.tasks.generate_paper_brief.delay", lambda *args: sent.append(args))
        return sent

    @pytest.fixture
    def papers(self, owner, embedder, space):
        return {published: _as_stored(owner, embedder, space, published=published) for published in (False, True)}

    def test_the_ai_overview(self, papers, owner, embedder, client_for, queued, django_capture_on_commit_callbacks):
        llm = ScriptedLLM(reply="unused")
        states = {}
        with use_composition_root(CompositionRoot(embedder=embedder, reranker=ScriptedReranker(), llm=llm)):
            for published, record in papers.items():
                with django_capture_on_commit_callbacks(execute=True):
                    response = client_for(owner).get(reverse("ai-record-overview", args=[record.pk]))
                states[published] = (response.status_code, response.json()["state"], len(queued))
        assert states == {False: (200, "unavailable", 0), True: (200, "generating", 1)}
        assert not RecordOverview.objects.filter(record=papers[False]).exists()
        assert llm.calls == []

    def test_paper_briefs(self, papers, owner, embedder, client_for, queued):
        with use_composition_root(CompositionRoot(embedder=embedder, reranker=ScriptedReranker(),
                                                  llm=ScriptedLLM(reply="unused"))):
            response = client_for(owner).post(reverse("ai-paper-brief", args=[papers[False].pk]), {}, format="json")
        assert response.json() == {"state": "unavailable", "brief": None, "reason": "disclosure_or_access"}
        assert queued == []
        assert not PaperBrief.objects.filter(record=papers[False]).exists()

    def test_the_third_party_pdf_reader(self, papers):
        with reading(papers[True].pk):
            require_disclosure()
        with reading(papers[False].pk), pytest.raises(NotDisclosed):
            require_disclosure()

    def test_search_indexing(self, papers):
        ChunkEmbedding.objects.all().delete()  # or nothing is owed, and nothing would be sent anyway
        RecordEmbedding.objects.all().delete()
        RecordSpaceEmbedding.objects.all().delete()
        refused, allowed = _RecordingEmbedder(), _RecordingEmbedder()
        for embed in (embed_record_summary, embed_active_chunk_set):
            assert embed(papers[False].pk, provider=refused).refused
            assert not embed(papers[True].pk, provider=allowed).refused
        assert refused.sent == []
        assert FLOOD_TEXT in allowed.sent


@pytest.mark.db_required
@pytest.mark.django_db(transaction=True)
class TestTheAiRuntimeStillRefuses:
    """Ask IRIS and Paper Chat read through PostgreSQL's policy, as `iris_ai_runtime`."""

    def test_ask_iris_and_paper_chat(self, grant_db, owner, embedder, space):
        opened = _as_stored(owner, embedder, space, published=False)
        published = _as_stored(owner, embedder, space, published=True)
        assert runtime_ids(owner) == {published.pk}
        assert runtime_ids(owner, opened.pk) == set()
        assert runtime_ids(owner, published.pk) == {published.pk}
