"""Every AI-runtime provider attempt admitted against the shared ledger (IR-725).

Real PostgreSQL, the restricted `iris_ai_runtime` login, Django's own
`ProviderCampaign`/`ProviderReservation` tables and the recording provider.
A deterministic provider proves the contract, never paid capacity.
"""

import asyncio
import json
import subprocess
import sys
import time
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import asyncpg
import httpx
import pytest
from django.db import connection
from django.utils import timezone

# First: it puts the repository root on sys.path.
from . import test_ai_runtime_runs_db as runs_db
from .test_ai_runtime_runs_db import service, session
from ai.admission import limits as ai_limits  # noqa: E402
from ai.admission.errors import AdmissionDenied  # noqa: E402
from ai.admission.ledger import Ledger, Request, Usage  # noqa: E402
from ai.admission.report import run_report  # noqa: E402
from ai.admission.scope import RunBinding, bound  # noqa: E402
from ai.admission.transport import AdmittedAgentProvider  # noqa: E402
from ai.agent.dialect import ChatCompletions  # noqa: E402
from ai.agent.executor import AgentExecutor  # noqa: E402
from ai.agent.protocol import (  # noqa: E402
    AgentRequest, ModelTurn, Pin, StopReason, ToolCall, ToolGroup, ToolResult, User,
)
from ai.domain.ports import TransientProviderError  # noqa: E402
from ai.infrastructure.recording_adapter import HANG, RecordingAgentProvider  # noqa: E402
from ai.infrastructure.agent_config import AgentProviderConfig  # noqa: E402
from ai.infrastructure.openai_adapter import OpenAICompatibleAgentProvider  # noqa: E402
from ai.runs import config as runs_config  # noqa: E402
from ai.runs.store import RunStore  # noqa: E402
from ai.research.tools import Source  # noqa: E402
from apps.ai.models.chunk import ChunkSet  # noqa: E402
from apps.ai.models.admission import ProviderCampaign, ProviderReservation
from .corpus import make_user  # noqa: E402
from .test_ai_runtime_research_db import paper  # noqa: E402
from .test_ai_runtime_context_contract import MILLION  # noqa: E402
from ai.agent.context import Capacity, FITS, Reserves  # noqa: E402

pytestmark = [pytest.mark.db_required, pytest.mark.django_db(transaction=True)]

runtime = runs_db.runtime

PIN = Pin(
    model="scripted-model", endpoint="scripted", adapter="recording", dialect=ChatCompletions.name,
    prompt_version="agent-direct-1", tool_version="none-1", public_version=runs_config.PROTOCOL,
    state_version=runs_config.SCHEMA, data_policy="no-training",
)
# A declared fixture capacity (IR-732).
CAPACITIES = {"scripted-model": MILLION}
# A completion cap of 100, AI_ADMISSION_MAX_OUTPUT_TOKENS below.
RESERVES = Reserves(output_tokens=60, reasoning_tokens=40, next_result_tokens=300, repair_tokens=100)
# Test bounds only; no production value is implied.
ADMISSION = dict(
    AI_ADMISSION_CAMPAIGN="ir725-test",
    AI_ADMISSION_CAMPAIGN_MAX_ATTEMPTS=100,
    AI_ADMISSION_CAMPAIGN_MAX_INPUT_TOKENS=1_000_000,
    AI_ADMISSION_CAMPAIGN_MAX_OUTPUT_TOKENS=1_000_000,
    AI_ADMISSION_CAMPAIGN_MAX_COST_USD=100,
    AI_ADMISSION_CAMPAIGN_MAX_ACTIVE_MINUTES=600,
    AI_ADMISSION_RESERVE_FRACTION=0.1,
    AI_ADMISSION_LANE_CONCURRENCY=json.dumps({"research": 4}),
    AI_ADMISSION_ACCOUNT_CONCURRENCY=4,
    AI_ADMISSION_PRICES=json.dumps({"scripted-model": {"input": 1.0, "output": 2.0}}),
    AI_ADMISSION_MAX_OUTPUT_TOKENS=100,
    AI_ADMISSION_LEASE_GRACE_SECONDS=5,
)


def run(coro):
    return asyncio.run(coro)


