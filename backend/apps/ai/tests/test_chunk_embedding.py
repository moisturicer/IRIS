"""Chunk and record embedding through the provider port (IR-281, ADR-024): the
vendor is not called when it need not be, and vectors land keyed by chunk and
space together.
"""

import pytest
from django.utils import timezone

from apps.ai.chunking import Chunk, ChunkingOptions, ChunkSet, chunkset_hash
from apps.ai.indexing import (
    embed_active_chunk_set,
    embed_record_summary,
    estimate_pending_tokens,
    pending_chunks,
)
from apps.ai.models import (
    VECTOR_COLUMN_DIMENSIONS,
    EmbeddingSpace,
    EmbeddingSpaceState,
    RecordEmbedding,
)
from apps.ai.models.chunk import ChunkEmbedding, DocumentChunk
from apps.ai.providers.fakes import DeterministicEmbeddingProvider
from apps.ai.repositories import DjangoChunkRepository
from apps.records.models import Record
from core.enums import PipelineStatus

pytestmark = [pytest.mark.db_required, pytest.mark.django_db]


class _CountingEmbedder(DeterministicEmbeddingProvider):
    """Counts calls and chunks: whether a run spent anything, and whether more than it had to."""

    def __init__(self, dimensions=VECTOR_COLUMN_DIMENSIONS):
        super().__init__(dimensions=dimensions)
        self.grouped_calls: list[list[list[str]]] = []
        self.flat_calls: list[list[str]] = []

    def embed_document_chunks(self, documents):
        self.grouped_calls.append([list(d) for d in documents])
        return super().embed_document_chunks(documents)

    def embed_documents(self, texts):
        self.flat_calls.append(list(texts))
        return super().embed_documents(texts)

    @property
    def chunks_sent(self) -> int:
        return sum(len(d) for call in self.grouped_calls for d in call)


@pytest.fixture(autouse=True)
def _one_active_space():
    """Exactly one active space, at the column width, replacing the one migration 0003 seeds."""
    EmbeddingSpace.objects.all().delete()
    return EmbeddingSpace.objects.create(
        model_id="voyage-context-4",
        dimensions=VECTOR_COLUMN_DIMENSIONS,
        metric="cosine",
        state=EmbeddingSpaceState.ACTIVE,
    )


@pytest.fixture
def space(_one_active_space):
    return _one_active_space


def _disclosable_record(**kwargs) -> Record:
    """A record the disclosure policy permits: published (IR-1252) and released (ADR-052)."""
    record = Record.objects.create(
        pipeline_status=PipelineStatus.PUBLISHED,
        title=kwargs.pop("title", "A thesis"),
        abstract=kwargs.pop("abstract", "An abstract about pond sampling."),
        is_ip=False,
        # Consent is the Contact person's answer the paper keeps (ADR-054, IR-791).
        ai_consent=True,
        is_embargoed=False, embargo_released_at=timezone.now(),
        **kwargs,
    )
    return record


def _chunk_set(*texts: str) -> ChunkSet:
    chunks = tuple(
        Chunk(text=t, content=t, context_path=(), sequence=i, token_count=len(t.split()))
        for i, t in enumerate(texts)
    )
    return ChunkSet(
        chunks=chunks,
        strategy_id="fixed-window",
        options=ChunkingOptions(),
        content_hash=chunkset_hash(chunks),
    )


def _with_chunks(record: Record, *texts: str):
    return DjangoChunkRepository().save(
        record_id=record.id, extraction_hash="extraction-hash", chunk_set=_chunk_set(*texts)
    )


class ChunkEmbeddingTests:
    def test_a_chunked_record_gets_a_vector_per_chunk_under_the_active_space(
        self, space
    ):
        """The headline: no code path in IRIS had ever written a chunk vector."""
        record = _disclosable_record()
        _with_chunks(record, "alpha passage", "beta passage", "gamma passage")

        outcome = embed_active_chunk_set(record.id, provider=_CountingEmbedder())

        assert outcome.embedded == 3
        rows = ChunkEmbedding.objects.filter(chunk__record=record)
        assert rows.count() == 3
        assert {row.space_id for row in rows} == {space.id}
        assert all(len(row.embedding) == VECTOR_COLUMN_DIMENSIONS for row in rows)

    def test_the_chunks_reach_the_provider_as_one_document_in_reading_order(self):
        """Grouping is the contract (ADR-015): loose chunks lose their context and look normal."""
        record = _disclosable_record()
        _with_chunks(record, "first", "second", "third")
        provider = _CountingEmbedder()

        embed_active_chunk_set(record.id, provider=provider)

        assert provider.grouped_calls == [[["first", "second", "third"]]]

    def test_a_vector_is_computed_from_text_and_not_from_display_content(self):
        """`text` is what a vector is computed from and never changes;
        `content` is what a citation shows a reader. Embedding the second
        would make the vector drift from the passage it indexes."""
        record = _disclosable_record()
        chunks = (
            Chunk(
                text="the indexed words",
                content="the displayed words",
                context_path=(),
                sequence=0,
                token_count=3,
            ),
        )
        DjangoChunkRepository().save(
            record_id=record.id,
            extraction_hash="h",
            chunk_set=ChunkSet(
                chunks=chunks,
                strategy_id="fixed-window",
                options=ChunkingOptions(),
                content_hash=chunkset_hash(chunks),
            ),
        )
        provider = _CountingEmbedder()

        embed_active_chunk_set(record.id, provider=provider)

        assert provider.grouped_calls == [[["the indexed words"]]]

    def test_a_record_with_no_chunk_set_spends_nothing(self):
        record = _disclosable_record()
        provider = _CountingEmbedder()

        outcome = embed_active_chunk_set(record.id, provider=provider)

        assert outcome.embedded == 0
        assert provider.grouped_calls == []


