"""Measure retrieval against a labelled question set (IR-133 / IR-394).

    python manage.py eval_retrieval --questions docs/evaluation/proxy_starter.json --dry-run
    python manage.py eval_retrieval --questions ... --user staff@cit.edu
    python manage.py eval_retrieval --questions ... --user staff@cit.edu --reranking on
    python manage.py eval_retrieval --questions ... --user staff@cit.edu --technique fusion=on
    python manage.py eval_retrieval --list-techniques
    python manage.py eval_retrieval --questions ... --user staff@cit.edu --variant trail_off=::trail=off

`--variant NAME=<extractor>:<strategy>:<options>` builds a trial chunk set per
record from the stored extraction, embeds only text with no vector yet, and
measures retrieval against it. Readers never see a trial set (IR-1051);
`cleanup_trial_chunk_sets` removes them.

ADR-033 §5's six techniques each ship off and are switched on only on a run of
this harness, so every run records all six at the values it used --
`--technique NAME=on|off|<number>` moves one. A technique whose setting does
not exist yet is refused rather than recorded as measured.

**A manual command, never CI** (ADR-023 §Amendment). A real run embeds every
question and reranks every candidate set, so putting it on a push would make
the evaluation budget a function of commit frequency.

`--dry-run` costs nothing and calls no vendor: it checks that every label
resolves against this database. Run it after every few questions while
labelling; a label that does not resolve scores zero for a reason that has
nothing to do with retrieval.

Results are written to `docs/evaluation/runs/` so a number quoted in the thesis
can be traced back to the configuration that produced it.
"""

import hashlib
import json
import os
import subprocess
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.ai.backfill import cost_per_million, default_ceiling
from apps.ai.composition import composition_root
from apps.ai.trials import (
    VariantError,
    build_trial,
    chunking_provenance,
    parse_variant,
    plan_trial,
    trial_variants,
)
from apps.ai.evaluation import (
    RUN_SCHEMA,
    QuestionSetError,
    RunConfig,
    TechniqueError,
    check_question_set,
    compare,
    load_question_set,
    parse_override,
    render_checks,
    render_registry,
    resolve_techniques,
    run,
)

DEFAULT_OUT = Path("docs") / "evaluation" / "runs"


