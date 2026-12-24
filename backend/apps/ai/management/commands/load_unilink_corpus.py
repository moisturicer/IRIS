"""Build, check and load UniLink's test corpus (IR-1457).

    # read the public sources into a folder outside the repository (about 15 minutes)
    python manage.py load_unilink_corpus --cache DIR --fetch
    # choose the projects, papers and splits once, and freeze them
    python manage.py load_unilink_corpus --cache DIR --write-lock ../docs/evaluation/unilink/corpus-v1.lock.json
    # elsewhere: read exactly the locked listings again, check them, load them
    python manage.py load_unilink_corpus --cache DIR --fetch --lock LOCK
    DB_NAME=iris_unilink_eval python manage.py load_unilink_corpus --cache DIR --lock LOCK

600 funded projects (UK and US) and 300 open papers go into **a database of their
own**: loading refuses any database whose name doesn't start with
`iris_unilink_eval`, any database that already holds papers, and `DEBUG` off. It
queues nothing, so no paper is read, embedded or summarised by loading it.

The lock holds identifiers and checksums, never text. The cache holds text, and
researchers only as keyed hashes. This is public data: a result on it is never a
finding about CIT-U research (ADR-023).
"""

from __future__ import annotations

import json
import os
import secrets
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import date
from pathlib import Path

import httpx
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.ai.evaluation import unilink_benchmarks as benchmarks
from apps.ai.evaluation import unilink_corpus as corpora
from apps.ai.evaluation import unilink_sources as sources
from apps.ai.evaluation.runfile import load_json, write_json
from apps.records.models import Classification, Record, RecordOwner, RecordType
from apps.records.services import update_search_vector
from core.enums import PipelineStatus, RecordTypeName

DATABASE_PREFIX = "iris_unilink_eval"
OWNER = "unilink-eval@iris.test"


def read_listings(cache: Path) -> list[corpora.Listing]:
    """Every listing fetched into `cache`, each once."""
    rows = {}
    for path in sorted((cache / "listings").glob("*.jsonl")):
        with path.open(encoding="utf-8") as lines:
            for line in lines:
                row = json.loads(line)
                rows.setdefault(row["key"], corpora.Listing(**{**row, "team": tuple(row["team"])}))
    return list(rows.values())


def outside_repository(path) -> Path:
    """`path`, refused inside the repository: these files hold text we may not redistribute."""
    path = Path(path).resolve()
    if path.is_relative_to(Path(settings.BASE_DIR).resolve().parent):
        raise CommandError(f"{path} must be outside the repository: it holds text we may not redistribute.")
    return path


def locked_corpus(lock: dict, cache: Path) -> corpora.Corpus:
    """The corpus the lock describes, out of `cache`, or a refusal saying what differs."""
    corpus = corpora.corpus_from_lock(lock, read_listings(cache))
    problems = corpora.lock_problems(lock, corpus) + benchmarks.benchmark_problems(lock, cache)
    if problems:
        raise CommandError("the corpus does not match its lock: " + "; ".join(problems))
    return corpus


