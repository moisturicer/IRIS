"""IR-1425: ``manage.py eval_compare``. No database, no vendor."""

import json

import pytest
from django.core.management import CommandError, call_command

from apps.ai.evaluation.tests.compare_fixtures import (
    BASELINE,
    CANDIDATE,
    run,
    write,
)


def _compare(tmp_path, *args):
    call_command("eval_compare", *args, "--out", str(tmp_path / "out"),
                 "--permutations", "2000", "--resamples", "2000")
    written = sorted((tmp_path / "out").iterdir())
    data = next(p for p in written if p.suffix == ".json")
    return json.loads(data.read_text(encoding="utf-8")), written


def _pair(tmp_path, baseline=None, candidate=None):
    a = write(tmp_path / "a.json", baseline or run("no-reranking", BASELINE, reranking=False))
    b = write(tmp_path / "b.json", candidate or run("with-reranking", CANDIDATE))
    return ["--baseline", str(a), "--candidate", str(b)]


# -- refusals -----------------------------------------------------------------


@pytest.mark.parametrize("changed, says", [
    ({"sha": "b" * 64}, "question set"),
    ({"user": "other@cit.edu"}, "retrieved_as"),
    ({"k": 20}, "k"),
])
def test_refuses_runs_that_measured_different_things(tmp_path, changed, says):
    args = _pair(tmp_path, candidate=run("with-reranking", CANDIDATE, **changed))
    with pytest.raises(CommandError, match=says):
        call_command("eval_compare", *args, "--out", str(tmp_path))


def test_refuses_runs_over_different_questions(tmp_path):
    args = _pair(tmp_path, candidate=run("with-reranking", CANDIDATE[:-1]))
    with pytest.raises(CommandError, match="q6"):
        call_command("eval_compare", *args, "--out", str(tmp_path))


def test_refuses_a_file_written_before_ranks_and_says_why(tmp_path):
    old = write(tmp_path / "old.json", run("no-reranking", BASELINE), schema=None)
    new = write(tmp_path / "new.json", run("with-reranking", CANDIDATE))
    with pytest.raises(CommandError, match="before ranks.*IR-1424"):
        call_command("eval_compare", "--baseline", str(old), "--candidate", str(new),
                     "--out", str(tmp_path))


def test_a_file_with_several_runs_must_name_one(tmp_path):
    both = write(tmp_path / "both.json", run("no-reranking", BASELINE, reranking=False),
                 run("with-reranking", CANDIDATE))
    with pytest.raises(CommandError, match="no-reranking, with-reranking"):
        call_command("eval_compare", "--baseline", str(both), "--candidate", str(both),
                     "--out", str(tmp_path))


def test_refuses_the_same_run_named_twice(tmp_path):
    a = write(tmp_path / "a.json", run("no-reranking", BASELINE))
    with pytest.raises(CommandError, match="same run"):
        call_command("eval_compare", "--baseline", str(a), "--candidate", str(a),
                     "--out", str(tmp_path))


def test_writes_beside_the_committed_runs_whatever_the_working_directory():
    from pathlib import Path

    from apps.ai.management.commands.eval_compare import DEFAULT_OUT

    repo = Path(__file__).resolve().parents[5]
    assert DEFAULT_OUT == repo / "docs" / "evaluation" / "runs"


def test_refuses_an_unknown_measure(tmp_path):
    with pytest.raises(CommandError, match="precision@10"):
        call_command("eval_compare", *_pair(tmp_path), "--measures", "precision@10",
                     "--out", str(tmp_path))


# -- the comparison (needs ranx for the randomization test) --------------------


def test_reports_wins_losses_ties_ci_and_p_per_measure(tmp_path):
    pytest.importorskip("ranx")
    both = write(tmp_path / "both.json", run("no-reranking", BASELINE, reranking=False),
                 run("with-reranking", CANDIDATE))
    data, written = _compare(
        tmp_path, "--baseline", str(both), "--baseline-run", "no-reranking",
        "--candidate", str(both), "--candidate-run", "with-reranking",
    )
    assert [p.name.split("-", 2)[2] for p in written] == [
        "compare-no-reranking-vs-with-reranking.json",
        "compare-no-reranking-vs-with-reranking.md",
    ]
    assert (data["questions"], data["k"], data["retrieved_as"]) == (6, 10, "staff@cit.edu")

    recall = data["measures"]["recall@10"]
    assert recall["difference"] == pytest.approx(0.1111, abs=1e-4)  # (+1 - 1/3) / 6
    assert (recall["wins"], recall["losses"]) == (["q2"], ["q4"])
    assert recall["ties"] == ["q1", "q3", "q5", "q6"]
    low, high = recall["ci95"]
    assert low <= recall["difference"] <= high
    assert 0 < recall["p_value"] <= 1
    assert 0 <= recall["p_value_se"] < 0.02

    mrr = data["measures"]["mrr@10"]
    assert (mrr["wins"], mrr["losses"], mrr["ties"]) == (
        ["q1", "q2", "q5"], ["q4"], ["q3", "q6"])
    assert set(data["measures"]) == {
        "recall@10", "final_set_recall", "hit@10", "mrr@10", "ndcg@10"}


def test_a_run_against_an_identical_run_moves_nothing(tmp_path):
    pytest.importorskip("ranx")
    args = _pair(tmp_path, candidate=run("again", BASELINE, reranking=False))
    data, _ = _compare(tmp_path, *args, "--measures", "ndcg@10")
    ndcg = data["measures"]["ndcg@10"]
    assert ndcg["p_value"] == 1.0
    assert ndcg["ci95"] == [0.0, 0.0]
    assert ndcg["significant"] is False
    assert (ndcg["wins"], ndcg["losses"]) == ([], [])


def test_exports_both_runs_as_trec_even_under_one_label(tmp_path):
    pytest.importorskip("ranx")
    args = _pair(tmp_path, run("with-reranking", BASELINE), run("with-reranking", CANDIDATE))
    _, written = _compare(tmp_path, *args, "--export-trec")
    trec_files = sorted(p.name.split("-", 2)[2] for p in written
                        if p.suffix in (".qrels", ".run"))
    assert trec_files == [
        "baseline-with-reranking.qrels", "baseline-with-reranking.run",
        "candidate-with-reranking.qrels", "candidate-with-reranking.run",
    ]


def test_without_ranx_the_command_says_how_to_install_it(tmp_path, monkeypatch):
    import builtins

    real = builtins.__import__

    def no_ranx(name, *args, **kwargs):
        if name == "ranx" or name.startswith("ranx."):
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_ranx)
    with pytest.raises(CommandError, match="requirements/evaluation.txt"):
        call_command("eval_compare", *_pair(tmp_path), "--out", str(tmp_path))


def test_a_p_value_no_permutation_reached_reads_as_a_bound():
    from apps.ai.evaluation.comparison import render

    measure = {"baseline": 0.2, "candidate": 0.5, "difference": 0.3, "p_value": 0.0,
               "p_value_se": 0.0, "ci95": [0.1, 0.4], "significant": True,
               "wins": ["q1"], "losses": [], "ties": []}
    result = {"baseline": {"file": "a", "run": "x"}, "candidate": {"file": "b", "run": "y"},
              "questions": 1, "k": 10, "retrieved_as": "u", "question_set_sha256": "a" * 64,
              "test": {"permutations": 10000, "seed": 42}, "bootstrap": {"resamples": 10},
              "significant_means": "p", "measures": {"recall@10": measure}}
    row = next(line for line in render(result).splitlines() if line.startswith("| recall@10"))
    assert "< 0.0001" in row and "0.0000" not in row
