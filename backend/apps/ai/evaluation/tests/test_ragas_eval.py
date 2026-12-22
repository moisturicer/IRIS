"""IR-1428: the Ragas lock, the dry-run estimate and the report. No Ragas, no database."""

import math

import pytest

from apps.ai.evaluation import ragas_eval

MARKS = {"faithfulness": 0.8, "factual_correctness": 0.5}


def _lock(**overrides):
    args = {"ragas_version": "0.4.4", "grader_model": "deepseek/deepseek-v4.1-flash",
            "prompt_sha256": "p" * 64, "pass_marks": MARKS, "structured_output": "json_schema"}
    return ragas_eval.make_lock(**{**args, **overrides})


def _check(lock, **overrides):
    args = {"ragas_version": "0.4.4", "grader_model": "deepseek/deepseek-v4.1-flash",
            "prompt_sha256": "p" * 64}
    return ragas_eval.check_lock(lock, **{**args, **overrides})


class LockTests:
    def test_a_lock_checked_against_what_froze_it_passes(self):
        assert _check(_lock()) == []

    def test_the_lock_pins_metrics_modes_and_pass_marks(self):
        lock = _lock()
        assert lock["metrics"]["factual_correctness"]["mode"] == "f1"
        assert lock["pass_marks"] == MARKS
        assert lock["structured_output"] == "json_schema"

    @pytest.mark.parametrize("field,value,named", [
        ("ragas_version", "0.4.5", "Ragas"),
        ("grader_model", "qwen/qwen3.8-flash", "grader model"),
        ("prompt_sha256", "q" * 64, "prompt"),
    ])
    def test_a_mismatch_refuses(self, field, value, named):
        problems = _check(_lock(), **{field: value})
        assert len(problems) == 1 and named in problems[0]

    def test_an_edited_pass_mark_refuses(self):
        lock = _lock()
        lock["pass_marks"]["faithfulness"] = 0.1
        assert any("edited" in p for p in _check(lock))

    def test_a_pass_mark_for_each_graded_metric_is_required(self):
        with pytest.raises(ValueError, match="factual_correctness"):
            _lock(pass_marks={"faithfulness": 0.8})

    @pytest.mark.parametrize("mark", [-0.1, 1.5, "high"])
    def test_a_pass_mark_outside_zero_to_one_is_refused(self, mark):
        with pytest.raises(ValueError, match="between 0 and 1"):
            _lock(pass_marks={**MARKS, "faithfulness": mark})

    def test_an_unknown_structured_output_mode_is_refused(self):
        with pytest.raises(ValueError, match="structured output"):
            _lock(structured_output="xml")

    def test_context_recall_is_a_diagnostic_with_no_pass_mark(self):
        lock = _lock(diagnostics=("context_recall",))
        assert ragas_eval.metric_names(lock) == ("faithfulness", "factual_correctness", "context_recall")
        assert "context_recall" not in lock["pass_marks"]


def _measurements():
    step = {"prompt_mean": 1000.0, "prompt_max": 2000, "completion_mean": 100.0,
            "completion_max": 200}
    names = ["faithfulness:statements", "faithfulness:verdicts", "factual:claims(answer)",
             "factual:verdicts(vs reference)", "factual:claims(reference)",
             "factual:verdicts(vs answer)"]
    return {"reask_tokens": 0, "modes": {"json_schema": {"steps": {n: dict(step) for n in names}}}}


class EstimateTests:
    def test_calls_and_tokens_scale_with_cases(self):
        est = ragas_eval.estimate(10, _lock(), _measurements())
        assert est["calls_per_case"] == 6
        assert est["expected_calls"] == 60
        # recommended settings: one reask, two vendor retries -> 2 x 3 requests per call
        assert est["worst_case_requests"] == 360
        assert est["expected_input_tokens"] == 60_000
        assert est["expected_output_tokens"] == 6_000

    def test_cost_needs_prices_and_is_unpriced_without(self):
        assert ragas_eval.estimate(1, _lock(), _measurements())["worst_case_usd"] is None

    def test_worst_case_bills_every_attempt_at_full_output(self):
        lock = _lock(max_tokens=1000)
        est = ragas_eval.estimate(1, lock, _measurements(), usd_per_m_in=1.0, usd_per_m_out=1.0)
        # six calls at $1/M, two attempts (one reask), failed HTTP unbilled:
        # attempt 1: 3000 in + 1000 out; attempt 2 resends the refused reply: 4000 in + 1000 out
        assert est["worst_case_usd"] == pytest.approx(6 * 9000 / 1e6)
        assert est["expected_usd"] == pytest.approx(6 * 1100 / 1e6)

    def test_context_recall_is_counted_and_priced_like_the_faithfulness_check(self):
        lock = _lock(diagnostics=("context_recall",))
        est = ragas_eval.estimate(1, lock, _measurements(), usd_per_m_in=1.0, usd_per_m_out=1.0)
        assert est["calls_per_case"] == 7
        assert any("context_recall" in note for note in est["notes"])

    def test_a_mode_the_spike_did_not_measure_is_refused(self):
        with pytest.raises(ValueError, match="json"):
            ragas_eval.estimate(1, _lock(structured_output="json"), _measurements())


