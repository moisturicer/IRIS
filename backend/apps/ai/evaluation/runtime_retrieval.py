"""Measure the search readers use: the AI runtime's `hybrid_search` (IR-1433, ADR-079 §12).

Each question is one AI-runtime run, admitted under a Django-issued reader
grant and executed on the worker's own path (`RunService.execute`), so the
search reads under the runtime login and the reader's grant exactly as it does
for a reader. The run's executor is `SearchProbe`: one `hybrid_search` with the
agent's default limit and no filters, then the run ends `unavailable`, so no
Turn is written, and its Conversation is deleted.

Scoring is the Django harness's own `_outcome`, so the measures and the run
file are `eval_retrieval`'s. The ranked list is the readable rows before
selection; the final set is what the tool hands the agent.
"""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .harness import _outcome as score_question
from .harness import _resolve_scopes
from .labels import QuestionSet
from .report import RUN_SCHEMA, EvalReport, RunConfig

REPO = Path(__file__).resolve().parents[4]
ENTRY_POINT = "ResearchTools.hybrid_search"
#: The agent's `search` tool default (ai/agent/tools.py).
DEFAULT_LIMIT = 10
#: Signal states that are a configuration, not a failure.
_HEALTHY = ("ok", "off", "provider_gated")


class HarnessError(Exception):
    pass


def _runtime():
    """The `ai` package, from this checkout; the backend image does not hold it."""
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    try:
        import ai.runs.service  # noqa: F401
    except ImportError as exc:
        raise HarnessError(
            f"the AI runtime package is not importable ({exc}): run from a checkout "
            "that holds ai/, with ai/requirements.txt installed") from None


@dataclass(frozen=True)
class Seen:
    """A passage in the shape the labels match against."""

    record_id: int
    record_title: str
    content: str
    source_page: Optional[int]
    chunk_id: Optional[int] = None
    regions: tuple = ()


class SearchProbe:
    """An executor that searches once and keeps what it saw, by run id."""

    name = "retrieval-harness"
    version = "1"
    reserved_units = 0

    def __init__(self, limit: int = DEFAULT_LIMIT):
        self.limit = limit
        self.seen: dict[str, tuple[list, Any]] = {}

    async def answer(self, question, tools):
        from ai.runs.executor import Unavailable

        ranked: list = []
        result = await tools.hybrid_search(question, self.limit, {}, on_ranked=ranked.extend)
        self.seen[str(tools.run_id)] = ([_row(r) for r in ranked], result)
        raise Unavailable("measured")


def _row(row) -> Seen:
    return Seen(row["record_id"], row["title"], row["content"], row["source_page"], row["id"])


def service_for(base, probe: Optional[SearchProbe] = None, **providers):
    """`base`'s store, limits and search providers, answering with `probe`."""
    _runtime()
    from ai.runs.dispatch import PollingNotifier
    from ai.runs.service import RunService

    kept = {"embedding_provider": base.embedding_provider, "embedding_ledger": base.embedding_ledger,
            "reranker": base.reranker, **providers}
    return RunService(base.store, base.cfg, probe or SearchProbe(), PollingNotifier(), **kept)


def runtime_service(probe: SearchProbe):
    """The worker's configuration from RUNS_* and VOYAGE_* settings, answering with `probe`."""
    _runtime()
    from ai.infrastructure.settings import settings
    from ai.runs import agent_profile
    from ai.runs import config as runs_config
    from ai.runs.dispatch import PollingNotifier
    from ai.runs.service import RunService
    from ai.runs.store import RunStore
    from ai.runs.worker import search_providers

    try:
        cfg = runs_config.read(settings)
        profile = agent_profile.selected(settings)
    except runs_config.RunsUnavailable as refused:
        raise HarnessError(f"runs are not configured: {refused}") from None
    return RunService(RunStore(cfg.database_url), cfg, probe, PollingNotifier(),
                      **search_providers(settings, cfg.database_url, profile))


def runtime_settings(service) -> dict[str, Any]:
    """What fixes the search being measured, for the run file."""
    from ai.research import tools as research
    from ai.research.selection import Policy
    from ai.runs import config as runs_config

    probe = service.executor
    provider = service.embedding_provider
    return {
        "entry_point": ENTRY_POINT,
        "search_limit": probe.limit,
        "filters": {},
        "max_search_limit": research.SEARCH_LIMIT,
        "candidates_per_signal": research.CANDIDATES,
        "paper_first_records": research.PAPER_FIRST_RECORDS,
        "selection": asdict(getattr(service.cfg, "selection", None) or Policy()),
        "query_vector_cache": bool(getattr(service.cfg, "query_vector_cache", False)),
        "embedding_model": getattr(provider, "model", None),
        "embedding_dimensions": getattr(provider, "dimensions", None),
        "rerank_model": getattr(service.reranker, "model", None),
        "protocol": runs_config.PROTOCOL,
        "schema": runs_config.SCHEMA,
        "executor": {"name": probe.name, "version": probe.version},
    }


