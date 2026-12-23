"""Reads a Proposal or paper for UniLink as soon as it may be read (IR-1455, ADR-081 §7).

Any one of ADR-081's conditions can be the last one met: the owner's switch, a
release, a consent or a return to review. So this listens to the Record and
checks the whole rule, whichever act saved it. A write by ``.update()`` sends no
signal and must call `profiles.queue_on_commit` itself.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver

from . import profiles

#: What ADR-081's rule reads, and the text itself.
_FIELDS = {
    "record_type", "pipeline_status", "is_deleted", "proposal_visibility", "is_embargoed",
    "embargo_released_at", "is_ip", "ip_released_at", "ai_consent", "title", "abstract",
}


@receiver(post_save, sender="records.Record", dispatch_uid="ai.unilink.profile")
def _record_saved(sender, instance, raw=False, update_fields=None, **kwargs):
    if not raw and (update_fields is None or _FIELDS & set(update_fields)):
        profiles.queue_on_commit(instance.pk)