def _git_commit() -> str:
    """The commit this run's code came from, for the results file (IR-394).

    ``IRIS_GIT_COMMIT`` wins when set: the command normally runs in a
    container that has no git, so the caller passes it from the host with
    ``-e IRIS_GIT_COMMIT=$(git describe --always --dirty)``. Otherwise git is
    asked, with ``--dirty`` so a run from a modified tree does not read as the
    commit it started from. "unknown" is the answer when nothing can say.
    """
    given = os.environ.get("IRIS_GIT_COMMIT", "").strip()
    if given:
        return given
    try:
        return subprocess.run(
            ["git", "describe", "--always", "--dirty"],
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _question_set_digest(path) -> str:
    """The set by content, not only by path (IR-394).

    A path reproduces the wrong run once the file behind it is re-labelled,
    and re-labelling is normal while a question set is human work in
    progress.
    """
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return "unknown"


class Command(BaseCommand):
    help = "Report recall@k and final-set recall for a labelled question set."

    def add_arguments(self, parser):
        parser.add_argument(
            "--questions",
            help="Path to the labelled question set (JSON).",
        )
        parser.add_argument(
            "--user",
            help="Email of the user to retrieve as. Retrieval is filtered by "
            "visible_to(user), so this is part of what is measured. Required "
            "unless --dry-run.",
        )
        parser.add_argument(
            "--reranking",
            choices=["both", "on", "off"],
            default="both",
            help="Which configurations to run (default: both, which is the "
            "comparison IR-133 asks for).",
        )
        parser.add_argument(
            "-k",
            "--limit",
            type=int,
            default=10,
            dest="retrieval_limit",
            help="The k in recall@k (default: 10, per ADR-023).",
        )
        parser.add_argument(
            "--max-sources",
            type=int,
            default=8,
            help="How many passages the model would be given (default: 8, the "
            "answer service's own default).",
        )
        parser.add_argument(
            "--technique",
            action="append",
            default=[],
            dest="techniques",
            metavar="NAME=VALUE",
            help="Move one ADR-033 §5 switch for this run, e.g. "
            "fusion=on or per_paper_cap=3. Repeatable, but one change at a "
            "time against a fixed baseline is the rule (ADR-023 §Amendment). "
            "--list-techniques prints the names.",
        )
        parser.add_argument(
            "--list-techniques",
            action="store_true",
            help="Print ADR-033 §5's switches, what each does, and whether it "
            "is built in this deployment yet. Reads nothing and costs nothing.",
        )
        parser.add_argument(
            "--variant",
            metavar="NAME=EXTRACTOR:STRATEGY:OPTIONS",
            help="Measure a trial chunk set instead of the active one, e.g. "
            "trail_off=::trail=off or t400=:structural:target_tokens=400. Blank "
            "extractor or strategy means what production uses. --dry-run prints "
            "its chunks, new tokens and cost and stops.",
        )
        parser.add_argument(
            "--token-ceiling",
            type=int,
            default=None,
            help="Refuse a --variant whose new embedding tokens exceed this "
            "(default: AI_EMBEDDING_TOKEN_CEILING; 0 disables).",
        )
        parser.add_argument(
            "--drop-incomplete",
            action="store_true",
            help="Skip questions still holding a TODO instead of refusing the "
            "set, so a partly-labelled set can be measured. The skipped "
            "questions are named in the report and the results file.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Check the labels against this database and stop. No vendor "
            "call, no cost.",
        )
        parser.add_argument(
            "--out",
            default=str(DEFAULT_OUT),
            help=f"Directory for the results file (default: {DEFAULT_OUT}).",
        )
        parser.add_argument(
            "--no-write",
            action="store_true",
            help="Print the report without writing a results file.",
        )

    # -- the command --------------------------------------------------------

    def handle(self, *args, **options):
        self._widen_stream_encoding()
        if options["list_techniques"]:
            self.stdout.write(render_registry())
            return
        if not options["questions"]:
            raise CommandError("--questions is required")

        techniques = self._techniques(options["techniques"])
        variant = self._variant(options.get("variant"))
        try:
            question_set = load_question_set(
                options["questions"], drop_incomplete=options["drop_incomplete"]
            )
        except QuestionSetError as exc:
            raise CommandError(str(exc))

        self.stdout.write(
            f"{question_set.name}: {len(question_set)} questions, "
            f"{question_set.label_count} labels, tier {question_set.tier}"
        )
        if question_set.skipped:
            self.stdout.write(
                self.style.WARNING(
                    f"{len(question_set.skipped)} unlabelled question(s) skipped: "
                    f"{', '.join(question_set.skipped)}"
                )
            )

        unanswerable = len(question_set.unanswerable)
        if unanswerable:
            self.stdout.write(
                f"{unanswerable} unanswerable question(s) carry no expected "
                f"passage by design: correct refusal scores them, recall does "
                f"not (IR-454)."
            )

        plan = self._plan(variant, options) if variant is not None else None

        if options["dry_run"]:
            checks = check_question_set(question_set)
            self.stdout.write("")
            self.stdout.write(render_checks(checks))
            if any(not c.ok for c in checks):
                raise CommandError("some labels do not resolve")
            self.stdout.write(self.style.SUCCESS("Every label resolves. "))
            return

        user = self._user(options.get("user"))

        configs = self._configs(options, techniques)
        root = composition_root()
        trial = None
        if plan is not None:
            trial = self._build(plan, root)
            root = root.for_trial(variant.name)
        self._warn_about_trial_sets()
        provenance = {
            "git_commit": _git_commit(),
            "question_set_path": question_set.source,
            "question_set_sha256": _question_set_digest(question_set.source),
            "retrieved_as": user.email,
            "chunking": chunking_provenance(variant),
            **({"trial": trial} if trial is not None else {}),
        }

        reports = []
        for config in configs:
            self.stdout.write("")
            self.stdout.write(f"Running {config.label} ...")
            report = run(
                root, question_set, config, user=user, provenance=provenance
            )
            self.stdout.write("")
            self.stdout.write(report.render())
            reports.append(report)

        # Written before the comparison is printed, not after. A paid run's
        # evidence must not depend on the console being able to render it: on
        # Windows the default `cp1252` stdout raised `UnicodeEncodeError` on
        # the comparison table's delta sign and took the results file down with
        # it, after every credit had already been spent. `_writing_to_stdout`
        # fixes the rendering; this ordering makes the file independent of it.
        path = None
        if not options["no_write"]:
            path = self._write(reports, question_set, Path(options["out"]))

        if len(reports) > 1:
            self.stdout.write("")
            self.stdout.write(compare(reports))

        self._warn_about_empty_final_sets(reports)

        if path is not None:
            self.stdout.write("")
            self.stdout.write(self.style.SUCCESS(f"Results written to {path}"))

    # -- pieces -------------------------------------------------------------

    def _widen_stream_encoding(self):
        """Let the report print where the console's encoding cannot hold it.

        The comparison table spells its delta with a real sign and a Windows
        console defaults to `cp1252`, so a paid run printed both configurations
        and then died. Widened here rather than narrowing the report to ASCII
        for the narrowest console. `errors="replace"` keeps a run alive; a
        stream with no `reconfigure` (a captured `StringIO`) is left alone.
        """
        for stream in (self.stdout, self.stderr):
            underlying = getattr(stream, "_out", None)
            reconfigure = getattr(underlying, "reconfigure", None)
            if reconfigure is None:
                continue
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                # A stream that will not be reconfigured is not a reason to
                # refuse a run; the file is written either way.
                pass

    def _user(self, email):
        if not email:
            raise CommandError(
                "--user is required: retrieval filters by visible_to(user), so "
                "a run is a measurement of what one user can retrieve. "
                "`manage.py seed_demo` creates <role>@cit.edu logins."
            )
        user = get_user_model().objects.filter(email__iexact=email).first()
        if user is None:
            raise CommandError(f"no user with email {email}")
        return user

    def _techniques(self, asked):
        """ADR-033 §5's switches at the values this run will use.

        Resolved before anything is loaded, so a run asking for a technique
        that is not built yet stops before it spends a credit.
        """
        try:
            resolved = resolve_techniques(parse_override(text) for text in asked)
        except TechniqueError as exc:
            raise CommandError(str(exc))
        moved = resolved.moved
        if len(moved) > 1:
            self.stdout.write(
                self.style.WARNING(
                    f"{len(moved)} techniques moved in one run ({', '.join(moved)}). "
                    f"ADR-023 §Amendment asks for one change at a time against a "
                    f"fixed baseline: a delta this run shows cannot be "
                    f"attributed to either of them."
                )
            )
        return resolved

    def _variant(self, text):
        if not text:
            return None
        try:
            return parse_variant(text)
        except VariantError as exc:
            raise CommandError(str(exc))

    def _plan(self, variant, options):
        """Chunk the corpus under ``variant`` in memory and print what it owes."""
        from apps.ai.models import get_active_embedding_space

        try:
            plan = plan_trial(variant, space_id=get_active_embedding_space().pk)
        except VariantError as exc:
            raise CommandError(str(exc))
        self.stdout.write("")
        self.stdout.write(f"Trial variant {variant.name} ({variant.spec})")
        self.stdout.write(
            f"  records built        {len(plan.built)}\n"
            f"  records skipped      {len(plan.skipped)}\n"
            f"  chunks               {plan.chunk_count:,}\n"
            f"  chunks to embed      {plan.new_chunks:,}\n"
            f"  new tokens (approx)  {plan.new_tokens:,}\n"
            f"  approximate cost     ~{plan.estimated_cost(cost_per_million()):,.4f}"
        )
        for skipped in plan.skipped:
            self.stdout.write(
                self.style.WARNING(f"  skipped record {skipped.record_id}: {skipped.skipped}")
            )
        ceiling = (
            options["token_ceiling"] if options.get("token_ceiling") is not None
            else default_ceiling()
        )
        if plan.exceeds(ceiling):
            raise CommandError(
                f"Variant {variant.name} would embed ~{plan.new_tokens:,} new tokens, "
                f"over the ceiling of {ceiling:,}. Nothing has been written or sent. "
                f"Raise it deliberately with --token-ceiling."
            )
        return plan

    def _build(self, plan, root):
        outcome = build_trial(plan, provider=root.embedder())
        self.stdout.write(
            f"Trial sets: {outcome.written} written, {outcome.reused_sets} reused; "
            f"{outcome.carried} vectors carried over, {outcome.embedded} embedded."
        )
        for record_id, reason in outcome.refused.items():
            self.stdout.write(
                self.style.WARNING(f"  record {record_id} not embedded: {reason}")
            )
        # Papers missing from the trial corpus, so a score is read against it.
        return {
            "skipped": {str(r.record_id): r.skipped for r in plan.skipped},
            "not_embedded": {str(k): v for k, v in outcome.refused.items()},
        }

    def _warn_about_trial_sets(self):
        stored = trial_variants()
        if stored:
            self.stdout.write(
                self.style.WARNING(
                    f"Trial chunk sets are stored ({', '.join(stored)}). Their vectors "
                    f"share the HNSW index with the live ones, so compare a variant "
                    f"against a baseline run with the same trial sets present, and "
                    f"remove them with cleanup_trial_chunk_sets when done."
                )
            )

    def _configs(self, options, techniques):
        choice = options["reranking"]
        wanted = {"both": (False, True), "off": (False,), "on": (True,)}[choice]
        return [
            RunConfig(
                reranking=reranking,
                retrieval_limit=options["retrieval_limit"],
                max_sources=options["max_sources"],
                baseline="no-reranking" if reranking and len(wanted) > 1 else None,
                techniques=techniques,
            )
            for reranking in wanted
        ]

    def _warn_about_empty_final_sets(self, reports):
        for report in reports:
            retrieved = sum(o.retrieved_count for o in report.outcomes)
            final = sum(o.final_count for o in report.outcomes)
            if retrieved and not final:
                self.stdout.write("")
                self.stdout.write(
                    self.style.WARNING(
                        f"{report.config.label}: retrieval returned passages but "
                        f"the model would receive none. That is the disclosure "
                        f"gate refusing every record, usually because they carry "
                        f"no embargo answer (ADR-052). On a development "
                        f"database, mark test papers with "
                        f"manage.py mark_corpus_cleared."
                    )
                )

    def _write(self, reports, question_set, out_dir: Path) -> Path:
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = timezone.now().strftime("%Y%m%d-%H%M%S")
        safe = "".join(
            c if c.isalnum() or c in "-_" else "-" for c in question_set.name
        ).strip("-")
        path = out_dir / f"{stamp}-{safe or 'run'}.json"
        path.write_text(
            json.dumps(
                {
                    "schema": RUN_SCHEMA,
                    "runs": [report.as_dict() for report in reports],
                    "baseline": reports[0].config.label,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return path
