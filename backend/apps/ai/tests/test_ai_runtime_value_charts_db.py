"""A checked table's values are stored, reopened and withheld with their answer, on real PostgreSQL (IR-1449)."""

import dataclasses

import pytest

from . import test_ai_runtime_agent_loop_db as loop_db
from . import test_ai_runtime_runs_db as runs_db
from .test_ai_runtime_context_contract import RESERVES
from .test_ai_runtime_research_db import paper
from .test_ai_runtime_runs_db import as_reader, submit
from ai.agent.executor import AgentExecutor  # noqa: E402
from ai.runs import config as runs_config  # noqa: E402
from ai.runs.service import RunService  # noqa: E402
from ai.runs.store import RunStore  # noqa: E402
from apps.ai.grants import issue  # noqa: E402
from apps.records.models import Record  # noqa: E402
from core.enums import PipelineStatus  # noqa: E402
from .corpus import make_user  # noqa: E402

pytestmark = [pytest.mark.db_required, pytest.mark.django_db(transaction=True)]

runtime = runs_db.runtime
api = runs_db.api

PIN_20 = dataclasses.replace(loop_db.PIN, prompt_version="agent-research-20", tool_version="research-16")
SPEEDUPS = "flood forecasting ran 1.31× faster than GaugeOne, 1.47× than GaugeTwo and 3.30× than DamWatch"


def service(dsn, provider):
    cfg = runs_config.RunsConfig(database_url=dsn, executor="deterministic", limits=loop_db.LIMITS,
                                 dispatch=runs_db.DISPATCH)
    built = RunService(RunStore(dsn), cfg, AgentExecutor(provider, PIN_20, RESERVES, profiles=loop_db.PROFILES),
                       runs_db.Drain())
    built.notifier.service = built
    return built


def table(payload):
    [passage] = loop_db.last_result(payload)["passages"]
    cite = f"[{passage['passage']}]"
    return loop_db.reply("<!-- chart only -->\n| System | Speedup |\n|---|---|\n" + "\n".join(
        f"| {name} {cite} | {value}× |" for name, value in
        (("GaugeOne", "1.31"), ("GaugeTwo", "1.47"), ("DamWatch", "3.30"))))


def test_a_chart_is_stored_with_its_turn_and_withheld_once_its_paper_is_not_readable(api, runtime):
    client, holder = api
    flood = paper("Flood forecasting", {9: [("Results", SPEEDUPS)]})
    grant = issue.reader_session_grant(make_user("value-chart@cit.edu")).token
    holder["service"] = service(runtime, loop_db.recording(
        loop_db.tools(loop_db.call("s", "search", query="flood")), table))
    asked = submit(client, grant, "value-chart", "Only a chart of the speedups, please").json()
    assert asked["state"] == "completed", asked

    url = f"/api/v1/ai/conversations/{asked['conversation_id']}"
    headers = {**as_reader(grant), "X-IRIS-Protocol": "runs-reader-1"}
    turn = client.get(url, headers=headers).json()["turns"][0]
    [chart] = [f for f in turn["facts"] if f["kind"] == "stated_values"]
    assert chart == {
        "kind": "stated_values", "row_name": "System", "columns": ["Speedup"], "unit": "×", "chart_only": True,
        "rows": [{"label": "GaugeOne", "values": ["1.31"], "citations": [1]},
                 {"label": "GaugeTwo", "values": ["1.47"], "citations": [1]},
                 {"label": "DamWatch", "values": ["3.30"], "citations": [1]}]}
    # The stored answer keeps the table the chart may stand in for.
    assert "| GaugeOne [1] | 1.31× |" in turn["answer"] and "chart only" not in turn["answer"]

    Record.objects.filter(pk=flood.pk).update(pipeline_status=PipelineStatus.DRAFT)
    withheld = client.get(url, headers=headers).json()["turns"][0]
    assert withheld["facts"] == [] and "GaugeOne" not in str(withheld)
