"""One retrieval run as TREC qrels and run (IR-1425, ADR-079 §13).

A run file keeps each label's rank, not the passages, so documents are named
from the question: label ``i`` of ``q`` is ``q#i``, and an unlabelled rank
``r`` is ``q@r``. Score is ``k - rank + 1``.

Two labels matched by one passage share a rank and a score here. ranx then
places one of them a rank lower, so its nDCG can read below IRIS's own.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def export(run: dict[str, Any]) -> tuple[dict, dict]:
    """``(qrels, run)`` as ranx's dict-of-dicts, answerable questions only."""
    k = run["config"]["retrieval_limit"]
    qrels: dict[str, dict[str, int]] = {}
    ranking: dict[str, dict[str, int]] = {}
    for q in run["questions"]:
        qid = q["question_id"]
        qrels[qid] = {f"{qid}#{i}": 1 for i in range(q["expected"])}
        labelled = {}
        for i, rank in enumerate(q["ranks"]):
            if rank:
                labelled.setdefault(rank, []).append(f"{qid}#{i}")
        scores = {}
        for rank in range(1, k + 1):
            for doc in labelled.get(rank, [f"{qid}@{rank}"]):
                scores[doc] = k - rank + 1
        ranking[qid] = scores
    return qrels, ranking


def write(run: dict[str, Any], stem: Path) -> tuple[Path, Path]:
    """Write ``<stem>.qrels`` and ``<stem>.run`` in TREC's text format."""
    qrels, ranking = export(run)
    tag = run["config"]["label"]
    qrels_path = stem.with_name(stem.name + ".qrels")
    run_path = stem.with_name(stem.name + ".run")
    qrels_path.write_text(
        "".join(f"{qid} 0 {doc} {rel}\n"
                for qid, docs in qrels.items() for doc, rel in docs.items()),
        encoding="utf-8",
    )
    lines = []
    for qid, docs in ranking.items():
        ordered = sorted(docs.items(), key=lambda item: -item[1])
        lines += [f"{qid} Q0 {doc} {n} {score} {tag}\n"
                  for n, (doc, score) in enumerate(ordered, start=1)]
    run_path.write_text("".join(lines), encoding="utf-8")
    return qrels_path, run_path
