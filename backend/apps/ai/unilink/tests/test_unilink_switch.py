"""Off means the routes don't exist, for anyone (IR-1453)."""

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import URLPattern, get_resolver, path
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from apps.ai.unilink import UniLinkOffSwitch, require_enabled


class Example(UniLinkOffSwitch, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"ok": True})


class Forgotten(APIView):
    def get(self, request):
        return Response({"ok": True})


class WrongOrder(APIView, UniLinkOffSwitch):
    """`APIView.initial` runs instead, so the switch does nothing."""


urlpatterns = [path("api/v1/ai/unilink/example/", Example.as_view())]


def unguarded(patterns, prefix=""):
    """UniLink routes whose view doesn't run the switch."""
    found = []
    for pattern in patterns:
        route = prefix + str(pattern.pattern)
        if not isinstance(pattern, URLPattern):
            found += unguarded(pattern.url_patterns, route)
        elif "unilink" in route and (
            getattr(getattr(pattern.callback, "cls", None), "initial", None) is not UniLinkOffSwitch.initial
        ):
            found.append(route)
    return found


def test_it_is_off_by_default():
    assert settings.AI_UNILINK_ENABLED is False


@pytest.mark.django_db
@override_settings(ROOT_URLCONF=__name__)
def test_off_every_caller_and_method_gets_the_same_404_as_no_route():
    user = get_user_model().objects.create_user(email="unilink-switch@iris.test", password="x")
    signed_in = APIClient()
    signed_in.force_authenticate(user)
    for client in (APIClient(), signed_in):
        for method in ("get", "post", "delete", "options"):
            assert getattr(client, method)("/api/v1/ai/unilink/example/").status_code == 404
    with override_settings(AI_UNILINK_ENABLED=True):
        assert signed_in.get("/api/v1/ai/unilink/example/").status_code == 200
        assert APIClient().get("/api/v1/ai/unilink/example/").status_code == 401


def test_a_shared_view_can_ask_the_switch():
    from django.http import Http404

    with pytest.raises(Http404):
        require_enabled()
    with override_settings(AI_UNILINK_ENABLED=True):
        require_enabled()


def test_every_unilink_route_has_the_switch():
    # Empty until IR-1454 adds the routes; this is what holds them to it.
    assert unguarded(get_resolver().url_patterns) == []
    for view in (Forgotten, WrongOrder):
        assert unguarded([path("ai/unilink/example/", view.as_view())]) == ["ai/unilink/example/"]
    assert unguarded([path("ai/unilink/example/", Example.as_view())]) == []
