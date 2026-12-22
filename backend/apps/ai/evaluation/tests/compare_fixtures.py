"""Hand-built retrieval-run-2 files for the IR-1425 comparison tests."""

import json

SET_SHA = "a" * 64
USER = "staff@cit.edu"


def question(qid, ranks, expected=None):
    expected = len(ranks) if expected is None else expected
    hits = sum(1 for rank in ranks if rank)
    return {
        "question_id": qid, "question": "?", "expected": expected,
        "retrieved_hits": hits, "final_hits": hits,
        "retrieved_count": 10, "final_count": 8, "ranks": list(ranks),
    }


def run(label, questions, *, k=10, sha=SET_SHA, user=USER, reranking=True):
    return {
        "question_set": {"name": "fixture", "questions": len(questions)},
        "config": {"label": label, "retrieval_limit": k, "reranking": reranking},
        "measures": {},
        "provenance": {"question_set_sha256": sha, "retrieved_as": user},
        "questions": questions,
        "refusals": [],
    }


#: Single and multiple labels, misses and ranks up to k; no two labels share a rank.
BASELINE = [
    question("q1", [3]),
    question("q2", [None]),
    question("q3", [1, 4]),
    question("q4", [2, None, 7]),
    question("q5", [10]),
    question("q6", [5]),
]
CANDIDATE = [
    question("q1", [1]),
    question("q2", [2]),
    question("q3", [1, 4]),
    question("q4", [None, None, 3]),
    question("q5", [1]),
    question("q6", [5]),
]


def write(path, *runs, schema="retrieval-run-2"):
    data = {"runs": list(runs), "baseline": runs[0]["config"]["label"]}
    if schema:
        data["schema"] = schema
    path.write_text(json.dumps(data), encoding="utf-8")
    return path
