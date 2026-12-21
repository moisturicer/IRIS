"""Pooling and the distractor share for the graded question set (ADR-079 §7, IR-1431).

    python manage.py eval_pooling --set S.json --run R1.json --run R2.json --reader EMAIL \\
        --checker vendor/a --checker other/b --answer-model third/c --prices P.json
    python manage.py eval_pooling ... --approve ID [--record POOL.json] [--resume POOL.json]
    python manage.py eval_pooling --set S.json --apply-pool POOL.json --out S2.json
    python manage.py eval_pooling --set S2.json --run R1.json --reader EMAIL --distractor

Without ``--approve`` pooling is a free dry run: it lists the passages to grade and the
worst-case cost. The paid run needs the estimate id and ``EVAL_LABEL_CHECK_API_KEY``, a
key with its own vendor-side limit (ADR-079 §5). Nothing here calls a model otherwise.
"""

from __future__ import annotations

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.ai.evaluation import graded_set as gs
from apps.ai.evaluation import label_check as lc
from apps.ai.evaluation import pooling as pl
from apps.ai.evaluation.runfile import file_digest, load_json
from apps.ai.management.commands.eval_graded_set import build_checker, find_reader, write_json


def chunk_resolver(reader):
    """Chunks by id, from active chunk sets of Records ``reader`` can read only."""
    from apps.ai.grants.reads import research_records
    from apps.ai.models.chunk import DocumentChunk

    def resolve(ids):
        ids = list(ids)
        rows = list(DocumentChunk.objects.filter(
            pk__in=ids, record__in=research_records(reader), chunk_set__is_active=True,
            deleted_at__isnull=True).select_related("record"))
        siblings: dict[int, list] = {}
        for c in DocumentChunk.objects.filter(
                chunk_set_id__in={r.chunk_set_id for r in rows}, deleted_at__isnull=True):
            siblings.setdefault(c.chunk_set_id, []).append(c)
        return {r.pk: pl.Chunk(
            r.pk, r.record_id, r.record.title, r.source_page, r.content or "",
            tuple(c.content for c in siblings[r.chunk_set_id] if c.pk != r.pk and c.content))
            for r in rows}

    return resolve


