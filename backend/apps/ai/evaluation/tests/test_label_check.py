"""IR-1430: two models of different families check every graded label (ADR-079 §6). Pure."""

import json

import pytest

from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation import label_check as lc

PAPER = "A Paper About Galaxy Clusters"
CHECKERS = ("openai/checker-a", "google/checker-b")
ANSWER = "anthropic/answerer"
PRICES = {"openai/checker-a": {"input": 1.0, "output": 4.0},
          "google/checker-b": {"input": 2.0, "output": 8.0}}


def _q(qid, grades=(2,), kind="mechanism", **extra):
    return {"id": qid, "kind": kind, "split": "development", "question": f"question {qid}?",
            "expected_outcome": "answer", "reference_answer": "ref", "source": "new",
            "passages": [{"record": PAPER, "page": n + 1, "grade": g,
                          "quote": f"quoted sentence number {n} of {qid} here"}
                         for n, g in enumerate(grades)], **extra}


def _set(questions):
    return {"schema_version": 1, "set_id": "graded-test", "version": 1, "tier": "proxy",
            "label_status": "ai_drafted", "written_by": "model/x",
            "corpus": {"titles": [PAPER]}, "questions": questions}


def _text(record, page, quote):
    return f"Chunk on page {page}: ... {quote} ..."


class Scripted:
    """An LLM that answers from a queue and counts calls."""

    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def generate(self, system, user):
        self.calls.append(json.loads(user))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def _grades(*grades):
    return json.dumps({"grades": [{"passage": n, "grade": g} for n, g in enumerate(grades, 1)]})


def test_checkers_are_two_families_and_neither_is_the_answering_models():
    assert lc.family_problems(CHECKERS, ANSWER) == []
    assert lc.family_problems(("openai/a",), ANSWER)
    assert any("same family" in p for p in lc.family_problems(("openai/a", "openai/b"), ANSWER))
    assert any("answering" in p for p in lc.family_problems(("anthropic/a", "google/b"), ANSWER))


def test_the_checker_reads_the_question_and_passages_and_never_the_label_grade():
    data = _set([_q("q1", grades=(2, 1)),
                 _q("q2", kind="follow-up-after-grounded", history=["which paper?"],
                    resolved_question="what does the cluster paper find?")])
    items = lc.plan(data, _text)
    assert [i.question_id for i in items] == ["q1", "q2"]
    sent = json.loads(lc.request(items[0]))
    assert sent["question"] == "question q1?"
    assert [p["n"] for p in sent["passages"]] == [1, 2]
    assert "quoted sentence number 0 of q1 here" in sent["passages"][0]["text"]
    assert "grade" not in json.dumps(sent)
    follow = json.loads(lc.request(items[1]))
    assert follow["question"] == "what does the cluster paper find?"
    assert follow["earlier_turns"] == ["which paper?"]


def test_plan_refuses_a_passage_whose_text_cannot_be_found():
    with pytest.raises(lc.LabelCheckError, match="q1"):
        lc.plan(_set([_q("q1")]), lambda *a: None)


def test_questions_without_passages_are_not_checked():
    data = _set([_q("q1"), {**_q("q2"), "kind": "general-knowledge", "passages": []}])
    assert [i.question_id for i in lc.plan(data, _text)] == ["q1"]


def test_the_estimate_counts_calls_and_bounds_cost_by_bytes_and_the_output_cap():
    data = _set([_q("q1"), _q("q2", grades=(2, 0))])
    items = lc.plan(data, _text)
    est = lc.estimate(items, checkers=CHECKERS, prices=PRICES, max_output_tokens=100,
                      set_sha256=gs.set_digest(data), answer_model=ANSWER)
    assert est["questions"] == 2 and est["labels"] == 3 and est["calls"] == 4
    in_bytes = sum(len((lc.SYSTEM + lc.request(i)).encode()) for i in items)
    expected = (in_bytes * 1.0 + 2 * 100 * 4.0 + in_bytes * 2.0 + 2 * 100 * 8.0) / 1e6
    assert est["worst_case_usd"] == pytest.approx(expected)
    assert len(est["estimate_id"]) == 16
    cheaper = lc.estimate(items, checkers=CHECKERS, prices={**PRICES, CHECKERS[0]: {
        "input": 0.5, "output": 4.0}}, max_output_tokens=100,
        set_sha256=gs.set_digest(data), answer_model=ANSWER)
    assert cheaper["estimate_id"] != est["estimate_id"]