def _result(cid, family, faith, fact, error=None):
    out = {"id": cid, "family": family, "scores": {}, "errors": {}}
    for name, value in (("faithfulness", faith), ("factual_correctness", fact)):
        if value is None:
            out["errors"][name] = error or "failed"
        else:
            out["scores"][name] = value
    return out


class VerdictTests:
    def test_a_case_passes_only_when_every_graded_metric_meets_its_mark(self):
        judged = ragas_eval.judge([_result("F01-01", "F01", 0.9, 0.5),
                            _result("F01-02", "F01", 0.9, 0.4),
                            _result("F02-01", "F02", 0.7, 0.9)], _lock())
        assert [c["ragas_pass"] for c in judged] == [True, False, False]
        assert judged[1]["passes"] == {"faithfulness": True, "factual_correctness": False}

    def test_a_metric_that_failed_or_scored_nan_is_not_a_pass(self):
        judged = ragas_eval.judge([_result("F01-01", "F01", 0.9, None),
                            _result("F01-02", "F01", math.nan, 0.9)], _lock())
        assert [c["ragas_pass"] for c in judged] == [False, False]
        assert judged[0]["passes"]["factual_correctness"] is None
        assert judged[1]["scores"]["faithfulness"] is None


class SummaryTests:
    def _summary(self):
        judged = ragas_eval.judge([_result("F01-01", "F01", 1.0, 0.5),
                            _result("F01-02", "F01", 0.5, 0.5),
                            _result("F02-01", "F02", 1.0, None)], _lock())
        return ragas_eval.summarize(judged, _lock())

    def test_overall_and_each_family_carry_means_and_pass_rates(self):
        s = self._summary()
        assert s["overall"]["cases"] == 3
        assert s["overall"]["mean"]["faithfulness"] == pytest.approx(2.5 / 3)
        assert s["overall"]["mean"]["factual_correctness"] == pytest.approx(0.5)
        assert s["overall"]["pass_rate"]["faithfulness"] == pytest.approx(2 / 3)
        assert s["overall"]["ragas_pass"] == 1
        assert s["overall"]["grading_failures"] == 1
        assert s["families"]["F01"]["cases"] == 2
        assert s["families"]["F02"]["ragas_pass"] == 0

    def test_the_pass_rate_carries_a_wilson_interval(self):
        low, high = self._summary()["overall"]["ragas_pass_wilson"]
        assert 0 < low < 1 / 3 < high < 1

    def test_the_markdown_names_skips_and_the_proxy_caveat(self):
        report = {"source_run": "a18a1698", "set_id": "answer-quality-v2", "engine": "agent",
                  "lock": _lock(), "summary": self._summary(),
                  "skipped": [{"id": "F05-01", "reason": "a listing"}],
                  "not_scored": ["F09-01"], "stopped": "call cap 3 reached",
                  "calls": {"sent": 3}}
        md = ragas_eval.render_markdown(report)
        assert "F05-01" in md and "a listing" in md
        assert "call cap 3 reached" in md and "F09-01" in md
        assert "\n| F01 " in md and "\n| overall | 3 |" in md
        assert "never a finding about CIT-U research" in md


class RejudgeTests:
    def _report(self, **extra):
        lock = _lock()
        judged = ragas_eval.judge([_result("q1", "figure", 0.9, 0.6)], lock)
        return {"lock": lock, "cases": judged, "part": "development",
                "summary": ragas_eval.summarize(judged, lock), **extra}

    def test_new_pass_marks_apply_to_stored_scores(self):
        report = self._report()
        stricter = _lock(pass_marks={"faithfulness": 0.95, "factual_correctness": 0.5})
        again = ragas_eval.rejudge(report, stricter)
        assert again["lock"] == stricter
        assert again["cases"][0]["scores"] == report["cases"][0]["scores"]
        assert again["cases"][0]["passes"] == {"faithfulness": False, "factual_correctness": True}
        assert again["summary"]["overall"]["ragas_pass"] == 0

    def test_anything_but_the_marks_needs_scoring_again(self):
        with pytest.raises(ValueError, match="grader_model"):
            ragas_eval.rejudge(self._report(), _lock(grader_model="google/other"))

    def test_held_out_scores_are_never_rejudged(self):
        with pytest.raises(ValueError, match="held-out"):
            ragas_eval.rejudge(self._report(part="held_out"), _lock())

    def test_an_edited_lock_is_refused(self):
        with pytest.raises(ValueError, match="edited"):
            ragas_eval.rejudge(self._report(), {**_lock(), "max_tokens": 1})
