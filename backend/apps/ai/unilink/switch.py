"""The off switch: while UniLink is off, its routes don't exist (IR-1453)."""

from django.conf import settings
from django.http import Http404


def require_enabled() -> None:
    """For a UniLink action on a view that isn't UniLink's own."""
    if not settings.AI_UNILINK_ENABLED:
        raise Http404


class UniLinkOffSwitch:
    """Put first on every UniLink view.

    It answers before sign-in is checked, so everyone gets the same 404.
    """

    def initial(self, request, *args, **kwargs):
        require_enabled()
        super().initial(request, *args, **kwargs)