def reply(content="An answer.", prompt_tokens=9, completion_tokens=3):
    body = {"choices": [{"message": {"role": "assistant", "content": content},
                         "finish_reason": "stop"}]}
    if prompt_tokens is not None:
        body["usage"] = {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens}
    return body


def limits(**overrides):
    return ai_limits.read(SimpleNamespace(**{**ADMISSION, **overrides}))


def admitted(dsn, *responses, retries=0, **overrides):
    provider = RecordingAgentProvider(responses=list(responses), capacities=CAPACITIES)
    return provider, AdmittedAgentProvider(provider, Ledger(dsn, limits(**overrides)), retries=retries)


def answer_one(dsn, email, key, transport):
    """Submit one question and drain it through `transport`."""
    built = service(dsn, AgentExecutor(transport, PIN, RESERVES))
    grant = session(make_user(email))
    run_, _ = run(built.submit(grant, key=key, question="What did it find?",
                               conversation_id=None, base_revision=None))
    return grant, run(RunStore(dsn).status(grant, run_["id"]))


def test_an_answered_run_settles_one_ai_reservation_to_reported_usage(runtime):
    provider, transport = admitted(runtime, reply(prompt_tokens=9, completion_tokens=3))
    _, status = answer_one(runtime, "admit-one@cit.edu", "admit-one-0001", transport)

    assert status["state"] == "completed"
    [reservation] = ProviderReservation.objects.all()
    assert (reservation.owner, reservation.purpose, reservation.purpose_version) == (
        "ai", "answer", "agent-direct-1")
    assert (reservation.state, reservation.sent, reservation.usage_reported) == ("settled", True, True)
    assert (reservation.charge_input_tokens, reservation.charge_output_tokens) == (9, 3)
    # 9 x US$1/M + 3 x US$2/M = 15 micro-dollars.
    assert reservation.charge_cost_micros == 15
    assert reservation.lane == "research"
    assert reservation.run_key == f"airun:{status['id'].replace('-', '')}"
    # The cap reserved is the cap the request carried.
    assert provider.requests[0]["max_tokens"] == 100 == reservation.reserved_output_tokens
    campaign = ProviderCampaign.objects.get(key="ir725-test")
    assert (campaign.charged_attempts, campaign.charged_cost_micros) == (1, 15)


# --- Retries, timeouts and worker death --------------------------------------

def test_a_retry_is_a_second_admitted_attempt_within_the_same_allowance(runtime):
    provider, transport = admitted(
        runtime, TransientProviderError("vendor 503"), reply(prompt_tokens=9, completion_tokens=3),
        retries=1)
    _, status = answer_one(runtime, "admit-retry@cit.edu", "admit-retry-01", transport)

    assert status["state"] == "completed"
    assert len(provider.requests) == 2
    report = run(run_report(runtime, status["id"]))
    failed, answered = report["attempts"]
    # The failed send reported nothing, so it stays charged at its reservation.
    assert (failed["state"], failed["sent"], failed["usage_reported"]) == ("settled", True, False)
    assert failed["charge_input_tokens"] == failed["reserved_input_tokens"]
    assert failed["charge_cost_micros"] == failed["reserved_cost_micros"] > 0
    assert (answered["charge_input_tokens"], answered["charge_output_tokens"]) == (9, 3)
    assert report["charged"]["attempts"] == 2
    allowance = runs_db.LIMITS.allowance()
    assert report["remaining"]["attempts"] == allowance["max_attempts"] - 2
    assert report["remaining"]["cost_micros"] == (
        500_000 - failed["charge_cost_micros"] - answered["charge_cost_micros"])
    assert report["unreported"] == 1
    # The operator surface carries no prompt, question or answer.
    assert "What did it find?" not in json.dumps(report, default=str)


def test_an_unanswered_attempt_times_out_and_keeps_its_reservation(runtime):
    provider = RecordingAgentProvider(responses=[HANG], capacities=CAPACITIES)
    transport = AdmittedAgentProvider(provider, Ledger(runtime, limits()), timeout_seconds=0.5)
    _, status = answer_one(runtime, "admit-timeout@cit.edu", "admit-timeout1", transport)

    assert (status["state"], status["end_reason"]) == ("failed", "unavailable")
    [attempt] = run(run_report(runtime, status["id"]))["attempts"]
    assert (attempt["state"], attempt["sent"], attempt["usage_reported"]) == ("settled", True, False)
    assert attempt["charge_output_tokens"] == attempt["reserved_output_tokens"] == 100
    assert attempt["charge_cost_micros"] == attempt["reserved_cost_micros"]


