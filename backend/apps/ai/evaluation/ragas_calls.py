"""Ragas's vendor calls, counted at the HTTP layer, capped and priced (IR-1427, ADR-079 §5).

Ragas runs outside provider admission. Its spend is bounded by its own vendor
key's limit and by :class:`CallMeter`, which sees every attempt the SDK and
``instructor`` make, retries included, and refuses the one past the cap.

Ragas, ``instructor`` and the SDK's ``httpx2`` are imported only when a grader
is built: they come from ``requirements/evaluation.txt``, never production.
"""

import asyncio
import json
import os
import threading
from collections import Counter
from dataclasses import dataclass, field
from typing import Mapping, Sequence

from apps.ai.evaluation import answer_quality as aq

#: instructor's structured-output modes, as ``llm_factory(mode=...)`` takes them.
MODES = ("json", "json_schema", "tools", "md_json")
#: What each mode puts on the chat-completions wire (instructor's documented behaviour).
EXPECTED_WIRE = {"json": "response_format:json_object", "json_schema": "response_format:json_schema",
                 "tools": "tools", "md_json": "plain"}
#: Model calls one case costs per metric when nothing is retried (Ragas 0.4.4 source).
CALLS_PER_CASE = {"faithfulness": 2, "factual_correctness": 4}
PROXY_POLICY = "proxy-corpus"


class CallCapReached(Exception):
    """The run reached its approved call count; the next call was not sent."""


class KeyLimitReached(Exception):
    """The vendor refused the key as out of credit (HTTP 402); nothing more is sent."""


@dataclass
class Exchange:
    label: str
    status: int
    prompt_tokens: int
    completion_tokens: int


class CallMeter:
    """An ``httpx2`` transport that counts, caps and records every request it forwards."""

    def __init__(self, inner, *, cap: int):
        self.inner, self.cap = inner, cap
        self.sent, self.refused = 0, 0
        self.label = ""
        self.exchanges: list[Exchange] = []
        self.stop: Exception | None = None
        self._lock = threading.Lock()

    def handle_request(self, request):
        with self._lock:
            if self.stop is None and self.sent >= self.cap:
                self.stop = CallCapReached(f"call cap {self.cap} reached")
            if self.stop is not None:
                self.refused += 1
                raise self.stop
            self.sent += 1
        response = self.inner.handle_request(request)
        response.read()
        usage = {}
        if response.status_code == 200:
            usage = (json.loads(response.content) or {}).get("usage") or {}
        with self._lock:
            self.exchanges.append(Exchange(self.label, response.status_code,
                                           int(usage.get("prompt_tokens") or 0),
                                           int(usage.get("completion_tokens") or 0)))
            if response.status_code == 402:
                self.stop = KeyLimitReached("the vendor reports the key out of credit")
        return response

    def close(self):
        self.inner.close()

    def statuses(self) -> dict:
        return dict(Counter(e.status for e in self.exchanges))


def _no_telemetry():
    """Ragas posts a usage event per call unless told not to; it is told not to."""
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    from ragas import _analytics

    _analytics.do_not_track.cache_clear()
    assert _analytics.do_not_track()


def grader(*, model: str, api_key: str, base_url: str, meter: CallMeter, mode: str = "json",
           reasks: int | None = 1, sdk_retries: int | None = 0, max_tokens: int = 1024):
    """A Ragas LLM on its own key, whose every request goes through ``meter``.

    ``reasks`` is how often instructor asks again after a reply that breaks the
    schema; ``sdk_retries`` is the SDK's own retry on 408/409/429/5xx.
    ``None`` leaves either at its library default, which the spike measured.
    """
    _no_telemetry()
    import httpx2
    import instructor
    from openai import OpenAI
    from ragas.llms import llm_factory

    sdk = {} if sdk_retries is None else {"max_retries": sdk_retries}
    client = OpenAI(api_key=api_key, base_url=base_url, http_client=httpx2.Client(transport=meter),
                    **sdk)
    retry = {} if reasks is None else {"max_retries": reasks}
    return llm_factory(model, provider="openai", client=client,
                       mode=getattr(instructor.Mode, mode.upper()), max_tokens=max_tokens, **retry)


def worst_case_call_usd(prompt_tokens: int, *, max_tokens: int, attempts: int, sdk_retries: int,
                        reask_tokens: int, usd_per_m_in: float, usd_per_m_out: float) -> float:
    """One Ragas call at its worst: every attempt fills ``max_tokens`` and is refused.

    A reask resends the prompt plus the refused reply and instructor's error
    message (``reask_tokens``); each attempt may be sent ``1 + sdk_retries`` times.
    """
    micros = sum((prompt_tokens + k * (max_tokens + reask_tokens)) * usd_per_m_in
                 + max_tokens * usd_per_m_out for k in range(attempts))
    return micros * (1 + sdk_retries) / 1e6