class IdempotencyTests:
    def test_a_second_run_re_embeds_nothing_and_calls_no_vendor(self):
        record = _disclosable_record()
        _with_chunks(record, "alpha", "beta")
        embed_active_chunk_set(record.id, provider=_CountingEmbedder())

        provider = _CountingEmbedder()
        outcome = embed_active_chunk_set(record.id, provider=provider)

        assert provider.grouped_calls == [], "a re-run paid for existing vectors"
        assert (outcome.embedded, outcome.skipped) == (0, 2)
        assert ChunkEmbedding.objects.filter(chunk__record=record).count() == 2

    def test_a_re_chunk_pays_only_for_the_chunks_whose_text_changed(self):
        """The unchanged-text skip reads whether a chunk already has a row in this space."""
        record = _disclosable_record()
        _with_chunks(record, "alpha", "beta")
        embed_active_chunk_set(record.id, provider=_CountingEmbedder())

        _with_chunks(record, "alpha", "beta rewritten")
        provider = _CountingEmbedder()
        outcome = embed_active_chunk_set(record.id, provider=provider)

        assert provider.chunks_sent == 1, "an unchanged chunk was re-embedded"
        assert outcome.embedded == 1
        assert outcome.skipped == 1

    def test_force_re_embeds_everything(self):
        record = _disclosable_record()
        _with_chunks(record, "alpha", "beta")
        embed_active_chunk_set(record.id, provider=_CountingEmbedder())

        provider = _CountingEmbedder()
        embed_active_chunk_set(record.id, provider=provider, force=True)

        assert provider.chunks_sent == 2

    def test_pending_chunks_is_empty_once_everything_is_embedded(self, space):
        record = _disclosable_record()
        _with_chunks(record, "alpha", "beta")
        assert len(pending_chunks(record.id, space.id)) == 2

        embed_active_chunk_set(record.id, provider=_CountingEmbedder())

        assert pending_chunks(record.id, space.id) == []
        assert estimate_pending_tokens(record.id, space.id) == 0


class SpaceConsistencyTests:
    def test_a_provider_of_the_wrong_width_is_refused_before_the_vendor_call(self):
        """The column would accept it, and the rankings would look plausible forever."""
        from django.core.exceptions import ImproperlyConfigured

        record = _disclosable_record()
        _with_chunks(record, "alpha")
        provider = _CountingEmbedder(dimensions=8)

        with pytest.raises(ImproperlyConfigured, match="8 dimensions"):
            embed_active_chunk_set(record.id, provider=provider)

        assert provider.grouped_calls == []
        assert not ChunkEmbedding.objects.filter(chunk__record=record).exists()

    def test_a_space_that_disagrees_with_the_columns_is_refused(self):
        from django.core.exceptions import ImproperlyConfigured

        EmbeddingSpace.objects.all().update(state=EmbeddingSpaceState.RETIRED)
        EmbeddingSpace.objects.create(
            model_id="voyage-context-4",
            dimensions=512,
            state=EmbeddingSpaceState.ACTIVE,
        )
        record = _disclosable_record()
        _with_chunks(record, "alpha")
        provider = _CountingEmbedder()

        with pytest.raises(ImproperlyConfigured, match="indexing path"):
            embed_active_chunk_set(record.id, provider=provider)

        assert provider.grouped_calls == []

    def test_a_short_provider_response_raises_rather_than_misattributing(self):
        class _ShortEmbedder(_CountingEmbedder):
            def embed_document_chunks(self, documents):
                groups = super().embed_document_chunks(documents)
                return [group[:-1] for group in groups]

        record = _disclosable_record()
        _with_chunks(record, "alpha", "beta")

        with pytest.raises(ValueError, match="positionally"):
            embed_active_chunk_set(record.id, provider=_ShortEmbedder())

        assert not ChunkEmbedding.objects.filter(chunk__record=record).exists()


