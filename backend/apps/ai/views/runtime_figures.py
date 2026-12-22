"""A paper's Figures for the AI runtime, which holds no manuscript files (IR-1440, ADR-049).

Each call proves two things: the service secret says the runtime is calling,
and the reader's own grant, checked by PostgreSQL, says for whom. Reader,
consent, embargo and Manuscript revision are then decided again on every call,
so access withdrawn mid-answer stops the next one. Every refusal is the 404 of
a missing Figure. The stored machine description is never sent.
"""

import base64
import logging
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import Http404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts import notice, sessions
from apps.ai.figure_image import Unusable, fitted
from apps.ai.grants import database, issue, reads
from apps.ai.policy.outbound import disclosure_permits
from apps.records.versions import served_manuscript_revision

log = logging.getLogger(__name__)

SECRET_HEADER = "X-IRIS-Service-Secret"
GRANT_HEADER = "X-IRIS-Reader-Grant"
CAPTION_CHARS = 500


def _reader(request):
    """(user, Paper Chat scope or None) of the grant this call carries, or a 404."""
    expected = str(getattr(settings, "AI_GATEWAY_SERVICE_SECRET", "") or "")
    given = request.headers.get(SECRET_HEADER, "")
    if not expected or not secrets.compare_digest(given.encode(), expected.encode()):
        raise Http404
    token = request.headers.get(GRANT_HEADER, "")
    claims = database.verify(token, issue.READER_SESSION) if token else None
    if claims is None:
        raise Http404
    user = get_user_model().objects.filter(pk=claims["sub"]).first()
    if user is None:
        raise Http404
    # No authentication class runs here, so its account and data-notice rules (ADR-054 decision 3) do.
    try:
        sessions.require_eligible_account(user)
    except sessions.SessionEnded:
        raise Http404 from None
    if notice.requires_answer(user):
        raise Http404
    return user, claims.get("rec")


def _figures(request, pk):
    """The Figures of Record `pk` this reader may have sent to the model now, or a 404."""
    from apps.documents.models import DocumentKind, ExtractionFigure

    user, scope = _reader(request)
    if scope is not None and int(scope) != pk:
        raise Http404
    record = reads.research_records(user, scope_record_id=pk).first()
    if record is None or not disclosure_permits(record):
        raise Http404
    revision = served_manuscript_revision(record, user)
    if revision is None:
        raise Http404
    return ExtractionFigure.objects.filter(
        extraction__record=record, extraction__kind=DocumentKind.MANUSCRIPT, source_revision=revision)


def _shown(figure) -> dict:
    return {"id": figure.pk, "page": figure.page, "caption": figure.caption.strip()[:CAPTION_CHARS]}


class _RuntimeView(APIView):
    """No session or JWT is read here: `_reader` is the whole authentication."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes: list = []


class RuntimeFigureListView(_RuntimeView):
    """GET /api/v1/ai/internal/records/<id>/figures/ -- id, page and printed caption, in page order."""

    def get(self, request, pk):
        figures = [_shown(figure) for figure in _figures(request, pk)]
        return Response({"figures": figures}, headers={"Cache-Control": "no-store"})


class RuntimeFigureView(_RuntimeView):
    """GET /api/v1/ai/internal/records/<id>/figures/<figure_id>/ -- one image, shrunk to the approved size."""

    def get(self, request, pk, figure_id):
        figure = _figures(request, pk).filter(pk=figure_id).first()
        if figure is None:
            raise Http404
        try:
            with figure.image.open("rb") as stored:
                image = fitted(stored.read())
        except (OSError, Unusable) as failure:
            # A lost or broken file is a missing Figure to the runtime; the operator gets the id.
            log.warning("figure %s cannot be sent: %s", figure.pk, type(failure).__name__)
            raise Http404 from None
        return Response({
            **_shown(figure), "media_type": image.media_type, "width": image.width, "height": image.height,
            "data": base64.b64encode(image.data).decode("ascii"),
        }, headers={"Cache-Control": "no-store"})
