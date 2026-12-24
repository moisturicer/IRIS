"""`EmbeddingSpace`: the single source of truth for what produced a vector.

A dimension mismatch does not raise: it returns rows ranked plausibly and wrong
(ADR-015).
"""

from django.core.exceptions import ImproperlyConfigured
from django.db import models

# The width of every vector column: a schema fact, so not an environment variable.
#
# It mirrors the active `EmbeddingSpace`; `test_vector_dimensions.py` fails if the
# column, this and the active space disagree.
VECTOR_COLUMN_DIMENSIONS = 1024


class EmbeddingSpaceState(models.TextChoices):
    ACTIVE = "active", "Active"
    RETIRED = "retired", "Retired"
    PENDING = "pending", "Pending"


class EmbeddingSpace(models.Model):
    """One (model_id, dimensions, metric) combination a vector can belong to.

    `pending` while being backfilled, `active` while queries read it, `retired` once
    superseded. Nothing promotes automatically.
    """

    model_id = models.CharField(max_length=200)
    dimensions = models.PositiveIntegerField()
    metric = models.CharField(max_length=20, default="cosine")
    state = models.CharField(
        max_length=10,
        choices=EmbeddingSpaceState.choices,
        default=EmbeddingSpaceState.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Enforced by the database, not by application code that can be
            # bypassed: at most one row may carry state="active" at a time.
            models.UniqueConstraint(
                fields=["state"],
                condition=models.Q(state=EmbeddingSpaceState.ACTIVE),
                name="one_active_embedding_space",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.model_id} ({self.dimensions}d, {self.metric}, {self.state})"


class ActivationKind(models.TextChoices):
    PROMOTE = "promote", "Promote"
    ROLLBACK = "rollback", "Rollback"


class EmbeddingSpaceActivation(models.Model):
    """One committed change of which Embedding Space is live, written in the same
    transaction as the flip. Plain integers, not foreign keys, so deleting a space
    neither loses nor blocks the record.
    """

    kind = models.CharField(max_length=10, choices=ActivationKind.choices)
    space_id = models.BigIntegerField()
    previous_space_id = models.BigIntegerField(null=True, blank=True)
    actor = models.CharField(max_length=254, blank=True)
    report = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.kind} space {self.space_id} (was {self.previous_space_id})"


def get_active_embedding_space() -> EmbeddingSpace:
    """The one active `EmbeddingSpace`; raises rather than defaulting."""
    try:
        return EmbeddingSpace.objects.get(state=EmbeddingSpaceState.ACTIVE)
    except EmbeddingSpace.DoesNotExist:
        raise ImproperlyConfigured(
            "No active EmbeddingSpace is configured. Indexing and query "
            "both need exactly one active row to know what model produced "
            "a vector and at what dimension."
        ) from None
    except EmbeddingSpace.MultipleObjectsReturned:
        # A backstop: the partial unique constraint prevents this.
        raise ImproperlyConfigured(
            "More than one EmbeddingSpace is active. The database "
            "constraint that should prevent this has been bypassed."
        ) from None


def assert_embedding_space_consistent(dimensions: int, *, context: str) -> None:
    """Fail loudly when `dimensions`, which a caller is about to write or query with,
    disagrees with the active space. `context` names the caller.
    """
    active = get_active_embedding_space()
    if active.dimensions != dimensions:
        raise ImproperlyConfigured(
            f"EmbeddingSpace mismatch in the {context} path: the active "
            f"space {active.model_id!r} is {active.dimensions} dimensions, "
            f"but this path is configured for {dimensions}. Indexing and "
            f"query must agree on the active space."
        )
