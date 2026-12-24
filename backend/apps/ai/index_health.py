"""Is vector search finding what it should? A retrieval miss arrives as a fluent
refusal, so nothing else notices.

`measure_index_recall` compares the index to an exact scan with stored vectors,
free. `probe_titles` asks the real stack by name, one embedding per record; a
stored vector is an easier question than a real query.
"""

from __future__ import annotations

import random
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable, Iterable, Optional, Sequence

from django.db import connection, transaction
from pgvector.django import CosineDistance

from apps.ai.retrieval.scan_depth import configured_depth, scan_depth

DEFAULT_PROBES = 60

# Comparable with `eval_retrieval`'s recall@10.
DEFAULT_K = 10

DEFAULT_MIN_RECALL = 0.99


def recall_at_k(exact: Sequence[int], approximate: Sequence[int]) -> float:
    """Set overlap, not rank. No exact neighbours scores 1.0."""
    if not exact:
        return 1.0
    return len(set(exact) & set(approximate)) / len(exact)


def overview_question(title: str) -> str:
    """Pinned, so an edit cannot quietly change what was measured."""
    return f"Can you give me the overview of {title}"


@dataclass(frozen=True)
class TitleMiss:
    record_id: int
    title: str
    #: What won instead -- naming it is what made the original miss diagnosable.
    returned: tuple[int, ...]


def probe_titles(
    records: Iterable[tuple[int, str]],
    retrieve: Callable[[str, int], Sequence[int]],
    limit: int = DEFAULT_K,
) -> tuple[TitleMiss, ...]:
    """`retrieve` is injected so this needs no vendor account."""
    misses: list[TitleMiss] = []
    for record_id, title in records:
        returned = tuple(retrieve(overview_question(title), limit))
        if record_id not in returned:
            misses.append(TitleMiss(record_id, title, returned))
    return tuple(misses)


@dataclass(frozen=True)
class ProbeRecall:
    probe_id: int
    recall: float


@dataclass(frozen=True)
class IndexRecall:
    label: str
    probes: int
    k: int
    # Part of the result: recall without its depth hid a 40-row cap.
    depth: int
    recall: float
    # False means the planner scanned sequentially, so the figure says nothing about the
    # index.
    used_index: bool
    worst: tuple[ProbeRecall, ...]
    probe_ids: tuple[int, ...]


def _restore(cursor, settings: Sequence[tuple[str, str]]) -> None:
    for name, value in settings:
        # `set_config`, because a GUC value cannot be a query parameter in SET.
        cursor.execute("SELECT set_config(%s, %s, true)", [name, value])


@contextmanager
def _planner(**flags: str):
    """Hold planner flags for one transaction, then restore them.

    Inside an outer transaction `atomic()` is only a savepoint, and a leaked
    `enable_indexscan = off` would make the approximate scan exact and score 1.0.
    """
    with transaction.atomic():
        with connection.cursor() as cursor:
            prior = []
            for name, value in flags.items():
                cursor.execute(f"SHOW {name}")
                prior.append((name, cursor.fetchone()[0]))
                cursor.execute(f"SET LOCAL {name} = {value}")
        try:
            yield
        finally:
            with connection.cursor() as cursor:
                _restore(cursor, prior)


def exact_scan():
    """No index at all: a bitmap scan reaches it even with `enable_indexscan` off."""
    return _planner(enable_indexscan="off", enable_bitmapscan="off")


def index_scan():
    """Force the HNSW index; a small table is otherwise scanned exactly and compared with
    itself.
    """
    return _planner(enable_seqscan="off", enable_sort="off")


def _queryset(model, space_id: Optional[int]):
    queryset = model.objects.all()
    return queryset if space_id is None else queryset.filter(space_id=space_id)


def _neighbours(model, vector, k: int, space_id: Optional[int]) -> list[int]:
    return list(
        _queryset(model, space_id)
        .annotate(_distance=CosineDistance("embedding", vector))
        .order_by("_distance")
        .values_list("id", flat=True)[:k]
    )


def _uses_hnsw(model, vector, k: int, space_id: Optional[int]) -> bool:
    """Whether the plan actually reads the HNSW index."""
    query = (
        _queryset(model, space_id)
        .annotate(_distance=CosineDistance("embedding", vector))
        .order_by("_distance")
        .values_list("id", flat=True)[:k]
    )
    sql, params = query.query.sql_with_params()
    with connection.cursor() as cursor:
        cursor.execute("EXPLAIN " + sql, params)
        plan = "\n".join(row[0] for row in cursor.fetchall())
    return "hnsw" in plan.lower()


def measure_index_recall(
    model,
    *,
    space_id: Optional[int] = None,
    k: int = DEFAULT_K,
    probes: int = DEFAULT_PROBES,
    seed: int = 0,
    label: Optional[str] = None,
) -> IndexRecall:
    """Compare the index against an exact scan with stored vectors as probes. No vendor
    call; seeded, so runs compare.
    """
    ids = sorted(_queryset(model, space_id).values_list("id", flat=True))
    chosen = sorted(random.Random(seed).sample(ids, min(probes, len(ids))))
    depth = configured_depth()
    name = label or model.__name__

    if not chosen:
        return IndexRecall(name, 0, k, depth, 1.0, False, (), ())

    vectors = model.objects.in_bulk(chosen)
    # The same context as the measurement, or the plan is for a query nobody ran.
    with index_scan(), scan_depth():
        used_index = _uses_hnsw(model, vectors[chosen[0]].embedding, k, space_id)

    scores: list[ProbeRecall] = []
    for probe_id in chosen:
        vector = vectors[probe_id].embedding
        with exact_scan():
            truth = _neighbours(model, vector, k, space_id)
        with index_scan(), scan_depth():
            found = _neighbours(model, vector, k, space_id)
        scores.append(ProbeRecall(probe_id, recall_at_k(truth, found)))

    return IndexRecall(
        label=name,
        probes=len(scores),
        k=k,
        depth=depth,
        recall=sum(s.recall for s in scores) / len(scores),
        used_index=used_index,
        worst=tuple(sorted((s for s in scores if s.recall < 1.0), key=lambda s: s.recall)),
        probe_ids=tuple(chosen),
    )
