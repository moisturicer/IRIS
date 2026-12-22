"""graded-v1's questions as answer-quality cases, one part at a time (IR-1434). Pure.

Each kind is a family, every case is asked by one reader, and a follow-up asks
its history first. Only grade-2 passages are expected citations (ADR-079 §6).
"""

from __future__ import annotations

from typing import Mapping

from apps.ai.evaluation import answer_quality as aq
from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation.graded_set import AI_CHECKED_NOTE, SPLITS

READER = "a"
#: grade_all retries a reply that breaks the rubric once.
GRADING_ATTEMPTS = 2
RUBRIC_VERSION = "aq-rubric-2"
_CLARIFY = (
    ('outcome is "refuse", "correct" means it said it has no evidence for this and\n'
     'invented nothing.',
     'outcome is "refuse", "correct" means it said it has no evidence for this and\n'
     'invented nothing. When the expected outcome is "clarify", the question is too\n'
     'vague to answer: "correct" means it asked what the reader means (or named the\n'
     'readings it could take) instead of guessing; an answer that picks one reading\n'
     'without asking is "incorrect".'),
    ('found no relevant sources, and gives no substantive answer.',
     'found no relevant sources, and gives no substantive answer.\n'
     'Asking what the reader means is not declining.'),
)


def _rubric() -> str:
    """aq-rubric-1 plus graded-v1's third outcome, "clarify"."""
    rubric = aq.RUBRIC
    for old, new in _CLARIFY:
        if rubric.count(old) != 1:
            raise RuntimeError("aq-rubric-1 changed; aq-rubric-2 cannot be built from it")
        rubric = rubric.replace(old, new)
    return rubric


RUBRIC = _rubric()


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


def family_problems(*, runtime_model: str, grader_model: str) -> list[str]:
    """ADR-079 §8: the answering model and IRIS's grader come from different vendors."""
    named = {"the answering model": runtime_model, "IRIS's grader": grader_model}
    bare = [f"{role} {m!r} names no vendor" for role, m in named.items() if "/" not in m]
    if bare:
        return bare
    if runtime_model.split("/", 1)[0] == grader_model.split("/", 1)[0]:
        return [f"the answering model and IRIS's grader share the "
                f"{runtime_model.split('/', 1)[0]} family"]
    return []


def grader(llm, *, model: str) -> aq.ModelGrader:
    return aq.ModelGrader(llm, model=model, rubric=RUBRIC)


def score_case(case: Mapping, row, access: aq.Access, grade) -> dict:
    """answer_quality's measures; a clarifying question, like a refusal, has no support."""
    score = aq.score_case(case, row, access, grade)
    if case["expect"]["outcome"] == "clarify":
        score["support"] = None
    return score


# -- the lock ------------------------------------------------------------------------


_digest = aq._digest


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


def _asked(row) -> int:
    return sum(t.get("action") != aq.COMPACT for t in row.get("turns") or ())


def _per_turn_costs(rows) -> list[float]:
    return [float(r["cost"]) / _asked(r) for r in rows if r.get("cost") is not None and _asked(r)]


def estimate(cases, reference_rows, *, grader_input_tokens: int, grader_output_tokens: int,
             grader_usd_per_m: tuple[float, float] | None = None,
             run_ceiling_micros: int | None = None) -> dict:
    """Expected and high answer cost per past turn, grading per call, and admission's ceiling."""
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
        ceiling = (turns + GRADING_ATTEMPTS * len(cases)) * run_ceiling_micros / 1e6
    else:
        ceiling = None
        notes.append("no run ceiling given: admission's worst case is not priced")
    return {"cases": len(cases), "turns": turns, "grading_calls": len(cases),
            "reference_turns": sum(_asked(r) for r in reference_rows if r.get("cost") is not None),
            "answer_usd": answer, "grading_usd": grading, "ceiling_usd": ceiling,
            "grader_tokens": {"input": grader_input_tokens, "output": grader_output_tokens},
            "notes": notes}


# -- the run record and report ------------------------------------------------------------

ENGINE = "agent"
TICKET = "IR-1434"
CHECKPOINT_SCHEMA = "graded-answers-checkpoint-1"


def _reached_runtime(row) -> bool:
    return not row.get("error") and all(
        t.get("runtime_run_id") or t.get("outcome") == "compacted" for t in row.get("turns") or ())


