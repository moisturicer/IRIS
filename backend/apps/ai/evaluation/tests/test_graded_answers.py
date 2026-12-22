"""IR-1434: graded-v1 as answer cases, aq-rubric-2 and its lock. Pure."""

import pytest

from apps.ai.evaluation import answer_quality as aq
from apps.ai.evaluation import graded_answers as ga

PAPER = "A Paper About Galaxy Clusters"
OTHER = "Another Paper On Quantum Filters"


def _graded():
    return {
        "set_id": "graded-v1", "version": 1, "tier": "proxy", "label_status": "ai_checked",
        "corpus": {"snapshot_id": "proxy-test", "titles": [PAPER, OTHER]},
        "kinds": {"mechanism": "how", "follow-up-after-grounded": "follow-up",
                  "ambiguous": "vague", "off-corpus-research": "refuse"},
        "questions": [
            {"id": "g1", "kind": "mechanism", "split": "development",
             "question": "how heavy are clusters?", "expected_outcome": "answer",
             "passages": [{"record": PAPER, "page": 3, "quote": "q one", "grade": 2},
                          {"record": PAPER, "page": 3, "quote": "q two", "grade": 2},
                          {"record": PAPER, "page": 5, "quote": "partly helps", "grade": 1},
                          {"record": OTHER, "page": 7, "quote": "q three", "grade": 2}],
             "reference_answer": "Very heavy.", "source": "new"},
            {"id": "g2", "kind": "follow-up-after-grounded", "split": "development",
             "question": "what did they say about that?",
             "history": ["which paper studies clusters?"],
             "resolved_question": "what does the cluster paper say?",
             "expected_outcome": "answer",
             "passages": [{"record": PAPER, "page": 4, "quote": "q four", "grade": 2}],
             "reference_answer": "That they are heavy.", "source": "new"},
            {"id": "g3", "kind": "ambiguous", "split": "held_out", "question": "how does it compare?",
             "expected_outcome": "clarify", "passages": [],
             "reference_answer": "Ask what it is.", "source": "new"},
            {"id": "g4", "kind": "off-corpus-research", "split": "held_out",
             "question": "what did the protein survey find?", "expected_outcome": "refuse",
             "passages": [], "reference_answer": "Say no paper covers it.", "source": "new"},
        ],
    }


def test_one_part_becomes_answer_cases_with_its_kind_as_family():
    cases = ga.answer_set(_graded(), "development")["cases"]
    assert [c["id"] for c in cases] == ["g1", "g2"]
    first = cases[0]
    assert first["family"] == "mechanism" and first["reader"] == "a"
    assert first["split"] == "development"
    assert first["turns"] == [{"user": "how heavy are clusters?"}]
    assert first["expect"] == {
        "outcome": "answer", "reference": "Very heavy.", "records": [PAPER, OTHER],
        "pages": [{"record": PAPER, "page": 3}, {"record": OTHER, "page": 7}]}


def test_only_passages_that_answer_directly_are_expected():
    first = ga.answer_set(_graded(), "development")["cases"][0]
    assert {"record": PAPER, "page": 5} not in first["expect"]["pages"]


def test_a_follow_up_asks_its_history_first():
    follow_up = ga.answer_set(_graded(), "development")["cases"][1]
    assert follow_up["turns"] == [{"user": "which paper studies clusters?"},
                                  {"user": "what did they say about that?"}]


def test_the_held_out_part_holds_only_held_out_questions_and_their_outcomes():
    data = ga.answer_set(_graded(), "held_out")
    assert [(c["id"], c["expect"]["outcome"]) for c in data["cases"]] == [
        ("g3", "clarify"), ("g4", "refuse")]
    assert data["cases"][0]["expect"] == {"outcome": "clarify", "reference": "Ask what it is.",
                                          "records": [], "pages": []}


def test_the_answer_set_names_its_source_and_part_and_keeps_the_corpus():
    data = ga.answer_set(_graded(), "held_out")
    assert (data["set_id"], data["version"], data["part"]) == ("graded-v1", 1, "held_out")
    assert data["corpus"] == {"snapshot_id": "proxy-test", "titles": [PAPER, OTHER]}
    assert data["label_note"] == "AI-checked, not human-checked"
    assert data["rubric_version"] == "aq-rubric-2"


def test_an_unknown_part_is_refused():
    with pytest.raises(ValueError, match="part"):
        ga.answer_set(_graded(), "everything")


def test_each_part_has_its_own_digest():
    dev, held = (aq.set_digest(ga.answer_set(_graded(), p)) for p in ("development", "held_out"))
    assert dev != held


GRADED_LOCK = {"set_id": "graded-v1", "version": 1, "lock_sha256": "f" * 64}
GRADER = "anthropic/claude-haiku-5.5"


def _locked(monkeypatch, problems=()):
    monkeypatch.setattr(ga.gs, "check_lock", lambda data, lock: list(problems))
    return ga.make_lock(_graded(), GRADED_LOCK, grader_model=GRADER)


