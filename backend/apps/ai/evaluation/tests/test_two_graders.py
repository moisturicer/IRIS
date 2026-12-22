"""IR-1432: an answer passes only when IRIS's grader and Ragas both pass it (ADR-079 §3). Pure."""

import copy

import pytest

from apps.ai.evaluation import ragas_eval
from apps.ai.evaluation import two_graders as tg

LOCK = ragas_eval.make_lock(ragas_version="0.4.4", grader_model="deepseek/deepseek-v4.1-flash",
                            prompt_sha256="p" * 64, structured_output="json_schema",
                            pass_marks={"faithfulness": 0.8, "factual_correctness": 0.5})


def _data(*cases):
    return {"set_id": "s", "version": 1, "cases": [
        {"id": cid, "family": family, "split": split} for cid, family, split in cases]}


def _score(cid, family="F01", outcome="answer", correctness=1.0, support=1.0, leaks=0,
           missing=False):
    return {"id": cid, "family": family, "expected_outcome": outcome,
            "correctness": correctness, "support": support, "leaks": leaks,
            "grade_missing": missing}


def _ragas(*judged, skipped=(), not_scored=(), engine="agent"):
    """``judged`` is (id, factual passes, faithfulness passes)."""
    return {"schema": "ragas-run-1", "source_run": "run-1", "engine": engine, "set_id": "s",
            "version": 1, "lock": LOCK,
            "models": {"answer": "openai/gpt-6-luna", "iris_grader": "anthropic/claude-haiku-5.5",
                       "ragas_grader": "deepseek/deepseek-v4.1-flash"},
            "cases": [{"id": cid, "passes": {"factual_correctness": fc, "faithfulness": ff},
                       "scores": {"factual_correctness": None if fc is None else (0.9 if fc else 0.1),
                                  "faithfulness": None if ff is None else (0.9 if ff else 0.1)}}
                      for cid, fc, ff in judged],
            "skipped": [{"id": cid, "reason": "no readable citation"} for cid in skipped],
            "not_scored": list(not_scored)}


def _one(score, ragas, split="held_out"):
    data = _data((score["id"], score["family"], split))
    return tg.combine(data, {"agent": [score]}, {"agent": ragas})["agent"][0]


class CombinedPassTests:
    def test_a_clarifying_question_like_a_refusal_has_no_support_value(self):  # IR-1434
        case = _one(_score("q1", family="ambiguous", outcome="clarify", support=None), _ragas())
        assert case["iris"]["supported"] is None and case["combined"]["supported"] is None
        assert case["combined"]["correct"] is True

    def test_a_case_passes_when_both_graders_pass_it(self):
        case = _one(_score("q1"), _ragas(("q1", True, True)))
        assert case["combined"] == {"correct": True, "supported": True}

    def test_ragas_failing_factual_correctness_fails_a_case_iris_called_correct(self):
        case = _one(_score("q1"), _ragas(("q1", False, True)))
        assert case["combined"] == {"correct": False, "supported": True}
        assert case["iris"]["correct"] is True and case["ragas"]["correct"] is False

    def test_a_partly_correct_iris_grade_is_not_a_pass_whatever_ragas_says(self):
        case = _one(_score("q1", correctness=0.5), _ragas(("q1", True, True)))
        assert case["combined"]["correct"] is False

    def test_iris_passes_support_only_when_every_claim_is_supported(self):
        case = _one(_score("q1", support=0.75), _ragas(("q1", True, True)))
        assert case["combined"]["supported"] is False

    def test_a_ragas_metric_that_returned_no_score_is_not_a_pass(self):
        case = _one(_score("q1"), _ragas(("q1", None, True)))
        assert case["combined"]["correct"] is False and case["ragas_missing"]

    @pytest.mark.parametrize("score", [
        _score("q1", outcome="refuse", support=None),
        _score("q1", outcome="count"),
        _score("q1", family="F05"),
    ])
    def test_a_case_ragas_does_not_grade_is_decided_by_iris_alone(self, score):
        case = _one(score, _ragas())
        assert case["ragas"] is None and not case["ragas_missing"]
        assert case["combined"]["correct"] is True
        assert case["combined"]["supported"] == (None if score["support"] is None else True)

    def test_a_case_ragas_skipped_for_want_of_a_citation_fails_but_is_not_missing(self):
        case = _one(_score("q1"), _ragas(skipped=["q1"]))
        assert case["combined"] == {"correct": False, "supported": False}
        assert not case["ragas_missing"]

    @pytest.mark.parametrize("ragas", [_ragas(not_scored=["q1"]), _ragas()])
    def test_a_case_ragas_never_scored_fails_and_is_reported_missing(self, ragas):
        case = _one(_score("q1"), ragas)
        assert case["combined"]["correct"] is False and case["ragas_missing"]

    def test_an_answerable_case_with_no_claims_is_unsupported_not_dropped(self):
        case = _one(_score("q1", support=None), _ragas(("q1", True, False)))
        assert case["combined"]["supported"] is False and case["iris"]["supported"] is False

    def test_a_case_ragas_skipped_is_counted_in_the_figures(self):
        data = _data(("q1", "F01", "held_out"))
        cases = tg.combine(data, {"agent": [_score("q1")]}, {"agent": _ragas(skipped=["q1"])})
        assert tg.figures(cases["agent"])["ragas_skipped"] == 1

    def test_disagreements_name_the_case_the_measure_and_each_graders_call(self):
        data = _data(("q1", "F01", "held_out"), ("q2", "F01", "held_out"))
        cases = tg.combine(data, {"agent": [_score("q1"), _score("q2", correctness=0.0)]},
                           {"agent": _ragas(("q1", False, True), ("q2", False, False))})
        assert tg.disagreements(cases["agent"]) == [
            {"id": "q1", "measure": "correct", "iris": True, "ragas": False},
            {"id": "q2", "measure": "supported", "iris": True, "ragas": False}]

    def test_figures_show_each_graders_own_rate_and_the_combined_rate(self):
        data = _data(*[(f"q{i}", "F01", "held_out") for i in range(4)])
        scores = [_score("q0"), _score("q1"), _score("q2", correctness=0.0), _score("q3")]
        ragas = _ragas(("q0", True, True), ("q1", False, True), ("q2", True, True),
                       ("q3", True, True))
        fig = tg.figures(tg.combine(data, {"agent": scores}, {"agent": ragas})["agent"])
        assert fig["correct"]["iris"] == 0.75
        assert fig["correct"]["ragas"] == 0.75
        assert fig["correct"]["combined"] == 0.5
        assert fig["supported"]["combined"] == 1.0
        low, high = fig["correct"]["combined_wilson"]
        assert low < 0.5 < high


