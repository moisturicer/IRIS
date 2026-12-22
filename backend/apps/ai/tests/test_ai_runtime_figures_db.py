"""A Figure from Django to the runtime's tools, on real PostgreSQL (IR-1440, ADR-049).

The runtime's tools under the restricted `iris_ai_runtime` login, their client,
and Django's own route, joined in process. Driven like `test_ai_runtime_research_db.py`.
"""

import asyncio
import base64
import sys
import uuid
from pathlib import Path

import httpx
import pytest
from django.db import connections
from rest_framework.test import APIClient

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from ai.research.figures import DjangoFigures, FiguresUnreachable  # noqa: E402

from apps.records.models import Record  # noqa: E402
from core.enums import PipelineStatus  # noqa: E402
from .corpus import make_user  # noqa: E402
from . import test_ai_runtime_runs_db as runs_db  # noqa: E402
from .test_ai_runtime_research_db import FLOOD, ask, paper, write_source  # noqa: E402
from .test_ai_runtime_runs_db import as_reader  # noqa: E402
from .test_runtime_figures import JPEG, SECRET, a_figure  # noqa: E402

api = runs_db.api
runtime = runs_db.runtime

pytestmark = [pytest.mark.db_required, pytest.mark.django_db(transaction=True)]


def _through_django(request: httpx.Request) -> httpx.Response:
    try:
        response = APIClient().get(request.url.path, headers={
            name: request.headers[name] for name in ("x-iris-service-secret", "x-iris-reader-grant")})
        return httpx.Response(response.status_code, content=response.content)
    finally:
        connections.close_all()


async def _bridge(request):
    return await asyncio.to_thread(_through_django, request)


@pytest.fixture
def research(api, runtime, settings, tmp_path):
    settings.AI_GATEWAY_SERVICE_SECRET = SECRET
    settings.MEDIA_ROOT = str(tmp_path)
    api[1]["dsn"] = runtime
    return api


def illustrated(title="Flood forecasting", **kw):
    record = paper(title, {4: [("Methods", FLOOD)]}, **kw)
    Record.objects.filter(pk=record.pk).update(manuscript_revision=uuid.uuid4())
    record.refresh_from_db()
    return record, a_figure(record)


def with_figures(script):
    async def scripted(tools):
        tools._tools.figures = DjangoFigures("http://backend:8000", "localhost", SECRET,
                                             transport=httpx.MockTransport(_bridge))
        return await script(tools)
    return scripted


async def changed(**fields):
    pk = fields.pop("pk")

    def update():
        try:
            Record.objects.filter(pk=pk).update(**fields)
        finally:
            connections.close_all()

    await asyncio.to_thread(update)


def test_a_reader_lists_and_opens_a_figure_and_the_turn_rests_on_its_source(research):
    reader = make_user("figure-reader@cit.edu")
    record, figure = illustrated()

    async def script(tools):
        named = await tools.resolve([], record_ids=[record.pk])
        handle = named.matches[0].records[0].handle
        await tools.list_figures(handle)
        await tools.view_figure(handle, figure.pk)
        await tools.figures_current({(record.pk, figure.pk), (record.pk, 10**9)})

    response, seen, grant = ask(research, reader, with_figures(script), key="figures-open")
    assert response.json()["state"] == "completed"
    (_, _), (_, listed), (_, opened), (_, current) = seen
    assert [(f.figure_id, f.page, f.caption) for f in listed.figures] == [
        (figure.pk, 7, "Figure 3. Accuracy by epoch")]
    assert base64.b64decode(opened.image.data) == JPEG and opened.image.ref == (record.pk, figure.pk)
    assert opened.dependencies == listed.dependencies and len(opened.dependencies) == 1
    assert current == {(record.pk, figure.pk)}
    assert "machine" not in repr(listed) + repr(opened)

    client, holder = research
    # The reader protocol is served only for the agent executor; the script stands in for it.
    holder["service"].executor.name = "agent"
    where = f"/api/v1/ai/runs/{response.json()['id']}"
    headers = {**as_reader(grant), "X-IRIS-Protocol": "runs-reader-1"}
    assert client.get(where, headers=headers).json()["sources_available"] is True
    # A replaced source withholds an answer that only looked at a figure, cited or not.
    write_source(record, {4: [("Methods", "a corrected method")]}, "2")
    assert client.get(where, headers=headers).json()["sources_available"] is False