def family_problems(*, answer: str, iris_grader: str, ragas_grader: str) -> list[str]:
    """ADR-079 §8: the Ragas grader shares a family with neither other model.

    A family is the vendor prefix of an OpenRouter-style id (``google/...``).
    """
    named = {"answering model": answer, "IRIS's grader": iris_grader, "Ragas grader": ragas_grader}
    bare = [f"{role} {model!r} names no vendor, so its family cannot be checked"
            for role, model in named.items() if "/" not in model]
    if bare:
        return bare
    mine = ragas_grader.split("/", 1)[0]
    return [f"the Ragas grader shares the {mine} family with the {role}"
            for role, model in (("answering model", answer), ("IRIS's grader", iris_grader))
            if model.split("/", 1)[0] == mine]


def wire_shape(body: Mapping) -> str:
    if body.get("tools"):
        return "tools"
    fmt = (body.get("response_format") or {}).get("type")
    return f"response_format:{fmt}" if fmt else "plain"


@dataclass
class RagasCase:
    id: str
    family: str
    user_input: str
    response: str
    retrieved_contexts: list[str]
    reference: str
    earlier_questions: list[str] = field(default_factory=list)


def case_inputs(answer_set: Mapping, run: Mapping, engine: str) -> tuple[list[RagasCase], list]:
    """Ragas inputs for each answered case of ``engine``, and each skip with its reason.

    Contexts are the cited passages the case's reader could read, filtered by
    :func:`answer_quality.grader_payload`, so no unreadable passage is ever sent.
    """
    policy = str(run.get("data_policy") or "")
    if not policy.startswith(PROXY_POLICY):
        raise ValueError(f"refusing a run whose data policy is {policy!r}, not proxy-corpus")
    access = aq.Access.from_dict(run["access"])
    rows = run["rows"][engine]
    cases, skipped = [], []
    for case in answer_set["cases"]:
        outcome = case["expect"]["outcome"]
        payload = aq.grader_payload(case, rows.get(case["id"]), access)
        reason = (f"expected outcome is {outcome}" if outcome != "answer"
                  else "no answer to grade" if payload is None
                  else "no readable citation" if not payload["citations"]
                  else "no reference" if not payload["reference"] else None)
        if reason:
            skipped.append({"id": case["id"], "reason": reason})
            continue
        cases.append(RagasCase(
            id=case["id"], family=case["family"], user_input=payload["question"],
            response=payload["answer"], reference=payload["reference"],
            retrieved_contexts=[c["passage"] for c in payload["citations"]],
            earlier_questions=payload["earlier_questions"]))
    return cases, skipped


def _metric(name: str, llm):
    from ragas.metrics.collections import FactualCorrectness, Faithfulness

    return Faithfulness(llm=llm) if name == "faithfulness" else FactualCorrectness(llm=llm)


def _score(metric, name: str, case: RagasCase):
    if name == "faithfulness":
        return metric.ascore(user_input=case.user_input, response=case.response,
                             retrieved_contexts=case.retrieved_contexts)
    return metric.ascore(response=case.response, reference=case.reference)


def score_cases(cases: Sequence[RagasCase], llm, meter: CallMeter,
                metrics: Sequence[str] = tuple(CALLS_PER_CASE)) -> list[dict]:
    """Score each case in turn, with calls and tokens per metric; stops at the meter's stop."""
    built = {name: _metric(name, llm) for name in metrics}
    results = []
    for case in cases:
        result = {"id": case.id, "family": case.family, "scores": {}, "calls": {},
                  "prompt_tokens": {}, "completion_tokens": {}, "statuses": {}}
        for name, metric in built.items():
            meter.label = f"{case.id}:{name}"
            try:
                value = asyncio.run(_score(metric, name, case)).value
            except Exception as err:
                if meter.stop is not None:
                    raise meter.stop from err
                raise
            mine = [e for e in meter.exchanges if e.label == meter.label]
            result["scores"][name] = value
            result["calls"][name] = len(mine)
            result["prompt_tokens"][name] = sum(e.prompt_tokens for e in mine)
            result["completion_tokens"][name] = sum(e.completion_tokens for e in mine)
            result["statuses"][name] = dict(Counter(e.status for e in mine))
        results.append(result)
    return results
