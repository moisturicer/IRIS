"""Figures as Django serves them to the AI runtime (IR-1440, ADR-049).

Every refusal must be the 404 of a Figure that does not exist, whoever asks.
"""

import base64
import uuid

import pytest
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import DataNotice, User
from apps.ai.grants import issue
from apps.documents.models import DocumentKind, ExtractionFigure, PdfExtraction
from apps.records.models import Record, RecordOwner, RecordVersion
from core.enums import PipelineStatus, RoleName
from .corpus import make_user, released_for_ai
from .test_figure_image import picture

pytestmark = [pytest.mark.db_required, pytest.mark.django_db(transaction=True)]

SECRET = "test-only-service-secret"
JPEG = picture(800, 600)


@pytest.fixture
def figures(grant_keys, tmp_path):
    grant_keys.AI_GATEWAY_SERVICE_SECRET = SECRET
    grant_keys.MEDIA_ROOT = str(tmp_path)
    return grant_keys


def a_paper(title="Flood forecasting", owner=None, status=PipelineStatus.PUBLISHED):
    record = Record.objects.create(
        title=title, added_by=owner, pipeline_status=status, manuscript_revision=uuid.uuid4(),
        abstract_file=SimpleUploadedFile("thesis.pdf", b"%PDF-1.7 fake", content_type="application/pdf"))
    if owner is not None:
        RecordOwner.objects.create(record=record, user=owner, is_primary=True)
    return released_for_ai(record)


def a_figure(record, *, page=7, caption="Figure 3. Accuracy by epoch", data=JPEG, revision=None):
    extraction, _ = PdfExtraction.objects.get_or_create(
        record=record, kind=DocumentKind.MANUSCRIPT,
        defaults={"status": "done", "source_revision": record.manuscript_revision})
    figure = ExtractionFigure(
        extraction=extraction, source_revision=revision or record.manuscript_revision, page=page,
        caption=caption, media_type="image/jpeg", description="A machine wrote this: accuracy hits 91%.")
    figure.image.save("figure.jpg", ContentFile(data), save=False)
    figure.save()
    return figure


def get(name, *ids, reader=None, scope=None, secret=SECRET, token=None):
    headers = {} if secret is None else {"X-IRIS-Service-Secret": secret}
    if reader is not None or token is not None:
        headers["X-IRIS-Reader-Grant"] = token or issue.reader_session_grant(reader, scope).token
    return APIClient().get(reverse(name, args=ids), headers=headers)


def opened(reader, record, figure, **kw):
    return get("ai-runtime-figure", record.pk, figure.pk, reader=reader, **kw)


def missing(reader):
    """What a Figure that does not exist answers."""
    return get("ai-runtime-figure", 10**9, 10**9, reader=reader)


def assert_missing(response, reader):
    assert response.status_code == 404
    assert response.content == missing(reader).content


def test_the_runtime_gets_the_image_and_the_printed_caption_only(figures):
    reader = make_user("rf-reader@cit.edu")
    record = a_paper()
    figure = a_figure(record)
    a_figure(record, page=2, caption="")
    listed = get("ai-runtime-figures", record.pk, reader=reader)
    assert [(f["page"], f["caption"]) for f in listed.json()["figures"]] == [
        (2, ""), (7, "Figure 3. Accuracy by epoch")]
    response = opened(reader, record, figure)
    assert response.status_code == 200
    body = response.json()
    assert base64.b64decode(body.pop("data")) == JPEG
    assert body == {"id": figure.pk, "page": 7, "caption": "Figure 3. Accuracy by epoch",
                    "media_type": "image/jpeg", "width": 800, "height": 600}
    assert b"machine" not in response.content + listed.content
    assert response["Cache-Control"] == "no-store"


@pytest.mark.parametrize("role", [
    RoleName.STUDENT, RoleName.ADVISER, RoleName.KTTO, RoleName.RDCO, RoleName.ITSO, RoleName.IERC])
def test_every_role_reads_a_published_papers_figure_and_no_role_one_the_ai_may_not_read(figures, role):
    owner, reader = make_user("rf-owner@cit.edu"), make_user("rf-role@cit.edu", role)
    public, in_review = a_paper(), a_paper("In review", owner, PipelineStatus.IN_REVIEW)
    assert opened(reader, public, a_figure(public)).status_code == 200
    # Office staff may read this paper in IRIS; the AI may not until it is published (ADR-052).
    hidden = a_figure(in_review)
    assert_missing(opened(reader, in_review, hidden), reader)
    assert_missing(opened(owner, in_review, hidden), owner)
    refused = get("ai-runtime-figures", in_review.pk, reader=reader)
    assert (refused.status_code, refused.content) == (404, missing(reader).content)


@pytest.mark.parametrize("change", [
    {"ai_consent": False}, {"ai_consent": None}, {"is_embargoed": True, "embargo_released_at": None},
    {"is_deleted": True}, {"pipeline_status": PipelineStatus.DRAFT}])
def test_access_withdrawn_between_two_calls_stops_the_second(figures, change):
    reader = make_user("rf-withdrawn@cit.edu")
    record = a_paper()
    figure = a_figure(record)
    assert opened(reader, record, figure).status_code == 200
    Record.objects.filter(pk=record.pk).update(**change)
    assert_missing(opened(reader, record, figure), reader)
    assert get("ai-runtime-figures", record.pk, reader=reader).status_code == 404


