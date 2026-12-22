"""A reader's own image for a question in Ask IRIS or Paper Chat (IR-1444, ADR-080)."""

import uuid

from django.conf import settings
from django.db import models


class ChatAttachment(models.Model):
    """
    The small copy IRIS drew, never the file as uploaded.

    Django writes and serves it. The AI runtime binds it to a Conversation when
    the question is sent, reads it for the model and deletes it with the
    Conversation, always as its owner (row policy in `ai/0053`).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_attachments")
    #: The runtime's Conversation (`iris_ai.conversation`) it was sent in; NULL until then.
    conversation_id = models.UUIDField(null=True, blank=True)
    data = models.BinaryField()
    media_type = models.CharField(max_length=20)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["conversation_id"], name="chatattachment_conversation"),
            models.Index(fields=["created_at"], name="chatattachment_unsent",
                         condition=models.Q(conversation_id__isnull=True)),
        ]
