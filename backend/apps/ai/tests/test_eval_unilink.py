"""`eval_unilink` from the lock to the report, on a made-up corpus and fakes (IR-1457)."""

import json
from io import StringIO

import httpx
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection

from apps.ai.evaluation import unilink_run as runs
from apps.ai.evaluation import unilink_systems as systems
from apps.ai.evaluation.tests.unilink_made_up import write_benchmarks, write_listings
from apps.ai.evaluation.unilink_rehearsal import RehearsalModel
from apps.ai.management.commands import eval_unilink
from apps.ai.providers import voyage

PRICES = ["strong/model=3,15", "other/model=1,2", "voyage-context-4=0.1,0", "rerank-3=0.1,0"]


@pytest.fixture(scope="module")
def made_up(tmp_path_factory):
    cache = tmp_path_factory.mktemp("cache")
    write_listings(cache)
    write_benchmarks(cache)
    return cache


@pytest.fixture
def cache(made_up, settings, monkeypatch):
    settings.DEBUG = True
    settings.AI_PROVIDER_ADMISSION = "off"

    def refuse(*args, **kwargs):
        raise AssertionError("a vendor was called")

    monkeypatch.setattr(httpx.Client, "send", refuse)
    monkeypatch.setattr(voyage, "_post", refuse)
    lock = made_up / "corpus.lock.json"
    if not lock.exists():
        call_command("load_unilink_corpus", cache=str(made_up), write_lock=str(lock), stdout=StringIO())
    return made_up


def run(cache, **options):
    out = StringIO()
    call_command("eval_unilink", lock=str(cache / "corpus.lock.json"), cache=str(cache), stdout=out,
                 **{"model": "strong/model", "marker_model": "other/model", **options})
    return out.getvalue()


REHEARSAL = {"providers": "fake", "systems": "similarity,one_prompt", "run": True}


def test_with_no_action_it_prints_the_estimate_and_sends_nothing(cache):
    said = run(cache, price=PRICES)
    assert "Nothing was sent" in said and "about US$" in said
    # 10 awards by 3 systems, 30 awards twice, 3 marks each, 10 repeats, 130 searches, 57 questions by 2.
    assert "development: 434 cells" in said
    assert "5 volunteer ideas are missing" in said and "30 hidden needs were never checked" in said


def test_an_estimate_with_no_price_gives_no_total(cache):
    assert "no total: give --price for other/model, rerank-3, strong/model, voyage-context-4" in run(cache)


def test_the_marker_comes_from_another_vendor(cache):
    with pytest.raises(CommandError, match="another vendor"):
        run(cache, marker_model="strong/smaller")


def test_unilink_runs_only_in_its_own_database(cache, tmp_path, db, monkeypatch):
    asked = {"run": True, "providers": "fake", "call_cap": 9, "out": str(tmp_path / "r.jsonl")}
    monkeypatch.setitem(connection.settings_dict, "NAME", "iris")
    with pytest.raises(CommandError, match="refusing to run UniLink in 'iris'"):
        run(cache, **asked)
    assert not (tmp_path / "r.jsonl").exists()


def test_a_paid_run_must_name_the_models_the_deployment_uses(cache, tmp_path, settings, monkeypatch):
    monkeypatch.setattr(eval_unilink.Command, "_providers", lambda self: (self._same_models(), None, None))
    asked = {"run": True, "stages": "main", "call_cap": 9, "out": str(tmp_path / "r.jsonl")}
    settings.AI_UNILINK_ENABLED = False
    with pytest.raises(CommandError, match="AI_UNILINK_ENABLED"):
        run(cache, **asked)
    settings.AI_UNILINK_ENABLED = True
    monkeypatch.setitem(connection.settings_dict, "NAME", "iris")
    for step in ("READ", "GAPS", "JUDGE"):
        setattr(settings, f"LLM_UNILINK_{step}_MODEL", "strong/model")
        setattr(settings, f"LLM_UNILINK_{step}_FALLBACK_MODELS", "")
    settings.VOYAGE_RERANK_MODEL = "rerank-3"
    with pytest.raises(CommandError, match="refusing to run UniLink in 'iris'"):  # Every model agrees, so it got further.
        run(cache, **asked, rerank_model="rerank-3")
    from apps.ai.inference import InferenceTask

    command = eval_unilink.Command()
    command.options, command.names = {"providers": "real"}, ["one_prompt", "unilink"]
    assert command._settings()["unilink"][InferenceTask.UNILINK_JUDGE.value][1] == ["strong/model"]
    with pytest.raises(CommandError, match="this deployment uses rerank-3"):
        run(cache, **asked, rerank_model="rerank-2")
    settings.LLM_UNILINK_JUDGE_FALLBACK_MODELS = "cheap/model"
    with pytest.raises(CommandError, match="LLM_UNILINK_JUDGE_MODEL and its fallbacks say strong/model, cheap/model"):
        run(cache, **asked, rerank_model="rerank-3")


