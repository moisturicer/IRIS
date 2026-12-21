"""The runtime retrieval harness measures the agent's own search (IR-1433, ADR-079 §12).

Each question is a real AI-runtime run, claimed and executed by the worker's
own path, so `hybrid_search` reads under the reader's grant and the runtime
login exactly as it does for a reader. Fakes only: no vendor account.
"""

import json
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from apps.ai.evaluation import load_question_set, parse_question_set
from apps.ai.evaluation.report import load_run_file
from apps.ai.evaluation import runtime_retrieval as harness
from apps.ai.models.chunk import DocumentChunk
from core.enums import PipelineStatus

from . import test_ai_runtime_runs_db as runs_db
from . import test_ai_runtime_research_db as research_db
from . import test_ir886_hybrid_search_db as hybrid_db
from .corpus import FLOOD_TEXT, POND_TEXT, make_user
from .test_ai_runtime_research_db import paper

api = runs_db.api
runtime = runs_db.runtime
research = research_db.research
space = hybrid_db.space

pytestmark = [pytest.mark.db_required, pytest.mark.django_db(transaction=True)]

SYNTHETIC_SET = Path(__file__).resolve().parent.parent / "evaluation" / "fixtures" / "synthetic_set.json"
FLOOD_TITLE = "Flood prediction in the Mananga catchment"
POND_TITLE = "Tilapia pond sampling"
SECRET = "lysimeter readings from the restricted orchard trial were never published anywhere"


def built(runtime_dsn, probe=None, **providers):
    """The test runtime's store and limits, answering with `probe`."""
    from ai.runs.dispatch import PollingNotifier
    from ai.runs.service import RunService

    base = runs_db.service(runtime_dsn)
    return RunService(base.store, base.cfg, probe or harness.SearchProbe(), PollingNotifier(), **providers)


@pytest.fixture
def synthetic(research):
    return (paper(FLOOD_TITLE, {4: [("Methods", FLOOD_TEXT)]}),
            paper(POND_TITLE, {4: [("Methods", POND_TEXT)]}))


def test_the_synthetic_set_scores_full_recall_through_the_runtime_search(synthetic, runtime):
    reader = make_user("harness-synthetic@cit.edu")
    report = harness.measure(built(runtime), load_question_set(SYNTHETIC_SET), user=reader)

    assert report.retrieval_recall == 1.0
    assert report.final_set_recall == 1.0
    measures = report.as_dict()["measures"]
    assert measures["hit@10"] == 1.0 and measures["mrr@10"] == 1.0
    flood = next(q for q in report.as_dict()["questions"] if q["question_id"] == "flood")
    assert list(flood["ranks"]) == [1]
    assert flood["ranked"][0]["record_id"] == synthetic[0].pk
    assert flood["ranked"][0]["chunk_id"] == DocumentChunk.objects.get(record=synthetic[0]).pk
    assert flood["final"][0] == {"record_id": synthetic[0].pk, "page": 4, "rank": 1, "section_mate": False}
    assert flood["signals"] == {"keyword": "ok", "semantic": "provider_gated", "rerank": "off"}
    assert not flood["degraded"]


def test_each_question_leaves_no_conversation_behind(synthetic, runtime):
    from django.db import connection

    reader = make_user("harness-clean@cit.edu")
    harness.measure(built(runtime), load_question_set(SYNTHETIC_SET), user=reader)
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM iris_ai.conversation WHERE reader_id = %s AND deleted_at IS NULL",
                       [reader.pk])
        assert cursor.fetchone()[0] == 0
        cursor.execute("SELECT count(*) FROM iris_ai.turn")
        assert cursor.fetchone()[0] == 0


def test_the_run_file_records_the_runtime_settings_and_reads_back_for_comparison(synthetic, runtime, tmp_path):
    reader = make_user("harness-file@cit.edu")
    report = harness.measure(built(runtime), load_question_set(SYNTHETIC_SET), user=reader)
    path = harness.write_run_file([report], tmp_path, "synthetic")

    data = load_run_file(path)
    run = data["runs"][0]
    assert run["config"]["retrieval_limit"] == 10
    assert "techniques" not in run["config"]
    settings = run["config"]["runtime"]
    assert settings["entry_point"] == "ResearchTools.hybrid_search"
    assert settings["search_limit"] == 10
    assert settings["selection"]["tokens_per_passage"] > 0
    assert settings["embedding_model"] is None and settings["rerank_model"] is None
    assert settings["protocol"] and settings["schema"]
    assert run["provenance"]["retrieved_as"] == reader.email


def test_a_passage_the_reader_may_not_read_never_appears_in_a_run_file(research, runtime, tmp_path):
    owner = make_user("harness-owner@cit.edu")
    reader = make_user("harness-outsider@cit.edu")
    paper(FLOOD_TITLE, {4: [("Methods", FLOOD_TEXT)]})
    hidden = paper("Zygomorphic confidential orchard", {2: [("Results", SECRET)]},
                   status=PipelineStatus.DRAFT, owner=owner)
    hidden_chunk = DocumentChunk.objects.get(record=hidden).pk
    question_set = parse_question_set({"name": "visibility", "questions": [
        {"id": "secret", "question": "lysimeter readings restricted orchard trial",
         "expected": [{"record": hidden.pk, "quote": "lysimeter readings from the restricted orchard"}]},
        {"id": "flood", "question": "rainfall gauge flooding catchment",
         "expected": [{"record": FLOOD_TITLE, "quote": "rainfall gauge data to predict flooding"}]},
    ]})

    report = harness.measure(built(runtime), question_set, user=reader)
    text = harness.write_run_file([report], tmp_path, "visibility").read_text(encoding="utf-8")

    assert report.as_dict()["questions"][0]["retrieval_recall"] == 0.0
    shown = [p for q in report.as_dict()["questions"] for p in (*q["ranked"], *q["final"])]
    assert shown and all(p["record_id"] != hidden.pk for p in shown)
    assert all(p.get("chunk_id") != hidden_chunk for p in shown)
    assert SECRET not in text and "Zygomorphic" not in text
    secret = report.as_dict()["questions"][0]
    assert secret["retrieved_count"] == 0 and secret["final_count"] == 0


