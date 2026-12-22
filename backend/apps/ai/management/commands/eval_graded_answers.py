"""Answer quality of the runtime agent on graded-v1, one part at a time (IR-1434, ADR-079).

    python manage.py eval_graded_answers --set S.json --graded-lock G.json \\
        --part development --write-answer-set A.json
    python manage.py eval_graded_answers --set S.json --graded-lock G.json \\
        --write-lock L.json --grader-model M
    python manage.py eval_graded_answers --set S.json --graded-lock G.json --part development \\
        --dry-run --costs-from RUN.json [--grader-usd-per-m-in X --grader-usd-per-m-out Y] \\
        [--run-ceiling-usd Z]
    python manage.py eval_graded_answers --set S.json --graded-lock G.json --part development \
        --lock L.json --grader-model M --reader EMAIL --runtime-gateway URL \
        --runtime-model M2 (--preflight | --run [--resume CHECKPOINT])
    python manage.py eval_graded_answers ... --lock L.json --grader-model M --rescore RUN.json
    python manage.py eval_graded_answers --set S.json --graded-lock G.json --part held_out \\
        --lock L.json --grader-model M --two-grader RUN.json --ragas RAGAS.json

Only --run and --rescore spend: each turn and grading call through enforced admission.
"""

from __future__ import annotations

import time
import uuid
from collections import Counter
from pathlib import Path

import httpx
from django.core.management.base import BaseCommand, CommandError

from apps.ai.evaluation import answer_quality as aq
from apps.ai.evaluation import graded_answers as ga
from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation import two_graders
from apps.ai.evaluation.replay import CampaignAttempts, RuntimeAttempts
from apps.ai.evaluation.runfile import file_digest, load_json, write_json
from apps.ai.evaluation.runtime_replay import (DEFAULT_DEADLINE_SECONDS, RuntimeSeam,
                                               collect_case_runtime)
from apps.ai.management.commands import eval_answer_quality as base

DEFAULT_OUT = "../docs/evaluation/runs"


def _usd(value) -> str:
    return "not priced" if value is None else f"${value:.4f}"