class Command(BaseCommand):
    help = "Build, check and load UniLink's public test corpus into a database of its own (IR-1457)."

    def add_arguments(self, parser):
        parser.add_argument("--cache", required=True, help="Folder for downloads, outside the repository.")
        parser.add_argument("--fetch", action="store_true",
                            help="Read the sources; with --lock, only what the lock names.")
        lock = parser.add_mutually_exclusive_group()
        lock.add_argument("--write-lock", metavar="PATH", help="Choose, split and freeze. Never overwrites.")
        lock.add_argument("--lock", metavar="PATH", help="Check against this lock, then load.")
        parser.add_argument("--volunteer-ideas", metavar="FILE",
                            help="With --lock: place the collected ideas on their sides and update the lock.")
        parser.add_argument("--dry-run", action="store_true", help="With --lock: check, and load nothing.")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("refusing to run with DEBUG off: this is test data for a test database.")
        self.cache = outside_repository(options["cache"])
        lock = load_json(options["lock"]) if options["lock"] else None
        try:
            if options["fetch"]:
                return self._fetch(lock)
            if options["write_lock"]:
                return self._write_lock(Path(options["write_lock"]))
            if lock is None:
                raise CommandError("nothing to do: give --fetch, --write-lock or --lock")
            if options["volunteer_ideas"]:
                return self._place_ideas(lock, options)
            self._load(lock, options["dry_run"])
        except (corpora.CorpusError, sources.SourceError) as exc:
            raise CommandError(str(exc)) from None

    # ── reading ──

    def _fetch(self, lock):
        folder = self.cache / "listings"
        folder.mkdir(parents=True, exist_ok=True)
        hashed = sources.team_hasher(self._salt())
        with ThreadPoolExecutor(len(sources.SOURCES) + 1) as pool:
            jobs = [pool.submit(self._fetch_source, name, hashed, lock) for name in sources.SOURCES]
            jobs.append(pool.submit(self._fetch_benchmarks, hashed))
            for job in jobs:
                job.result()
        self._report(self._listings())

    def _salt(self) -> bytes:
        path = self.cache / "salt"
        if not path.exists():
            path.write_bytes(secrets.token_bytes(32))
        return path.read_bytes()

    def _fetch_source(self, name, hashed, lock):
        fetch = sources.Fetcher(sources.PAUSE[name])
        if lock:
            have = {row.key for row in self._listings()}
            wanted = [(key, row["field"]) for row in lock["projects"] for key in row["listings"]]
            wanted += [(row["key"], row["field"]) for row in lock["papers"]]
            for key, field in wanted:
                if key.startswith(f"{name}:") and key not in have:
                    self._save(f"{name}-locked", [sources.fetch_one(fetch, hashed, key, field)], "a")
            return
        for field in corpora.FIELDS:
            if not (self.cache / "listings" / f"{name}-{field}.jsonl").exists():
                self._save(f"{name}-{field}", list(sources.SOURCES[name](fetch, hashed, field)))

    def _save(self, name, rows, mode="w"):
        path = self.cache / "listings" / f"{name}.jsonl"
        target = path if mode == "a" else path.with_suffix(".part")
        with target.open(mode, encoding="utf-8", newline="\n") as out:
            out.writelines(json.dumps(asdict(row)) + "\n" for row in rows)
        if mode != "a":
            os.replace(target, path)

    def _fetch_benchmarks(self, hashed):
        with httpx.Client(timeout=300, follow_redirects=True,
                          headers={"User-Agent": sources.USER_AGENT}) as client:
            for name in benchmarks.BENCHMARKS:
                benchmarks.download(name, self.cache, client)
        path = self.cache / "scholarcatalyst" / "authors.json"
        if not path.exists():
            papers = sorted({q.source for q in benchmarks.scholarcatalyst(self.cache)})
            ids = {paper.removeprefix("arxiv_"): paper for paper in papers}
            found = sources.arxiv_authors(sources.Fetcher(sources.PAUSE["arxiv"]), hashed, list(ids))
            write_json(path, {ids[i]: team for i, team in found.items() if i in ids})

    def _listings(self) -> list[corpora.Listing]:
        return read_listings(self.cache)

    def _report(self, listings):
        counts = Counter((row.key.partition(":")[0], row.field) for row in listings if corpora.is_research(row))
        self.stdout.write(f"{'field':36}" + "".join(f"{name:>8}" for name in sources.SOURCES))
        for field in corpora.FIELDS:
            self.stdout.write(f"{field:36}" + "".join(f"{counts[name, field]:>8}" for name in sources.SOURCES))

    # ── freezing ──

    def _write_lock(self, path: Path):
        if path.exists():
            raise CommandError(f"{path} exists. A lock is never rewritten: give the next version a new name.")
        corpus = corpora.build_corpus(self._listings())
        authors = load_json(self.cache / "scholarcatalyst" / "authors.json")
        corpus.benchmarks = {name: benchmarks.lock_benchmark(name, self.cache, authors if name == "scholarcatalyst" else {})
                             for name in benchmarks.BENCHMARKS}
        lock = corpora.build_lock(corpus, created=date.today().isoformat())
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, lock)
        self._summary(lock)
        self.stdout.write(f"wrote {path}")

    def _summary(self, lock):
        merged = sum(len(row["listings"]) > 1 for row in lock["projects"])
        self.stdout.write(f"{len(lock['projects'])} projects ({merged} from several listings), "
                          f"{len(lock['papers'])} papers")
        for side, rows in lock["inputs"].items():
            ideas = rows["volunteer"]
            self.stdout.write(
                f"{side}: {len(rows['main'])} main inputs, {len(ideas['ideas'])} of {ideas['needed']} volunteer "
                f"ideas, {len(rows['hidden'])} hidden needs "
                f"({sum(bool(row['checked_by']) for row in rows['hidden'])} checked by a person), "
                + ", ".join(f"{len(b[side])} {name}" for name, b in lock["benchmarks"].items()))

    def _place_ideas(self, lock, options):
        problems = corpora.lock_problems(lock)
        if problems:
            raise CommandError("; ".join(problems))
        updated = corpora.add_volunteer_ideas(lock, load_json(options["volunteer_ideas"]))
        write_json(options["lock"], updated)
        self._summary(updated)

    # ── loading ──

    def _load(self, lock, dry_run):
        corpus = locked_corpus(lock, self.cache)
        self._summary(lock)
        if dry_run:
            self.stdout.write("checked. Nothing loaded.")
            return
        name = connection.settings_dict["NAME"]
        if not str(name).startswith((DATABASE_PREFIX, f"test_{DATABASE_PREFIX}")):
            raise CommandError(f"refusing to load into {name!r}: use a database named {DATABASE_PREFIX}…")
        if Record.objects.exists():
            raise CommandError(f"{name} already holds papers. Load into an empty database.")
        ids = self._create(corpus)
        write_json(self.cache / f"{name}-records.json", {"lock": lock["digest"], "records": ids})
        self.stdout.write(self.style.SUCCESS(f"loaded {len(ids)} papers into {name}"))

    @transaction.atomic
    def _create(self, corpus) -> dict[str, int]:
        owner, created = User.objects.get_or_create(
            email=OWNER, defaults={"first_name": "UniLink", "last_name": "Evaluation", "is_verified": True})
        if created:
            owner.set_unusable_password()
            owner.save(update_fields=["password"])
        areas = {key: Classification.objects.get_or_create(name=name)[0] for key, name in corpora.FIELDS.items()}
        kinds = {kind: RecordType.objects.get_or_create(name=kind)[0]
                 for kind in (RecordTypeName.PROPOSAL, RecordTypeName.THESIS_RESEARCH)}
        now = timezone.now()

        def record(row, kind, status):
            return Record(
                title=row.title, abstract=row.text, record_type=kinds[kind], classification=areas[row.field],
                added_by=owner, pipeline_status=status, origin=Record.Origin.IMPORTED_REFERENCE,
                ai_consent=True, is_embargoed=False, embargo_released_at=now, embargo_released_by=owner)

        rows = [*corpus.projects, *corpus.papers]
        # `bulk_create` sends no save signal, so nothing is queued for a paid read.
        made = Record.objects.bulk_create(
            [record(p, RecordTypeName.PROPOSAL, PipelineStatus.IN_REVIEW) for p in corpus.projects]
            + [record(p, RecordTypeName.THESIS_RESEARCH, PipelineStatus.PUBLISHED) for p in corpus.papers])
        RecordOwner.objects.bulk_create(RecordOwner(record=r, user=owner, is_primary=True) for r in made)
        for one in made:
            update_search_vector(one)
        return {row.key: one.pk for row, one in zip(rows, made)}
