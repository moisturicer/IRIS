"""Pooling: grade the passages no label covers, and report the distractor share (ADR-079 §7, IR-1431).

Pure. After a comparison, every passage in any compared configuration's top 10 that no
label of its question covers is graded under §6's two-model rule. Agreed grades join the
set as a new version; a disagreement leaves the passage unlabelled. The distractor share
is the part of a run's final set that the answer key grades 0.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Optional, Sequence

from . import graded_set as gs
from . import label_check as lc
from .labels import MAX_QUOTE_WORDS, MIN_QUOTE_CHARS, MIN_QUOTE_WORDS, Label, normalize

DEFAULT_K = 10
QUOTE_WORDS = min(24, MAX_QUOTE_WORDS)
QUOTE_STEP = 8
POOL_NOTE = "pooled grades are AI-checked, not human-checked"


class PoolingError(ValueError):
    """A pool cannot be built, graded or applied."""


@dataclass(frozen=True)
class Chunk:
    """A passage as the labels match against it, with the text beside it that overlaps."""

    chunk_id: int
    record_id: int
    record_title: str
    source_page: Optional[int]
    content: str
    neighbours: tuple[str, ...] = ()
    regions: tuple = ()


@dataclass(frozen=True)
class Candidate:
    question_id: str
    n: int
    chunk: Chunk
    quote: str
    configs: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    candidates: tuple[Candidate, ...]
    #: Passages left out, by reason: ``labelled``, ``unreadable``, ``no_quote``,
    #: ``not_pooled`` (a kind with no passages) and ``unknown_question``.
    skipped: dict
    k: int
    configs: tuple[str, ...]


# -- runs -------------------------------------------------------------------------


def ranked_ids(run_file: Mapping, *, k: int = DEFAULT_K, name: str = "run") -> dict[str, dict[str, list[int]]]:
    """Each configuration's top ``k`` chunk ids per question, in rank order."""
    out: dict[str, dict[str, list[int]]] = {}
    for run in run_file.get("runs") or ():
        label = run["config"]["label"]
        if label in out:
            raise PoolingError(f"{name}: two runs are labelled {label!r}")
        per_question: dict[str, list[int]] = {}
        for outcome in run.get("questions") or ():
            rows = [r for r in outcome.get("ranked") or () if r.get("chunk_id") is not None
                    and r.get("rank") is not None and r["rank"] <= k]
            if rows:
                per_question[str(outcome["question_id"])] = [
                    r["chunk_id"] for r in sorted(rows, key=lambda r: r["rank"])]
        if not per_question:
            raise PoolingError(f"{name}: {label!r} records no ranked passages by chunk id; "
                               "run the comparison again to pool it")
        out[label] = per_question
    if not out:
        raise PoolingError(f"{name} holds no runs")
    return out


def merge_runs(files: Iterable[tuple[str, Mapping]], *, k: int = DEFAULT_K
               ) -> dict[str, dict[str, list[int]]]:
    merged: dict[str, dict[str, list[int]]] = {}
    for name, run_file in files:
        for label, per_question in ranked_ids(run_file, k=k, name=name).items():
            if label in merged:
                raise PoolingError(f"the configuration {label!r} is in two run files")
            merged[label] = per_question
    return merged


def final_ids(outcome: Mapping, ranked_rows: Optional[Sequence[Mapping]] = None) -> tuple[list[int], int]:
    """The chunk ids a run gave the model for one question, and how many it cannot name.

    A final row names its chunk itself or by its rank in the ranked list; a passage
    added from a section (no rank) cannot be named.
    """
    by_rank = {r["rank"]: r.get("chunk_id") for r in ranked_rows or outcome.get("ranked") or ()}
    ids, unnamed = [], 0
    for row in outcome.get("final") or ():
        chunk_id = row.get("chunk_id")
        if chunk_id is None and row.get("rank") is not None:
            chunk_id = by_rank.get(row["rank"])
        if chunk_id is None:
            unnamed += 1
        else:
            ids.append(chunk_id)
    return ids, unnamed


# -- what a label covers ----------------------------------------------------------


def grade_of(question: Mapping, chunk: Chunk) -> Optional[int]:
    """The grade the question's key gives ``chunk``, or None when no label covers it."""
    grades = [p["grade"] for p in question.get("passages") or ()
              if Label(record=p["record"], quote=p["quote"], page=p.get("page")).matches(chunk)]
    return max(grades) if grades else None


def quote_for(chunk: Chunk) -> Optional[str]:
    """A quote that names this chunk and none of the text overlapping it, or None."""
    words = chunk.content.split()
    others = [normalize(t) for t in chunk.neighbours]
    starts = list(range(0, max(len(words) - QUOTE_WORDS, 0) + 1, QUOTE_STEP))
    if len(words) > QUOTE_WORDS and starts[-1] != len(words) - QUOTE_WORDS:
        starts.append(len(words) - QUOTE_WORDS)
    for start in starts:
        quote = " ".join(words[start:start + QUOTE_WORDS])
        if (len(quote.split()) >= MIN_QUOTE_WORDS and len(quote) >= MIN_QUOTE_CHARS
                and not any(normalize(quote) in other for other in others)):
            return quote
    return None


