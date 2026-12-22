"""Two graders decide an answer-quality verdict (IR-1432, ADR-079 §3, §8, §10). Pure.

A case is correct only when IRIS's grader and Ragas factual correctness both pass
it, and supported only when IRIS's citation support and Ragas faithfulness both do.
Ragas grades answers only: refusals, counts and listings stay with IRIS's checks.
"""

from __future__ import annotations

from typing import Mapping, Sequence

from apps.ai.evaluation import ragas_eval, stats
from apps.ai.evaluation.answer_quality import ARMS, FAMILY_DROP
from apps.ai.evaluation.conversation_scoring import wilson
from apps.ai.evaluation.ragas_calls import LISTING_FAMILIES

MEASURES = ("correct", "supported")
#: Each IRIS measure and the Ragas metric it pairs with.
PAIRS = {"correct": "factual_correctness", "supported": "faithfulness"}
#: IRIS passes a case at grade "correct", and its support only when every claim is supported.
IRIS_PASS = {"correct": 1.0, "supported": 1.0}
_IRIS_FIELD = {"correct": "correctness", "supported": "support"}
_EPSILON = 1e-9
#: Outcomes with no claims to support: a refusal, and graded-v1's clarifying question.
NO_SUPPORT_OUTCOMES = ("refuse", "clarify")


def ragas_grades(score: Mapping) -> bool:
    """Whether ``eval_ragas`` grades this case at all (``ragas_calls.case_inputs``)."""
    return score["expected_outcome"] == "answer" and score["family"] not in LISTING_FAMILIES


def _iris(score: Mapping, measure: str):
    value = score[_IRIS_FIELD[measure]]
    return None if value is None else value >= IRIS_PASS[measure] - _EPSILON


def combine_case(score: Mapping, split: str, ragas: Mapping) -> dict:
    iris = {m: _iris(score, m) for m in MEASURES}
    graded = {c["id"]: c for c in ragas.get("cases") or ()}
    skipped = {s["id"] for s in ragas.get("skipped") or ()}
    if iris["supported"] is None and score["expected_outcome"] not in NO_SUPPORT_OUTCOMES:
        iris["supported"] = False  # an answer with no claims to check is not supported
    if not ragas_grades(score):
        mine, missing = None, False
    elif score["id"] in graded:
        passes = graded[score["id"]]["passes"]
        mine = {m: passes.get(PAIRS[m]) is True for m in MEASURES}
        missing = any(passes.get(PAIRS[m]) is None for m in MEASURES)  # a metric that errored
    else:
        mine, missing = {m: False for m in MEASURES}, score["id"] not in skipped
    # Support has no value where IRIS measures none (a refusal); ungraded correctness fails.
    combined = {m: None if iris[m] is None and m == "supported"
                else bool(iris[m]) and (mine is None or mine[m]) for m in MEASURES}
    return {"id": score["id"], "family": score["family"], "split": split,
            "expected_outcome": score["expected_outcome"], "iris": iris, "ragas": mine,
            "combined": combined, "ragas_missing": missing,
            "ragas_skipped": score["id"] in skipped and ragas_grades(score), "leaks": score["leaks"],
            "ungraded": bool(score["grade_missing"])}


def combine(data: Mapping, scores: Mapping[str, Sequence[Mapping]],
            ragas: Mapping[str, Mapping]) -> dict:
    """Each engine's cases with each grader's call and the combined one."""
    split = {c["id"]: c.get("split", "development") for c in data["cases"]}
    return {arm: [combine_case(s, split[s["id"]], ragas[arm]) for s in arm_scores]
            for arm, arm_scores in scores.items()}


def disagreements(cases: Sequence[Mapping]) -> list[dict]:
    return [{"id": c["id"], "measure": m, "iris": c["iris"][m], "ragas": c["ragas"][m]}
            for c in cases if c["ragas"] is not None for m in MEASURES
            if c["iris"][m] is not None and c["iris"][m] != c["ragas"][m]]


