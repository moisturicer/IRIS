"""The Ragas lock, the dry-run estimate and the Ragas report (IR-1428, ADR-079 §3–§5).

Pure: imports no Ragas, so CI tests it without ``requirements/evaluation.txt``.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from typing import Mapping, Sequence

from apps.ai.evaluation import answer_quality as aq
from apps.ai.evaluation.conversation_scoring import wilson
from apps.ai.evaluation.ragas_calls import MODES, PAIRED, worst_case_call_usd

LOCK_SCHEMA = "ragas-lock-1"
EDITED = "the Ragas lock was edited, or is not a Ragas lock"
#: Metrics that decide a pass (ADR-079 §3); each needs a pass mark.
GRADED = PAIRED
DIAGNOSTICS = ("context_recall",)
METRIC_SETTINGS = {"faithfulness": {},
                   "factual_correctness": {"mode": "f1", "atomicity": "low", "coverage": "low"},
                   "context_recall": {}}
#: The spike's measured steps behind each metric (``ir1427_measurements.json``).
STEPS = {"faithfulness": ("faithfulness:statements", "faithfulness:verdicts"),
         "factual_correctness": ("factual:claims(answer)", "factual:verdicts(vs reference)",
                                 "factual:claims(reference)", "factual:verdicts(vs answer)"),
         # One call, unmeasured: priced as the faithfulness check, which carries the same passages.
         "context_recall": ("faithfulness:verdicts",)}


def _digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def _mark_problem(name, mark) -> str | None:
    if mark is None:
        return f"no pass mark for {name}"
    if isinstance(mark, bool) or not isinstance(mark, (int, float)) or not 0 <= mark <= 1:
        return f"the pass mark for {name} must be a number between 0 and 1, not {mark!r}"
    return None


def make_lock(*, ragas_version: str, grader_model: str, prompt_sha256: str,
              pass_marks: Mapping[str, float], structured_output: str,
              diagnostics: Sequence[str] = (), max_tokens: int = 2048) -> dict:
    """Freeze what a Ragas score depends on, pass marks included (ADR-079 §4).

    One reask and two vendor retries: IR-1427's recommended settings.
    """
    problems = [p for name in GRADED if (p := _mark_problem(name, pass_marks.get(name)))]
    problems += [f"{name} has no pass mark to freeze" for name in pass_marks if name not in GRADED]
    problems += [f"{name} is not a Ragas diagnostic" for name in diagnostics
                 if name not in DIAGNOSTICS]
    if structured_output not in MODES:
        problems.append(f"structured output {structured_output!r} is not one of {', '.join(MODES)}")
    if problems:
        raise ValueError("; ".join(problems))
    names = (*GRADED, *(d for d in DIAGNOSTICS if d in diagnostics))
    lock = {"schema": LOCK_SCHEMA, "ragas_version": ragas_version, "grader_model": grader_model,
            "metrics": {name: dict(METRIC_SETTINGS[name]) for name in names},
            "diagnostics": [d for d in names if d in DIAGNOSTICS],
            "pass_marks": {name: float(pass_marks[name]) for name in GRADED},
            "structured_output": structured_output, "max_tokens": max_tokens,
            "reasks": 1, "sdk_retries": 2, "prompt_sha256": prompt_sha256}
    lock["lock_sha256"] = _digest(lock)
    return lock


def metric_names(lock: Mapping) -> tuple[str, ...]:
    return tuple(lock["metrics"])


def lock_intact(lock: Mapping) -> bool:
    body = {k: v for k, v in lock.items() if k != "lock_sha256"}
    return lock.get("schema") == LOCK_SCHEMA and lock.get("lock_sha256") == _digest(body)


def check_lock(lock: Mapping, *, ragas_version: str, grader_model: str,
               prompt_sha256: str) -> list[str]:
    """Why scoring now would differ from what ``lock`` froze; empty when it would not."""
    if not lock_intact(lock):
        return [EDITED]
    problems = []
    if lock["ragas_version"] != ragas_version:
        problems.append(f"Ragas {ragas_version} is installed, not the frozen "
                        f"{lock['ragas_version']}")
    if lock["grader_model"] != grader_model:
        problems.append(f"grader model {grader_model!r} is not the frozen "
                        f"{lock['grader_model']!r}")
    if lock["prompt_sha256"] != prompt_sha256:
        problems.append("Ragas's metric prompts differ from the frozen ones")
    return problems


def estimate(cases: int, lock: Mapping, measurements: Mapping, *,
             usd_per_m_in: float | None = None, usd_per_m_out: float | None = None) -> dict:
    """Calls, tokens and cost for ``cases``, from the IR-1427 spike's measured steps.

    Worst case bills every attempt at the full output limit; failed HTTP is unbilled.
    """
    mode = lock["structured_output"]
    if mode not in measurements["modes"]:
        raise ValueError(f"the spike measured no {mode!r} structured output")
    measured = measurements["modes"][mode]["steps"]
    steps = [measured[s] for name in metric_names(lock) for s in STEPS[name]]
    attempts, retries = lock["reasks"] + 1, lock["sdk_retries"]
    priced = usd_per_m_in is not None and usd_per_m_out is not None
    expected_in = sum(s["prompt_mean"] for s in steps)
    expected_out = sum(s["completion_mean"] for s in steps)
    worst = sum(worst_case_call_usd(
        s["prompt_max"] + lock["max_tokens"], max_tokens=lock["max_tokens"], attempts=attempts,
        sdk_retries=0, reask_tokens=measurements["reask_tokens"], usd_per_m_in=usd_per_m_in,
        usd_per_m_out=usd_per_m_out) for s in steps) if priced else None
    notes = ["tokens are the spike's Qwen2 estimates of the grader's own count"]
    if "context_recall" in lock["metrics"]:
        notes.append("context_recall was not measured by IR-1427; its one call is priced "
                     "as the faithfulness check, which carries the same passages")
    return {"cases": cases, "calls_per_case": len(steps), "expected_calls": cases * len(steps),
            "worst_case_requests": cases * len(steps) * attempts * (retries + 1),
            "expected_input_tokens": round(cases * expected_in),
            "expected_output_tokens": round(cases * expected_out),
            "expected_usd": (cases * (expected_in * usd_per_m_in + expected_out * usd_per_m_out)
                             / 1e6) if priced else None,
            "worst_case_usd": cases * worst if priced else None, "notes": notes}


def _score(value):
    return None if value is None or (isinstance(value, float) and math.isnan(value)) else value


def judge(results: Sequence[Mapping], lock: Mapping) -> list[dict]:
    """Each case's pass per graded metric; a case passes Ragas only when every one does."""
    judged = []
    for result in results:
        scores = {name: _score(result["scores"].get(name)) for name in metric_names(lock)}
        passes = {name: None if scores[name] is None else scores[name] >= mark
                  for name, mark in lock["pass_marks"].items()}
        judged.append({**result, "scores": scores, "passes": passes,
                       "ragas_pass": all(passes.values())})
    return judged


