"""IR-1431: pooling over a real run file and database, with scripted graders and fakes only."""

import json
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from apps.ai.composition import CompositionRoot
from apps.ai.evaluation import RunConfig, parse_question_set, run
from apps.ai.evaluation import graded_set as gs
from apps.ai.management.commands import eval_pooling
from apps.ai.models.chunk import DocumentChunk
from apps.ai.providers.fakes import ScriptedReranker
from apps.ai.tests.corpus import FLOOD_TEXT, POND_TEXT, make_record, make_user
from apps.records.models import PipelineStatus

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

FLOOD = "Flood prediction in the Mananga catchment"
POND = "Tilapia pond sampling"
DRAFT = "A private draft"
QUESTION = "neural network rainfall flooding catchment"
QUOTE = "rainfall gauge data to predict flooding"
CHECKERS = ("openai/checker-a", "google/checker-b")


class Scripted:
    def __init__(self, *replies):
        self.replies = list(replies)

    def generate(self, system, user):
        return self.replies.pop(0)


def _grades(*grades):
    return json.dumps({"grades": [{"passage": n, "grade": g} for n, g in enumerate(grades, 1)]})


@pytest.fixture
def corpus(embedder, space):
    return (make_record(title=FLOOD, text=FLOOD_TEXT, embedder=embedder, space=space),
            make_record(title=POND, text=POND_TEXT, embedder=embedder, space=space))


@pytest.fixture
def reader():
    return make_user("reader@cit.edu")


def _run_file(embedder, reader, tmp_path):
    questions = parse_question_set({"name": "inline", "questions": [
        {"id": "q1", "question": QUESTION, "expected": [{"record": FLOOD, "quote": QUOTE}]}]})
    root = CompositionRoot(embedder=embedder, reranker=ScriptedReranker(),
                           permits=lambda record: True)
    report = run(root, questions, RunConfig(), user=reader)
    path = tmp_path / "run.json"
    path.write_text(json.dumps({"runs": [report.as_dict()]}), encoding="utf-8")
    return path, report


def _set(tmp_path):
    data = {"schema_version": 1, "set_id": "graded-test", "version": 1, "tier": "proxy",
            "label_status": "ai_checked", "label_note": gs.AI_CHECKED_NOTE, "written_by": "m",
            "corpus": {"titles": [FLOOD, POND]},
            "questions": [{"id": "q1", "kind": "mechanism", "split": "held_out",
                           "question": QUESTION, "expected_outcome": "answer",
                           "reference_answer": "ref", "source": "new",
                           "passages": [{"record": FLOOD, "page": 4, "quote": QUOTE, "grade": 2}]}]}
    path = tmp_path / "set.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path, data


def _prices(tmp_path):
    path = tmp_path / "prices.json"
    path.write_text(json.dumps({m: {"input": 1.0, "output": 4.0} for m in CHECKERS}))
    return path


def _command(*args):
    out = StringIO()
    call_command("eval_pooling", *args, stdout=out)
    return out.getvalue()


def _pool_args(set_path, run_path, prices):
    return ["--set", str(set_path), "--run", str(run_path), "--reader", "reader@cit.edu",
            "--checker", CHECKERS[0], "--checker", CHECKERS[1],
            "--answer-model", "anthropic/answerer", "--prices", str(prices)]


def test_a_django_run_records_the_chunk_ids_of_what_it_ranked_and_gave(
        corpus, reader, embedder, tmp_path):
    _, report = _run_file(embedder, reader, tmp_path)
    row = report.outcomes[0]
    assert {r["chunk_id"] for r in row.ranked} == set(
        DocumentChunk.objects.values_list("pk", flat=True))
    assert [r["rank"] for r in row.ranked] == list(range(1, len(row.ranked) + 1))
    assert all(f["chunk_id"] and f["rank"] for f in row.final)


def test_a_chunk_resolves_only_from_papers_the_reader_can_read(embedder, space):
    owner = make_user("owner@cit.edu")
    reader = make_user("reader@cit.edu")
    make_record(title=FLOOD, text=FLOOD_TEXT, embedder=embedder, space=space)
    private = make_record(title=DRAFT, text=POND_TEXT, embedder=embedder, space=space,
                          status=PipelineStatus.DRAFT, owner=owner)
    ids = list(DocumentChunk.objects.values_list("pk", flat=True))
    found = eval_pooling.chunk_resolver(reader)(ids)
    assert {c.record_title for c in found.values()} == {FLOOD}
    assert private.pk not in {c.record_id for c in found.values()}


def test_the_dry_run_lists_the_passages_and_sends_nothing(
        corpus, reader, embedder, tmp_path, monkeypatch):
    run_path, _ = _run_file(embedder, reader, tmp_path)
    set_path, _ = _set(tmp_path)

    def refuse(*a, **k):
        raise AssertionError("a dry run built a vendor client")

    monkeypatch.setattr(eval_pooling, "build_checker", refuse)
    text = _command(*_pool_args(set_path, run_path, _prices(tmp_path)))
    assert "1 passages to grade across 1 questions" in text
    assert "dry run: nothing was sent" in text and "estimate id" in text
    assert not (tmp_path / "graded-test.pool.json").exists()


def test_a_paid_run_needs_the_estimate_it_was_approved_for(
        corpus, reader, embedder, tmp_path):
    run_path, _ = _run_file(embedder, reader, tmp_path)
    set_path, _ = _set(tmp_path)
    with pytest.raises(CommandError, match="does not match this estimate"):
        _command(*_pool_args(set_path, run_path, _prices(tmp_path)), "--approve", "0" * 16)


def test_pool_apply_and_the_distractor_share_end_to_end(
        corpus, reader, embedder, tmp_path, monkeypatch):
    run_path, _ = _run_file(embedder, reader, tmp_path)
    set_path, original = _set(tmp_path)
    args = _pool_args(set_path, run_path, _prices(tmp_path))
    estimate = next(line.split()[-1] for line in _command(*args).splitlines()
                    if "estimate id" in line)
    monkeypatch.setattr(eval_pooling, "build_checker",
                        lambda model, **k: Scripted(_grades(0)))
    pool_path = tmp_path / "pool.json"
    text = _command(*args, "--approve", estimate, "--record", str(pool_path))
    assert "1 of 1 passages agreed" in text

    new_path = tmp_path / "set-v2.json"
    text = _command("--set", str(set_path), "--apply-pool", str(pool_path), "--out", str(new_path))
    new = json.loads(new_path.read_text(encoding="utf-8"))
    assert new["version"] == 2 and original["version"] == 1
    assert [p["grade"] for p in new["questions"][0]["passages"]] == [2, 0]
    assert new["questions"][0]["split"] == "held_out"

    text = _command("--set", str(new_path), "--run", str(run_path), "--reader", "reader@cit.edu",
                    "--distractor")
    assert "distractor share" in text and "AI-checked, not human-checked" in text
    assert "1 of 2 graded passages" in text


def test_the_checkers_must_be_two_families_and_not_the_answering_models(
        corpus, reader, embedder, tmp_path):
    run_path, _ = _run_file(embedder, reader, tmp_path)
    set_path, _ = _set(tmp_path)
    args = _pool_args(set_path, run_path, _prices(tmp_path))
    args[args.index("--answer-model") + 1] = "openai/answerer"
    with pytest.raises(CommandError, match="answering model's family"):
        _command(*args)
