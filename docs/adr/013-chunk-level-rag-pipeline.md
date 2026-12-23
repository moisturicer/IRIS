# ADR-013: Chunk-level RAG pipeline with reranking

## Status

Accepted — 2026-09-02 · **amended 2026-09-04, §Research Impact** · **amended 2026-09-08, §Decision (retrieval scope)** · **amended 2026-09-21, §Decision (the unit a chunk is measured in)** · **amended 2026-09-10 by [ADR-020](020-per-record-assessment-brief.md), §Decision (exclusions)** — summarization (FR-M4-02) is no longer excluded; it is specified as the IRIS Assessment Brief. Conversational memory and history had already been reversed by [ADR-019](019-persisted-unified-conversation-history.md); agents and HyDE remain excluded · **amended 2026-11-04 by [ADR-058](058-each-version-keeps-its-text-and-its-files.md)**: the manuscript extraction belongs to a Version and is kept for the Record's life. Chunking and retrieval still read only the latest submitted Version's, so the corpus is unchanged · **amended 2026-11-13 by [ADR-067](067-unstructured-replaces-llamaparse.md) decision 14 (IR-981)**: the 2026-09-21 amendment's single 700-token ceiling becomes a tested **target size** (start 700, chosen by a sweep) plus a **safety ceiling** of 2,000 tokens that no chunk exceeds; the unit stays real `voyage-context-4` tokens. ADR-067 also leaves one production chunking strategy, chosen by measurement, with `fixed-window` kept only as the evaluation baseline

**Supersedes [ADR-006](006-minimum-rag-pipeline.md).** ADR-006's exclusions of full-text chunking, reranking and multiple providers are reversed. Its retrieval-visibility requirement and its timebox-with-fallback discipline are **retained** and restated below.

> **Amendment, 2026-09-04 — RAG is reclassified as thesis-critical.** §Research Impact below originally read "RAG remains a supporting capability, not the thesis contribution." That framing is reversed, on the instruction of the project lead: RAG is thesis-critical work, alongside the clearance-aware resubmission workflow [ADR-003](003-clearance-aware-resubmission.md) describes, not subordinate to it. `CLAUDE.md`'s Scope rule — "cut RAG first if capacity is short" — is corrected to match. This does **not** change what ADR-003/ADR-004's controlled comparison measures: that evaluation is still of the workflow mechanism, unaffected by chunking. What changes is priority and protection, not the evaluation design.

> **Amendment, 2026-09-08 — retrieval scope is the manuscript, not every upload.** This ADR never stated which of a record's documents belong in the chunked corpus, and the implementation that shipped answered the question by accident: `extract_pdf_text` queues chunking for anything uploaded through `SubmitDocumentView`, regardless of `UploadSlot` — Ethics Clearance, Patent Draft, Release Form, all of it — while the manuscript itself (`Record.abstract_file`, attached at submission) never enters the pipeline at all, because it is stored through a separate code path with no consumer. §Decision below adds the rule this ADR should have stated from the start: **the retrievable unit is a chunk of the manuscript.** Supplementary/administrative uploads are excluded from the RAG corpus on purpose, not by omission. Tracked as [IR-195](https://citiris.atlassian.net/browse/IR-195).

> **Amendment, 2026-09-21 — a chunk is measured in real `voyage-context-4` tokens.** This ADR made the chunk the retrievable unit and left its size to `ChunkingOptions.max_tokens`, without ever saying what a token was. The implementation answered by accident: `count_tokens` was `len(text.split())`, so every ceiling, floor and context-path budget in the pipeline was counted in whitespace *words* while being named in tokens. IR-243 measured the gap on a real 47-page submission — a chunk at the 512 ceiling held ~700 real BPE tokens — and deliberately left it, pending retrieval evidence that is now blocked behind IR-278's missing corpus.
>
> **IR-287 fixes the unit and holds the size.** `count_tokens` is the tokenizer `voyage-context-4` itself uses: a Qwen2 BPE vocabulary vendored at `apps/ai/chunking/tokenizer/voyage-context-4.json`, pinned by SHA-256, read through HuggingFace's `tokenizers` (pinned in `requirements/base.txt`). Nothing is downloaded at build or run time, and the domain still carries no vendor SDK — the determinism the whitespace count was chosen for is preserved by pinning both halves, and is now stronger, because the count agrees with what Voyage bills and with what the context window measures. `AI_CHUNK_MAX_TOKENS` moved 512 → 700 in the same change, the measured equivalent of the words it replaced, so **the unit changed and the chunk size did not**.

