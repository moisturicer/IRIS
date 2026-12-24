"""The Conversation endpoints (ADR-019).

Scoped querysets through `owned_by` are the whole authorization, so a refusal is a
404. Staff are excluded: a transcript records what someone asked about
confidential IP.
"""
from django.db import transaction
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.ai.models import Conversation
from apps.ai.serializers import (
    ConversationDetailSerializer,
    ConversationSerializer,
)


class ConversationListView(generics.ListAPIView):
    """
    GET  /api/v1/ai/conversations/?record=<id>   — the caller's own, most recent first

    Read-only since IR-957: the AI runtime keeps its own Conversations, so a
    Django Conversation is history a reader can open, rename or delete, never
    a new place to ask.
    """

    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        queryset = Conversation.objects.owned_by(self.request.user)
        # `?record=` narrows to one paper; a malformed id matches nothing.
        record_param = self.request.query_params.get("record")
        if record_param is not None:
            try:
                queryset = queryset.filter(record_id=int(record_param))
            except (TypeError, ValueError):
                return queryset.none()
        return queryset


class ConversationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/v1/ai/conversations/<pk>/   — the conversation and its Turns
    PATCH  /api/v1/ai/conversations/<pk>/   — rename it
    DELETE /api/v1/ai/conversations/<pk>/   — and its Turns with it
    """

    serializer_class = ConversationDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.owned_by(self.request.user)

    def perform_destroy(self, instance):
        # Lock before collecting the cascade, in the order a finishing queued run takes it,
        # so its Turn is either collected here or never written.
        with transaction.atomic():
            Conversation.objects.select_for_update().filter(pk=instance.pk).first()
            instance.delete()
