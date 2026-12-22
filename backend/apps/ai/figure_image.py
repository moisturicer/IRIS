"""Shrink an image to what the answering model is sent: a Figure (IR-1440) or a reader's own (IR-1444)."""

from __future__ import annotations

import io
import math
import warnings
from dataclasses import dataclass

from PIL import Image, ImageOps

#: Approved 2026-12-22: 1,568 px on the long side.
MAX_EDGE = 1568
#: The model counts one token per 28 px square, so this also bounds the price of an image.
PATCH = 28
MAX_PATCHES = 1568
#: Base64 adds a third, and three images must fit the runtime's 1,000,000-byte request.
MAX_BYTES = 180_000
#: Refused before decoding: a larger image is not a cropped figure.
MAX_PIXELS = 50_000_000
QUALITIES = (85, 60)
FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png"}


class Unusable(Exception):
    """Not an image that can be sent."""


@dataclass(frozen=True)
class Fitted:
    data: bytes
    media_type: str
    width: int
    height: int


def patches(width: int, height: int) -> int:
    return math.ceil(width / PATCH) * math.ceil(height / PATCH)


def _size(width: int, height: int) -> tuple[int, int]:
    """The largest size of the same shape within both limits."""
    scale = min(1.0, MAX_EDGE / max(width, height))
    while True:
        size = max(1, round(width * scale)), max(1, round(height * scale))
        if patches(*size) <= MAX_PATCHES:
            return size
        scale *= 0.98


def fitted(data: bytes) -> Fitted:
    """`data` as it may be sent: unchanged when it already fits, else a smaller JPEG."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise Unusable("too large")
                image.load()
                size = _size(image.width, image.height)
                if size == image.size and len(data) <= MAX_BYTES and image.format in FORMATS:
                    return Fitted(data, FORMATS[image.format], *size)
                flat = _opaque(image)
    except Unusable:
        raise
    except Exception as failure:
        # Pillow raises many types on a damaged file; every one means the same here.
        raise Unusable(type(failure).__name__) from None
    return _jpeg(flat, size)


def redrawn(data: bytes) -> Fitted:
    """A reader's JPEG or PNG as a new, upright JPEG, so nothing of the file itself is kept (ADR-080)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=tuple(FORMATS)) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise Unusable("too large")
                image.load()
                upright = ImageOps.exif_transpose(image)
                if upright.mode.startswith("I;16"):
                    # 16-bit grey: scaled to 8 bits, or `convert` clips it to white.
                    upright = upright.point(lambda value: value / 256).convert("L")
                flat = _opaque(upright)
                # Pillow writes a photo's comment back from here.
                flat.info = {}
    except Unusable:
        raise
    except Exception as failure:
        raise Unusable(type(failure).__name__) from None
    return _jpeg(flat, _size(*flat.size))


def _jpeg(flat: Image.Image, size: tuple[int, int]) -> Fitted:
    # Less detail first, then fewer pixels, for the rare photo that stays heavy.
    for share in (1.0, 0.7, 0.5):
        scaled = max(1, round(size[0] * share)), max(1, round(size[1] * share))
        drawn = flat if flat.size == scaled else flat.resize(scaled, Image.Resampling.LANCZOS)
        for quality in QUALITIES:
            out = io.BytesIO()
            drawn.save(out, "JPEG", quality=quality)
            if out.tell() <= MAX_BYTES:
                return Fitted(out.getvalue(), "image/jpeg", *scaled)
    raise Unusable("too large")


def _opaque(image) -> Image.Image:
    """RGB on white, so a transparent chart does not turn black."""
    if image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info:
        layer = image.convert("RGBA")
        page = Image.new("RGB", layer.size, "white")
        page.paste(layer, mask=layer.getchannel("A"))
        return page
    return image.convert("RGB")
