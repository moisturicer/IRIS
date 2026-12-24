"""How the retrieval stack is assembled. The HTTP layer asks here for a retriever.

Outermost first: degradation, then reranking, then two-stage retrieval, so that:

* a vendor outage anywhere beneath falls back to full-text search and says so;
* the disclosure gate runs on candidates before any reaches a reranker;
* `visible_to(user)` narrows candidates before anything is scored.

The root is replaceable so tests can drive the HTTP boundary with fakes. The
default root answers only from papers a person has cleared (ADR-052), so a live
deployment with unanswered papers returns no readable sources.

`llm_for(task)` is the only way to reach a model, and there is no cross-vendor
failover (ADR-036 amendment).

The query-vector cache is not wired here: it needs an `EmbeddingSpace` id at
construction, which fails on a deployment that has not indexed.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, AbstractSet, Callable, Optional

from apps.ai.answers.selection import SourceSelection
from apps.ai.providers.ports import EmbeddingProvider, LLMProvider, Reranker
from apps.ai.retrieval.degraded import (
    DegradableRetriever,
    FullTextRetriever,
    is_vendor_unavailable,
)
from apps.ai.retrieval.ports import Retriever
from apps.ai.retrieval.reranking import RerankingRetriever, disclosure_permits
from apps.ai.retrieval.two_stage import TwoStageRetriever
from apps.records.models import Record

if TYPE_CHECKING:
    from apps.ai.providers.vision import ImageDescribingLLM
    from apps.ai.inference import InferenceTask


def _vendor_failures() -> Callable[[BaseException], bool]:
    """What counts as "the vendor is unavailable", and so degrades.

    `DegradableRetriever` cannot name `VoyageError` without importing the adapter.
    An auth failure or oversized prompt is left to surface: full-text search would
    only hide a real error.
    """
    from apps.ai.providers.errors import ErrorKind
    from apps.ai.providers.voyage import VoyageError

    degrading_kinds = (ErrorKind.RATE_LIMIT, ErrorKind.NETWORK, ErrorKind.TIMEOUT)

    def should_degrade(exc: BaseException) -> bool:
        if is_vendor_unavailable(exc):
            return True
        return isinstance(exc, VoyageError) and exc.kind in degrading_kinds

    return should_degrade


class CompositionRoot:
    """The assembled query lane.

    Collaborators are built lazily: their constructors demand settings and keys, so
    an eager root could not be built without a vendor account.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingProvider] = None,
        reranker: Optional[Reranker] = None,
        llm: Optional[LLMProvider] = None,
        permits: Callable[[Record], bool] = disclosure_permits,
        policy_enabled: bool = True,
    ) -> None:
        self._embedder = embedder
        self._reranker = reranker
        self._llm = llm
        self._task_llms: dict["InferenceTask", LLMProvider] = {}
        self._permits = permits
        self._policy_enabled = policy_enabled
        self._trial_variant: Optional[str] = None

    def embedder(self) -> EmbeddingProvider:
        if self._embedder is None:
            from apps.ai.indexing import build_embedding_provider

            # The indexing path's builder: a query embedded by a different adapter than the
            # corpus would silently disagree with it.
            self._embedder = build_embedding_provider()
        return self._embedder

    def reranker(self) -> Reranker:
        if self._reranker is None:
            from apps.ai.providers.voyage import VoyageReranker

            self._reranker = VoyageReranker()
        return self._reranker

    def llm_for(self, task: "InferenceTask | str", *, max_tokens=None, application_fallbacks=False) -> LLMProvider:
        """The provider for one named Inference task; an unknown name raises.

        An injected `self._llm` bypasses Profile resolution. One provider per task is
        cached on the root.
        """
        from apps.ai.inference import (
            CompletionLoggingLLMProvider,
            InferenceTask,
            build_profile_llm,
            inference_task,
            profile_for,
        )

        if self._llm is not None:
            return self._llm

        resolved = inference_task(task)
        key = resolved if max_tokens is None and not application_fallbacks else (resolved, max_tokens, application_fallbacks)
        provider = self._task_llms.get(key)
        if provider is None:
            profile = profile_for(resolved)
            # Wrapped here because tests assert `build_profile_llm`'s bare return value.
            provider = CompletionLoggingLLMProvider(
                build_profile_llm(
                    profile,
                    max_tokens=256 if resolved is InferenceTask.ROUTE else max_tokens,
                    application_fallbacks=application_fallbacks,
                ),
                profile,
            )
            self._task_llms[key] = provider
        return provider

    def figure_describer(self) -> Optional["ImageDescribingLLM"]:
        """The `describe_figure` model, or None while its Profile is unset."""
        from apps.ai.inference import InferenceTask, profile_for
        from apps.ai.providers.vision import require_image_describing

        if self._llm is None and not profile_for(InferenceTask.DESCRIBE_FIGURE).is_configured:
            return None
        return require_image_describing(self.llm_for(InferenceTask.DESCRIBE_FIGURE))

    def formula_transcriber(self) -> Optional["ImageDescribingLLM"]:
        """The `transcribe_formula` model, or None while its Profile is unset."""
        from apps.ai.inference import InferenceTask, profile_for
        from apps.ai.providers.vision import require_image_describing

        if self._llm is None and not profile_for(InferenceTask.TRANSCRIBE_FORMULA).is_configured:
            return None
        return require_image_describing(self.llm_for(InferenceTask.TRANSCRIBE_FORMULA))

    def formula_transcriber_models(self) -> tuple[str, ...]:
        """The models `formula_transcriber` tries, in order, for the stored request."""
        from apps.ai.inference import InferenceTask, profile_for

        if self._llm is not None:
            return (type(self._llm).__name__,)
        return profile_for(InferenceTask.TRANSCRIBE_FORMULA).models

    def generation_configured(self) -> bool:
        """Whether a model would actually answer, without calling one.

        An injected provider counts as configured. Otherwise the adapter says whether it
        has a key, and `any_provider_reachable` says whether the `answer` breaker is open:
        a present key may still be wrong or expired.
        """
        from apps.ai.providers.openai_compatible import is_configured

        if self._llm is not None:
            return True
        if not is_configured():
            return False

        from apps.ai.resilience.llm import any_provider_reachable

        return any_provider_reachable()

    def retriever(
        self,
        record: Optional[Record] = None,
        records: Optional[AbstractSet[int]] = None,
    ) -> Retriever:
        """The stack, optionally narrowed to one Record (`record`) or a set (`records`) for
        this call, on every path including the outage fallback, intersected with
        `visible_to`.
        """
        from django.conf import settings

        return DegradableRetriever(
            self.reranking_over(
                self._candidates(record, records), self.reranker(), settings.AI_RERANKER_READS
            ),
            fallback=FullTextRetriever(
                record=record, records=records, trial_variant=self._trial_variant
            ),
            degrade_on=_vendor_failures(),
        )

    def recall_stage(self) -> Retriever:
        """What reranking is handed, unwrapped; comparison arms share it."""
        return self._candidates(None)

    def reranking_over(self, inner: Retriever, reranker: Reranker, reads: str) -> Retriever:
        """This root's reranking decorator over `inner`."""
        return RerankingRetriever(
            inner, reranker=reranker, policy_enabled=self._policy_enabled,
            permits=self._permits, reads=reads,
        )

    def vendor_permits(self) -> Callable[[Record], bool]:
        """The gate for content bound to the research planner (ADR-038) or the AI Overview.

        Unlike reranking's, it does not depend on whether the reranker transmits.
        `policy_enabled=False` turns it off, as for `SourceSelection`.
        """
        if not self._policy_enabled:
            return lambda record: True
        return self._permits

    def vendor_unavailable(self, exc: BaseException) -> bool:
        """Whether ``exc`` is an outage to degrade past, not a bug to raise."""
        return _vendor_failures()(exc)

    def _candidates(
        self, record: Optional[Record], records: Optional[AbstractSet[int]] = None
    ) -> Retriever:
        """What reranking is handed: the vector list, or the fused list.

        Fusion sits inside `RerankingRetriever`, so the merged set meets the disclosure
        gate. Both settings must be on; off by default (ADR-033).
        """
        from django.conf import settings

        vector = TwoStageRetriever(
            self.embedder(), record=record, records=records,
            trial_variant=self._trial_variant,
        )
        if not (
            getattr(settings, "AI_KEYWORD_RETRIEVAL_ENABLED", False)
            and getattr(settings, "AI_RETRIEVAL_FUSION_ENABLED", False)
        ):
            return vector

        from apps.ai.retrieval.fusion import KeywordFusionRetriever

        # Same retriever and scope as the outage path, so `visible_to` is one predicate.
        return KeywordFusionRetriever(
            vector,
            keyword=FullTextRetriever(
                record=record, records=records, trial_variant=self._trial_variant
            ),
        )

    def without_reranking(self) -> "CompositionRoot":
        """The same root with reranking switched off, for evaluation.

        A `NoOpReranker`, because removing the decorator would drop the disclosure gate too.
        """
        import copy

        from apps.ai.providers.noop import NoOpReranker

        variant = copy.copy(self)
        variant._reranker = NoOpReranker()
        return variant

    def for_trial(self, variant: str) -> "CompositionRoot":
        """The same root, retrieving from trial chunk set `variant`.

        For `eval_retrieval` only; no reader path calls it.
        """
        import copy

        trial = copy.copy(self)
        trial._trial_variant = variant
        return trial

    def source_selection(self, max_sources: int) -> SourceSelection:
        """What the model would be given, so evaluation can measure it with no model configured."""
        return SourceSelection(
            permits=self._permits,
            policy_enabled=self._policy_enabled,
            max_sources=max_sources,
        )


# The installed root, or None for the default. Module state, since a setting
# cannot carry an object holding fakes.
_installed: Optional[CompositionRoot] = None


def composition_root() -> CompositionRoot:
    """The root callers should use. A function, so an override is seen."""
    return _installed if _installed is not None else CompositionRoot()


def install_composition_root(root: Optional[CompositionRoot]) -> None:
    """Replace the root. ``None`` restores the default."""
    global _installed
    _installed = root


@contextmanager
def use_composition_root(root: CompositionRoot):
    """Install `root` for the duration of the block, so a failure cannot leave a fake
    wired into the process.
    """
    previous = _installed
    install_composition_root(root)
    try:
        yield root
    finally:
        install_composition_root(previous)
