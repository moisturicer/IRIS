"""IR-1434: ``manage.py eval_graded_answers``'s free paths. No database, no vendor."""

import json

import pytest
from django.core.management import CommandError, call_command

from apps.ai.evaluation import answer_quality as aq
from apps.ai.evaluation import graded_answers as ga
from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation.tests.test_graded_answers import GRADER, REFERENCE_ROWS, _graded


def _graded_lock(data):
    digests = gs.split_digests(data)
    body = {"set_id": data["set_id"], "version": data["version"],
            "development": digests["development"], "held_out": digests["held_out"],
            "corpus": gs._digest(data["corpus"]),
            "label_check_sha256": data["label_check"]["record_sha256"]}
    return {**body, "lock_sha256": gs._digest(body)}


def _files(tmp_path):
    data = {**_graded(), "label_check": {"record_sha256": "c" * 64}}
    paths = {"set": tmp_path / "set.json", "graded_lock": tmp_path / "set.lock.json",
             "reference": tmp_path / "reference.json"}
    paths["set"].write_text(json.dumps(data), encoding="utf-8")
    paths["graded_lock"].write_text(json.dumps(_graded_lock(data)), encoding="utf-8")
    paths["reference"].write_text(json.dumps({"rows": {"agent": {
        str(n): row for n, row in enumerate(REFERENCE_ROWS)}}}), encoding="utf-8")
    return data, paths


def _call(paths, *extra, **kwargs):
    call_command("eval_graded_answers", "--set", str(paths["set"]),
                 "--graded-lock", str(paths["graded_lock"]), *extra, **kwargs)


def test_writes_one_part_as_an_answer_set_eval_ragas_can_read(tmp_path):
    data, paths = _files(tmp_path)
    out = tmp_path / "dev.answers.json"
    _call(paths, "--part", "development", "--write-answer-set", str(out))
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written == ga.answer_set(data, "development")
    assert aq.set_digest(written) == aq.set_digest(ga.answer_set(data, "development"))


def test_writes_the_lock_once_and_refuses_to_overwrite_a_different_one(tmp_path):
    data, paths = _files(tmp_path)
    lock = tmp_path / "answers.lock.json"
    _call(paths, "--write-lock", str(lock), "--grader-model", GRADER)
    _call(paths, "--write-lock", str(lock), "--grader-model", GRADER)
    frozen = json.loads(lock.read_text(encoding="utf-8"))
    assert ga.check_lock(data, json.loads(paths["graded_lock"].read_text()), frozen,
                         grader_model=GRADER) == []
    with pytest.raises(CommandError, match="already freezes"):
        _call(paths, "--write-lock", str(lock), "--grader-model", "google/gemini-x")


def test_refuses_a_set_that_does_not_match_its_lock(tmp_path):
    data, paths = _files(tmp_path)
    data["questions"][0]["reference_answer"] = "edited"
    paths["set"].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(CommandError, match="development"):
        _call(paths, "--part", "development", "--dry-run", "--costs-from", str(paths["reference"]))


def test_the_dry_run_prints_the_estimate_and_sends_nothing(tmp_path, capsys):
    _, paths = _files(tmp_path)
    _call(paths, "--part", "development", "--dry-run", "--costs-from", str(paths["reference"]),
          "--grader-usd-per-m-in", "1", "--grader-usd-per-m-out", "5",
          "--run-ceiling-usd", "0.05")
    out = capsys.readouterr().out
    assert "graded-v1 development: 2 cases, 3 turns" in out
    assert "answers: $0.0075 expected, $0.0090 high" in out
    assert "grading: 2 calls, $0.0280" in out
    assert "ceiling: $0.3500" in out
    assert "Nothing was sent" in out
    assert sorted(p.name for p in tmp_path.iterdir()) == ["reference.json", "set.json",
                                                         "set.lock.json"]


def test_the_dry_run_needs_a_part(tmp_path):
    _, paths = _files(tmp_path)
    with pytest.raises(CommandError, match="--part"):
        _call(paths, "--dry-run")
