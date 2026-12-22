"""IR-1429: grader agreement and the ADR-079 §11 headline check. Pure, no database."""

import pytest

from apps.ai.evaluation import grader_agreement as ga
from apps.ai.evaluation import two_graders


def test_spearman_averages_tied_ranks():
    # y ranks 1, 2, 3.5, 5, 3.5: rho = 8 / sqrt(10 * 9.5)
    assert ga.spearman([1, 2, 3, 4, 5], [5, 6, 7, 8, 7]) == pytest.approx(0.82078, abs=1e-5)


def test_spearman_is_undefined_for_a_constant_side_or_too_few_pairs():
    assert ga.spearman([1, 2, 3], [1, 1, 1]) is None
    assert ga.spearman([1], [2]) is None


def test_spearman_of_a_reversed_order_is_minus_one():
    assert ga.spearman([1, 2, 3, 4], [9, 7, 5, 1]) == pytest.approx(-1.0)


def test_cohen_kappa_on_a_worked_example():
    a = [True, True, False, False, True, False, True, True]
    b = [True, False, False, False, True, True, True, True]
    # observed 6/8, chance (25 + 9) / 64
    assert ga.cohen_kappa(a, b) == pytest.approx(0.46667, abs=1e-5)


def test_cohen_kappa_is_undefined_when_chance_agreement_is_certain():
    assert ga.cohen_kappa([True, True], [True, True]) is None


def test_bootstrap_ci_is_seeded_and_brackets_the_estimate():
    pairs = [(x, x + (x % 3)) for x in range(30)]
    first = ga.bootstrap_ci(pairs, lambda ps: ga.spearman(*zip(*ps)), resamples=500, seed=7)
    again = ga.bootstrap_ci(pairs, lambda ps: ga.spearman(*zip(*ps)), resamples=500, seed=7)
    assert first == again
    estimate = ga.spearman(*zip(*pairs))
    assert first["low"] <= estimate <= first["high"]
    assert first["resamples"] == 500 and first["undefined"] == 0


def test_bootstrap_ci_counts_undefined_resamples_and_gives_none_when_all_are():
    ci = ga.bootstrap_ci([(1, 1), (1, 1)], lambda ps: ga.spearman(*zip(*ps)), resamples=50)
    assert ci == {"low": None, "high": None, "level": 0.95, "resamples": 50, "undefined": 50,
                  "seed": 0}


# -- grader agreement -----------------------------------------------------------

def _iris(cid, family, correctness, support, outcome="answer", grade_missing=False):
    return {"id": cid, "family": family, "expected_outcome": outcome,
            "correctness": correctness, "support": support, "grade_missing": grade_missing}


def _ragas(cid, family, faithfulness, factual):
    scores = {"faithfulness": faithfulness, "factual_correctness": factual}
    passes = {"faithfulness": None if faithfulness is None else faithfulness >= 0.8,
              "factual_correctness": None if factual is None else factual >= 0.5}
    return {"id": cid, "family": family, "scores": scores, "passes": passes}


def _runs():
    answer = {"run_id": "a18a1698-run", "scores": {"agent": [
        _iris("c1", "F01", 1.0, 1.0), _iris("c2", "F01", 0.5, 0.5),
        _iris("c3", "F02", 0.0, 1.0), _iris("c4", "F02", 1.0, 0.0),
        _iris("c5", "F03", 1.0, 1.0), _iris("c6", "F10", 1.0, None, outcome="refuse")]}}
    ragas = {"schema": "ragas-run-1", "source_run": "a18a1698-run", "engine": "agent",
             "lock": {"pass_marks": {"faithfulness": 0.8, "factual_correctness": 0.5}},
             "skipped": [{"id": "c6", "reason": "expected outcome is refuse"}],
             "not_scored": [],
             "cases": [_ragas("c1", "F01", 1.0, 0.9), _ragas("c2", "F01", 0.6, 0.7),
                       _ragas("c3", "F02", 0.9, 0.1), _ragas("c4", "F02", 0.2, 0.3),
                       _ragas("c5", "F03", 0.95, None)]}
    return answer, ragas


def _pair(report, iris):
    return next(p for p in report["pairs"] if p["iris"] == iris)


def test_correctness_pair_lists_each_disagreement_by_case_and_family():
    report = ga.agreement(*_runs(), resamples=200)
    pair = _pair(report, "correctness")
    assert pair["ragas"] == "factual_correctness" and pair["ragas_pass_mark"] == 0.5
    assert pair["n"] == 4
    assert pair["kappa"] == pytest.approx(0.0)
    assert pair["spearman"] == pytest.approx(0.63246, abs=1e-5)
    assert [(d["id"], d["family"], d["iris_pass"], d["ragas_pass"])
            for d in pair["disagreements"]] == [("c2", "F01", False, True),
                                                ("c4", "F02", True, False)]
    assert pair["counts"] == {"both_pass": 1, "both_fail": 1, "iris_only": 1, "ragas_only": 1}


