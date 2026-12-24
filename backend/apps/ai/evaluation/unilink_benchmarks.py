"""The two published benchmarks UniLink's search is measured on (IR-1457).

- **ScholarCatalyst** (CC BY-NC 4.0): expert questions, each with papers its
  authors say helped. Non-commercial: a school paper may use it, a product may not.
- **CPR-Dataset** (ODC-BY): a stated problem, the one paper that answers it and
  150 that don't.

Both are used only to measure. Nothing is trained or tuned on them, and their
text stays in the local cache: the lock holds identifiers and file checksums.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from .unilink_corpus import DEVELOPMENT, SIZES, TEST, CorpusError, Item, Quota, crossings, halve, split

_HUB = "https://huggingface.co/datasets/{repo}/resolve/{revision}/{path}"
BENCHMARKS = {
    "scholarcatalyst": {
        "repo": "ScholarCatalyst/ScholarCatalyst", "licence": "CC BY-NC 4.0",
        "revision": "a5a73467500ada90db4e7641e0697a9591e41a4e",
        "files": {"queries.jsonl": "queries.jsonl", "core_query.jsonl": "rels/core_query.jsonl",
                  "corpus.jsonl": "corpus.jsonl"},
    },
    "cpr": {
        "repo": "CPR-Dataset/CPR-Dataset", "licence": "ODC-BY",
        "revision": "543c4f331e740a58b1988b026d63816d7a3bd24f",
        "files": {"eval.jsonl": "eval/eval.jsonl", "papers.jsonl": "eval/papers.jsonl"},
    },
}


@dataclass(frozen=True)
class Query:
    """One question, the papers that answer it and the ones offered as wrong."""

    key: str
    text: str
    field: str
    source: str
    right: tuple[str, ...]
    wrong: tuple[str, ...]


def download(name: str, cache: Path, client) -> None:
    """Fetch the pinned revision's files that aren't in `cache` yet."""
    wanted = BENCHMARKS[name]
    folder = cache / name
    folder.mkdir(parents=True, exist_ok=True)
    for local, path in wanted["files"].items():
        if (folder / local).exists():
            continue
        part = folder / f"{local}.part"
        url = _HUB.format(repo=wanted["repo"], revision=wanted["revision"], path=path)
        with client.stream("GET", url) as reply, part.open("wb") as out:
            if reply.status_code != 200:
                raise CorpusError(f"{url}: HTTP {reply.status_code}")
            for block in reply.iter_bytes(1 << 20):
                out.write(block)
        part.replace(folder / local)


def _rows(path: Path) -> Iterator[dict]:
    try:
        with path.open(encoding="utf-8") as lines:
            for line in lines:
                if line.strip():
                    yield json.loads(line)
    except (OSError, ValueError) as exc:
        raise CorpusError(f"cannot read {path}: {exc}") from None


def scholarcatalyst(cache: Path) -> list[Query]:
    """The 207 core questions. The 687 narrower ones aren't used."""
    folder = cache / "scholarcatalyst"
    asked = {row["id"]: row for row in _rows(folder / "queries.jsonl") if row["type"] == "core_query"}
    return [Query(
        key=row["query_id"], text=asked[row["query_id"]]["question"],
        field=asked[row["query_id"]]["paper_domain"], source=asked[row["query_id"]]["paper_id"],
        right=tuple(d["id"] for d in row["positive_docs"]),
        wrong=tuple(d["id"] if isinstance(d, dict) else d for d in row["hard_negatives"]),
    ) for row in _rows(folder / "core_query.jsonl")]


def cpr(cache: Path) -> list[Query]:
    return [Query(
        key=row["query_id"], text=row["query"], field=row["field"], source=str(row["q_corpusid"]),
        right=(str(row["positive"]["corpusid"]),),
        wrong=tuple(str(d["corpusid"]) for d in row["negatives"]),
    ) for row in _rows(cache / "cpr" / "eval.jsonl")]


READERS = {"scholarcatalyst": scholarcatalyst, "cpr": cpr}


def documents(name: str, cache: Path, wanted: set[str]) -> dict[str, tuple[str, str]]:
    """`{id: (title, text)}` for the wanted papers. CPR leaves out abstracts it may not share."""
    file, key, body = {"scholarcatalyst": ("corpus.jsonl", "id", "text"),
                       "cpr": ("papers.jsonl", "corpusid", "abstract")}[name]
    return {str(row[key]): (row.get("title") or "", row.get(body) or "")
            for row in _rows(cache / name / file) if str(row[key]) in wanted}


def benchmark_items(name: str, queries: list[Query], authors: dict[str, tuple[str, ...]]) -> list[Item]:
    """`authors` holds hashed names by source paper; ScholarCatalyst is split by them."""
    if name == "scholarcatalyst":
        missing = [q.source for q in queries if not authors.get(q.source)]
        if missing:
            raise CorpusError(f"no authors read for {len(missing)} questions, e.g. {missing[0]}")
    return [Item(q.key, q.field, frozenset({f"paper:{q.source}", *authors.get(q.source, ())}),
                 frozenset({name})) for q in queries]


def lock_benchmark(name: str, cache: Path, authors: dict[str, tuple[str, ...]]) -> dict:
    """Which questions are on which side, and the checksum of every file they came from."""
    items = benchmark_items(name, READERS[name](cache), authors)
    sizes = {side: SIZES[side][name] for side in (DEVELOPMENT, TEST)}
    if len(items) == sum(sizes.values()):
        development, test = halve(items, sizes[DEVELOPMENT])
        sides = {DEVELOPMENT: sorted(development), TEST: sorted(test)}
    else:
        placed = split(items, [Quota(side, name, name, sizes[side]) for side in (TEST, DEVELOPMENT)])
        sides = {side: sorted(keys) for (side, _), keys in placed.items()}
    if crossings(sides, items):
        raise CorpusError(f"{name}: a source is on both sides")
    return {"revision": BENCHMARKS[name]["revision"], "licence": BENCHMARKS[name]["licence"],
            "files": file_checksums(name, cache), **sides}


def file_checksums(name: str, cache: Path) -> dict[str, str]:
    out = {}
    for local in BENCHMARKS[name]["files"]:
        try:
            with (cache / name / local).open("rb") as file:
                out[local] = hashlib.file_digest(file, "sha256").hexdigest()
        except OSError as exc:
            raise CorpusError(f"cannot read {name}/{local}: {exc}") from None
    return out


def benchmark_problems(lock: dict, cache: Path) -> list[str]:
    problems = []
    for name, row in lock["benchmarks"].items():
        if set(row[DEVELOPMENT]) & set(row[TEST]):
            problems.append(f"{name}: a question is on both sides")
        changed = [file for file, digest in file_checksums(name, cache).items() if row["files"][file] != digest]
        if changed:
            problems.append(f"{name}: {', '.join(changed)} changed since the lock")
    return problems
