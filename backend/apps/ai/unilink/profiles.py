"""Saved readings that matching compares (IR-1455, ADR-081).

An open Proposal's title and abstract give its offers and needs. A published
paper's text gives its open ends, such as future work. Each text is read once:
a new reading replaces the old one, and unchanged text is skipped.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta
from enum import Enum
from typing import Iterator, Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.ai.admission import scope
from apps.ai.admission.limits import enforcing, read_limits
from apps.ai.composition import composition_root
from apps.ai.models import ChunkSet, UniLinkSubmission
from apps.ai.models.unilink import ProfileItem, StepState, WorkProfile
from apps.ai.overview.assembly import whole_paper
from apps.ai.policy import decision_for_proposal
from apps.records.models import Record
from core.enums import PUBLICLY_VISIBLE_STATUSES

from .formats import BUSY, MODEL_UNAVAILABLE, NO_LONGER_ALLOWED, StepFailed
from .prompts import PROMPT_VERSION
from .reading import STEP as READ_STEP, split_sections
from .service import Analysis, read_and_find_gaps, read_only
from .types import Reading, Work

logger = logging.getLogger(__name__)

#: `WorkProfile`'s column for each kind of text.
PROPOSAL = "proposal"
PAPER = "paper"

#: A reading that sent nothing for this long lost its worker. One call waits
#: at most `LLM_TIMEOUT_SECONDS` (two minutes).
CLAIM_TIMEOUT = timedelta(minutes=10)
UNEXPECTED = "unexpected_error"
#: A finished submission whose Proposal has been read again since.
OUT_OF_DATE = "out_of_date"
TOO_LONG = "too_long"


@dataclass(frozen=True)
class Source:
    """One text the AI may read now."""

    record_id: int
    subject: str
    work: Work

    @property
    def text_hash(self) -> str:
        return self.work.text_hash

    @property
    def calls(self) -> int:
        """Model calls to read it, if no reply is asked for twice."""
        sections = len(split_sections(self.work.text))
        return 2 * sections + 1 if self.subject == PROPOSAL else sections

    @property
    def too_long(self) -> bool:
        """It would spend its run's allowance and still not be finished."""
        if not enforcing():
            return False
        run = scope.current_run()
        return self.calls > ((run and run.ceiling) or read_limits().run).attempts

    def saved(self):
        """Every stored reading of this Record, of any version of its text."""
        return WorkProfile.objects.filter(**{f"{self.subject}_id": self.record_id})


class Outcome(Enum):
    SAVED = "saved"
    UNCHANGED = "unchanged"
    IN_PROGRESS = "in_progress"
    NOT_ALLOWED = "not_allowed"
    FAILED = "failed"


@dataclass(frozen=True)
class Result:
    outcome: Outcome
    reason: str = ""

    @property
    def try_later(self) -> bool:
        return self.reason in (BUSY, MODEL_UNAVAILABLE)


# -- what may be read ----------------------------------------------------------


def allowed_as(record: Record) -> Optional[str]:
    """Whether the AI may read ``record`` now, and as which kind of text."""
    if decision_for_proposal(record).allowed:
        return PROPOSAL
    if record.pipeline_status in PUBLICLY_VISIBLE_STATUSES and composition_root().vendor_permits()(record):
        return PAPER
    return None


def source_of(record_id: int) -> Optional[Source]:
    """The text as it is now, or ``None`` if it may not be read or is empty."""
    record = Record.objects.select_related("record_type").filter(pk=record_id).first()
    subject = allowed_as(record) if record else None
    if subject is None:
        return None
    text = (record.abstract or "").strip() if subject == PROPOSAL else _paper_text(record)
    return Source(record.pk, subject, Work(record.title, text).without_emails()) if text else None


def _paper_text(record: Record) -> str:
    chunk_set = ChunkSet.objects.filter(record=record, is_active=True).select_related("record").first()
    return "\n\n".join(chunk.content for chunk in whole_paper(chunk_set)) if chunk_set else ""


def is_read(source: Source) -> bool:
    return source.saved().filter(
        text_hash=source.text_hash, state=StepState.DONE, prompt_version=str(PROMPT_VERSION)).exists()


# -- when ----------------------------------------------------------------------


def queue_on_commit(record_id: int) -> None:
    """Read this Record once the transaction commits, if the rule allows it by then.

    ``robust``: a broker outage must not fail the act that opened it. The
    `build_unilink_profiles` command picks up anything missed.
    """
    if settings.AI_UNILINK_ENABLED:
        transaction.on_commit(lambda: _queue(record_id), robust=True)


def _queue(record_id: int) -> None:
    from apps.ai.tasks import build_work_profile

    record = Record.objects.select_related("record_type").filter(pk=record_id).first()
    if record and allowed_as(record):
        build_work_profile.delay(record_id)


# -- one reading ---------------------------------------------------------------