@dataclass(frozen=True)
class RuntimeRunConfig(RunConfig):
    """A runtime run's configuration: Django's techniques do not apply to it."""

    runtime: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        del data["techniques"]
        return {**data, "label": self.label}

    def techniques_line(self) -> str:
        return "not Django's: the runtime's own settings are in the run file"


def refuse_regions(question_set: QuestionSet) -> None:
    """Runtime passages carry no regions, so a region label could only score zero."""
    labelled = [q.id for q in question_set.questions for label in q.expected if label.region is not None]
    if labelled:
        raise HarnessError(
            f"{len(labelled)} label(s) name a region ({', '.join(sorted(set(labelled)))}); "
            "runtime passages carry no regions, so they cannot be scored here")


async def _search(service, grant: str, question: str):
    """One run for `question`: (ranked rows, tool result). Its Conversation is deleted after."""
    status, _ = await service.submit(grant, key=f"retrieval-harness-{uuid.uuid4().hex}",
                                     question=question, conversation_id=None, base_revision=None)
    run_id, seen = str(status["id"]), service.executor.seen
    try:
        while run_id not in seen and await service.run_next():
            pass
    finally:
        await service.store.delete_conversation(grant, status["conversation_id"])
    if run_id not in seen:
        raise HarnessError(f"run {run_id} ended without searching")
    return seen.pop(run_id)


def _final(result) -> list[Seen]:
    titles = {r.record_id: r.title for r in result.records}
    return [Seen(p.record_id, titles.get(p.record_id, ""), p.text, p.page) for p in result.passages]


def _rank_of(passage: Seen, ranked: list[Seen]) -> Optional[int]:
    return next((n for n, r in enumerate(ranked, 1)
                 if r.record_id == passage.record_id and r.content == passage.content), None)


def _signals(result) -> dict[str, str]:
    if result.status == "unavailable":
        return {"unavailable": result.reason or "unknown"}
    return dict(result.signals)


def measure(service, question_set: QuestionSet, *, user,
            provenance: Optional[dict[str, Any]] = None) -> EvalReport:
    """Every question through the runtime search, as `user`; one EvalReport."""
    from apps.ai.grants import issue

    refuse_regions(question_set)
    scopes = _resolve_scopes(question_set)
    settings = runtime_settings(service)
    k = service.executor.limit
    outcomes, refusals, modes = [], [], set()
    for question in (*question_set.scored, *question_set.unanswerable):
        record = scopes.get(question.scope_record)
        grant = issue.reader_session_grant(user, record.pk if record is not None else None).token
        ranked, result = asyncio.run(_search(service, grant, question.question))
        final, signals = _final(result), _signals(result)
        mode = "+".join(name for name, state in signals.items() if state == "ok") or None
        if mode:
            modes.add(mode)
        outcome = score_question(
            question, ranked[:k], final, k=k,
            degraded=any(state not in _HEALTHY for state in signals.values()),
            mode=mode, expects_refusal=question.unanswerable, scope_record=question.scope_record,
        )
        outcome = replace(
            outcome,
            ranked=tuple({"rank": n, "chunk_id": r.chunk_id, "record_id": r.record_id, "page": r.source_page}
                         for n, r in enumerate(ranked, 1)),
            final=tuple({"record_id": p.record_id, "page": p.source_page, "rank": _rank_of(p, ranked),
                         "section_mate": mate.section_mate}
                        for p, mate in zip(final, result.passages)),
            signals=signals,
        )
        (refusals if question.unanswerable else outcomes).append(outcome)

    config = RuntimeRunConfig(
        name="runtime-hybrid-search", reranking=service.reranker is not None,
        retrieval_limit=k, max_sources=k, runtime=settings,
    )
    return EvalReport(
        question_set=question_set, config=config, outcomes=tuple(outcomes), refusals=tuple(refusals),
        provenance={
            "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "retrieval_modes": sorted(modes),
            "retrieved_as": user.email,
            **(provenance or {}),
        },
    )


def write_run_file(reports, out_dir, name: str) -> Path:
    """A run file `load_run_file` reads, like `eval_retrieval`'s."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in name).strip("-") or "run"
    path = out_dir / f"{stamp}-runtime-{safe}.json"
    path.write_text(json.dumps({
        "schema": RUN_SCHEMA,
        "runs": [report.as_dict() for report in reports],
        "baseline": reports[0].config.label,
    }, indent=2), encoding="utf-8")
    return path
