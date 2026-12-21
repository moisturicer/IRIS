"""Measure the AI runtime's search against a labelled question set (IR-1433, ADR-079 §12).

    python manage.py eval_runtime_retrieval --questions docs/evaluation/proxy_starter.json --dry-run
    python manage.py eval_runtime_retrieval --questions ... --user staff@cit.edu
    python manage.py eval_runtime_retrieval --questions ... --user staff@cit.edu --approved-by "A. Name"

Each question runs as one AI-runtime run on the worker's own path, searching
with `hybrid_search` as the named reader. The runtime's RUNS_* settings must be
set, and the `ai` package importable (run from a checkout that holds ai/).

`--dry-run` resolves labels and prints the query-embedding cost; it builds no
runtime and calls no vendor. A run with a paid provider configured (Voyage
embedding or reranking) needs `--approved-by`, recorded in the run file.
Manual only, never CI. Results go to `docs/evaluation/runs/`.
"""

from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.ai.backfill import cost_per_million
from apps.ai.evaluation import (
    QuestionSetError,
    check_question_set,
    load_question_set,
    render_checks,
)
from apps.ai.evaluation import runtime_retrieval as harness
from apps.ai.evaluation.runfile import file_digest, git_commit

DEFAULT_OUT = Path("docs") / "evaluation" / "runs"


class Command(BaseCommand):
    help = "Report recall@k and final-set recall for the AI runtime's search."

    def add_arguments(self, parser):
        parser.add_argument("--questions", required=True, help="Path to the labelled question set (JSON).")
        parser.add_argument("--user", help="Email of the reader to search as. Required unless --dry-run.")
        parser.add_argument("--approved-by", help="Who approved a paid run; required when one is configured.")
        parser.add_argument("--drop-incomplete", action="store_true",
                            help="Skip questions still holding a TODO, naming them.")
        parser.add_argument("--dry-run", action="store_true",
                            help="Resolve labels and print the embedding cost, then stop.")
        parser.add_argument("--out", default=str(DEFAULT_OUT), help=f"Results directory (default: {DEFAULT_OUT}).")
        parser.add_argument("--no-write", action="store_true", help="Print the report without a results file.")

    def handle(self, *args, **options):
        try:
            question_set = load_question_set(options["questions"], drop_incomplete=options["drop_incomplete"])
            harness.refuse_regions(question_set)
        except (QuestionSetError, harness.HarnessError) as exc:
            raise CommandError(str(exc))
        self.stdout.write(f"{question_set.name}: {len(question_set)} questions, "
                          f"{question_set.label_count} labels, tier {question_set.tier}")
        if question_set.skipped:
            self.stdout.write(self.style.WARNING(f"skipped: {', '.join(question_set.skipped)}"))

        if options["dry_run"]:
            self._dry_run(question_set)
            return

        user = self._user(options.get("user"))
        try:
            service = harness.runtime_service(harness.SearchProbe())
        except harness.HarnessError as exc:
            raise CommandError(str(exc))
        paid = service.embedding_provider is not None or service.reranker is not None
        if paid and not options.get("approved_by"):
            raise CommandError("a paid provider is configured: pass --approved-by NAME once the owner "
                               "has approved this run's spend (--dry-run prints it)")
        provenance = {
            "git_commit": git_commit(),
            "question_set_path": question_set.source,
            "question_set_sha256": file_digest(question_set.source),
            "approved_by": options.get("approved_by"),
        }
        try:
            report = harness.measure(service, question_set, user=user, provenance=provenance)
        except harness.HarnessError as exc:
            raise CommandError(str(exc))
        self.stdout.write("")
        self.stdout.write(report.render())
        if not options["no_write"]:
            path = harness.write_run_file([report], options["out"], question_set.name)
            self.stdout.write(self.style.SUCCESS(f"Results written to {path}"))

    def _dry_run(self, question_set):
        from apps.ai.chunking.tokens import count_tokens

        checks = check_question_set(question_set)
        self.stdout.write("")
        self.stdout.write(render_checks(checks))
        if any(not c.ok for c in checks):
            raise CommandError("some labels do not resolve")
        self.stdout.write(self.style.SUCCESS("Every label resolves."))
        questions = (*question_set.scored, *question_set.unanswerable)
        tokens = sum(count_tokens(q.question) for q in questions)
        self.stdout.write(
            f"  query embeddings  {len(questions)}\n"
            f"  query tokens      {tokens:,}\n"
            f"  approximate cost  ~{tokens / 1_000_000 * cost_per_million():,.4f}\n"
            "  Reranking, when RUNS_RERANK_MODEL is set, is charged on top.")
        if not cost_per_million():
            self.stdout.write(self.style.WARNING(
                "  AI_EMBEDDING_COST_PER_MILLION_TOKENS is unset, so the cost reads zero."))

    def _user(self, email):
        if not email:
            raise CommandError("--user is required: the runtime searches under that reader's grant")
        user = get_user_model().objects.filter(email__iexact=email).first()
        if user is None:
            raise CommandError(f"no user with email {email}")
        return user
