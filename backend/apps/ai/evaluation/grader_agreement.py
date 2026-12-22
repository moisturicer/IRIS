"""Grader agreement and the headline check (IR-1429, ADR-079 §3, §11). Pure.

Compares Ragas with IRIS's grader case by case, and checks whether final-set
recall tracks answer correctness better than nDCG@10. Calls no vendor.
"""

from __future__ import annotations

import math
import random
from typing import Callable, NamedTuple, Optional, Sequence

from apps.ai.evaluation.answer_quality import FAMILIES
from apps.ai.evaluation.two_graders import IRIS_PASS, NO_SUPPORT_OUTCOMES


def _ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    """Pearson's r on average ranks; None when either side is constant."""
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx, vy = sum((a - mx) ** 2 for a in rx), sum((b - my) ** 2 for b in ry)
    return cov / math.sqrt(vx * vy) if vx and vy else None


def cohen_kappa(a: Sequence[bool], b: Sequence[bool]) -> Optional[float]:
    """Two raters' pass/fail agreement beyond chance; None when chance is certain."""
    n = len(a)
    if n == 0 or n != len(b):
        return None
    observed = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return None if chance == 1 else (observed - chance) / (1 - chance)


def bootstrap_ci(items: Sequence, statistic: Callable[[Sequence], Optional[float]], *,
                 resamples: int = 2000, seed: int = 0, level: float = 0.95) -> dict:
    """Percentile CI over resampled items; undefined resamples are counted and left out."""
    rng = random.Random(seed)
    values = []
    for _ in range(resamples):
        value = statistic([items[rng.randrange(len(items))] for _ in items]) if items else None
        if value is not None:
            values.append(value)
    values.sort()
    tail = (1 - level) / 2
    pick = (lambda q: values[min(int(q * len(values)), len(values) - 1)]) if values else None
    return {"low": pick(tail) if pick else None, "high": pick(1 - tail) if pick else None,
            "level": level, "resamples": resamples, "undefined": resamples - len(values),
            "seed": seed}


# -- grader agreement (ADR-079 §3) ------------------------------------------------

RAGAS_SCHEMA = "ragas-run-1"
#: IRIS's measure and the Ragas metric ADR-079 §3 pairs with it.
PAIRS = (("support", "faithfulness"), ("correctness", "factual_correctness"))
#: IRIS's pass marks, frozen by IR-1432's two-grader verdict.
IRIS_MARKS = {"support": IRIS_PASS["supported"], "correctness": IRIS_PASS["correct"]}


def binding_problems(answer_run, answer_file_sha256: str, ragas_run) -> list[str]:
    """Why ``ragas_run`` is not a score of exactly this answer run file."""
    if ragas_run.get("schema") != RAGAS_SCHEMA:
        return [f"the Ragas file is not a {RAGAS_SCHEMA} report"]
    problems = []
    if not answer_run.get("run_id") or ragas_run.get("source_run") != answer_run.get("run_id"):
        problems.append(f"the Ragas run scored run {ragas_run.get('source_run')}, "
                        f"not {answer_run.get('run_id')}")
    if ragas_run.get("source_run_file_sha256") != answer_file_sha256:
        problems.append("the Ragas run scored a different copy of the answer run file")
    return problems


def _iris_score(case, name):
    """IRIS's score, or the reason it has none. No claims to check is unsupported (IR-1432)."""
    if case.get("grade_missing"):
        return None, "IRIS's grader did not grade it"
    value = case.get(name)
    if value is None and name == "support" and case["expected_outcome"] not in NO_SUPPORT_OUTCOMES:
        return 0.0, None
    return value, None if value is not None else "IRIS gave no score"


def _agreement_measures(rows) -> dict:
    iris, ragas = [r["iris_pass"] for r in rows], [r["ragas_pass"] for r in rows]
    return {"n": len(rows),
            "agreement": sum(a == b for a, b in zip(iris, ragas)) / len(rows) if rows else None,
            "kappa": cohen_kappa(iris, ragas),
            "spearman": spearman([r["iris_score"] for r in rows], [r["ragas_score"] for r in rows])}


def _skip_reasons(ragas_run) -> dict:
    reasons = {s["id"]: s["reason"] for s in ragas_run.get("skipped") or ()}
    reasons.update({cid: "the Ragas run stopped before scoring it"
                    for cid in ragas_run.get("not_scored") or ()})
    return reasons


