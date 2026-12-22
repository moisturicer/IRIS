"""Score a stored answer-quality run with Ragas, offline and locked (IR-1428, ADR-079 §3–§5).

    python manage.py eval_ragas --write-lock L.json --pass-mark faithfulness=0.8 \\
        --pass-mark factual_correctness=0.5 [--structured-output json_schema] \\
        [--diagnostic context_recall]
    python manage.py eval_ragas --from-run RUN.json --set S.json --lock L.json --dry-run \\
        [--usd-per-m-in X --usd-per-m-out Y]
    python manage.py eval_ragas --from-run RUN.json --set S.json --lock L.json --call-cap N
    python manage.py eval_ragas --rejudge RAGAS.json --lock L2.json

``--rejudge`` applies another lock's pass marks to scores already paid for; sends nothing.
Reads no database and collects no answer. Only cited passages the case's reader
could read are sent, and only from proxy-corpus runs. Runs outside provider
admission on its own ``RAGAS_*`` key; ``--call-cap`` stops it at the approved count.
Needs ``requirements/evaluation.txt``.
"""

from __future__ import annotations

import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.ai.evaluation import answer_quality as aq
from apps.ai.evaluation import ragas_calls as rc
from apps.ai.evaluation import ragas_eval
from apps.ai.evaluation.runfile import file_digest, git_commit, load_json, write_json

DEFAULT_OUT = "../docs/evaluation/runs"
MEASUREMENTS = Path(settings.BASE_DIR).parent / "docs/evaluation/spikes/ir1427_measurements.json"


def vendor_transport():
    import httpx2

    return httpx2.HTTPTransport()


class _Unsent:
    """A transport for building metrics only: nothing is ever sent through it."""

    def handle_request(self, request):
        raise RuntimeError("building Ragas metrics sends nothing")

    def close(self):
        pass


def _ragas_version() -> str:
    try:
        return version("ragas")
    except PackageNotFoundError:
        raise CommandError("Ragas is not installed: pip install -r requirements/evaluation.txt") \
            from None


def _model() -> str:
    model = (settings.RAGAS_MODEL or "").strip()
    if not model:
        raise CommandError("RAGAS_MODEL must name the Ragas grader model")
    return model


def _prompt_sha(model: str, metrics) -> str:
    llm = rc.grader(model=model, api_key="unused", base_url="https://unused.invalid",
                    meter=rc.CallMeter(_Unsent(), cap=0))
    return rc.prompt_digest(rc.build_metrics(llm, metrics))


def _marks(values) -> dict:
    marks = {}
    for value in values or ():
        name, _, number = value.partition("=")
        try:
            marks[name.strip()] = float(number)
        except ValueError:
            raise CommandError(f"--pass-mark {value!r} is not NAME=NUMBER") from None
    return marks


def _usd(value) -> str:
    return "not priced (give --usd-per-m-in and --usd-per-m-out)" if value is None \
        else f"${value:.4f}"