class DisclosureGateTests:
    """Embedding sends the document's words to a vendor: same gate as reranking and answers (ADR-015)."""

    def test_a_record_the_policy_refuses_is_never_sent(self):
        record = _disclosable_record()
        record.is_ip = True
        record.save(update_fields=["is_ip"])
        _with_chunks(record, "alpha")
        provider = _CountingEmbedder()

        outcome = embed_active_chunk_set(record.id, provider=provider)

        assert outcome.refused
        assert "intellectual property" in outcome.reason
        assert provider.grouped_calls == []
        assert not ChunkEmbedding.objects.filter(chunk__record=record).exists()

    def test_a_record_nobody_has_released_is_refused(self):
        """Every paper starts embargoed and only a release lets it be sent (ADR-052 §3, IR-882)."""
        record = Record.objects.create(
            title="A thesis",
            abstract="An abstract.",
            is_ip=False,
            ai_consent=True,
        )
        _with_chunks(record, "alpha")
        provider = _CountingEmbedder()

        outcome = embed_active_chunk_set(record.id, provider=provider)

        assert outcome.refused
        assert "embargo" in outcome.reason
        assert provider.grouped_calls == []


class RecordSummaryTests:
    def test_a_record_summary_is_embedded_in_process_with_no_gateway(self, space):
        """ADR-024: embedded in-process, never through the gateway."""
        record = _disclosable_record(title="Pond sampling", abstract="Weekly.")
        provider = _CountingEmbedder()

        outcome = embed_record_summary(record.id, provider=provider)

        assert outcome.embedded == 1
        assert provider.flat_calls == [["Pond sampling. Weekly."]]
        row = RecordEmbedding.objects.get(record=record)
        assert len(row.embedding) == VECTOR_COLUMN_DIMENSIONS
        assert row.model_name == space.model_id

    def test_a_refused_record_gets_no_summary_vector(self):
        record = _disclosable_record()
        record.is_ip = True
        record.save(update_fields=["is_ip"])
        provider = _CountingEmbedder()

        outcome = embed_record_summary(record.id, provider=provider)

        assert outcome.refused
        assert provider.flat_calls == []
        assert not RecordEmbedding.objects.filter(record=record).exists()

    def test_the_task_path_re_embeds_because_it_was_queued_by_a_change(self):
        record = _disclosable_record()
        embed_record_summary(record.id, provider=_CountingEmbedder())

        provider = _CountingEmbedder()
        embed_record_summary(record.id, provider=provider)

        assert provider.flat_calls != []

    def test_a_backfill_skips_a_record_already_embedded_under_this_space(self):
        record = _disclosable_record()
        embed_record_summary(record.id, provider=_CountingEmbedder())

        provider = _CountingEmbedder()
        outcome = embed_record_summary(record.id, provider=provider, skip_existing=True)

        assert provider.flat_calls == []
        assert (outcome.embedded, outcome.skipped) == (0, 1)



class LongDocumentWindowTests:
    """A paper over the 32k-token window is sent as consecutive windows, each a document (IR-423)."""

    def _long_record(self, chunks=60, words=700):
        record = _disclosable_record()
        _with_chunks(record, *[f"c{i} " + "word " * words for i in range(chunks)])
        return record

    def test_a_paper_over_the_window_is_sent_as_several_documents(self):
        record = self._long_record()  # ~42,000 tokens
        provider = _CountingEmbedder()

        embed_active_chunk_set(record.id, provider=provider)

        (call,) = provider.grouped_calls
        assert len(call) > 1

    def test_no_document_sent_exceeds_the_window(self):
        from apps.ai.providers.batching import EMBED_WINDOW_TOKENS, estimate_tokens

        record = self._long_record()
        provider = _CountingEmbedder()

        embed_active_chunk_set(record.id, provider=provider)

        for document in provider.grouped_calls[0]:
            assert sum(estimate_tokens(t) for t in document) <= EMBED_WINDOW_TOKENS

    def test_every_chunk_gets_exactly_one_vector(self, space):
        record = self._long_record()

        outcome = embed_active_chunk_set(record.id, provider=_CountingEmbedder())

        assert outcome.embedded == 60
        rows = ChunkEmbedding.objects.filter(chunk__record=record, space=space)
        assert rows.count() == 60
        assert rows.values("chunk_id").distinct().count() == 60

    def test_vectors_stay_attached_to_the_right_chunk_across_windows(self, space):
        """Vectors are matched positionally, so a shifted window boundary would misattach them."""
        record = self._long_record()
        provider = _CountingEmbedder()

        embed_active_chunk_set(record.id, provider=provider)

        for chunk in DocumentChunk.objects.filter(record=record):
            expected = provider.embed_documents([chunk.text])[0]
            row = ChunkEmbedding.objects.get(chunk=chunk, space=space)
            assert list(row.embedding) == pytest.approx(expected)

    def test_the_outcome_reports_how_many_windows_were_needed(self):
        record = self._long_record()

        outcome = embed_active_chunk_set(record.id, provider=_CountingEmbedder())

        assert outcome.windows > 1
        assert outcome.as_dict()["windows"] == outcome.windows

    def test_a_short_paper_is_still_one_document_and_one_window(self):
        record = _disclosable_record()
        _with_chunks(record, "alpha", "beta")
        provider = _CountingEmbedder()

        outcome = embed_active_chunk_set(record.id, provider=provider)

        assert provider.grouped_calls == [[["alpha", "beta"]]]
        assert outcome.windows == 1