# -- plan -------------------------------------------------------------------------


def plan(data: Mapping, ranked: Mapping[str, Mapping[str, Sequence[int]]],
         resolve: Callable[[Iterable[int]], Mapping[int, Chunk]], *, k: int = DEFAULT_K) -> Plan:
    """Every unlabelled passage in any configuration's top ``k``, once, with who ranked it."""
    skipped = {"labelled": 0, "unreadable": 0, "no_quote": 0, "not_pooled": 0,
               "unknown_question": 0}
    questions = {str(q["id"]): q for q in data.get("questions") or ()}
    skipped["unknown_question"] = len({qid for per in ranked.values() for qid in per
                                       if qid not in questions})
    wanted = {c for per in ranked.values() for qid, ids in per.items() if qid in questions
              for c in ids}
    chunks = resolve(sorted(wanted))
    candidates: list[Candidate] = []
    for qid, question in questions.items():
        by_chunk: dict[int, list[tuple[int, str]]] = {}
        for label, per in ranked.items():
            for position, chunk_id in enumerate(per.get(qid, ())[:k], 1):
                by_chunk.setdefault(chunk_id, []).append((position, label))
        if not by_chunk:
            continue
        if question["kind"] in gs.NO_PASSAGE_KINDS:
            skipped["not_pooled"] += len(by_chunk)
            continue
        order = sorted(by_chunk, key=lambda c: (min(p for p, _ in by_chunk[c]), c))
        n = 0
        for chunk_id in order:
            chunk = chunks.get(chunk_id)
            if chunk is None:
                skipped["unreadable"] += 1
            elif grade_of(question, chunk) is not None:
                skipped["labelled"] += 1
            elif (quote := quote_for(chunk)) is None:
                skipped["no_quote"] += 1
            else:
                n += 1
                candidates.append(Candidate(qid, n, chunk, quote,
                                            tuple(label for label in ranked if any(l == label for _, l in by_chunk[chunk_id]))))
    return Plan(tuple(candidates), skipped, k, tuple(ranked))


def items(data: Mapping, pool: Plan) -> list[lc.Item]:
    """One grading request per question: its text and earlier turns, and its unlabelled passages."""
    by_question: dict[str, list[Candidate]] = {}
    for c in pool.candidates:
        by_question.setdefault(c.question_id, []).append(c)
    by_id = {str(q["id"]): q for q in data.get("questions") or ()}
    return [lc.Item(qid, by_id[qid].get("resolved_question") or by_id[qid]["question"],
                    tuple(by_id[qid].get("history") or ()),
                    tuple({"paper": c.chunk.record_title, "page": c.chunk.source_page,
                           "text": c.chunk.content} for c in rows))
            for qid, rows in by_question.items()]


def pool_digest(data: Mapping, pool: Plan) -> str:
    """What a paid estimate covers: the set, the cut-off and every passage to grade."""
    return gs._digest({"set": gs.set_digest(data), "k": pool.k,
                       "candidates": [[c.question_id, c.chunk.chunk_id, c.quote]
                                      for c in pool.candidates]})


# -- the record -------------------------------------------------------------------


def make_record(data: Mapping, pool: Plan, run: Mapping, *, checkers: Sequence[str],
                answer_model: str, estimate_id: str, run_files: Sequence[Mapping]) -> dict:
    return {"set_id": data.get("set_id"), "version": data.get("version"),
            "set_sha256": gs.set_digest(data), "pool_sha256": pool_digest(data, pool),
            "k": pool.k, "configs": list(pool.configs), "run_files": list(run_files),
            "prompt_version": lc.PROMPT_VERSION, "prompt_sha256": lc.prompt_digest(),
            "checkers": list(checkers), "answer_model": answer_model,
            "estimate_ids": [estimate_id], "calls": run["calls"], "skipped": dict(pool.skipped),
            "candidates": [{"question_id": c.question_id, "n": c.n, "chunk_id": c.chunk.chunk_id,
                            "record": c.chunk.record_title, "page": c.chunk.source_page,
                            "quote": c.quote, "configs": list(c.configs)}
                           for c in pool.candidates],
            "results": copy.deepcopy(run["results"]), "note": POOL_NOTE}