def test_a_case_either_grader_left_unscored_is_named_not_counted():
    pair = _pair(ga.agreement(*_runs(), resamples=50), "correctness")
    assert {(c["id"], c["reason"]) for c in pair["not_comparable"]} == {
        ("c5", "Ragas gave no score"), ("c6", "expected outcome is refuse")}


def test_support_pair_agrees_fully():
    pair = _pair(ga.agreement(*_runs(), resamples=50), "support")
    assert pair["ragas"] == "faithfulness" and pair["n"] == 5
    assert pair["kappa"] == pytest.approx(1.0)
    assert pair["spearman"] == pytest.approx(0.89443, abs=1e-5)
    assert pair["disagreements"] == []


def test_families_report_their_own_n():
    pair = _pair(ga.agreement(*_runs(), resamples=50), "correctness")
    assert {f: m["n"] for f, m in pair["families"].items()} == {"F01": 2, "F02": 2}
    assert pair["families"]["F01"]["agreement"] == pytest.approx(0.5)


def test_iris_pass_marks_are_the_ones_ir_1432_freezes():
    report = ga.agreement(*_runs(), resamples=5)
    assert report["iris_pass_marks"] == {"support": two_graders.IRIS_PASS["supported"],
                                         "correctness": two_graders.IRIS_PASS["correct"]}
    assert [p["iris_pass_mark"] for p in report["pairs"]] == [1.0, 1.0]


def _with(iris_case, ragas_case):
    answer, ragas = _runs()
    answer["scores"]["agent"].append(iris_case)
    ragas["cases"].append(ragas_case)
    return answer, ragas


def test_an_answer_with_no_claims_counts_as_unsupported():
    runs = _with(_iris("c7", "F01", 1.0, None), _ragas("c7", "F01", 0.9, 0.9))
    pair = _pair(ga.agreement(*runs, resamples=5), "support")
    assert pair["n"] == 6
    assert [(d["id"], d["iris_score"], d["iris_pass"], d["ragas_pass"])
            for d in pair["disagreements"]] == [("c7", 0.0, False, True)]


def test_an_answer_iris_did_not_grade_is_not_compared():
    runs = _with(_iris("c7", "F01", None, None, grade_missing=True),
                 _ragas("c7", "F01", 0.9, 0.9))
    report = ga.agreement(*runs, resamples=5)
    for name in ("support", "correctness"):
        assert {"id": "c7", "family": "F01", "reason": "IRIS's grader did not grade it"} in \
            _pair(report, name)["not_comparable"]


def test_binding_refuses_a_ragas_run_of_another_answer_run():
    answer, ragas = _runs()
    assert ga.binding_problems(answer, "f" * 64, {**ragas, "source_run_file_sha256": "f" * 64}) == []
    problems = ga.binding_problems(answer, "f" * 64, {**ragas, "source_run": "other",
                                                      "source_run_file_sha256": "e" * 64})
    assert problems == ["the Ragas run scored run other, not a18a1698-run",
                        "the Ragas run scored a different copy of the answer run file"]


def test_binding_refuses_runs_with_no_run_id():
    answer, ragas = _runs()
    del answer["run_id"]
    ragas = {**ragas, "source_run": None, "source_run_file_sha256": "f"}
    assert ga.binding_problems(answer, "f", ragas) == ["the Ragas run scored run None, not None"]


def test_binding_refuses_a_file_that_is_not_a_ragas_run():
    answer, ragas = _runs()
    assert ga.binding_problems(answer, "f", {**ragas, "schema": "x",
                                             "source_run_file_sha256": "f"}) == [
        "the Ragas file is not a ragas-run-1 report"]


# -- headline check (ADR-079 §11) -------------------------------------------------

def _question(qid, fsr, ndcg):
    q = {"question_id": qid, "final_set_recall": fsr}
    return q if ndcg is None else {**q, "ranks": [1], "ndcg": ndcg}


def _retrieval(rows, label="with-reranking", k=10, name="graded-v1"):
    return {"schema": "retrieval-run-2", "runs": [{
        "question_set": {"name": name},
        "config": {"label": label, "retrieval_limit": k},
        "questions": [_question(*r) for r in rows]}]}


CORRECT = {"q1": 1.0, "q2": 0.0, "q3": 1.0, "q4": 0.5, "q5": 0.0, "q6": 1.0, "q8": 1.0}
SEARCH = [("q1", 1.0, 0.5), ("q2", 0.0, 0.6), ("q3", 1.0, 0.3), ("q4", 0.5, 1.0),
          ("q5", 0.0, 0.2), ("q7", 1.0, 1.0), ("q8", 1.0, None)]
