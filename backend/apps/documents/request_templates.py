"""
A requester's own Template on a requested document (IR-1381, ADR-022
Amendment 11).

Whoever asks for a document may give the Template for it: a file they upload
with the request, or one of their own My Templates (ADR-063 decision 8). Either
way the item keeps **its own copy**, made when the request is added, so a later
edit or removal on My Templates never changes what the owner was asked to fill
in. The file rules and the malware scan are My Templates' (`template_rules`).

Read by anyone who can read the request itself: its owners and the parties
taking part (`may_read_requests`), and an unsent draft only by its asker
(`requests_for`). Everyone else gets the 404 of a missing item.
"""

from __future__ import annotations

from typing import Optional

from django.core.files.base import ContentFile

from . import template_rules as rules
from .adviser_templates import own_template
from .models import DocumentRequestItem
from .requests import DocumentRequestError, may_read_requests, requests_for
from .template_files import display_name

NOT_YOURS = "That template is not one of your My Templates."
ONE_SOURCE = "Give a document one template: a file or one of your My Templates."


def template_for(user, *, file=None, my_template=None) -> tuple[Optional[object], str]:
    """
    The Template one requested item will carry, as `(file, name)`, or
    `(None, "")` for none. Checked and scanned here, before the request's
    transaction opens, so an unsafe file's audit is never rolled back.
    """
    if file is not None and my_template is not None:
        raise DocumentRequestError(ONE_SOURCE)
    if file is not None:
        rules.check_file(file, user, where="request_template", error=DocumentRequestError)
        return file, display_name(file.name)
    if my_template is not None:
        template = own_template(user, my_template)
        if template is None or not template.file:
            raise DocumentRequestError(NOT_YOURS)
        with template.file.open("rb") as stored:
            copy = ContentFile(stored.read(), name=template.file_name)
        return copy, display_name(template.file_name)
    return None, ""


def readable_item(pk, user) -> Optional[DocumentRequestItem]:
    """The item, if `user` may read its request and it carries a Template; else None."""
    item = (
        DocumentRequestItem.objects.filter(pk=pk).exclude(template="")
        .select_related("request__record").first()
    )
    if item is None:
        return None
    record = item.request.record
    from apps.records.models import Record

    # The same two gates as the request list: the Record through
    # `visible_to()`, then participation in its requests.
    if not Record.objects.visible_to(user).filter(pk=record.pk).exists():
        return None
    if not may_read_requests(record, user):
        return None
    if not requests_for(record, user).filter(pk=item.request_id).exists():
        return None
    return item