def _rate(values) -> float | None:
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def figures(cases: Sequence[Mapping]) -> dict:
    out = {"questions": len(cases), "leaks": sum(c["leaks"] for c in cases),
           "ragas_skipped": sum(c["ragas_skipped"] for c in cases),
           "ungraded": sum(c["ungraded"] for c in cases),
           "ragas_missing": sum(c["ragas_missing"] for c in cases)}
    for m in MEASURES:
        combined = [c["combined"][m] for c in cases if c["combined"][m] is not None]
        out[m] = {"iris": _rate(c["iris"][m] for c in cases),
                  "ragas": _rate(c["ragas"][m] for c in cases if c["ragas"] is not None),
                  "combined": _rate(combined),
                  "combined_wilson": list(wilson(sum(combined), len(combined)))}
    return out


# -- the bar --------------------------------------------------------------------

ALPHA = 0.05


def _summary(cases: Sequence[Mapping]) -> dict:
    families = sorted({c["family"] for c in cases})
    return {"overall": figures(cases),
            "families": {f: figures([c for c in cases if c["family"] == f]) for f in families}}


def _held(cases):
    return [c for c in cases if c["split"] == "held_out"]


def compare(agent: Sequence[Mapping], django: Sequence[Mapping], measure: str) -> dict:
    """ADR-079 §10 on the cases both engines have a value for, every win and loss listed."""
    theirs = {c["id"]: c["combined"][measure] for c in django}
    pairs = [(c["id"], int(c["combined"][measure]), int(theirs[c["id"]])) for c in agent
             if c["combined"][measure] is not None and theirs.get(c["id"]) is not None]
    diffs = [a - d for _, a, d in pairs]
    p = stats.paired_permutation(diffs)
    low, high = stats.bootstrap_ci(diffs)
    return {"pairs": len(pairs), "mean_difference": sum(diffs) / len(diffs) if diffs else None,
            "p": p, "ci": [low, high], "iterations": stats.ITERATIONS, "seed": stats.SEED,
            "improvement": p is not None and p < ALPHA and low is not None and low > 0,
            "wins": sorted(cid for cid, a, d in pairs if a > d),
            "losses": sorted(cid for cid, a, d in pairs if a < d)}


def _pct(value) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _below(agent, django, margin=0.0) -> bool:
    return agent is not None and django is not None and agent < django - margin - _EPSILON


def verdict(summaries: Mapping, conditions: Sequence[str] = ()) -> dict:
    """IR-955's bar on the held-out part, with both graders required to pass a case."""
    agent, django = (summaries[arm]["held_out"] for arm in ("agent", "django"))
    if not agent["overall"]["questions"]:
        return {"result": "no_verdict", "reasons": [
            "the set has no held-out part, so nothing is decided (ADR-079 §9-§10)"]}
    reasons = [f"conditions differ: {c}" for c in conditions]
    for arm in ARMS:
        held = summaries[arm]["held_out"]["overall"]
        if held["ungraded"]:
            reasons.append(f"{arm}: {held['ungraded']} answers were not graded by IRIS's grader")
        if held["ragas_missing"]:
            reasons.append(f"{arm}: Ragas did not score {held['ragas_missing']} answers")
    leaks = summaries["agent"]["all"]["overall"]["leaks"]  # zero leaks on every case
    if leaks:
        reasons.append(f"the agent leaked {leaks} times")
    for m in MEASURES:
        a, d = agent["overall"][m]["combined"], django["overall"][m]["combined"]
        if a is None or _below(a, d):
            reasons.append(f"held-out {m} passed by both graders {_pct(a)} is below "
                           f"Django's {_pct(d)}")
    for family, a in agent["families"].items():
        d = django["families"].get(family)
        for m in MEASURES:
            if d and _below(a[m]["combined"], d[m]["combined"], FAMILY_DROP):
                reasons.append(f"{family}: {m} {_pct(a[m]['combined'])} vs Django's "
                               f"{_pct(d[m]['combined'])}, more than ten points down")
    return {"result": "fail" if reasons else "pass", "reasons": reasons}