@pytest.mark.parametrize("change", [
    {"ai_consent": False}, {"is_embargoed": True, "embargo_released_at": None},
    {"pipeline_status": PipelineStatus.DRAFT}, {"is_deleted": True}])
def test_access_lost_during_a_run_reads_like_a_figure_that_never_existed(research, change):
    reader = make_user("figure-lost@cit.edu")
    record, figure = illustrated()

    async def script(tools):
        named = await tools.resolve([], record_ids=[record.pk])
        handle = named.matches[0].records[0].handle
        await tools.view_figure(handle, 10**9)
        await changed(pk=record.pk, **change)
        await tools.view_figure(handle, figure.pk)
        await tools.list_figures(handle)
        await tools.view_figure("R" + "0" * 20, figure.pk)
        await tools.figures_current({(record.pk, figure.pk)})
        await tools.reopen_figure(record.pk, figure.pk)

    _, seen, _ = ask(research, reader, with_figures(script), key="figures-lost")
    (_, _), (_, never), (_, lost), (_, listed), (_, unknown), (_, current), (_, reopened) = seen
    assert (never.status, never.reason) == ("unavailable", "figure_unavailable")
    assert lost == never == listed == unknown
    assert current == frozenset() and reopened is None


def test_a_figure_of_a_replaced_manuscript_is_not_opened(research):
    reader = make_user("figure-replaced@cit.edu")
    record, figure = illustrated()

    async def script(tools):
        named = await tools.resolve([], record_ids=[record.pk])
        await changed(pk=record.pk, manuscript_revision=uuid.uuid4())
        await tools.view_figure(named.matches[0].records[0].handle, figure.pk)

    _, seen, _ = ask(research, reader, with_figures(script), key="figures-replaced")
    assert seen[-1][1].reason == "figure_unavailable"


def test_a_paper_chat_opens_no_other_papers_figure(research):
    reader = make_user("figure-scope@cit.edu")
    chosen, _ = illustrated()
    other, theirs = illustrated("Elsewhere")

    async def script(tools):
        await tools.figures_current({(other.pk, theirs.pk)})
        await tools.reopen_figure(other.pk, theirs.pk)

    _, seen, _ = ask(research, reader, with_figures(script), key="figures-scope", record_id=chosen.pk)
    assert [result for _, result in seen] == [frozenset(), None]


def test_without_a_route_to_django_every_figure_is_unavailable(research):
    reader = make_user("figure-unset@cit.edu")
    record, figure = illustrated()

    async def script(tools):
        named = await tools.resolve([], record_ids=[record.pk])
        await tools.view_figure(named.matches[0].records[0].handle, figure.pk)

    response, seen, _ = ask(research, reader, script, key="figures-unset")
    assert response.json()["state"] == "completed"
    assert seen[-1][1].reason == "figure_unavailable"


def test_django_answering_an_error_is_an_outage_not_a_missing_figure(research):
    reader = make_user("figure-outage@cit.edu")
    record, figure = illustrated()
    failed = []

    async def script(tools):
        tools._tools.figures = DjangoFigures("http://backend:8000", "localhost", SECRET,
                                             transport=httpx.MockTransport(lambda r: httpx.Response(502)))
        named = await tools.resolve([], record_ids=[record.pk])
        try:
            await tools.view_figure(named.matches[0].records[0].handle, figure.pk)
        except FiguresUnreachable as failure:
            failed.append(failure)

    response, _, _ = ask(research, reader, script, key="figures-outage")
    assert response.json()["state"] == "completed" and len(failed) == 1