def test_the_lock_freezes_both_parts_the_rubric_and_the_grader(monkeypatch):
    lock = _locked(monkeypatch)
    assert lock["rubric_version"] == "aq-rubric-2" and lock["grader_model"] == GRADER
    assert lock["graded_lock_sha256"] == "f" * 64
    assert lock["cases"] == {"development": 2, "held_out": 2}
    assert ga.check_lock(_graded(), GRADED_LOCK, lock, grader_model=GRADER) == []


def test_the_lock_refuses_another_grader_an_edited_part_or_an_edited_lock(monkeypatch):
    lock = _locked(monkeypatch)
    assert any("grader" in p for p in ga.check_lock(_graded(), GRADED_LOCK, lock,
                                                    grader_model="openai/gpt-5"))
    edited = _graded()
    edited["questions"][2]["reference_answer"] = "Something else."
    assert any("held_out" in p for p in ga.check_lock(edited, GRADED_LOCK, lock,
                                                      grader_model=GRADER))
    tampered = {**lock, "grader_model": "x/y"}
    assert any("edited" in p for p in ga.check_lock(_graded(), GRADED_LOCK, tampered,
                                                    grader_model="x/y"))


def test_the_lock_refuses_a_set_that_no_longer_matches_its_own_lock(monkeypatch):
    lock = _locked(monkeypatch)
    monkeypatch.setattr(ga.gs, "check_lock", lambda data, lock: ["held_out"])
    assert any("graded-v1's own lock" in p for p in ga.check_lock(
        _graded(), GRADED_LOCK, lock, grader_model=GRADER))


def test_the_rubric_grades_a_clarifying_question_and_is_not_aq_rubric_1():
    assert "clarify" in ga.RUBRIC and ga.RUBRIC != aq.RUBRIC
    assert "Asking what the reader means is not declining" in ga.RUBRIC


class _Llm:
    def __init__(self, reply):
        self.reply, self.system = reply, None

    def generate(self, system, user):
        self.system = system
        return self.reply


def test_the_grader_sends_aq_rubric_2():
    llm = _Llm('{"correctness": "correct", "declined": false, "claims": []}')
    ga.grader(llm, model=GRADER).grade({"question": "q"})
    assert llm.system == ga.RUBRIC


def _answered(text, citations=()):
    return {"turns": [{"number": 1, "outcome": "answered", "latency_ms": 5,
                       "public_answer": {"answer": text, "citations": list(citations)}}]}


ACCESS = aq.Access(title_to_id={PAPER: 1, OTHER: 2}, visible={"a": [1, 2]})


def test_a_clarifying_answer_graded_correct_scores_correct_with_no_support_figure():
    clarify = ga.answer_set(_graded(), "held_out")["cases"][0]
    score = ga.score_case(clarify, _answered("Which method do you mean?"), ACCESS,
                          {"correctness": "correct", "declined": False, "claims": []})
    assert score["correctness"] == 1.0 and score["support"] is None
    assert score["family"] == "ambiguous" and score["expected_outcome"] == "clarify"


def test_an_answer_case_keeps_answer_quality_scoring():
    case = ga.answer_set(_graded(), "development")["cases"][0]
    claim = {"claim": "heavy", "citation": 1, "supported": True}
    score = ga.score_case(case, _answered("Very heavy [1].", [{"record_id": 1, "page": 3}]),
                          ACCESS, {"correctness": "partial", "declined": False, "claims": [claim]})
    assert (score["correctness"], score["support"], score["page_hit"]) == (0.5, 1.0, 0.5)


REFERENCE_ROWS = [
    {"cost": "0.002", "turns": [{"number": 1, "outcome": "answered"}]},
    {"cost": "0.006", "turns": [{"number": 1, "outcome": "answered"},
                                {"action": "compact", "outcome": "compacted"},
                                {"number": 2, "outcome": "answered"}]},
    {"cost": None, "turns": [{"number": 1, "outcome": "failure"}]},
]


def test_the_estimate_prices_each_turn_from_a_past_run_and_each_grading_call():
    cases = ga.answer_set(_graded(), "development")["cases"]
    est = ga.estimate(cases, REFERENCE_ROWS, grader_input_tokens=4000, grader_output_tokens=2000,
                      grader_usd_per_m=(1.0, 5.0), run_ceiling_micros=50_000)
    assert (est["cases"], est["turns"], est["grading_calls"]) == (2, 3, 2)
    assert est["reference_turns"] == 3
    assert est["answer_usd"] == {"expected": pytest.approx(0.0075), "high": pytest.approx(0.009)}
    assert est["grading_usd"] == pytest.approx(0.028)
    assert est["ceiling_usd"] == pytest.approx(0.25)


def test_the_estimate_says_what_it_cannot_price():
    cases = ga.answer_set(_graded(), "held_out")["cases"]
    est = ga.estimate(cases, [], grader_input_tokens=4000, grader_output_tokens=2000)
    assert est["answer_usd"] is None and est["grading_usd"] is None and est["ceiling_usd"] is None
    assert len(est["notes"]) == 3
