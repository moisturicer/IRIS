"""Fixtures shared by the HTTP-boundary suites; an imported fixture trips flake8 F811 (IR-295)."""

import pytest

from apps.ai.models import VECTOR_COLUMN_DIMENSIONS
from apps.ai.models.embedding_space import EmbeddingSpace
from apps.ai.providers.fakes import DeterministicEmbeddingProvider
from .grant_support import grant_db, grant_keys  # noqa: F401  shared fixtures (IR-717)


@pytest.fixture
def space(db):
    """The one active space; a database constraint forbids a second."""
    existing = EmbeddingSpace.objects.filter(state="active").first()
    if existing is not None:
        return existing
    return EmbeddingSpace.objects.create(
        model_id="fake-test", dimensions=VECTOR_COLUMN_DIMENSIONS,
        metric="cosine", state="active",
    )


@pytest.fixture
def embedder():
    return DeterministicEmbeddingProvider(dimensions=VECTOR_COLUMN_DIMENSIONS)


@pytest.fixture
def client_for():
    def _client(user):
        from rest_framework.test import APIClient

        client = APIClient()
        client.force_authenticate(user=user)
        return client

    return _client


# -- two Embedding Spaces for the activation suites (IR-739) -----------------------
# The plain builders are in `activation_support`.

ACTIVATION_OLD, ACTIVATION_NEW = "identity-old", "identity-new"


@pytest.fixture
def fresh_vector_indexes(db):
    """Start the HNSW indexes empty: rolled-back vectors stay in the graph until vacuumed
    and can fill a small scan before these rows are reached.
    """
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute("TRUNCATE ai_recordembedding, ai_recordspaceembedding, ai_chunkembedding")


@pytest.fixture
def active(fresh_vector_indexes):
    EmbeddingSpace.objects.all().delete()
    return EmbeddingSpace.objects.create(
        model_id=ACTIVATION_OLD, dimensions=VECTOR_COLUMN_DIMENSIONS, metric="cosine",
        state="active")


@pytest.fixture
def pending(active):
    return EmbeddingSpace.objects.create(
        model_id=ACTIVATION_NEW, dimensions=VECTOR_COLUMN_DIMENSIONS, metric="cosine",
        state="pending")


@pytest.fixture
def reader():
    from .corpus import make_user

    return make_user("activation-reader@cit.edu")
