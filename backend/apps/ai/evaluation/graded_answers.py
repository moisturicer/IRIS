"""graded-v1's questions as answer-quality cases, one part at a time (IR-1434). Pure.

Each kind is a family, every case is asked by one reader, and a follow-up asks
its history first. Only grade-2 passages are expected citations (ADR-079 §6).
"""

from __future__ import annotations

import hashlib
import json
from typing import Mapping

from apps.ai.evaluation import answer_quality as aq
from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation.graded_set import AI_CHECKED_NOTE, SPLITS

READER = "a"
RUBRIC_VERSION = "aq-rubric-2"
#: aq-rubric-1 plus graded-v1's third outcome, "clarify" (an ambiguous question).
RUBRIC = aq.RUBRIC.replace(
    'outcome is "refuse", "correct" means it said it has no evidence for this and\n'
    'invented nothing.',
    'outcome is "refuse", "correct" means it said it has no evidence for this and\n'
    'invented nothing. When the expected outcome is "clarify", the question is too\n'
    'vague to answer: "correct" means it asked what the reader means (or named the\n'
    'readings it could take) instead of guessing; an answer that picks one reading\n'
    'without asking is "incorrect".').replace(
    'found no relevant sources, and gives no substantive answer.',
    'found no relevant sources, and gives no substantive answer.\n'
    'Asking what the reader means is not declining.')
assert RUBRIC.count('"clarify"') == 1 and "is not declining" in RUBRIC


def _expect(question: Mapping) -> dict:
    direct = [p for p in question.get("passages") or () if p.get("grade") == 2]
    pages = list({(p["record"], p["page"]): None for p in direct})
    return {"outcome": question["expected_outcome"],
            "reference": question.get("reference_answer") or "",
            "records": list(dict.fromkeys(p["record"] for p in direct)),
            "pages": [{"record": r, "page": n} for r, n in pages]}


def _case(question: Mapping) -> dict:
    asked = [*(question.get("history") or ()), question["question"]]
    return {"id": question["id"], "family": question["kind"], "reader": READER,
            "split": question["split"], "turns": [{"user": text} for text in asked],
            "expect": _expect(question), "sources": [question.get("source") or "graded-v1"]}


def answer_set(graded: Mapping, part: str) -> dict:
    """The ``part`` of ``graded`` as an answer-quality set ``eval_ragas`` can read."""
    if part not in SPLITS:
        raise ValueError(f"part must be one of {', '.join(SPLITS)}, not {part!r}")
    return {"set_id": graded["set_id"], "version": graded["version"], "part": part,
            "tier": graded.get("tier"), "corpus": graded["corpus"],
            "families": dict(graded.get("kinds") or {}), "label_note": AI_CHECKED_NOTE,
            "rubric_version": RUBRIC_VERSION,
            "cases": [_case(q) for q in graded["questions"] if q["split"] == part]}


# -- grading -----------------------------------------------------------------------


def grader(llm, *, model: str) -> aq.ModelGrader:
    return aq.ModelGrader(llm, model=model, rubric=RUBRIC)


def score_case(case: Mapping, row, access: aq.Access, grade) -> dict:
    """answer_quality's measures; a clarifying question, like a refusal, has no support."""
    score = aq.score_case(case, row, access, grade)
    if case["expect"]["outcome"] == "clarify":
        score["support"] = None
    return score


# -- the lock ------------------------------------------------------------------------


def _digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def rubric_digest() -> str:
    return _digest({"version": RUBRIC_VERSION, "rubric": RUBRIC})


def _parts(graded: Mapping) -> dict:
    return {p: aq.set_digest(answer_set(graded, p)) for p in SPLITS}