def test_a_replaced_manuscripts_figure_is_missing(figures):
    reader = make_user("rf-replaced@cit.edu")
    record = a_paper()
    figure = a_figure(record)
    Record.objects.filter(pk=record.pk).update(manuscript_revision=uuid.uuid4())
    assert_missing(opened(reader, record, figure), reader)
    assert get("ai-runtime-figures", record.pk, reader=reader).json() == {"figures": []}


def test_while_a_revision_awaits_submission_the_submitted_figures_are_served(figures):
    owner, reader = make_user("rf-revising@cit.edu"), make_user("rf-public@cit.edu")
    record = a_paper(owner=owner)
    submitted = a_figure(record)
    RecordVersion.objects.create(record=record, number=1, manuscript=record.abstract_file.name,
                                 manuscript_revision=record.manuscript_revision)
    record.abstract_file = SimpleUploadedFile("revised.pdf", b"%PDF-1.7 other", content_type="application/pdf")
    record.manuscript_revision = uuid.uuid4()
    record.save()
    assert opened(reader, record, submitted).status_code == 200
    assert_missing(opened(owner, record, submitted), owner)


def test_a_paper_chat_grant_opens_its_own_papers_figures_only(figures):
    reader = make_user("rf-scope@cit.edu")
    chosen, other = a_paper(), a_paper("Elsewhere")
    mine, theirs = a_figure(chosen), a_figure(other)
    assert opened(reader, chosen, mine, scope=chosen.pk).status_code == 200
    assert_missing(opened(reader, other, theirs, scope=chosen.pk), reader)
    # A Figure is reached only through its own paper.
    assert_missing(opened(reader, chosen, theirs), reader)


def test_a_caller_without_the_secret_or_a_live_grant_gets_the_same_404(figures):
    reader = make_user("rf-credentials@cit.edu")
    record = a_paper()
    figure = a_figure(record)
    for kw in ({"secret": None}, {"secret": ""}, {"secret": "wrong"}, {"secret": "wröng"}):
        assert_missing(opened(reader, record, figure, **kw), reader)
    for token in ("irg1.k1.e30.x", None):
        response = get("ai-runtime-figure", record.pk, figure.pk, token=token)
        assert_missing(response, reader)
    # A signed-in session is not the runtime.
    client = APIClient()
    client.force_authenticate(reader)
    assert_missing(client.get(reverse("ai-runtime-figure", args=[record.pk, figure.pk])), reader)


def _deactivate(user):
    User.objects.filter(pk=user.pk).update(is_active=False)


def _lock(user):
    User.objects.filter(pk=user.pk).update(is_locked=True)


def _publish_a_new_notice(user):
    latest = DataNotice.current()
    DataNotice.objects.create(number=latest.number + 1 if latest else 1, text="A newer data notice.")


@pytest.mark.parametrize("stop", [_deactivate, _lock, _publish_a_new_notice])
def test_a_grant_stops_working_when_its_reader_may_no_longer_use_iris(figures, stop):
    """Deactivated, locked, or not yet answering the current data notice (ADR-054 decision 3)."""
    reader, other = make_user("rf-stopped@cit.edu"), make_user("rf-other@cit.edu")
    record = a_paper()
    figure = a_figure(record)
    token = issue.reader_session_grant(reader).token
    assert get("ai-runtime-figure", record.pk, figure.pk, token=token).status_code == 200
    stop(reader)
    assert_missing(get("ai-runtime-figure", record.pk, figure.pk, token=token), other)
    assert get("ai-runtime-figures", record.pk, token=token).status_code == 404


def test_an_unset_secret_refuses_every_call(figures):
    figures.AI_GATEWAY_SERVICE_SECRET = ""
    reader = make_user("rf-unset@cit.edu")
    record = a_paper()
    for secret in ("", None, SECRET):
        assert opened(reader, record, a_figure(record), secret=secret).status_code == 404


def test_a_broken_or_lost_file_is_a_missing_figure(figures):
    reader = make_user("rf-broken@cit.edu")
    record = a_paper()
    assert_missing(opened(reader, record, a_figure(record, data=b"not an image")), reader)
    lost = a_figure(record)
    lost.image.storage.delete(lost.image.name)
    assert_missing(opened(reader, record, lost), reader)


def test_an_oversized_figure_arrives_within_the_approved_limits(figures):
    reader = make_user("rf-large@cit.edu")
    record = a_paper()
    body = opened(reader, record, a_figure(record, data=picture(2236, 1500))).json()
    assert max(body["width"], body["height"]) <= 1568


def test_an_embargo_with_a_review_date_still_refuses(figures):
    reader = make_user("rf-dated@cit.edu")
    record = a_paper()
    figure = a_figure(record)
    Record.objects.filter(pk=record.pk).update(
        is_embargoed=True, embargo_released_at=None, embargo_date_set_at=timezone.now(),
        embargoed_until=timezone.localdate() + timezone.timedelta(days=30))
    assert_missing(opened(reader, record, figure), reader)
