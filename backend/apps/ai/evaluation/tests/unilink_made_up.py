"""A made-up corpus and benchmarks in the shapes the real sources have (IR-1457)."""

import json
from dataclasses import asdict

from apps.ai.evaluation.unilink_corpus import FIELDS, Listing

# The first forty papers share an author two by two.
AUTHORS = {f"p{i}": (f"team:{i // 2 if i < 40 else i}",) for i in range(104)}


def summary(key):
    own = " ".join(f"{key.replace(':', '')}w{i}" for i in range(70))
    return f"{own}. " + " ".join(f"Sentence {i} says how the river carries sand." for i in range(12)) \
        + " We use survey data."


def listings():
    for name in FIELDS:
        for i in range(26):
            for source, country, licence in (("ukri", "UK", "OGL"), ("nsf", "US", "PD"), ("plos", "", "CC BY")):
                key = f"{source}:{name}{i}"
                team = (f"team:{key}",) if country else ()
                yield Listing(key, f"{country or 'Paper'} {name} {i}", summary(key), name, country, team, licence)
    # A second listing of one award, and a workshop.
    yield Listing("nsf:zz", "Collaborative Research: US ecology 0", summary("nsf:other"), "ecology", "US", ("team:zz",))
    yield Listing("nsf:ws", "Workshop on rivers", summary("nsf:ws"), "ecology", "US", ())


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def write_listings(cache):
    write(cache / "listings/all.jsonl", [asdict(row) for row in listings()])


def write_benchmarks(cache):
    """207 questions from 104 papers; 26 fields with 50 problems from 25 papers each."""
    write(cache / "scholarcatalyst/queries.jsonl", [
        {"id": f"q{i}", "paper_id": f"p{i // 2}", "question": f"Question {i}", "type": "core_query",
         "paper_domain": "cs.LG"} for i in range(207)]
        + [{"id": "narrow", "paper_id": "p0", "question": "x", "type": "subfield_query", "paper_domain": "cs.LG"}])
    write(cache / "scholarcatalyst/core_query.jsonl", [
        {"query_id": f"q{i}", "positive_docs": [{"id": "d1", "author_rationale": "made up"}],
         "hard_negatives": [{"id": "d2"}]} for i in range(207)])
    write(cache / "scholarcatalyst/corpus.jsonl", [{"id": f"d{i}", "title": f"T{i}", "text": f"B{i}"} for i in range(4)])
    (cache / "scholarcatalyst/authors.json").write_text(json.dumps(AUTHORS))
    write(cache / "cpr/eval.jsonl", [
        {"query_id": f"c{f}-{i}", "query": f"Problem {i}", "field": f"Field {f}", "q_corpusid": 1000 * f + i // 2,
         "positive": {"corpusid": 1}, "negatives": [{"corpusid": 2, "stratum": "x", "judge_score": 1}]}
        for f in range(26) for i in range(50)])
    write(cache / "cpr/papers.jsonl", [{"corpusid": 1, "title": "A", "abstract": None},
                                       {"corpusid": 2, "title": "B", "abstract": "Text"}])
