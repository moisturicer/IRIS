"""Publishers and consumers agree on queue names (IR-164).

No broker container: the router is inspected, and one task is dispatched over
Celery's in-process `memory://` transport. Override the Django setting, not
`app.conf`, which this project silently ignores (IR-196).
"""

import os
from unittest import mock

import pytest
from celery.contrib.testing.worker import start_worker
from django.conf import settings
from django.test import override_settings

from config.celery import app as celery_app

# Derived from settings; docker-compose.yml's `-Q` flags are the one thing not visible here.
WORKER_QUEUES = {settings.CELERY_TASK_DEFAULT_QUEUE} | {
    route["queue"] for route in settings.CELERY_TASK_ROUTES.values()
}


def _drop_cached_broker() -> None:
    """Forget every connection Celery memoised against the previous URL: `app.amqp`,
    `app._pool`, and the result backend, cached in both `_backend_cache` and the
    thread-local (RedisBackend is not thread safe).
    """
    celery_app.__dict__.pop("amqp", None)
    celery_app._pool = None
    celery_app._backend_cache = None
    if hasattr(celery_app._local, "backend"):
        del celery_app._local.backend


def _resolved_queue(task_name: str) -> str:
    return celery_app.amqp.router.route({}, task_name)["queue"].name


def test_the_extraction_task_routes_to_the_worker_with_extractor_access():
    assert _resolved_queue("apps.documents.tasks.extract_pdf_text") == "extraction"


def _tasks_that_build_an_extractor() -> set[str]:
    """Every task in `apps.documents.tasks` that reaches for an Extractor, read from
    source so a new one is covered without editing a list (IR-240).
    """
    import inspect

    from apps.documents import tasks as document_tasks

    # Tasks reach `current_extractor` (IR-838) through helpers: resolve one level.
    extractor_helpers = {"current_extractor"} | {
        name
        for name, obj in vars(document_tasks).items()
        if inspect.isfunction(obj) and "current_extractor" in inspect.getsource(obj)
    }

    found = set()
    for name in dir(document_tasks):
        task = getattr(document_tasks, name)
        if not hasattr(task, "delay"):  # not a Celery task
            continue
        source = inspect.getsource(task.run)
        if any(helper in source for helper in extractor_helpers):
            found.add(task.name)
    return found


def test_every_task_that_calls_an_extractor_routes_to_the_worker_that_can_reach_it():
    """Only `celery-extraction` is built for the extractor (IR-240)."""
    extractor_tasks = _tasks_that_build_an_extractor()

    # Guards the discovery itself: if the helper silently matched nothing,
    # every assertion below would vacuously pass.
    assert extractor_tasks, "found no extractor tasks -- the discovery broke"

    for task_name in sorted(extractor_tasks):
        assert _resolved_queue(task_name) == "extraction", (
            f"{task_name} builds an extractor but is routed to "
            f"'{_resolved_queue(task_name)}', not the extraction worker"
        )


def test_the_embedding_task_routes_to_the_worker_with_vendor_access():
    assert _resolved_queue("apps.ai.tasks.embed_record") == "embedding"


def test_the_overview_generation_routes_to_a_compose_worker_with_vendor_access():
    assert _resolved_queue("apps.ai.tasks.generate_record_overview") == "embedding"


def test_a_task_with_no_special_dependency_routes_to_the_default_worker():
    """A new task without an explicit route must still land on a consumed queue."""
    assert _resolved_queue("apps.ai.tasks.chunk_extraction") == "default"
    assert _resolved_queue("apps.accounts.tasks.send_email_task") == "default"


def test_every_routed_queue_has_a_worker_subscribed_to_it():
    for task_name in (
        "apps.documents.tasks.extract_pdf_text",
        "apps.ai.tasks.embed_record",
        "apps.ai.tasks.chunk_extraction",
        "apps.ai.tasks.generate_record_overview",
    ):
        assert _resolved_queue(task_name) in WORKER_QUEUES


@pytest.mark.db_required
@pytest.mark.django_db
def test_a_dispatched_task_is_consumed_by_a_worker_listening_on_its_queue():
    """An in-process worker receives and runs a task published by name, without Redis.
    The extraction id does not exist, so no real data is touched.
    """
    from apps.ai.tasks import chunk_extraction

    # IR-199: conftest puts the memory broker in os.environ, which Celery reads
    # before settings. Remove it here so only the override can switch the broker.
    with mock.patch.dict(os.environ):
        for name in ("CELERY_BROKER_URL", "CELERY_RESULT_BACKEND"):
            os.environ.pop(name, None)
        assert celery_app.conf.broker_url != "memory://", (
            "the broker is memory:// without the override, so the check below "
            "would pass whatever override_settings does"
        )
        _dispatch_under_the_override(chunk_extraction)


def _dispatch_under_the_override(chunk_extraction) -> None:
    with override_settings(
        CELERY_BROKER_URL="memory://",
        CELERY_RESULT_BACKEND="cache+memory://",
        CELERY_TASK_ALWAYS_EAGER=False,
    ):
        _drop_cached_broker()

        # Asserted, never assumed (IR-196): a wrong override silently uses the real Redis.
        assert celery_app.conf.broker_url == "memory://"
        assert "Redis" not in type(celery_app.backend).__name__, (
            "the result backend is still Redis: the broker switched but "
            "result.get() would reconnect to it"
        )

        try:
            with start_worker(celery_app, queues=["default"], perform_ping_check=False):
                result = chunk_extraction.delay(999_999)
                assert result.get(timeout=10) is None  # ran, not left queued
        finally:
            _drop_cached_broker()
