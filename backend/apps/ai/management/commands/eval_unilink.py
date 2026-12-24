"""Estimate, run and score UniLink's evaluation (IR-1457).

    # what it would cost: sends nothing, and is what the command does unless told otherwise
    python manage.py eval_unilink --lock LOCK --cache DIR --side development \\
        --model VENDOR/MODEL --marker-model OTHER/MODEL --price NAME=IN,OUT ...
    # the same, really run: admitted, and stopped before any step that would pass the call limit
    ... --run --call-cap N --out RUN.jsonl          # and --resume RUN.jsonl after a crash
    # score a stored run: reads files and calls no model
    python manage.py eval_unilink --lock LOCK --cache DIR --score RUN.jsonl --report REPORT.md

Three systems answer the same inputs over the same pool: similarity, one prompt that
sees the 50 nearest projects, and UniLink. `--providers fake` runs the whole path with
stand-ins for the vendors, to rehearse the rating sheets. It measures nothing.

UniLink runs through the product's own code, in the database `load_unilink_corpus` filled.
A paid run also needs `AI_UNILINK_ENABLED=True` and UniLink's own model settings.

**The test set runs once.** It needs a freeze (`--freeze`) of the code, models and lock,
every hidden need checked by a person and every volunteer idea in place, and a second
test run is refused. Public awards only: never a finding about CIT-U research (ADR-023).
"""

from __future__ import annotations

import hashlib
import uuid
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.test.utils import override_settings

from apps.ai.evaluation import unilink_benchmarks as benchmarks
from apps.ai.evaluation import unilink_corpus as corpora
from apps.ai.evaluation import unilink_run as runs
from apps.ai.evaluation import unilink_sheets as sheets
from apps.ai.evaluation import unilink_systems as systems
from apps.ai.evaluation.runfile import git_commit, load_json, write_json
from apps.ai.evaluation.unilink import ONE_PROMPT, SIMILARITY, SYSTEMS, UNILINK, MeasureError
from apps.ai.management.commands.load_unilink_corpus import locked_corpus, outside_repository
from apps.ai.management.commands.unilink_sheets import read_folder

NEEDS_UNILINK = {runs.HIDDEN, runs.MARKS, runs.REPEAT, runs.SEARCH}
#: What a freeze covers: the three systems, and the pass marks and scoring.
UNILINK_CODE = "apps/ai/unilink"
FROZEN_CODE = (UNILINK_CODE, "apps/ai/retrieval/fusion.py", "apps/ai/similarity.py", "apps/ai/indexing.py",
               "apps/ai/evaluation/unilink_database.py", "apps/ai/evaluation/unilink_live.py",
               "apps/ai/evaluation/unilink_systems.py", "apps/ai/evaluation/unilink_run.py",
               "apps/ai/evaluation/unilink.py", "apps/ai/evaluation/stats.py",
               "apps/ai/evaluation/unilink_sheets.py", "apps/ai/management/commands/eval_unilink.py")


def frozen_digest(names=FROZEN_CODE) -> str:
    """The code a freeze covers, so a later commit to anything else doesn't break it."""
    found, base = hashlib.sha256(), Path(settings.BASE_DIR)
    for name in names:
        path = base / name
        for file in [path] if path.is_file() else sorted(path.rglob("*.py")) if path.is_dir() else ():
            if "tests" not in file.parts:
                found.update(file.relative_to(base).as_posix().encode())
                found.update(file.read_bytes().replace(b"\r\n", b"\n"))
    return found.hexdigest()


class LedgerMeter(runs.Meter):
    """Counts from admission's ledger, so a call lost to a crash is still counted."""

    def __init__(self, campaign_key: str, cursor: int | None = None):
        from apps.ai.evaluation.replay import CampaignAttempts

        self.attempts = CampaignAttempts(campaign_key)
        self.cursor = self.attempts.snapshot() if cursor is None else cursor

    def calls(self):
        return len(self.attempts.since(self.cursor))

    def usd(self):
        return sum(row["cost_usd"] for row in self.attempts.since(self.cursor))