def _pair(iris_name, ragas_name, iris_mark, ragas_mark, iris_rows, ragas_cases, skipped, *,
          resamples, seed) -> dict:
    rows, not_comparable = [], []
    for case in iris_rows:
        cid, ragas_case = case["id"], ragas_cases.get(case["id"])
        ragas_score = None if ragas_case is None else ragas_case["scores"].get(ragas_name)
        iris_score, iris_missing = _iris_score(case, iris_name)
        reason = (skipped.get(cid, "not in the Ragas run") if ragas_case is None
                  else iris_missing or ("Ragas gave no score" if ragas_score is None else None))
        if reason:
            not_comparable.append({"id": cid, "family": case["family"], "reason": reason})
            continue
        rows.append({"id": cid, "family": case["family"], "iris_score": iris_score,
                     "ragas_score": ragas_score, "iris_pass": iris_score >= iris_mark - 1e-9,
                     "ragas_pass": bool(ragas_case["passes"][ragas_name])})
    families = sorted({r["family"] for r in rows})
    measures = _agreement_measures(rows)
    return {
        "iris": iris_name, "ragas": ragas_name, "iris_pass_mark": iris_mark,
        "ragas_pass_mark": ragas_mark, **measures,
        "spearman_ci": bootstrap_ci(
            [(r["iris_score"], r["ragas_score"]) for r in rows],
            lambda ps: spearman([p[0] for p in ps], [p[1] for p in ps]),
            resamples=resamples, seed=seed),
        "counts": {"both_pass": sum(r["iris_pass"] and r["ragas_pass"] for r in rows),
                   "both_fail": sum(not r["iris_pass"] and not r["ragas_pass"] for r in rows),
                   "iris_only": sum(r["iris_pass"] and not r["ragas_pass"] for r in rows),
                   "ragas_only": sum(r["ragas_pass"] and not r["iris_pass"] for r in rows)},
        "families": {f: _agreement_measures([r for r in rows if r["family"] == f])
                     for f in families},
        "disagreements": [r for r in rows if r["iris_pass"] != r["ragas_pass"]],
        "not_comparable": not_comparable,
    }


def agreement(answer_run, ragas_run, *, resamples: int = 2000, seed: int = 0) -> dict:
    """Each ADR-079 §3 pair, case by case, over the cases both graders scored."""
    marks = dict(IRIS_MARKS)
    iris_rows = answer_run["scores"][ragas_run["engine"]]
    ragas_cases = {c["id"]: c for c in ragas_run["cases"]}
    ragas_marks, skipped = ragas_run["lock"]["pass_marks"], _skip_reasons(ragas_run)
    return {"engine": ragas_run["engine"], "iris_pass_marks": marks,
            "pairs": [_pair(i, r, marks[i], ragas_marks[r], iris_rows, ragas_cases, skipped,
                            resamples=resamples, seed=seed) for i, r in PAIRS]}


# -- the headline check (ADR-079 §11) ---------------------------------------------


def iris_correctness(answer_run, engine: str) -> dict:
    """IRIS's correctness per question that expects an answer and was scored."""
    return {s["id"]: s["correctness"] for s in answer_run["scores"][engine]
            if s["expected_outcome"] == "answer" and s["correctness"] is not None}


def ragas_correctness(ragas_run) -> dict:
    return {c["id"]: c["scores"]["factual_correctness"] for c in ragas_run["cases"]
            if c["scores"].get("factual_correctness") is not None}


#: ADR-079 §11 compares final-set recall with nDCG at this depth.
NDCG_K = 10


def _retrieval_run(retrieval, config):
    runs = retrieval["runs"]
    labels = [r["config"]["label"] for r in runs]
    if config is None and len(runs) > 1:
        raise ValueError(f"the retrieval file holds several configurations ({', '.join(labels)}); "
                         "name one")
    if config is not None and config not in labels:
        raise ValueError(f"the retrieval file holds no configuration {config!r} "
                         f"({', '.join(labels)})")
    run = runs[0] if config is None else runs[labels.index(config)]
    if not any("ranks" in q for q in run["questions"]):
        raise ValueError("the retrieval run records no ranks (written before IR-1424), "
                         "so nDCG cannot be computed")
    if run["config"]["retrieval_limit"] != NDCG_K:
        raise ValueError(f"the retrieval run ranks to {run['config']['retrieval_limit']}, "
                         f"not the {NDCG_K} ADR-079 §11 compares")
    return run


def set_problems(answer_run, retrieval, config=None) -> list[str]:
    """Why the retrieval run's questions are not the answer run's, by set name."""
    run = _retrieval_run(retrieval, config)
    name = (run.get("question_set") or {}).get("name")
    return [] if name == answer_run.get("set_id") else [
        f"the retrieval run is on set {name!r}, the answer run on {answer_run.get('set_id')!r}"]


