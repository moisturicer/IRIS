"""IR-1425: IRIS's own rank measures agree with ranx's (ADR-079 §13). Needs ranx."""

import pytest

ranx = pytest.importorskip("ranx")

from apps.ai.evaluation import comparison, trec  # noqa: E402
from apps.ai.evaluation.tests.compare_fixtures import (  # noqa: E402
    BASELINE,
    CANDIDATE,
    run,
)

PAIRS = {"recall@10": "recall@10", "hit@10": "hit_rate@10",
         "mrr@10": "mrr@10", "ndcg@10": "ndcg@10"}


@pytest.mark.parametrize("questions", [BASELINE, CANDIDATE], ids=["baseline", "candidate"])
@pytest.mark.parametrize("native, theirs", PAIRS.items())
def test_native_measures_equal_ranx_per_question(questions, native, theirs):
    fixture = run("r", questions)
    qrels, ranking = trec.export(fixture)
    expected = ranx.evaluate(ranx.Qrels(qrels), ranx.Run(ranking), theirs,
                             return_mean=False)
    ours = comparison.per_question(fixture, native)
    assert list(ours) == [q["question_id"] for q in questions]
    assert [round(v, 4) for v in ours.values()] == [round(float(v), 4) for v in expected]