def rejudge(report: Mapping, lock: Mapping) -> dict:
    """``report``'s stored scores under ``lock``'s pass marks, which alone may differ (ADR-079 §4)."""
    old = report.get("lock") or {}
    if not (lock_intact(old) and lock_intact(lock)):
        raise ValueError(EDITED)
    if report.get("part") == "held_out":
        raise ValueError("pass marks never change after held-out results are seen (ADR-079 §4)")
    free = ("pass_marks", "lock_sha256")
    changed = [k for k in sorted({*old, *lock} - set(free)) if old.get(k) != lock.get(k)]
    if changed:
        raise ValueError("only pass marks may change without scoring again; the lock also "
                         f"changes {', '.join(changed)}")
    judged = judge(report["cases"], lock)
    return {**report, "lock": dict(lock), "cases": judged, "summary": summarize(judged, lock)}


def _measures(cases: Sequence[Mapping], lock: Mapping) -> dict:
    n = len(cases)
    mean = {}
    for name in metric_names(lock):
        values = [c["scores"][name] for c in cases if c["scores"][name] is not None]
        mean[name] = sum(values) / len(values) if values else None
    passed = sum(1 for c in cases if c["ragas_pass"])
    return {"cases": n, "mean": mean,
            "pass_rate": {name: (sum(1 for c in cases if c["passes"][name]) / n if n else None)
                          for name in lock["pass_marks"]},
            "ragas_pass": passed, "ragas_pass_rate": passed / n if n else None,
            "ragas_pass_wilson": list(wilson(passed, n)),
            "grading_failures": sum(1 for c in cases if None in c["passes"].values())}


