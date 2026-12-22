"""Shrinking a Figure to the approved size (IR-1440)."""

import io

import pytest
from PIL import Image

from apps.ai import figure_image
from apps.ai.figure_image import MAX_BYTES, MAX_EDGE, MAX_PATCHES, Unusable, fitted, patches


def picture(width, height, fmt="JPEG", mode="RGB", colour="white"):
    out = io.BytesIO()
    Image.new(mode, (width, height), colour).save(out, fmt)
    return out.getvalue()


def noise(width, height):
    out = io.BytesIO()
    Image.effect_noise((width, height), 120).convert("RGB").save(out, "JPEG", quality=95)
    return out.getvalue()


def test_an_image_that_already_fits_is_sent_as_stored():
    data = picture(800, 600)
    image = fitted(data)
    assert (image.data, image.media_type, image.width, image.height) == (data, "image/jpeg", 800, 600)


@pytest.mark.parametrize("size", [(2236, 900), (1568, 1568), (900, 4000), (1569, 10)])
def test_a_larger_image_is_shrunk_to_both_limits_and_keeps_its_shape(size):
    image = fitted(picture(*size))
    assert max(image.width, image.height) <= MAX_EDGE
    assert patches(image.width, image.height) <= MAX_PATCHES
    assert image.width / image.height == pytest.approx(size[0] / size[1], rel=0.12)
    assert Image.open(io.BytesIO(image.data)).size == (image.width, image.height)


def test_a_heavy_image_is_compressed_to_the_byte_limit():
    data = noise(1000, 800)
    assert len(data) > MAX_BYTES
    assert len(fitted(data).data) <= MAX_BYTES


def test_a_transparent_chart_is_drawn_on_white_and_other_formats_become_jpeg():
    image = fitted(picture(2000, 500, "PNG", "RGBA", (0, 0, 0, 0)))
    assert image.media_type == "image/jpeg"
    assert Image.open(io.BytesIO(image.data)).getpixel((5, 5)) == (255, 255, 255)
    assert fitted(picture(100, 100, "GIF", "P", 0)).media_type == "image/jpeg"


@pytest.mark.parametrize("data", [b"", b"not an image", b"\x89PNG\r\n\x1a\n", picture(400, 400)[:300]])
def test_a_broken_file_is_unusable(data):
    with pytest.raises(Unusable):
        fitted(data)


def test_an_enormous_image_is_refused_before_it_is_decoded(monkeypatch):
    monkeypatch.setattr(figure_image, "MAX_PIXELS", 100)
    with pytest.raises(Unusable):
        fitted(picture(50, 50))
