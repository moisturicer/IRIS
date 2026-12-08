"""
RDCO's Setup: each record type's Requirements, Templates and description
(ADR-063 decisions 1-5 and 8-12, IR-971).

A Requirement is the existing `UploadSlot` of a record type (never an ad-hoc
one). Whatever RDCO sets here shows at once wherever slots show, because every
list reads `listed_slots`.

- The **label** (`is_required`) never blocks submitting (decision 3).
- The **Manuscript** is the paper itself, not a slot: a fixed first row whose
  description and Template live on `RecordType` (decision 4). It can't be
  removed or made Optional, so nothing here offers to.
- **Removing** a requirement some Record has used hides it and keeps the files;
  an unused one is deleted (decision 5). "Used" means a file was uploaded to it
  or a document request asked for it: deleting either would orphan that history.
- **Every change is audited** (decision 11). Descriptions are recorded as
  character counts, never their text.

The view gates every call on RDCO; this module assumes the caller passed it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.audit.services import create_audit_event
from core.enums import RequirementRemoval

from . import template_rules as rules
from .models import UploadSlot
from .template_files import display_name, drop_file_after_commit

MANUSCRIPT = "Manuscript"


class SetupError(Exception):
    """A change Setup refuses, with the reason shown to RDCO. 400."""


@dataclass(frozen=True)
class Removal:
    outcome: RequirementRemoval


# -- reading ------------------------------------------------------------------


def listed_slots(record_type_id) -> QuerySet:
    """A record type's Requirements in RDCO's order: not ad-hoc, not hidden."""
    return UploadSlot.objects.filter(
        record_type_id=record_type_id, record__isnull=True, hidden_at__isnull=True,
    ).order_by("position", "pk")


def slots_for_record(record) -> QuerySet:
    """
    The slots a paper shows: its type's listed ones, its own ad-hoc ones
    (ADR-022 §3), and any hidden one it has a file in (decision 5).
    """
    return UploadSlot.objects.filter(
        Q(record__isnull=True, hidden_at__isnull=True)
        | Q(record=record)
        | Q(record__isnull=True, hidden_at__isnull=False, uploads__record=record),
        record_type_id=record.record_type_id,
    ).distinct().order_by("position", "pk")


def requirement(pk) -> Optional[UploadSlot]:
    """A listed Requirement by id, or None: ad-hoc and hidden slots are not Setup's."""
    try:
        return UploadSlot.objects.select_related("record_type").get(
            pk=pk, record__isnull=True, hidden_at__isnull=True,
        )
    except (UploadSlot.DoesNotExist, ValueError, TypeError):
        return None


# -- validation -----------------------------------------------------------------


def _name(value, record_type_id, *, exclude_pk=None) -> str:
    name = rules.name(value, what="name", missing="Give the requirement a name.", error=SetupError)
    if name.casefold() == MANUSCRIPT.casefold():
        raise SetupError("The Manuscript is always the first requirement.")
    clash = listed_slots(record_type_id).filter(name__iexact=name)
    if exclude_pk is not None:
        clash = clash.exclude(pk=exclude_pk)
    if clash.exists():
        raise SetupError("This record type already has a requirement with that name.")
    return name


def _description(value) -> str:
    return rules.description(value, error=SetupError)


def _required(value) -> bool:
    if not isinstance(value, bool):
        raise SetupError("Say whether the requirement is Required or Optional.")
    return value


def _type_meta(record_type) -> dict:
    return {"record_type": record_type.pk, "record_type_name": record_type.name}


def _slot_meta(slot) -> dict:
    return {**_type_meta(slot.record_type), "slot": slot.pk, "name": slot.name}


def _lock_type(record_type):
    from apps.records.models import RecordType

    return RecordType.objects.select_for_update().get(pk=record_type.pk)


# -- Requirements ---------------------------------------------------------------


def _ip_kind(value) -> str:
    """An IP kind or blank: which IP a Requirement is a document for (IR-1356, ADR-077)."""
    from core.enums import IpKind

    kind = value or ""
    if kind not in ("", *IpKind.values):
        raise SetupError("Choose Patent, Utility Model, Industrial Design, Trademark, Copyright, or none.")
    return kind