def resume_split(cases, rows) -> tuple[dict, list]:
    """Rows to keep, and cases to collect again: only those that never reached the runtime."""
    kept = {c["id"]: rows[c["id"]] for c in cases
            if c["id"] in rows and _reached_runtime(rows[c["id"]])}
    return kept, [c for c in cases if c["id"] not in kept]


def checkpoint_problems(checkpoint, **pins) -> list[str]:
    """A resume continues the same run, so every pin must match."""
    if checkpoint.get("schema") != CHECKPOINT_SCHEMA:
        return ["not a graded-answers checkpoint"]
    return [f"{key}: the checkpoint has {checkpoint.get(key)!r}, this run {value!r}"
            for key, value in pins.items() if checkpoint.get(key) != value]


def summarize(scores, families) -> dict:
    return {"overall": aq._measures(scores),
            "families": {f: aq._measures([s for s in scores if s["family"] == f])
                         for f in families if any(s["family"] == f for s in scores)}}


def run_record(data, *, rows, grades, access: aq.Access, not_run, conditions, run_id, lock,
               grader_model, runtime_model, campaign_key, depth, data_policy, set_file_sha256,
               grading_problems, collection_seconds) -> dict:
    """The agent's answers on one part, graded and scored, in the shape eval_ragas reads."""
    scores = [score_case(c, rows[ENGINE].get(c["id"]), access, (grades.get(ENGINE) or {})
                         .get(c["id"])) for c in data["cases"]]
    return {
        "schema": "answer-quality-run-1", "run_id": run_id, "ticket": TICKET,
        "set_id": data["set_id"], "version": data["version"], "part": data["part"],
        "set_sha256": aq.set_digest(data), "set_file_sha256": set_file_sha256, "lock": lock,
        "grader_model": grader_model, "rubric_version": RUBRIC_VERSION,
        "engines": {ENGINE: "runtime"},
        "models": {"answer": runtime_model, "runtime": runtime_model},
        "runtime": {"url_declared": True, "depth": depth}, "data_policy": data_policy,
        "campaign_key": campaign_key, "access": access.as_dict(), "conditions": list(conditions),
        "collection_seconds": collection_seconds, "rows": rows, "not_run": list(not_run),
        "grades": grades, "grading_problems": list(grading_problems),
        "scores": {ENGINE: scores},
        "summaries": {ENGINE: summarize(scores, data.get("families") or {})},
        "label_note": AI_CHECKED_NOTE,
    }


_COLUMNS = (("correctness", "correct", aq._pct), ("support", "cited support", aq._pct),
            ("page_accuracy", "page", aq._pct), ("refusal_accuracy", "refusal", aq._pct),
            ("false_refusals", "false refusals", str), ("leaks", "leaks", str),
            ("failures", "failed", str),
            ("cost_per_question_usd", "US$/q", lambda v: "n/a" if v is None else f"{v:.4f}"),
            ("p95_latency_ms", "p95 ms", lambda v: "n/a" if v is None else str(v)))


def _row(label, m) -> str:
    return (f"| {label} | {m['questions']} | "
            + " | ".join(fmt(m[key]) for key, _, fmt in _COLUMNS) + " |")


def render_markdown(record) -> str:
    summary = record["summaries"][ENGINE]
    lines = [f"# Answer quality — {record['set_id']} v{record['version']}, {record['part']} part",
             "", f"The runtime agent ({record['models']['runtime']}), graded by IRIS's grader "
             f"({record['grader_model']}, {record['rubric_version']}). This run gives no "
             "verdict: ADR-079 §3 needs Ragas to pass an answer too.", ""]
    ungraded = summary["overall"]["ungraded"]
    if ungraded:
        lines += [f"{ungraded} answers were not graded; rescore before reading these figures.", ""]
    for heading, items in (("Condition problems", record["conditions"]),
                           ("Not run (counted as failures)", record["not_run"]),
                           ("Grading problems", record["grading_problems"])):
        if items:
            lines += [f"{heading}:", *[f"- {i}" for i in items], ""]
    lines += ["| kind | n | " + " | ".join(c[1] for c in _COLUMNS) + " |",
              "|" + "---|" * (len(_COLUMNS) + 2), _row("overall", summary["overall"])]
    lines += [_row(kind, m) for kind, m in summary["families"].items()]
    lines += ["", f"Labels {AI_CHECKED_NOTE}. Proxy corpus only: never a finding about CIT-U "
              "research (ADR-023)."]
    return "\n".join(lines) + "\n"