def agreement(record: Mapping) -> dict:
    """Grades both checkers gave alike, the passages they split on, and any left ungraded."""
    agreed, disagreements, unchecked = [], [], []
    for c in record["candidates"]:
        given = {}
        for model in record["checkers"]:
            outcome = (record["results"].get(c["question_id"]) or {}).get(model) or {}
            grades = outcome.get("grades")
            given[model] = grades[c["n"] - 1] if grades else None
        row = {**{k: c[k] for k in ("question_id", "n", "chunk_id", "record", "page", "quote")},
               "grades": given}
        if any(g is None for g in given.values()):
            unchecked.append(row)
        elif len(set(given.values())) == 1:
            agreed.append({**row, "grade": next(iter(given.values()))})
        else:
            disagreements.append(row)
    return {"passages": len(record["candidates"]), "agreed": agreed,
            "disagreements": disagreements, "unchecked": unchecked}


# -- the new set version ----------------------------------------------------------


def _passage_keys(record: str, quote: str) -> tuple:
    return ("passage", str(record), normalize(quote))


def apply_pool(data: Mapping, record: Mapping, *, drop_unchecked: bool = False) -> tuple[dict, dict]:
    """The set with the agreed grades added as a new version. No question changes its part."""
    if record.get("set_sha256") != gs.set_digest(data):
        raise PoolingError("the pool is for another version of the set")
    summary = agreement(record)
    if summary["unchecked"] and not drop_unchecked:
        raise PoolingError(f"{len(summary['unchecked'])} passages are ungraded; "
                           "resume the pool before applying it")
    new = copy.deepcopy(dict(data))
    parts = {str(q["id"]): q.get("split") for q in new["questions"]}
    by_id = {str(q["id"]): q for q in new["questions"]}
    held: dict[str, set] = {s: set() for s in gs.SPLITS}
    for q in new["questions"]:
        for key in gs._leak_keys(q):
            held[q.get("split")].add(key)
    added = {g: 0 for g in gs.GRADES}
    withheld = []
    for row in summary["agreed"]:
        q = by_id[row["question_id"]]
        key = _passage_keys(row["record"], row["quote"])
        other = next(s for s in gs.SPLITS if s != q["split"])
        if row["grade"] in (1, 2) and key in held[other]:
            withheld.append(row)
            continue
        q["passages"].append({"record": row["record"], "page": row["page"],
                              "quote": row["quote"], "grade": row["grade"], "pooled": True})
        if row["grade"] in (1, 2):
            held[q["split"]].add(key)
        added[row["grade"]] += 1
    if {qid: q.get("split") for qid, q in by_id.items()} != parts:
        raise PoolingError("pooling must not move a question between parts")
    version = new.get("version")
    new["version"] = version + 1 if isinstance(version, int) else version
    report = {"passages": summary["passages"], "added": added,
              "disagreements": len(summary["disagreements"]),
              "unchecked": len(summary["unchecked"]), "withheld_to_avoid_a_leak": len(withheld)}
    new["pooling"] = [*(new.get("pooling") or ()), {
        "parent_version": version, "parent_set_sha256": record["set_sha256"],
        "record_sha256": gs._digest({k: v for k, v in record.items() if k != "agreement"}),
        "checkers": list(record["checkers"]), "answer_model": record["answer_model"],
        "configs": list(record["configs"]), "k": record["k"], **report,
        "note": POOL_NOTE}]
    old_leaks = {(r["kind"], r["record"], r["text"]) for r in gs.leaks(data["questions"])}
    new_leaks = {(r["kind"], r["record"], r["text"]) for r in gs.leaks(new["questions"])}
    if new_leaks - old_leaks:
        raise PoolingError("pooling would put a passage in both parts")
    return new, report


# -- distractor share -------------------------------------------------------------


def distractor_share(data: Mapping, finals: Mapping[str, Sequence[Chunk]], *,
                     unnamed: int = 0) -> dict:
    """Grade-0 passages among those given to the model (ADR-079 §2).

    Over passages the answer key grades; one no label covers, or the run cannot name,
    is counted apart and left out of the denominator.
    """
    questions = {str(q["id"]): q for q in data.get("questions") or ()
                 if q.get("passages") and q["kind"] not in gs.NO_PASSAGE_KINDS}
    given = graded = irrelevant = ungraded = 0
    rows = []
    for qid, chunks in finals.items():
        if qid not in questions:
            continue
        grades = [grade_of(questions[qid], c) for c in chunks]
        known = [g for g in grades if g is not None]
        given += len(chunks)
        graded += len(known)
        ungraded += len(chunks) - len(known)
        zeros = sum(1 for g in known if g == 0)
        irrelevant += zeros
        rows.append({"question_id": qid, "given": len(chunks), "graded": len(known),
                     "irrelevant": zeros})
    ratios = [r["irrelevant"] / r["graded"] for r in rows if r["graded"]]
    return {"questions": len(rows), "given": given, "graded": graded, "irrelevant": irrelevant,
            "ungraded": ungraded + unnamed, "unnamed": unnamed,
            "share": irrelevant / graded if graded else None,
            "macro_share": sum(ratios) / len(ratios) if ratios else None,
            "by_question": rows}