> **What the boundary evidence does and does not cover.** A words-to-tokens ratio is a property of the material, not a constant: measured with this tokenizer it is ~1.13 on clean flowing prose, ~1.37 on the real Docling-extracted submission 700 is calibrated on, and ~1.7 on dense technical markdown. `tests/test_token_unit_migration.py` therefore proves the **mechanism** — with the ceiling binding on a real section, boundaries are identical cut for cut once the ceiling is scaled by the document's own density — and bounds how far 700 sits from the equivalence band for prose of that density (518–673 there, so 700 is just above it). It does **not** demonstrate 700 itself, because demonstrating it needs a real Docling-extracted submission and no corpus exists until IR-278 lands. What is asserted unconditionally is the direction: the shipped ceiling never produces a *smaller* chunk than the word counter did, which is the silent re-chunking IR-243 forbade. What the right ceiling is for theses stays open for IR-133's recall@10 harness — the change is that the number now means what it says, and `token_count` remains excluded from the chunk-set hash so a future tokenizer upgrade does not stale the corpus. Tracked as [IR-287](https://citiris.atlassian.net/browse/IR-287).

> **Amendment proposed, 2026-12-24, by [ADR-082](082-unilink-matches-needs-to-offers.md). Not accepted.** §Decision still excludes HyDE. ADR-082 would allow it for UniLink's search for Proposals only. Ask IRIS and every other search would keep the exclusion.

## Context

ADR-006 scoped RAG to the minimum that satisfies FR-M4-01: embed title and abstract only, no chunking, no reranking, no second provider. It was written against `refactor/docker-service`, where nothing in the AI pipeline functioned, and it budgeted three dev-days.

Three things have changed.

**The corpus is already extracted and thrown away.** `documents/models.py:86` stores every uploaded PDF's text in `PdfExtraction.extracted_text`. Nothing reads it for retrieval. `apps/ai/tasks.py:19` embeds `f"{record.title}. {record.abstract}"` and nothing else. IRIS therefore pays the full cost of extraction — Docling or PyMuPDF, a Celery queue, storage — and indexes none of it. ADR-006's "abstracts retrieve well" is a defensible claim about *retrieval quality*; it is not an argument for discarding work already done.

**The abstract-only bound is sharper than it reads.** A thesis abstract does not contain its methodology, its instruments, its sample, or its findings in retrievable detail. A reviewer asking *"which 2024 aquaculture studies used weekly pond sampling?"* is querying a corpus in which no methodology section has ever been indexed. The answer returns, fluently, built from abstracts. That is a worse failure than no answer, because it is not visibly wrong.

**Part of the budget is already spent.** `feat/rag-service` implements the pgvector work ADR-007 scheduled as ~1.5 dev-days: `apps/ai/models/embedding.py` declares a real `VectorField` with an HNSW index on `vector_cosine_ops`, with migrations `0001` and `0002`. `apps/documents/services/pdf_extractor.py` exists. The chunker design is specified in `docs/chunker_architecture.md`.

ADR-006's judgement was correct for the tree it read. It is not correct for this one.

## Decision

**The retrievable unit is the chunk, not the record.**

```
PDF → extraction → normalize → chunk → embed (per chunk)
    → pgvector recall → rerank → grounded answer + citations
```

**In scope, reversing ADR-006:**

1. **Full-text chunking.** Structure-aware over the extracted markdown, with a **context-path prefix** on every chunk — `Thesis Title > 3 Methodology > 3.2 Sampling`. Design in [`../chunker_architecture.md`](../chunker_architecture.md).
2. **Reranking**, as a step inside retrieval between recall and prompt assembly. Recall widened to feed it.
3. **Provider swappability** through the port defined in [ADR-014](014-ai-gateway-as-a-service.md), with the vendor chosen in [ADR-015](015-voyage-embedding-and-reranking.md).

**Retained from ADR-006, unchanged:**

- **Retrieval must filter by record visibility.** ADR-006 called this *"the single most important detail in the RAG work."* It is more important now, not less: a chunk is a fragment of a document, and a fragment of an embargoed thesis is still embargoed. One `visible_to(user)` predicate, applied in retrieval, shared with the record endpoints.
- **No orchestration framework.** LangChain and LlamaIndex remain rejected on ADR-006's deletion test.
- **A timebox with a pre-committed fallback.** Revised to **7 dev-days**, ending Week 7. If chunk-level retrieval is not working at that point, ship **abstract-level semantic search** — the ADR-006 pipeline, which the schema still supports — and reclassify chunking as Phase 2. This is a decision rule fixed now, not a judgement to be made under pressure.

**Still excluded:** conversational memory and history · summarization (FR-M4-02, deferred by ADR-001) · agents · HyDE.

**Retrieval scope, added 2026-09-08: the manuscript only.** A record's chunked corpus is its manuscript — the required paper attached at submission — and nothing else. Documents attached to supplementary `UploadSlot`s (Ethics Clearance, Patent Draft, Patent Search Report, Release Form, Assessment File, and the rest of the type-specific slots) are **not** chunked or embedded, however they arrive. This is a document-*type* distinction, not an endpoint distinction: whatever mechanism ends up feeding the chunker (see IR-195) must key off "is this the manuscript," not off which upload path was used to attach the file. Rationale: several supplementary slots are staff-produced *after* submission (Patent Draft, Patent Search Report), several carry a different, potentially stricter disclosure/embargo posture than the manuscript itself, and none of them contain the methodology/sample/findings content this ADR's retrieval-quality argument (§Context) is about. Mixing them into the same index risks Ask IRIS grounding an answer in a release form instead of the paper — the "fluent but wrong" failure mode this ADR already treats as worse than no answer.

## Alternatives Considered

**Keep ADR-006 unchanged.** Rejected, but it remains the fallback. Its cost argument is real and its timebox discipline is the best thing in it. What defeats it is that the extraction cost is already being paid and the result is discarded — the marginal cost of chunking is the embedding spend and the chunker, not the pipeline.

**Chunk, but skip reranking.** Rejected. Reranking is the cheapest quality gain available: it is priced per query rather than per corpus, it needs no re-indexing, and it composes with any embedding space because a reranker reads text and never touches a vector. Excluding it saves almost nothing.

**Chunk the whole document including bibliography and front matter.** Rejected. A bibliography is 10–20% of a thesis by tokens and retrieves uniformly badly. Section exclusion is a policy in `ChunkingOptions`, not a hardcoded rule — but the default excludes references.

**Late-interaction retrieval (ColBERT-style).** Rejected for this budget. Stronger in principle, materially more storage and a harder operational story, and it cannot be evaluated without the eval set that does not yet exist.

## Decision Rationale

ADR-006 optimised for the risk that RAG consumes the whole semester. That risk is real and this ADR does not dismiss it — it keeps the timebox and the fallback, and enlarges the budget by four dev-days against work already banked elsewhere.

What ADR-006 undervalued is that **abstract-only retrieval is not a smaller version of the product; it is a different product.** Semantic search over abstracts is a better search box. Grounded question-answering over document contents is what FR-M4-01 describes and what a demonstration audience will test. The gap between them is not visible in a status table and is very visible in a live query.

The fallback is what makes this safe. The schema after this ADR is a superset: `RecordEmbedding` remains and continues to serve abstract-level retrieval. If chunking is abandoned in Week 7, nothing is rolled back — one config flip selects the abstract path.

## Consequences

**Positive.** Retrieval reaches document contents. Citations point at passages rather than whole records. The extraction pipeline stops being dead weight. Reranking gives a quality lever independent of the embedding choice.

**Negative.** Embedding spend rises roughly 40× per document — from one vector per record to ~40 chunks. At IRIS scale that is single-digit dollars, but it is no longer zero. Storage rises correspondingly. Re-chunking invalidates vectors, which is why `chunkset_hash` and per-chunk hashing are part of the design rather than an optimisation.

**Risk.** Seven dev-days is optimistic for a team without prior RAG experience. Mitigated by the fallback, and by the chunker being pure, synchronous and testable without infrastructure — the highest-risk component is the one that needs no database to develop.

## Revisit when

Chunk-level retrieval measurably fails to beat abstract-level on the eval set, or the Week 7 timebox expires without working grounded generation.

## MVP Impact

**MVP Required, P1**, timeboxed to 7 dev-days ending Week 7. Degradable to abstract-level semantic search without failing the MVP.

## SaaS Impact

Unchanged from ADR-006. Under [ADR-005](005-instance-per-tenant.md), chunk data is isolated per instance. Chunk volume raises per-tenant storage; at institutional scale this is not material.

## Security Impact

**Significant, and the reason the visibility requirement is restated rather than assumed.** Chunk-level retrieval multiplies the number of rows a bad query can leak by roughly forty. A retrieval path that forgets its filter now returns fragments of unpublished methodology rather than published abstracts.

Chunks inherit their record's visibility. There is no chunk-level permission model in this ADR, and adding one would require [ADR-009](009-authorization-model.md) to be reopened.

## Deployment Impact

No new services beyond those in [ADR-014](014-ai-gateway-as-a-service.md). Chunking is CPU-bound and runs in the Celery worker, off the request path.

## Research Impact

~~Minimal by design. RAG remains a supporting capability, not the thesis contribution ([ADR-003](003-clearance-aware-resubmission.md)).~~ **Superseded by the 2026-09-04 amendment above: RAG is thesis-critical, not merely supporting.** What still holds: chunking does not change what the controlled comparison in [ADR-003](003-clearance-aware-resubmission.md)/[ADR-004](004-restart-all-comparison-mode.md) measures — that experiment is of the workflow mechanism, and RAG's priority status doesn't fold it into that measurement.

## Related Requirements

FR-M3-01 (extraction) · FR-M3-02 (FTS) · FR-M3-03 (embeddings) · FR-M4-01 (RAG chatbot) · NFR-P3 · NFR-P4.

## Related Tasks

`R-01`…`R-06`, revised. See [`06-rag.md`](../architecture-tasks/06-rag.md).

**IR-195** (2026-09-08): implements the manuscript-only retrieval scope this amendment adds — the manuscript currently doesn't reach the chunker at all, and supplementary uploads currently do.

**IR-287** (2026-09-21): implements the token-unit amendment above — the vendored tokenizer, the 512 → 700 ceiling that keeps chunk boundaries where they were, and the alignment of the vendor batching estimator with the chunker's count.

**IR-1050** (2026-11-13): implements ADR-067 decision 14 — `AI_CHUNK_TARGET_TOKENS` (700) is what packing aims for, `AI_CHUNK_MAX_TOKENS` (2,000) is the safety ceiling, and every strategy counts the heading trail inside the target. Only content kept whole (a figure, a list, a table row under its repeated header) can pass the target.