def test_paper_chat_questions_search_inside_their_one_paper(synthetic, runtime):
    reader = make_user("harness-scoped@cit.edu")
    question_set = parse_question_set({"name": "scoped", "questions": [
        {"id": "in-pond", "question": "rainfall gauge flooding brackish tilapia", "scope_record": synthetic[1].pk,
         "expected": [{"record": synthetic[1].pk, "quote": "tilapia ponds stocked in brackish water"}]},
    ]})

    report = harness.measure(built(runtime), question_set, user=reader)

    ranked = report.as_dict()["questions"][0]["ranked"]
    assert ranked and {p["record_id"] for p in ranked} == {synthetic[1].pk}
    assert report.slices["record_scoped"]["questions"] == 1


def test_a_meaning_search_is_measured_with_the_runtime_embedder(research, space, runtime):
    reader = make_user("harness-meaning@cit.edu")
    flood = paper(FLOOD_TITLE, {4: [("Methods", "the river burst its banks after heavy rain")]})
    hybrid_db.embed(space, flood, record_axis=1, chunk_axes=[1])
    question = "inundation"
    question_set = parse_question_set({"name": "meaning", "questions": [
        {"id": "m", "question": question,
         "expected": [{"record": FLOOD_TITLE, "quote": "the river burst its banks"}]},
    ]})
    embedder = hybrid_db.QueryEmbedder({question: hybrid_db.axis(1)})

    service = built(runtime, embedding_provider=embedder, embedding_ledger=harness_ledger(runtime))
    report = harness.measure(service, question_set, user=reader)

    assert report.retrieval_recall == 1.0
    outcome = report.as_dict()["questions"][0]
    assert outcome["signals"]["semantic"] == "ok"
    assert report.as_dict()["config"]["runtime"]["embedding_model"] == hybrid_db.MODEL


def harness_ledger(dsn):
    from ai.admission.ledger import Ledger

    return Ledger(dsn, hybrid_db.limits(
        AI_ADMISSION_LANE_CONCURRENCY=json.dumps({"research": 4}), AI_ADMISSION_PRICES=hybrid_db.PRICES))


def test_a_label_by_region_is_refused_because_runtime_passages_carry_none(synthetic, runtime):
    question_set = parse_question_set({"name": "regions", "questions": [
        {"id": "r", "question": "a figure", "expected": [
            {"record": FLOOD_TITLE, "page": 4, "region": {"left": 0, "top": 0, "right": 0.5, "bottom": 0.5}}]},
    ]})
    with pytest.raises(harness.HarnessError, match="region"):
        harness.measure(built(runtime), question_set, user=make_user("harness-region@cit.edu"))


# --- The command --------------------------------------------------------------

def test_dry_run_resolves_labels_and_prints_the_embedding_cost_without_running(synthetic, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a dry run must not build the runtime")

    monkeypatch.setattr(harness, "runtime_service", refuse)
    out = _call("--questions", str(SYNTHETIC_SET), "--dry-run")
    assert "Every label resolves" in out
    assert "query embeddings  2" in out
    assert "approximate cost" in out


def test_a_run_writes_its_file_as_the_named_reader(synthetic, runtime, monkeypatch, tmp_path):
    reader = make_user("harness-command@cit.edu")
    monkeypatch.setattr(harness, "runtime_service", lambda probe: built(runtime, probe))
    out = _call("--questions", str(SYNTHETIC_SET), "--user", reader.email, "--out", str(tmp_path))

    files = list(tmp_path.glob("*-runtime-synthetic.json"))
    assert len(files) == 1, out
    assert load_run_file(files[0])["runs"][0]["measures"]["recall@10"] == 1.0


def test_a_paid_run_needs_a_named_approval(synthetic, runtime, monkeypatch, tmp_path):
    reader = make_user("harness-paid@cit.edu")
    embedder = hybrid_db.QueryEmbedder({})
    monkeypatch.setattr(harness, "runtime_service", lambda probe: built(
        runtime, probe, embedding_provider=embedder, embedding_ledger=harness_ledger(runtime)))
    with pytest.raises(CommandError, match="--approved-by"):
        _call("--questions", str(SYNTHETIC_SET), "--user", reader.email, "--out", str(tmp_path))
    assert embedder.calls == [] and not list(tmp_path.iterdir())


def test_a_run_needs_a_user(synthetic):
    with pytest.raises(CommandError, match="--user"):
        _call("--questions", str(SYNTHETIC_SET))


def _call(*args):
    from io import StringIO

    out = StringIO()
    call_command("eval_runtime_retrieval", *args, stdout=out)
    return out.getvalue()
