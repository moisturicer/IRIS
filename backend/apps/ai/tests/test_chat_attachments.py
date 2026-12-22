"""A reader's own images for Ask IRIS, in Django (IR-1444, ADR-080)."""

import io
import uuid
from datetime import timedelta

import pytest
from django.conf import settings as configured
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from apps.ai.figure_image import MAX_BYTES, MAX_EDGE
from apps.ai.models import ChatAttachment
from apps.ai.tasks import delete_unsent_attachments
from apps.ai.views import attachments as views
from apps.audit.models import AuditEvent
from apps.documents.scanning import EICAR, UNAVAILABLE, UNSAFE, FakeScanner, use_scanner
from core.enums import RoleName
from .corpus import make_user
from .test_figure_image import picture

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]

GPS = 0x8825


@pytest.fixture(autouse=True)
def fresh_throttles():
    cache.clear()
    yield
    cache.clear()


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def upload(user, data=None, name="board.jpg", content_type="image/jpeg"):
    file = SimpleUploadedFile(name, picture(800, 600) if data is None else data, content_type=content_type)
    return client_for(user).post(reverse("ai-attachments"), {"image": file}, format="multipart")


def one(user, **kw):
    kw = {"data": picture(40, 30), "media_type": "image/jpeg", "width": 40, "height": 30, **kw}
    return ChatAttachment.objects.create(owner=user, **kw)


def path(attachment):
    return reverse("ai-attachment", args=[getattr(attachment, "pk", attachment)])


# --- Uploading ----------------------------------------------------------------------


def test_an_image_is_stored_for_its_owner_and_shown_back():
    reader = make_user("attach@cit.edu")
    response = upload(reader)
    assert response.status_code == 201
    assert set(response.data) == {"id", "width", "height"}
    stored = ChatAttachment.objects.get(pk=response.data["id"])
    assert (stored.owner, stored.conversation_id, stored.media_type) == (reader, None, "image/jpeg")
    shown = client_for(reader).get(path(stored))
    assert shown.status_code == 200 and shown.content == bytes(stored.data)
    assert shown["Content-Type"] == "image/jpeg"
    assert shown["X-Content-Type-Options"] == "nosniff"
    assert "no-store" in shown["Cache-Control"] and "private" in shown["Cache-Control"]


def test_what_is_stored_was_drawn_again_without_the_photos_details():
    photo = Image.new("RGB", (800, 600), "red")
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"
    exif.get_ifd(GPS)[1] = "N"
    out = io.BytesIO()
    photo.save(out, "JPEG", exif=exif, comment=b"taken at home")
    assert b"PhoneMaker" in out.getvalue() and b"taken at home" in out.getvalue()
    response = upload(make_user("exif@cit.edu"), out.getvalue())
    kept = bytes(ChatAttachment.objects.get(pk=response.data["id"]).data)
    assert b"PhoneMaker" not in kept and b"taken at home" not in kept
    assert not Image.open(io.BytesIO(kept)).getexif()


def test_a_photo_taken_sideways_is_stored_upright():
    exif = Image.Exif()
    exif[0x0112] = 6
    out = io.BytesIO()
    Image.new("RGB", (800, 400), "red").save(out, "JPEG", exif=exif)
    response = upload(make_user("sideways@cit.edu"), out.getvalue())
    assert (response.data["width"], response.data["height"]) == (400, 800)


def test_a_large_photo_is_shrunk():
    response = upload(make_user("large@cit.edu"), picture(4000, 3000))
    stored = ChatAttachment.objects.get(pk=response.data["id"])
    assert max(stored.width, stored.height) <= MAX_EDGE and len(stored.data) <= MAX_BYTES


def test_a_png_is_accepted():
    assert upload(make_user("png@cit.edu"), picture(300, 200, "PNG", "RGBA"), "a.png", "image/png").status_code == 201


@pytest.mark.parametrize("data", [
    b"not an image", b"%PDF-1.7 fake", picture(300, 200)[:200], picture(300, 200, "GIF"), picture(300, 200, "WEBP"),
    b"<svg xmlns='http://www.w3.org/2000/svg'/>"])