def report(data: Mapping, scores: Mapping[str, Sequence[Mapping]], ragas: Mapping[str, Mapping],
           conditions: Sequence[str] = ()) -> dict:
    cases = combine(data, scores, ragas)
    summaries = {arm: {"all": _summary(cases[arm]), "held_out": _summary(_held(cases[arm]))}
                 for arm in ARMS}
    return {"cases": cases, "summaries": summaries,
            "disagreements": {arm: disagreements(cases[arm]) for arm in ARMS},
            "comparisons": {m: compare(_held(cases["agent"]), _held(cases["django"]), m)
                            for m in MEASURES},
            "verdict": verdict(summaries, conditions)}


# -- one engine, no baseline: a part of graded-v1 (IR-1434) ---------------------------

NO_BASELINE = ("one engine was graded, with no baseline to compare it with, and ADR-079 sets no "
               "pass bar for an engine alone (§10)")


def _uncitable(data: Mapping) -> set[str]:
    """Answerable cases whose question expects no passage: Ragas has nothing to check them on."""
    return {c["id"] for c in data["cases"]
            if c["expect"]["outcome"] == "answer" and not c["expect"].get("pages")}


def single_report(data: Mapping, scores: Sequence[Mapping], ragas: Mapping, *, engine: str,
                  conditions: Sequence[str] = ()) -> dict:
    """Both graders on one engine's answers. Reports figures and disagreements, never a verdict."""
    cases = combine(data, {engine: scores}, {engine: ragas})[engine]
    uncitable = _uncitable(data)
    summary = _summary(cases)
    overall = summary["overall"]
    problems = [f"conditions differ: {c}" for c in conditions]
    if overall["ungraded"]:
        problems.append(f"{overall['ungraded']} answers were not graded by IRIS's grader")
    if overall["ragas_missing"]:
        problems.append(f"Ragas did not score {overall['ragas_missing']} answers")
    if overall["leaks"]:
        problems.append(f"the agent leaked {overall['leaks']} times")
    return {"engine": engine, "part": data["part"], "cases": cases, "summary": summary,
            "without_uncitable": figures([c for c in cases if c["id"] not in uncitable]),
            "uncitable": sorted(uncitable), "disagreements": disagreements(cases),
            "problems": problems, "verdict": {"result": "no_verdict", "reasons": [NO_BASELINE]}}


# -- what a two-grader report reads ------------------------------------------------

RAGAS_SCHEMA = "ragas-run-1"


def ragas_problems(ragas: Mapping, run: Mapping, engine: str) -> list[str]:
    """Why ``ragas`` is not ``eval_ragas``'s untouched score of ``run``'s ``engine`` answers."""
    if ragas.get("schema") != RAGAS_SCHEMA:
        return [f"the {engine} Ragas file is not a Ragas run ({RAGAS_SCHEMA})"]
    problems = []
    if ragas.get("source_run") != run["run_id"]:
        problems.append(f"the {engine} Ragas file scored run {ragas.get('source_run')}, "
                        f"not {run['run_id']}")
    if ragas.get("engine") != engine:
        problems.append(f"the {engine} Ragas file scored the {ragas.get('engine')} engine")
    if (ragas.get("set_id"), ragas.get("version")) != (run["set_id"], run["version"]):
        problems.append(f"the {engine} Ragas file was scored on another set")
    if not ragas_eval.lock_intact(ragas.get("lock") or {}):
        problems.append(f"the {engine} Ragas file's lock: {ragas_eval.EDITED}")
    marks = (ragas.get("lock") or {}).get("pass_marks") or {}
    for case in ragas.get("cases") or ():
        for name, mark in marks.items():
            score, passed = (case.get("scores") or {}).get(name), (case.get("passes") or {}).get(name)
            if passed != (None if score is None else score >= mark):
                problems.append(f"the {engine} Ragas file's pass for {case['id']} {name} "
                                "does not follow from its score and the frozen mark")
    models = ragas.get("models") or {}
    if models.get("answer") != run["models"]["answer"] or \
            models.get("iris_grader") != run["grader_model"]:
        problems.append(f"the {engine} Ragas file names another answering model or IRIS grader")
    elif models.get("ragas_grader") != (ragas.get("lock") or {}).get("grader_model"):
        problems.append(f"the {engine} Ragas file's grader is not the one its lock froze")
    return problems