class Paired(NamedTuple):
    correctness: float
    final_set_recall: float
    ndcg: float


def _rho_final_set(rows):
    return spearman([r.correctness for r in rows], [r.final_set_recall for r in rows])


def _rho_ndcg(rows):
    return spearman([r.correctness for r in rows], [r.ndcg for r in rows])


def _difference(rows):
    fsr, ndcg = _rho_final_set(rows), _rho_ndcg(rows)
    return None if fsr is None or ndcg is None else fsr - ndcg


def _outcome(diff, ci) -> str:
    """ADR-079 §10's rule: a difference counts only when its CI excludes zero."""
    if diff is None or ci["low"] is None:
        return "undefined"
    if ci["high"] < 0:
        return "does_not_hold"
    return "holds" if ci["low"] > 0 else "inconclusive"


def headline_check(correctness, retrieval, *, config=None, resamples: int = 2000,
                   seed: int = 0) -> dict:
    """Per question, how closely final-set recall and nDCG@10 track answer correctness."""
    run = _retrieval_run(retrieval, config)
    questions = {q["question_id"]: q for q in run["questions"]}
    shared = [qid for qid in correctness if qid in questions]
    ranked = [qid for qid in shared if "ndcg" in questions[qid]]
    rows = [Paired(correctness[q], questions[q]["final_set_recall"], questions[q]["ndcg"])
            for q in ranked]
    ci = dict(resamples=resamples, seed=seed)
    diff, diff_ci = _difference(rows), bootstrap_ci(rows, _difference, **ci)
    return {
        "config": run["config"]["label"], "k": NDCG_K, "n": len(rows),
        "final_set_recall": {"spearman": _rho_final_set(rows),
                             "ci": bootstrap_ci(rows, _rho_final_set, **ci)},
        "ndcg": {"spearman": _rho_ndcg(rows), "ci": bootstrap_ci(rows, _rho_ndcg, **ci)},
        "difference": {"estimate": diff, "ci": diff_ci},
        "outcome": _outcome(diff, diff_ci),
        "answer_only": sorted(q for q in correctness if q not in questions),
        "retrieval_only": sorted(q for q in questions if q not in correctness),
        "no_rank": sorted(q for q in shared if q not in ranked),
    }


def _r(value) -> str:
    return "undefined" if value is None else f"{value:.3f}"


def headline_verdict(check) -> str:
    """ADR-079 §11's question, answered in one sentence."""
    fsr, ndcg = check["final_set_recall"]["spearman"], check["ndcg"]["spearman"]
    k, n, outcome = check["k"], check["n"], check["outcome"]
    rhos = f"final-set recall ρ {_r(fsr)}, nDCG@{k} ρ {_r(ndcg)}"
    if outcome == "undefined":
        return f"cannot be judged on these {n} questions: a correlation is undefined ({rhos})"
    ci = check["difference"]["ci"]
    span = f"the difference's 95% CI is {_r(ci['low'])} to {_r(ci['high'])}"
    if outcome == "holds":
        return (f"holds on these {n} questions: final-set recall tracked correctness more "
                f"closely than nDCG@{k} ({rhos}; {span})")
    if outcome == "does_not_hold":
        return (f"does not hold on these {n} questions: nDCG@{k} tracked correctness more "
                f"closely ({rhos}; {span}), so ADR-079 §11 calls for revisiting §1")
    return (f"stands but is not confirmed on these {n} questions: neither measure tracked "
            f"correctness measurably better ({rhos}; {span} and includes zero)")


# -- the report ---------------------------------------------------------------------

CAVEATS = (
    "Proxy corpus only: this checks the pipeline and is never a finding about CIT-U "
    "research (ADR-023).",
    "Relevance labels and reference answers: labels AI-checked, not human-checked "
    "(ADR-079 §6). Both graders are models too, so agreement between them is not accuracy.",
    "Earlier verdicts, IR-955's included, are not reopened (ADR-079).",
)


HEADLINE_NOTES = (
    "A difference counts only when its bootstrap 95% CI excludes zero (ADR-079 §10).",
    "The search run is separate from the answer run, so its final set is not the one the "
    "answering model saw; the two are paired by question id on the same set.",
    "nDCG@10 here uses binary gain: a grade-1 passage counts as a grade-2 one.",
    "Ragas's row covers only the cases Ragas scored (no refusals, failures, listings or cases "
    "without a readable citation), so it is not comparable with IRIS's row. The verdict uses "
    "IRIS's.",
)


