"""The database UniLink's evaluation runs in, and the test Records it holds (IR-1457).

`eval_unilink` hides and shows whole sets of Records, so it only ever touches a
database whose name says it was made for this.
"""

from __future__ import annotations

from django.db import connection
from django.utils import timezone

from apps.accounts.models import User
from apps.records.models import Record, RecordType
from core.enums import PipelineStatus, ProposalVisibility, RecordTypeName

DATABASE_PREFIX = "iris_unilink_eval"
OWNER = "unilink-eval@iris.test"


def database_name() -> str:
    return str(connection.settings_dict["NAME"])


def is_evaluation_database() -> bool:
    return database_name().startswith((DATABASE_PREFIX, f"test_{DATABASE_PREFIX}"))


def account(email: str, name: str) -> User:
    """An account nobody can sign in to."""
    user, created = User.objects.get_or_create(
        email=email, defaults={"first_name": "UniLink", "last_name": name, "is_verified": True})
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    return user


def project(title: str, text: str, owner: User, **fields) -> Record:
    """An unsaved Proposal that UniLink may read (ADR-081)."""
    return _open(title, text, owner, RecordTypeName.PROPOSAL, pipeline_status=PipelineStatus.IN_REVIEW,
                 proposal_visibility=ProposalVisibility.DISCOVERABLE, **fields)


def paper(title: str, text: str, owner: User, **fields) -> Record:
    """An unsaved published paper that the AI may read."""
    return _open(title, text, owner, RecordTypeName.THESIS_RESEARCH, pipeline_status=PipelineStatus.PUBLISHED, **fields)


def _open(title, text, owner, kind, **fields) -> Record:
    return Record(
        title=title, abstract=text, record_type=RecordType.objects.get_or_create(name=kind)[0], added_by=owner,
        origin=Record.Origin.IMPORTED_REFERENCE, ai_consent=True, is_embargoed=False,
        embargo_released_at=timezone.now(), embargo_released_by=owner, **fields)