def test_anything_but_a_readable_jpeg_or_png_is_refused(data):
    response = upload(make_user("wrong@cit.edu"), data)
    assert response.status_code == 400 and views.NOT_AN_IMAGE in str(response.data)
    assert not ChatAttachment.objects.exists()


def test_a_file_over_the_limit_is_refused_before_it_is_read(monkeypatch):
    monkeypatch.setattr(views, "UPLOAD_MAX_BYTES", 100)
    response = upload(make_user("heavy@cit.edu"))
    assert response.status_code == 400 and views.TOO_LARGE in str(response.data)


def test_a_missing_file_is_refused():
    response = client_for(make_user("none@cit.edu")).post(reverse("ai-attachments"), {}, format="multipart")
    assert response.status_code == 400


def test_a_flagged_file_is_refused_and_audited():
    reader = make_user("unsafe@cit.edu")
    response = upload(reader, EICAR)
    assert response.status_code == 400 and UNSAFE in str(response.data)
    event = AuditEvent.objects.get(event_type=AuditEvent.UPLOAD_REFUSED_UNSAFE)
    assert event.user == reader and event.metadata["where"] == "chat_attachment"
    assert not ChatAttachment.objects.exists()


def test_a_scanner_that_does_not_answer_refuses_the_upload():
    with use_scanner(FakeScanner(down=True)):
        response = upload(make_user("down@cit.edu"))
    assert response.status_code == 400 and UNAVAILABLE in str(response.data)
    assert not ChatAttachment.objects.exists()


def test_uploads_are_limited_by_the_hour(monkeypatch):
    monkeypatch.setattr(views.AttachmentUploadThrottle, "get_rate", lambda self: "2/hour")
    reader = make_user("busy@cit.edu")
    assert [upload(reader).status_code for _ in range(3)] == [201, 201, 429]
    # Looking at one is not an upload.
    assert client_for(reader).get(path(ChatAttachment.objects.first())).status_code == 200
    assert configured.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["ai_attachment"] == "60/hour"


# --- Whose it is --------------------------------------------------------------------


@pytest.mark.parametrize("role", [None, RoleName.ADVISER, RoleName.RDCO, RoleName.SYSTEM_ADMIN])
def test_anyone_else_gets_the_404_of_an_image_that_does_not_exist(role):
    mine = one(make_user("owner@cit.edu"))
    client = client_for(make_user("someone@cit.edu", role) if role else make_user("someone@cit.edu"))
    for method in (client.get, client.delete):
        refused, missing = method(path(mine)), method(path(uuid.uuid4()))
        assert refused.status_code == missing.status_code == 404 and refused.data == missing.data
    assert ChatAttachment.objects.filter(pk=mine.pk).exists()


# --- Removing -----------------------------------------------------------------------


def test_an_unsent_image_is_deleted_at_once_and_a_sent_one_is_not():
    reader = make_user("remove@cit.edu")
    unsent, sent = one(reader), one(reader, conversation_id=uuid.uuid4())
    assert client_for(reader).delete(path(unsent)).status_code == 204
    assert client_for(reader).delete(path(sent)).status_code == 409
    assert list(ChatAttachment.objects.all()) == [sent]


def test_only_images_left_unsent_for_a_day_are_swept():
    reader = make_user("sweep@cit.edu")
    old, sent, new = one(reader), one(reader, conversation_id=uuid.uuid4()), one(reader)
    ChatAttachment.objects.filter(pk__in=[old.pk, sent.pk]).update(created_at=timezone.now() - timedelta(hours=25))
    delete_unsent_attachments()
    assert set(ChatAttachment.objects.all()) == {sent, new}


def test_the_sweep_runs_every_hour():
    entry = configured.CELERY_BEAT_SCHEDULE["unsent-chat-attachments"]
    assert entry["task"] == delete_unsent_attachments.name and len(entry["schedule"].hour) == 24
