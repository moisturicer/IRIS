"""IR-1429: ``manage.py eval_grader_agreement``. No database, no vendor."""

import json

import pytest
from django.core.management import CommandError, call_command

from apps.ai.evaluation import ragas_eval
from apps.ai.evaluation.runfile import file_digest
from apps.ai.evaluation.tests.test_grader_agreement import SEARCH, _retrieval, _runs

MARKS = ("--iris-pass-mark", "correctness=1", "--iris-pass-mark", "support=1")


def _lock():
    return ragas_eval.make_lock(
        ragas_version="0.4.4", grader_model="deepseek/deepseek-v4.1-flash", prompt_sha256="p" * 64,
        pass_marks={"faithfulness": 0.8, "factual_correctness": 0.5},
        structured_output="json_schema")


def _files(tmp_path, *, policy="proxy-corpus-vendor-no-training", lock=None, bind=True):
    answer, ragas = _runs()
    answer.update(set_id="graded-v1", version=1, data_policy=policy,
                  models={"answer": "openai/gpt-6-luna"}, grader_model="anthropic/claude-haiku-5.5")
    paths = {"run": tmp_path / "run.json", "ragas": tmp_path / "ragas.json",
             "retrieval": tmp_path / "retrieval.json", "out": tmp_path / "runs"}
    paths["run"].write_text(json.dumps(answer), encoding="utf-8")
    ragas.update(lock=lock or _lock(), models={"ragas_grader": "deepseek/deepseek-v4.1-flash"},
                 source_run_file_sha256=file_digest(paths["run"]) if bind else "0" * 64)
    paths["ragas"].write_text(json.dumps(ragas), encoding="utf-8")
    search = [(f"c{n}", fsr, ndcg) for n, (_, fsr, ndcg) in enumerate(SEARCH, 1)]
    paths["retrieval"].write_text(json.dumps(_retrieval(search)), encoding="utf-8")
    return paths


def _call(paths, *extra):
    call_command("eval_grader_agreement", "--from-run", str(paths["run"]),
                 "--ragas", str(paths["ragas"]), "--out", str(paths["out"]),
                 "--part", "development", "--resamples", "50", *extra)


def _report(paths):
    [path] = paths["out"].glob("*-agreement-*.json")
    return json.loads(path.read_text(encoding="utf-8")), path.with_suffix(".md").read_text(
        encoding="utf-8")


def test_writes_agreement_and_headline_report_with_its_caveats(tmp_path):
    paths = _files(tmp_path)
    _call(paths, "--retrieval", str(paths["retrieval"]), *MARKS)
    report, markdown = _report(paths)
    assert report["schema"] == "grader-agreement-1" and report["ticket"] == "IR-1429"
    assert report["set_id"] == "graded-v1" and report["part"] == "development"
    assert "graded-v1 development" in markdown
    assert [p["iris"] for p in report["agreement"]["pairs"]] == ["support", "correctness"]
    assert set(report["headline"]) == {"iris", "ragas"}
    assert "c2 (F01)" in markdown and "c4 (F02)" in markdown
    assert "labels AI-checked, not human-checked" in markdown
    assert "never a finding about CIT-U research" in markdown
    assert "IR-955" in markdown and "not reopened" in markdown
    assert "§11's headline choice" in markdown


def test_refuses_a_retrieval_run_on_another_set(tmp_path):
    paths = _files(tmp_path)
    data = json.loads(paths["retrieval"].read_text(encoding="utf-8"))
    data["runs"][0]["question_set"]["name"] = "proxy-starter"
    paths["retrieval"].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(CommandError, match="retrieval run is on set 'proxy-starter'"):
        _call(paths, "--retrieval", str(paths["retrieval"]), *MARKS)
    assert not paths["out"].exists()


def test_without_a_retrieval_run_it_reports_agreement_and_says_the_check_did_not_run(tmp_path):
    paths = _files(tmp_path)
    _call(paths, *MARKS)
    report, markdown = _report(paths)
    assert report["headline"] is None
    assert "headline check was not run" in markdown


def test_refuses_a_ragas_run_of_another_copy_of_the_answer_run(tmp_path):
    paths = _files(tmp_path, bind=False)
    with pytest.raises(CommandError, match="different copy of the answer run file"):
        _call(paths, *MARKS)


def test_refuses_a_run_that_is_not_proxy_corpus(tmp_path):
    paths = _files(tmp_path, policy="cit-u")
    with pytest.raises(CommandError, match="not proxy-corpus"):
        _call(paths, *MARKS)


def test_refuses_an_edited_ragas_lock(tmp_path):
    lock = _lock()
    lock["pass_marks"]["faithfulness"] = 0.1
    paths = _files(tmp_path, lock=lock)
    with pytest.raises(CommandError, match="lock was edited"):
        _call(paths, *MARKS)


def test_needs_both_iris_pass_marks(tmp_path):
    paths = _files(tmp_path)
    with pytest.raises(CommandError, match="no IRIS pass mark for support"):
        _call(paths, "--iris-pass-mark", "correctness=1")
    assert not paths["out"].exists()
