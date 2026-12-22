"""Compare two retrieval runs question by question (IR-1425, ADR-079 §10, §13).

    python manage.py eval_compare --baseline A.json --candidate B.json
    python manage.py eval_compare --baseline R.json --baseline-run no-reranking \\
        --candidate R.json --candidate-run with-reranking

Reads files written by eval_retrieval with ranks (schema retrieval-run-2) and
writes ``<stamp>-compare-<a>-vs-<b>.json`` and ``.md``. Calls no vendor and
reads no database. The randomization test needs ranx, from
``requirements/evaluation.txt``.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.ai.evaluation import comparison, trec
from apps.ai.evaluation.runfile import git_commit, load_json
from apps.ai.management.commands.eval_retrieval import Command as RetrievalCommand

DEFAULT_OUT = Path(settings.BASE_DIR).parent / "docs" / "evaluation" / "runs"


def _safe(text: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in text).strip("-")


class Command(BaseCommand):
    help = "Paired test, bootstrap CI and changed questions between two retrieval runs."

    def add_arguments(self, parser):
        parser.add_argument("--baseline", required=True, help="Baseline run file.")
        parser.add_argument("--baseline-run", help="Run label, when the file holds several.")
        parser.add_argument("--candidate", required=True, help="Candidate run file.")
        parser.add_argument("--candidate-run", help="Run label, when the file holds several.")
        parser.add_argument("--measures", nargs="+",
                            help="Default: recall@k, final_set_recall, hit@k, mrr@k, ndcg@k.")
        parser.add_argument("--permutations", type=int, default=10000)
        parser.add_argument("--resamples", type=int, default=10000)
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--export-trec", action="store_true",
                            help="Also write each run as TREC qrels and run files.")
        parser.add_argument("--out", default=str(DEFAULT_OUT),
                            help=f"Output directory (default: {DEFAULT_OUT}).")

    def handle(self, *args, **options):
        RetrievalCommand._widen_stream_encoding(self)  # a cp1252 console cannot print the table
        try:
            a = comparison.select(load_json(options["baseline"]),
                                  options["baseline_run"], options["baseline"])
            b = comparison.select(load_json(options["candidate"]),
                                  options["candidate_run"], options["candidate"])
            same_file = Path(options["baseline"]).resolve() == Path(options["candidate"]).resolve()
            if same_file and a["config"]["label"] == b["config"]["label"]:
                raise comparison.ComparisonError("baseline and candidate are the same run")
            result = comparison.compare_runs(
                a, b, options["measures"], permutations=options["permutations"],
                resamples=options["resamples"], seed=options["seed"],
            )
        except comparison.ComparisonError as exc:
            raise CommandError(str(exc)) from None

        label_a, label_b = a["config"]["label"], b["config"]["label"]
        result = {
            "commit": git_commit(),
            "baseline": {"file": options["baseline"], "run": label_a},
            "candidate": {"file": options["candidate"], "run": label_b},
            **result,
        }
        out = Path(options["out"])
        out.mkdir(parents=True, exist_ok=True)
        stamp = timezone.now().strftime("%Y%m%d-%H%M%S")
        stem = out / f"{stamp}-compare-{_safe(label_a)}-vs-{_safe(label_b)}"
        json_path = stem.with_suffix(".json")
        json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        markdown = comparison.render(result)
        stem.with_suffix(".md").write_text(markdown, encoding="utf-8")
        if options["export_trec"]:
            trec.write(a, stem.with_name(f"{stamp}-baseline-{_safe(label_a)}"))
            trec.write(b, stem.with_name(f"{stamp}-candidate-{_safe(label_b)}"))
        self.stdout.write(markdown)
        self.stdout.write(self.style.SUCCESS(f"Comparison written to {json_path}"))
