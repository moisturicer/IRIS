"""One run: a root, a question set, a configuration, a report (IR-133).

Takes a `CompositionRoot`, so it runs on fakes. One retrieval call per
question gives both measures: recall@k reads the first k passages and the
final set applies `SourceSelection`. Unanswerable questions run the same way
but report under `refusals`, never averaged into recall (IR-454). Calls no
model.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from typing import Any, Optional, Sequence

from .labels import Question, QuestionSet, QuestionSetError, hits
from .report import EvalReport, QuestionOutcome, RunConfig
from .techniques import ResolvedTechniques, resolve


def _outcome(
    question: Question,
    retrieved: Sequence,
    final: Sequence,
    *,
    k: int,
    degraded: bool,
    mode: Optional[str],
    expects_refusal: bool = False,
    scope_record: Optional[str | int] = None,
) -> QuestionOutcome:
    ranks = tuple(
        next((rank for rank, p in enumerate(retrieved, 1) if label.matches(p)), None)
        for label in question.expected
    )
    retrieved_hits = [label for label, rank in zip(question.expected, ranks) if rank]
    final_hits = hits(question.expected, final)
    found = set(retrieved_hits)

    page_mismatches = []
    for label in retrieved_hits:
        if label.page is None:
            continue
        pages = {
            p.source_page
            for p in retrieved
            if label.matches(p) and p.source_page is not None
        }
        if pages and label.page not in pages:
            page_mismatches.append(
                f"{label.display[:60]} (labelled p{label.page}, found on "
                f"p{sorted(pages)[0]})"
            )

    return QuestionOutcome(
        question_id=question.id,
        question=question.question,
        expected=len(question.expected),
        retrieved_hits=len(retrieved_hits),
        final_hits=len(final_hits),
        retrieved_count=len(retrieved),
        final_count=len(final),
        degraded=degraded,
        mode=mode,
        missed=tuple(
            label.display[:80]
            for label in question.expected
            if label not in found
        ),
        page_mismatches=tuple(page_mismatches),
        expects_refusal=expects_refusal,
        scope_record=scope_record,
        ranks=None if expects_refusal else ranks,
        k=k,
    )


def _rows(retrieved: Sequence, final: Sequence) -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    """The ranked and final passages by chunk id, which pooling grades (IR-1431)."""
    ranked = tuple(
        {"rank": n, "chunk_id": p.chunk_id, "record_id": p.record_id, "page": p.source_page}
        for n, p in enumerate(retrieved, 1)
    )
    place = {row["chunk_id"]: row["rank"] for row in ranked}
    given = tuple(
        {"rank": place.get(p.chunk_id), "chunk_id": p.chunk_id, "record_id": p.record_id,
         "page": p.source_page}
        for p in final
    )
    return ranked, given


def _resolve_scopes(question_set: QuestionSet) -> dict[str | int, Any]:
    """Each scoped question's Record, resolved before anything is spent."""
    from .validation import resolve_record

    resolved: dict[str | int, Any] = {}
    for question in question_set.record_scoped:
        scope = question.scope_record
        if scope in resolved:
            continue
        record, problem = resolve_record(scope)
        if record is None:
            raise QuestionSetError(f"question {question.id}: scope_record {problem}")
        resolved[scope] = record
    return resolved


def run(
    root,
    question_set: QuestionSet,
    config: RunConfig,
    *,
    user,
    provenance: Optional[dict[str, Any]] = None,
) -> EvalReport:
    """Measure ``question_set`` through ``root`` under ``config``.

    Retrieval filters by ``visible_to(user)``, so the run measures what that
    user can retrieve.
    """
    limit = max(config.retrieval_limit, config.max_sources)
    scopes = _resolve_scopes(question_set)
    outcomes: list[QuestionOutcome] = []
    refusals: list[QuestionOutcome] = []
    spaces: set[int] = set()
    modes: set[str] = set()

    with config.techniques.applied():
        active = root if config.reranking else root.without_reranking()
        retriever = active.retriever()
        # Paper Chat's narrowing: one retriever per paper (IR-1052).
        scoped = {key: active.retriever(record=r) for key, r in scopes.items()}
        selection = active.source_selection(config.max_sources)
        for question in (*question_set.scored, *question_set.unanswerable):
            chosen = scoped.get(question.scope_record, retriever)
            result = chosen.retrieve(question.question, user, limit=limit)
            passages = list(result.passages)
            final = selection.apply(passages)
            if result.embedding_space_id is not None:
                spaces.add(result.embedding_space_id)
            if result.mode:
                modes.add(result.mode)
            outcome = _outcome(
                question,
                passages[: config.retrieval_limit],
                final,
                k=config.retrieval_limit,
                degraded=result.degraded,
                mode=result.mode,
                expects_refusal=question.unanswerable,
                scope_record=question.scope_record,
            )
            if not question.unanswerable:
                ranked, given = _rows(passages[: config.retrieval_limit], final)
                outcome = replace(outcome, ranked=ranked, final=given)
            (refusals if question.unanswerable else outcomes).append(outcome)

    return EvalReport(
        question_set=question_set,
        config=config,
        outcomes=tuple(outcomes),
        refusals=tuple(refusals),
        provenance={
            "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "embedding_spaces": sorted(spaces),
            "retrieval_modes": sorted(modes),
            "embedder": type(active.embedder()).__name__,
            "reranker": type(active.reranker()).__name__,
            "retrieved_with_limit": limit,
            "techniques_moved": list(config.changed_techniques),
            **(provenance or {}),
        },
    )


def run_both(
    root,
    question_set: QuestionSet,
    *,
    user,
    retrieval_limit: int = 10,
    max_sources: int = 8,
    techniques: Optional[ResolvedTechniques] = None,
    provenance: Optional[dict[str, Any]] = None,
) -> list[EvalReport]:
    """With and without reranking; reranking off runs first, as the baseline."""
    return [
        run(
            root,
            question_set,
            RunConfig(
                reranking=reranking,
                techniques=techniques if techniques is not None else resolve(),
                retrieval_limit=retrieval_limit,
                max_sources=max_sources,
                baseline=None if not reranking else "no-reranking",
            ),
            user=user,
            provenance=provenance,
        )
        for reranking in (False, True)
    ]