class Command(BaseCommand):
    help = "graded-v1 as answer cases: write a part, freeze the lock, price a run (IR-1434)."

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
        parser.add_argument("--preflight", action="store_true")
        parser.add_argument("--run", action="store_true")
        parser.add_argument("--rescore", metavar="RUN")
        parser.add_argument("--resume", metavar="CHECKPOINT",
                            help="continue an interrupted --run from its checkpoint")
        parser.add_argument("--two-grader", metavar="RUN",
                            help="combine a stored run with its Ragas scores; sends nothing")
        parser.add_argument("--ragas", metavar="FILE", help="eval_ragas's report on that run")
        parser.add_argument("--reader", metavar="EMAIL")
        parser.add_argument("--runtime-url")
        parser.add_argument("--runtime-gateway", metavar="URL")
        parser.add_argument("--runtime-model")
        parser.add_argument("--depth", choices=("ordinary", "deep"), default="deep")
        parser.add_argument("--data-policy", default="proxy-corpus-vendor-no-training")
        parser.add_argument("--grader-lane", default="chat")
        parser.add_argument("--run-deadline-seconds", type=float,
                            default=DEFAULT_DEADLINE_SECONDS)
        parser.add_argument("--out", default=DEFAULT_OUT)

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
        if options["two_grader"]:
            if not (options["lock"] and options["part"] and options["ragas"]):
                raise CommandError("--two-grader needs --lock, --part and --ragas")
            self._two_grader(ga.answer_set(data, options["part"]), options)
        paid = options["preflight"] or options["run"] or options["rescore"]
        if paid:
            if not (options["lock"] and options["part"]):
                raise CommandError("--preflight, --run and --rescore need --lock and --part")
            if options["rescore"] and (options["run"] or options["preflight"]):
                raise CommandError("--rescore is its own step, without --run or --preflight")
            if options["resume"] and not options["run"]:
                raise CommandError("--resume continues a --run")
            answers = ga.answer_set(data, options["part"])
            if options["rescore"]:
                self._rescore(answers, options)
            else:
                self._collect(answers, options)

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
        outcomes = Counter(case["expect"]["outcome"] for case in cases)
        lines = [f"{data['set_id']} {options['part']}: {est['cases']} cases, {est['turns']} turns "
                 f"({', '.join(f'{n} {o}' for o, n in sorted(outcomes.items()))})",
                 f"answers: {_usd(answer['expected'])} expected, {_usd(answer['high'])} high "
                 f"(priced from {est['reference_turns']} past turns)",
                 f"grading: {est['grading_calls']} calls, {_usd(est['grading_usd'])} "
                 f"(assuming {est['grader_tokens']['input']} in / "
                 f"{est['grader_tokens']['output']} out tokens each)",
                 f"ceiling: {_usd(est['ceiling_usd'])} if every turn and grading attempt "
                 "(one retry each) hit the run ceiling",
                 *[f"note: {n}" for n in est["notes"]],
                 "Nothing was sent. Ragas is priced after collection by eval_ragas --dry-run."]
        self.stdout.write("\n".join(lines))

    def _two_grader(self, data, options):
        """ADR-079 §3 on one part: reads stored files, sends and grades nothing."""
        record, ragas = load_json(options["two_grader"]), load_json(options["ragas"])
        if record.get("set_sha256") != aq.set_digest(data):
            raise CommandError("the run file was collected on another part or set")
        if record.get("lock") != load_json(options["lock"]):
            raise CommandError("the run was graded under another answer lock")
        problems = two_graders.ragas_problems(ragas, record, ga.ENGINE)
        if not problems:
            problems = two_graders.family_problems(record, ragas["lock"])
        if problems:
            raise CommandError("refusing a two-grader report: " + "; ".join(problems))
        access = aq.Access.from_dict(record["access"])
        rows, grades = record["rows"][ga.ENGINE], record["grades"].get(ga.ENGINE) or {}
        scores = [ga.score_case(c, rows.get(c["id"]), access, grades.get(c["id"]))
                  for c in data["cases"]]
        rep = two_graders.single_report(data, scores, ragas, engine=ga.ENGINE,
                                        conditions=record.get("conditions") or [])
        out = Path(options["out"])
        out.mkdir(parents=True, exist_ok=True)
        path = out / (f"{time.strftime('%Y%m%d-%H%M%S')}-two-grader-{data['part']}-"
                      f"{record['run_id'][:8]}.json")
        write_json(path, {"schema": "two-grader-single-1", "ticket": ga.TICKET,
                          "source_run": record["run_id"], "set_id": data["set_id"],
                          "version": data["version"], "models": ragas["models"],
                          "ragas_lock": ragas["lock"], "label_note": data["label_note"],
                          "source_files": {"run": file_digest(options["two_grader"]),
                                           "ragas": file_digest(options["ragas"])}, **rep})
        path.with_suffix(".md").write_text(two_graders.render_single_markdown(
            rep, set_id=data["set_id"], version=data["version"], run_id=record["run_id"],
            models=ragas["models"], ragas_lock=ragas["lock"], label_note=data["label_note"]),
            encoding="utf-8")
        self.stdout.write(f"{len(rep['disagreements'])} disagreements -> {path.with_suffix('.md')}")
        for problem in rep["problems"]:
            self.stdout.write(f"  {problem}")

    # -- the paid run ---------------------------------------------------------------

    def _collect(self, data, options):
        if not (options["runtime_url"] or options["runtime_gateway"]) or not options["runtime_model"]:
            raise CommandError("--run needs --runtime-url (or --runtime-gateway) and "
                               "--runtime-model")
        if options["runtime_gateway"] and not base._service_secret():
            raise CommandError("--runtime-gateway needs AI_GATEWAY_SERVICE_SECRET")
        clash = ga.family_problems(runtime_model=options["runtime_model"],
                                   grader_model=options["grader_model"])
        if clash:
            raise CommandError("refusing to pay: " + "; ".join(clash))
        limits = base.admission_limits()
        user = base._user(options["reader"], ga.READER)
        access, problems = measure_access(data, user)
        if problems:
            raise CommandError("access state is not what the set needs:\n  "
                               + "\n  ".join(problems))
        seam = self._seam(options, user)
        budget = aq.Budget(run_ceiling_micros=limits.run.cost_micros,
                           remaining=base.campaign_remaining(limits), arms=1, graded=ga.GRADING_ATTEMPTS)
        if options["preflight"]:
            return self._preflight(data, options, limits, seam, budget)
        if not options["run"]:
            return
        pins = {"set_sha256": aq.set_digest(data), "part": data["part"],
                "runtime_model": options["runtime_model"], "grader_model": options["grader_model"],
                "depth": options["depth"], "data_policy": options["data_policy"],
                "campaign_key": limits.campaign_key}
        checkpoint, checkpoint_path = self._checkpoint(data, options, pins)
        kept, todo = ga.resume_split(data["cases"], checkpoint["rows"])
        if options["resume"]:
            self.stdout.write(f"resuming {checkpoint['run_id'][:8]}: {len(kept)} cases kept, "
                              f"{len(todo)} to collect")
        runtime_attempts = RuntimeAttempts(limits.campaign_key)

        def agent(case):
            return collect_case_runtime(seam, case, attempts=runtime_attempts,
                                        limits={"case_attempts": 10 ** 6}, depth=options["depth"],
                                        deadline_seconds=options["run_deadline_seconds"])

        started = time.monotonic()
        rows_so_far = dict(kept)

        def save(arm, case, row):
            rows_so_far[case["id"]] = row
            write_json(checkpoint_path, {
                **checkpoint, "rows": rows_so_far,
                "collection_seconds": checkpoint["collection_seconds"]
                + round(time.monotonic() - started)})

        collected = aq.collect_both(todo, {ga.ENGINE: agent}, fits=budget.fits, on_row=save)
        rows = {ga.ENGINE: {c["id"]: rows_so_far[c["id"]] for c in data["cases"]
                            if c["id"] in rows_so_far}}
        after, _ = measure_access(data, user)
        conditions = [] if after.as_dict() == access.as_dict() else [
            "access state changed during the run"]
        conditions += base._served_model_problems(rows[ga.ENGINE], options["runtime_model"])
        conditions += aq.throttled_problems(rows)
        conditions += base._stray_attempts(
            CampaignAttempts(limits.campaign_key).since(checkpoint["watermark"]), rows)
        partial = {"rows": rows, "not_run": collected["not_run"], "conditions": conditions,
                   "run_id": checkpoint["run_id"],
                   "collection_seconds": checkpoint["collection_seconds"]
                   + round(time.monotonic() - started),
                   "campaign_key": limits.campaign_key, "access": access.as_dict(),
                   "runtime_model": options["runtime_model"], "grades": {ga.ENGINE: {}},
                   "depth": options["depth"], "data_policy": options["data_policy"]}
        path = checkpoint_path.with_name(checkpoint_path.name.replace(".checkpoint", ""))
        write_json(path, self._record(data, options, partial, []))
        checkpoint_path.unlink()
        self.stdout.write(f"collected -> {path} ({len(collected['not_run'])} not run)")
        self._grade(data, options, partial, path, budget.fits_grade)

    def _checkpoint(self, data, options, pins):
        """The run's saved progress: a new one, or the one --resume names."""
        if options["resume"]:
            path = Path(options["resume"])
            checkpoint = load_json(path)
            problems = ga.checkpoint_problems(checkpoint, **pins)
            if problems:
                raise CommandError("cannot resume this checkpoint: " + "; ".join(problems))
            return checkpoint, path
        run_id = str(uuid.uuid4())
        path = Path(options["out"]) / (f"{time.strftime('%Y%m%d-%H%M%S')}-IR-1434-graded-answers-"
                                       f"{data['part']}-{run_id[:8]}.checkpoint.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        checkpoint = {"schema": ga.CHECKPOINT_SCHEMA, **pins, "run_id": run_id,
                      "watermark": CampaignAttempts(pins["campaign_key"]).snapshot(),
                      "collection_seconds": 0, "rows": {}}
        write_json(path, checkpoint)
        self.stdout.write(f"saving progress to {path}; continue with --resume {path}")
        return checkpoint, path

    def _rescore(self, data, options):
        limits = base.admission_limits()
        path = Path(options["rescore"])
        record = load_json(path)
        if record.get("set_sha256") != aq.set_digest(data):
            raise CommandError("the run file was collected on another part or set")
        if record.get("grader_model") != options["grader_model"]:
            raise CommandError("rescore with the run's own pinned grader")
        budget = aq.Budget(run_ceiling_micros=limits.run.cost_micros,
                           remaining=base.campaign_remaining(limits), arms=1, graded=ga.GRADING_ATTEMPTS)
        partial = {k: record[k] for k in ("rows", "not_run", "conditions", "run_id",
                                          "collection_seconds", "campaign_key", "access",
                                          "grades")}
        partial["runtime_model"] = record["models"]["runtime"]
        partial["depth"] = record["runtime"]["depth"]
        partial["data_policy"] = record["data_policy"]
        self._grade(data, options, partial, path, budget.fits_grade)

    def _grade(self, data, options, partial, path, fits_grade):
        grader = base.admitted_grader(model=options["grader_model"],
                                      max_tokens=options["grader_max_tokens"],
                                      lane=options["grader_lane"], run_id=partial["run_id"],
                                      rubric=ga.RUBRIC)
        grades, problems = aq.grade_all(data["cases"], partial["rows"],
                                        aq.Access.from_dict(partial["access"]), grader,
                                        fits=fits_grade, previous=partial["grades"])
        partial["grades"] = grades
        record = self._record(data, options, partial, problems)
        write_json(path, record)
        path.with_suffix(".md").write_text(ga.render_markdown(record), encoding="utf-8")
        overall = record["summaries"][ga.ENGINE]["overall"]
        self.stdout.write(f"graded -> {path.with_suffix('.md')}: correctness "
                          f"{aq._pct(overall['correctness'])}, {overall['ungraded']} ungraded")
        for problem in problems:
            self.stdout.write(f"  {problem}")

    def _record(self, data, options, partial, problems):
        return ga.run_record(
            data, rows=partial["rows"], grades=partial["grades"],
            access=aq.Access.from_dict(partial["access"]), not_run=partial["not_run"],
            conditions=partial["conditions"], run_id=partial["run_id"],
            lock=load_json(options["lock"]), grader_model=options["grader_model"],
            runtime_model=partial["runtime_model"], campaign_key=partial["campaign_key"],
            depth=partial["depth"], data_policy=partial["data_policy"],
            set_file_sha256=file_digest(options["set"]), grading_problems=problems,
            collection_seconds=partial["collection_seconds"])

    def _seam(self, options, user):
        client = httpx.Client(base_url=options["runtime_gateway"] or options["runtime_url"],
                              timeout=options["run_deadline_seconds"])
        if options["runtime_gateway"]:
            reader = base._Reader(user)
            return RuntimeSeam(client, prefix="/api/v1/ai", headers=base._edge_headers(
                base._grant_fetcher(reader), secret=base._service_secret(), record_id=None))
        return RuntimeSeam(client, headers=base._bearer(user))

    def _preflight(self, data, options, limits, seam, budget):
        """Every check a paid run makes before sending, and nothing sent."""
        known = {base.normalize_model(k) for k in limits.prices}
        problems = [f"no admission price for {m}" for m in
                    sorted({options["runtime_model"], options["grader_model"]})
                    if base.normalize_model(m) not in known]
        problems += base._throttle_problems(turns=sum(len(c["turns"]) for c in data["cases"]))
        if options["runtime_gateway"]:
            try:
                seam.headers()
            except CommandError as exc:
                problems.append(f"the reader got no runtime grant: {exc}")
        try:
            edge = seam.reopen(uuid.uuid4())  # no such Conversation: 404 once auth passes
            if edge.status_code != 404:
                problems.append(f"a reader request through the runtime answered "
                                f"{edge.status_code}, not 404")
        except httpx.HTTPError as exc:
            problems.append(f"a reader request through the runtime failed: {exc}")
        try:
            probe = httpx.get(f"{options['runtime_gateway'] or options['runtime_url']}/health",
                              timeout=10)
            if probe.status_code >= 500:
                problems.append(f"the runtime answered {probe.status_code}")
        except httpx.HTTPError as exc:
            problems.append(f"the runtime is unreachable: {exc}")
        worst = sum(budget.worst_case_micros(c) for c in data["cases"]) / 1e6
        self.stdout.write(f"campaign {limits.campaign_key}: ${budget.remaining() / 1e6:.2f} left; "
                          f"all {len(data['cases'])} cases at their worst ${worst:.2f}")
        if problems:
            raise CommandError("preflight failed:\n  " + "\n  ".join(problems))
        self.stdout.write("preflight passed: nothing was sent")