class Command(BaseCommand):
    help = "Estimate, run and score UniLink against similarity and one prompt (IR-1457)."

    def add_arguments(self, parser):
        parser.add_argument("--lock", required=True)
        parser.add_argument("--cache", required=True, help="load_unilink_corpus's folder.")
        parser.add_argument("--side", choices=(corpora.DEVELOPMENT, corpora.TEST), default=corpora.DEVELOPMENT)
        parser.add_argument("--systems", default=",".join(SYSTEMS))
        parser.add_argument("--stages", default=",".join(runs.STAGES))
        parser.add_argument("--volunteer-ideas", metavar="FILE")
        parser.add_argument("--inputs-each", type=int, metavar="N",
                            help="Only the first N UK awards, US awards and ideas: 10 is the ticket's 30 test inputs.")
        parser.add_argument("--model", help="The strong model UniLink and the one prompt share.")
        parser.add_argument("--marker-model", help="Marks hidden needs. Another vendor's.")
        parser.add_argument("--embed-model", default="voyage-context-4")
        parser.add_argument("--rerank-model", default=settings.VOYAGE_RERANK_MODEL)
        parser.add_argument("--price", action="append", default=[], metavar="MODEL=IN,OUT",
                            help="US$ per million tokens. Repeat for each model.")
        parser.add_argument("--providers", choices=("real", "fake"), default="real")
        action = parser.add_mutually_exclusive_group()
        action.add_argument("--run", action="store_true")
        action.add_argument("--resume", metavar="RUN")
        action.add_argument("--score", metavar="RUN")
        action.add_argument("--freeze", metavar="PATH", help="Freeze code, models and lock before the test run.")
        parser.add_argument("--call-cap", type=int, help="The most vendor calls this run may make in all.")
        parser.add_argument("--frozen", metavar="PATH", help="The freeze a test run was made under.")
        parser.add_argument("--out", metavar="RUN", help="The new run file. Holds quotes: keep it out of the repository.")
        parser.add_argument("--report", metavar="PATH")
        parser.add_argument("--lane", default="chat")
        parser.add_argument("--read-again", action="store_true",
                            help="Drop another model's saved readings and pay to read every project again.")
        parser.add_argument("--sheet", metavar="DIR", help="With --score: the folder unilink_sheets wrote for this run.")
        parser.add_argument("--ratings", nargs="+", default=[], metavar="FILE", help="The files raters sent back.")
        parser.add_argument("--marks-sheet", metavar="DIR", help="The same for unilink_sheets --marks.")
        parser.add_argument("--marks-ratings", nargs="+", default=[], metavar="FILE")

    def handle(self, *args, **options):
        self.options, self.cache, self.vendors = options, Path(options["cache"]), nullcontext()
        self.lock = load_json(options["lock"])
        try:
            if options["score"]:
                return self._score()
            self._read_inputs()
            if options["freeze"]:
                return self._freeze()
            self._build()
            if not (options["run"] or options["resume"]):
                return self._estimate()
            with self.vendors:
                self._run()
        except (runs.RunError, corpora.CorpusError, MeasureError, systems.SystemUnavailable,
                sheets.SheetError) as exc:
            raise CommandError(str(exc)) from None

    # ── what is run ──

    def _read_inputs(self):
        corpus = locked_corpus(self.lock, self.cache)
        side, ideas = self.options["side"], self.options["volunteer_ideas"]
        self.pool = [systems.Document(p.key, p.title, p.text, p.field) for p in corpus.projects]
        self.papers = [systems.Document(p.key, p.title, p.text, p.field) for p in corpus.papers]
        self.inputs = runs.main_inputs(self.lock, corpus, side, load_json(ideas) if ideas else (),
                                       self.options["inputs_each"])
        self.awards = runs.hidden_inputs(self.lock, corpus, side)
        volunteer = self.lock["inputs"][side]["volunteer"]
        self.waiting = []
        if len(volunteer["ideas"]) < volunteer["needed"]:
            self.waiting.append(f"{volunteer['needed'] - len(volunteer['ideas'])} volunteer ideas are missing")
        unchecked = sum(not row["checked_by"] for row in self.lock["inputs"][side]["hidden"])
        if unchecked:
            self.waiting.append(f"{unchecked} hidden needs were never checked by a person")

    def _queries(self, name):
        wanted = set(self.lock["benchmarks"][name][self.options["side"]])
        return [q for q in benchmarks.READERS[name](self.cache) if q.key in wanted]

    def _documents(self, name, queries):
        keys = {key for q in queries for key in (*q.right, *q.wrong)}
        return {key: systems.Document(key, title, text, "")
                for key, (title, text) in benchmarks.documents(name, self.cache, keys).items()}

    def _build(self):
        """The cells, with the systems connected only when something is really run."""
        o = self.options
        self.names = [n for n in o["systems"].split(",") if n]
        self.stages = [s for s in o["stages"].split(",") if s]
        for given, known in ((self.names, SYSTEMS), (self.stages, runs.STAGES)):
            if set(given) - set(known):
                raise CommandError(f"unknown: {', '.join(sorted(set(given) - set(known)))}")
        if not o["model"] or not o["marker_model"]:
            raise CommandError("name both models: --model and --marker-model")
        if "/" not in o["model"] or "/" not in o["marker_model"]:
            raise CommandError("models are named VENDOR/MODEL, so their vendors can be compared")
        if o["model"].split("/")[0] == o["marker_model"].split("/")[0]:
            raise CommandError("--marker-model must come from another vendor than --model")

        plan = systems.UniLinkPlan(o["model"], o["embed_model"], o["rerank_model"])
        live = bool(o["run"] or o["resume"])
        embedder, model, marker = self._providers() if live else (None, None, None)
        vectors = systems.Vectors(embedder)
        built = {
            SIMILARITY: systems.Similarity(vectors, o["embed_model"]),
            ONE_PROMPT: systems.OnePrompt(vectors, model, o["model"], o["embed_model"]),
        }
        if UNILINK in self.names:
            built[UNILINK] = self._unilink(plan) if live else _Planned(plan)
        chosen = [built[name] for name in SYSTEMS if name in self.names]
        ours = built.get(UNILINK)
        self.skipped = [s for s in self.stages if s in NEEDS_UNILINK and ours is None]
        on = [s for s in self.stages if s not in self.skipped]

        self.cells, self.steps, self.queries, self.questions = [], [], [], []
        if runs.MAIN in on:
            self.cells += runs.main_cells(chosen, self.inputs, self.pool, self.papers)
            # Every system shares one set of vectors. Only projects are read for what they offer.
            alike = built[SIMILARITY]
            self._prepare(alike.planned_once, alike.prepare, [*self.pool, *self.papers], vectors.batch)
            if ours:
                self._prepare(plan.planned_once, ours.prepare, self.pool, 1)
        if ours and {runs.MAIN, runs.HIDDEN} & set(on):
            self._prepare(plan.planned_papers, ours.prepare_papers, self.papers, 1)
        if runs.HIDDEN in on:
            self.cells += runs.hidden_cells(ours, plan.gap_calls, self.awards)
            if runs.MARKS in on:
                self.cells += runs.mark_cells(marker, o["marker_model"], self.awards)
        if runs.REPEAT in on and runs.MAIN in on:
            self.cells += runs.repeat_cells(ours, lambda item: plan.judge_calls(item) * systems.MAX_GAPS, self.inputs, self.pool)
        if runs.SEARCH in on:
            self.queries = self._queries("cpr")
            documents = self._documents("cpr", self.queries)
            self.cells += runs.search_cells(ours, lambda q: self._search_calls(q, documents), self.queries, documents)
        if runs.PAPERS in on:
            self.questions = self._queries("scholarcatalyst")
            found = list(self._documents("scholarcatalyst", self.questions).values())
            pair = [s for s in chosen if s.name in (SIMILARITY, UNILINK)]
            if pair:
                self._prepare(built[SIMILARITY].planned_once, built[SIMILARITY].prepare, found, vectors.batch)
            if ours:
                self._prepare(plan.planned_papers, ours.prepare_papers, found, 1)
            self.cells += runs.paper_cells(pair, lambda system, q: self._paper_calls(plan, system, q), self.questions, found)

    def _prepare(self, planned, work, documents, size):
        for start in range(0, len(documents), size):
            some = documents[start:start + size]
            self.steps.append(runs.Step(tuple(planned(some)), lambda some=some: work(some)))

    def _unilink(self, plan):
        from apps.ai.evaluation.unilink_live import UniLink

        o = self.options
        return UniLink(plan, self.papers, cache=self.cache, read_again=o["read_again"], made_by={
            "code": frozen_digest([UNILINK_CODE]), "providers": o["providers"], "model": o["model"], "embed": o["embed_model"]})

    def _same_models(self):
        """UniLink uses the deployment's own settings, so they must name the models this run says it measures."""
        o = self.options
        if not settings.AI_UNILINK_ENABLED:
            raise CommandError("UniLink is switched off here. Set AI_UNILINK_ENABLED=True for this run.")
        for task, profile in _unilink_profiles():
            if profile.models != (o["model"],):
                raise CommandError(f"--model says {o['model']}, but {task.settings_prefix}_MODEL and its fallbacks say "
                                   f"{', '.join(filter(None, profile.models)) or 'nothing'}")
        if settings.VOYAGE_RERANK_MODEL != o["rerank_model"]:
            raise CommandError(f"--rerank-model says {o['rerank_model']}, but this deployment uses {settings.VOYAGE_RERANK_MODEL}")

    @property
    def once(self):
        return [call for step in self.steps for call in step.planned]

    def _search_calls(self, query, documents):
        o = self.options
        given = systems.tokens(*(systems.text_of(documents[k]) for k in (*query.right, *query.wrong) if k in documents))
        return [systems.PlannedCall(systems.EMBED, o["embed_model"], given),
                systems.PlannedCall(systems.EMBED, o["embed_model"], systems.tokens(query.text)),
                systems.PlannedCall(systems.RERANK, o["rerank_model"], given // 3)]

    def _paper_calls(self, plan, system, query):
        calls = plan.paper_calls(systems.EvalInput(query.key, "", query.text, ""))
        return calls[:1] if system.name == SIMILARITY else calls

    def _providers(self):
        if self.options["providers"] == "fake":
            from apps.ai.evaluation.unilink_rehearsal import RehearsalModel
            from apps.ai.providers.fakes import DeterministicEmbeddingProvider

            embedder, model = DeterministicEmbeddingProvider(), RehearsalModel()
            self.vendors = _rehearsing(embedder, model)
            return embedder, model, model
        from apps.ai.composition import composition_root
        from apps.ai.inference import InferenceTask
        from apps.ai.management.commands.eval_answer_quality import admission_limits, admitted_model

        admission_limits()
        o, embedder = self.options, composition_root().embedder()
        if embedder.model_id != o["embed_model"]:
            raise CommandError(f"--embed-model says {o['embed_model']}, but this deployment embeds with {embedder.model_id}")
        if UNILINK in self.names:
            # The same account, limits and retries as UniLink's, so only the method differs.
            self._same_models()
            strong = composition_root().llm_for(InferenceTask.UNILINK_JUDGE)
        else:
            strong = admitted_model(model=o["model"], max_tokens=2000, lane=o["lane"])
        return (embedder, strong,
                admitted_model(model=o["marker_model"], max_tokens=200, lane=o["lane"]))

    # ── the estimate ──

    def _prices(self):
        out = {}
        for value in self.options["price"]:
            name, _, pair = value.rpartition("=")
            try:
                given, made = (float(part) for part in pair.split(","))
            except ValueError:
                raise CommandError(f"--price {value!r} is not MODEL=IN,OUT") from None
            out[name] = (given, made)
        return out

    def _estimate(self):
        found = runs.estimate(self.cells, self.once, self._prices())
        self.stdout.write(f"{'stage':10}{'model':36}{'calls':>7}{'in':>12}{'out':>10}{'US$':>9}")
        for row in found["rows"]:
            usd = "?" if row["usd"] is None else f"{row['usd']:.2f}"
            self.stdout.write(f"{row['stage']:10}{row['model']:36}{row['calls']:>7}{row['input_tokens']:>12,}"
                              f"{row['output_tokens']:>10,}{usd:>9}")
        total = f"no total: give --price for {', '.join(found['unpriced'])}" if found["usd"] is None \
            else f"about US${found['usd']:.2f}"
        self.stdout.write(f"{self.options['side']}: {len(self.cells)} cells, {found['calls']} calls, {total}")
        self._notes()
        self.stdout.write("Estimate only. Nothing was sent.")

    def _notes(self):
        if UNILINK in self.names:
            self.stdout.write("UniLink's calls are planned at their fullest: five needs and five offers searched, and every pair judged twice. A garbled reply asked again is not counted.")
        for note in self.waiting:
            self.stdout.write(self.style.WARNING(note))
        if self.skipped:
            self.stdout.write(self.style.WARNING(f"without UniLink there is no {', '.join(self.skipped)}"))

    # ── running ──

    def _pins(self):
        o = self.options
        ideas = o["volunteer_ideas"]
        return {"side": o["side"], "lock": self.lock["digest"], "code": frozen_digest(),
                "systems": self.names, "stages": self.stages, "inputs_each": o["inputs_each"],
                "providers": o["providers"],
                "models": {"strong": o["model"], "marker": o["marker_model"], "embed": o["embed_model"],
                           "rerank": o["rerank_model"], **self._settings()},
                "ideas": corpora.checksum("ideas", Path(ideas).read_text(encoding="utf-8")) if ideas else None}

    def _settings(self):
        """What else shapes a real UniLink's replies. Never a key."""
        if self.options["providers"] != "real" or UNILINK not in self.names:
            return {}
        return {"unilink": {task.value: [profile.vendor.value, list(profile.models), profile.max_output_tokens,
                                         list(profile.provider_only), [[m, list(p)] for m, p in profile.model_provider_pins]]
                            for task, profile in _unilink_profiles()}}

    def _run(self):
        o, pins = self.options, self._pins()
        if not o["call_cap"]:
            raise CommandError("a run needs --call-cap: the most vendor calls the approved estimate allows")
        path = Path(o["resume"] or o["out"] or "")
        if not (o["resume"] or o["out"]):
            raise CommandError("a run needs --out, a new file outside the repository")
        outside_repository(path)
        claim = self._test_checks(pins) if o["side"] == corpora.TEST else None
        real = o["providers"] == "real"
        if real:
            self._fits()
        if o["resume"]:
            run = runs.RunFile.resume(path, pins)
            meter = LedgerMeter(settings.AI_ADMISSION_CAMPAIGN, run.header["cursor"]) if real else runs.Meter()
        else:
            meter = LedgerMeter(settings.AI_ADMISSION_CAMPAIGN) if real else runs.Meter()
            run = runs.RunFile.start(
                path, pins, commit=git_commit(), run_id=uuid.uuid4().hex[:8], started=datetime.now(timezone.utc).isoformat(),
                cursor=getattr(meter, "cursor", 0), cells=[c.key for c in self.cells],
                inputs=[i.key for i in self.inputs] if runs.MAIN in self.stages else [],
                awards={a.key: a.country for a in self.awards} if any(c.stage == runs.MARKS for c in self.cells) else {},
                queries=[q.key for q in self.queries], questions=[q.key for q in self.questions], waiting=self.waiting)
        if claim:
            claim(run)
        self._notes()
        cells = [self._admitted(cell, run.header["run_id"]) for cell in self.cells] if real else self.cells
        if runs.unfinished(run):
            runs.prepare([self._admitted_step(s, run.header["run_id"]) for s in self.steps] if real else self.steps,
                         run, meter, call_cap=o["call_cap"])
        runs.collect(cells, run, meter, call_cap=o["call_cap"], say=self.stdout.write)
        left, done = runs.unfinished(run), run.results()
        self.stdout.write(f"{sum(c.key in done for c in self.cells)} of {len(self.cells)} cells done, {meter.calls()} calls, "
                          f"US${meter.usd():.2f} -> {path}")
        if runs.unread(run):
            self.stdout.write(self.style.WARNING(_unread(run)))
        if left:
            self.stdout.write(self.style.WARNING(f"{len(left)} cells failed once. Resume to try them again."))

    def _admitted(self, cell, run_id):
        """Each cell is one admitted run, so admission's own per-run ceiling holds for it.

        UniLink's whole run opens its own: one for reading and one for matching, as for a user.
        """
        from apps.ai.admission import scope

        def work(done):
            if cell.key.startswith(f"{runs.MAIN}|{UNILINK}|"):
                with scope.workload(self.options["lane"]):
                    return cell.work(done)
            with scope.workload(self.options["lane"]), scope.run(scope.new_run(f"eval-unilink:{run_id}:{cell.key}")):
                return cell.work(done)
        return replace(cell, work=work)

    def _admitted_step(self, step, run_id):
        from apps.ai.admission import scope

        def work():
            with scope.workload(self.options["lane"]), scope.run(scope.new_run(f"eval-unilink:{run_id}:{uuid.uuid4().hex}")):
                return step.work()
        return replace(step, work=work)

    def _fits(self):
        from apps.ai.management.commands.eval_answer_quality import admission_limits, campaign_remaining

        found = runs.estimate(self.cells, self.once, self._prices())
        if found["usd"] is None:
            raise CommandError(f"a paid run needs --price for {', '.join(found['unpriced'])}")
        left = campaign_remaining(admission_limits())() / 1e6
        if not self.options["resume"] and found["usd"] > left:
            raise CommandError(f"the estimate, US${found['usd']:.2f}, is more than the campaign has left, US${left:.2f}")

    # ── the one test run ──

    def _frozen_pins(self):
        pins = self._pins()
        return {"lock": pins["lock"], "code": pins["code"], "models": pins["models"]}

    def _record(self) -> Path:
        """Where the one test run is written down: beside the lock, whatever freeze it was made under."""
        lock = Path(self.options["lock"])
        return lock.with_name(lock.name.removesuffix(".json").removesuffix(".lock") + ".test-run.json")

    def _refuse_a_second(self, run_id=None):
        if self._record().exists():
            ran = load_json(self._record())["run_id"]
            if ran != run_id:
                raise CommandError(f"the test set already ran as {ran}. It runs once.")

    def _freeze(self):
        self._refuse_a_second()
        path = Path(self.options["freeze"])
        if path.exists():
            raise CommandError(f"{path} exists. A freeze is made once.")
        self._build()
        if self.options["side"] != corpora.TEST or self.waiting:
            raise CommandError("; ".join(self.waiting) or "freeze the test side: --side test")
        write_json(path, {**self._frozen_pins(), "commit": git_commit(),
                          "frozen": datetime.now(timezone.utc).isoformat()})
        self.stdout.write(f"froze the code, models and lock -> {path}")

    def _test_checks(self, pins):
        if self.waiting:
            raise CommandError("the test set isn't ready: " + "; ".join(self.waiting))
        if pins["providers"] != "real" or set(self.names) != set(SYSTEMS) or set(self.stages) != set(runs.STAGES):
            raise CommandError("the test set runs once, whole and for real: every system, every stage, no fakes")
        if not self.options["frozen"]:
            raise CommandError("the test set needs the --frozen file --freeze wrote")
        if not self.options["resume"]:
            self._refuse_a_second()
        freeze, now = load_json(self.options["frozen"]), self._frozen_pins()
        changed = [name for name in now if freeze.get(name) != now[name]]
        if changed:
            raise CommandError(f"changed since the freeze: {', '.join(changed)}")

        def claim(run):
            self._refuse_a_second(run.header["run_id"])
            write_json(self._record(), {"run_id": run.header["run_id"], "started": run.header["started"],
                                        "lock": pins["lock"], "code": pins["code"]})
        return claim

    # ── scoring ──

    def _score(self):
        run = runs.RunFile.read(Path(self.options["score"]))
        if run.header["pins"]["lock"] != self.lock["digest"]:
            raise CommandError("this run was made under another lock")
        picks = {q.key: q.right for q in benchmarks.scholarcatalyst(self.cache)} if run.header["questions"] else {}
        people, notes = {}, ["Nobody has checked the model's hidden-need marks."] if run.header["awards"] else []
        if self.options["sheet"]:
            sheet, key, ratings = read_folder(self.options["sheet"], self.options["ratings"])
            people = sheets.results(key, sheet, ratings, run)
        if self.options["marks_sheet"]:
            _, key, ratings = read_folder(self.options["marks_sheet"], self.options["marks_ratings"])
            people["marks"], note = sheets.marks_by_hand(key, ratings, run)
            notes = [note]
        if runs.unread(run):
            notes.append(_unread(run))
        if run.header["pins"]["code"] != frozen_digest():
            notes.append("The scoring code or a system changed after this run was made.")
        scored, text = runs.report(run, picks, people)
        text += "".join(f"\n{note}\n" for note in notes)
        if self.options["report"]:
            path = Path(self.options["report"])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            write_json(path.with_suffix(".json"), scored)
        self.stdout.write(text)


def _unilink_profiles():
    from apps.ai.inference import InferenceTask, profile_for

    return [(task, profile_for(task))
            for task in (InferenceTask.UNILINK_READ, InferenceTask.UNILINK_GAPS, InferenceTask.UNILINK_JUDGE)]


@contextmanager
def _rehearsing(embedder, model):
    """UniLink switched on with stand-ins for every vendor, for this block only."""
    from apps.ai.composition import CompositionRoot, use_composition_root
    from apps.ai.providers.fakes import ScriptedReranker

    root = CompositionRoot(embedder=embedder, reranker=ScriptedReranker(), llm=model)
    with override_settings(AI_UNILINK_ENABLED=True), use_composition_root(root):
        yield


def _unread(run) -> str:
    return f"UniLink couldn't read {len(runs.unread(run))} projects, so it could never suggest them."


class _Planned:
    """UniLink for the estimate: its planned calls and nothing that runs."""

    name = UNILINK

    def __init__(self, plan):
        self.planned, self.planned_once = plan.planned, plan.planned_once

    def prepare(self, documents):
        raise NotImplementedError("an estimate runs nothing")

    prepare_papers = prepare
