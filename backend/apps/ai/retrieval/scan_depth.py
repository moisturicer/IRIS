"""HNSW scan depth for filtered vector queries.

pgvector scans `hnsw.ef_search` rows (default 40) before the WHERE clause, so a
filtered query returns at most 40 rows whatever its LIMIT. Set transaction-local,
which is safe behind PgBouncer.
"""

from __future__ import annotations

from contextlib import contextmanager

from django.conf import settings
from django.db import connection, transaction

#: pgvector accepts 1..1000.
MAX_EF_SEARCH = 1000


def configured_depth() -> int:
    return max(1, min(int(settings.AI_HNSW_EF_SEARCH), MAX_EF_SEARCH))


@contextmanager
def scan_depth():
    """Run vector queries at the configured depth. Evaluate querysets inside the block.

    Inside an outer transaction `atomic()` is only a savepoint, so the setting would
    leak; it is restored by hand.
    """
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_setting('hnsw.ef_search', true)")
            prior = cursor.fetchone()[0] or "40"
            cursor.execute(
                "SELECT set_config('hnsw.ef_search', %s, true)",
                [str(configured_depth())],
            )
        try:
            yield
        finally:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT set_config('hnsw.ef_search', %s, true)", [prior]
                )
