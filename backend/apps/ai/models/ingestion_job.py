"""The chunk-and-embed job: an idempotency key, so a duplicate delivery does not pay
again, and a state.

The state machine lives in `apps.ai.ingestion.lifecycle`; `transition_to` is the
only way to change `state`.
"""

from django.db import models
from django.utils import timezone

from apps.ai.ingestion.lifecycle import (
    IngestionState,
    StateLike,
    assert_transition,
    staleness_after,
)


class IngestionJob(models.Model):
    """One chunk-and-embed run, keyed on record, extraction, strategy and embedding space."""

    record = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, related_name="ingestion_jobs"
    )
    extraction_hash = models.CharField(max_length=64)
    strategy_id = models.CharField(max_length=100)
    space = models.ForeignKey(
        "ai.EmbeddingSpace", on_delete=models.CASCADE, related_name="ingestion_jobs"
    )
    idempotency_key = models.CharField(max_length=64, unique=True)
    # No key exists without an extraction hash, so a claimed job is past Uploaded.
    state = models.CharField(
        max_length=20,
        choices=[(s.value, s.name.title()) for s in IngestionState],
        default=IngestionState.EXTRACTED.value,
        db_index=True,
    )
    # The chunk set hash this job indexed; staleness derives from it.
    content_hash = models.CharField(max_length=64, blank=True, default="")
    error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            # Redundant with the unique key, but states the rule and survives a change to the
            # digest.
            models.UniqueConstraint(
                fields=["record", "extraction_hash", "strategy_id", "space"],
                name="unique_ingestion_job_identity",
            ),
        ]

    def __str__(self) -> str:
        return f"IngestionJob(record={self.record_id}, state={self.state})"

    def transition_to(self, target: StateLike, *, error: str = "") -> IngestionState:
        """Move to `target`, or raise `IllegalTransition`. Does not save."""
        new_state = assert_transition(self.state, target)
        self.state = new_state.value
        self.error = error
        if new_state is IngestionState.INDEXED:
            self.completed_at = timezone.now()
        return new_state

    def refresh_staleness(self, *, current_hash: str) -> IngestionState:
        """Apply `staleness_after`, the only path to `Stale`."""
        new_state = staleness_after(
            self.state, stored_hash=self.content_hash, current_hash=current_hash
        )
        self.state = new_state.value
        return new_state
