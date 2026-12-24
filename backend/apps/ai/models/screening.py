"""A reader's remembered screening verdicts: derived, never source text."""

from django.conf import settings
from django.db import models


class ScreeningJudgment(models.Model):
    """What the screening model decided about one Record for one reader.

    Holds the decision and its verbatim quote only. `key` digests everything the
    decision depended on, so any change misses the old row. A row is a hint, not a
    grant: access and the quote are rechecked on read.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    record = models.ForeignKey("records.Record", on_delete=models.CASCADE, related_name="+")
    key = models.CharField(max_length=64)
    state = models.CharField(max_length=16)
    quote = models.TextField(blank=True)
    source = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "key"], name="one_screening_judgment_per_reader_key"),
        ]
        indexes = [models.Index(fields=["user", "record"], name="screening_judgment_user_record")]
