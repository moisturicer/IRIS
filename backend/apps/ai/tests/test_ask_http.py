"""Ask IRIS through the HTTP boundary (IR-283), on deterministic provider fakes: no
vendor or network, so the security assertions run everywhere.
"""

import pytest
from django.urls import reverse

from apps.ai.composition import use_composition_root
from core.enums import PipelineStatus

from .corpus import (
    DIMENSIONS,
    FLOOD_TEXT,
    make_record,
    make_user,
    root_with,
)

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]


def _raise_404():
    raise RuntimeError("404 - the model does not exist or you do not have access to it.")


# -- what the interface is told before anyone asks anything -------------------


class StatusTests:
    def test_status_reports_the_active_space_and_that_generation_is_configured(
        self, embedder, space, client_for
    ):
        reader = make_user("reader@cit.edu")
        make_record(title="Flood Prediction", text=FLOOD_TEXT,
                    embedder=embedder, space=space)

        with use_composition_root(root_with(embedder=embedder)):
            body = client_for(reader).get(reverse("ai-status")).json()

        assert body["embedding_space"]["id"] == space.pk
        assert body["embedding_space"]["model_id"] == space.model_id
        assert body["embedding_space"]["dimensions"] == DIMENSIONS
        assert body["generative"] is True
        assert body["indexed_records"] == 1
        assert "retrieval" not in body, "the hardcoded mode string is gone"

    def test_status_counts_only_records_the_asker_may_read(
        self, embedder, space, client_for
    ):
        author = make_user("author@cit.edu")
        stranger = make_user("stranger@cit.edu")
        make_record(title="Hidden Draft", text=FLOOD_TEXT, owner=author,
                    status=PipelineStatus.DRAFT, embedder=embedder, space=space)

        with use_composition_root(root_with(embedder=embedder)):
            body = client_for(stranger).get(reverse("ai-status")).json()

        assert body["indexed_records"] == 0

    def test_status_is_not_generative_once_the_configured_vendor_has_tripped_the_breaker(
        self, settings, client_for
    ):
        """A key pointed at a vendor that keeps failing must not report `generative: true`
        (IR-252): drives the real composition root and trips the provider's breaker.
        """
        from apps.ai.composition import CompositionRoot
        from apps.ai.inference import InferenceTask
        from apps.ai.resilience.circuit import CircuitState
        from apps.ai.resilience.llm import reset_llm_breakers

        settings.LLM_API_KEY = "present-but-wrong"
        settings.LLM_BASE_URL = "https://example.test/v1"
        settings.LLM_MODEL = "a-withdrawn-model"

        reset_llm_breakers()
        try:
            # The key `generation_configured()` looks up. One level in: `llm_for` wraps the
            # resilient provider in the completion-record decorator (IR-387).
            breaker = CompositionRoot().llm_for(InferenceTask.ANSWER)._provider._breaker  # noqa: SLF001
            for _ in range(5):
                with pytest.raises(RuntimeError):
                    breaker.call(_raise_404)
            assert breaker.state is CircuitState.OPEN

            reader = make_user("reader@cit.edu")
            with use_composition_root(CompositionRoot()):
                body = client_for(reader).get(reverse("ai-status")).json()

            assert body["generative"] is False
        finally:
            reset_llm_breakers()


class CompositionRootTests:
    def test_the_default_root_is_restored_after_an_override(self, embedder):
        from apps.ai.composition import composition_root

        with use_composition_root(root_with(embedder=embedder)) as fake:
            assert composition_root() is fake

        # Back to a root that is not the fake, so the next caller gets the
        # real adapters rather than whichever fake a test left behind.
        assert composition_root() is not fake

    def test_an_override_is_undone_even_when_the_block_raises(self, embedder):
        from apps.ai.composition import composition_root

        fake = root_with(embedder=embedder)
        with pytest.raises(RuntimeError):
            with use_composition_root(fake):
                raise RuntimeError("boom")

        assert composition_root() is not fake
