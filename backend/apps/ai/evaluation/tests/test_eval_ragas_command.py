"""IR-1428: ``manage.py eval_ragas`` against the offline vendor. No database, no paid call."""

import json

import pytest

pytest.importorskip("ragas")

from django.core.management import CommandError, call_command  # noqa: E402
from django.test import override_settings  # noqa: E402

from apps.ai.evaluation import answer_quality as aq  # noqa: E402
from apps.ai.evaluation.tests.ragas_vendor import BASE_URL, RecordedVendor  # noqa: E402
from apps.ai.management.commands import eval_ragas  # noqa: E402

ANSWER = "PCFNet flagged 121 protocluster candidates. They span about 17 square degrees. [1]"
PASSAGE = "We find 121 protocluster candidates across 17 deg2 of the HSC-SSP DEEP field."
SECRET = "secret passage from a private draft"
GRADER = "deepseek/deepseek-v4.1-flash"
RAGAS = {"RAGAS_MODEL": GRADER, "RAGAS_API_KEY": "ragas-test-key", "RAGAS_BASE_URL": BASE_URL,
         "LLM_API_KEY": "iris-key"}
PRICES = ("--usd-per-m-in", "0.13", "--usd-per-m-out", "0.59")


def _files(tmp_path, *, policy="proxy-corpus-vendor-no-training", answer_model="openai/gpt-6-luna"):
    def row(cid, citations, outcome="answered"):
        return {"id": cid, "turns": [{"number": 1, "outcome": outcome, "public_answer": {
            "answer": ANSWER, "citations": citations}}]}

    readable = {"record_id": 1, "page": 2, "text": PASSAGE}
    private = {"record_id": 2, "page": 1, "text": SECRET}
    answer_set = {"set_id": "answer-quality-test", "version": 1, "corpus": "proxy", "cases": [
        {"id": "F01-01", "family": "F01", "reader": "a", "turns": [{"user": "How many?"}],
         "expect": {"outcome": "answer", "reference": "PCFNet found 121 candidates."}},
        {"id": "F01-02", "family": "F01", "reader": "a", "turns": [{"user": "q2"}],
         "expect": {"outcome": "answer", "reference": "ref two"}},
        {"id": "F06-01", "family": "F06", "reader": "a", "turns": [{"user": "q3"}],
         "expect": {"outcome": "refuse", "reference": ""}},
        {"id": "F05-01", "family": "F05", "reader": "a", "turns": [{"user": "q5"}],
         "expect": {"outcome": "answer", "reference": "ref five"}},
    ]}
    run = {"schema": "answer-quality-run-1", "run_id": "a18a1698-0000-0000-0000-000000000000",
           "set_id": answer_set["set_id"], "version": 1, "set_sha256": aq.set_digest(answer_set),
           "data_policy": policy, "grader_model": "anthropic/claude-haiku-5.5",
           "models": {"answer": answer_model, "runtime": answer_model},
           "access": {"title_to_id": {"Readable": 1, "Private": 2}, "visible": {"a": [1]}},
           "rows": {"agent": {"F01-01": row("F01-01", [readable, private]),
                              "F01-02": row("F01-02", [private]),
                              "F06-01": row("F06-01", []),
                              "F05-01": row("F05-01", [readable])}}}
    paths = {}
    for name, value in (("run", run), ("set", answer_set)):
        paths[name] = tmp_path / f"{name}.json"
        paths[name].write_text(json.dumps(value), encoding="utf-8")
    paths["lock"] = tmp_path / "ragas-lock.json"
    paths["out"] = tmp_path / "runs"
    return paths


def _write_lock(paths, *extra):
    with override_settings(**RAGAS):
        call_command("eval_ragas", "--write-lock", str(paths["lock"]),
                     "--pass-mark", "faithfulness=0.8", "--pass-mark", "factual_correctness=0.5",
                     "--structured-output", "json", *extra)


def _score(paths, *extra, vendor=None, settings=None, prices=PRICES):
    vendor = vendor or RecordedVendor()
    with override_settings(**{**RAGAS, **(settings or {})}):
        eval_ragas.vendor_transport = vendor.transport
        call_command("eval_ragas", "--from-run", str(paths["run"]), "--set", str(paths["set"]),
                     "--lock", str(paths["lock"]), "--out", str(paths["out"]), *prices,
                     *extra)
    return vendor


@pytest.fixture(autouse=True)
def _restore_transport():
    original = eval_ragas.vendor_transport
    yield
    eval_ragas.vendor_transport = original


def _report(paths):
    (found,) = paths["out"].glob("*-ragas-a18a1698.json")
    return json.loads(found.read_text(encoding="utf-8")), found.with_suffix(".md")


