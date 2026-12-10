"""
"Also published in": where else a paper appeared (IR-1387, ADR-076).

A paper's owners list the journals, proceedings and repositories it also
appeared in, at any time, including after IRIS published it. **RDCO checks
each entry** before anyone else sees it:

- A new entry **waits for RDCO**; only the owners and RDCO see it.
- An entry added while the paper is still a **draft** (in Publish, IR-1412)
  goes **with the submission**: it skips RDCO's queue, because RDCO reviews it
  with the paper, its reviewers see it, and it is public once the paper is
  published.
- RDCO **approves** it, which makes it public, or **declines** it with a
  reason the owners are told.
- An owner's **change to an approved entry waits** as `proposed`; the approved
  version stays public until RDCO approves the change.
- An owner **removes** an entry at once: removing can't put anything wrong online.
- RDCO may edit or remove any entry; its edit stands at once.

Proposals have none: they are never public. Who sees what is `entry_payload`.
"""

from __future__ import annotations

from datetime import date

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.utils import timezone

from core.enums import (
    ExternalPublicationKind, ExternalPublicationLevel, ExternalPublicationState, PipelineStatus,
)
from core.permissions import ROLE_RDCO, get_role_name, is_record_owner

from .lifecycle import follows_research_rules, type_name_of

WITH_SUBMISSION = ExternalPublicationState.WITH_SUBMISSION
from .models import ExternalPublication, Record

FIELDS = ("kind", "venue", "year", "doi", "url", "level")
MAX_REASON = 2000


class EntryError(Exception):
    """A refused entry or act, said as the screen shows it. 400."""


class NotYours(Exception):
    """The caller may read the paper but not change this entry. 403."""


def is_rdco(user) -> bool:
    return get_role_name(user) == ROLE_RDCO


def may_have_entries(record) -> bool:
    """Every paper but a Proposal, which is never public, and never a deleted one."""
    return follows_research_rules(type_name_of(record)) and not record.is_deleted


def _text(value, *, limit, what, required=False) -> str:
    text = value.strip() if isinstance(value, str) else ("" if value is None else None)
    if text is None:
        raise EntryError(f"{what} is plain text.")
    if required and not text:
        raise EntryError(f"Say {what.lower()}.")
    if len(text) > limit:
        raise EntryError(f"Keep {what.lower()} to {limit} characters.")
    return text


def clean(data: dict) -> dict:
    """The six fields, checked. At least a DOI or a link."""
    if not isinstance(data, dict):
        raise EntryError("Send the entry's details.")
    unknown = set(data) - set(FIELDS)
    if unknown:
        raise EntryError(f"These can't be set here: {', '.join(sorted(unknown))}.")
    kind = data.get("kind")
    if kind not in ExternalPublicationKind.values:
        raise EntryError("Choose a journal, conference proceedings, or a repository or index.")
    venue = _text(data.get("venue"), limit=300, what="Where it was published", required=True)
    try:
        year = int(data.get("year"))
    except (TypeError, ValueError):
        raise EntryError("Give the year it was published.")
    if not 1900 <= year <= date.today().year + 1:
        raise EntryError("Give the year it was published.")
    doi = _text(data.get("doi"), limit=200, what="The DOI")
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if doi.lower().startswith(prefix):
            doi = doi[len(prefix):].strip()
    url = _text(data.get("url"), limit=500, what="The link")
    if url:
        try:
            URLValidator(schemes=["http", "https"])(url)
        except ValidationError:
            raise EntryError("The link must be a web address starting with http:// or https://.")
    if not doi and not url:
        raise EntryError("Give a DOI or a link, so readers can find it.")
    level = data.get("level") or ""
    if level not in ("", *ExternalPublicationLevel.values):
        raise EntryError("Choose local, national or international, or leave the level blank.")
    return {"kind": kind, "venue": venue, "year": year, "doi": doi, "url": url, "level": level}


def _apply(entry, fields: dict) -> None:
    for name in FIELDS:
        setattr(entry, name, fields[name])


def add(record: Record, user, data) -> ExternalPublication:
    if not is_record_owner(user, record):
        raise NotYours("Only the paper's owners add where else it was published.")
    if not may_have_entries(record):
        raise EntryError("A proposal has no publications to list: only a finished paper does.")
    fields = clean(data)
    # On a draft it goes with the submission, which RDCO reviews (IR-1412).
    state = WITH_SUBMISSION if record.pipeline_status == PipelineStatus.DRAFT else ExternalPublicationState.WAITING
    return ExternalPublication.objects.create(record=record, added_by=user, state=state, **fields)


def is_public(entry) -> bool:
    """Approved by RDCO, or added with the submission of a paper now published."""
    if entry.state == ExternalPublicationState.APPROVED:
        return True
    return entry.state == WITH_SUBMISSION and entry.record.pipeline_status == PipelineStatus.PUBLISHED


def _locked(entry) -> ExternalPublication:
    """The entry, locked; refused when its paper can no longer have entries (deleted)."""
    entry = ExternalPublication.objects.select_for_update().select_related("record").get(pk=entry.pk)
    if not may_have_entries(entry.record):
        raise EntryError("This paper's entries can't be changed now.")
    return entry


