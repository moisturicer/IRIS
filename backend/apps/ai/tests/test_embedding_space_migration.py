"""Migration 0003 against a database that already has data (IR-109).

Only the `ai` app is rewound, so `records_record` stays at its latest schema:
create the Record with the current model, not the historical class.
`transaction=True` because the executor manages its own transactions.
"""

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.records.models import Record

pytestmark = [pytest.mark.db_required, pytest.mark.django_db(transaction=True)]

_MIGRATE_FROM = [("ai", "0002_embeddingjob_recordembedding")]
_MIGRATE_TO = [("ai", "0003_embedding_space")]


def test_migration_0003_seeds_one_active_space_and_leaves_existing_record_embeddings_untouched():
    executor = MigrationExecutor(connection)
    old_apps = executor.loader.project_state(_MIGRATE_FROM).apps
    executor.migrate(_MIGRATE_FROM)

    try:
        OldRecordEmbedding = old_apps.get_model("ai", "RecordEmbedding")

        record = Record.objects.create(title="A pre-existing thesis")
        OldRecordEmbedding.objects.create(
            record_id=record.pk,
            embedding=[0.0] * 1536,
            model_name="text-embedding-3-small",
        )

        # Forward through 0003 — a fresh executor, since migrate() above
        # invalidated the loader's cached applied-migration state.
        executor = MigrationExecutor(connection)
        executor.migrate(_MIGRATE_TO)
        new_apps = executor.loader.project_state(_MIGRATE_TO).apps

        NewRecordEmbedding = new_apps.get_model("ai", "RecordEmbedding")
        EmbeddingSpace = new_apps.get_model("ai", "EmbeddingSpace")

        surviving = NewRecordEmbedding.objects.get()
        assert surviving.model_name == "text-embedding-3-small"
        assert surviving.record_id == record.pk

        active_spaces = EmbeddingSpace.objects.filter(state="active")
        assert active_spaces.count() == 1
        assert active_spaces.get().dimensions > 0
    finally:
        # The executor left the database mid-history; every other test in
        # this session needs it back on the real, current migration state.
        call_command("migrate", verbosity=0)
