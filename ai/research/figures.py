"""A paper's Figures, asked of Django under the reader's own grant (IR-1440, ADR-049).

The runtime holds no manuscript files. Django checks the reader, consent,
embargo and Manuscript revision on every call, and answers each refusal as a
Figure that does not exist. No redirect is followed and nothing is retried.
"""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from typing import Optional

import httpx

from ai.domain.figures import Image

MEDIA_TYPES = ("image/jpeg", "image/png")
#: Django shrinks to 1,568 px and 180,000 bytes; anything over is not what it sends.
MAX_EDGE = 1568
MAX_TOKENS = 1568
MAX_BYTES = 180_000


class FiguresUnreachable(ConnectionError):
    """Django did not answer: an outage, not a missing Figure."""


@dataclass(frozen=True)
class Listed:
    figure_id: int
    page: int
    #: As printed; empty when the Figure has none.
    caption: str


class DjangoFigures:
    def __init__(self, url: str, host: str, secret: str, *, timeout: float = 10, transport=None):
        if not (url.strip() and host.strip() and secret.strip()):
            raise ValueError("a URL, a host and the service secret are required")
        self._url = url.strip().rstrip("/")
        # Django answers only its public host names, over what it takes for HTTPS.
        self._headers = {"Host": host.strip(), "X-Forwarded-Proto": "https",
                         "X-IRIS-Service-Secret": secret.strip(), "Accept": "application/json"}
        self._timeout = timeout
        self._transport = transport

    async def listed(self, grant: str, record_id: int) -> Optional[tuple[Listed, ...]]:
        """Every Figure of the paper in page order, or None when the reader may not have them."""
        body = await self._get(grant, f"{int(record_id)}/figures/")
        if body is None:
            return None
        try:
            return tuple(_listed(entry) for entry in body["figures"])
        except (KeyError, TypeError, ValueError):
            raise FiguresUnreachable("malformed") from None

    async def opened(self, grant: str, record_id: int, figure_id: int) -> Optional[tuple[Listed, Image]]:
        """One Figure and its image, or None when it is missing, refused or not a usable image."""
        body = await self._get(grant, f"{int(record_id)}/figures/{int(figure_id)}/")
        if body is None:
            return None
        try:
            found = _listed(body)
            image = Image(int(record_id), found.figure_id, body["media_type"], int(body["width"]),
                          int(body["height"]), body["data"])
            size = len(base64.b64decode(image.data, validate=True))
        except (KeyError, TypeError, ValueError, binascii.Error):
            return None
        usable = (found.figure_id == figure_id and image.media_type in MEDIA_TYPES and 0 < size <= MAX_BYTES
                  and min(image.width, image.height) > 0 and max(image.width, image.height) <= MAX_EDGE
                  and image.tokens <= MAX_TOKENS)
        return (found, image) if usable else None

    async def _get(self, grant: str, path: str) -> Optional[dict]:
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                response = await client.get(f"{self._url}/api/v1/ai/internal/records/{path}",
                                            headers={**self._headers, "X-IRIS-Reader-Grant": grant})
            if response.status_code == 404:
                return None
            if response.status_code != 200:
                raise FiguresUnreachable(f"status {response.status_code}")
            body = response.json()
        except httpx.HTTPError as failure:
            # The type alone: a message may carry the request.
            raise FiguresUnreachable(type(failure).__name__) from None
        except ValueError:
            raise FiguresUnreachable("malformed") from None
        if not isinstance(body, dict):
            raise FiguresUnreachable("malformed")
        return body


def _listed(entry) -> Listed:
    if type(entry["id"]) is not int or type(entry["page"]) is not int or not isinstance(entry["caption"], str):
        raise ValueError("figure")
    return Listed(entry["id"], entry["page"], entry["caption"])


def from_settings(settings) -> Optional[DjangoFigures]:
    """None unless the URL, the host and the secret are all set: figures then read as unavailable."""
    values = [str(getattr(settings, name, "") or "").strip()
              for name in ("RUNS_FIGURES_URL", "RUNS_FIGURES_HOST", "SERVICE_SECRET")]
    return DjangoFigures(*values) if all(values) else None