def build(record_id: int) -> Result:
    """Read one Record's text and save what it says. Safe to repeat."""
    if not settings.AI_UNILINK_ENABLED:
        return Result(Outcome.NOT_ALLOWED)
    with transaction.atomic():
        # Two jobs for one Record would otherwise both pay to read it.
        Record.objects.select_for_update().filter(pk=record_id).first()
        source = source_of(record_id)
        if source is None:
            return Result(Outcome.NOT_ALLOWED)
        if is_read(source):
            return Result(Outcome.UNCHANGED)
        if _being_read(source):
            return Result(Outcome.IN_PROGRESS)
        if source.too_long:
            return Result(Outcome.FAILED, TOO_LONG)
        # Quotes from an older text go now, even if this reading fails.
        if source.saved().delete()[0] and source.subject == PROPOSAL:
            UniLinkSubmission.objects.filter(proposal_id=record_id, state=UniLinkSubmission.State.DONE).update(
                state=UniLinkSubmission.State.FAILED, reason=OUT_OF_DATE, updated_at=timezone.now())
        profile = WorkProfile.objects.create(
            **{f"{source.subject}_id": record_id}, text_hash=source.text_hash,
            prompt_version=str(PROMPT_VERSION), state=StepState.RUNNING,
        )

    def allowed() -> bool:
        """Asked before every send: the rule, the same text, and still our turn."""
        alive = WorkProfile.objects.filter(pk=profile.pk).update(updated_at=timezone.now())
        return bool(alive) and source_of(record_id) == source

    usage: dict = {}
    asked = {"allowed": allowed, "run_key": f"unilink-profile:{profile.pk}", "usage": usage}
    try:
        if source.subject == PROPOSAL:
            analysis = read_and_find_gaps(source.work, **asked)
            reading, items = analysis.reading, list(offers_and_needs(analysis))
        else:
            reading = read_only(source.work, **asked)
            items = list(_open_ends(reading))
        return _save(profile, reading, items, usage, allowed)
    except StepFailed as exc:
        return _failed(profile, exc.reason, usage)
    except Exception:
        _failed(profile, UNEXPECTED, usage)
        raise


def _being_read(source: Source) -> bool:
    return source.saved().filter(
        text_hash=source.text_hash, state=StepState.RUNNING, updated_at__gt=timezone.now() - CLAIM_TIMEOUT,
    ).exists()


def _save(profile: WorkProfile, reading: Reading, items: list[ProfileItem], usage: dict, allowed) -> Result:
    with transaction.atomic():
        Record.objects.select_for_update().filter(pk=profile.proposal_id or profile.paper_id).first()
        if not allowed():
            raise StepFailed(READ_STEP, NO_LONGER_ALLOWED)
        save_items(profile, items)
        profile.problem = reading.problem_plain
        profile.model_name = usage[READ_STEP]["model"][:100]
        profile.usage = usage
        profile.state = StepState.DONE
        profile.save()
    return Result(Outcome.SAVED)


def _failed(profile: WorkProfile, reason: str, usage: dict) -> Result:
    if reason == NO_LONGER_ALLOWED:
        # It closed or changed part way: keep nothing (ADR-081 §9).
        WorkProfile.objects.filter(pk=profile.pk).delete()
        return Result(Outcome.NOT_ALLOWED, reason)
    logger.warning("UniLink could not read record %s: %s", profile.proposal_id or profile.paper_id, reason)
    WorkProfile.objects.filter(pk=profile.pk).update(
        state=StepState.FAILED, reason=reason, usage=usage, updated_at=timezone.now())
    return Result(Outcome.FAILED, reason)


# -- what is saved -------------------------------------------------------------


def save_items(profile: WorkProfile, items: list[ProfileItem]) -> None:
    for position, item in enumerate(items):
        item.profile, item.position = profile, position
    ProfileItem.objects.bulk_create(items)


def offers_and_needs(analysis: Analysis) -> Iterator[ProfileItem]:
    """Guesses go in "More to consider", for the Proposal's own owners only."""
    kind, section, found_by = ProfileItem.Kind, ProfileItem.Section, ProfileItem.FoundBy
    for offer in analysis.reading.offers:
        yield ProfileItem(kind=kind.OFFER, section=section.MAIN, found_by=found_by.STATED,
                          type=offer.type.value, text=offer.what, quote=offer.quote)
    for gap in analysis.report.gaps:
        yield ProfileItem(
            kind=kind.NEED, section=section.MAIN, found_by=gap.found_by.value, type=gap.type.value,
            text=gap.what, quote=gap.quote, plain=gap.plain, question=gap.question,
            ideal_offer=gap.ideal_offer, importance=gap.importance.value, seen_in=list(gap.seen_in),
        )
    for offer in analysis.reading.likely_offers:
        yield ProfileItem(kind=kind.OFFER, section=section.MORE, found_by=found_by.LIKELY,
                          type=offer.type.value, text=offer.what, quote=offer.quote)
    for idea in analysis.report.more_to_consider:
        yield ProfileItem(
            kind=kind.NEED, section=section.MORE, found_by=idea.found_by.value,
            type=idea.type.value if idea.type else "", text=idea.what, quote=idea.quote or "",
            question=idea.question, seen_in=list(idea.seen_in),
        )


def _open_ends(reading: Reading) -> Iterator[ProfileItem]:
    """A paper's offers aren't kept: a paper never fills a need (ADR-082 §1)."""
    for end in reading.open_ends:
        yield ProfileItem(
            kind=ProfileItem.Kind.OPEN_END, section=ProfileItem.Section.MAIN,
            found_by=ProfileItem.FoundBy.STATED, type=end.type.value, text=end.what, quote=end.quote,
        )
