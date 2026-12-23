"""Discover's Proposals section: summary cards of Discoverable Proposals (ADR-032 §8, IR-1453)."""

import django_filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, serializers
from rest_framework.filters import SearchFilter

from .filters import NumberInFilter
from .models import Record
from .proposal_visibility import STATUS_LABEL


class ProposalSummarySerializer(serializers.ModelSerializer):
    """The whole card. Never add a file, version, review, flag or contact field."""

    classification_name = serializers.CharField(source="classification.name", read_only=True, default=None)
    authors = serializers.SerializerMethodField()
    status_label = serializers.SerializerMethodField()

    class Meta:
        model = Record
        fields = ["id", "title", "abstract", "classification_name", "authors", "pipeline_status", "status_label"]

    def get_authors(self, record) -> list[str]:
        return [author.name for author in record.authors.all()]

    def get_status_label(self, record) -> str:
        return STATUS_LABEL


class ProposalFilter(django_filters.FilterSet):
    """Area only. `RecordFilter` would tell a stranger which Proposals carry an IP mark."""

    classification = NumberInFilter(field_name="classification_id", lookup_expr="in")

    class Meta:
        model = Record
        fields = ["classification"]


class ProposalListView(generics.ListAPIView):
    """GET /records/proposals/?search=&classification=1,5  -- newest first, any signed-in user."""

    serializer_class = ProposalSummarySerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_class = ProposalFilter
    search_fields = ["title", "abstract", "authors__name"]

    def get_queryset(self):
        return (
            Record.objects.discoverable_proposals()
            .select_related("classification")
            .prefetch_related("authors")
            .order_by("-created_at", "-pk")
        )
