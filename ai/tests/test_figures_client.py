"""Asking Django for a paper's Figures (IR-1440)."""

import asyncio
import base64
from types import SimpleNamespace

import httpx
import pytest

from ai.research.figures import MAX_BYTES, DjangoFigures, FiguresUnreachable, Listed, from_settings

DATA = base64.b64encode(b"\xff\xd8\xff image").decode()
BODY = {"id": 5, "page": 7, "caption": "Figure 3. Accuracy", "media_type": "image/jpeg",
        "width": 800, "height": 600, "data": DATA}


def client(answer):
    seen = []

    def respond(request):
        seen.append(request)
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    return DjangoFigures("http://backend:8000/", "iris.example.edu", "s3cret",
                         transport=httpx.MockTransport(respond)), seen


def opened(answer):
    return asyncio.run(client(answer)[0].opened("grant", 9, 5))


def listed(answer):
    return asyncio.run(client(answer)[0].listed("grant", 9))


def test_each_call_carries_the_secret_the_grant_and_a_host_django_answers():
    figures, seen = client(BODY)
    found, image = asyncio.run(figures.opened("grant", 9, 5))
    assert str(seen[0].url) == "http://backend:8000/api/v1/ai/internal/records/9/figures/5/"
    assert {k: seen[0].headers[k] for k in (
        "host", "x-forwarded-proto", "x-iris-service-secret", "x-iris-reader-grant")} == {
        "host": "iris.example.edu", "x-forwarded-proto": "https",
        "x-iris-service-secret": "s3cret", "x-iris-reader-grant": "grant"}
    assert found == Listed(5, 7, "Figure 3. Accuracy")
    assert (image.ref, image.tokens, image.url) == ((9, 5), 638, f"data:image/jpeg;base64,{DATA}")
    assert DATA not in repr(image)


def test_a_list_keeps_only_id_page_and_caption():
    body = {"figures": [{"id": 5, "page": 7, "caption": "", "description": "A machine wrote this."}]}
    assert listed(body) == (Listed(5, 7, ""),)


def test_a_refusal_is_a_missing_figure_and_a_failure_is_an_outage():
    assert opened(httpx.Response(404)) is None and listed(httpx.Response(404)) is None
    for failure in (httpx.Response(500), httpx.Response(302, headers={"location": "http://elsewhere/"}),
                    httpx.Response(200, content=b"<html>"), httpx.Response(200, json=[]),
                    httpx.ConnectError("grant s3cret"), httpx.ReadTimeout("slow")):
        with pytest.raises(FiguresUnreachable) as refused:
            opened(failure)
        assert "s3cret" not in str(refused.value)
    # The worker's tools treat it as a failed step, not as an end of the run.
    assert issubclass(FiguresUnreachable, OSError)


@pytest.mark.parametrize("change", [
    {"id": 6}, {"media_type": "image/svg+xml"}, {"width": 2000}, {"width": 1568, "height": 1568}, {"height": 0},
    {"data": "not base64!"}, {"data": ""}, {"data": base64.b64encode(b"x" * (MAX_BYTES + 1)).decode()},
    {"page": "7"}])
def test_an_image_django_would_not_send_is_a_missing_figure(change):
    assert opened({**BODY, **change}) is None


def test_figures_need_the_url_the_host_and_the_secret():
    full = {"RUNS_FIGURES_URL": "http://backend:8000", "RUNS_FIGURES_HOST": "localhost", "SERVICE_SECRET": "s"}
    assert from_settings(SimpleNamespace(**full)) is not None
    for name in full:
        assert from_settings(SimpleNamespace(**{**full, name: " "})) is None
