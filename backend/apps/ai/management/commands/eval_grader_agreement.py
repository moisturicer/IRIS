"""Compare Ragas with IRIS's grader, and run the headline check (IR-1429, ADR-079 §3, §11).

    python manage.py eval_grader_agreement --from-run RUN.json --ragas RAGAS.json \\
        --part development --iris-pass-mark correctness=1 --iris-pass-mark support=1 \\
        [--retrieval RETRIEVAL.json [--retrieval-config LABEL]]

Reads three stored run files and nothing else: no database, no vendor, no cost.
The Ragas run must have scored this exact answer run file.
"""

from __future__ import annotations

import time
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.ai.evaluation import grader_agreement as ga
from apps.ai.evaluation import ragas_eval
from apps.ai.evaluation.ragas_calls import PROXY_POLICIES
from apps.ai.evaluation.runfile import file_digest, git_commit, load_json, write_json

DEFAULT_OUT = "../docs/evaluation/runs"


def _marks(values) -> dict:
    marks = {}
    for value in values or ():
        name, _, number = value.partition("=")
        try:
            marks[name.strip()] = float(number)
        except ValueError:
            raise CommandError(f"--iris-pass-mark {value!r} is not NAME=NUMBER") from None
    return marks


class Command(BaseCommand):
    help = "Grader agreement and the ADR-079 §11 headline check, from stored runs (IR-1429)."

    def add_arguments(self, parser):
        parser.add_argument("--from-run", required=True, metavar="RUN",
                            help="the answer-quality run file")
        parser.add_argument("--ragas", required=True, help="eval_ragas's report on that run")
        parser.add_argument("--part", required=True, choices=("development", "held_out"),
                            help="which part of the set the runs cover")
        parser.add_argument("--retrieval", help="a retrieval run file with ranks (IR-1424)")
        parser.add_argument("--retrieval-config", help="which configuration of that file")
        parser.add_argument("--iris-pass-mark", action="append", metavar="MEASURE=SCORE")
        parser.add_argument("--resamples", type=int, default=2000)
        parser.add_argument("--seed", type=int, default=0)
        parser.add_argument("--out", default=DEFAULT_OUT)

    def handle(self, *args, **options):
        answer, ragas = load_json(options["from_run"]), load_json(options["ragas"])
        policy = str(answer.get("data_policy") or "")
        problems = [] if policy in PROXY_POLICIES else [
            f"the answer run's data policy is {policy!r}, not proxy-corpus"]
        problems += ga.binding_problems(answer, file_digest(options["from_run"]), ragas)
        if not problems and not ragas_eval.lock_intact(ragas.get("lock") or {}):
            problems.append(ragas_eval.EDITED)
        if problems:
            raise CommandError("refusing: " + "; ".join(problems))
        bootstrap = {"resamples": options["resamples"], "seed": options["seed"]}
        try:
            agreement = ga.agreement(answer, ragas, iris_marks=_marks(options["iris_pass_mark"]),
                                     **bootstrap)
            headline = None
            if options["retrieval"]:
                retrieval = load_json(options["retrieval"])
                mismatch = ga.set_problems(answer, retrieval, options["retrieval_config"])
                if mismatch:
                    raise CommandError("refusing: " + "; ".join(mismatch))
                headline = {source: ga.headline_check(
                    correct, retrieval, config=options["retrieval_config"], **bootstrap)
                    for source, correct in (
                        ("iris", ga.iris_correctness(answer, ragas["engine"])),
                        ("ragas", ga.ragas_correctness(ragas)))}
        except ValueError as err:
            raise CommandError(str(err)) from None

        report = {
            "schema": "grader-agreement-1", "ticket": "IR-1429", "commit": git_commit(),
            "source_run": answer["run_id"], "set_id": answer["set_id"], "part": options["part"],
            "version": answer.get("version"), "data_policy": policy,
            "files": {"answer_run": file_digest(options["from_run"]),
                      "ragas_run": file_digest(options["ragas"]),
                      "retrieval_run": options["retrieval"] and file_digest(options["retrieval"])},
            "ragas_lock_sha256": ragas["lock"]["lock_sha256"],
            "models": {"answer": answer["models"]["answer"], "iris_grader": answer["grader_model"],
                       "ragas_grader": ragas["models"]["ragas_grader"]},
            "caveats": list(ga.CAVEATS), "agreement": agreement, "headline": headline,
            "headline_verdict": headline and ga.headline_verdict(headline["iris"]),
        }
        out = Path(options["out"])
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"{time.strftime('%Y%m%d-%H%M%S')}-agreement-{answer['run_id'][:8]}.json"
        write_json(path, report)
        path.with_suffix(".md").write_text(ga.render_markdown(report), encoding="utf-8")
        self.stdout.write(f"grader agreement -> {path}")