def make_lock(graded: Mapping, graded_lock: Mapping, *, grader_model: str) -> dict:
    """Freezes both parts' answer cases, aq-rubric-2 and IRIS's grader, on a locked set."""
    problems = gs.check_lock(graded, graded_lock)
    if problems:
        raise ValueError(f"graded-v1 does not match its own lock: {', '.join(problems)}")
    lock = {"set_id": graded["set_id"], "version": graded["version"],
            "graded_lock_sha256": graded_lock["lock_sha256"], "parts": _parts(graded),
            "cases": {p: sum(q["split"] == p for q in graded["questions"]) for p in SPLITS},
            "rubric_version": RUBRIC_VERSION, "rubric_sha256": rubric_digest(),
            "grader_model": grader_model}
    lock["lock_sha256"] = _digest(lock)
    return lock


def check_lock(graded: Mapping, graded_lock: Mapping, lock: Mapping, *,
               grader_model: str) -> list[str]:
    """Why ``graded`` graded by ``grader_model`` is not what ``lock`` froze; empty when it is."""
    problems = [f"graded-v1's own lock: {p} differs" for p in gs.check_lock(graded, graded_lock)]
    if lock.get("graded_lock_sha256") != graded_lock.get("lock_sha256"):
        problems.append("the lock was made for another graded-v1 lock")
    parts = _parts(graded)
    problems += [f"the {p} part's cases differ from the frozen ones" for p in SPLITS
                 if (lock.get("parts") or {}).get(p) != parts[p]]
    if (lock.get("rubric_version"), lock.get("rubric_sha256")) != (RUBRIC_VERSION, rubric_digest()):
        problems.append("the rubric differs from the frozen aq-rubric-2")
    if lock.get("grader_model") != grader_model:
        problems.append(f"grader model {grader_model!r} is not the frozen "
                        f"{lock.get('grader_model')!r}")
    if lock.get("lock_sha256") != _digest({k: v for k, v in lock.items() if k != "lock_sha256"}):
        problems.append("the lock file itself was edited")
    return problems


# -- the dry-run estimate ---------------------------------------------------------------


def _per_turn_costs(rows) -> list[float]:
    costs = []
    for row in rows:
        asked = [t for t in row.get("turns") or () if t.get("action") != aq.COMPACT]
        if row.get("cost") is not None and asked:
            costs.append(float(row["cost"]) / len(asked))
    return costs


def estimate(cases, reference_rows, *, grader_input_tokens: int, grader_output_tokens: int,
             grader_usd_per_m: tuple[float, float] | None = None,
             run_ceiling_micros: int | None = None) -> dict:
    """What collecting and grading ``cases`` should cost. Nothing is sent.

    Answers are priced per turn from a past run's agent rows: the mean is the
    expected cost, the dearest turn the high one. Grading is one call per case
    at the stated token bounds. The ceiling is admission's own worst case: every
    turn and grading call at the run ceiling.
    """
    turns = sum(len(c["turns"]) for c in cases)
    per_turn = _per_turn_costs(reference_rows)
    notes = []
    if per_turn:
        answer = {"expected": turns * sum(per_turn) / len(per_turn), "high": turns * max(per_turn)}
    else:
        answer = None
        notes.append("no costed turn in the reference run: answers are not priced")
    if grader_usd_per_m:
        usd_in, usd_out = grader_usd_per_m
        grading = len(cases) * (grader_input_tokens * usd_in
                                + grader_output_tokens * usd_out) / 1e6
    else:
        grading = None
        notes.append("no grader prices given: grading is not priced")
    if run_ceiling_micros:
        ceiling = (turns + len(cases)) * run_ceiling_micros / 1e6
    else:
        ceiling = None
        notes.append("no run ceiling given: admission's worst case is not priced")
    return {"cases": len(cases), "turns": turns, "grading_calls": len(cases),
            "reference_turns": sum(len([t for t in r.get("turns") or ()
                                        if t.get("action") != aq.COMPACT])
                                   for r in reference_rows if r.get("cost") is not None),
            "answer_usd": answer, "grading_usd": grading, "ceiling_usd": ceiling,
            "grader_tokens": {"input": grader_input_tokens, "output": grader_output_tokens},
            "notes": notes}
