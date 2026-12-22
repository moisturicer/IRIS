"""Two retrieval runs compared question by question (IR-1425, ADR-079 §10, §13).

Per-question values are IRIS's own measures; ranx runs only the paired test.
"""

from __future__ import annotations

import math
import random
from dataclasses import fields
from typing import Any

from .report import RUN_SCHEMA, QuestionOutcome

ALPHA = 0.05
_TIE = 1e-9
_FIELDS = {f.name for f in fields(QuestionOutcome)} - {"k"}
_READ = {
    "recall": lambda o: o.retrieval_recall,
    "final_set_recall": lambda o: o.final_set_recall,
    "hit": lambda o: o.hit,
    "mrr": lambda o: o.reciprocal_rank,
    "ndcg": lambda o: o.ndcg,
}


class ComparisonError(ValueError):
    """Two runs that cannot be compared, and why."""


def measure_names(k: int) -> tuple[str, ...]:
    return (f"recall@{k}", "final_set_recall", f"hit@{k}", f"mrr@{k}", f"ndcg@{k}")


def per_question(run: dict[str, Any], measure: str) -> dict[str, float]:
    """One measure per question in the run's ``questions`` list, unrounded."""
    k = run["config"]["retrieval_limit"]
    if measure not in measure_names(k):
        raise ComparisonError(
            f"unknown measure {measure}; known: {', '.join(measure_names(k))}"
        )
    read = _READ[measure.split("@")[0]]
    return {
        q["question_id"]: read(QuestionOutcome(
            **{n: v for n, v in q.items() if n in _FIELDS}, k=k))
        for q in run["questions"]
    }


def select(data: dict[str, Any], label: str | None, path: str) -> dict[str, Any]:
    """One configuration from a run file, refusing files written before ranks."""
    if data.get("schema") != RUN_SCHEMA:
        raise ComparisonError(
            f"{path} was written before ranks were recorded (IR-1424); rerun "
            f"eval_retrieval to get a file with schema {RUN_SCHEMA}"
        )
    runs = data["runs"]
    labels = [r["config"]["label"] for r in runs]
    if label is None and len(runs) == 1:
        return runs[0]
    if label in labels:
        return runs[labels.index(label)]
    raise ComparisonError(
        f"{path} holds runs {', '.join(labels)}: name one with --baseline-run "
        "or --candidate-run"
    )


def check_comparable(a: dict[str, Any], b: dict[str, Any]) -> None:
    """Refuse two runs that did not measure the same thing."""
    for key, name in (("question_set_sha256", "question set"),
                      ("retrieved_as", "retrieved_as")):
        left, right = a["provenance"].get(key), b["provenance"].get(key)
        if not left or left == "unknown" or left != right:
            raise ComparisonError(f"the runs differ in {name}: {left} vs {right}")
    ka, kb = a["config"]["retrieval_limit"], b["config"]["retrieval_limit"]
    if ka != kb:
        raise ComparisonError(f"the runs differ in k: {ka} vs {kb}")
    ids_a = {q["question_id"] for q in a["questions"]}
    ids_b = {q["question_id"] for q in b["questions"]}
    if ids_a != ids_b:
        raise ComparisonError(
            f"the runs scored different questions: {', '.join(sorted(ids_a ^ ids_b))}"
        )
    for q in (*a["questions"], *b["questions"]):
        if q.get("ranks") is None:
            raise ComparisonError(f"question {q['question_id']} has no ranks")


def bootstrap_ci(diffs: list[float], resamples: int, seed: int) -> list[float]:
    """Percentile bootstrap 95% interval of the mean paired difference."""
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(resamples))
    return [means[int(0.025 * resamples)],
            means[min(int(0.975 * resamples), resamples - 1)]]


def _randomization_test():
    try:
        import numpy as np
        from ranx.statistical_tests import fisher_randomization_test
    except ImportError:
        raise ComparisonError(
            "ranx is not installed: pip install -r requirements/evaluation.txt"
        ) from None

    def test(control, treatment, permutations, seed):
        p, _ = fisher_randomization_test(
            np.array(control, dtype=float), np.array(treatment, dtype=float),
            permutations, ALPHA, seed,
        )
        return float(p)

    return test