def test_a_dead_workers_reservation_is_abandoned_at_its_full_charge(runtime):
    ledger = Ledger(runtime, limits(AI_ADMISSION_LEASE_GRACE_SECONDS=0))
    first = claimed(runtime, "admit-dead-1@cit.edu", "admit-dead-01")
    ticket = run(ledger.admit(request(timeout_seconds=0.2), first))
    # The worker dies: no settlement ever comes.
    time.sleep(0.5)
    second = claimed(runtime, "admit-dead-2@cit.edu", "admit-dead-02")
    run(ledger.admit(request(), second))

    dead = ProviderReservation.objects.get(pk=ticket.pk)
    assert dead.state == "abandoned"
    assert dead.charge_cost_micros == dead.reserved_cost_micros > 0
    assert dead.charge_attempts == 1


# --- Nothing is sent when admission or the guard refuses ----------------------

def refused(runtime, email, key, transport, provider):
    _, status = answer_one(runtime, email, key, transport)
    assert (status["state"], status["end_reason"]) == ("failed", "unavailable")
    assert provider.requests == []
    return status


def test_missing_limits_refuse_before_anything_is_sent(runtime):
    provider = RecordingAgentProvider(responses=[reply()], capacities=CAPACITIES)
    transport = AdmittedAgentProvider(provider, Ledger.from_settings(runtime, SimpleNamespace()))
    refused(runtime, "admit-unset@cit.edu", "admit-unset-1", transport, provider)
    assert not ProviderReservation.objects.exists()


def test_an_unadmitted_paid_provider_is_never_called(runtime):
    class Paid(RecordingAgentProvider):
        paid = True

    provider = Paid(responses=[reply()], capacities=CAPACITIES)
    refused(runtime, "admit-paid@cit.edu", "admit-paid-01", provider, provider)


def test_the_run_allowance_stops_further_retries(runtime):
    # LIMITS allows two attempts per run.
    provider, transport = admitted(
        runtime, *(TransientProviderError("503") for _ in range(3)), reply(), retries=5)
    _, status = answer_one(runtime, "admit-allow@cit.edu", "admit-allow-1", transport)

    assert (status["state"], status["end_reason"]) == ("failed", "unavailable")
    assert len(provider.requests) == 2
    assert run(run_report(runtime, status["id"]))["remaining"]["attempts"] == 0


def test_the_protected_reserve_is_not_spent(runtime):
    # Two attempts, half of them reserved: one spendable, and Django spent it.
    ProviderCampaign.objects.create(key="ir725-test", charged_attempts=1)
    provider, transport = admitted(runtime, reply(), AI_ADMISSION_CAMPAIGN_MAX_ATTEMPTS=2,
                                   AI_ADMISSION_RESERVE_FRACTION=0.5)
    refused(runtime, "admit-reserve@cit.edu", "admit-reserve", transport, provider)


def test_a_django_attempt_in_flight_holds_the_shared_lane(runtime):
    campaign = ProviderCampaign.objects.create(key="ir725-test")
    now = timezone.now()
    ProviderReservation.objects.create(
        campaign=campaign, lane="research", account="django-account", operation="llm",
        model="scripted-model", created_at=now, lease_expires_at=now + timedelta(minutes=5),
        reserved_input_tokens=1, reserved_output_tokens=1, reserved_cost_micros=1,
        reserved_active_ms=1, charge_input_tokens=1, charge_output_tokens=1,
        charge_cost_micros=1, charge_active_ms=1,
    )
    provider, transport = admitted(runtime, reply(),
                                   AI_ADMISSION_LANE_CONCURRENCY=json.dumps({"research": 1}))
    refused(runtime, "admit-lane@cit.edu", "admit-lane-01", transport, provider)


