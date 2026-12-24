"""
The record-level workflow edges, and the resubmission policy (IR-136, ADR-002).

Review itself is assignments, seats and Decisions (`apps.reviews`, ADR-032).
What is here never depends on who reviews:

- the **record-owned edges** -- requesting deletion of accepted work, soft
  deletion and restoring a record whose delete request was declined -- with
  `apply()`, their one entry point;
- **`ResubmissionPolicy`**, ADR-004's experimental control, which
  `reviews.new_version` reads to choose between the clearance-aware and
  restart-all arms;
- **`clearance_reset_fields()`**, what resetting a clearance means, written
  once so the two arms cannot drift;
- **who decides** each record type, which the tracker reads.

**What this module does NOT do: authorize.** It answers "is this transition
legal, and where does it lead". Whether *this* user may act on *this* record is
the permission layer's question (ADR-009, IR-165).

**Per-instance configuration.** `TRANSITIONS` below is CIT-U's default.
`settings.WORKFLOW_TABLE` may override it, and carries `RESUBMISSION_POLICY` as
its own key. That is ADR-005's "configuration within the instance": a second
deployment changes configuration rather than forking code. See `load_table()`.
"""

from dataclasses import dataclass
from enum import Enum

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.enums import (
    DELETE_REVIEW_STATUSES,
    PUBLICLY_VISIBLE_STATUSES,
    ClearanceStatus,
    Party,
    PipelineStatus,
    RecordTypeName,
    RoleName,
)
from core.exceptions import InvalidPipelineTransition


class WorkflowEvent(str, Enum):
    """What a caller asks of a record's status. Views name these, never status strings."""

    REQUEST_DELETE = "request_delete"
    SOFT_DELETE = "soft_delete"
    RESTORE = "restore"


class ResubmissionPolicy(str, Enum):
    """
    What a new version does to clearances already granted (ADR-004).

    Instance configuration, never a column value, so not in `core.enums`.
    `CLEARANCE_AWARE` is production's default (ADR-003). `RESTART_ALL` is the
    evaluation's comparison arm: run it only on a dedicated evaluation
    instance, never a customer's production one.
    """

    CLEARANCE_AWARE = "clearance_aware"
    RESTART_ALL = "restart_all"

    @classmethod
    def coerce(cls, value) -> "ResubmissionPolicy":
        """
        One policy from configuration, case-insensitive because ADR-004 writes
        the values in upper case. Anything else raises: defaulting would run the
        evaluation instance on the production arm and report nothing.
        """
        if isinstance(value, cls):
            return value
        try:
            return cls(str(value).strip().lower())
        except ValueError:
            raise ValueError(
                f"RESUBMISSION_POLICY={value!r} is not a resubmission policy. "
                f"Use one of: {', '.join(p.value for p in cls)}."
            ) from None


@dataclass(frozen=True)
class Edge:
    """
    One legal transition. Exactly one of `to` and `resolver` is set.

    `gate_role` documents which role owns the edge; it is descriptive, never
    enforced here (see the module note on authorization).
    """

    gate_role: str | None = None
    to: str | None = None
    resolver: str | None = None

    def __post_init__(self):
        if bool(self.to) == bool(self.resolver):
            raise ValueError("an edge needs exactly one of `to` or `resolver`")


# ---------------------------------------------------------------------------
# CIT-U's table. Override per instance via settings.WORKFLOW_TABLE.
# ---------------------------------------------------------------------------

#: Edges, keyed `(from_status, event)`.
TRANSITIONS: dict[tuple, Edge] = {
    # Restoring a record whose delete request was declined. The destination is
    # the status it held before, which lives on the DeleteRequest row, so the
    # caller supplies it.
    (PipelineStatus.PENDING_DELETE, WorkflowEvent.RESTORE): Edge(
        gate_role=RoleName.RDCO,
        resolver="restore_previous",
    ),
}

# Deleting accepted work raises a delete request for review rather than removing
# it; anything not yet accepted is soft-deleted outright. Generated rather than
# typed out so the two sets cannot drift from DELETE_REVIEW_STATUSES, which is
# what `perform_destroy` branches on.
for _status in DELETE_REVIEW_STATUSES:
    TRANSITIONS[(_status, WorkflowEvent.REQUEST_DELETE)] = Edge(to=PipelineStatus.PENDING_DELETE)

# Soft delete is legal from **every** status, deliberately: it is reachable from
# `perform_destroy` for a record not yet accepted, and from delete-request
# *approve*, where the record is already at `pending_delete`. Whether every one
# of these should stay permitted is a separate, deliberate decision.
for _status in PipelineStatus.values:
    TRANSITIONS[(_status, WorkflowEvent.SOFT_DELETE)] = Edge(to=PipelineStatus.PENDING_DELETE)

del _status


# ---------------------------------------------------------------------------
# Creation. Not edges: a record being created has no status to come *from*.
# ---------------------------------------------------------------------------

#: What a newly created record starts as.
INITIAL_STATUS = PipelineStatus.DRAFT

#: Where the legacy Excel importer places records: straight to published,
#: bypassing review (ADR-002's declared "Excel bypass").
LEGACY_IMPORT_STATUS = PipelineStatus.PUBLISHED


