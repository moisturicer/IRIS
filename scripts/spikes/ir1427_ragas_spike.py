"""IR-1427 spike: Ragas calls, tokens and retries on a stored answer-quality run. No paid call.

Every call goes to the offline recorded vendor (apps/ai/evaluation/tests/ragas_vendor.py).
Needs requirements/evaluation.txt. From backend/:

    python ../scripts/spikes/ir1427_ragas_spike.py \
        ../docs/evaluation/runs/20261117-012511-IR-956-answer-quality-a18a1698.json \
        ../docs/evaluation/answer-quality/answer-quality-v2.json \
        ../docs/evaluation/spikes/ir1427_measurements.json
"""

import json
import os
import statistics
import sys
from collections import Counter
from importlib.metadata import version

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
import testing.hermetic_env  # noqa: E402,F401
import django  # noqa: E402

django.setup()

from apps.ai.evaluation import ragas_calls as rc  # noqa: E402
from apps.ai.evaluation.tests.ragas_vendor import BASE_URL, MALFORMED, RecordedVendor  # noqa: E402

MODEL = "google/grader-under-test"
METRICS = ("faithfulness", "factual_correctness")
#: OpenRouter's public /api/v1/models listing, read 2026-12-21: USD per million tokens.
CANDIDATES = {
    "deepseek/deepseek-v4.1-flash": (0.13, 0.59),
    "qwen/qwen3.8-flash": (0.15, 0.47),
    "google/gemini-3.5-flash-lite": (0.30, 2.50),
    "mistralai/mistral-large-4-0": (0.70, 2.10),
    "google/gemini-4-hydrogen": (1.50, 7.50),
}
ANSWERING, IRIS_GRADER = "openai/gpt-6-luna", "anthropic/claude-haiku-5.5"


def _run(cases, *, faults=(), cap=10**6, **kwargs):
    vendor = RecordedVendor(faults=faults)
    meter = rc.CallMeter(vendor.transport(), cap=cap)
    llm = rc.grader(model=MODEL, api_key="offline", base_url=BASE_URL, meter=meter, **kwargs)
    try:
        results, error = rc.score_cases(cases, llm, meter, metrics=METRICS), None
    except Exception as err:  # the experiment records what stopped the run
        results, error = None, f"{type(err).__name__}: {str(err)[:160]}"
    return results, meter, error


def _steps(meter):
    """Prompt and completion tokens for each of the six calls, in Ragas's order."""
    by_case = {}
    for e in meter.exchanges:
        by_case.setdefault(e.label.split(":")[0], []).append(e)
    names = ["faithfulness:statements", "faithfulness:verdicts", "factual:claims(answer)",
             "factual:verdicts(vs reference)", "factual:claims(reference)",
             "factual:verdicts(vs answer)"]
    steps = {n: {"prompt": [], "completion": []} for n in names}
    for exchanges in by_case.values():
        for name, e in zip(names, exchanges):
            steps[name]["prompt"].append(e.prompt_tokens)
            steps[name]["completion"].append(e.completion_tokens)
    return {n: {"cases": len(v["prompt"]),
                "prompt_mean": round(statistics.mean(v["prompt"]), 1),
                "prompt_max": max(v["prompt"]),
                "completion_mean": round(statistics.mean(v["completion"]), 1),
                "completion_max": max(v["completion"])} for n, v in steps.items() if v["prompt"]}


def _summary(results):
    calls = [sum(r["calls"].values()) for r in results]
    per = {m: {"calls_mean": statistics.mean(r["calls"][m] for r in results),
               "calls_max": max(r["calls"][m] for r in results),
               "prompt_mean": round(statistics.mean(r["prompt_tokens"][m] for r in results), 1),
               "completion_mean": round(statistics.mean(r["completion_tokens"][m]
                                                        for r in results), 1)}
           for m in METRICS}
    return {"cases": len(results), "calls_per_case_mean": statistics.mean(calls),
            "calls_per_case_max": max(calls), "per_metric": per}


def _retry_probe(case, label, **kwargs):
    results, meter, error = _run([case], **kwargs)
    return {"probe": label, "requests_sent": meter.sent, "statuses": meter.statuses(),
            "stopped_by": error, "scored": results is not None}


def _reask_tokens(case):
    """Extra prompt tokens a reask carries beyond the refused reply."""
    _, meter, _ = _run([case], faults=[MALFORMED], reasks=1, sdk_retries=0)
    first, second = meter.exchanges[0], meter.exchanges[1]
    return second.prompt_tokens - first.prompt_tokens - first.completion_tokens