class Command(BaseCommand):
    help = "Score a stored answer-quality run with Ragas under a frozen lock (IR-1428)."

    def add_arguments(self, parser):
        parser.add_argument("--from-run", metavar="RUN")
        parser.add_argument("--rejudge", metavar="RAGAS",
                            help="apply --lock's pass marks to this stored Ragas run")
        parser.add_argument("--set", help="the answer set the run was collected on")
        parser.add_argument("--lock")
        parser.add_argument("--engine", choices=("agent", "django"), default="agent")
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--call-cap", type=int,
                            help="vendor requests the approved estimate allows")
        parser.add_argument("--usd-per-m-in", type=float)
        parser.add_argument("--usd-per-m-out", type=float)
        parser.add_argument("--measurements", default=str(MEASUREMENTS))
        parser.add_argument("--out", default=DEFAULT_OUT)
        parser.add_argument("--write-lock", metavar="PATH")
        parser.add_argument("--pass-mark", action="append", metavar="METRIC=SCORE")
        parser.add_argument("--structured-output", choices=rc.MODES, default="json_schema")
        parser.add_argument("--diagnostic", action="append", choices=ragas_eval.DIAGNOSTICS)
        parser.add_argument("--max-tokens", type=int, default=2048)

    def handle(self, *args, **options):
        if options["write_lock"]:
            return self._write_lock(options)
        if options["rejudge"]:
            return self._rejudge(options)
        if not (options["from_run"] and options["set"] and options["lock"]):
            raise CommandError("scoring needs --from-run, --set and --lock")
        run, data, lock = (load_json(options[k]) for k in ("from_run", "set", "lock"))
        model = _model()
        cases, skipped = self._inputs(run, data, lock, model, options["engine"])
        if options["dry_run"]:
            return self._dry_run(cases, skipped, lock, options)
        self._score(run, data, lock, model, cases, skipped, options)

    def _write_lock(self, options):
        model = _model()
        names = (*ragas_eval.GRADED, *(options["diagnostic"] or ()))
        try:
            lock = ragas_eval.make_lock(
                ragas_version=_ragas_version(), grader_model=model,
                prompt_sha256=_prompt_sha(model, {n: ragas_eval.METRIC_SETTINGS[n] for n in names}),
                pass_marks=_marks(options["pass_mark"]),
                structured_output=options["structured_output"],
                diagnostics=options["diagnostic"] or (), max_tokens=options["max_tokens"])
        except ValueError as err:
            raise CommandError(str(err)) from None
        path = Path(options["write_lock"])
        if path.exists() and load_json(path) != lock:
            raise CommandError(f"{path} already holds a different frozen lock; pass marks are "
                               "frozen before any held-out run (ADR-079 §4), so write a new file")
        write_json(path, lock)
        self.stdout.write(f"Ragas lock -> {path}")

    def _rejudge(self, options):
        if not options["lock"]:
            raise CommandError("--rejudge needs the --lock whose pass marks to apply")
        try:
            report = ragas_eval.rejudge(load_json(options["rejudge"]), load_json(options["lock"]))
        except ValueError as err:
            raise CommandError(str(err)) from None
        self._write({**report, "rejudged_from_sha256": file_digest(options["rejudge"])}, options)

    def _write(self, report, options):
        out = Path(options["out"])
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"{time.strftime('%Y%m%d-%H%M%S')}-ragas-{report['source_run'][:8]}.json"
        if path.exists():
            raise CommandError(f"{path} already exists")
        write_json(path, report)
        path.with_suffix(".md").write_text(ragas_eval.render_markdown(
            {**report, "source_run": report["source_run"][:8]}), encoding="utf-8")
        overall = report["summary"]["overall"]
        self.stdout.write(f"Ragas -> {path}: {overall['ragas_pass']} of {overall['cases']} pass"
                          + (f"; stopped early: {report['stopped']}" if report["stopped"] else ""))

    def _inputs(self, run, data, lock, model, engine):
        if run.get("set_sha256") != aq.set_digest(data):
            raise CommandError(f"--set is not the set run {run.get('run_id')} was collected on")
        if engine not in run.get("rows", {}):
            raise CommandError(f"the run holds no {engine} answers")
        try:
            cases, skipped = rc.case_inputs(data, run, engine)
        except ValueError as err:
            raise CommandError(str(err)) from None
        if not ragas_eval.lock_intact(lock):
            raise CommandError(f"refusing to score: {ragas_eval.EDITED}")
        problems = ragas_eval.check_lock(lock, ragas_version=_ragas_version(), grader_model=model,
                                         prompt_sha256=_prompt_sha(model, lock["metrics"]))
        problems += rc.family_problems(answer=run["models"]["answer"],
                                       iris_grader=run["grader_model"], ragas_grader=model)
        if problems:
            raise CommandError("refusing to score: " + "; ".join(problems))
        return cases, skipped

    def _estimate(self, cases, lock, options):
        try:
            return ragas_eval.estimate(len(cases), lock, load_json(options["measurements"]),
                                       usd_per_m_in=options["usd_per_m_in"],
                                       usd_per_m_out=options["usd_per_m_out"])
        except ValueError as err:
            raise CommandError(str(err)) from None

    def _dry_run(self, cases, skipped, lock, options):
        est = self._estimate(cases, lock, options)
        plural = "case" if len(cases) == 1 else "cases"
        lines = [f"{len(cases)} {plural} to score, {len(skipped)} skipped:",
                 *[f"  {s['id']}: {s['reason']}" for s in skipped],
                 f"{est['expected_calls']} calls expected ({est['calls_per_case']} per case), "
                 f"up to {est['worst_case_requests']} requests with every retry",
                 f"~{est['expected_input_tokens']} input and ~{est['expected_output_tokens']} "
                 "output tokens expected",
                 f"cost: {_usd(est['expected_usd'])} expected, {_usd(est['worst_case_usd'])} "
                 "worst case",
                 *[f"note: {n}" for n in est["notes"]],
                 "Nothing was sent. A paid run needs --call-cap from the approved estimate."]
        self.stdout.write("\n".join(lines))

    def _score(self, run, data, lock, model, cases, skipped, options):
        cap = options["call_cap"]
        if cap is None:
            raise CommandError("a paid run needs --call-cap, from the approved estimate "
                               "(see --dry-run)")
        if options["usd_per_m_in"] is None or options["usd_per_m_out"] is None:
            raise CommandError("a paid run needs --usd-per-m-in and --usd-per-m-out, the prices "
                               "its approved estimate used")
        est = self._estimate(cases, lock, options)
        if cap < est["expected_calls"]:
            raise CommandError(f"--call-cap {cap} is below the {est['expected_calls']} calls "
                               "these cases need with no retry")
        if cap > est["worst_case_requests"]:
            raise CommandError(f"--call-cap {cap} is above the {est['worst_case_requests']} "
                               "requests the estimate allows with every retry")
        key = (settings.RAGAS_API_KEY or "").strip()
        if not key:
            raise CommandError("RAGAS_API_KEY must hold the Ragas grader's key")
        if key == (settings.LLM_API_KEY or "").strip():
            raise CommandError("Ragas must run on its own key, not LLM_API_KEY (ADR-079 §5)")

        meter = rc.CallMeter(vendor_transport(), cap=cap)
        llm = rc.grader(model=model, api_key=key, base_url=settings.RAGAS_BASE_URL, meter=meter,
                        mode=lock["structured_output"], reasks=lock["reasks"],
                        sdk_retries=lock["sdk_retries"], max_tokens=lock["max_tokens"])
        results, stopped = [], None
        try:
            for result in rc.iter_scores(cases, rc.build_metrics(llm, lock["metrics"]), meter):
                results.append(result)
        except (rc.CallCapReached, rc.KeyLimitReached) as stop:
            stopped = str(stop)
        scored = {r["id"] for r in results}
        judged = ragas_eval.judge(results, lock)
        report = {
            "schema": "ragas-run-1", "ticket": "IR-1428", "commit": git_commit(),
            "source_run": run["run_id"], "source_run_file_sha256": file_digest(options["from_run"]),
            "set_id": data["set_id"], "version": data["version"], "part": run.get("part"),
            "engine": options["engine"],
            "data_policy": run["data_policy"], "label_note": run.get("label_note"), "lock": lock,
            "models": {"answer": run["models"]["answer"], "iris_grader": run["grader_model"],
                       "ragas_grader": model},
            "call_cap": cap, "estimate": est, "stopped": stopped,
            "calls": {"sent": meter.sent, "refused": meter.refused, "statuses": meter.statuses(),
                      "prompt_tokens": sum(e.prompt_tokens for e in meter.exchanges),
                      "completion_tokens": sum(e.completion_tokens for e in meter.exchanges)},
            "skipped": skipped, "not_scored": [c.id for c in cases if c.id not in scored],
            "cases": judged, "summary": ragas_eval.summarize(judged, lock),
        }
        self._write(report, options)