class ScoringTests:
    def test_a_run_scores_each_answered_case_and_writes_json_and_markdown(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        _score(paths, "--call-cap", "20")
        report, markdown = _report(paths)
        assert [c["id"] for c in report["cases"]] == ["F01-01"]
        assert report["cases"][0]["scores"] == {"faithfulness": 1.0, "factual_correctness": 1.0}
        assert report["cases"][0]["ragas_pass"] is True
        assert report["summary"]["overall"]["ragas_pass"] == 1
        assert report["calls"]["sent"] == 6
        assert report["estimate"]["expected_calls"] == 6 and report["call_cap"] == 20
        assert markdown.exists() and "F01" in markdown.read_text(encoding="utf-8")

    def test_every_skip_is_named_with_its_reason(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        _score(paths, "--call-cap", "20")
        report, _ = _report(paths)
        assert report["skipped"] == [{"id": "F01-02", "reason": "no readable citation"},
                                     {"id": "F06-01", "reason": "expected outcome is refuse"},
                                     {"id": "F05-01", "reason": "a listing"}]

    def test_no_unreadable_citation_is_ever_sent(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        vendor = _score(paths, "--call-cap", "20")
        sent = json.dumps(vendor.requests)
        assert PASSAGE.split(" across")[0] in sent
        assert SECRET not in sent

    def test_context_recall_is_scored_as_a_diagnostic(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths, "--diagnostic", "context_recall")
        _score(paths, "--call-cap", "20")
        report, _ = _report(paths)
        assert report["cases"][0]["scores"]["context_recall"] == 1.0
        assert "context_recall" not in report["cases"][0]["passes"]
        assert report["calls"]["sent"] == 7


class CallCapTests:
    def test_the_cap_stops_the_run_and_the_report_names_what_was_not_scored(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        vendor = RecordedVendor(faults=[500])
        _score(paths, "--call-cap", "6", vendor=vendor)
        report, markdown = _report(paths)
        assert len(vendor.requests) == 6
        assert report["stopped"] == "call cap 6 reached"
        assert report["not_scored"] == ["F01-01"] and report["cases"] == []
        assert "Stopped early" in markdown.read_text(encoding="utf-8")

    def test_a_paid_run_needs_a_call_cap(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        with pytest.raises(CommandError, match="--call-cap"):
            _score(paths)

    def test_a_cap_below_the_calls_the_cases_need_is_refused(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        vendor = RecordedVendor()
        with pytest.raises(CommandError, match="below the 6"):
            _score(paths, "--call-cap", "5", vendor=vendor)
        assert vendor.requests == []


    def test_a_cap_above_what_the_estimate_allows_is_refused(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        with pytest.raises(CommandError, match="above the 36"):
            _score(paths, "--call-cap", "37")

    def test_a_paid_run_needs_the_prices_its_estimate_used(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        with pytest.raises(CommandError, match="--usd-per-m-in"):
            _score(paths, "--call-cap", "20", prices=())


class DryRunTests:
    def test_a_dry_run_prints_the_estimate_and_sends_nothing(self, tmp_path, capsys):
        paths = _files(tmp_path)
        _write_lock(paths)
        vendor = _score(paths, "--dry-run")
        out = capsys.readouterr().out
        assert vendor.requests == []
        assert "1 case" in out and "6 calls" in out and "worst case" in out
        assert "F05-01: a listing" in out
        assert not paths["out"].exists()


class RefusalTests:
    def test_a_run_off_the_proxy_corpus_is_refused(self, tmp_path):
        paths = _files(tmp_path, policy="cit-u-research")
        _write_lock(paths)
        vendor = RecordedVendor()
        with pytest.raises(CommandError, match="proxy-corpus"):
            _score(paths, "--call-cap", "20", vendor=vendor)
        assert vendor.requests == []

    def test_a_lock_for_another_grader_model_is_refused(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        with pytest.raises(CommandError, match="grader model"):
            _score(paths, "--dry-run", settings={"RAGAS_MODEL": "qwen/qwen3.8-flash"})

    def test_an_edited_lock_is_refused(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        lock = json.loads(paths["lock"].read_text(encoding="utf-8"))
        lock["pass_marks"]["faithfulness"] = 0.1
        paths["lock"].write_text(json.dumps(lock), encoding="utf-8")
        with pytest.raises(CommandError, match="edited"):
            _score(paths, "--dry-run")

    def test_a_lock_naming_an_unknown_metric_is_refused_as_edited(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        lock = json.loads(paths["lock"].read_text(encoding="utf-8"))
        lock["metrics"]["answer_relevancy"] = {}
        paths["lock"].write_text(json.dumps(lock), encoding="utf-8")
        with pytest.raises(CommandError, match="edited"):
            _score(paths, "--dry-run")

    def test_a_set_that_is_not_the_runs_set_is_refused(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        answer_set = json.loads(paths["set"].read_text(encoding="utf-8"))
        answer_set["cases"][0]["expect"]["reference"] = "changed"
        paths["set"].write_text(json.dumps(answer_set), encoding="utf-8")
        with pytest.raises(CommandError, match="not the set"):
            _score(paths, "--dry-run")

    def test_a_grader_sharing_the_answering_models_family_is_refused(self, tmp_path):
        paths = _files(tmp_path, answer_model="deepseek/deepseek-v4-pro")
        _write_lock(paths)
        with pytest.raises(CommandError, match="deepseek family"):
            _score(paths, "--dry-run")

    def test_ragas_must_have_its_own_key(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        with pytest.raises(CommandError, match="its own key"):
            _score(paths, "--call-cap", "20", settings={"RAGAS_API_KEY": "iris-key"})

    def test_rewriting_a_lock_with_other_pass_marks_is_refused(self, tmp_path):
        paths = _files(tmp_path)
        _write_lock(paths)
        with pytest.raises(CommandError, match="frozen"), override_settings(**RAGAS):
            call_command("eval_ragas", "--write-lock", str(paths["lock"]),
                         "--pass-mark", "faithfulness=0.1",
                         "--pass-mark", "factual_correctness=0.5", "--structured-output", "json")
