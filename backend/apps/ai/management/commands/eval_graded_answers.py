"""Answer quality of the runtime agent on graded-v1, one part at a time (IR-1434, ADR-079).

    python manage.py eval_graded_answers --set S.json --graded-lock G.json \\
        --part development --write-answer-set A.json
    python manage.py eval_graded_answers --set S.json --graded-lock G.json \\
        --write-lock L.json --grader-model M
    python manage.py eval_graded_answers --set S.json --graded-lock G.json --part development \\
        --dry-run --costs-from RUN.json [--grader-usd-per-m-in X --grader-usd-per-m-out Y] \\
        [--run-ceiling-usd Z]

Every path here is free: no database, no vendor. ``--write-answer-set`` writes the
part as the answer set ``eval_ragas --set`` reads. ``--write-lock`` freezes both
parts, aq-rubric-2 and IRIS's grader, once. ``--dry-run`` prices a run of the
part from a past run's per-turn costs, for the owner to approve before any paid run.
"""

from __future__ import annotations

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.ai.evaluation import graded_answers as ga
from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation.runfile import load_json, write_json


def _usd(value) -> str:
    return "not priced" if value is None else f"${value:.4f}"


class Command(BaseCommand):
    help = "Collect and grade the runtime agent's answers on graded-v1 (IR-1434); free paths."

    def add_arguments(self, parser):
        parser.add_argument("--set", required=True)
        parser.add_argument("--graded-lock", required=True)
        parser.add_argument("--part", choices=gs.SPLITS)
        parser.add_argument("--write-answer-set", metavar="PATH")
        parser.add_argument("--write-lock", metavar="PATH")
        parser.add_argument("--lock", help="the answer lock --write-lock froze")
        parser.add_argument("--grader-model")
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--costs-from", metavar="RUN",
                            help="a past answer-quality run whose agent turns price the estimate")
        parser.add_argument("--grader-usd-per-m-in", type=float)
        parser.add_argument("--grader-usd-per-m-out", type=float)
        parser.add_argument("--grader-input-tokens", type=int, default=4000)
        parser.add_argument("--grader-max-tokens", type=int, default=2000)
        parser.add_argument("--run-ceiling-usd", type=float,
                            help="admission's per-run ceiling, for the worst case")

    def handle(self, *args, **options):
        data, graded_lock = load_json(options["set"]), load_json(options["graded_lock"])
        problems = gs.check_lock(data, graded_lock)
        if problems:
            raise CommandError(f"{options['set']} does not match its lock: {', '.join(problems)}")
        if options["write_lock"]:
            self._write_lock(data, graded_lock, options)
        if options["lock"]:
            self._check_lock(data, graded_lock, options)
        if (options["write_answer_set"] or options["dry_run"]) and not options["part"]:
            raise CommandError("--write-answer-set and --dry-run need --part")
        if options["write_answer_set"]:
            path = Path(options["write_answer_set"])
            write_json(path, ga.answer_set(data, options["part"]))
            self.stdout.write(f"{data['set_id']} {options['part']} -> {path}")
        if options["dry_run"]:
            self._dry_run(data, options)

    def _write_lock(self, data, graded_lock, options):
        if not options["grader_model"]:
            raise CommandError("--write-lock needs the --grader-model it freezes")
        lock = ga.make_lock(data, graded_lock, grader_model=options["grader_model"])
        path = Path(options["write_lock"])
        if path.exists() and load_json(path) != lock:
            raise CommandError(f"{path} already freezes a different set, rubric or grader; "
                               "write a new lock file")
        write_json(path, lock)
        self.stdout.write(f"froze {data['set_id']} v{data['version']} under "
                          f"{ga.RUBRIC_VERSION} -> {path}")

    def _check_lock(self, data, graded_lock, options):
        if not options["grader_model"]:
            raise CommandError("--lock needs the --grader-model it froze")
        problems = ga.check_lock(data, graded_lock, load_json(options["lock"]),
                                 grader_model=options["grader_model"])
        if problems:
            raise CommandError("the answer lock does not hold: " + "; ".join(problems))

    def _dry_run(self, data, options):
        cases = ga.answer_set(data, options["part"])["cases"]
        rows = []
        if options["costs_from"]:
            rows = list((load_json(options["costs_from"]).get("rows") or {}).get("agent", {})
                        .values())
        prices = None
        if options["grader_usd_per_m_in"] is not None and options["grader_usd_per_m_out"] is not None:
            prices = (options["grader_usd_per_m_in"], options["grader_usd_per_m_out"])
        ceiling = options["run_ceiling_usd"]
        est = ga.estimate(cases, rows, grader_input_tokens=options["grader_input_tokens"],
                          grader_output_tokens=options["grader_max_tokens"],
                          grader_usd_per_m=prices,
                          run_ceiling_micros=None if ceiling is None else round(ceiling * 1e6))
        answer = est["answer_usd"] or {"expected": None, "high": None}
        outcomes = {}
        for case in cases:
            outcome = case["expect"]["outcome"]
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
        lines = [f"{data['set_id']} {options['part']}: {est['cases']} cases, {est['turns']} turns "
                 f"({', '.join(f'{n} {o}' for o, n in sorted(outcomes.items()))})",
                 f"answers: {_usd(answer['expected'])} expected, {_usd(answer['high'])} high "
                 f"(priced from {est['reference_turns']} past turns)",
                 f"grading: {est['grading_calls']} calls, {_usd(est['grading_usd'])} "
                 f"(at most {est['grader_tokens']['input']} in / "
                 f"{est['grader_tokens']['output']} out tokens each)",
                 f"ceiling: {_usd(est['ceiling_usd'])} if every turn and call hit the run ceiling",
                 *[f"note: {n}" for n in est["notes"]],
                 "Nothing was sent. Ragas is priced after collection by eval_ragas --dry-run."]
        self.stdout.write("\n".join(lines))