# 24 questions: final-set recall follows correctness, nDCG runs against it.
WIDE_CORRECT = {f"w{i}": (0.0, 0.5, 1.0)[i % 3] for i in range(24)}
WIDE_SEARCH = [(f"w{i}", (0.0, 0.5, 1.0)[i % 3], (1.0, 0.6, 0.2)[i % 3] + i / 1000)
               for i in range(24)]


def test_on_five_questions_the_rhos_are_exact():
    check = ga.headline_check(CORRECT, _retrieval(SEARCH), resamples=200)
    assert check["n"] == 5 and check["k"] == 10
    assert check["final_set_recall"]["spearman"] == pytest.approx(1.0)
    assert check["ndcg"]["spearman"] == pytest.approx(0.0)
    assert check["difference"]["estimate"] == pytest.approx(1.0)


def test_headline_holds_when_final_set_recall_tracks_correctness_measurably_better():
    check = ga.headline_check(WIDE_CORRECT, _retrieval(WIDE_SEARCH), resamples=300)
    assert check["outcome"] == "holds"
    assert ga.headline_verdict(check).startswith("holds on these 24 questions")


def test_headline_does_not_hold_when_ndcg_tracks_correctness_measurably_better():
    swapped = [(q, n, f) for q, f, n in WIDE_SEARCH]
    check = ga.headline_check(WIDE_CORRECT, _retrieval(swapped), resamples=300)
    assert check["outcome"] == "does_not_hold"
    assert "calls for revisiting §1" in ga.headline_verdict(check)


def test_a_difference_whose_ci_includes_zero_is_inconclusive_not_a_reversal():
    swapped = [(q, n, f) for q, f, n in SEARCH if n is not None]
    check = ga.headline_check(CORRECT, _retrieval(swapped), resamples=300)
    assert check["difference"]["estimate"] < 0
    assert check["outcome"] == "inconclusive"
    assert ga.headline_verdict(check).startswith("stands but is not confirmed")


def test_headline_names_unmatched_and_unranked_questions():
    check = ga.headline_check(CORRECT, _retrieval(SEARCH), resamples=20)
    assert check["answer_only"] == ["q6"]
    assert check["retrieval_only"] == ["q7"]
    assert check["no_rank"] == ["q8"]


def test_headline_cannot_be_judged_when_a_correlation_is_undefined():
    flat = [(q, 1.0, n) for q, _, n in SEARCH]
    check = ga.headline_check(CORRECT, _retrieval(flat), resamples=20)
    assert check["outcome"] == "undefined"
    assert ga.headline_verdict(check).startswith("cannot be judged")


def test_headline_refuses_a_retrieval_run_without_ranks():
    old = {"runs": [{"config": {"label": "x", "retrieval_limit": 10},
                     "questions": [{"question_id": "q1", "final_set_recall": 1.0}]}]}
    with pytest.raises(ValueError, match="records no ranks"):
        ga.headline_check(CORRECT, old)


def test_headline_refuses_ranks_to_any_depth_but_ten():
    with pytest.raises(ValueError, match="ranks to 20, not the 10"):
        ga.headline_check(CORRECT, _retrieval(SEARCH, k=20))


def test_headline_needs_a_configuration_named_when_the_file_holds_several():
    data = _retrieval(SEARCH)
    data["runs"].append({**data["runs"][0], "config": {"label": "no-reranking",
                                                       "retrieval_limit": 10}})
    with pytest.raises(ValueError, match="with-reranking, no-reranking"):
        ga.headline_check(CORRECT, data)
    assert ga.headline_check(CORRECT, data, config="no-reranking", resamples=5)["config"] == \
        "no-reranking"


def test_a_retrieval_run_on_another_set_is_a_set_problem():
    answer = {"set_id": "graded-v1"}
    assert ga.set_problems(answer, _retrieval(SEARCH)) == []
    assert ga.set_problems(answer, _retrieval(SEARCH, name="proxy-starter")) == [
        "the retrieval run is on set 'proxy-starter', the answer run on 'graded-v1'"]


def test_iris_correctness_keeps_only_questions_expecting_an_answer():
    answer, _ = _runs()
    assert ga.iris_correctness(answer, "agent") == {
        "c1": 1.0, "c2": 0.5, "c3": 0.0, "c4": 1.0, "c5": 1.0}


def test_ragas_correctness_reads_factual_correctness_scores():
    _, ragas = _runs()
    assert ga.ragas_correctness(ragas) == {"c1": 0.9, "c2": 0.7, "c3": 0.1, "c4": 0.3}
