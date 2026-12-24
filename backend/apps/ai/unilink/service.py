"""Reading one text, and finding what it is missing, under the live access rules (IR-1455).

`analyse` is for an author's own text; the jobs that run it (IR-1454) save the
result. `profiles` uses the two steps below for proposals and papers. Only
published papers are sent as similar projects: ADR-081 lets an open Proposal be
matched, not used to analyse someone else's plan.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable, Collection, Iterator, Optional, Sequence

from django.contrib.auth import get_user_model

from apps.ai.admission import scope
from apps.ai.admission.ledger import worst_cost
from apps.ai.admission.limits import enforcing, read_limits
from apps.ai.answers.service import model_that_answered
from apps.ai.composition import composition_root
from apps.ai.grants.reads import research_records
from apps.ai.inference import InferenceTask
from apps.ai.providers.openai_compatible import LLMUnavailable
from apps.ai.providers.ports import LLMProvider
from core.enums import PUBLICLY_VISIBLE_STATUSES

from .formats import MODEL_UNAVAILABLE, StepFailed
from .gaps import GAPS_STEP, find_gaps
from .reading import STEP as READ_STEP, read_work
from .types import GapReport, Reading, SimilarProject, Work


@dataclass(frozen=True)
class Analysis:
    reading: Reading
    report: GapReport


def analyse(
    owner_id: int,
    work: Work,
    similar: Sequence[SimilarProject] = (),
    *,
    run_key: Optional[str] = None,
    still_open: Callable[[], bool] = lambda: True,
    usage: Optional[dict] = None,
) -> Analysis:
    """What the owner's ``work`` says and what it is missing, or `StepFailed`.

    ``similar`` are Records, numbered by their id. ``still_open`` is the caller's
    own condition, asked before every send.
    """
    return read_and_find_gaps(
        work, similar, run_key=run_key, usage=usage,
        allowed=lambda: _active_owner(owner_id) is not None and still_open(),
        may_open=lambda numbers: _sendable(owner_id, numbers),
    )


def read_and_find_gaps(
    work: Work,
    similar: Sequence[SimilarProject] = (),
    *,
    allowed: Callable[[], bool],
    may_open: Callable[[Collection[int]], Collection[int]] = lambda numbers: (),
    run_key: Optional[str] = None,
    usage: Optional[dict] = None,
) -> Analysis:
    """Both steps. One ``run_key`` is one spending limit, unless the caller opened a run.

    ``usage`` is filled with each step's model, tokens and cost. A call that
    failed reports nothing, so only the spending ledger knows the true charge.
    """
    # Both before the first send: half an analysis is money for nothing.
    reader = _model(InferenceTask.UNILINK_READ, READ_STEP)
    finder = _model(InferenceTask.UNILINK_GAPS, GAPS_STEP)
    with scope.run(scope.new_run(run_key)):
        with _metered(usage, READ_STEP, reader):
            reading = read_work(work, reader, allowed=allowed)
        with _metered(usage, GAPS_STEP, finder):
            report = find_gaps(
                work, reading, similar=similar, llm=finder, allowed=allowed, may_open=may_open)
    return Analysis(reading, report)


def read_only(
    work: Work, *, allowed: Callable[[], bool], run_key: Optional[str] = None, usage: Optional[dict] = None,
) -> Reading:
    """The first step alone, for a finished paper."""
    reader = _model(InferenceTask.UNILINK_READ, READ_STEP)
    with scope.run(scope.new_run(run_key)), _metered(usage, READ_STEP, reader):
        return read_work(work, reader, allowed=allowed)


@contextmanager
def _metered(usage: Optional[dict], step: str, llm: LLMProvider) -> Iterator[None]:
    with scope.observe_usage() as reports:
        try:
            yield
        finally:
            if usage is not None:
                usage[step] = {
                    "model": model_that_answered(llm) or "", "replies": len(reports),
                    "input_tokens": _total(report.input_tokens for report in reports),
                    "output_tokens": _total(report.output_tokens for report in reports),
                    "cost_usd": _total(_cost(report, llm) for report in reports),
                }


def _total(amounts):
    """``None`` when a reply didn't report it: unknown isn't free."""
    amounts = list(amounts)
    return None if None in amounts else sum(amounts)


def _cost(report: scope.AttemptUsage, llm: LLMProvider) -> Optional[float]:
    """The vendor's figure, else its tokens at our price."""
    if report.cost_usd is not None or not report.reported or not enforcing():
        return report.cost_usd
    limits = read_limits()
    model = report.model if report.model in limits.prices else getattr(llm, "model", "")
    micros = worst_cost(limits, (model,), report.input_tokens, report.output_tokens)
    return None if micros is None else micros / 1_000_000


def _model(task: InferenceTask, step: str) -> LLMProvider:
    try:
        return composition_root().llm_for(task)
    except LLMUnavailable as exc:
        raise StepFailed(step, MODEL_UNAVAILABLE) from exc


def _active_owner(owner_id: int):
    """Read again each time, so a deactivated account stops the next send."""
    return get_user_model().objects.filter(pk=owner_id, is_active=True).first()


def _sendable(owner_id: int, record_ids: Collection[int]) -> set[int]:
    """The published papers the owner may open and the AI may read, right now."""
    owner = _active_owner(owner_id)
    if owner is None or not record_ids:
        return set()
    permits = composition_root().vendor_permits()
    papers = research_records(owner).filter(
        pk__in=record_ids, pipeline_status__in=PUBLICLY_VISIBLE_STATUSES)
    return {paper.pk for paper in papers if permits(paper)}