def edit(entry, user, data) -> ExternalPublication:
    """
    RDCO's edit stands at once. An owner's goes back to RDCO: on an approved
    entry as `proposed`, the approved version staying public until then.
    """
    rdco = is_rdco(user)
    if not rdco and not is_record_owner(user, entry.record):
        raise NotYours("Only the paper's owners and RDCO change its entries.")
    fields = clean({name: data.get(name, getattr(entry, name)) for name in FIELDS} if isinstance(data, dict) else data)
    with transaction.atomic():
        entry = _locked(entry)
        if rdco:
            _apply(entry, fields)
            entry.state = ExternalPublicationState.APPROVED
            entry.proposed = None
            entry.decline_reason = ""
            entry.decided_by, entry.decided_at = user, timezone.now()
        elif is_public(entry):
            entry.proposed = fields
            entry.decline_reason = ""
        elif entry.state == WITH_SUBMISSION:
            # Still with the submission: RDCO sees the change when it reviews.
            _apply(entry, fields)
        else:
            _apply(entry, fields)
            entry.state = ExternalPublicationState.WAITING
            entry.decline_reason = ""
        entry.save()
    return entry


def remove(entry, user) -> None:
    if not is_rdco(user) and not is_record_owner(user, entry.record):
        raise NotYours("Only the paper's owners and RDCO remove its entries.")
    entry.delete()


def waits(entry) -> bool:
    """Something here waits for RDCO: a new entry, or a change to an approved one."""
    return entry.state == ExternalPublicationState.WAITING or entry.proposed is not None


def approve(entry, user) -> ExternalPublication:
    with transaction.atomic():
        entry = _locked(entry)
        if not waits(entry):
            raise EntryError("Nothing about this entry is waiting for RDCO.")
        if entry.proposed is not None:
            _apply(entry, entry.proposed)
            entry.proposed = None
        entry.state = ExternalPublicationState.APPROVED
        entry.decline_reason = ""
        entry.decided_by, entry.decided_at = user, timezone.now()
        entry.save()
    return entry


def decline(entry, user, reason) -> ExternalPublication:
    """A new entry is declined; a declined change leaves the approved version as it was."""
    text = _text(reason, limit=MAX_REASON, what="Why it is declined", required=True)
    with transaction.atomic():
        entry = _locked(entry)
        if not waits(entry):
            raise EntryError("Nothing about this entry is waiting for RDCO.")
        if entry.proposed is not None:
            entry.proposed = None
        else:
            entry.state = ExternalPublicationState.DECLINED
        entry.decline_reason = text
        entry.decided_by, entry.decided_at = user, timezone.now()
        entry.save()
        from apps.notifications.services import notify_publication_entry_declined

        transaction.on_commit(lambda: notify_publication_entry_declined(entry, declined_by=user))
    return entry


def _fields(source) -> dict:
    get = source.get if isinstance(source, dict) else lambda name: getattr(source, name)
    kind, level = get("kind"), get("level")
    return {
        "kind": kind, "kind_label": ExternalPublicationKind(kind).label if kind else "",
        "venue": get("venue"), "year": get("year"), "doi": get("doi"), "url": get("url"),
        "level": level, "level_label": ExternalPublicationLevel(level).label if level else "",
    }


def entry_payload(entry, *, full: bool) -> dict:
    """An entry as the public reads it, or, `full`, as its owners and RDCO do."""
    payload = {"id": entry.pk, **_fields(entry)}
    if full:
        # One that went public with its paper reads as approved from then on.
        state = ExternalPublicationState.APPROVED if is_public(entry) else entry.state
        payload.update({
            "state": state,
            "state_label": ExternalPublicationState(state).label,
            "proposed": _fields(entry.proposed) if entry.proposed is not None else None,
            "decline_reason": entry.decline_reason or None,
            "waiting": waits(entry),
        })
    return payload


def entries_for(record, viewer) -> list[dict]:
    """
    The paper's entries: all of them to its owners and RDCO; the public ones to
    anyone else, and to its reviewers also the ones going with the submission,
    with where they stand (IR-1412).
    """
    from core.permissions import is_record_participant

    full = is_rdco(viewer) or is_record_owner(viewer, record)
    entries = list(record.external_publications.select_related("record"))
    if full:
        return [entry_payload(entry, full=True) for entry in entries]
    reviewer = is_record_participant(viewer, record)
    shown = []
    for entry in entries:
        if is_public(entry):
            shown.append(entry_payload(entry, full=False))
        elif reviewer and entry.state == WITH_SUBMISSION:
            shown.append(entry_payload(entry, full=True))
    return shown


def waiting_queue() -> list[dict]:
    """RDCO's list: every entry with something waiting, on a paper that may have entries."""
    from django.db.models import Q

    entries = (
        ExternalPublication.objects.filter(
            Q(state=ExternalPublicationState.WAITING) | Q(proposed__isnull=False),
            record__is_deleted=False,
        )
        .exclude(record__pipeline_status=PipelineStatus.DRAFT)
        .select_related("record", "added_by")
        .order_by("created_at", "pk")
    )
    return [
        {
            **entry_payload(entry, full=True),
            "record": {"id": entry.record_id, "title": entry.record.title},
            "added_by": entry.added_by.get_full_name() if entry.added_by else None,
            "created_at": entry.created_at.isoformat(),
        }
        for entry in entries
    ]
