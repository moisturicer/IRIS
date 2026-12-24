"""The cached AI Overview of one record, so a page view is not a paid call."""

from django.db import models


class RecordOverview(models.Model):
    """One record's generated overview and what it was generated against.

    A change of `content_hash` (the active ChunkSet's) or `prompt_version` makes it
    stale. The row is also the cross-worker claim while `generating`. Unlike a `Turn`,
    `citations` holds quotes: all come from this record, and a re-chunk discards the
    row.
    """

    record = models.OneToOneField(
        "records.Record", on_delete=models.CASCADE, related_name="ai_overview"
    )
    state = models.CharField(
        max_length=16,
        choices=(
            ("generating", "Generating"),
            ("ready", "Ready"),
            ("unavailable", "Unavailable"),
        ),
        default="ready",
    )
    text = models.TextField(blank=True, default="")
    citations = models.JSONField(default=list, blank=True)
    degraded = models.BooleanField(default=False)
    # The catalogue card's one-sentence line; blank falls back to the abstract.
    hook = models.CharField(max_length=200, blank=True, default="")
    # Which model wrote it, so a two-model corpus is visible (ADR-023).
    model_id = models.CharField(max_length=200, blank=True)
    content_hash = models.CharField(max_length=64)
    prompt_version = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"RecordOverview(record={self.record_id})"
