"""Ragas's vendor calls, counted at the HTTP layer, capped and priced (IR-1427, ADR-079 §5).

Ragas itself is imported only when a grader is built (``requirements/evaluation.txt``).
"""

import asyncio
import hashlib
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
CALLS_PER_CASE = {"faithfulness": 2, "factual_correctness": 4, "context_recall": 1}
#: The two metrics ADR-079 §3 pairs with IRIS's grader.
PAIRED = ("faithfulness", "factual_correctness")
#: Run data policies that hold only proxy-corpus text (ADR-079 §5).
PROXY_POLICIES = ("proxy-corpus", "proxy-corpus-vendor-no-training")
LISTING_FAMILIES = ("F05",)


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


#: Status recorded for a request that got no HTTP response.
NO_RESPONSE = 0


def _usage(response) -> dict:
    try:
        body = json.loads(response.content)
    except ValueError:
        return {}
    return (body.get("usage") or {}) if isinstance(body, dict) else {}


class CallMeter:
    """An ``httpx2`` transport that counts, caps and records every request it forwards.

    Scoring is sequential: ``label`` names the metric call in flight.
    """

    def __init__(self, inner, *, cap: int):
        self.inner, self.cap = inner, cap
        self.sent, self.refused = 0, 0
        self.label = ""
        self.exchanges: list[Exchange] = []
        self.stop: tuple[type, str] | None = None
        self._lock = threading.Lock()

    def stopped(self) -> Exception | None:
        return self.stop[0](self.stop[1]) if self.stop else None

    def handle_request(self, request):
        with self._lock:
            if self.stop is None and self.sent >= self.cap:
                self.stop = (CallCapReached, f"call cap {self.cap} reached")
            if self.stop is not None:
                self.refused += 1
                raise self.stopped()
            self.sent += 1
            label = self.label
        status, usage = NO_RESPONSE, {}
        try:
            response = self.inner.handle_request(request)
            response.read()
            status = response.status_code
            usage = _usage(response) if status == 200 else {}
            return response
        finally:
            with self._lock:
                self.exchanges.append(Exchange(label, status, int(usage.get("prompt_tokens") or 0),
                                               int(usage.get("completion_tokens") or 0)))
                if status == 402:
                    self.stop = (KeyLimitReached, "the vendor reports the key out of credit")

    def close(self):
        self.inner.close()

    def statuses(self) -> dict:
        return dict(Counter(e.status for e in self.exchanges))

    def usage(self, label: str) -> dict:
        mine = [e for e in self.exchanges if e.label == label]
        return {"calls": len(mine), "prompt_tokens": sum(e.prompt_tokens for e in mine),
                "completion_tokens": sum(e.completion_tokens for e in mine),
                "statuses": dict(Counter(e.status for e in mine))}


def _no_telemetry():
    """Ragas posts a usage event per call unless told not to."""
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    from ragas import _analytics

    _analytics.do_not_track.cache_clear()
    if not _analytics.do_not_track():
        raise RuntimeError("Ragas telemetry could not be switched off")


def grader(*, model: str, api_key: str, base_url: str, meter: CallMeter, mode: str = "json",
           reasks: int | None = 1, sdk_retries: int | None = 2, max_tokens: int = 1024):
    """A Ragas LLM on its own key, whose every request goes through ``meter``.

    ``reasks``: instructor's re-asks after a schema-breaking reply. ``sdk_retries``:
    the SDK's retries on 408/409/429/5xx. ``None`` keeps the library default.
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
    """An upper bound on one Ragas call: every attempt billed at ``max_tokens`` out.

    Each reask resends the prompt, the refused reply and ``reask_tokens`` of error.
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
    if policy not in PROXY_POLICIES:
        raise ValueError(f"refusing a run whose data policy is {policy!r}, not proxy-corpus")
    access = aq.Access.from_dict(run["access"])
    rows = run["rows"][engine]
    cases, skipped = [], []
    for case in answer_set["cases"]:
        outcome = case["expect"]["outcome"]
        payload = aq.grader_payload(case, rows.get(case["id"]), access)
        reason = (f"expected outcome is {outcome}" if outcome != "answer"
                  else "a listing" if case["family"] in LISTING_FAMILIES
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


_INPUTS = {
    "faithfulness": lambda c: {"user_input": c.user_input, "response": c.response,
                               "retrieved_contexts": c.retrieved_contexts},
    "factual_correctness": lambda c: {"response": c.response, "reference": c.reference},
    "context_recall": lambda c: {"user_input": c.user_input, "reference": c.reference,
                                 "retrieved_contexts": c.retrieved_contexts},
}


def build_metrics(llm, metrics: Mapping[str, Mapping] | Sequence[str] = PAIRED):
    """Each named Ragas metric on ``llm``, with its settings (``factual_correctness``'s mode)."""
    from ragas.metrics.collections import ContextRecall, FactualCorrectness, Faithfulness

    classes = {"faithfulness": Faithfulness, "factual_correctness": FactualCorrectness,
               "context_recall": ContextRecall}
    settings = metrics if isinstance(metrics, Mapping) else {name: {} for name in metrics}
    return {name: (classes[name](llm=llm, **dict(kwargs)), _INPUTS[name])
            for name, kwargs in settings.items()}


def prompt_digest(built: Mapping) -> str:
    """SHA-256 of every prompt the metrics send: instruction, examples and output schema."""
    from ragas.prompt.metrics.base_prompt import BasePrompt

    described = {}
    for name, (metric, _) in sorted(built.items()):
        prompts = {attr: {"class": type(p).__qualname__, "instruction": p.instruction,
                          "language": p.language,
                          "examples": [[i.model_dump(), o.model_dump()] for i, o in p.examples],
                          "schema": p.output_model.model_json_schema()}
                   for attr, p in sorted(vars(metric).items()) if isinstance(p, BasePrompt)}
        params = {k: getattr(metric, k) for k in ("mode", "beta", "atomicity", "coverage")
                  if hasattr(metric, k)}
        described[name] = {"prompts": prompts, "params": params}
    return hashlib.sha256(json.dumps(described, sort_keys=True, ensure_ascii=False, default=str)
                          .encode("utf-8")).hexdigest()


def iter_scores(cases: Sequence[RagasCase], built: Mapping, meter: CallMeter):
    """Yield each case's scores, calls and tokens per metric, in turn.

    A metric that fails is recorded in ``errors``; the meter's stop ends the run.
    """
    for case in cases:
        result = {"id": case.id, "family": case.family, "scores": {}, "errors": {}, "calls": {},
                  "prompt_tokens": {}, "completion_tokens": {}, "statuses": {}}
        for name, (metric, inputs) in built.items():
            meter.label = f"{case.id}:{name}"
            try:
                result["scores"][name] = asyncio.run(metric.ascore(**inputs(case))).value
            except Exception as err:
                stop = meter.stopped()
                if stop is not None:
                    raise stop from err
                result["errors"][name] = f"{type(err).__name__}: {str(err)[:200]}"
            for key, amount in meter.usage(meter.label).items():
                result[key][name] = amount
        yield result


def score_cases(cases: Sequence[RagasCase], llm, meter: CallMeter,
                metrics: Sequence[str] = PAIRED) -> list[dict]:
    """Score each case in turn; stops at the meter's stop."""
    return list(iter_scores(cases, build_metrics(llm, metrics), meter))