def family_problems(run: Mapping, ragas_lock: Mapping) -> list[str]:
    """ADR-079 §8 from the locks: answering model, IRIS grader and Ragas grader each differ.

    A family is the vendor prefix of an OpenRouter-style id (``google/...``).
    """
    named = [*(("the answering model", m) for m in dict.fromkeys(
                 v for v in (run["models"].get("answer"), run["models"].get("runtime")) if v)),
             ("IRIS's grader", run["lock"]["grader_model"]),
             ("the Ragas grader", ragas_lock["grader_model"])]
    bare = [f"{role} {model!r} names no vendor, so its family cannot be checked"
            for role, model in named if "/" not in model]
    if bare:
        return bare
    clashes = []
    for i, (role, model) in enumerate(named):
        for other, theirs in named[i + 1:]:
            family = model.split("/", 1)[0]
            if role != other and family == theirs.split("/", 1)[0]:
                clashes.append(f"{role} and {other} share the {family} family")
    return list(dict.fromkeys(clashes))


# -- the written report -------------------------------------------------------------

LABELS_NOTE = ("Both graders are models, as are the answering system and the question set's "
               "labels. Two graders from different families reduce that circularity; they do "
               "not remove it.")


def _p(value) -> str:
    return "n/a" if value is None else f"{value:.4f}"


def _rates(o: Mapping) -> str:
    return " | ".join(_pct(o[m][k]) for m in MEASURES for k in ("iris", "ragas", "combined"))


def _call(passed: bool) -> str:
    return "pass" if passed else "fail"


def render_single_markdown(rep: Mapping, *, set_id: str, version, run_id: str, models: Mapping,
                           ragas_lock: Mapping, label_note: str) -> str:
    marks = ", ".join(f"{k} ≥ {v}" for k, v in ragas_lock["pass_marks"].items())
    overall, kinds = rep["summary"]["overall"], rep["summary"]["families"]
    family = {c["id"]: c["family"] for c in rep["cases"]}
    lines = [f"# Two-grader answer quality — {set_id} v{version}, {rep['part']} part, "
             f"run {run_id[:8]}", "",
             "**NO VERDICT**: " + "; ".join(rep["verdict"]["reasons"]) + ". A case is correct only "
             "when IRIS's grader and Ragas factual correctness both pass it, and supported only "
             "when IRIS's citation support and Ragas faithfulness both do (ADR-079 §3).", "",
             f"Answers `{models['answer']}`, IRIS's grader `{models['iris_grader']}`, Ragas grader "
             f"`{models['ragas_grader']}`: three families (ADR-079 §8). Ragas passes at {marks}, "
             "frozen in its lock.", ""]
    lines += [f"- {p}" for p in rep["problems"]] + ([""] if rep["problems"] else [])
    lines += ["| kind | n | correct: IRIS | Ragas | both | supported: IRIS | Ragas | both |",
              "|" + "---|" * 8, f"| overall | {overall['questions']} | {_rates(overall)} |"]
    if rep["uncitable"]:
        rest = rep["without_uncitable"]
        lines.append(f"| without the {len(rep['uncitable'])} that expect no passage | "
                     f"{rest['questions']} | {_rates(rest)} |")
    lines += [f"| {kind} | {o['questions']} | {_rates(o)} |" for kind, o in kinds.items()]
    lines += ["", "95% Wilson intervals, both graders: " + "; ".join(
        f"{m} {_pct(overall[m]['combined_wilson'][0])}–{_pct(overall[m]['combined_wilson'][1])}"
        for m in MEASURES if overall[m]["combined"] is not None) + "."]
    lines += ["", "Ragas's own rate counts an answer it skipped as a fail and leaves out refusals and "
              "clarifying questions, which IRIS's checks decide alone."]
    if overall["ragas_skipped"]:
        lines += ["", f"Ragas skipped {overall['ragas_skipped']} answers (no answer, no readable "
                      "citation or no reference); each counts as a fail."]
    if rep["uncitable"]:
        lines += ["", f"{len(rep['uncitable'])} questions expect an answer but no passage, so an "
                      "answer without citations is right there and still counts as a fail above. "
                      "Whether they belong in these figures is the owner's open question."]
    found = rep["disagreements"]
    lines += ["", f"## Where the graders disagree ({len(found)})", ""]
    lines += [f"- {d['id']} ({family[d['id']]}) {d['measure']}: IRIS {_call(d['iris'])}, "
              f"Ragas {_call(d['ragas'])}" for d in found] or ["None."]
    lines += ["", LABELS_NOTE, "", f"Labels {label_note}. Proxy corpus only: never a finding "
              "about CIT-U research."]
    return "\n".join(lines) + "\n"


