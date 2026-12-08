"""
A paper's IP documents and where each application stands (IR-1356, ADR-077).

An **IP document** is a Requirement RDCO marked with an IP kind in Setup
(`UploadSlot.ip_kind`): a Patent Draft, a Trademark form. ITSO moves each one a
paper has sent through **For Application, Reviewed, Filed, Approved or
Disapproved**, one status per document, kept across new file versions.

- **Who sets it:** any ITSO member, as for releasing an IP mark (ADR-052 §11).
- **Who reads it:** whoever reads the paper's documents (owners, its Adviser,
  every office). The public reads only `public_kinds`: the kinds whose document
  is Filed or Approved.
- **RDCO is warned** before publishing while a document is still in application.
"""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.audit.services import create_audit_event
from core.enums import IP_FILED_STATES, IP_UNFILED_STATES, IpFiling, IpKind, PipelineStatus, RoleName

from .models import IpDocumentStatus, RecordUpload, UploadSlot


class IpStatusError(Exception):
    """A refused status, said as the screen shows it. 400."""


def is_itso(user) -> bool:
    from core.permissions import get_role_name

    return get_role_name(user) == RoleName.ITSO


def ip_slots(record):
    """The paper's IP Requirements: its type's listed ones, in their order."""
    return list(
        UploadSlot.objects.filter(
            record_type_id=record.record_type_id, record__isnull=True, hidden_at__isnull=True,
        ).exclude(ip_kind="").order_by("position", "pk")
    )


def _sent_slot_ids(record) -> set[int]:
    return set(RecordUpload.objects.filter(record=record).sent().values_list("slot_id", flat=True))


def documents(record) -> list[dict]:
    """Each IP document: its kind, whether a file was sent, and its status."""
    statuses = {s.slot_id: s for s in IpDocumentStatus.objects.filter(record=record)}
    sent = _sent_slot_ids(record)
    shown = []
    for slot in ip_slots(record):
        status = statuses.get(slot.pk)
        shown.append({
            "slot": slot.pk,
            "name": slot.name,
            "kind": slot.ip_kind,
            "kind_label": IpKind(slot.ip_kind).label,
            "sent": slot.pk in sent,
            "state": status.state if status else None,
            "state_label": IpFiling(status.state).label if status else None,
            "set_at": status.set_at.isoformat() if status else None,
        })
    return shown


def set_status(record, slot_id, user, state) -> dict:
    """ITSO puts a sent IP document at `state`. Any of the five, so a mistake can be undone."""
    if record.pipeline_status == PipelineStatus.DRAFT:
        raise IpStatusError("A draft has no IP documents to file yet.")
    if state not in IpFiling.values:
        raise IpStatusError("Choose For Application, Reviewed, Filed, Approved or Disapproved.")
    slot = next((s for s in ip_slots(record) if s.pk == _int(slot_id)), None)
    if slot is None:
        raise IpStatusError("That isn't one of this paper's IP documents.")
    if slot.pk not in _sent_slot_ids(record):
        raise IpStatusError(f"No {slot.name} has been sent yet.")
    with transaction.atomic():
        row = IpDocumentStatus.objects.select_for_update().filter(record=record, slot=slot).first()
        before = row.state if row else None
        if before == state:
            return next(d for d in documents(record) if d["slot"] == slot.pk)
        if row is None:
            row = IpDocumentStatus(record=record, slot=slot)
        row.state, row.set_by, row.set_at = state, user, timezone.now()
        row.save()
        refresh_public_kinds(record)
        create_audit_event(AuditEvent.IP_DOCUMENT_STATUS_SET, user, record=record, metadata={
            "slot": slot.pk, "slot_name": slot.name, "kind": slot.ip_kind,
            "changes": {"state": [before, state]},
        })
    return next(d for d in documents(record) if d["slot"] == slot.pk)


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def public_kinds(record) -> list[str]:
    """The paper's public IP label: kinds whose document is Filed or Approved, in IpKind's order."""
    kinds = set(
        IpDocumentStatus.objects.filter(record=record, state__in=IP_FILED_STATES, slot__ip_kind__gt="")
        .values_list("slot__ip_kind", flat=True)
    )
    return [kind for kind in IpKind.values if kind in kinds]


def refresh_public_kinds(record) -> None:
    """Store `public_kinds` on the paper, the one writer of `Record.ip_kinds`."""
    from apps.records.models import Record

    kinds = public_kinds(record)
    if list(record.ip_kinds) != kinds:
        Record.objects.filter(pk=record.pk).update(ip_kinds=kinds)
        record.ip_kinds = kinds


def refresh_for_slot(slot) -> None:
    """RDCO changed a Requirement's IP kind: every paper with a status on it is relabelled."""
    from apps.records.models import Record

    for record in Record.objects.filter(ip_documents__slot=slot).distinct():
        refresh_public_kinds(record)


def in_application(record) -> list[str]:
    """The names of IP documents still For Application or Reviewed: RDCO's warning (decision 7)."""
    return list(
        IpDocumentStatus.objects.filter(record=record, state__in=IP_UNFILED_STATES)
        .order_by("slot__position", "slot__pk").values_list("slot__name", flat=True)
    )


def records_filed_as(queryset, kind):
    """Discover's IP filter: papers with a Filed or Approved document of `kind`."""
    return queryset.filter(ip_kinds__contains=[kind])
