"""IR-1430: the eval_graded_set command's free steps and its approval gate. No vendor."""

import json
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation import label_check as lc
from apps.ai.management.commands import eval_graded_set as cmd

PAPER = "A Paper About Galaxy Clusters"
CHECKERS = ("openai/checker-a", "google/checker-b")


def _q(qid):
    return {"id": qid, "kind": "mechanism", "split": "development",
            "question": f"how heavy are these groupings, case {qid}?",
            "expected_outcome": "answer", "reference_answer": "ref", "source": "new",
            "passages": [{"record": PAPER, "page": 2, "grade": 2,
                          "quote": f"the quoted sentence {qid[::-1]} about clusters"}]}


@pytest.fixture
def files(tmp_path, monkeypatch):
    data = {"schema_version": 1, "set_id": "graded-test", "version": 1, "tier": "proxy",
            "label_status": "ai_drafted", "written_by": "model/x",
            "corpus": {"titles": [PAPER]}, "questions": [_q("q1"), _q("q2")]}
    path = tmp_path / "set.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    prices = tmp_path / "prices.json"
    prices.write_text(json.dumps({m: {"input": 1, "output": 2} for m in CHECKERS}))
    monkeypatch.setattr(cmd, "find_reader", lambda email: object())
    monkeypatch.setattr(cmd, "passage_lookup", lambda reader: (
        lambda record, page, quote: f"chunk text with {quote}"))
    return path, prices


def _call(path, *args):
    out = StringIO()
    call_command("eval_graded_set", "--set", str(path), *args, stdout=out)
    return out.getvalue()


def _check(path, prices, *extra):
    return _call(path, "--check-labels", "--reader", "r@cit.edu", "--checker", CHECKERS[0],
                 "--checker", CHECKERS[1], "--answer-model", "anthropic/answerer",
                 "--prices", str(prices), *extra)


def _estimate_id(out):
    return out.split("estimate id ")[1].split()[0]


def test_validate_names_every_problem_of_a_short_set(files):
    path, _ = files
    with pytest.raises(CommandError, match="fewer than 20"):
        _call(path, "--validate", "--offline")


def test_a_label_check_without_approval_is_a_dry_run_that_sends_nothing(files, monkeypatch):
    path, prices = files
    monkeypatch.setattr(cmd, "build_checker", lambda *a, **k: pytest.fail("built a checker"))
    out = _check(path, prices)
    assert "2 questions, 2 labels, 4 calls" in out
    assert "dry run: nothing was sent" in out
    assert not (path.parent / "graded-test.label-check.json").exists()


def test_a_paid_run_needs_the_estimate_it_was_approved_on(files):
    path, prices = files
    with pytest.raises(CommandError, match="does not match"):
        _check(path, prices, "--approve", "0123456789abcdef")


def test_checkers_of_one_family_or_the_answering_family_are_refused(files):
    path, prices = files
    with pytest.raises(CommandError, match="same family"):
        _call(path, "--check-labels", "--reader", "r@cit.edu", "--checker", "openai/a",
              "--checker", "openai/b", "--answer-model", "anthropic/x", "--prices", str(prices))


def test_the_paid_run_needs_its_own_key(files, monkeypatch):
    path, prices = files
    monkeypatch.delenv(lc.KEY_ENV, raising=False)
    approve = _estimate_id(_check(path, prices))
    with pytest.raises(CommandError, match=lc.KEY_ENV):
        _check(path, prices, "--approve", approve)


class Agreeing:
    def __init__(self):
        self.calls = 0

    def generate(self, system, user):
        self.calls += 1
        n = len(json.loads(user)["passages"])
        return json.dumps({"grades": [{"passage": i, "grade": 2} for i in range(1, n + 1)]})


def test_an_approved_run_sends_the_estimated_calls_and_writes_the_record(files, monkeypatch):
    path, prices = files
    built = {}
    monkeypatch.setattr(cmd, "build_checker",
                        lambda model, **k: built.setdefault(model, Agreeing()))
    approve = _estimate_id(_check(path, prices))
    out = _check(path, prices, "--approve", approve)
    assert "4 calls sent; 2 of 2 labels kept" in out
    assert sum(llm.calls for llm in built.values()) == 4
    record = json.loads((path.parent / "graded-test.label-check.json").read_text("utf-8"))
    assert record["estimate_ids"] == [approve]
    assert record["note"] == gs.AI_CHECKED_NOTE

    _call(path, "--apply-check", str(path.parent / "graded-test.label-check.json"))
    checked = json.loads(path.read_text("utf-8"))
    assert checked["label_status"] == "ai_checked"
    with pytest.raises(CommandError, match="validate the set first"):
        _call(path, "--write-lock", str(path.parent / "lock.json"), "--label-check",
              str(path.parent / "graded-test.label-check.json"))


def test_a_lock_needs_the_label_check_the_set_came_from(files):
    path, _ = files
    record = path.parent / "other.json"
    record.write_text(json.dumps({"checkers": list(CHECKERS)}))
    with pytest.raises(CommandError, match="needs the --label-check"):
        _call(path, "--write-lock", str(path.parent / "lock.json"))
    with pytest.raises(CommandError, match="not produced by applying"):
        _call(path, "--write-lock", str(path.parent / "lock.json"), "--label-check", str(record))


def test_carry_over_sends_only_the_new_questions(files, monkeypatch):
    path, prices = files
    built = {}
    monkeypatch.setattr(cmd, "build_checker",
                        lambda model, **k: built.setdefault(model, Agreeing()))
    _check(path, prices, "--approve", _estimate_id(_check(path, prices)))
    old_set, old_record = path.parent / "old-set.json", path.parent / "old-record.json"
    old_set.write_text(path.read_text("utf-8"), encoding="utf-8")
    (path.parent / "graded-test.label-check.json").rename(old_record)

    data = json.loads(path.read_text("utf-8"))
    data["questions"].append(_q("q3"))
    path.write_text(json.dumps(data), encoding="utf-8")
    carry = ("--carry-over", str(old_record), "--carry-set", str(old_set))
    out = _check(path, prices, *carry)
    assert "1 questions, 1 labels, 2 calls" in out
    out = _check(path, prices, *carry, "--approve", _estimate_id(out))
    assert "2 calls sent; 3 of 3 labels kept" in out
    record = json.loads((path.parent / "graded-test.label-check.json").read_text("utf-8"))
    assert record["carried_from"]["questions"] == ["q1", "q2"]
    assert record["set_sha256"] == gs.set_digest(data)