def sourced_request(source):
    return AgentRequest(pin=PIN, instructions="I", history=(
        User("Q?"), ModelTurn(items=(ToolGroup((ToolCall("c1", "search"),)),),
                              stop=StopReason.TOOLS),
        ToolResult("c1", '{"status":"ok","passages":[{"text":"Institutional passage"}]}',
                   frozenset({source})),
    ))


def test_any_paper_reaches_the_provider_with_no_send_time_check(runtime):
    # IR-996: no approval, origin, embargo or reader recheck happens at send time.
    record = paper("Institutional paper", {4: [("Methods", "Institutional passage.")]})
    chunk_set = ChunkSet.objects.get(record=record, is_active=True)
    source = Source(record.pk, chunk_set.pk, chunk_set.extraction_hash)
    provider, transport = admitted(runtime, reply())
    binding = claimed(runtime, "admit-any@cit.edu", "admit-any")
    with bound(binding):
        turn = run(transport.converse(sourced_request(source)))
    assert turn.text == "An answer." and turn.dependencies == {source}
    assert "Institutional passage" in json.dumps(provider.requests[0])
    assert ProviderReservation.objects.get().sent


def test_openrouter_payload_carries_its_routing_and_the_passage_whatever_its_data_policy(runtime):
    record = paper("Institutional paper", {4: [("Methods", "Institutional passage.")]})
    chunk_set = ChunkSet.objects.get(record=record, is_active=True)
    source = Source(record.pk, chunk_set.pk, chunk_set.extraction_hash)
    model, endpoint = "openai/gpt-6-luna:floor", "https://openrouter.ai/api/v1"
    routing = {"only": ["azure/us"], "allow_fallbacks": True}
    captured = []

    def respond(request):
        captured.append(json.loads(request.content))
        return httpx.Response(200, json=reply())

    provider = OpenAICompatibleAgentProvider(
        AgentProviderConfig(endpoint, "test-key", frozenset({model}), frozenset(),
                            "vendor-default", {model: MILLION}, routing),
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)))
    priced = limits(AI_ADMISSION_PRICES=json.dumps({model: {"input": 0.22, "output": 0.825}}))
    transport = AdmittedAgentProvider(provider, Ledger(runtime, priced))
    binding = claimed(runtime, "admit-openrouter@cit.edu", "admit-openrouter")
    request = replace(sourced_request(source), pin=replace(PIN, model=model, endpoint=endpoint,
                                                           adapter="openai-compatible",
                                                           data_policy="vendor-default"))
    with bound(binding):
        run(transport.converse(request))
    assert captured[0]["provider"] == routing
    assert "Institutional passage" in captured[0]["messages"][-1]["content"]


def test_redelivery_never_renews_the_run_allowance(runtime):
    ledger = Ledger(runtime, limits())
    first = claimed(runtime, "admit-redeliver@cit.edu", "admit-redeliver")
    run(ledger.admit(request(), first))
    # The worker's lease runs out; another worker claims the run under a new fence.
    with connection.cursor() as cursor:
        cursor.execute("UPDATE iris_ai.ask_run SET lease_expires_at = now() - interval '1 second'"
                       " WHERE id = %s", [first.run_id])
    claim = run(RunStore(runtime).claim(first.run_id, worker="w2", lease_seconds=30,
                                        executor="x", reserved_units=0))
    second = RunBinding(claim.run_id, claim.fence)
    assert second.fence > first.fence
    with pytest.raises(AdmissionDenied) as stale:
        run(ledger.admit(request(), first))
    assert stale.value.reason == "run_cancelled"
    # LIMITS allows two attempts; the first fence's attempt still counts.
    run(ledger.admit(request(), second))
    with pytest.raises(AdmissionDenied) as spent:
        run(ledger.admit(request(), second))
    assert spent.value.reason == "run_budget_exhausted"


def test_the_runtime_cannot_rewrite_a_reservation(runtime):
    binding = claimed(runtime, "admit-rewrite@cit.edu", "admit-rewrite")
    ticket = run(Ledger(runtime, limits()).admit(request(), binding))

    async def rewrite():
        conn = await asyncpg.connect(runtime)
        try:
            await conn.execute("UPDATE public.ai_providerreservation SET reserved_cost_micros = 0"
                               " WHERE id = $1", ticket.pk)
        finally:
            await conn.close()

    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        run(rewrite())