def test_all_three_systems_rehearse_from_the_loaded_corpus_to_the_report(cache, tmp_path, db, monkeypatch):
    monkeypatch.setitem(connection.settings_dict, "NAME", "test_iris_unilink_eval")
    call_command("load_unilink_corpus", cache=str(cache), lock=str(cache / "corpus.lock.json"), stdout=StringIO())
    with connection.cursor() as cursor:
        # A test's rows are never committed, so nothing else tells Postgres how many there are.
        cursor.execute("ANALYZE records_record")
    read = eval_unilink.Command._read_inputs

    def fewer(self):
        read(self)
        self.pool, self.papers = self.pool[::15], self.papers[::15]

    monkeypatch.setattr(eval_unilink.Command, "_read_inputs", fewer)
    path, report = tmp_path / "r.jsonl", tmp_path / "report.md"
    said = run(cache, run=True, providers="fake", stages="main,hidden,marks,repeat", inputs_each=1, call_cap=9999, out=str(path))
    assert "158 of 158 cells done" in said
    stored = runs.RunFile.read(path)
    texts = {json.loads(line)["key"]: json.loads(line)["text"] for line in (cache / "listings/all.jsonl").open()}
    for key, row in runs.answers(stored)["unilink"].items():
        assert len(row["teams"]) == 3 and len(row["papers"]) == 3 and row["outside"] == []
        assert all(t["input_quote"] in texts[key] and t["their_quote"] in texts[t["key"]] for t in row["teams"])
    assert all(row["verdicts"] for row in runs.by_stage(stored, runs.REPEAT).values())
    call_command("eval_unilink", lock=str(cache / "corpus.lock.json"), cache=str(cache), score=str(path),
                 report=str(report), stdout=StringIO())
    assert "this measures nothing" in report.read_text(encoding="utf-8")


def test_a_run_needs_a_call_limit_and_a_file_outside_the_repository(cache, settings):
    with pytest.raises(CommandError, match="--call-cap"):
        run(cache, **REHEARSAL)
    with pytest.raises(CommandError, match="outside the repository"):
        run(cache, **REHEARSAL, call_cap=9, out=str(settings.BASE_DIR / "r.jsonl"))


def test_a_paid_run_needs_admission(cache, tmp_path):
    with pytest.raises(CommandError, match="AI_PROVIDER_ADMISSION=enforce"):
        run(cache, run=True, systems="similarity,one_prompt", call_cap=9, out=str(tmp_path / "r.jsonl"))


def test_a_rehearsal_runs_and_scores_without_a_vendor(cache, tmp_path):
    path, report = tmp_path / "r.jsonl", tmp_path / "report.md"
    said = run(cache, **REHEARSAL, call_cap=1000, out=str(path))
    assert "77 of 77 cells done" in said and "no hidden, marks, repeat, search" in said
    call_command("eval_unilink", lock=str(cache / "corpus.lock.json"), cache=str(cache), score=str(path),
                 report=str(report), stdout=StringIO())
    text = report.read_text(encoding="utf-8")
    assert "this measures nothing" in text and "| Access breaches | 0 | Passed |" in text
    assert json.loads(report.with_suffix(".json").read_text())["pass_marks"]["offers_real"]["share"] == 0.8


def test_a_rehearsals_sheet_reads_back_and_has_no_main_test_without_unilink(cache, tmp_path):
    path, folder = tmp_path / "r.jsonl", tmp_path / "sheet"
    run(cache, **REHEARSAL, stages="main", call_cap=1000, out=str(path))
    call_command("unilink_sheets", items=str(path), lock=str(cache / "corpus.lock.json"), cache=str(cache),
                 raters="R1,R2,R3", out=str(folder), stdout=StringIO())
    sheet = json.loads((folder / "sheet.json").read_text(encoding="utf-8"))
    files = []
    for rater in ("R1", "R2", "R3"):
        files.append(tmp_path / f"{rater}.json")
        files[-1].write_text(json.dumps({"sheet_id": sheet["sheet_id"], "rater": rater, "answers": [
            {"item": i["id"], "answer": {q["name"]: "yes" for q in i["questions"]}, "seconds": 9} for i in sheet["items"]]}))
    with pytest.raises(CommandError, match="no UniLink answers"):
        run(cache, score=str(path), sheet=str(folder), ratings=[str(f) for f in files])


def test_a_resumed_run_must_be_the_same_run(cache, tmp_path):
    path = tmp_path / "r.jsonl"
    with pytest.raises(CommandError, match="stopped before"):
        run(cache, **REHEARSAL, call_cap=1, out=str(path))
    again = {**REHEARSAL, "run": False, "resume": str(path), "call_cap": 1000}
    with pytest.raises(CommandError, match="models changed"):
        run(cache, **again, model="newer/model")
    assert "77 of 77 cells done" in run(cache, **again)


