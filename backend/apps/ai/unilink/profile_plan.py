"""What reading the open Proposals and published papers would cost (IR-1455).

An upper bound for one good reply to each call: a token is counted for every
byte sent, and every reply is priced at its full output limit. A reply that has
to be asked for again costs more; `build_unilink_profiles` stops at its ceiling.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, Optional

from apps.ai.admission.ledger import estimate_tokens, worst_cost
from apps.ai.admission.limits import Limits, NotConfigured, read_limits
from apps.ai.inference import InferenceTask, profile_for
from apps.records.models import Record
from core.enums import PUBLICLY_VISIBLE_STATUSES

from .profiles import PROPOSAL, Source, allowed_as, is_read, source_of
from .prompts import EDIT_SYSTEM, GAPS_SYSTEM, READ_SYSTEM, edit_prompt, gaps_prompt, read_prompt
from .reading import split_sections

NOT_ALLOWED = "not open to the AI (review, Discoverable, release, IP or consent)"
NO_TEXT = "no text to read yet"
ALREADY_READ = "already read, text unchanged"


@dataclass(frozen=True)
class Planned:
    source: Source
    calls: int
    usd: Decimal


@dataclass(frozen=True)
class Plan:
    to_read: tuple[Planned, ...]
    skipped: Counter

    @property
    def usd(self) -> Decimal:
        return sum((item.usd for item in self.to_read), Decimal(0))

    @property
    def calls(self) -> int:
        return sum(item.calls for item in self.to_read)

    def count(self, subject: str) -> int:
        return sum(item.source.subject == subject for item in self.to_read)


def plan_profiles(record_ids: Optional[Iterable[int]] = None) -> Plan:
    """Raises `NotConfigured` naming a missing limit or price. Sends nothing."""
    limits = read_limits()
    records = Record.objects.select_related("record_type").order_by("pk")
    if record_ids:
        records = records.filter(pk__in=record_ids)
    else:
        records = records.filter(pipeline_status__in=PUBLICLY_VISIBLE_STATUSES) | (
            Record.objects.discoverable_proposals())
    to_read, skipped = [], Counter()
    for record in records:
        source = source_of(record.pk)
        if source is None:
            skipped[NO_TEXT if allowed_as(record) else NOT_ALLOWED] += 1
        elif is_read(source):
            skipped[ALREADY_READ] += 1
        else:
            to_read.append(_priced(source, limits))
    return Plan(tuple(to_read), skipped)


def _priced(source: Source, limits: Limits) -> Planned:
    title, sections = source.work.title, split_sections(source.work.text)
    read_out = _output_limit(InferenceTask.UNILINK_READ)
    calls = [
        (InferenceTask.UNILINK_READ, estimate_tokens(READ_SYSTEM, read_prompt(title, section)))
        for section in sections
    ]
    if source.subject == PROPOSAL:
        # Each later call may repeat what the earlier ones answered.
        found = read_out * len(sections)
        calls += [
            (InferenceTask.UNILINK_GAPS,
             estimate_tokens(GAPS_SYSTEM, gaps_prompt(title, section, (), ())) + found)
            for section in sections
        ]
        found += _output_limit(InferenceTask.UNILINK_GAPS) * len(sections)
        calls.append((InferenceTask.UNILINK_GAPS,
                      estimate_tokens(EDIT_SYSTEM, edit_prompt(source.work, "", ())) + found))
    micros = sum(_micros(task, tokens, limits) for task, tokens in calls)
    return Planned(source, len(calls), Decimal(micros) / 1_000_000)


def _micros(task: InferenceTask, input_tokens: int, limits: Limits) -> int:
    models = profile_for(task).models
    cost = worst_cost(limits, models, input_tokens, _output_limit(task))
    if cost is None:
        raise NotConfigured(f"a price in AI_ADMISSION_PRICES for {', '.join(models) or f'{task.settings_prefix}_MODEL'}")
    return cost


def _output_limit(task: InferenceTask) -> int:
    limit = profile_for(task).max_output_tokens
    if limit is None:
        raise NotConfigured(f"{task.settings_prefix}_MAX_OUTPUT_TOKENS")
    return limit