def test_the_estimate_refuses_a_checker_without_a_price():
    items = lc.plan(_set([_q("q1")]), _text)
    with pytest.raises(lc.LabelCheckError, match="price"):
        lc.estimate(items, checkers=CHECKERS, prices={CHECKERS[0]: PRICES[CHECKERS[0]]},
                    max_output_tokens=100, set_sha256="x", answer_model=ANSWER)


def test_a_reply_must_grade_every_passage_once_with_zero_one_or_two():
    assert lc.parse_grades(_grades(2, 0), 2) == [2, 0]
    assert lc.parse_grades("```json\n" + _grades(1) + "\n```", 1) == [1]
    for bad in ("not json", _grades(2), _grades(2, 3), json.dumps({"grades": [
            {"passage": 1, "grade": 2}, {"passage": 1, "grade": 2}]})):
        with pytest.raises(lc.LabelCheckError):
            lc.parse_grades(bad, 2)


def test_the_run_stops_at_the_approved_call_count_and_records_failures():
    items = lc.plan(_set([_q("q1"), _q("q2")]), _text)
    a = Scripted(_grades(2), "garbage")
    b = Scripted(RuntimeError("vendor down, key sk-secret"))
    run = lc.run_check(lc.pairs(items, CHECKERS), {CHECKERS[0]: a, CHECKERS[1]: b}, max_calls=3)
    assert run["calls"] == 3
    results = run["results"]
    assert results["q1"][CHECKERS[0]] == {"grades": [2]}
    assert "RuntimeError" in results["q1"][CHECKERS[1]]["error"]
    assert "sk-secret" not in json.dumps(results)
    assert "error" in results["q2"][CHECKERS[0]]
    assert CHECKERS[1] not in results.get("q2", {})


def _record(data, results):
    items = lc.plan(data, _text)
    return lc.make_record(data, items, {"calls": 0, "results": results}, checkers=CHECKERS,
                          answer_model=ANSWER, estimate_id="e" * 16)


def test_a_label_is_kept_only_when_both_checkers_give_its_grade():
    data = _set([_q("q1", grades=(2, 1)), _q("q2", grades=(2,))])
    record = _record(data, {"q1": {CHECKERS[0]: {"grades": [2, 1]},
                                   CHECKERS[1]: {"grades": [2, 2]}},
                            "q2": {CHECKERS[0]: {"grades": [2]},
                                   CHECKERS[1]: {"error": "TimeoutError"}}})
    summary = lc.agreement(record)
    assert summary["kept"] == 1
    assert [(d["question_id"], d["n"], d["grades"]) for d in summary["disagreements"]] == [
        ("q1", 2, {CHECKERS[0]: 1, CHECKERS[1]: 2})]
    assert [(u["question_id"], u["n"]) for u in summary["unchecked"]] == [("q2", 1)]


def test_resume_plans_only_the_pairs_still_missing_a_grade():
    data = _set([_q("q1"), _q("q2")])
    record = _record(data, {"q1": {CHECKERS[0]: {"grades": [2]}, CHECKERS[1]: {"grades": [2]}},
                            "q2": {CHECKERS[0]: {"grades": [2]},
                                   CHECKERS[1]: {"error": "TimeoutError"}}})
    todo = lc.pairs(lc.plan(data, _text), CHECKERS, done=record)
    assert [(item.question_id, model) for item, model in todo] == [("q2", CHECKERS[1])]
    merged = lc.merge(record, {"calls": 1, "results": {"q2": {CHECKERS[1]: {"grades": [2]}}}})
    assert lc.agreement(merged)["unchecked"] == []
    assert merged["calls"] == record["calls"] + 1