def main(run_path, set_path, out_path):
    with open(run_path, encoding="utf-8") as f:
        run = json.load(f)
    with open(set_path, encoding="utf-8") as f:
        answer_set = json.load(f)
    inputs = {engine: rc.case_inputs(answer_set, run, engine) for engine in run["rows"]}
    cases, skipped = inputs["agent"]

    modes = {}
    for mode in rc.MODES:
        results, meter, error = _run(cases, mode=mode, sdk_retries=0)
        assert error is None, error
        modes[mode] = {"summary": _summary(results), "steps": _steps(meter),
                       "statuses": meter.statuses()}

    probe = cases[0]
    retries = [
        _retry_probe(probe, "schema refused every time, library defaults",
                     faults=[MALFORMED] * 50, reasks=None, sdk_retries=None),
        _retry_probe(probe, "schema refused every time, reasks=1 sdk_retries=0",
                     faults=[MALFORMED] * 50, sdk_retries=0),
        _retry_probe(probe, "HTTP 500 twice then served, reasks=1 sdk_retries=2",
                     faults=[500, 500], sdk_retries=2),
        _retry_probe(probe, "HTTP 500 every time, library defaults",
                     faults=[500] * 50, reasks=None, sdk_retries=None),
        _retry_probe(probe, "HTTP 429 every time, library defaults",
                     faults=[429] * 50, reasks=None, sdk_retries=None),
        _retry_probe(probe, "HTTP 402 key out of credit, library defaults",
                     faults=[402] * 50, reasks=None, sdk_retries=None),
        _retry_probe(probe, "call cap 4 over two metrics needing 6", cap=4),
    ]
    reask = _reask_tokens(probe)

    steps = modes["json"]["steps"]
    worst = {}
    for model, (usd_in, usd_out) in CANDIDATES.items():
        per_case = {}
        for label, attempts, sdk in (
                ("reasks=1, sdk_retries=2, failed HTTP unbilled", 2, 0),
                ("library defaults reasks=3, sdk_retries=2, every send billed", 4, 2)):
            per_case[label] = round(sum(
                rc.worst_case_call_usd(s["prompt_max"] + 1024, max_tokens=1024, attempts=attempts,
                                       sdk_retries=sdk, reask_tokens=reask,
                                       usd_per_m_in=usd_in, usd_per_m_out=usd_out)
                for s in steps.values()) * 100, 4)
        expected = sum((s["prompt_mean"] * usd_in + s["completion_mean"] * usd_out) / 1e6
                       for s in steps.values()) * 100
        worst[model] = {"usd_per_m_in": usd_in, "usd_per_m_out": usd_out,
                        "expected_usd_per_100_cases": round(expected, 4),
                        "worst_case_usd_per_100_cases": per_case,
                        "family_problems": rc.family_problems(
                            answer=ANSWERING, iris_grader=IRIS_GRADER, ragas_grader=model)}

    report = {
        "ticket": "IR-1427", "paid_calls": 0,
        "versions": {p: version(p) for p in ("ragas", "instructor", "openai")},
        "run": {"path": run_path, "run_id": run["run_id"], "set_id": run["set_id"],
                "data_policy": run["data_policy"], "models": run["models"],
                "grader_model": run["grader_model"]},
        "tokenizer": "vendored Qwen2 BPE (voyage-context-4), an estimate of the grader's",
        "ragas_defaults": {"max_tokens": 1024, "temperature": 0.01, "top_p": 0.1,
                           "instructor_mode": "json"},
        "inputs": {engine: {"scored": len(c), "skipped": dict(Counter(s["reason"] for s in sk))}
                   for engine, (c, sk) in inputs.items()},
        "agent_skips": skipped,
        "multi_turn_cases_scored": sum(1 for c in cases if c.earlier_questions),
        "reference_words_mean": round(statistics.mean(len(c.reference.split()) for c in cases), 1),
        "contexts_per_case_mean": round(statistics.mean(len(c.retrieved_contexts)
                                                        for c in cases), 2),
        "modes": modes, "retries": retries, "reask_tokens": reask, "cost": worst,
    }
    with open(out_path, "w", encoding="utf-8") as out:
        json.dump(report, out, indent=1, ensure_ascii=False)
        out.write("\n")
    print(json.dumps({k: report[k] for k in ("inputs", "retries", "reask_tokens")}, indent=1))
    print(json.dumps({m: v["summary"]["calls_per_case_mean"] for m, v in modes.items()}))
    print(json.dumps(worst, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