def summarize(judged: Sequence[Mapping], lock: Mapping) -> dict:
    by_family = defaultdict(list)
    for case in judged:
        by_family[case["family"]].append(case)
    return {"overall": _measures(judged, lock),
            "families": {f: _measures(by_family[f], lock) for f in sorted(by_family)}}


def _pct(value) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _num(value) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def render_markdown(report: Mapping) -> str:
    lock, summary = report["lock"], report["summary"]
    names, graded = metric_names(lock), tuple(lock["pass_marks"])
    marks = ", ".join(f"{n} ≥ {m}" for n, m in lock["pass_marks"].items())
    lines = [f"# Ragas — {report['set_id']}, run {report['source_run']}, {report['engine']} engine",
             "", f"Grader `{lock['grader_model']}`, Ragas {lock['ragas_version']}, "
             f"`{lock['structured_output']}` output. A case passes Ragas when {marks} "
             "(frozen in the lock). Diagnostics decide nothing: "
             f"{', '.join(lock['diagnostics']) or 'none'}.", ""]
    if report.get("stopped"):
        lines += [f"**Stopped early: {report['stopped']}.** Not scored: "
                  f"{', '.join(report['not_scored']) or 'none'}.", ""]
    header = ("| family | cases | Ragas pass | " + " | ".join(f"{n} mean" for n in names)
              + " | " + " | ".join(f"{n} pass" for n in graded) + " | grading failed |")
    lines += [header, "|" + "---|" * (len(names) + len(graded) + 4)]
    for label, m in (("overall", summary["overall"]), *summary["families"].items()):
        name = label if label == "overall" else f"{label} {aq.FAMILIES.get(label, '')}".strip()
        lines.append(f"| {name} | {m['cases']} | {m['ragas_pass']} ({_pct(m['ragas_pass_rate'])}) | "
                     + " | ".join(_num(m["mean"][n]) for n in names) + " | "
                     + " | ".join(_pct(m["pass_rate"][n]) for n in graded)
                     + f" | {m['grading_failures']} |")
    low, high = summary["overall"]["ragas_pass_wilson"]
    if low is not None:
        lines += ["", f"Overall Ragas pass rate 95% Wilson interval: {_pct(low)}–{_pct(high)}."]
    lines += ["", "A metric that failed or returned no score is not a pass, so cases whose "
              "grading failed stay in every pass rate's denominator."]
    failed = [c for c in report.get("cases") or () if c.get("errors")]
    if failed:
        lines += ["", "Grading failed:", *[f"- {c['id']}: " + "; ".join(
            f"{name}: {err}" for name, err in c["errors"].items()) for c in failed]]
    if report.get("skipped"):
        lines += ["", "Skipped:", *[f"- {s['id']}: {s['reason']}" for s in report["skipped"]]]
    lines += ["", f"Vendor requests sent: {report['calls']['sent']}.", "",
              (f"Labels {report['label_note']}. " if report.get("label_note") else "")
              + "Proxy corpus only: never a finding about CIT-U research. "
              "Ragas is one of two required graders (ADR-079 §3); this report alone is no verdict."]
    return "\n".join(lines) + "\n"
