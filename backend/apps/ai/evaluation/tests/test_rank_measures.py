"""Rank measures on hand-built rankings (IR-1424). No database."""

import json
from types import SimpleNamespace

import pytest

from apps.ai.evaluation.harness import _outcome
from apps.ai.evaluation.labels import Label, Question, QuestionSet
from apps.ai.evaluation.report import (
    RUN_SCHEMA,
    EvalReport,
    RunConfig,
    load_run_file,
)

ALPHA = Label(record="Paper", quote="alpha passage text here")
BETA = Label(record="Paper", quote="beta passage text here")
NOISE = "something else entirely"


def passage(content):
    return SimpleNamespace(
        record_id=1, record_title="Paper", content=content, source_page=None, regions=()
    )


def ranking(length=10, **at):
    """``length`` noise passages, with ``content`` placed at 1-based ranks."""
    contents = [NOISE] * length
    for rank, content in at.items():
        contents[int(rank[1:]) - 1] = content
    return [passage(c) for c in contents]


def outcome(labels, passages, k=10, **kwargs):
    question = Question(id="q", question="?", expected=tuple(labels))
    return _outcome(
        question, passages[:k], passages[:8], k=k, degraded=False, mode=None, **kwargs
    )


# -- one label ----------------------------------------------------------------


@pytest.mark.parametrize(
    "rank, reciprocal_rank, ndcg",
    [
        (1, 1.0, 1.0),
        (3, 0.3333, 0.5),  # 1 / log2(4)
        (9, 0.1111, 0.3010),  # 1 / log2(10)
    ],
)
def test_one_label_at_a_known_rank(rank, reciprocal_rank, ndcg):
    result = outcome([ALPHA], ranking(**{f"r{rank}": ALPHA.quote}))
    assert result.ranks == (rank,)
    assert result.hit == 1.0
    assert result.reciprocal_rank == pytest.approx(reciprocal_rank, abs=1e-4)
    assert result.ndcg == pytest.approx(ndcg, abs=1e-4)


def test_a_missing_label_is_null_and_scores_zero():
    result = outcome([ALPHA], ranking())
    assert result.ranks == (None,)
    assert (result.hit, result.reciprocal_rank, result.ndcg) == (0.0, 0.0, 0.0)


def test_a_label_ranked_past_k_is_missing():
    result = outcome([ALPHA], ranking(r9=ALPHA.quote), k=8)
    assert result.ranks == (None,)
    assert result.hit == 0.0


def test_a_label_matched_by_several_passages_takes_the_first():
    result = outcome([ALPHA], ranking(r2=ALPHA.quote, r5=ALPHA.quote))
    assert result.ranks == (2,)


# -- several labels -----------------------------------------------------------


def test_two_labels_at_ranks_one_and_three():
    result = outcome([ALPHA, BETA], ranking(r1=ALPHA.quote, r3=BETA.quote))
    assert result.ranks == (1, 3)
    assert result.reciprocal_rank == 1.0
    # (1 + 0.5) / (1 + 1/log2(3))
    assert result.ndcg == pytest.approx(0.9197, abs=1e-4)


def test_the_ideal_is_no_longer_than_k():
    """Two labels, k=1: one hit at the top is all that was possible."""
    result = outcome([ALPHA, BETA], ranking(r1=ALPHA.quote), k=1)
    assert result.ndcg == 1.0


def test_one_passage_matching_two_labels_counts_for_both():
    both = f"{ALPHA.quote} {BETA.quote}"
    result = outcome([ALPHA, BETA], ranking(r3=both))
    assert result.ranks == (3, 3)
    # (0.5 + 0.5) / (1 + 1/log2(3))
    assert result.ndcg == pytest.approx(0.6131, abs=1e-4)


def test_ndcg_stays_at_most_one_when_one_passage_holds_both_labels():
    both = f"{ALPHA.quote} {BETA.quote}"
    result = outcome([ALPHA, BETA], ranking(r1=both))
    assert result.ndcg == 1.0


# -- the report ---------------------------------------------------------------


def report(outcomes, refusals=(), k=10):
    return EvalReport(
        question_set=QuestionSet(name="hand", questions=()),
        config=RunConfig(retrieval_limit=k),
        outcomes=tuple(outcomes),
        refusals=tuple(refusals),
    )


def two_outcomes(**scope):
    return [
        outcome([ALPHA], ranking(r1=ALPHA.quote)),
        outcome([ALPHA], ranking(r3=ALPHA.quote), **scope),
    ]


def test_the_measures_are_macro_averages_at_k():
    measures = report(two_outcomes()).as_dict()["measures"]
    assert measures["hit@10"] == 1.0
    assert measures["mrr@10"] == 0.6667  # (1 + 1/3) / 2
    assert measures["ndcg@10"] == 0.75  # (1 + 0.5) / 2


def test_both_slices_carry_the_measures():
    slices = report(two_outcomes(scope_record="Paper")).as_dict()["slices"]
    assert slices["corpus"]["mrr@10"] == 1.0
    assert slices["record_scoped"]["mrr@10"] == 0.3333
    assert slices["record_scoped"]["ndcg@10"] == 0.5
    assert slices["record_scoped"]["hit@10"] == 1.0


def test_each_question_records_its_ranks_and_a_refusal_records_none():
    refusal = outcome([], ranking(), expects_refusal=True)
    data = report(two_outcomes(), refusals=[refusal]).as_dict()
    assert data["questions"][1]["ranks"] == (3,)
    assert data["questions"][1]["reciprocal_rank"] == 0.3333
    assert data["questions"][1]["ndcg"] == 0.5
    assert data["questions"][1]["hit"] == 1.0
    assert not {"ranks", "hit", "ndcg", "reciprocal_rank"} & set(data["refusals"][0])


def test_the_console_report_prints_them_beside_recall():
    text = report(two_outcomes()).render()
    lines = text.splitlines()
    recall = next(i for i, line in enumerate(lines) if "recall@10" in line)
    block = "\n".join(lines[recall : recall + 6])
    assert "hit@10" in block and "1.000" in block
    assert "mrr@10" in block and "0.667" in block
    assert "ndcg@10" in block and "0.750" in block


# -- run files ----------------------------------------------------------------


def test_a_current_run_file_keeps_its_measures(tmp_path):
    path = tmp_path / "new.json"
    path.write_text(
        json.dumps({"schema": RUN_SCHEMA, "runs": [report(two_outcomes()).as_dict()]}),
        encoding="utf-8",
    )
    assert load_run_file(path)["runs"][0]["measures"]["mrr@10"] == 0.6667


def test_an_older_run_file_loads_with_the_measures_absent_not_zero(tmp_path):
    older = {
        "runs": [
            {
                "config": {"retrieval_limit": 10},
                "measures": {"recall@10": 0.5},
                "slices": {"corpus": {"recall@10": 0.5}, "record_scoped": None},
                "questions": [{"question_id": "q1", "retrieved_hits": 1}],
            }
        ],
        "baseline": "no-reranking",
    }
    path = tmp_path / "old.json"
    path.write_text(json.dumps(older), encoding="utf-8")

    run = load_run_file(path)["runs"][0]

    for name in ("hit@10", "mrr@10", "ndcg@10"):
        assert run["measures"][name] is None
        assert run["slices"]["corpus"][name] is None
    assert run["measures"]["recall@10"] == 0.5
    assert "ranks" not in run["questions"][0]