def test_applying_drops_disagreed_labels_and_questions_left_without_an_answer():
    data = _set([_q("q1", grades=(2, 1)), _q("q2", grades=(2,)), _q("q3")])
    record = _record(data, {
        "q1": {CHECKERS[0]: {"grades": [2, 0]}, CHECKERS[1]: {"grades": [2, 1]}},
        "q2": {CHECKERS[0]: {"grades": [1]}, CHECKERS[1]: {"grades": [1]}},
        "q3": {CHECKERS[0]: {"grades": [2]}, CHECKERS[1]: {"grades": [2]}}})
    checked, report = lc.apply_check(data, record)
    by_id = {q["id"]: q for q in checked["questions"]}
    assert set(by_id) == {"q1", "q3"}
    assert [p["grade"] for p in by_id["q1"]["passages"]] == [2]
    assert report["removed_questions"] == ["q2"]
    assert checked["label_status"] == "ai_checked"
    assert checked["label_note"] == gs.AI_CHECKED_NOTE
    assert checked["label_check"]["record_sha256"] == lc.record_digest(record)
    assert data["label_status"] == "ai_drafted"


def test_applying_refuses_an_unchecked_label_or_a_record_for_another_version():
    data = _set([_q("q1")])
    unchecked = _record(data, {"q1": {CHECKERS[0]: {"grades": [2]}}})
    with pytest.raises(lc.LabelCheckError, match="unchecked"):
        lc.apply_check(data, unchecked)
    done = _record(data, {"q1": {CHECKERS[0]: {"grades": [2]}, CHECKERS[1]: {"grades": [2]}}})
    data["questions"][0]["question"] = "edited?"
    with pytest.raises(lc.LabelCheckError, match="another version"):
        lc.apply_check(data, done)


def test_drop_unchecked_drops_and_lists_labels_a_checker_never_graded():
    data = _set([_q("q1", grades=(2, 2)), _q("q2")])
    record = _record(data, {"q1": {CHECKERS[0]: {"grades": [2, 2]},
                                   CHECKERS[1]: {"grades": [2, 2]}},
                            "q2": {CHECKERS[0]: {"grades": [2]},
                                   CHECKERS[1]: {"error": "LLMUnavailable"}}})
    checked, report = lc.apply_check(data, record, drop_unchecked=True)
    assert {q["id"] for q in checked["questions"]} == {"q1"}
    assert report["removed_questions"] == ["q2"]
    assert report["unchecked"] == [{"question_id": "q2", "n": 1}]
    assert checked["label_check"]["unchecked"] == [{"question_id": "q2", "n": 1}]


def test_carry_over_reuses_grades_only_for_unchanged_questions():
    old = _set([_q("q1"), _q("q2")])
    old_record = _record(old, {"q1": {CHECKERS[0]: {"grades": [2]}, CHECKERS[1]: {"grades": [2]}},
                               "q2": {CHECKERS[0]: {"grades": [2]}, CHECKERS[1]: {"grades": [1]}}})
    new = _set([_q("q9"), _q("q2"), _q("q3")])
    new["questions"][0].update(question=old["questions"][0]["question"],
                               passages=old["questions"][0]["passages"])
    new["questions"][1]["question"] = "an edited question?"
    carried = lc.carry_over(lc.plan(old, _text), old_record, lc.plan(new, _text))
    assert carried == {"q9": old_record["results"]["q1"]}
    todo = lc.pairs(lc.plan(new, _text), CHECKERS, done={"results": carried})
    assert {item.question_id for item, _ in todo} == {"q2", "q3"}
