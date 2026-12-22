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


def _answered(text, citations=(), turns=1):
    return {"turns": [{"number": n, "outcome": "answered", "latency_ms": 5,
                       "public_answer": {"answer": text, "citations": list(citations)}}
                      for n in range(1, turns + 1)]}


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
    assert est["ceiling_usd"] == pytest.approx(0.35)  # each grading call may be retried once


def test_the_estimate_says_what_it_cannot_price():
    cases = ga.answer_set(_graded(), "held_out")["cases"]
    est = ga.estimate(cases, [], grader_input_tokens=4000, grader_output_tokens=2000)
    assert est["answer_usd"] is None and est["grading_usd"] is None and est["ceiling_usd"] is None
    assert len(est["notes"]) == 3


# -- the run record and report (paid collection's pure half) --------------------------


def _record(part="development", grades=None):
    data = ga.answer_set(_graded(), part)
    rows = {"agent": {"g1": _answered("Very heavy [1].", [{"record_id": 1, "page": 3,
                                                              "text": "q one"}]),
                      "g2": _answered("They are heavy.", turns=2)}}
    grades = grades if grades is not None else {"agent": {
        "g1": {"correctness": "correct", "declined": False,
               "claims": [{"claim": "heavy", "citation": 1, "supported": True}]},
        "g2": {"correctness": "partial", "declined": False, "claims": []}}}
    return data, ga.run_record(
        data, rows=rows, grades=grades, access=ACCESS, not_run=[], conditions=[],
        run_id="run-1", lock={"lock_sha256": "l" * 64}, grader_model=GRADER,
        runtime_model="openai/gpt-6-luna", campaign_key="c", depth="deep",
        data_policy="proxy-corpus-vendor-no-training", set_file_sha256="s" * 64,
        grading_problems=[], collection_seconds=3)


def test_the_run_record_is_one_eval_ragas_reads():
    from apps.ai.evaluation import ragas_calls as rc

    data, record = _record()
    assert record["schema"] == "answer-quality-run-1" and record["ticket"] == "IR-1434"
    assert record["set_sha256"] == aq.set_digest(data) and record["part"] == "development"
    assert record["models"] == {"answer": "openai/gpt-6-luna", "runtime": "openai/gpt-6-luna"}
    cases, skipped = rc.case_inputs(data, record, "agent")
    assert [c.id for c in cases] == ["g1"] and cases[0].family == "mechanism"
    assert skipped == [{"id": "g2", "reason": "no readable citation"}]


def test_the_report_summarises_each_kind_and_carries_its_caveats():
    _, record = _record()
    agent = record["summaries"]["agent"]
    assert agent["overall"]["questions"] == 2 and agent["overall"]["correctness"] == 0.75
    assert set(agent["families"]) == {"mechanism", "follow-up-after-grounded"}
    assert agent["families"]["mechanism"]["support"] == 1.0
    markdown = ga.render_markdown(record)
    assert "graded-v1 v1, development part" in markdown
    assert "| mechanism | 1 |" in markdown
    assert "AI-checked, not human-checked" in markdown
    assert "never a finding about CIT-U research" in markdown
    assert "no verdict" in markdown


def test_an_ungraded_answer_is_named_in_the_report():
    _, record = _record(grades={"agent": {"g1": None, "g2": None}})
    assert record["summaries"]["agent"]["overall"]["ungraded"] == 2
    assert "2 answers were not graded" in ga.render_markdown(record)


def test_a_one_engine_budget_reserves_one_grading_call_per_case():
    case = ga.answer_set(_graded(), "development")["cases"][1]
    budget = aq.Budget(run_ceiling_micros=100, remaining=lambda: 300, arms=1, graded=1)
    assert budget.worst_case_micros(case) == 300 and budget.fits(case)


@pytest.mark.parametrize("runtime, grader, clash", [
    ("openai/gpt-6-luna", "anthropic/claude-haiku-5.5", False),
    ("openai/gpt-6-luna:floor", "openai/gpt-5-mini", True),
    ("gpt-6-luna", "anthropic/claude-haiku-5.5", True),
])
def test_the_answering_model_and_iris_grader_must_differ_in_family(runtime, grader, clash):
    assert bool(ga.family_problems(runtime_model=runtime, grader_model=grader)) is clash


def _turn(outcome, run_id=None):
    return {"number": 1, "outcome": outcome, **({"runtime_run_id": run_id} if run_id else {})}


def test_resume_keeps_collected_cases_and_redoes_only_those_that_never_reached_the_runtime():
    cases = [{"id": c} for c in ("a", "b", "c", "d", "e")]
    rows = {"a": {"id": "a", "turns": [_turn("answered", "r1")]},
            "b": {"id": "b", "turns": [_turn("failure", "r2")]},  # the engine failed: kept
            "c": {"id": "c", "turns": [_turn("failure")]},        # a 502 before any run
            "d": {"id": "d", "error": "ValueError: reopen failed", "turns": [_turn("failure")]}}

    kept, todo = ga.resume_split(cases, rows)

    assert sorted(kept) == ["a", "b"]
    assert [c["id"] for c in todo] == ["c", "d", "e"]


def test_a_resume_refuses_a_checkpoint_pinned_to_anything_else():
    checkpoint = {"schema": ga.CHECKPOINT_SCHEMA, "set_sha256": "s", "runtime_model": "x/m",
                  "depth": "deep"}

    assert ga.checkpoint_problems(checkpoint, set_sha256="s", runtime_model="x/m",
                                  depth="deep") == []
    assert ga.checkpoint_problems(checkpoint, set_sha256="s", runtime_model="y/m",
                                  depth="deep") == ["runtime_model: the checkpoint has 'x/m', "
                                                    "this run 'y/m'"]
    assert ga.checkpoint_problems({**checkpoint, "schema": "other"}, set_sha256="s",
                                  runtime_model="x/m", depth="deep") == [
        "not a graded-answers checkpoint"]
