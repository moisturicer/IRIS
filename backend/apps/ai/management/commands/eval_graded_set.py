"""The ADR-079 §9 graded question set (IR-1430): validate, check labels, apply, lock.

    python manage.py eval_graded_set --set S.json --validate [--offline]
    python manage.py eval_graded_set --set S.json --check-labels --reader EMAIL \\
        --checker vendor/a --checker other/b --answer-model third/c --prices P.json
    python manage.py eval_graded_set --set S.json --check-labels ... --approve ID
    python manage.py eval_graded_set --set S.json --apply-check RECORD.json
    python manage.py eval_graded_set --set S.json --write-lock L.json --label-check RECORD.json
    python manage.py eval_graded_set --set S.json --lock L.json

Without ``--approve`` a label check is a free dry run. The paid run needs the
estimate id and ``EVAL_LABEL_CHECK_API_KEY`` (ADR-079 §5).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation import label_check as lc
from apps.ai.evaluation.labels import Label, normalize
from apps.ai.evaluation.runfile import load_json


def write_json(path, value) -> None:
    Path(path).write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n",
                          encoding="utf-8")


def resolve_labels(data) -> list[str]:
    """Labels that do not resolve against this database's active chunk sets."""
    from apps.ai.evaluation.validation import check_label

    problems = []
    for q in data.get("questions") or ():
        for p in q.get("passages") or ():
            check = check_label(q["id"], Label(record=p["record"], quote=p["quote"],
                                               page=p["page"]))
            if not check.ok:
                problems.append(f"{q['id']}: {check.problem} ({p['quote'][:50]!r})")
    return problems


def passage_lookup(reader):
    """The chunk text holding a quote, from Records ``reader`` can read only."""
    from apps.ai.grants.reads import research_records
    from apps.ai.models.chunk import DocumentChunk

    def text(record, page, quote):
        found = research_records(reader).filter(title__iexact=" ".join(record.split()))
        rows = list(DocumentChunk.objects.filter(
            record__in=found, chunk_set__is_active=True, deleted_at__isnull=True,
        ).order_by("sequence").values_list("content", "source_page"))
        hits = [(content, p) for content, p in rows if normalize(quote) in normalize(content or "")]
        on_page = [content for content, p in hits if p == page]
        return (on_page or [content for content, _ in hits] or [None])[0]

    return text


def find_reader(email):
    return get_user_model().objects.filter(email__iexact=email, is_active=True).first()


def build_checker(model, *, max_output_tokens):
    """An LLM on the label check's own key, outside provider admission (ADR-079 §5)."""
    from apps.ai.providers.dialects import OPENROUTER
    from apps.ai.providers.openai_compatible import OpenAICompatibleAdapter

    key = os.environ.get(lc.KEY_ENV, "").strip()
    if not key:
        raise CommandError(f"{lc.KEY_ENV} must hold the label check's own capped vendor key")
    return OpenAICompatibleAdapter(
        base_url=os.environ.get(lc.BASE_URL_ENV, "").strip() or lc.DEFAULT_BASE_URL,
        api_key=key, model=model, dialect=OPENROUTER, temperature=0,
        max_tokens=max_output_tokens, timeout_seconds=120, bounded_attempts=True)