def add_requirement(record_type, user, *, name, is_required, description="", ip_kind="") -> UploadSlot:
    with transaction.atomic():
        record_type = _lock_type(record_type)
        clean_name = _name(name, record_type.pk)
        last = listed_slots(record_type.pk).order_by("-position").values_list("position", flat=True).first()
        slot = UploadSlot.objects.create(
            record_type=record_type,
            name=clean_name,
            is_required=_required(is_required),
            description=_description(description),
            position=(last or 0) + 1,
            ip_kind=_ip_kind(ip_kind),
        )
        create_audit_event(AuditEvent.REQUIREMENT_ADDED, user, metadata={
            **_slot_meta(slot), "is_required": slot.is_required, "ip_kind": slot.ip_kind,
            "description_characters": len(slot.description),
        })
    return slot


def edit_requirement(slot, user, changes: dict) -> UploadSlot:
    """Change a Requirement's name, label, description or IP kind. Unknown fields are refused."""
    rules.only_fields(changes, {"name", "is_required", "description", "ip_kind"}, error=SetupError)
    with transaction.atomic():
        slot = UploadSlot.objects.select_for_update().select_related("record_type").get(pk=slot.pk)
        diff = {}
        if "name" in changes:
            name = _name(changes["name"], slot.record_type_id, exclude_pk=slot.pk)
            if name != slot.name:
                diff["name"] = [slot.name, name]
                slot.name = name
        if "is_required" in changes:
            required = _required(changes["is_required"])
            if required != slot.is_required:
                diff["is_required"] = [slot.is_required, required]
                slot.is_required = required
        if "description" in changes:
            description = _description(changes["description"])
            if description != slot.description:
                diff["description_characters"] = [len(slot.description), len(description)]
                slot.description = description
        if "ip_kind" in changes:
            kind = _ip_kind(changes["ip_kind"])
            if kind != slot.ip_kind:
                diff["ip_kind"] = [slot.ip_kind, kind]
                slot.ip_kind = kind
        if diff:
            slot.save(update_fields=["name", "is_required", "description", "ip_kind"])
            if "ip_kind" in diff:
                from .ip_documents import refresh_for_slot

                refresh_for_slot(slot)
            create_audit_event(AuditEvent.REQUIREMENT_CHANGED, user, metadata={
                **_slot_meta(slot), "changes": diff,
            })
    return slot


def reorder_requirements(record_type, user, order: Iterable) -> list[int]:
    """Put the record type's Requirements in `order`, which must name each one exactly once."""
    ids = rules.order_ids(order, error=SetupError, ask="Give the requirements' ids in their new order.")
    with transaction.atomic():
        record_type = _lock_type(record_type)
        current = list(listed_slots(record_type.pk).values_list("pk", flat=True))
        rules.check_complete_order(ids, current, error=SetupError,
                                   mismatch="The order must list every requirement of this record type once.")
        for position, pk in enumerate(ids, start=1):
            UploadSlot.objects.filter(pk=pk).update(position=position)
        if ids != current:
            create_audit_event(AuditEvent.REQUIREMENTS_REORDERED, user, metadata={
                **_type_meta(record_type), "order": ids,
            })
    return ids


def remove_requirement(slot, user) -> Removal:
    with transaction.atomic():
        slot = UploadSlot.objects.select_for_update().select_related("record_type").get(pk=slot.pk)
        meta = _slot_meta(slot)
        used = slot.uploads.exists() or slot.request_items.exists()
        if used:
            slot.hidden_at = timezone.now()
            slot.save(update_fields=["hidden_at"])
            outcome = RequirementRemoval.HIDDEN
        else:
            drop_file_after_commit(slot.template)
            slot.delete()
            outcome = RequirementRemoval.DELETED
        create_audit_event(AuditEvent.REQUIREMENT_REMOVED, user, metadata={**meta, "outcome": outcome.value})
    return Removal(outcome)


# -- Templates ------------------------------------------------------------------


