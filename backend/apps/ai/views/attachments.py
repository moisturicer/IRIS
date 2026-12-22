"""Images a reader attaches to a question in Ask IRIS or Paper Chat (IR-1444, ADR-080)."""

from django.http import Http404, HttpResponse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.ai.figure_image import Unusable, redrawn
from apps.ai.models import ChatAttachment

UPLOAD_MAX_BYTES = 10 * 1024 * 1024
MISSING = "Choose an image to attach."
TOO_LARGE = "This image is larger than 10 MB. Choose a smaller one."
NOT_AN_IMAGE = "This file can't be read as an image. Attach a JPEG or PNG."


class AttachmentUploadThrottle(UserRateThrottle):
    scope = "ai_attachment"


class ChatAttachmentUploadView(APIView):
    """POST /api/v1/ai/attachments/ -- multipart `image`; answers the id a question is sent with."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]
    throttle_classes = [*APIView.throttle_classes, AttachmentUploadThrottle]

    def post(self, request):
        from apps.documents.scanning import upload_problem

        file = request.FILES.get("image")
        if file is None:
            raise ValidationError({"image": [MISSING]})
        if file.size > UPLOAD_MAX_BYTES:
            raise ValidationError({"image": [TOO_LARGE]})
        problem = upload_problem(file, user=request.user, where="chat_attachment")
        if problem:
            raise ValidationError({"image": [problem]})
        try:
            image = redrawn(file.read())
        except Unusable:
            raise ValidationError({"image": [NOT_AN_IMAGE]}) from None
        stored = ChatAttachment.objects.create(
            owner=request.user, data=image.data, media_type=image.media_type, width=image.width, height=image.height)
        return Response({"id": str(stored.pk), "width": stored.width, "height": stored.height},
                        status=status.HTTP_201_CREATED)


class ChatAttachmentView(APIView):
    """GET or DELETE /api/v1/ai/attachments/<uuid>/ -- its owner alone; for anyone else it does not exist."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        image = ChatAttachment.objects.filter(owner=request.user, pk=pk).first()
        if image is None:
            raise Http404
        return HttpResponse(bytes(image.data), content_type=image.media_type, headers={
            "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})

    def delete(self, request, pk):
        """Only while unsent: a sent image goes with its conversation."""
        mine = ChatAttachment.objects.filter(owner=request.user, pk=pk)
        # One statement, so a question sent at the same moment keeps its image or loses it whole.
        deleted, _ = mine.filter(conversation_id__isnull=True).delete()
        if deleted:
            return Response(status=status.HTTP_204_NO_CONTENT)
        if not mine.exists():
            raise Http404
        return Response({"detail": "This image was already sent. Delete the conversation to delete it."},
                        status=status.HTTP_409_CONFLICT)
