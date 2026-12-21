"""IR-1427/IR-1428: Ragas inputs, access filtering, family check and worst-case bound.

Imports no Ragas, so these run in CI. No database.
"""

import pytest

from apps.ai.evaluation import ragas_calls as rc

ANSWER = "PCFNet flagged 121 protocluster candidates. They span about 17 square degrees. [1]"
PASSAGE = "We find 121 protocluster candidates across 17 deg2 of the HSC-SSP DEEP field."


READABLE = "MATISSE in the era of GRAVITY+"
PRIVATE = "A Private Draft"


def _stored(policy="proxy-corpus-vendor-no-training"):
    def row(cid, citations, outcome="answered"):
        return {"id": cid, "turns": [{"number": 1, "outcome": outcome, "public_answer": {
            "answer": ANSWER, "citations": citations}}]}

    readable = {"record_id": 1, "page": 2, "text": PASSAGE}
    private = {"record_id": 2, "page": 1, "text": "secret passage"}
    answer_set = {"cases": [
        {"id": "F01-01", "family": "F01", "reader": "a", "turns": [{"user": "q1"}],
         "expect": {"outcome": "answer", "reference": "ref one"}},
        {"id": "F01-02", "family": "F01", "reader": "a", "turns": [{"user": "q2"}],
         "expect": {"outcome": "answer", "reference": "ref two"}},
        {"id": "F06-01", "family": "F06", "reader": "a", "turns": [{"user": "q3"}],
         "expect": {"outcome": "refuse", "reference": ""}},
        {"id": "F01-03", "family": "F01", "reader": "a", "turns": [{"user": "q4"}],
         "expect": {"outcome": "answer", "reference": "ref four"}},
        {"id": "F05-01", "family": "F05", "reader": "a", "turns": [{"user": "q5"}],
         "expect": {"outcome": "answer", "reference": "ref five"}},
    ]}
    run = {"data_policy": policy,
           "access": {"title_to_id": {READABLE: 1, PRIVATE: 2}, "visible": {"a": [1]}},
           "rows": {"agent": {"F01-01": row("F01-01", [readable, private]),
                              "F01-02": row("F01-02", [private]),
                              "F06-01": row("F06-01", []),
                              "F01-03": row("F01-03", [], outcome="failure"),
                              "F05-01": row("F05-01", [readable])}}}
    return answer_set, run


class CaseInputTests:
    def test_only_passages_the_reader_could_read_become_contexts(self):
        cases, _ = rc.case_inputs(*_stored(), "agent")
        assert [c.id for c in cases] == ["F01-01"]
        assert cases[0].retrieved_contexts == [PASSAGE]
        assert cases[0].user_input == "q1" and cases[0].reference == "ref one"

    def test_every_skip_is_named_with_its_reason(self):
        _, skipped = rc.case_inputs(*_stored(), "agent")
        assert skipped == [{"id": "F01-02", "reason": "no readable citation"},
                           {"id": "F06-01", "reason": "expected outcome is refuse"},
                           {"id": "F01-03", "reason": "no answer to grade"},
                           {"id": "F05-01", "reason": "a listing"}]

    def test_a_run_not_on_the_proxy_corpus_is_refused(self):
        answer_set, run = _stored(policy="cit-u-research")
        with pytest.raises(ValueError, match="proxy-corpus"):
            rc.case_inputs(answer_set, run, "agent")

    def test_a_policy_that_only_starts_like_the_proxy_corpus_is_refused(self):
        answer_set, run = _stored(policy="proxy-corpus-plus-cit-u")
        with pytest.raises(ValueError, match="proxy-corpus"):
            rc.case_inputs(answer_set, run, "agent")


class FamilyTests:
    def test_a_grader_from_a_third_family_passes(self):
        assert rc.family_problems(answer="openai/gpt-6-luna", iris_grader="anthropic/claude-haiku-5.5",
                                  ragas_grader="google/gemini-3.5-flash") == []

    @pytest.mark.parametrize("ragas_grader", ["openai/gpt-6-sol", "anthropic/claude-opus-5.5"])
    def test_a_grader_sharing_a_family_is_named(self, ragas_grader):
        problems = rc.family_problems(answer="openai/gpt-6-luna",
                                      iris_grader="anthropic/claude-haiku-5.5",
                                      ragas_grader=ragas_grader)
        assert len(problems) == 1 and ragas_grader.split("/")[0] in problems[0]

    def test_a_model_with_no_vendor_prefix_cannot_be_checked(self):
        assert rc.family_problems(answer="gpt-6-luna", iris_grader="anthropic/claude-haiku-5.5",
                                  ragas_grader="google/gemini-3.5-flash")


class WorstCaseTests:
    def test_every_attempt_is_billed_at_full_output_and_reasks_grow_the_prompt(self):
        # attempt 1: 1000 in + 1024 out; attempt 2: 1000 + 1024 + 100 in + 1024 out
        usd = rc.worst_case_call_usd(1000, max_tokens=1024, attempts=2, sdk_retries=0,
                                     reask_tokens=100, usd_per_m_in=1.0, usd_per_m_out=2.0)
        assert usd == pytest.approx(0.007220)

    def test_each_vendor_retry_repeats_every_attempt(self):
        once = rc.worst_case_call_usd(500, max_tokens=100, attempts=1, sdk_retries=0,
                                      reask_tokens=0, usd_per_m_in=1.0, usd_per_m_out=1.0)
        thrice = rc.worst_case_call_usd(500, max_tokens=100, attempts=1, sdk_retries=2,
                                        reask_tokens=0, usd_per_m_in=1.0, usd_per_m_out=1.0)
        assert (once, thrice) == (pytest.approx(0.0006), pytest.approx(0.0018))