def _check_template(file, user) -> None:
    rules.check_file(file, user, where="setup_template", error=SetupError)


def _replace(instance, file_field: str, name_field: str, file, user, meta: dict) -> None:
    replaced = bool(getattr(instance, file_field))
    if replaced:
        drop_file_after_commit(getattr(instance, file_field))
    name = display_name(file.name)
    getattr(instance, file_field).save(name, file, save=False)
    setattr(instance, name_field, name)
    instance.save(update_fields=[file_field, name_field])
    create_audit_event(AuditEvent.TEMPLATE_REPLACED, user, metadata={
        **meta, "filename": name, "bytes": file.size, "replaced": replaced,
    })


def _remove(instance, file_field: str, name_field: str, user, meta: dict) -> bool:
    current = getattr(instance, file_field)
    if not current:
        return False
    drop_file_after_commit(current)
    filename = getattr(instance, name_field)
    setattr(instance, file_field, "")
    setattr(instance, name_field, "")
    instance.save(update_fields=[file_field, name_field])
    create_audit_event(AuditEvent.TEMPLATE_REMOVED, user, metadata={**meta, "filename": filename})
    return True


def set_requirement_template(slot, user, file) -> UploadSlot:
    _check_template(file, user)
    with transaction.atomic():
        slot = UploadSlot.objects.select_for_update().select_related("record_type").get(pk=slot.pk)
        _replace(slot, "template", "template_name", file, user,
                 {**_slot_meta(slot), "target": "requirement"})
    return slot


def remove_requirement_template(slot, user) -> bool:
    with transaction.atomic():
        slot = UploadSlot.objects.select_for_update().select_related("record_type").get(pk=slot.pk)
        return _remove(slot, "template", "template_name", user,
                       {**_slot_meta(slot), "target": "requirement"})


def set_manuscript_template(record_type, user, file):
    _check_template(file, user)
    with transaction.atomic():
        record_type = _lock_type(record_type)
        _replace(record_type, "manuscript_template", "manuscript_template_name", file, user,
                 {**_type_meta(record_type), "target": "manuscript"})
    return record_type


def remove_manuscript_template(record_type, user) -> bool:
    with transaction.atomic():
        record_type = _lock_type(record_type)
        return _remove(record_type, "manuscript_template", "manuscript_template_name", user,
                       {**_type_meta(record_type), "target": "manuscript"})


# -- the record type's own text ---------------------------------------------------


# -- RDCO's own record types (IR-1380) -------------------------------------------

DEFAULT_FIXED = "Proposal, Thesis / Research and Project are the defaults: they can't be renamed or retired."


def _type_name(value, *, exclude_pk=None) -> str:
    """A required, trimmed name, unique among record types whatever the case."""
    from apps.records.models import RecordType

    name = rules.name(value, what="record type's name", missing="Give the record type a name.", error=SetupError)
    clash = RecordType.objects.filter(name__iexact=name)
    if exclude_pk is not None:
        clash = clash.exclude(pk=exclude_pk)
    if clash.exists():
        raise SetupError(f'There is already a record type called "{name}".')
    return name


def add_record_type(user, *, name, description=""):
    """A new type of RDCO's own. It follows the Thesis / Research rules."""
    from apps.records.models import RecordType

    with transaction.atomic():
        record_type = RecordType.objects.create(
            name=_type_name(name), description=_description(description),
        )
        create_audit_event(AuditEvent.RECORD_TYPE_ADDED, user, metadata=_type_meta(record_type))
    return record_type


def _change_own_type(record_type, user, changes: dict):
    """Rename, retire or restore a type RDCO added. The defaults refuse all three."""
    if record_type.is_default:
        raise SetupError(DEFAULT_FIXED)
    if "name" in changes:
        before = record_type.name
        after = _type_name(changes["name"], exclude_pk=record_type.pk)
        if after != before:
            record_type.name = after
            record_type.save(update_fields=["name"])
            create_audit_event(AuditEvent.RECORD_TYPE_RENAMED, user, metadata={
                **_type_meta(record_type), "changes": {"name": [before, after]},
            })
    if "retired" in changes:
        retired = changes["retired"]
        if isinstance(retired, str):
            retired = retired.strip().lower() in ("true", "1", "yes")
        if not isinstance(retired, bool):
            raise SetupError("Say whether the record type is retired.")
        if retired != record_type.is_retired:
            record_type.retired_at = timezone.now() if retired else None
            record_type.save(update_fields=["retired_at"])
            create_audit_event(
                AuditEvent.RECORD_TYPE_RETIRED if retired else AuditEvent.RECORD_TYPE_RESTORED,
                user, metadata=_type_meta(record_type),
            )