def measure_access(data, user) -> tuple[aq.Access, list[str]]:
    """Each corpus title's one Record, and whether the reader can read and send every one."""
    from apps.ai.grants.reads import research_records
    from apps.ai.policy import decision_for_record
    from apps.records.models import Record

    problems, ids = [], {}
    for title in data["corpus"]["titles"]:
        found = list(Record.objects.filter(title=title).values_list("pk", flat=True))
        if len(found) != 1:
            problems.append(f"{title!r}: {len(found)} Records carry this title, need exactly 1")
        else:
            ids[title] = found[0]
    readable = set(research_records(user).values_list("pk", flat=True))
    unreadable = [t for t, pk in ids.items() if pk not in readable]
    if unreadable:
        problems.append(f"the reader cannot read {len(unreadable)} corpus papers, "
                        f"e.g. {unreadable[0]!r}")
    extra = len(readable - set(ids.values()))
    if extra:
        problems.append(f"the reader can read {extra} Records beyond the corpus; the labels "
                        "assume exactly the corpus papers")
    papers = {r.pk: r for r in Record.objects.filter(pk__in=ids.values())}

    def refusal(pk):
        decision = decision_for_record(papers[pk])
        return None if decision.allowed else decision.explain()
    problems += base._withheld_problems(list(papers.values()), refusal)
    return aq.Access(title_to_id=ids, visible={ga.READER: readable}), problems
