"""Rows for UniLink's matching tests: open Proposals, papers and what was read in them."""

from __future__ import annotations

import hashlib

from django.utils import timezone

from apps.ai.models import ProfileItem, WorkProfile
from apps.ai.tests.corpus import released_for_ai
from apps.records.models import Classification, Record, RecordOwner, RecordType
from core.enums import PipelineStatus, ProposalVisibility, RecordTypeName


def open_proposal(title, abstract, *, area=None, owners=(), **fields):
    """A Proposal UniLink may read. ``owners``: the first is the Contact person."""
    record = Record.objects.create(**{
        "title": title, "abstract": abstract, "ai_consent": True, "is_embargoed": False,
        "embargo_released_at": timezone.now(), "pipeline_status": PipelineStatus.IN_REVIEW,
        "proposal_visibility": ProposalVisibility.DISCOVERABLE,
        "record_type": RecordType.objects.get_or_create(name=RecordTypeName.PROPOSAL)[0],
        "classification": Classification.objects.get_or_create(name=area)[0] if area else None,
        "added_by": owners[0] if owners else None, **fields,
    })
    for number, owner in enumerate(owners):
        RecordOwner.objects.create(record=record, user=owner, is_primary=number == 0)
    return record


def published_paper(title, abstract, **fields):
    kind = RecordType.objects.get_or_create(name=RecordTypeName.THESIS_RESEARCH)[0]
    return released_for_ai(Record.objects.create(
        title=title, abstract=abstract, record_type=kind, pipeline_status=PipelineStatus.PUBLISHED, **fields))


def profile_of(*, state="done", **subject):
    record = next(iter(subject.values()))
    text = getattr(record, "abstract", None) or getattr(record, "text", "")
    return WorkProfile.objects.create(
        text_hash=hashlib.sha256(text.encode()).hexdigest(), state=state,
        reason="bad_reply" if state == "failed" else "", **subject)


def add_item(profile, kind, text, quote, **fields):
    return ProfileItem.objects.create(profile=profile, **{
        "kind": kind, "type": "data", "text": text, "quote": quote,
        "found_by": "implied" if kind == "need" else "stated", "section": "main",
        "importance": "critical" if kind == "need" else "", "position": profile.items.count(), **fields})


def offering(title, sentence, what=None, **fields):
    """An open Proposal whose abstract is one sentence, read as one offer."""
    record = open_proposal(title, sentence, **fields)
    return add_item(profile_of(proposal=record), "offer", what or title, sentence)


def needing(title, sentence, what=None, **fields):
    record = open_proposal(title, sentence, **fields)
    return add_item(profile_of(proposal=record), "need", what or title, sentence)