def test_every_quote_in_a_rehearsal_is_really_in_its_text(cache, tmp_path):
    path = tmp_path / "r.jsonl"
    run(cache, **REHEARSAL, stages="main", call_cap=1000, out=str(path))
    texts = {json.loads(line)["key"]: json.loads(line)["text"] for line in (cache / "listings/all.jsonl").open()}
    for key, row in runs.answers(runs.RunFile.read(path))["one_prompt"].items():
        assert len(row["teams"]) == 3
        assert all(t["input_quote"] in texts[key] and t["their_quote"] in texts[t["key"]] for t in row["teams"])


# ── the one test run ──

class Whole(eval_unilink._Planned):
    """A stand-in for UniLink, only to test the rules around the test run."""

    def __init__(self, *args):
        super().__init__(systems.UniLinkPlan("m", "e", "r"))

    def prepare(self, documents):
        pass

    prepare_papers = prepare

    def answer(self, item, pool, papers):
        return systems.Answer()

    def find_gaps(self, item):
        return ()

    def rank(self, query, documents):
        return {arm: [d.key for d in documents] for arm in ("keyword", "meaning", "merged", "reranked")}


def test_an_unready_test_set_is_refused(cache, tmp_path):
    with pytest.raises(CommandError, match="15 volunteer ideas are missing; 120 hidden needs were never checked"):
        run(cache, run=True, providers="fake", systems="similarity", side="test", call_cap=9, out=str(tmp_path / "r.jsonl"))


@pytest.fixture
def ready(cache, tmp_path, monkeypatch):
    """The made-up corpus with every idea placed and every need checked, by nobody real."""
    from apps.ai.evaluation import unilink_corpus as corpora

    ideas = [{"key": f"idea:{i}", "volunteer": f"V{i}", "field": "ecology", "title": f"Made-up idea {i}", "text": "x"} for i in range(20)]
    lock = corpora.add_volunteer_ideas(json.loads((cache / "corpus.lock.json").read_text()), ideas)
    for side in lock["inputs"].values():
        for row in side["hidden"]:
            row["checked_by"] = "test fixture"
    lock["digest"] = corpora._digest(lock)
    (tmp_path / "ideas.json").write_text(json.dumps(ideas))
    (tmp_path / "lock.json").write_text(json.dumps(lock))
    monkeypatch.setattr(eval_unilink.Command, "_unilink", Whole)
    monkeypatch.setattr(eval_unilink.Command, "_providers", lambda self: (
        RehearsalModel(), RehearsalModel(), RehearsalModel()))
    monkeypatch.setattr(eval_unilink.Command, "_fits", lambda self: None)
    monkeypatch.setattr(eval_unilink, "LedgerMeter", lambda *a: runs.Meter())
    monkeypatch.setattr(runs, "collect", lambda *a, **k: None)
    monkeypatch.setattr(runs, "prepare", lambda *a, **k: None)

    def go(**options):
        out = StringIO()
        call_command("eval_unilink", stdout=out, lock=str(tmp_path / "lock.json"), cache=str(cache), side="test",
                     model="strong/model", marker_model="other/model", volunteer_ideas=str(tmp_path / "ideas.json"),
                     **options)
        return out.getvalue()
    return go


def test_the_test_set_runs_once_and_only_as_it_was_frozen(ready, tmp_path, settings, monkeypatch):
    frozen = str(tmp_path / "freeze.json")
    settings.AI_ADMISSION_CAMPAIGN = "made-up"
    with pytest.raises(CommandError, match="needs the --frozen file"):
        ready(run=True, call_cap=9, out=str(tmp_path / "a.jsonl"))
    ready(freeze=frozen)
    with pytest.raises(CommandError, match="made once"):
        ready(freeze=frozen)
    with pytest.raises(CommandError, match="whole and for real"):
        ready(run=True, call_cap=9, frozen=frozen, stages="main", out=str(tmp_path / "a.jsonl"))
    with monkeypatch.context() as later:
        later.setattr(eval_unilink, "frozen_digest", lambda: "changed prompt")
        with pytest.raises(CommandError, match="changed since the freeze: code"):
            ready(run=True, call_cap=9, frozen=frozen, out=str(tmp_path / "a.jsonl"))

    ready(run=True, call_cap=9, frozen=frozen, out=str(tmp_path / "a.jsonl"))
    with pytest.raises(CommandError, match="It runs once"):
        ready(run=True, call_cap=9, frozen=frozen, out=str(tmp_path / "b.jsonl"))
    assert not (tmp_path / "b.jsonl").exists()
    ready(resume=str(tmp_path / "a.jsonl"), call_cap=9, frozen=frozen)

    # A new freeze is no way round it, and neither is an older run's file.
    with pytest.raises(CommandError, match="It runs once"):
        ready(freeze=str(tmp_path / "second.json"))
    (tmp_path / "lock.test-run.json").write_text('{"run_id": "another"}')
    with pytest.raises(CommandError, match="already ran as another"):
        ready(resume=str(tmp_path / "a.jsonl"), call_cap=9, frozen=frozen)