def compare_runs(a: dict[str, Any], b: dict[str, Any], measures, *,
                 permutations: int, resamples: int, seed: int) -> dict[str, Any]:
    """Paired test, bootstrap interval, and wins/losses/ties per measure.

    ranx draws permutations on numba's own random state, so p varies between
    runs within about two standard errors; the interval reproduces.
    """
    check_comparable(a, b)
    k = a["config"]["retrieval_limit"]
    measures = list(measures or measure_names(k))
    for measure in measures:
        per_question(a, measure)
    test = _randomization_test()
    order = [q["question_id"] for q in a["questions"]]
    results = {}
    for measure in measures:
        va, vb = per_question(a, measure), per_question(b, measure)
        control = [va[q] for q in order]
        treatment = [vb[q] for q in order]
        diffs = [t - c for c, t in zip(control, treatment)]
        difference = sum(diffs) / len(diffs)
        p = test(control, treatment, permutations, seed)
        ci = bootstrap_ci(diffs, resamples, seed)
        results[measure] = {
            "baseline": round(sum(control) / len(control), 4),
            "candidate": round(sum(treatment) / len(treatment), 4),
            "difference": round(difference, 4),
            "p_value": round(p, 4),
            "p_value_se": round(math.sqrt(p * (1 - p) / permutations), 4),
            "ci95": [round(bound, 4) for bound in ci],
            "significant": p < ALPHA and (ci[0] > 0 or ci[1] < 0),
            "wins": [q for q, d in zip(order, diffs) if d > _TIE],
            "losses": [q for q, d in zip(order, diffs) if d < -_TIE],
            "ties": [q for q, d in zip(order, diffs) if abs(d) <= _TIE],
        }
    return {
        "schema": "retrieval-comparison-1",
        "question_set_sha256": a["provenance"]["question_set_sha256"],
        "retrieved_as": a["provenance"]["retrieved_as"],
        "k": k,
        "questions": len(order),
        "test": {"name": "paired randomization (ranx fisher)", "permutations": permutations,
                 "seed": seed, "alpha": ALPHA,
                 "note": "p is a Monte Carlo estimate; ranx's seed does not fix it"},
        "bootstrap": {"resamples": resamples, "seed": seed, "confidence": 0.95},
        "significant_means": f"p < {ALPHA} and the 95% interval excludes zero (ADR-079 §10)",
        "measures": results,
    }


def _p_text(p: float, se: float, permutations: int) -> str:
    if p == 0:
        return f"< {1 / permutations:.4f}"
    return f"{p:.4f} ± {se:.4f}"


def render(result: dict[str, Any]) -> str:
    """The comparison as Markdown."""
    a, b = result["baseline"]["run"], result["candidate"]["run"]
    lines = [
        f"# Retrieval comparison: {a} vs {b}",
        "",
        f"- Baseline: `{result['baseline']['file']}` ({a})",
        f"- Candidate: `{result['candidate']['file']}` ({b})",
        f"- {result['questions']} questions, k={result['k']}, retrieved as "
        f"{result['retrieved_as']}, question set SHA-256 "
        f"`{result['question_set_sha256'][:12]}`",
        f"- Paired randomization test (ranx fisher), {result['test']['permutations']} "
        f"permutations; bootstrap 95% CI, {result['bootstrap']['resamples']} resamples; "
        f"seed {result['test']['seed']}. p is a Monte Carlo estimate with its "
        "standard error; reruns vary within about two of them",
        f"- Significant means {result['significant_means']}.",
        "",
        "| measure | baseline | candidate | Δ | 95% CI | p | significant | wins | losses | ties |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, m in result["measures"].items():
        lines.append(
            f"| {name} | {m['baseline']:.3f} | {m['candidate']:.3f} | "
            f"{m['difference']:+.3f} | {m['ci95'][0]:+.3f} to {m['ci95'][1]:+.3f} | "
            f"{_p_text(m['p_value'], m['p_value_se'], result['test']['permutations'])} | {'yes' if m['significant'] else 'no'} | "
            f"{len(m['wins'])} | {len(m['losses'])} | {len(m['ties'])} |"
        )
    lines += ["", "## Changed questions", ""]
    for name, m in result["measures"].items():
        lines.append(f"- **{name}**: better {', '.join(m['wins']) or 'none'}; "
                     f"worse {', '.join(m['losses']) or 'none'}")
    return "\n".join(lines) + "\n"