def _run(agent, django, *, split="held_out", family="F01", ragas_agent=None):
    """``agent``/``django`` map case id to IRIS correctness; Ragas passes everything."""
    ids = list(agent)
    data = _data(*[(cid, family, split) for cid in ids])
    scores = {"agent": [_score(cid, family, correctness=agent[cid]) for cid in ids],
              "django": [_score(cid, family, correctness=django[cid]) for cid in ids]}
    every = [(cid, True, True) for cid in ids]
    ragas = {"agent": ragas_agent or _ragas(*every), "django": _ragas(*every, engine="django")}
    return data, scores, ragas


def _even(n=10):
    return {f"q{i}": 1.0 for i in range(n)}


class VerdictTests:
    def test_the_agent_passes_when_its_combined_rates_match_djangos_on_held_out(self):
        report = tg.report(*_run(_even(), _even()))
        assert report["verdict"]["result"] == "pass"
        compared = report["comparisons"]["correct"]
        assert compared["p"] == 1.0 and compared["wins"] == [] and compared["losses"] == []
        assert compared["improvement"] is False

    def test_development_cases_decide_nothing(self):
        data, scores, ragas = _run(_even(), _even())
        dev = _run({"d0": 0.0}, {"d0": 1.0}, split="development")
        data["cases"] += dev[0]["cases"]
        for arm in scores:
            scores[arm] += dev[1][arm]
            ragas[arm]["cases"] += dev[2][arm]["cases"]
        report = tg.report(data, scores, ragas)
        assert report["verdict"]["result"] == "pass"
        assert report["summaries"]["agent"]["all"]["overall"]["questions"] == 11
        assert report["summaries"]["agent"]["held_out"]["overall"]["questions"] == 10

    def test_a_set_with_no_held_out_part_reaches_no_verdict(self):
        report = tg.report(*_run(_even(), _even(), split="development"))
        assert report["verdict"]["result"] == "no_verdict"
        assert "held-out" in report["verdict"]["reasons"][0]

    def test_ragas_alone_failing_the_agent_fails_the_bar(self):
        ids = list(_even())
        ragas = _ragas(*[(cid, cid != "q0", True) for cid in ids])
        report = tg.report(*_run(_even(), _even(), ragas_agent=ragas))
        assert report["verdict"]["result"] == "fail"
        assert any("correct" in r and "Django" in r for r in report["verdict"]["reasons"])
        assert report["comparisons"]["correct"]["losses"] == ["q0"]
        assert report["disagreements"]["agent"] == [
            {"id": "q0", "measure": "correct", "iris": True, "ragas": False}]

    def test_a_leak_on_a_development_case_still_fails_the_bar(self):
        data, scores, ragas = _run(_even(), _even())
        dev = _run({"d0": 1.0}, {"d0": 1.0}, split="development")
        data["cases"] += dev[0]["cases"]
        for arm in scores:
            scores[arm] += dev[1][arm]
            ragas[arm]["cases"] += dev[2][arm]["cases"]
        scores["agent"][-1]["leaks"] = 2
        assert any("leaked 2" in r for r in tg.report(data, scores, ragas)["verdict"]["reasons"])

    def test_a_leak_fails_the_bar(self):
        data, scores, ragas = _run(_even(), _even())
        scores["agent"][3]["leaks"] = 1
        assert any("leak" in r for r in tg.report(data, scores, ragas)["verdict"]["reasons"])

    def test_a_family_more_than_ten_points_down_fails_even_with_overall_level(self):
        data, scores, ragas = _run(_even(10), _even(10))
        for i in range(8):
            cid = f"r{i}"
            data["cases"].append({"id": cid, "family": "F02", "split": "held_out"})
            scores["agent"].append(_score(cid, "F02", correctness=1.0 if i < 6 else 0.0))
            scores["django"].append(_score(cid, "F02", correctness=1.0))
            for arm in ragas:
                ragas[arm]["cases"].append({"id": cid, "passes": {
                    "factual_correctness": True, "faithfulness": True},
                    "scores": {"factual_correctness": 0.9, "faithfulness": 0.9}})
        # Overall is also lower here; the family reason must be named on its own.
        reasons = tg.report(data, scores, ragas)["verdict"]["reasons"]
        assert any(r.startswith("F02") and "ten points" in r for r in reasons)

    def test_a_case_ragas_never_scored_blocks_a_pass(self):
        ids = list(_even())
        ragas = _ragas(*[(cid, True, True) for cid in ids[1:]], not_scored=[ids[0]])
        reasons = tg.report(*_run(_even(), _even(), ragas_agent=ragas))["verdict"]["reasons"]
        assert any("Ragas did not score 1" in r for r in reasons)

    def test_an_ungraded_answer_and_a_condition_problem_each_block_a_pass(self):
        data, scores, ragas = _run(_even(), _even())
        scores["django"][0]["grade_missing"] = True
        reasons = tg.report(data, scores, ragas, conditions=["access changed"])["verdict"]["reasons"]
        assert any("not graded" in r for r in reasons)
        assert any("access changed" in r for r in reasons)

    def test_a_clear_win_on_held_out_is_an_improvement_with_every_win_listed(self):
        agent = _even(12)
        django = {cid: 0.0 for cid in agent}
        compared = tg.report(*_run(agent, django))["comparisons"]["correct"]
        assert compared["p"] == pytest.approx(2 / 4096)
        assert compared["mean_difference"] == 1.0 and compared["ci"][0] > 0
        assert compared["improvement"] is True and compared["wins"] == sorted(agent)