def describe_record_type(record_type, user, changes: dict):
    """
    Change a record type's description or its Manuscript's description, and,
    for a type RDCO added, its `name` or whether it is `retired` (IR-1380).
    """
    allowed = {"description", "manuscript_description"}
    rules.only_fields(changes, allowed | {"name", "retired"}, error=SetupError)
    with transaction.atomic():
        record_type = _lock_type(record_type)
        own = {key: changes[key] for key in ("name", "retired") if key in changes}
        if own:
            _change_own_type(record_type, user, own)
        diff = {}
        for field in allowed & set(changes):
            text = _description(changes[field])
            before = getattr(record_type, field)
            if text != before:
                diff[f"{field}_characters"] = [len(before), len(text)]
                setattr(record_type, field, text)
        if diff:
            record_type.save(update_fields=list(allowed))
            create_audit_event(AuditEvent.RECORD_TYPE_DESCRIBED, user, metadata={
                **_type_meta(record_type), "changes": diff,
            })
    return record_type


# -- RDCO's Areas (IR-1397, ADR-050 amendment 2026-12-08) -----------------------


def _area_meta(area) -> dict:
    return {"area": area.pk, "area_name": area.name}


def _area_name(value, *, exclude_pk=None) -> str:
    """A required, trimmed name, unique among Areas whatever the case."""
    from apps.records.models import Classification

    name = rules.name(value, what="Area's name", missing="Give the Area a name.", error=SetupError)
    name = " ".join(name.split())
    clash = Classification.objects.filter(name__iexact=name)
    if exclude_pk is not None:
        clash = clash.exclude(pk=exclude_pk)
    if clash.exists():
        raise SetupError(f'There is already an Area called "{name}".')
    return name


def area_payload(area) -> dict:
    """An Area as Setup shows it: how many papers and Calls carry it, so RDCO knows what a change touches."""
    return {
        "id": area.pk,
        "name": area.name,
        "retired": area.is_retired,
        "papers": area.records.filter(is_deleted=False).count(),
        "calls": area.calls.count(),
    }


def add_area(user, *, name):
    from apps.records.models import Classification

    with transaction.atomic():
        area = Classification.objects.create(name=_area_name(name))
        create_audit_event(AuditEvent.AREA_ADDED, user, metadata=_area_meta(area))
    return area


def change_area(area, user, changes: dict):
    """Rename, retire or restore an Area. A rename shows everywhere the Area is used."""
    from apps.records.models import Classification

    rules.only_fields(changes, {"name", "retired"}, error=SetupError)
    with transaction.atomic():
        area = Classification.objects.select_for_update().get(pk=area.pk)
        if "name" in changes:
            before = area.name
            after = _area_name(changes["name"], exclude_pk=area.pk)
            if after != before:
                area.name = after
                area.save(update_fields=["name"])
                create_audit_event(AuditEvent.AREA_RENAMED, user, metadata={
                    **_area_meta(area), "changes": {"name": [before, after]},
                })
        if "retired" in changes:
            retired = changes["retired"]
            if isinstance(retired, str):
                retired = retired.strip().lower() in ("true", "1", "yes")
            if not isinstance(retired, bool):
                raise SetupError("Say whether the Area is retired.")
            if retired != area.is_retired:
                area.retired_at = timezone.now() if retired else None
                area.save(update_fields=["retired_at"])
                create_audit_event(
                    AuditEvent.AREA_RETIRED if retired else AuditEvent.AREA_RESTORED,
                    user, metadata=_area_meta(area),
                )
    return area