def _ci(ci) -> str:
    return "n/a" if ci["low"] is None else f"{ci['low']:.3f} to {ci['high']:.3f}"


def _family(code) -> str:
    return f"{code} {FAMILIES[code]}" if code in FAMILIES else code


def _pct(value) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _pair_lines(pair) -> list[str]:
    title = f"IRIS {pair['iris']} ≥ {pair['iris_pass_mark']:g} against Ragas {pair['ragas']} " \
            f"≥ {pair['ragas_pass_mark']:g}"
    c = pair["counts"]
    lines = [f"### {title}", "",
             f"{pair['n']} cases both graders scored. Agreement {_pct(pair['agreement'])}, "
             f"Cohen's κ {_r(pair['kappa'])}, Spearman ρ {_r(pair['spearman'])} "
             f"(bootstrap 95% CI {_ci(pair['spearman_ci'])}). Both pass {c['both_pass']}, both "
             f"fail {c['both_fail']}, IRIS only {c['iris_only']}, Ragas only {c['ragas_only']}.",
             "", "| family | n | agreement | κ | ρ |", "|---|---|---|---|---|"]
    lines += [f"| {_family(f)} | {m['n']} | {_pct(m['agreement'])} | {_r(m['kappa'])} | "
              f"{_r(m['spearman'])} |" for f, m in pair["families"].items()]
    lines += ["", f"Disagreements ({len(pair['disagreements'])}):"]
    lines += [f"- {d['id']} ({d['family']}): IRIS {d['iris_score']:.3f} "
              f"{'pass' if d['iris_pass'] else 'fail'}, Ragas {d['ragas_score']:.3f} "
              f"{'pass' if d['ragas_pass'] else 'fail'}" for d in pair["disagreements"]] or ["- none"]
    reasons: dict = {}
    for case in pair["not_comparable"]:
        reasons.setdefault(case["reason"], []).append(case["id"])
    lines += ["", "Not compared:"]
    lines += [f"- {reason} ({len(ids)}): {', '.join(ids)}" for reason, ids in reasons.items()] \
        or ["- none"]
    return lines + [""]


def _headline_lines(source, check) -> list[str]:
    k = check["k"]
    return [f"### Correctness from {source}", "",
            f"Configuration `{check['config']}`, {check['n']} questions carrying both search and "
            "answer labels.", "",
            "| measure | Spearman ρ with correctness | bootstrap 95% CI |", "|---|---|---|",
            f"| final-set recall | {_r(check['final_set_recall']['spearman'])} | "
            f"{_ci(check['final_set_recall']['ci'])} |",
            f"| nDCG@{k} | {_r(check['ndcg']['spearman'])} | {_ci(check['ndcg']['ci'])} |",
            f"| difference | {_r(check['difference']['estimate'])} | "
            f"{_ci(check['difference']['ci'])} |", "",
            f"Not paired: {len(check['answer_only'])} with no search result, "
            f"{len(check['retrieval_only'])} with no graded answer, {len(check['no_rank'])} with "
            "no recorded rank (no label, or a run before IR-1424).", "",
            f"Verdict: {headline_verdict(check)}.", ""]


def render_markdown(report) -> str:
    agreement, headline = report["agreement"], report["headline"]
    lines = [f"# Grader agreement and headline check — {report['set_id']} "
             f"{report['part']}, run {report['source_run'][:8]}", "",
             f"Engine `{agreement['engine']}`. Answering model `{report['models']['answer']}`, "
             f"IRIS grader `{report['models']['iris_grader']}`, Ragas grader "
             f"`{report['models']['ragas_grader']}`. Ragas pass marks come from its frozen lock, "
             "IRIS's from IR-1432's two-grader verdict. An answer with no claims to check "
             "counts as unsupported, as there.", "",
             *[f"- {c}" for c in CAVEATS], "", "## Grader agreement (ADR-079 §3)", ""]
    for pair in agreement["pairs"]:
        lines += _pair_lines(pair)
    lines += ["## Headline check (ADR-079 §11)", ""]
    if headline is None:
        lines += ["The headline check was not run: no retrieval run was given.", ""]
    else:
        lines += [f"- {note}" for note in HEADLINE_NOTES] + [""]
        for source, check in headline.items():
            lines += _headline_lines("IRIS's grader" if source == "iris" else "Ragas", check)
        lines += [f"**§11's headline choice, judged on IRIS's correctness:** "
                  f"{headline_verdict(headline['iris'])}.", ""]
    return "\n".join(lines)