# --- Independent processes ---------------------------------------------------

def test_two_processes_racing_for_the_last_attempt_admit_exactly_one(runtime):
    # Four attempts, half reserved: two spendable, one already spent.
    settings = {**ADMISSION, "AI_ADMISSION_CAMPAIGN_MAX_ATTEMPTS": 4,
                "AI_ADMISSION_RESERVE_FRACTION": 0.5}
    first = claimed(runtime, "admit-race-0@cit.edu", "admit-race-00")
    run(Ledger(runtime, ai_limits.read(SimpleNamespace(**settings))).admit(request(), first))
    racers = [claimed(runtime, f"admit-race-{n}@cit.edu", f"admit-race-0{n}") for n in (1, 2)]

    outputs = race(runtime, [[str(b.run_id), str(b.fence), json.dumps(settings)] for b in racers])

    assert sorted(outputs) == ["admitted", "campaign_exhausted"]
    campaign = ProviderCampaign.objects.get(key="ir725-test")
    assert campaign.charged_attempts == 2 == ProviderReservation.objects.count()


# --- Helpers -----------------------------------------------------------------

class Quiet:
    async def notify(self):
        pass

    async def wait(self, timeout):
        pass


def claimed(dsn, email, key) -> RunBinding:
    """A run submitted and claimed, as a worker holds it."""
    built = service(dsn, notifier=Quiet())
    run_, _ = run(built.submit(session(make_user(email)), key=key, question="Q?",
                               conversation_id=None, base_revision=None))
    claim = run(built.store.claim(run_["id"], worker="w", lease_seconds=30, executor="x",
                                  reserved_units=0))
    return RunBinding(claim.run_id, claim.fence)


def request(**overrides):
    return Request(**{**dict(
        operation="llm", purpose="answer", purpose_version="test", lane="research",
        account="test-account", models=("scripted-model",), input_tokens=10, output_tokens=10,
    ), **overrides})


def race(dsn, commands):
    """Start every worker blocked on one lock, release them together, collect outputs."""
    loop = asyncio.new_event_loop()
    holder = loop.run_until_complete(asyncpg.connect(runs_db.admin_dsn()))
    try:
        loop.run_until_complete(holder.execute("SELECT pg_advisory_lock(725)"))
        procs = [subprocess.Popen(
            [sys.executable, "-m", "ai.tests.admission_race_worker", dsn, *cmd],
            cwd=runs_db.REPO, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) for cmd in commands]
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            waiting = loop.run_until_complete(holder.fetchval(
                "SELECT count(*) FROM pg_locks WHERE locktype = 'advisory'"
                " AND objid = 725 AND NOT granted"))
            if waiting == len(commands):
                break
            time.sleep(0.05)
        else:
            pytest.fail("racers never all reached the barrier")
        loop.run_until_complete(holder.execute("SELECT pg_advisory_unlock(725)"))
        outputs = []
        for proc in procs:
            out, err = proc.communicate(timeout=60)
            assert proc.returncode == 0, err
            outputs.append(out.strip())
        return outputs
    finally:
        loop.run_until_complete(holder.close())
        loop.close()


# --- Capacity is fitted before admission and never replaces it (IR-732) -------

def test_the_paid_reservation_stays_byte_based_while_occupancy_is_a_token_estimate(runtime):
    dense = Capacity(context_tokens=1_000_000, max_output_tokens=32_000, max_reasoning_tokens=None,
                     max_request_bytes=8_000_000, min_bytes_per_token=4.0, framing_tokens_per_message=0)
    provider = RecordingAgentProvider(responses=[reply()], capacities={"scripted-model": dense})
    executor = AgentExecutor(AdmittedAgentProvider(provider, Ledger(runtime, limits())), PIN, RESERVES)
    built = service(runtime, executor)
    grant = session(make_user("admit-capacity@cit.edu"))
    run_, _ = run(built.submit(grant, key="admit-capacity1", question="What did it find? " + "w" * 300,
                               conversation_id=None, base_revision=None))
    status = run(RunStore(runtime).status(grant, run_["id"]))

    assert status["state"] == "completed"
    [payload] = provider.requests
    sent = len(json.dumps(payload, default=str, ensure_ascii=False).encode("utf-8"))
    [attempt] = run(run_report(runtime, status["id"]))["attempts"]
    assert executor.capacity_status.request_bytes == sent
    assert attempt["reserved_input_tokens"] >= sent
    assert executor.capacity_status.occupancy_tokens * 4 < sent + 4