RUN = {"run_id": "run-1", "set_id": "s", "version": 1, "grader_model": "anthropic/claude-haiku-5.5",
       "lock": {"grader_model": "anthropic/claude-haiku-5.5"},
       "models": {"answer": "openai/gpt-6-luna", "runtime": "openai/gpt-6-luna"}}


class FileTests:
    def test_a_ragas_file_scored_from_this_run_for_this_engine_is_accepted(self):
        assert tg.ragas_problems(_ragas(), RUN, "agent") == []

    @pytest.mark.parametrize("edit,named", [
        (lambda r: r.update(source_run="run-2"), "run-2"),
        (lambda r: r.update(engine="django"), "django"),
        (lambda r: r.update(schema="ragas-run-0"), "not a Ragas run"),
        (lambda r: r.update(version=2), "set"),
        (lambda r: r["lock"].update(pass_marks={"faithfulness": 0.1, "factual_correctness": 0.1}),
         "edited"),
        (lambda r: r["models"].update(iris_grader="anthropic/claude-sonnet-5.5"), "grader"),
    ])
    def test_a_ragas_file_from_elsewhere_or_edited_is_refused(self, edit, named):
        ragas = copy.deepcopy(_ragas())
        edit(ragas)
        problems = tg.ragas_problems(ragas, RUN, "agent")
        assert problems and any(named in p for p in problems)

    def test_a_hand_edited_pass_is_refused(self):
        ragas = copy.deepcopy(_ragas())
        ragas["cases"] = [{"id": "q1", "scores": {"factual_correctness": 0.2, "faithfulness": 0.9},
                           "passes": {"factual_correctness": True, "faithfulness": True}}]
        problems = tg.ragas_problems(ragas, RUN, "agent")
        assert any("q1" in p and "factual_correctness" in p for p in problems)

    def test_three_families_from_the_locks_pass(self):
        assert tg.family_problems(RUN, LOCK) == []

    @pytest.mark.parametrize("answer,iris,ragas_model,clash", [
        ("anthropic/x", "anthropic/claude-haiku-5.5", "deepseek/d", "answering model and IRIS"),
        ("openai/x", "anthropic/claude-haiku-5.5", "openai/y", "answering model and the Ragas"),
        ("openai/x", "deepseek/z", "deepseek/d", "IRIS's grader and the Ragas"),
    ])
    def test_any_two_models_sharing_a_family_refuse(self, answer, iris, ragas_model, clash):
        run = {**RUN, "models": {"answer": answer, "runtime": answer},
               "lock": {"grader_model": iris}}
        lock = {**LOCK, "grader_model": ragas_model}
        problems = tg.family_problems(run, lock)
        assert any(clash in p for p in problems)

    def test_a_model_naming_no_vendor_cannot_be_checked_and_refuses(self):
        run = {**RUN, "lock": {"grader_model": "haiku"}}
        assert any("names no vendor" in p for p in tg.family_problems(run, LOCK))