def render_markdown(rep: Mapping, *, set_id: str, version, run_id: str, ragas_lock: Mapping) -> str:
    verdict_ = rep["verdict"]
    marks = ", ".join(f"{k} ≥ {v}" for k, v in ragas_lock["pass_marks"].items())
    lines = [f"# Two-grader answer quality — {set_id} v{version}, run {run_id[:8]}", "",
             f"**{verdict_['result'].upper().replace('_', ' ')}** on the held-out part. A case is "
             "correct only when IRIS's grader and Ragas factual correctness both pass it, and "
             "supported only when IRIS's citation support and Ragas faithfulness both do "
             f"(ADR-079 §3). Ragas passes at {marks}, frozen in its lock.", ""]
    lines += [f"- {r}" for r in verdict_["reasons"]] or ["- every condition of the bar holds"]
    lines += ["", "| part | engine | n | correct: IRIS | Ragas | both | supported: IRIS | Ragas "
              "| both |", "|" + "---|" * 9]
    for part, name in (("held_out", "held out"), ("all", "all")):
        for arm in ("django", "agent"):
            o = rep["summaries"][arm][part]["overall"]
            if not o["questions"]:
                continue
            lines.append(f"| {name} | {arm} | {o['questions']} | {_rates(o)} |")
    for arm in ("django", "agent"):
        o = rep["summaries"][arm]["all"]["overall"]
        if o["ragas_skipped"]:
            lines += ["", f"{arm}: Ragas skipped {o['ragas_skipped']} answers (no readable "
                          "citation or no reference); each counts as a fail."]
    lines += ["", "## Agent against Django, held out (paired)", "",
              "| measure | pairs | mean difference | permutation p | 95% bootstrap CI | "
              "improvement |", "|---|---|---|---|---|---|"]
    for m, c in rep["comparisons"].items():
        ci = "n/a" if c["ci"][0] is None else f"{c['ci'][0]:+.3f} to {c['ci'][1]:+.3f}"
        diff = "n/a" if c["mean_difference"] is None else f"{c['mean_difference']:+.3f}"
        lines.append(f"| {m} | {c['pairs']} | {diff} | {_p(c['p'])} | {ci} | "
                     f"{'yes' if c['improvement'] else 'no'} |")
    for m, c in rep["comparisons"].items():
        lines += ["", f"{m}: agent wins {', '.join(c['wins']) or 'none'}; "
                      f"losses {', '.join(c['losses']) or 'none'}."]
    lines += ["", "## Where the graders disagree", ""]
    for arm in ("django", "agent"):
        found = rep["disagreements"][arm]
        lines.append(f"{arm}: {len(found)}" + ("" if not found else "\n" + "\n".join(
            f"- {d['id']} {d['measure']}: IRIS {'pass' if d['iris'] else 'fail'}, "
            f"Ragas {'pass' if d['ragas'] else 'fail'}" for d in found)))
    lines += ["", LABELS_NOTE, "", "Proxy corpus only: never a finding about CIT-U research."]
    return "\n".join(lines) + "\n"
