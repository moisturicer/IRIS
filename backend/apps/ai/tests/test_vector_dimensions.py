"""The live vector columns and the active EmbeddingSpace agree (IR-280): a mismatch
can rank plausibly and wrong, so read the database column, not the model field.
"""

import pytest
from django.db import connection

from apps.ai.models import (
    VECTOR_COLUMN_DIMENSIONS,
    ChunkEmbedding,
    RecordEmbedding,
    get_active_embedding_space,
)

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

#: Every table holding a vector, and the column that holds it.
VECTOR_COLUMNS = [
    (RecordEmbedding, "embedding"),
    (ChunkEmbedding, "embedding"),
]


def column_dimensions(model, column: str) -> int:
    """Read through `format_type`, not the Django field: their disagreeing is the defect."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT format_type(a.atttypid, a.atttypmod)
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            WHERE c.relname = %s AND a.attname = %s AND a.attnum > 0
            """,
            [model._meta.db_table, column],
        )
        row = cursor.fetchone()
    assert row is not None, f"{model._meta.db_table}.{column} does not exist"
    rendered = row[0]
    assert rendered.startswith("vector("), f"expected a vector column, got {rendered}"
    return int(rendered[len("vector(") : -1])


@pytest.mark.parametrize("model,column", VECTOR_COLUMNS)
def test_every_vector_column_matches_the_active_embedding_space(model, column):
    active = get_active_embedding_space()
    assert column_dimensions(model, column) == active.dimensions, (
        f"{model._meta.db_table}.{column} cannot hold a vector from the "
        f"active space {active.model_id!r}"
    )


@pytest.mark.parametrize("model,column", VECTOR_COLUMNS)
def test_every_vector_column_matches_what_the_model_declares(model, column):
    assert column_dimensions(model, column) == VECTOR_COLUMN_DIMENSIONS


def test_the_active_space_is_the_provider_in_scope():
    """ADR-015: Voyage at 1024 dimensions; no vector can be written under another model's space."""
    active = get_active_embedding_space()
    assert active.model_id == "voyage-context-4"
    assert active.dimensions == 1024
    assert active.metric == "cosine"
