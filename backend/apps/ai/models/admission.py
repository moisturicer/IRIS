"""What every paid provider attempt reserved and was charged (ADR-041).

Both tables are written only through the `admission` alias, so a reservation
commits whatever transaction the caller is in. The campaign row is the lock. A
reservation holds the worst case, written before sending; unreported usage stays
at it. Campaign `charged_*` totals equal the sum of reservation charges.
"""

from django.db import models

OPEN = "open"
SETTLED = "settled"
# Lease ran out unsettled: charged at its reservation, no longer holding a slot.
ABANDONED = "abandoned"
#: Admitted, then never sent: nothing to pay for.
RELEASED = "released"

_STATES = [(s, s.title()) for s in (OPEN, SETTLED, ABANDONED, RELEASED)]

#: Reservation owners: Django's admission, or the AI runtime's (IR-725).
DJANGO = "django"
AI = "ai"


class ProviderCampaign(models.Model):
    key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    charged_attempts = models.PositiveIntegerField(default=0)
    charged_input_tokens = models.BigIntegerField(default=0)
    charged_output_tokens = models.BigIntegerField(default=0)
    #: Micro-US-dollars, so no float ever accumulates.
    charged_cost_micros = models.BigIntegerField(default=0)
    #: Summed wall time of physical attempts, reserved at each one's lease.
    charged_active_ms = models.BigIntegerField(default=0)

    def __str__(self) -> str:
        return f"ProviderCampaign({self.key})"


class ProviderReservation(models.Model):
    campaign = models.ForeignKey(
        ProviderCampaign, on_delete=models.PROTECT, related_name="reservations"
    )
    #: The workload that caused the call: chat, research, ingestion, ...
    lane = models.CharField(max_length=32)
    # A digest of the vendor endpoint and key, never the key; shared credentials share a limit.
    account = models.CharField(max_length=32)
    #: `embed`, `rerank`, `llm` or `decision`.
    operation = models.CharField(max_length=16)
    model = models.CharField(max_length=128)
    # The run that owns the call (`ask:<uuid>`), or blank; per-run caps sum over it.
    run_key = models.CharField(max_length=64, blank=True)
    work_key = models.CharField(max_length=64, blank=True, db_index=True)
    state = models.CharField(max_length=16, choices=_STATES, default=OPEN)
    created_at = models.DateTimeField()
    # Holds a concurrency slot until then; renewed while a stream still arrives.
    lease_expires_at = models.DateTimeField()
    settled_at = models.DateTimeField(null=True, blank=True)
    #: Whether the request was actually handed to the transport. An attempt
    #: that failed before sending is released, not charged.
    sent = models.BooleanField(default=False)
    #: Whether the vendor reported its usage. False means the charge is the
    #: reservation.
    usage_reported = models.BooleanField(default=False)
    reserved_input_tokens = models.BigIntegerField()
    reserved_output_tokens = models.BigIntegerField()
    reserved_cost_micros = models.BigIntegerField()
    reserved_active_ms = models.BigIntegerField()
    charge_input_tokens = models.BigIntegerField()
    charge_output_tokens = models.BigIntegerField()
    charge_cost_micros = models.BigIntegerField()
    charge_active_ms = models.BigIntegerField()
    # Input served from the vendor's prompt cache, null when unreported. Measurement
    # only: the charge is never discounted.
    cached_input_tokens = models.BigIntegerField(null=True, blank=True)
    # 1 while it counts as an attempt; 0 once released unsent.
    charge_attempts = models.PositiveSmallIntegerField(default=1)
    # The runtime that wrote the row and alone settles it.
    owner = models.CharField(max_length=16, default=DJANGO, db_default=DJANGO)
    # Why the attempt was made and under which prompt version. Never a prompt body.
    purpose = models.CharField(max_length=32, blank=True, default="", db_default="")
    purpose_version = models.CharField(max_length=64, blank=True, default="", db_default="")

    class Meta:
        indexes = [
            models.Index(fields=["campaign", "state", "lane"]),
            models.Index(fields=["campaign", "state", "account"]),
            models.Index(fields=["campaign", "run_key"]),
        ]

    def __str__(self) -> str:
        return f"ProviderReservation({self.pk}, {self.lane}, {self.state})"