def load_table() -> dict:
    """
    The active `TRANSITIONS` for this instance.

    `settings.WORKFLOW_TABLE["TRANSITIONS"]` overrides CIT-U's default. This is
    the ADR-005 seam: a second institution changes configuration in its own
    deployment rather than forking application code.
    """
    override = getattr(settings, "WORKFLOW_TABLE", None) or {}
    return override.get("TRANSITIONS", TRANSITIONS)


def resubmission_policy() -> ResubmissionPolicy:
    """
    The active resubmission policy, `WORKFLOW_TABLE`'s own key (ADR-004).

    `RecordsConfig.ready()` calls this so a bad value fails at startup, not on
    the first new version.
    """
    override = getattr(settings, "WORKFLOW_TABLE", None) or {}
    return ResubmissionPolicy.coerce(
        override.get("RESUBMISSION_POLICY", ResubmissionPolicy.CLEARANCE_AWARE)
    )


def clearance_reset_fields() -> dict:
    """
    What resetting a clearance means, written once so the two resubmission arms
    cannot drift.

    `updated_at` is set by hand because `.update()` bypasses `auto_now`, and
    that timestamp is published as the office's decision time. A function, not
    a constant, so `timezone.now()` is not evaluated once at import.
    """
    return {
        "status": ClearanceStatus.PENDING,
        "reviewed_by": None,
        "comment": "",
        "updated_at": timezone.now(),
    }


# ---------------------------------------------------------------------------
# Who decides (ADR-032 §2-§3)
# ---------------------------------------------------------------------------

#: The parties with decision authority over a record of each type. The tracker
#: reads them to tell *final review* from *in review*. A type not listed takes
#: the Thesis/Research row. Every type *enters* at its Adviser (ADR-032 §1).
DECIDING_PARTIES = {RecordTypeName.PROPOSAL: frozenset({Party.ADVISER, Party.RDCO})}
DEFAULT_DECIDING_PARTIES = frozenset({Party.RDCO})


def type_name_of(record) -> str:
    return record.record_type.name if record.record_type else ""


def follows_research_rules(type_name: str) -> bool:
    """
    A type the Adviser sends to RDCO, offices review and RDCO decides: every
    named type but a Proposal, so Thesis / Research, Project and any type RDCO
    adds (IR-1380, ADR-063 amendment 2026-12-08). A record with no type does not.
    """
    return bool(type_name) and type_name != RecordTypeName.PROPOSAL


def deciding_parties_for(record) -> frozenset:
    """The parties with decision authority over a record of this type."""
    return DECIDING_PARTIES.get(type_name_of(record), DEFAULT_DECIDING_PARTIES)


# ---------------------------------------------------------------------------
# Resolvers -- the closed set of dynamic destinations
# ---------------------------------------------------------------------------

def _resolve_restore_previous(record, restore_to=None, **_) -> str:
    """
    Where a record goes when its delete request is declined.

    `restore_to` is the `DeleteRequest.previous_pipeline_status` the caller
    holds. The fallback serves an older row that predates that column being
    populated: `approved` for a Proposal, `published` for anything else.
    """
    if restore_to:
        return restore_to
    return (
        PipelineStatus.APPROVED
        if type_name_of(record) == RecordTypeName.PROPOSAL
        else PipelineStatus.PUBLISHED
    )


_RESOLVERS = {
    "restore_previous": _resolve_restore_previous,
}


def edge_for(status: str, event: WorkflowEvent) -> Edge | None:
    """The declared edge, or None when the transition is not legal."""
    return load_table().get((status, event))


def require_edge(record, event: WorkflowEvent) -> Edge:
    """The declared edge from the record's current status, or a refusal."""
    edge = edge_for(record.pipeline_status, event)
    if edge is None:
        raise InvalidPipelineTransition(
            f"'{event.value}' is not a legal transition from "
            f"'{record.pipeline_status}'."
        )
    return edge


# ---------------------------------------------------------------------------
# The single entry point
# ---------------------------------------------------------------------------

@transaction.atomic
def apply(record, event: WorkflowEvent, actor=None, *, restore_to=None, reason=None) -> str:
    """
    Resolve and persist the record's next `pipeline_status`. Returns it.

    A soft delete also ends the record's review: active assignments, open seats
    and open revision requests are withdrawn in the same transaction
    (`reviews.withdrawal`), not closed as completed.

    `reason` is RDCO's, for a soft delete that is RDCO withdrawing a paper
    (IR-797); it reaches the withdrawal's audit event and nothing else.

    Raises `InvalidPipelineTransition` when the table declares no such edge.
    That is a **legality** verdict, not an authorization one -- callers check
    who may act *before* calling this.
    """
    edge = require_edge(record, event)

    if edge.to is not None:
        destination = edge.to
    else:
        resolver = _RESOLVERS.get(edge.resolver)
        if resolver is None:
            raise InvalidPipelineTransition(
                f"the table names resolver '{edge.resolver}', which does not exist"
            )
        destination = resolver(record, restore_to=restore_to, actor=actor)

    if destination != record.pipeline_status:
        record.pipeline_status = destination
        record.save(update_fields=["pipeline_status", "updated_at"])
        if destination in PUBLICLY_VISIBLE_STATUSES:
            # A declined delete request restoring a published paper opens the
            # disclosure gate again (ADR-052 as amended, IR-1252).
            from apps.ai.tasks import send_to_ai_on_commit

            send_to_ai_on_commit(record.pk)

    if event is WorkflowEvent.SOFT_DELETE:
        from apps.reviews.withdrawal import withdraw_review

        withdraw_review(record, actor, reason=reason)
    return destination