class Command(BaseCommand):
    help = "Grade the passages no label covers, and report the distractor share (IR-1431)."

    def add_arguments(self, parser):
        parser.add_argument("--set", required=True)
        parser.add_argument("--run", action="append", default=[],
                            help="a comparison run file; repeat for every compared configuration")
        parser.add_argument("--k", type=int, default=pl.DEFAULT_K,
                            help="how many top passages of each configuration to pool")
        parser.add_argument("--reader", help="the account whose readable papers are sent")
        parser.add_argument("--checker", action="append", default=[])
        parser.add_argument("--answer-model")
        parser.add_argument("--prices", help='JSON: {"model": {"input": USD/Mtok, "output": ...}}')
        parser.add_argument("--max-output-tokens", type=int, default=lc.DEFAULT_MAX_OUTPUT_TOKENS)
        parser.add_argument("--resume", metavar="POOL")
        parser.add_argument("--approve", metavar="ESTIMATE_ID")
        parser.add_argument("--record", metavar="PATH")
        parser.add_argument("--apply-pool", metavar="POOL")
        parser.add_argument("--drop-unchecked", action="store_true")
        parser.add_argument("--out", metavar="PATH", help="the new set version (with --apply-pool)")
        parser.add_argument("--distractor", action="store_true")

    def handle(self, *args, **options):
        path = Path(options["set"])
        data = load_json(path)
        if options["apply_pool"]:
            return self._apply(data, options)
        if not options["run"]:
            raise CommandError("name the comparison's run files with --run")
        if not options["reader"]:
            raise CommandError("--reader is required: it decides which papers may be sent")
        reader = find_reader(options["reader"])
        if reader is None:
            raise CommandError(f"no active account {options['reader']}")
        if options["distractor"]:
            return self._distractor(data, options, reader)
        return self._pool(data, path, options, reader)

    # -- pool ----------------------------------------------------------------------

    def _pool(self, data, path, options, reader):
        checkers, answer_model = options["checker"], options["answer_model"]
        if not answer_model or not options["prices"]:
            raise CommandError("pooling needs --answer-model and --prices")
        problems = lc.family_problems(checkers, answer_model)
        if data.get("tier") != "proxy":
            problems.append("only a proxy-tier set is sent to a vendor (ADR-079)")
        if problems:
            raise CommandError("; ".join(problems))
        try:
            ranked = pl.merge_runs([(r, load_json(r)) for r in options["run"]], k=options["k"])
            pool = pl.plan(data, ranked, chunk_resolver(reader), k=options["k"])
            done = load_json(options["resume"]) if options["resume"] else None
            if done:
                done.pop("agreement", None)
                if done.get("pool_sha256") != pl.pool_digest(data, pool):
                    raise CommandError("the pool to resume is for other passages or another set")
            items = pl.items(data, pool)
            est = lc.estimate(items, checkers=checkers, prices=load_json(options["prices"]),
                              max_output_tokens=options["max_output_tokens"],
                              set_sha256=pl.pool_digest(data, pool), answer_model=answer_model,
                              done=done)
        except (pl.PoolingError, lc.LabelCheckError) as exc:
            raise CommandError(str(exc)) from None
        left = ", ".join(f"{n} {why}" for why, n in pool.skipped.items() if n) or "none"
        self.stdout.write(f"pooling {len(pool.configs)} configurations' top {pool.k}: "
                          f"{len(pool.candidates)} passages to grade across {est['questions']} "
                          f"questions; left out: {left}")
        self.stdout.write(f"{est['calls']} calls, output capped at {est['max_output_tokens']} "
                          "tokens")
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
        if done:
            record = lc.merge(done, run, estimate_id=est["estimate_id"])
        else:
            record = pl.make_record(
                data, pool, run, checkers=checkers, answer_model=answer_model,
                estimate_id=est["estimate_id"],
                run_files=[{"path": Path(r).name, "sha256": file_digest(r)} for r in options["run"]])
        out = Path(options["record"] or path.with_name(f"{data['set_id']}.pool.json"))
        record["agreement"] = pl.agreement(record)
        write_json(out, record)
        summary = record["agreement"]
        for d in summary["disagreements"]:
            self.stdout.write(f"  disagreement {d['question_id']} chunk {d['chunk_id']}: "
                              f"{d['grades']} ({d['quote'][:50]!r})")
        self.stdout.write(f"{run['calls']} calls sent; {len(summary['agreed'])} of "
                          f"{summary['passages']} passages agreed, "
                          f"{len(summary['disagreements'])} disagreements (left unlabelled), "
                          f"{len(summary['unchecked'])} unchecked -> {out}")

    def _apply(self, data, options):
        if not options["out"]:
            raise CommandError("--apply-pool needs --out for the new set version")
        record = {k: v for k, v in load_json(options["apply_pool"]).items() if k != "agreement"}
        try:
            new, report = pl.apply_pool(data, record, drop_unchecked=options["drop_unchecked"])
        except pl.PoolingError as exc:
            raise CommandError(str(exc)) from None
        write_json(options["out"], new)
        self.stdout.write(f"version {new['version']}: added {report['added'][2]} grade 2, "
                          f"{report['added'][1]} grade 1, {report['added'][0]} grade 0; "
                          f"{report['disagreements']} disagreements and {report['unchecked']} "
                          f"ungraded left unlabelled, {report['withheld_to_avoid_a_leak']} "
                          f"withheld to keep the parts apart -> {options['out']}. "
                          "Validate it, then write its lock; no question changed part. "
                          f"Labels {gs.AI_CHECKED_NOTE}")

    # -- distractor share -----------------------------------------------------------

    def _distractor(self, data, options, reader):
        resolve = chunk_resolver(reader)
        for name in options["run"]:
            run_file = load_json(name)
            for run in run_file.get("runs") or ():
                finals, unnamed = {}, 0
                for outcome in run.get("questions") or ():
                    ids, missing = pl.final_ids(outcome)
                    finals[str(outcome["question_id"])] = ids
                    unnamed += missing
                chunks = resolve({c for ids in finals.values() for c in ids})
                resolved = {q: [chunks[c] for c in ids if c in chunks] for q, ids in finals.items()}
                unnamed += sum(len(ids) - len(resolved[q]) for q, ids in finals.items())
                report = pl.distractor_share(data, resolved, unnamed=unnamed)
                share = "n/a" if report["share"] is None else f"{report['share']:.1%}"
                self.stdout.write(
                    f"{run['config']['label']}: distractor share {share} "
                    f"({report['irrelevant']} of {report['graded']} graded passages given to the "
                    f"model across {report['questions']} questions); {report['ungraded']} given "
                    f"but ungraded or unresolved ({report['unnamed']} unresolved). "
                    f"Labels {gs.AI_CHECKED_NOTE}")