def test_a_request_that_fits_the_window_is_still_bounded_by_the_run_allowance(runtime):
    provider = RecordingAgentProvider(responses=[reply()], capacities=CAPACITIES)
    executor = AgentExecutor(AdmittedAgentProvider(provider, Ledger(runtime, limits())), PIN, RESERVES)
    built = service(runtime, executor)
    grant = session(make_user("admit-allowance@cit.edu"))
    # Its byte reservation exceeds the fixture allowance of 1,000 input tokens.
    run_, _ = run(built.submit(grant, key="admit-allowance1", question="Q? " + "w" * 1_000,
                               conversation_id=None, base_revision=None))
    status = run(RunStore(runtime).status(grant, run_["id"]))

    assert executor.capacity_status.outcome == FITS
    assert (status["state"], status["end_reason"]) == ("failed", "unavailable")
    assert provider.requests == []


def test_a_request_over_capacity_reserves_nothing_and_sends_nothing(runtime):
    tiny = Capacity(context_tokens=750, max_output_tokens=400, max_reasoning_tokens=None,
                    max_request_bytes=64_000, min_bytes_per_token=1.0, framing_tokens_per_message=4)
    provider = RecordingAgentProvider(responses=[reply()], capacities={"scripted-model": tiny})
    transport = AdmittedAgentProvider(provider, Ledger(runtime, limits()))
    refused(runtime, "admit-overcap@cit.edu", "admit-overcap1", transport, provider)
    assert not ProviderReservation.objects.exists()


def test_admission_refuses_a_fitted_output_cap_above_its_limit_rather_than_lowering_it(runtime):
    provider = RecordingAgentProvider(responses=[reply()], capacities=CAPACITIES)
    transport = AdmittedAgentProvider(provider, Ledger(runtime, limits(AI_ADMISSION_MAX_OUTPUT_TOKENS=50)))
    refused(runtime, "admit-outcap@cit.edu", "admit-outcap1", transport, provider)
    assert not ProviderReservation.objects.exists()


# --- A long prompt's price (IR-1447) ------------------------------------------

TIERED = json.dumps({"scripted-model": {
    "input": 0.1, "output": 0.5, "long_prompt": {"from_tokens": 100_000, "input": 0.5, "output": 2.5}}})


@pytest.mark.parametrize("reported, charged", [
    ((101_400, 8_000), 70_700),  # the vendor counted a long prompt: its real price
    ((71_043, 1_000), 7_605),    # long only in bytes: charged as the short prompt it was
])
def test_a_long_prompt_reserves_its_real_price_and_a_takeover_keeps_the_charge(runtime, reported, charged):
    ledger = Ledger(runtime, limits(AI_ADMISSION_PRICES=TIERED))
    binding = claimed(runtime, "admit-long@cit.edu", "admit-long-01")
    with connection.cursor() as cursor:
        cursor.execute("""UPDATE iris_ai.ask_run SET allowance = allowance
                          || '{"max_input_tokens": 700000, "max_output_tokens": 100000}'::jsonb""")
    ticket = run(ledger.admit(request(input_tokens=253_500, output_tokens=8_000), binding))
    reservation = ProviderReservation.objects.get(pk=ticket.pk)
    assert reservation.reserved_cost_micros == 146_750

    run(ticket.settle(Usage(sent=True, input_tokens=reported[0], output_tokens=reported[1],
                            model="scripted-model")))
    reservation.refresh_from_db()
    assert reservation.charge_cost_micros == charged

    # The next worker is told the cost, not only the tokens, so it is not repriced.
    with connection.cursor() as cursor:
        cursor.execute("UPDATE iris_ai.ask_run SET lease_expires_at = now() - interval '1 second'")
    claim = run(RunStore(runtime).claim(binding.run_id, worker="w2", lease_seconds=30, executor="x",
                                        reserved_units=0))
    assert claim.spent["cost_micros"] == charged