class Command(BaseCommand):
    help = "Validate, label-check, apply and lock the ADR-079 graded question set (IR-1430)."

    def add_arguments(self, parser):
        parser.add_argument("--set", required=True)
        parser.add_argument("--validate", action="store_true")
        parser.add_argument("--offline", action="store_true",
                            help="skip resolving labels against the database")
        parser.add_argument("--check-labels", action="store_true")
        parser.add_argument("--reader", help="the account whose readable papers are sent")
        parser.add_argument("--checker", action="append", default=[])
        parser.add_argument("--answer-model")
        parser.add_argument("--prices", help='JSON: {"model": {"input": USD/Mtok, "output": ...}}')
        parser.add_argument("--max-output-tokens", type=int, default=lc.DEFAULT_MAX_OUTPUT_TOKENS)
        parser.add_argument("--resume", metavar="RECORD")
        parser.add_argument("--carry-over", metavar="RECORD",
                            help="reuse its grades for questions unchanged since --carry-set")
        parser.add_argument("--carry-set", metavar="SET", help="the set that RECORD checked")
        parser.add_argument("--approve", metavar="ESTIMATE_ID")
        parser.add_argument("--record", metavar="PATH")
        parser.add_argument("--apply-check", metavar="RECORD")
        parser.add_argument("--drop-unchecked", action="store_true",
                            help="with --apply-check: drop labels a checker never graded")
        parser.add_argument("--write-lock", metavar="PATH")
        parser.add_argument("--label-check", metavar="RECORD")
        parser.add_argument("--lock", metavar="PATH")

    def handle(self, *args, **options):
        path = Path(options["set"])
        data = load_json(path)
        if options["validate"]:
            self._validate(data, offline=options["offline"])
        if options["check_labels"]:
            self._check_labels(data, path, options)
        if options["apply_check"]:
            self._apply(data, path, load_json(options["apply_check"]),
                        drop_unchecked=options["drop_unchecked"])
        if options["write_lock"]:
            self._write_lock(data, options)
        if options["lock"]:
            problems = gs.check_lock(data, load_json(options["lock"]))
            if problems:
                raise CommandError(f"the set no longer matches its lock: {', '.join(problems)}")
            self.stdout.write("the set matches its lock")

    # -- validate -----------------------------------------------------------------

    def _validate(self, data, *, offline):
        report = gs.validate_set(data)
        errors = list(report["errors"])
        if not offline:
            errors += resolve_labels(data)
        self.stdout.write(f"{report['set_id']} v{report['version']} ({report['label_status']}): "
                          f"{report['questions']} questions, {report['labelled']} with passages")
        self.stdout.write(f"grades: {report['grades']}")
        self.stdout.write(f"{'kind':<26}{'dev':>5}{'held':>6}{'unshared':>10}")
        for kind, row in report["counts"].items():
            unshared = report["unshared"].get(kind)
            share = f"{unshared['unshared']}/{unshared['of']}" if unshared else "-"
            self.stdout.write(f"{kind:<26}{row['development']:>5}{row['held_out']:>6}"
                              f"{share:>10}")
        for split, digest in report["digests"].items():
            self.stdout.write(f"{split} sha256 {digest}")
        if data.get("label_status") == "ai_checked":
            self.stdout.write(f"labels {gs.AI_CHECKED_NOTE}")
        if errors:
            raise CommandError(f"{len(errors)} problems:\n  " + "\n  ".join(errors))
        self.stdout.write("valid" + (" (labels not resolved: --offline)" if offline else
                                     "; every label resolves against this database"))

    # -- label check ----------------------------------------------------------------

    def _check_labels(self, data, path, options):
        checkers, answer_model = options["checker"], options["answer_model"]
        if not answer_model or not options["prices"] or not options["reader"]:
            raise CommandError("--check-labels needs --reader, --answer-model and --prices")
        problems = lc.family_problems(checkers, answer_model)
        if data.get("tier") != "proxy":
            problems.append("only a proxy-tier set is sent to a vendor (ADR-079)")
        if problems:
            raise CommandError("; ".join(problems))
        reader = find_reader(options["reader"])
        if reader is None:
            raise CommandError(f"no active account {options['reader']}")
        done = load_json(options["resume"]) if options["resume"] else None
        if done:
            done.pop("agreement", None)
        if done and done.get("set_sha256") != gs.set_digest(data):
            raise CommandError("the record to resume is for another version of the set")
        carried = {}
        if options["carry_over"]:
            if done or not options["carry_set"]:
                raise CommandError("--carry-over needs --carry-set and cannot join --resume")
            old_set, old_record = load_json(options["carry_set"]), load_json(options["carry_over"])
            old_record.pop("agreement", None)
            if old_record.get("set_sha256") != gs.set_digest(old_set):
                raise CommandError("the --carry-over record is not for --carry-set")
        try:
            items = lc.plan(data, passage_lookup(reader))
            if options["carry_over"]:
                carried = lc.carry_over(lc.plan(old_set, passage_lookup(reader)), old_record,
                                        items)
                done = {"results": carried}
            est = lc.estimate(items, checkers=checkers, prices=load_json(options["prices"]),
                              max_output_tokens=options["max_output_tokens"],
                              set_sha256=gs.set_digest(data), answer_model=answer_model,
                              done=done)
        except lc.LabelCheckError as exc:
            raise CommandError(str(exc)) from None
        self.stdout.write(f"label check: {est['questions']} questions, {est['labels']} labels, "
                          f"{est['calls']} calls, output capped at {est['max_output_tokens']} "
                          f"tokens")
        for model, row in est["by_checker"].items():
            self.stdout.write(f"  {model}: {row['calls']} calls, worst case "
                              f"${row['worst_case_usd']:.2f}")
        self.stdout.write(f"worst case ${est['worst_case_usd']:.2f}; estimate id "
                          f"{est['estimate_id']}")
        if not options["approve"]:
            self.stdout.write("dry run: nothing was sent. The paid run needs the owner's "
                              "approval of this estimate: --approve " + est["estimate_id"])
            return
        if options["approve"] != est["estimate_id"]:
            raise CommandError(f"--approve {options['approve']} does not match this estimate "
                               f"({est['estimate_id']}); a changed run needs a new approval")
        llms = {m: build_checker(m, max_output_tokens=options["max_output_tokens"])
                for m in checkers}
        todo = lc.pairs(items, checkers, done=done)
        run = lc.run_check(todo, llms, max_calls=est["calls"])
        if carried:
            run = lc.merge({"calls": 0, "results": carried}, run)
        record = (lc.merge(done, run, estimate_id=est["estimate_id"]) if done and not carried else
                  lc.make_record(data, items, run, checkers=checkers,
                                 answer_model=answer_model, estimate_id=est["estimate_id"]))
        if carried:
            record["carried_from"] = {"record_sha256": lc.record_digest(old_record),
                                      "set_sha256": old_record["set_sha256"],
                                      "questions": sorted(carried)}
        out = Path(options["record"] or path.with_name(f"{data['set_id']}.label-check.json"))
        record["agreement"] = lc.agreement(record)
        write_json(out, record)
        summary = record["agreement"]
        self.stdout.write(f"{run['calls']} calls sent; {summary['kept']} of {summary['labels']} "
                          f"labels kept, {len(summary['disagreements'])} disagreements, "
                          f"{len(summary['unchecked'])} unchecked -> {out}")

    def _apply(self, data, path, record, *, drop_unchecked=False):
        record = {k: v for k, v in record.items() if k != "agreement"}
        try:
            checked, report = lc.apply_check(data, record, drop_unchecked=drop_unchecked)
        except lc.LabelCheckError as exc:
            raise CommandError(str(exc)) from None
        write_json(path, checked)
        self.stdout.write(f"applied: {report['kept']} of {report['labels']} labels kept, "
                          f"{report['disagreements']} disagreed and "
                          f"{len(report['unchecked'])} unchecked dropped, "
                          f"{len(report['removed_questions'])} questions removed; validate "
                          "again before locking")

    def _write_lock(self, data, options):
        if not options["label_check"]:
            raise CommandError("--write-lock needs the --label-check record it rests on")
        record = {k: v for k, v in load_json(options["label_check"]).items() if k != "agreement"}
        if (data.get("label_check") or {}).get("record_sha256") != lc.record_digest(record):
            raise CommandError("the set was not produced by applying this label check")
        report = gs.validate_set(data)
        if report["errors"] or resolve_labels(data):
            raise CommandError("validate the set first: it has problems")
        try:
            lock = gs.make_lock(data, label_check=record)
        except gs.GradedSetError as exc:
            raise CommandError(str(exc)) from None
        out = Path(options["write_lock"])
        if out.exists() and load_json(out) != lock:
            raise CommandError(f"{out} already freezes different content; a changed set is a "
                               "new version with a new lock file")
        write_json(out, lock)
        self.stdout.write(f"locked: development {lock['development'][:12]}, "
                          f"held out {lock['held_out'][:12]} -> {out}")
