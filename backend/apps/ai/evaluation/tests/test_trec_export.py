"""IR-1425: a retrieval run as TREC qrels and run. No ranx, no database."""

from apps.ai.evaluation import trec
from apps.ai.evaluation.tests.compare_fixtures import question, run


def test_each_label_is_a_relevant_document_named_by_its_index():
    qrels, _ = trec.export(run("r", [question("q4", [2, None, 7])]))
    assert qrels == {"q4": {"q4#0": 1, "q4#1": 1, "q4#2": 1}}


def test_a_matched_label_holds_its_rank_and_unlabelled_ranks_are_filler():
    _, ranking = trec.export(run("r", [question("q4", [2, None, 7])], k=10))
    scores = ranking["q4"]
    assert scores["q4#0"] == 9  # k - rank + 1
    assert scores["q4#2"] == 4
    assert "q4#1" not in scores
    assert scores["q4@1"] == 10 and scores["q4@10"] == 1
    assert "q4@2" not in scores and "q4@7" not in scores
    assert len(scores) == 10


def test_trec_text_has_the_standard_columns(tmp_path):
    qrels_path, run_path = trec.write(
        run("no-reranking", [question("q1", [1])], k=2), tmp_path / "x"
    )
    assert qrels_path.read_text().splitlines() == ["q1 0 q1#0 1"]
    assert run_path.read_text().splitlines() == [
        "q1 Q0 q1#0 1 2 no-reranking",
        "q1 Q0 q1@2 2 1 no-reranking",
    ]
