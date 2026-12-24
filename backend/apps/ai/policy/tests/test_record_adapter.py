"""Mapping a Record onto the policy's inputs, against stubs; real rows are elsewhere."""

import pytest

from apps.ai.policy.records import decision_for_record, inputs_for_record
from core.enums import EmbargoState, PipelineStatus


class _Record:
    """The attributes the adapter reads, and nothing else."""

    def __init__(self, *, is_ip=False, ip_released=False, ai_consent=True,
                 embargo_state=EmbargoState.RELEASED, pipeline_status=PipelineStatus.PUBLISHED,
                 is_deleted=False):
        self.pipeline_status = pipeline_status
        self.is_deleted = is_deleted
        self.is_ip = is_ip
        self.ip_released = ip_released
        self.ai_consent = ai_consent
        self.embargo_state = embargo_state


class RecordAdapterTests:
    def test_it_reads_the_ip_flag(self):
        assert inputs_for_record(_Record(is_ip=True)).is_ip is True
        assert inputs_for_record(_Record(is_ip=False)).is_ip is False

    def test_it_reads_ktto_s_release_of_the_mark(self):
        assert inputs_for_record(_Record(is_ip=True, ip_released=True)).ip_released is True
        assert inputs_for_record(_Record(is_ip=True)).ip_released is False

    @pytest.mark.parametrize(("stored", "given"), [(True, True), (False, False), (None, False)])
    def test_consent_is_the_answer_the_paper_keeps(self, stored, given):
        """`ai_consent`, not `dpa_accepted`: only True is consent."""
        assert inputs_for_record(_Record(ai_consent=stored)).consent_given is given

    @pytest.mark.parametrize("state", list(EmbargoState))
    def test_it_hands_over_the_embargo_state(self, state):
        assert inputs_for_record(_Record(embargo_state=state)).embargo is state

    @pytest.mark.parametrize("status", list(PipelineStatus))
    def test_only_a_published_paper_is_published(self, status):
        """What Discover lists (IR-1252, ADR-052 as amended 2026-11-21)."""
        published = inputs_for_record(_Record(pipeline_status=status)).published
        assert published is (status == PipelineStatus.PUBLISHED)

    def test_a_deleted_paper_is_not_published(self):
        assert inputs_for_record(_Record(is_deleted=True)).published is False

    def test_the_verdict_is_the_policy_applied_to_those_inputs(self):
        assert decision_for_record(_Record()).allowed is True
        assert decision_for_record(_Record(embargo_state=EmbargoState.ACTIVE)).allowed is False