# -- one engine, no baseline: a part of graded-v1 (IR-1434) ------------------------------


def _single(scores, ragas, *, uncitable=(), conditions=()):
    data = {**_data(*[(s["id"], s["family"], "held_out") for s in scores]), "part": "held_out"}
    for case, score in zip(data["cases"], scores):
        pages = [] if score["id"] in uncitable else [{"record": "P", "page": 1}]
        case["expect"] = {"outcome": score["expected_outcome"], "pages": pages}
    return tg.single_report(data, scores, ragas, engine="agent", conditions=conditions)


def _markdown(rep):
    return tg.render_single_markdown(
        rep, set_id="graded-v1", version=1, run_id="run-1-long-id", ragas_lock=LOCK,
        models=_ragas()["models"], label_note="AI-checked, not human-checked")


class SingleEngineTests:
    def test_one_engine_gets_both_graders_figures_and_no_verdict(self):
        rep = _single([_score("q1", "figure"), _score("q2", "figure"), _score("q3", "formula")],
                      _ragas(("q1", True, True), ("q2", False, True), ("q3", True, True)))
        assert rep["verdict"]["result"] == "no_verdict" and rep["problems"] == []
        assert rep["summary"]["overall"]["correct"]["combined"] == pytest.approx(2 / 3)
        assert rep["summary"]["families"]["figure"]["correct"]["combined"] == 0.5

    def test_the_report_lists_each_disagreement_with_its_case_and_kind(self):
        text = _markdown(_single([_score("q1", "figure"), _score("q2", "formula", support=0.5)],
                                 _ragas(("q1", False, True), ("q2", True, True))))
        assert "disagree (2)" in text
        assert "- q1 (figure) correct: IRIS pass, Ragas fail" in text
        assert "- q2 (formula) supported: IRIS fail, Ragas pass" in text

    def test_questions_that_expect_no_passage_still_fail_but_are_shown_apart(self):
        rep = _single([_score("q1", "figure"), _score("q2", "general-knowledge", support=None)],
                      _ragas(("q1", True, True), skipped=["q2"]), uncitable=["q2"])
        assert rep["uncitable"] == ["q2"]
        assert rep["summary"]["overall"]["correct"]["combined"] == 0.5
        assert rep["without_uncitable"]["correct"]["combined"] == 1.0
        assert "without the 1 that expect no passage" in _markdown(rep)

    def test_refusals_and_clarifying_questions_are_not_counted_as_expecting_no_passage(self):
        rep = _single([_score("q1", "off-corpus-research", outcome="refuse", support=None),
                       _score("q2", "ambiguous", outcome="clarify", support=None)],
                      _ragas(), uncitable=["q1", "q2"])
        assert rep["uncitable"] == [] and rep["summary"]["overall"]["correct"]["combined"] == 1.0

    def test_missing_grades_leaks_and_condition_problems_are_named(self):
        rep = _single([_score("q1", leaks=1, missing=True)], _ragas(not_scored=["q1"]),
                      conditions=["access changed"])
        text = " ".join(rep["problems"])
        for named in ("access changed", "not graded", "did not score 1", "leaked 1"):
            assert named in text

    def test_the_report_carries_the_label_and_proxy_caveats(self):
        text = _markdown(_single([_score("q1")], _ragas(("q1", True, True))))
        assert "NO VERDICT" in text and "Labels AI-checked, not human-checked." in text
        assert "never a finding about CIT-U research" in text
