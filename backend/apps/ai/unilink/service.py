"""Analysing one author's text under the live access rules (IR-1455).

The jobs that run this (IR-1454) save the result and show the progress.
Published papers are the only similar projects so far; open proposals join
when their access rule exists (IR-1453).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Collection, Optional, Sequence

from django.contrib.auth import get_user_model

from apps.ai.admission import scope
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
) -> Analysis:
    """What ``work`` says and what it is missing, or `StepFailed`.

    ``similar`` are Records, numbered by their id. ``still_open`` is the caller's
    own condition, asked before every send. One ``run_key`` is one spending limit.
    """
    def allowed() -> bool:
        return _active_owner(owner_id) is not None and still_open()

    # Both before the first send: half an analysis is money for nothing.
    reader = _model(InferenceTask.UNILINK_READ, READ_STEP)
    finder = _model(InferenceTask.UNILINK_GAPS, GAPS_STEP)
    with scope.run(scope.new_run(run_key)):
        reading = read_work(work, reader, allowed=allowed)
        report = find_gaps(
            work, reading, similar=similar, llm=finder, allowed=allowed,
            may_open=lambda numbers: _sendable(owner_id, numbers),
        )
    return Analysis(reading, report)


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
