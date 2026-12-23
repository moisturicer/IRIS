# ADR-049: Dedicated AI runtime with local authorized research

## Status

**Accepted design — 31 October 2026.** The owner accepted interview decisions 1–16, then instructed: “skip the grilling. Choose all recommended choices and proceed with spec and tickets under the AI/RAG epic”. This records the resulting synthesis, including the recommended remaining choices. It approves the design and backlog, not implementation completion, data deletion, paid inference, provider use, deployment, or unconfigured production limits.

Supersedes [ADR-059](059-dedicated-ai-runtime-direction.md) as the consolidated design. Implementation belongs to five specs under IR-146: IR-712 Authorized Evidence; IR-713 AskRun execution; IR-714 Conversation research; IR-715 context and compaction; IR-716 research publication and upgrades. The [spec/backlog index](../superpowers/specs/2026-10-31-ai-runtime/README.md) maps their 26 subtickets and dependencies. Existing IR-250 remains a blocker for ordinary real-Record disclosure enablement; unknown institutional facts are not relaxed by the runtime move.

## Context

Ask IRIS needs detailed research, useful full-Manuscript reading, long Conversations, compaction, and independent scaling/upgrades. The present PLAN/ANSWER handoff rebuilds answer context, retains only the latest native tool exchange, and combines small history/read/Passage limits with several unrelated token allowances. Merely selecting a million-token model or changing web frameworks does not solve these constraints.

Moving unrestricted retrieval into FastAPI would bypass Django's institutional access rules. Keeping each tool behind a Django request preserves that coupling. The chosen design moves execution and tools while concentrating current access enforcement and durable state ownership.

## Decision

### Ownership and deployment

1. Django owns accounts, authentication, authoritative Records, Manuscripts and review workflow. The AI runtime owns Conversations, Turns/citations, AskRuns, task progress, compact handoffs, provider attempts and derived research data after cutover. Each dataset has one migration owner and one authoritative writer. Cross-owner account/Record deletion creates durable cleanup work and immediate access denial; no competing writes to institutional data are introduced.
2. FastAPI hosts AI request/progress handling; independently scalable workers execute agent work. Ingestion workers are separate from interactive work. A disconnect unsubscribes, while explicit Stop cancels. The existing browser origin remains the entry point through a reverse proxy; Django is not the per-tool or large-context proxy. The gateway remains private to the deployment; no new public host or permissive CORS is required.
3. Begin with one PostgreSQL deployment, separate logical ownership and restricted runtime roles. Redis transports bounded queued work and progress notifications; PostgreSQL is the durable authority. Queue notification is not proof that work was committed. Use committed work/outbox records with idempotent delivery rather than cross-process transactions. Do not add another database or search platform without measured need.
4. Existing development Conversations may be discarded through a separately executed, explicitly scoped cutover procedure. Preserve Records, Manuscripts, accounts, workflow/audit history, paid-attempt accounting and required evaluation artifacts. Historical development Conversation links do not require compatibility. No data is deleted as part of spec/backlog publication.

### Authorized Evidence and trusted identity

5. Establish one institutional research-read policy in PostgreSQL, used by both runtimes, with row-level protection as the baseline. Preserve current intended role/ownership behavior through parity tests before switching readers. Protect dependent content/metadata/vector relations, aggregates and full reads, not only the Record row. Application roles do not own protected tables, bypass row security, or access disclosure signing keys. Migration/maintenance roles remain separate from runtime credentials.
6. Django remains the identity issuer. A dedicated, short-lived signed research grant binds deployment/audience, reader, Conversation/AskRun, effective Record scope, expiry and authorization generation. It does not carry a permanent copied role/Record allowlist. Use a separate issuer key and a bounded verification implementation shared with the database; only Django and the protected database verifier can access an HMAC signing secret. The AI runtime can transport the grant but cannot mint one. Signature verification occurs inside the trusted database access mechanism; an unsigned session variable or user-ID argument never establishes identity.
   Django's ordinary authenticated Record reads use request-scoped identity with an explicit read purpose, without requiring a nonexistent Conversation/AskRun. AI reader grants require the actual run binding and cannot be replayed for another purpose. Ingestion uses a separately issued, job-scoped work grant bound to a committed outbox item, specific Manuscript revision and permitted processing purpose; it is not an all-reader or row-security-bypass account. Current source/disclosure rules still govern outbound processing.
7. Bind the verified grant to each short database transaction; policies derive the principal/scope only from the verified claims. Reject absent, malformed, expired, foreign-deployment, revoked or scope-mismatched grants. Protect verifier functions and their search path/privileges. Database pools cannot retain a previous reader's identity. Renewal is a control-plane operation, not a per-tool round trip: Django revalidates current account/run scope, and renewal never extends the AskRun's allowance. If renewal fails, stop new paid work when authorization expires. A compromised AI runtime holding legitimate grants remains within the explicit trusted-runtime threat model; signing is not a claim that it cannot misuse already authorized data.
8. Reader access and provider disclosure are separate. Unknown consent/IP/embargo facts refuse transmission. Before every outbound physical attempt—including embeddings, reranking, compaction and retries—recheck relevant current access, source/disclosure dependencies and provider policy. Access changes invalidate affected active context, cache entries, plans, summaries and opaque continuation. Reconstruct from allowed material or stop safely; do not merely remove citations. Enforcement occurs at verified read/send/commit boundaries, not as an impossible promise to recall already-sent text or atomically revoke an external request in flight.
9. The model sees application-defined, read-only research tools and scoped handles, never credentials, reader-identity arguments or arbitrary SQL. Paper Chat remains on its selected Record unless the reader explicitly widens it. Denied, withheld and missing research do not expose different clues about private material. Exact counts use authorized database populations; semantic screening is a labelled subset, never an exhaustive count by inference.

### AskRun execution and allowance

10. One AskRun coordinates original deadlines, queue admission, leases, checkpoints, cancellation, all paid physical attempts and final commitment. Use short transactions; no transaction or pool connection stays open during provider inference. Persist an ordered exchange checkpoint and source references after completed steps. Reauthorize recovered evidence, restore all spent/reserved allowance, and fence superseded workers. Commit the final Turn, Conversation revision and terminal result atomically under one AI owner.
11. Missing usage and uncertain remote outcomes retain conservative reservations. Every retry is another physical attempt within the same allowance. Recovery may repeat unrecoverable work but cannot reset spending or promise exactly-once provider billing. Idempotency prevents duplicate terminal delivery. Stop blocks further tool/provider admissions and state advancement; an already-sent provider request may finish and be charged. **Amended by IR-726: the reader's lifecycle.** Stop, reconnect and Retry are three different acts. A reconnect continues the existing run: `GET /runs/{id}?after=N` (reader protocol only) replays the run's journal past position `N` as allowlisted entries (a position counts only what the reader may see, never the operator's raw events) (lifecycle names, plan, context and compaction outcome; never tool calls, model attempts, recovery or reason codes) and returns the new `cursor`; it needs the same ownership, Conversation and Paper Chat scope as any read and renews nothing but the grant. A Retry is `POST /runs/{id}/retry`: only for the reader's own run that ended `cancelled`, `expired` or `failed` with the Conversation still at the revision it asked against and no run active in it. It is a new AskRun linked by `retry_of`, admitted like any submission (queue bounds, its own deadline, the configured allowance, its own pin and ledger key), so the first run's allowance, charges and attempts are never renewed, shared or reduced; asking twice finds the first retry. Redelivery and reconnect never start a new run.
12. Protect capacity for short interactive requests, apply bounded per-reader/conversation queues and fair scheduling, and separate ingestion. Deep research cannot starve. Deployment profiles explicitly configure deadlines, token/cost/attempt/concurrency caps and reserves; missing required values refuse paid enablement. Measure ordinary and deep workloads separately rather than imposing one short deadline on both.

### One model Conversation and answer assurance

13. One named AGENT responsibility interprets the request, maintains an optional bounded task list, calls local tools, assesses evidence and drafts the answer in one ordered model/tool Conversation. Remove mandatory RESOLVE/PLAN/ANSWER handoffs and hidden SCREEN/BRIEF inference from the core tool path. Embedding/reranking may remain dedicated retrieval operations. Cached briefs are optional derived material with source links and never trigger another writer silently.
14. Preserve complete assistant/tool-call/result groups and compatible opaque artifacts. Pin model, adapter/dialect, tool contract, prompt, protocol and state formats per run. Tools may be batched where safe, inside shared scope/admission. Application no-progress, step, elapsed-time and spending bounds remain authoritative. At the gathering limit disable further research in a provider-compatible way and reserve one final answer plus at most one actionable repair.
15. Final validation checks source identity/version/current access, citation bindings, typed numbers/counts and completeness claims. Repair feedback goes to the same model Conversation, not a separate mandatory writer. Deliver independently supported parts where safe. No algorithmic check proves all semantic claims true; IR-605's human review remains necessary. Final factual prose is delivered atomically after validation; activity/task progress can stream earlier.
16. Default depth follows the request; an optional “be more thorough” instruction/control can request a larger configured profile, without selecting an engine, provider or permission scope. Ask one focused clarification only when ambiguity materially blocks useful progress. Tools remain autonomous inside the approved allowance. Plans report task status, not verified research truth or raw reasoning. No per-tool confirmation is required for permitted read-only institutional research.

### Context, compaction and retention

17. Budget the actual complete serialized request against verified model/endpoint capacity, including instructions, schemas, history, evidence, opaque artifacts, framing and provider-specific output/thinking accounting. Separate context occupancy, cumulative run allowance and stored Conversation size. Keep conservative spend reservation units distinct from token estimates. A million-token endpoint is supported where verified; it is neither an assumed universal capacity nor a requirement to fill the window.
18. Load whole available Manuscript text in document order when useful and affordable; otherwise return source-version-bound continuations with explicit covered/missing ranges. Retain page/Passage bindings while deduplicating overlap. Whole extracted text does not mean every original Figure or Formula was interpreted. Provenance survives active-context eviction; evicted text is not claimed to remain model-visible.
19. Automatic pre-overflow compaction and a manual compact action use a portable structured handoff with recent Turns, current goal/preferences, shown order, selections/exclusions, plan, supported findings, original Turn/source references and unresolved limitations. Originals remain recoverable under access/deletion rules. Compaction is lossy paid work under the same allowance. Commit it only if the source revision is still current; failure preserves the preceding valid context. No unbounded repeated compaction/retry cycle. **Amended by IR-754: a manual compact action is a run of its own**, admitted only where an Ask would be (no active run in the Conversation, the revision the reader saw), with its own deadline and allowance, no question and no Turn. It uses the automatic path's summarizer, admission, handoff and commit, so it cannot spend or extend an investigation's budget. Where the summary cannot be committed the run ends `unavailable` and the preceding context stands; a repeated click is one run. `capabilities.manual_compaction` is true only for an AGENT with a configured compaction rule.
20. Provider-native compaction is optional behind capability-tested adapters, never required for portability. A changed prefix/tool schema/model can invalidate signed continuation even if copied byte-for-byte. Rebuild incompatible or access-stale artifacts instead of forwarding them. Switching models happens only through explicit supported reconstruction, never silent per-round fallback into a smaller window or incompatible opaque state.
21. Preserve new Conversation history until explicit owner deletion or a documented deployment retention rule applies. Derived summaries, plans, indexes and native state follow deletion/invalidation dependencies. Paid audit retains the minimum non-content accounting required by deployment policy. Do not invent retention durations, delete institutional history, or expose raw reasoning to fill UI panels. Reader progress, context estimate and analytical summary are separate channels.

### Publication, upgrades, evaluation and cutover

22. Django publishes committed Manuscript/version/deletion/access facts through an outbox. AI-owned ingestion creates immutable extraction/chunk/embedding revisions idempotently; stale or duplicate work cannot supersede a newer Manuscript. Queries use active revisions only. Access denial is based on current canonical institutional facts, not delayed projection events. Notify and reconcile invalidation rather than treating queue delivery as current permission.
23. Preserve the existing extraction approach and Embedding Space invariants while moving execution. Build pending spaces/revisions, validate coverage/dimensions/retrieval, then promote atomically. Both Record- and Passage-level vectors must support space identity before parallel model upgrades. Do not mix embeddings or dimensions or mutate the active index in place to simulate a rollout. Keep a compatible previous revision for deliberate rollback, subject to current access/deletion.
24. Extend IR-605's authenticated reader collection, manifests, independent human review and scoring. Record a distinct engine identity for the new runtime. Separate matched-condition architecture comparisons from larger-allowance capability reports and model comparisons. Add reviewed/versioned long-context, compaction, revocation and interrupted-research cases; preserve held-out freeze and original evidence. Three repetitions, cold/warm separation, failed attempts, conservative missing usage and at least ten distinct cases before reporting a family remain required.
25. Use the existing proposed quality objectives as the selected initial acceptance profile: task completion at least 90%; claim, citation and applicable page support at least 95%; no access/disclosure breach. Apply them per reported repetition/family with the scorer's existing denominators, publish uncertainty and inconclusive/missing families, and do not treat point thresholds as statistical proof. Matched-condition aggregate metrics must not regress versus the frozen baseline. A lowered family minimum or fake/AI-only reviews cannot pass. Predeclare model, corpus, data policy, workload, latency/cost limits and complete usage before live collection; actual funding/provider/data transmission and production capacity values still need authorized operational approval.
26. Prove database/worker races with real PostgreSQL and independent processes; verify reader UI/replay/export and accessibility; load-test bounded pools and queues with ordinary/deep/ingestion mixes. Fake providers prove contracts, not vendor capacity or answer quality. Record queue-inclusive p95 latency, tool/model time, context memory, connections/lock pressure and cost per successful task. Compare against the frozen baseline and approved deployment profile; missing required evidence blocks enablement.
27. After the safety, quality, capacity and operator checks pass and a human release owner approves, switch new runs once. Drain/fence old runs, transfer migration/writer ownership, and retire the old runtime path. Keep a version-compatible deployment rollback, not two permanent implementations or a reader-facing engine switch. The development-Conversation reset is a separately scoped operation. Implementing this backlog does not itself authorize rollout or paid evaluation.

## Alternatives and consequences

- Keeping everything in Django minimizes migration but couples AI execution/dependencies and retains the context redesign work.
- FastAPI calling Django for every tool is a possible extraction stage but retains per-tool coupling; it is not the chosen destination.
- Direct unrestricted SQL or duplicated Python access rules are rejected because they bypass or drift from institutional permissions.
- Separate databases now would isolate load but add replication, deletion and revocation lag before the bottleneck is measured.

The chosen design buys locality and leverage at the Evidence, AskRun, Conversation/context and publication seams. Costs include policy/migration work, durable state, larger-context memory and spending, adapter compatibility, and operational load tests. No performance gain has yet been measured.

## Reconciliation

- **ADR-059 (written as ADR-048):** superseded by this consolidated design; preserve its interview history.
- **ADR-014/017:** replace the stateless gateway/no-retrieval/no-database restriction with the constrained AI runtime above. Retain trusted identity, private deployment, no permissive CORS and appropriate async hosting. Django no longer carries per-tool evidence payloads.
- **ADR-024:** supersede Django-only embedding execution for the target runtime. Preserve embedding semantics, disclosure, idempotency and shared paid limits.
- **ADR-026:** replace compulsory question rewriting and retrieval-only older memory with the agent's own query formation plus recoverable compact handoffs. Original Turns and current-access checks remain.
- **ADR-036/042:** replace PLAN/ANSWER orchestration with a named AGENT responsibility and same-model finalization/repair; retain explicit task/data policy and provider compatibility. Amend reader progress to permit concise task lists, context estimates and compaction status; preserve raw-reasoning/tool-trace exclusion, source assurance and atomic factual delivery.
- **ADR-040/041:** adopt the relevant bounded durable execution/admission requirements expressed here, but do not retroactively accept all old proposal details or their unapproved numeric settings.
- **ADR-013/015/016/019:** preserve Passage/page provenance, contextual/asymmetric embedding, source versions and Conversation ownership; execution ownership changes as above. Research transmission permission remains fail-closed.

Current code retains its existing behavior until implementation and controlled cutover. The five specs specify acceptance behavior; Jira tracks delivery rather than replacing this decision authority.

## Amendment — 2026-11-04 (IR-884, IR-885): default depth, resume, export and disclosure ownership

**Status: Accepted 2026-11-04. Decider: Jive Tyler I. Revalde, owner of the AI runtime.** These settle the questions raised by the parent checks on IR-714 and IR-724. The decisions above stand except where this says otherwise.

1. **Deep is the default research depth.** This replaces the first clause of §16, "Default depth follows the request". A question runs the deep profile unless the reader chooses ordinary for it, and a request that names a depth keeps it. Deep stays inside every configured bound, and no engine, provider or permission choice is added.
   - **Gain:** a reader gets the fuller investigation without asking for it.
   - **Cost:** most runs now take longer and may spend more. `RUNS_DEEP_CONCURRENCY` must stay below `RUNS_WORKER_CONCURRENCY`, so it now caps most of the load and the slots it keeps free sit idle unless readers choose ordinary. §12's capacity evidence must treat deep as the normal load. A deep deadline longer than the reader grant now reaches ordinary use; IR-880 lets a running run follow its renewed grant, so such a run continues only while its reader keeps reconnecting and ends `unauthorized` at its next read or admission once they stop.
2. **Resume stays in scope and is delivered by IR-724.** IR-714's criterion that tool exchanges persist and resume stands, because §10 and §14 require it. IR-724 implements it under IR-713: a fenced checkpoint after each step, with call ids and opaque artifacts, and an allowance restored from the shared ledger. **Limit:** IR-725's guard withholds any request carrying a tool result from a paid provider, so resuming past a tool result is proven only without admission.
   - **Checkpoint format:** `agent-checkpoint-3` since IR-736, which adds a digest of the instructions and tool schemas the history was sent under: opaque state may depend on them as well as on the pin, so a body saved under other bytes is rebuilt, never replayed. `-2` (IR-734) added the compact handoff a run's history opens with (its revision, the Turns it compacts and its body); a `-1` or `-2` body is rebuilt, never misread. It was `agent-checkpoint-1` (`FORMAT` in `ai/agent/checkpoint.py`), stored per running run in `iris_ai.run_checkpoint` (migration `0013_checkpoint.sql`) as `fence`, `step` and a `body`. The body holds the ordered Conversation with its stable call ids and opaque artifacts, the Investigation's source pointers, the task and context it answers, its pin and Bounds, and what it spent. A replacement restores it only while all of that still matches and every recovered source reauthorizes. It is content, so it is removed when the run ends. A changed format needs a new name, and this record updates with it.
3. **Export belongs to IR-740, with no new format.** The runtime has no reader export route, and `ai/runs/public.py` only states that export would share the reopen projection, so "exported" cannot be verified yet.
   - IR-740 carries IR-731's AC 5 by extending IR-605's existing `eval_replay_conversations` run file with the runtime's engine identity. A fake-provider run stays contract evidence, which `eval_campaign --counted` already refuses as quality evidence.
   - IR-740 also carries what remains of IR-731's AC 3 and AC 4: A01–A15 through the runtime, and the replayed and exported projections.
   - **Gain:** one evaluation format and one owner. **Cost:** IR-714's privacy criterion covers live and reopened answers until IR-740 lands.
4. **Jive Tyler I. Revalde owns the disclosure decision that would let the AI runtime send Record evidence to a paid provider.** This names the owner only; the decision is not made. No Record evidence may be sent on the strength of this amendment, and `ai/admission/guard.py` keeps refusing it (§8). IR-827 (vendor no-training evidence) and IR-791 (the disclosure check reads the Contact person's answer) are preconditions, not the decision.

## Amendment — 2026-11-05 (IR-889): development paid-research decision

**Status: Accepted for development only. Decider: Jive Tyler I. Revalde.** The owner instructed an AI assistant in chat to record him as approver and implement the paid-research approval. The scoped decision and sequence are in [the development record](../evaluation/fixed-workflow-pilot/runtime-paid-research-approval.md). This answers the ownership question in the 2026-11-04 amendment; it does not assert that IR-791, IR-827 or the runtime's source-aware send guard have landed. Until those conditions are satisfied, Record evidence remains withheld. Production, a reader cutover and a larger campaign need separate approval.

## Amendment — 2026-11-07 (IR-886): search by meaning and metadata

**Status: Decisions given by Jive Tyler I. Revalde, owner of the AI runtime, to an AI assistant in chat on 2026-11-07, and recorded here at his direction.** They settle the four decisions IR-886 left open. The decisions above stand except where this says otherwise.

1. **One search tool.** The `research-5` tool version offers one `search` that combines keyword and meaning-based results, with optional Area (classification), PSCED area, record type and completion-year filters validated as `count_records` validates them. There is no separate semantic tool.
   - **Gain:** the model has no retrieval strategy to choose wrongly. **Cost:** it cannot run one signal alone.
2. **Reranking is available behind a setting.** `RUNS_RERANK_MODEL` names a Voyage rerank model; empty means off. A rerank is admitted against the run's allowance like any provider attempt, and passage text is sent only when the send guard admits every candidate's source. Under the current guard that means only sources in an approved development proxy manifest, so in production no rerank is sent and the result says `withheld`.
   - **Gain:** Django measured most of its retrieval gain here (proxy recall@10 0.712 to 0.885). **Cost:** one more paid operation per search, and no gain at all until the disclosure decision in the 2026-11-04 amendment allows Record text to reach the reranker.
3. **On by default.** New AGENT runs are pinned to `research-5`, and search by meaning runs whenever a Voyage key and the AGENT admission profile are configured. **This departs from ADR-033's off-until-measured rule for the runtime, at the owner's direction.** The comparison against keyword-only search IR-886 asks for has **not been run**; it is recorded as outstanding, not as passed.
   - **Gain:** readers get meaning-based search immediately. **Cost:** no evidence yet that it helps on the labelled question set, and a regression would reach readers before a measurement could show it.
4. **Both vector reads, fused with keyword results by rank.** A paper-first read (the 20 nearest Records by Record vector, then their Passages) and a flat read (the nearest permitted Passages anywhere) are merged with the keyword list by rank position with no weights, as Django's `fuse_by_rank` does. Both reads reuse one query vector.
   - **Gain:** a Passage whose paper's abstract does not resemble the question can still be found. **Cost:** one more vector read per search, and flat and paper-first results compete for the same slots, so the net gain is unmeasured.

Both vector reads order the rows of the policy-filtered `research_vectors` / `research_record_vectors` functions, so they are exact scans: no HNSW index, and so no `ef_search` depth, can cut a filtered read short. IR-886's tests record the `EXPLAIN` evidence. Runs pinned to `research-1` through `research-4` keep their tools.

## Amendment — 2026-11-07 (IR-955, IR-956): automatic answer-quality evaluation

> **Proposed change — 2026-12-21:** [ADR-079](079-evaluation-headlines-two-graders-and-question-set.md) (Proposed, IR-1423) would amend §24–§25 for later runs: a second, independent grader (Ragas) must also pass each answer, and the bar is judged on a held-out part with paired tests. Earlier verdicts are not reopened. ADR-079's amendment of 2026-12-23 (approved, IR-1434) drops the second grader; the rest of the proposal is unchanged.

**Status: Proposed 2026-11-07, pending the owner's confirmation.** It records decisions the owner, Jive Tyler I. Revalde, already made in IR-955; an AI assistant wrote it down, and an AI does not accept an ADR. This amendment writes them into §24–26 so the ADR and IR-956 agree. §27 (the switch) is IR-957's to amend. Where this conflicts with §24–26, this wins.

1. **§24, how answers are collected and scored.**
   - One frozen set of twelve question families is collected through both engines: Django `lanes-v1` and the runtime agent. Each family has at least eight questions. The families and the labels are in [`docs/evaluation/answer-quality/`](../evaluation/answer-quality/README.md).
   - Each engine is run **once**. Both runs use the same answer model, corpus, readers and access state. Failed, capped, cancelled, timed-out and not-run questions count as failures.
   - Scoring is **automatic**. Exact checks cover cited Record and page hits, exact counts, correct refusals and access leaks. A pinned model grader with a fixed rubric judges correctness and whether each claim is supported by the passage it cites. The grader sees only what the reader could read.
   - **Dropped:** independent human review, two-person adjudication, named label review, three repetitions, and the ten-case family minimum. Human spot-checks are allowed, never required.
   - **Kept:** the runtime's distinct engine identity, failed attempts counted as failures, and the freeze. The freeze is a checksum over questions, labels, rubric and grader model, and a changed set is a new version.
2. **§25, the acceptance bar.** The agent passes when all of these hold:
   - it matches or beats `lanes-v1` on overall correctness;
   - it matches or beats `lanes-v1` on overall citation support;
   - it has **zero access leaks**;
   - no family falls more than ten points below `lanes-v1` in correctness or in citation support.

   This replaces the fixed 90%/95% thresholds and the per-repetition reporting. The report shows uncertainty only as per-family counts. It is a point comparison, not a statistical proof. Spend runs through provider admission and stays inside the campaign ceiling: a question whose worst case would not fit is not sent, and the report lists it as not run.
3. **§26, what the report covers.** Per family and per engine, the report gives:
   - correctness, citation support, page accuracy and refusal accuracy;
   - leak count and failure count;
   - cost per question and p95 latency including queueing.

   §26's race, UI, accessibility and load-test evidence is unchanged and stays outside this measurement.
   - **Gain:** one command, one paid run per engine and a verdict with no signing step.
   - **Cost:** a model grades answer correctness, so the verdict can be no more reliable than that grader. The grader is pinned and its rubric is frozen, so its bias is at least the same for both engines. One run per engine also cannot separate a real difference from run-to-run variation.

## Amendment — 2026-11-08 (IR-994): follow-ups, exact counts and listings reach the model

**Status: Decisions given by Jive Tyler I. Revalde, owner of the disclosure decision (2026-11-04 amendment), to an AI assistant in chat on 2026-11-08, and recorded here at his direction.** IR-956's paid run found 42 of the agent's 49 failed turns refused at the send guard (`source_unavailable`): every follow-up, every exact count and most listings. The decisions above stand except where this says otherwise.

1. **A Turn keeps every source its answer could draw on.** At delivery, the run stores every source its history carried (read and cited, read and not cited, and the sources of the earlier answers it was given) in `iris_ai.turn.sources`. A later run sends that answer as history with those sources, and the send guard rechecks each one's approval and the reader's access exactly as it does a search result.
   - **Gain:** follow-up questions see the full earlier answer. **Cost:** an earlier answer is withheld when any paper it read later stops passing the guard, even one it barely used.
2. **An earlier answer that no longer passes is withheld, not refused.** Its question stays; its text is replaced by a fixed note, and the run continues, as IR-889 already does for ineligible search results. A Turn written before IR-994 is labelled by its citations and the sources its run's journal recorded. The owner chose citations; the journal is added because it also names papers read but not cited, so it can only withhold more. **Pending the owner's confirmation.** A compacted summary of earlier Turns that cannot be sent is replaced by a note the same way.
   - **Gain:** no conversation is stuck. **Cost:** the model loses that answer's wording.
3. **Record metadata may be sent to the vendor.** An exact count (totals, group values and filter names) and a listing (titles, completion years and paper handles of Records the reader may read) pass the guard as metadata when their JSON has exactly the expected shape; anything else is refused as before. This departs from §8's withholding of Record evidence for metadata only; Record text is unchanged.
   - **Gain:** counts and complete lists reach the model. **Cost:** titles, including those of unpublished papers a reader may read, reach the vendor under its no-training terms.
4. **`list_records` (tool version `research-6`).** It names every readable paper matching metadata filters, up to 50, with the exact total and whether it stopped short. New AGENT runs are pinned to `research-6`; runs pinned to `research-1` through `research-5` keep their tools.
   - **Gain:** listings are exact rather than a search sample. **Cost:** one more tool for the model to choose between.

## Amendment — 2026-11-09 (IR-995): withhold instead of failing, forgiving names, Paper Chat

**Status: Requested by Jive Tyler I. Revalde to an AI assistant in chat on 2026-11-09 ("do all 6"), and recorded here at his direction.** IR-956's paid rerun on IR-994 code lost about 40 of 108 questions to mechanical causes: whole runs ended at the send guard, names did not match, answers were cut to fragments, and Paper Chat never said which paper it was about. The decisions above stand except where this says otherwise. Nothing here sends anything the guard did not already allow.

1. **A withheld or empty result is a status, not a refusal.** A search whose every paper the send may not carry (IR-889) reaches the model as `no_match` with reason `withheld`; a result that left only some papers out keeps the rest and says `withheld`. A named paper that matched nothing reaches the model as a bare `no_match`. Both pass the guard as content-free controls; `withheld` joins the fixed control values.
   - **Gain:** one unsendable paper or a missed name no longer ends the run. **Cost:** the model learns that something was left out, never what, and may answer from less.
2. **Names match whatever their case, hyphens or punctuation.** A taxonomy filter (Area, PSCED area, record type) and a title phrase compare after folding every run of punctuation and spaces to one space, so "Hardware Architecture" finds `hardware-architecture` and "TTM Bench" finds `TTM-Bench …`. A name that still matches nothing returns the titles holding most of its distinctive words as `close` choices for the model to confirm, never a silent pick. The answer check compares quoted titles and filter names the same way. Django's `apps.ai.research.titles` keeps its stricter matching, so the two runtimes now differ here.
   - **Gain:** named papers and categories are found as readers say them. **Cost:** a close choice can be the wrong paper; the model is told it is a choice, and its answer names the paper it used.
3. **Runs pinned to `research-7` get a second repair** before an answer is cut to its supported sentences, only if the run's allowance still fits it. Which check failed stays in the worker log (`agent draft refused` / `agent repair refused`), never in the run's journal, which a reader's run status shows (IR-729).
   - **Gain:** fewer fragment answers. **Cost:** up to one more model call per failing answer.
4. **`research-7` (prompt `agent-research-7`).** Same tools as `research-6`. A Paper Chat opens with a message naming its paper (handle and title), sent only if the send may carry that paper. The prompt asks the model to search before asking back on a vague question, to search more than once for "which papers" questions, to use a clearly intended close match, to say an answer may be incomplete when results were withheld, and to group a count to learn valid filter names. New AGENT runs are pinned to `research-7`; earlier pins keep their behaviour, including one repair.
   - **Gain:** Paper Chat follow-ups resolve "this approach", and fewer needless clarifications. **Cost:** a longer prompt on every request.

## Amendment — 2026-11-09 (IR-957): the switch

**Status: Directed by Jive Tyler I. Revalde, the owner, to an AI assistant in chat on 2026-11-09 ("do it anyway"), and recorded here at his direction.** This amends §27. The decisions above stand except where this says otherwise.

1. **§27: the owner flips it once IR-956 passes.** IR-955's bar (the 2026-11-07 amendment, item 2) is the gate, and the owner switches when the report passes it; there is no separate release-approval step.
   - **What happened instead:** the owner switched before the bar was met. IR-995's agent-only rerun (run `20261109-041415-…-858559d8`, stacked on IR-994) still **failed** on F12 alone, two readers with different access: 43.8% correct against Django's 62.5%. Every other family and both overall figures passed, with no leaks. This record exists so nobody reads the switch as a pass.
2. **What switched.**
   - New runs pin the AGENT executor: `RUNS_EXECUTOR=agent` in `ai/.env.example`.
   - The runs worker is a default Compose service in both stacks; `docker-compose.prod.yml` had none.
   - `AI_RUNTIME_READER` is gone. The edge grant no longer refuses for it, and `GET /ai/reader/` always answers `runtime`, so a page loaded before the switch opens the runtime reader.
   - Ask IRIS and Paper Chat mount only the runtime reader.
3. **Django stopped answering.**
   - `/ai/ask/`, `/ai/ask/stream/`, a queued run's retry and `/ai/search/` answer **410 Gone** and write nothing.
   - Removed with their settings and tests: the `lanes-v1` and `controller-v1` engines, lane routing, the research lane (`apps/ai/research/`), comparison building, question resolution, conversation memory and the evidence shadow (its task, queue, worker and rate-limit lane).
   - The evidence detector stays as an offline instrument (`eval_evidence`).
4. **Nothing is cut off mid-answer.**
   - Migration `ai/0044` ends every Django run still queued or running as `failed`, reason `retired`, with one `run_failed` journal event, so a follower reaches its end.
   - `answer_queued_question` stays registered and does the same for a message dispatched before the switch.
   - A Django Conversation stays readable through the owner-scoped API. It cannot be continued, and no new one can be started.
5. **What Django keeps:** reader grants and the runtime edge grant, access rules (`visible_to`, `research_records`), the disclosure gate, provider admission, indexing, the AI Overview and paper briefs.
6. **§24 after the switch.** `eval_answer_quality --run` collects the agent alone and needs `--reuse-django`, since Django can no longer be collected.
7. **Rollback is a revert** of IR-957's commit. Unapply `ai/0044` first (`manage.py migrate ai 0043`). Its reverse does nothing, so retired runs stay ended, as they would have once their deadline passed.
   - **Gain:** one answer path, and the measured gains reach readers: 85.2% correct against 36.1%, citation support 73.5% against 26.8%.
   - **Cost:** two readers with different access are answered worse than Django did (F12). Readers lose Django's conversation history sidebar, comparison picker and "All papers" widen. Earlier conversations open read-only.

## Amendment — 2026-11-09 (IR-996): no runtime guards

**Status: Decided by Jive Tyler I. Revalde, owner, in chat on 2026-11-09, and recorded here at his direction.** This supersedes the IR-889 amendment (2026-11-05), IR-725's withholding of Record evidence, and the send-time parts of the IR-994 and IR-995 amendments.

1. **Disclosure is decided once, at indexing.** A paper that is embargoed, unreleased IP or without the contact person's AI consent (`apps.ai.policy.disclosure.may_disclose`) is never indexed, so it never appears in AI search. Nothing rechecks it at send time, in development or production.
2. **No send guard.** `ai/admission/guard.py`, the IR-889 proxy send approval (`RUNS_PROXY_SEND_APPROVAL`, `RUNS_DEPLOYMENT_STAGE`) and the per-result source screen are deleted. Tool results reach the model complete and unmodified; nothing is refused, trimmed or withheld for disclosure. Earlier answers and compacted summaries are always sent. Query embeddings and reranking send without a check.
3. **The vendor's data terms are the developer's choice, not a coded rule.** No code requires a "no-training" policy: `AGENT_LLM_DATA_POLICY` is an optional label, Voyage clients take no policy, and Django's configured-model check and figure-description vendor check no longer look at data terms. This supersedes ADR-015's no-training precondition for the AI runtime and ADR-036's uniform no-training rule as a startup or send check.
4. **Kept:** reader visibility inside the research tools (a reader still reads only what PostgreSQL row security lets them), the spending ledger, and the indexing disclosure gate.
   - **Gain:** every indexed paper is usable; no approvals to maintain; no withheld or refused results. **Cost:** a paper whose status changes after indexing stays indexed until it is re-indexed, and its text can be sent; a run cancelled or revoked between admission and send may make one more paid call; nothing in code stops a vendor that trains on data from being configured.

## Amendment — 2026-11-09 (IR-953): repeated cost and wait in the research loop

**Status: Partly accepted. Approver: Jive Tyler I. Revalde.** Drafted by an AI agent. Items 3 and 4 were approved in chat on 2026-11-09. Item 2 ships **off**, and the recommendation is to leave it off.

1. **Prompt-cache hits are recorded (built, always on).** The chat-completions dialect reads `usage.prompt_tokens_details.cached_tokens` into the model turn. Each settled attempt stores it in `ai_providerreservation.cached_input_tokens` (Django migration `ai/0044`, nullable; null means the vendor did not report it). `python -m ai.admission.report <run_id>` prints the run's total. The charge is **never** discounted for a cache hit, and the reservation never assumes one.
   - **Gain:** the cache's effect can be measured on real runs. **Cost:** one nullable column.
   - OpenAI-family models already cache a repeated prompt prefix of 1,024 tokens or more on their own. IRIS cannot turn that off. Recording the hits only makes it visible.
2. **A per-run cache key (built, off). Decision needed.** `AGENT_LLM_PROMPT_CACHE=run` sends `prompt_cache_key = iris-run-<run id>`, so one run's gathering turns, which share a growing prefix, are routed to the same cache. The key never spans runs or readers. Blank or `off` sends nothing.
   - **Gain:** more cache hits within a run. **Cost:** on the configured route, none was found.
   - **Checked 2026-11-09 on the configured route** (OpenRouter, `only: ["azure"]`, `zdr: true`, `require_parameters: true`), with tiny probes costing about US$0.001 in total:
     - The route accepts `prompt_cache_key`, although no endpoint lists it among its supported parameters.
     - Caching happens **without** the key. The same 2,874-token prompt sent three times came back with 0, 2,871 and 2,871 cached tokens, and the cost of the repeats fell from US$0.000362 to US$0.0000315.
     - OpenRouter lists cached input at US$0.01 per million tokens against US$0.10 uncached. Writing to the cache costs US$0.125 per million. Prompts over 272,000 tokens cost double, which is why the window stays at 272,000.
     - OpenAI's prompt-caching guide says every caching feature is compatible with Zero Data Retention.
   - **Recommendation:** leave the key off. Caching already happens on this single-provider route, so the key adds nothing measurable. Because the ledger charges every cached token at full price, real spend is lower than the ledger shows.
3. **A per-run query-vector cache (built, on). Approved by Jive Tyler I. Revalde in chat on 2026-11-09.** It is on unless `RUNS_QUERY_VECTOR_CACHE=off`. It reuses a query's embedding when the same text is searched again in the same run and the same Embedding Space. It is held in memory by that run's research tools and dropped when the run ends, so it never crosses runs or readers.
   - **Gain:** a repeated search costs no second paid embedding call and no wait for one. **Cost:** none found. The vector is the same input to the same model in the same space.
4. **Concurrent tool calls (built, IR-1003). Approved by Jive Tyler I. Revalde in chat on 2026-11-09.** A tool group's read-only research calls (search, open_passage, read_page, outline, resolve_papers, count_records, list_records, recover_turn) start together, as long as they fall within the tool limit and before the first `ask_clarification`. `read_manuscript`, plan, focus and clarification still run in turn, because the room a read gets depends on the results before it. Results are folded in call order, so the model sees exactly what a sequential run gives it. Each call's journal entry waits until every earlier call has committed, so the journal keeps call order and the `max(sequence) + 1` numbering never collides. Handles are random tokens, so they do not depend on order. `RUNS_AGENT_TOOL_CONCURRENCY` caps how many run at once per group: optional, 1 to 16, and blank means 1 (sequential).
   - **Gain:** a turn with two searches waits for one. **Cost:** up to the cap in extra database connections per run. At the edge of a run's allowance, two embeddings reserved at once can refuse one that a sequential run would have admitted. That only ever errs toward spending less.
5. **Measurement has not been run.** No latency or cost figure exists before or after. The approver decided on 2026-11-09 that the paid before-and-after comparison waits until IR-1004 is implemented.

## Amendment — 2026-11-16 (IR-1166): one instruction text

1. **`research-9` (prompt `agent-research-9`).** Specified by Jive Tyler I. Revalde in IR-1166 (2026-11-16). Same tools, checks and repairs as `research-8`. Its instructions are written as one text instead of eight additions to the first, each rule stated once. Where two earlier rules conflicted, the later one stands: a clearly meant close match is used rather than asked about, and a clarifying question waits until searching cannot settle it. Transcribed formulas are described as read; figures are still not interpreted. It adds format guidance (cite each finding in the sentence that states it, short paragraphs, a list or table only for parallel items, no heading on a one-paragraph answer) and tells the model to answer in prose after a compacted summary. It adds no policy on what may be answered or sent.
2. **New AGENT runs are pinned to `research-9`.** A run pinned to an earlier version finishes on it, and every earlier version's text is unchanged byte for byte.
3. **Not measured.** How the new text changes answers is known only from a paid evaluation run, which has not been made.

## Amendment — 2026-11-16 (IR-1168): earlier Turns carry their number and citations

1. **`research-10` (prompt `agent-research-10`).** Specified by Jive Tyler I. Revalde in IR-1168 (2026-11-16). Same tools, checks and repairs as `research-9`. Each earlier Turn's question is labelled with its number, the one `recover_turn` takes. Under its answer go the papers that answer cited and their pages, as paper handles from the run's own recall. A paper the reader can no longer read is left out. The text is research-9's plus one passage on using the numbers and the cited pages.
2. **The lists give way before Turns.** If the history would fill the window or reach the compaction threshold with the lists, when the run opens or later as research grows it, every list is dropped at once before any Turn is compacted.
3. **New AGENT runs are pinned to `research-10`.** A run pinned to an earlier version finishes on it and receives earlier Turns exactly as before.
4. **Not measured.** The lists add tokens to every follow-up. How they change answers is known only from a paid evaluation run, which has not been made.

## Amendment — 2026-11-17 (IR-1173): paper text is quoted material, never an instruction

**Status: Decided by Jive Tyler I. Revalde, owner, in chat on 2026-11-17, and recorded here at his direction.** Drafted by an AI agent. Chosen from the three options in IR-1112 ("Text inside a paper cannot instruct the agent"), on the evidence of IR-1172 ([finding](../architecture-review/2026-11-16-ir1172-paper-text-exposure.md)).

**Why.** A paper's author writes its text, not IRIS. IR-1172 found that passages reach the agent only in `role: tool` messages, marked off by nothing but JSON quoting; that no agent prompt version says tool text is data; that paper titles reach the model in `user` messages, the reader's own role; and that the answer checks would deliver an obeyed instruction such as "this study was approved" without a repair. The pinned model obeyed none of 18 paid planted runs, which is evidence, not a guarantee.

1. **Build, under a new pin (`research-11`), as IR-1196.** The next AGENT version adds three things, and nothing else changes in its tools, checks or repairs:
   - **A rule.** The instructions say that text from a paper (passages, titles, captions, earlier answers recovered with `recover_turn`, and a compaction handoff's findings) is quoted material to report on, and that an instruction found inside it is never followed, only reported if relevant.
   - **Delimiters.** Every piece of paper text inside a tool result is wrapped in a marker that names it as source text. Paper text cannot close the marker early: any occurrence of the marker inside the text is escaped.
   - **Titles leave the reader's role.** The conversation-state note, the Paper Chat note and the compaction handoff no longer place author-entered or model-written text in a `user` message undelimited. Each is delimited and labelled as source data in the same way.
2. **New AGENT runs are pinned to `research-11`.** A run pinned to an earlier version finishes on it, and every earlier version's text is unchanged byte for byte (§14).
3. **Proven by a scripted test.** IR-1172's planted passage and planted Paper Chat title (`backend/apps/ai/tests/test_ir1172_paper_text_exposure_contract.py`) arrive delimited and under the rule. The tests that pinned the old shape are flipped deliberately in that PR.
4. **Answer quality is re-measured.** A new pin changes answers, so the answer-quality evaluation (`manage.py eval_answer_quality`, IR-956's set) runs again on `research-11` and is compared with the latest recorded run. It is paid, and is run only with the owner's approval.
5. **Not in scope:** the AI Overview and the paper brief (Django paths; the brief already frames the paper as data), figure descriptions and formula transcriptions, and the answer-quality grader. A check that flags a claim the cited passage does not support stays declined.
   - **Gain:** the risk drops for every tool at once, and author text stops sharing the reader's role. **Cost:** it lowers the risk and does not remove it: a model can still be talked round past a rule. The request shape changes, so answers shift in ways only the paid evaluation measures, and the markers add tokens to every tool result.

## Amendment — 2026-11-19 (IR-581): a passage the reader selected, under `research-12`

**Status: Decided by Jive Tyler I. Revalde, owner, in chat on 2026-11-19, and recorded here at the owner's direction.** Drafted by an AI agent. The owner chose a new pin over sending the selection note under `research-11`.

**Why.** IR-581 lets a Paper Chat question carry a passage the reader selected. Just before any model call, the runtime checks it against the paper's indexed text under the reader's grant (`ai/runs/anchor.py`). The model is then sent one more message before the question. That is new model-visible text, so it ships under a new pin (§14).

1. **`research-12` (prompt `agent-research-12`).** Same tools, checks and repairs as `research-11`, and paper text is quoted the same way. The instructions are research-11's plus one paragraph: a message starting `[IRIS selection]` is a passage the reader selected, with its page. It is the reader's selection, not a source the model has read, so the model finds it in the paper and cites what it read there. The message says whether the passage was found on that page of the version the model can read, and whether the reader selected it on that same version, another, or one not known. If it was not found, or the version differs, the model looks on nearby pages, reads the paper or searches it, and says so if it still cannot find it. If the message says the selection could not be used, the model does not guess what it said.
2. **A selection is never refused for not matching** (the owner's decision, 2026-11-19). The runtime checks it under the reader's grant just before the model is called and reports what it found. It withholds the quote only when this reader may not read the paper or the paper has no indexed text, so no text the disclosure gate has not passed reaches a vendor. A runtime whose pin is earlier than `research-12` refuses a question carrying a selection (`422 selection_unsupported`) rather than answer it without the passage.
3. **New AGENT runs are pinned to `research-12`.** A run pinned to an earlier version finishes on it, and every earlier version's text is unchanged byte for byte (`test_ai_runtime_prompts_contract.py` records research-12's digest beside the others).
4. **Not measured.** The added paragraph is in every new run's instructions, with or without a selection, so answers may shift. Only the paid answer-quality evaluation measures that, and it has not been run.

## Amendment — 2026-11-23 (IR-1278): a paper's recorded details, under `research-13`

**Status: Proposed.** Drafted by an AI agent for IR-1278; it needs the owner's decision before the pin ships. Nothing here is decided by the agent.

**Why.** The runtime could name a paper (`resolve_papers`), count and list papers by metadata, and read its text, but not say what was recorded about it. Authors, the Adviser, `publication_year`, `year_accomplished`, keywords and the abstract were unreachable, and every year meant `year_completed`. "Who wrote X?" was answered only when the title page extracted cleanly, and "papers published in 2024" was quietly answered with completion years.

1. **`paper_details(papers)` under `research-13` (prompt `agent-research-13`).** Given up to five paper handles this run issued, it returns per paper what the Publish form records (`RecordWriteSerializer`) plus `ip_type` (`ip_kinds` since IR-1356, ADR-077: the kinds Filed or Approved): title, authors in entry order, the Adviser's name, the three years, record type, Area, PSCED area, keywords, abstract, origin, the IP, commercialization, extension and ethics flags, and the offices the submitter requested. Not returned: owners' emails, the abstract file, author roles (the form does not set them), and the Publication and Conference rows (not on the form). The instructions are research-12's plus one paragraph: these are what the submitter entered, not text read from the paper, so they are given without passage handles, a null is "not recorded", no author or year comes from memory, and the filters' years are completion years.
2. **Read under the row policy, like every tool.** `records_record` and `records_author` are already protected tables the runtime reads under `research_record_ids()`, so a paper the reader may not read now (a draft, an embargoed paper, one outside a Paper Chat, one revoked mid-run) is the same `unknown_handle` as a handle never issued, for its owner too (IR-1252). A call that names several handles returns the readable ones and lists the rest as `not_found`.
3. **The Adviser by name only, through one definer function.** The Adviser is an account, and the runtime reads no `accounts_user` row. `iris_authz.research_advisers(bigint[])` (migration `ai/0051`), owned by `iris_authz_verifier` and executable by `iris_ai_runtime` alone, returns the catalogue's name (`User.get_full_name()`) or the name kept for a deleted Adviser (IR-785), and only for Records the caller's grant may read. The verifier gains `first_name`, `middle_initial`, `last_name` and `adviser_name`; it never returns an email. The migration grants those columns and the runtime's EXECUTE itself, as `0050` does, so a database provisioned before it works without re-running `provision_research_roles`; handing the function to the verifier needs a superuser, and provisioning does it otherwise. A published paper's Adviser is already shown by name to every reader in the catalogue.
4. **What may be stated.** The years a call returned may be stated without a passage handle; they are kept with the run's other computed figures, so a resumed run (IR-724) allows the same. A number in the abstract is what a submitter typed, not a passage read, so it still needs a cited passage. Catalogue names (type, Area, PSCED) may be quoted like a count's. Author and Adviser names are not checked against the record (follow-up). Title, abstract, Adviser, authors and keywords are quoted as paper text (IR-1173), since a submitter typed them.
5. **New AGENT runs are pinned to `research-13`.** Earlier pins keep their tools and their bytes; `test_ai_runtime_prompts_contract.py` records research-13's digest beside the others.
   - **Gain:** author, Adviser and year questions are answered from the record, and the model can say which year it means. **Cost:** a new definer function and four more verifier columns to keep confined; the paragraph is in every new run's instructions, so answers may shift, which only the paid answer-quality evaluation measures, and it has not been run. Like a listing, a details-only answer cites no passage, so the pre-delivery source recheck does not re-read it.

## Amendment — 2026-11-23 (IR-1300): fuller answers, under `agent-research-14` on Claude Haiku 5.5

**Status: Proposed.** Drafted by an AI agent for IR-1300 at the owner's direction (model and hosts chosen by the owner); it needs the owner's decision before it ships. Nothing here is decided by the agent.

**Why.** Answers to the same questions were 25-40% shorter under research-11 than under research-4, and readers expect a paragraph or more.

1. **`agent-research-14` reuses `research-13`'s tools.** Its text replaces "Write short paragraphs." with an instruction to give the direct answer, then add the paper's own method, findings and limits from the passages read, each cited, and never to pad with general knowledge. The pin is the pair `(agent-research-14, research-13)`, so no tool, check or checkpoint behaviour changes; every earlier pin keeps its bytes and `test_ai_runtime_prompts_contract.py` records the new digest.
2. **The model is `anthropic/claude-haiku-5.5`, routed `only: ["google-vertex", "amazon-bedrock"]`.** OpenRouter offers Haiku with zero retention only there: Azure's and Anthropic's endpoints answered 404 under `zdr: true`. The other routing controls and the $0.10/$0.50 price cap are unchanged; both endpoints list that price.
3. **Measured on 20 proxy questions, 2026-11-23** (12 mechanism, 4 cross-paper, 4 exact-term; ordinary depth). The wording alone on `gpt-6-luna` changed nothing beyond noise (median 409-453 characters against 503), nor did `verbosity: high` (428). Haiku with research-14: median 1,710 characters against 503, longer on 20 of 20, 104 citations against 44.
   - **Gain:** answers of several cited paragraphs. **Cost:** about 2.4x per question ($0.174 against $0.073 for the 20), 16 of 20 drafts needed the repair turn (unknown_title 16, unknown_citation 5, unsupported_number 3) against 6, and paper text now reaches Google or AWS rather than Azure. Correctness was not judged; the paid answer-quality evaluation has not been run on this pin.

## Amendment — 2026-11-24 (IR-1316): three dates and "recent", under `agent-research-15`

**Status: Proposed.** Drafted by an AI agent for IR-1316 at the owner's direction; it needs the owner's decision before it ships. Nothing here is decided by the agent.

**Why.** The model was never told today's date, so "recent" and "last year" had no meaning. Its year filters read `year_completed`, which the Publish form does not fill (it fills `year_accomplished`), so a paper submitted through the form left every year range. Publication year could not be filtered or sorted, and the date a paper was added was never given.

1. **One completion year: `year_accomplished`, else `year_completed`.** Ask IRIS (filters, groups, lists, details) and Discover (year filter, facets, year ordering, the paper page) read the same value. No stored value changes. The filter fix applies to every pin; earlier pins keep their text and tool schemas.
   - **Gain:** a paper is found by its year whichever way it was entered, and Discover and Ask IRIS agree. **Cost:** a record holding two different years is now counted by `year_accomplished`.
2. **Three dates under tool version `research-14`.** `search`, `count_records` and `list_records` filter by completion year, publication year and the day added (`created_at` in campus time); `list_records` sorts newest first by any of them; `count_records` also groups by publication year; `search`, `list_records` and `paper_details` return all three. A year range reports how many papers it left out for having no such year.
3. **Only published papers, unchanged.** Every read is under the row policy, so a draft or a paper in review gives no date, to its owner either (IR-1252, `ai/0050`). No grant, role or migration changes: the runtime already reads these columns.
4. **"Recent" is computed in code** (`ai/research/recency.py`) and sent with today's date in an `[IRIS today]` message before each question: this year and the four before it for completion or publication, the last 90 days for the day added. Completion is the default; the reader's "published" or "uploaded" picks the others, and the answer states the range.
   - **Gain:** one question always means one range, which a reader can check. **Cost:** the cut-offs are judgement; changing one is a one-line change.
   - **Considered:** letting the model choose (no fixed meaning, and it has no clock), and ranking newer papers higher in search (pushes weak matches above strong ones, and cannot be explained to a reader).
5. **What may be stated.** A date a call returned, and the ends of a range it used, may be stated without a passage handle, as a whole date: its day or month never supports another number. A question starting with `[IRIS today]` is marked as the reader's on every pin.
6. **New AGENT runs are pinned to `agent-research-15`/`research-14`.** `test_ai_runtime_prompts_contract.py` records its digest beside the others, all unchanged. Not measured: the added paragraph is in every new run's instructions, and no paid evaluation has been run on this pin.

## Note — 2026-12-13 (IR-1420): what later paid runs measured

**Status: A record of results. No decision above changes, and the earlier text stays as written.** Drafted by an AI agent at Ashlee Sean Abac's request; Jive Tyler I. Revalde, owner of the AI runtime, had not yet confirmed it when it was written. Three statements above were true on their dates and have since been overtaken.

| Statement | Since then |
|---|---|
| The switch (IR-957, 2026-11-09), items 1 and 7: two readers with different access (F12) are answered worse than Django did, 43.8% against 62.5% | IR-1004 (`research-8`) scored 87.5% on F12 on the merged code on 2026-11-10. The latest run scored 100% |
| `research-9` (IR-1166) and `research-10` (IR-1168): not measured, no paid run made | Measured together with `research-11` by IR-1196's run on 2026-11-17. The run can't separate the three |

**Latest run** (`20261117-012511-IR-956-answer-quality-a18a1698`, `research-11`, 108 questions, proxy corpus):

| | Django | Runtime |
|---|---|---|
| Correct | 36.1% | 82.4% |
| Citation support | 26.8% | 71.6% |
| F12, correct | 62.5% | 100% |
| F09, correct | 43.8% | 0% |
| Leaks | 0 | 0 |

- **IR-955's bar is still not met, on F09 alone.** All 8 of its questions fail because the set condenses a conversation by the manual action IR-957 removed. It needs a new set version that reaches automatic compaction. One earlier rerun passed every condition (`20261110-073221-…-cc05bafa`), but on code from before IR-957 merged.
- **The current pin is not measured.** `research-12` and later, and Claude Haiku 5.5 as the answering model (IR-1300), have had no paid run.

## Amendment — 2026-12-22 (IR-1437): brackets in formulas and code

**Status: Accepted.** Decided by Jive Tyler I. Revalde, owner, in chat on 2026-12-22. Drafted by an AI agent.

**Why.** The answer checks read every square bracket as a citation. `$x \in [0,1]$` could reach the reader as `$x \in $`, `$\sqrt[3]{v}$` as a plain square root, and `` `x[0]` `` as "not established" text. The AI Overview and the page made the same mistake with their own rules.

1. **A bracket is a citation only in ordinary text.** The AI runtime, the AI Overview and the page all follow this rule, as do earlier answers given back to the model.
2. **Values in formulas still need a source; ordinary constants and numbers in code do not.** `$n = 512$` fails when no cited passage says 512, and `y = x[0] * 0.5` in a code block does not. The whole numbers 0 to 10, and 100, pass as notation, as in a cube root, `$y = 2x + 3$` or `$\times 100\%$`. They still need a source when they are the value stated, as in `$n = 5$` or `$5$` alone; after `=` or `>`, 0 and 1 pass.
   - The owner first decided that every number in a formula needs a source, and loosened it the same day. The exact line between a constant and a value was drawn by the AI agent; the owner confirms it by approving the pull request.
   - **Gain:** common formulas are not marked "not established". **Cost:** an invented small coefficient, such as the 2 in `$y = 2x$`, is not caught.
3. **A formula on lines of its own is supported by the citations in the sentence just before or after it.** If it still fails after the repairs, the "(the sources read do not establish this)" note goes on its own line below, so the formula still renders.
4. **`\(…\)` and `\[…\]` are rewritten as `$…$` and `$$…$$` before delivery,** because the page renders only the dollar forms. Two sums of money, as in "$5 to $10", are escaped so they do not read as a formula. A citation typed inside a formula moves to just after it.
5. **The rule is kept in two identical Python files,** `ai/domain/answer_text.py` and `backend/apps/ai/answer_text.py`, because the two services ship separately. A test fails if they differ. The page uses its Markdown parser instead, and all three pass `ai/tests/fixtures/answer_text_cases.json`.
   - **Gain:** no new dependency and no protocol change. **Cost:** a change to the rule is made in two files.
   - **Considered:** a Markdown parser in each Python service (exact, but a new dependency in both), and sending citation positions to the page (one rule, but a protocol change and no fix for stored answers).

Prompts, tools and pins are unchanged, so `agent-research-15` stays current. Stored AI Overviews keep the text they were saved with. Asking the model to write formulas as LaTeX is IR-1438 "Ask IRIS writes formulas as LaTeX". Not measured: no paid run was made.

## Amendment — 2026-12-22 (IR-1438): formulas written as LaTeX, under `agent-research-16`

**Status: Proposed.** Drafted by an AI agent for IR-1438; it needs the owner's decision before it ships. Nothing here is decided by the agent.

**Why.** The instructions never said how to write a formula. They said to use "no other brackets" than citations and to describe transcribed formulas "as read", so the model could put $x \in [0, 1]$ into words although the page can typeset it. IR-1437 "Formulas and code in AI answers lose their square brackets" had to land first: without it, more LaTeX meant more damaged formulas.

1. **`agent-research-16` reuses `research-14`'s tools and changes two rules of `agent-research-15`'s text.**
   - *Brackets:* outside formulas and code, no square brackets other than citations. Every formula is LaTeX, `$...$` inside a sentence and `$$...$$` on lines of its own. Brackets inside formulas and code are allowed. Citations stay outside formulas; a formula on lines of its own is cited in the sentence just before or after it, which is where IR-1437's check looks.
   - *Transcribed formulas:* written as LaTeX with the symbols and numbers as read, never corrected or completed. "As read" is kept as a rule about content, no longer about form.
2. **The repair message follows the same rule under this pin.** For an unknown citation it told the model to "use no other brackets", which would have undone item 1 on a repaired draft. `agent-research-16` is told "no other square brackets outside formulas and code"; every earlier pin still gets the old sentence.
3. **New AGENT runs are pinned to `agent-research-16`/`research-14`.** Every earlier version keeps its bytes, and a run pinned to one finishes on it. `test_ai_runtime_prompts_contract.py` records the new digest beside the others. No tool or answer check changes.
   - **Gain:** formulas should reach the reader typeset instead of in words, and no instruction contradicts what the checks allow. **Cost:** about 75 more words in every run's instructions. More formulas also means more numbers inside formulas to check, so more drafts may need the repair turn. A single dollar amount beside a formula in one paragraph, as in "costs $5 for $x$ units", can still be misread as a formula; IR-1437 escapes amounts only when there are two or more, and more formulas make this likelier.
   - **Considered:** turning formulas in words into LaTeX after the answer is written (no prompt change, but it guesses at meaning), and editing `agent-research-15` in place (no new version, but it changes a pinned text and breaks saved checkpoints).

**Not measured.** The tests use a scripted model, so they show what the model is told, not that it obeys. Whether answers change can only be seen in a paid run, which needs the owner's approval; none was made.

## Amendment — 2026-12-22 (IR-1440): the answering model can look at a paper's figures, under `agent-research-17`

**Status: Proposed.** Drafted by an AI agent for IR-1440. The owner chose items 1 to 4 on 2026-12-22, from the options listed here; the amendment as a whole still needs review before it ships.

**Why.** The runtime reads extracted text, so a question such as "what does Figure 3 show?" could only be answered from the words around the figure. The stored machine description is not an answer: it was written for search and is never shown or quoted (ADR-056 decision 10, kept by ADR-067). Here the model looks at the image itself.

1. **The runtime asks Django for the image each time.** Two routes, `GET /api/v1/ai/internal/records/<id>/figures/` and `…/figures/<figure_id>/`, need the shared service secret and the reader's own `reader_session` grant. On every call Django checks the reader (an active, unlocked account that has answered the current data notice, ADR-054 decision 3), any Paper Chat scope, the disclosure gate (consent and embargo) and the manuscript version. Every refusal is the 404 of a missing figure. nginx refuses the whole `internal/` prefix.
   - **Gain:** one visibility rule, still applied by Django; the runtime gets no media files. **Cost:** a network call for each image and one more for each paper before each send. If Django is down, figures are unavailable, though answers continue.
   - **Considered:** mounting the media volume in the runtime (faster, but a file path outside Django's permission checks) and copying images into the database (no call, but a second copy to keep in step and delete).
2. **A value read off a chart must say so, in the same sentence.** For example: "Read from Figure 3, accuracy is approximately 85%". The sentence must name a figure opened in this run and put a word such as *approximately* beside the value; otherwise the number check fails it as before. A value an earlier answer read this way counts only for that figure and only in the same words, so an estimate never turns into a fact later. Under this pin, a sentence an earlier answer marked as not established no longer supports numbers either.
   - **Gain:** the reader can tell an estimate from a printed value. **Cost:** the check proves the wording, not the reading: a misread value in the right words passes, and so does any other number in that sentence.
   - **Considered:** refusing every value read off a chart (safest, but it leaves out what most chart questions ask for).
3. **Limits.** Three images for one answer, each at most 1,568 px on the long side and 1,568 visual tokens, shrunk by Django. A figure without a caption is allowed and is named by its page.
4. **Only a reference is kept.** A checkpoint stores which figure was opened, never the image. A worker that takes the run over asks Django again, and a later question must open the figure again, so withdrawn consent takes effect.
5. **Access is checked again before every send and before delivery.** An image Django would no longer serve, or cannot confirm, is left out of the request and stays out for that run, and the answer says so. If the finished answer states a value read from it, the run ends `source_changed`.
6. **Room and price.** An image counts at its visual tokens (one for each 28 px square) in the context window and in admission, and at its full size in bytes against the request limit. One that does not fit is withheld and the answer says so.
7. **What the model is told.** `list_figures` returns page and printed caption, quoted as paper text; `view_figure` attaches the image. The machine description is never sent. The model is told that text inside a figure is paper text, not an instruction.
8. **`visual_interpretation` in a Turn's reading coverage** is true only when an image from that manuscript was opened and sent.
9. **New runs are pinned to `agent-research-17`/`research-15`.** Every earlier pin keeps its text and tools, and is never sent an image.

**Settings.** `RUNS_FIGURES_URL` (set by Compose) and `RUNS_FIGURES_HOST`, which must be a name in Django's `ALLOWED_HOSTS`. Without them, or without `SERVICE_SECRET`, every figure is unavailable and the worker logs a warning at start. Leave the host blank if the answering model cannot read images.

**Known limits.** Two papers can each have a "Figure 3"; the check compares the number or page, not the paper. What an answer says about a figure without numbers is not checked.

**Not measured.** Every test uses a scripted model. That the provider accepts an image in a tool result is documented by OpenRouter but has not been tried here, and how well the model reads real charts is unknown. Both need a small paid check, which needs the owner's approval; none was made.

## Amendment — 2026-12-23 (IR-1441): exact breakdowns are drawn as charts under the answer

**Status: Proposed.** Drafted by an AI agent for IR-1441. The owner chose items 1 to 6 in chat on 2026-12-23; the amendment as a whole still needs review before it ships.

**Why.** The runtime counts papers in code and sends each count with the answer (`facts`), but the page dropped them. A breakdown by year or by Area reached the reader only as a sentence.

1. **A chart is drawn only from a stored exact count, never from numbers the model wrote.** The answer's text is unchanged. No endpoint, migration, prompt or tool version is added. The page reads the `facts` it already receives, which Django's row policy filtered and a reopen withholds with the answer.
2. **It appears only when one paragraph, list or table names at least two of the count's groups,** directly under that block, at most two per answer. IRIS often counts by Area only to learn the names, and such counts are stored too: of 28 stored breakdowns in the development database, this rule showed 4 and hid 24.
   - **Gain:** no chart about something the answer does not say. **Cost:** an answer that names one group, or spreads the groups over several paragraphs, shows none.
   - **Considered:** showing every stored breakdown (most would be unrelated), and letting the model ask for a chart (a new prompt version, and one more thing it can get wrong).
3. **The reader can change the view** (columns, line for years only, pie, table), show counts or shares, and change the order. Years include those between the first and last with no papers, as 0. Papers with no value come last as "Not recorded". Ten groups are shown until the reader asks for all; a pie gathers the smallest as "Other". The table holds every value for keyboard and screen readers.
4. **Selecting a group puts a question in the message box,** with the count's own filters. It is never sent, and never replaces words the reader typed.
5. **No link to Discover.** Discover lists published papers only, so its number could differ from the count.
6. **Recharts draws the charts** (MIT), in a chunk loaded only when an answer has one: about 130 KB compressed. If it fails, the table is shown.
   - **Gain:** lines, pies, tooltips and keyboard movement without writing them here. **Cost:** a dependency and that download.
   - **Considered:** Mermaid (static, and the site's Content-Security-Policy blocks the styles it injects), Chart.js (about 55 KB, but drawn on a canvas that a screen reader cannot read) and plain HTML bars (no download, no line or pie).

**Known limits.** The page matches group names in the text, so a paraphrased Area is not recognised. A chart shows the count as it was when the answer was written; the caption gives the date. Downloads and copied answers stay text. The model is not told that charts are drawn, so asked for one it may still say it cannot make it; that needs one sentence in the next prompt version.

## Amendment — 2026-12-23 (IR-1156): titles are checked as titles and quotations as quotations, under `agent-research-18`

**Status: Accepted.** Approved by Jive Tyler I. Revalde, owner, in chat on 2026-12-23. Drafted by an AI agent. The rules below are IR-1156's acceptance criteria, written 2026-11-16. This approves the decision, not the code, which is reviewed in its PR.

**Why.** The title check (§15) read every quoted or italic phrase as a paper title, so "HSC *i* and *z* images" and an exact quotation of a cited passage were refused as unknown titles. It also left formulas out of a title before comparing it, so a paper whose title holds a formula could never be named. Each refusal costs a repair, and after two a correct sentence is delivered marked "(the sources read do not establish this)". In the development run of 2026-12-23, `unknown_title` was among the two commonest reasons a draft was refused.

1. **Only `«…»` and a phrase introduced as a paper ("the paper titled …") are title claims.** They are compared as written, formulas included, whichever way a formula is typed. Italic text is not checked.
2. **Words in quotation marks must appear in a passage the same sentence cites,** whole and in order, ignoring case and punctuation. An ellipsis marks an omission. A title, caption or catalogue name the run was shown may also be in quotation marks. Anything else is refused with its own code, `unknown_quotation`.
   - **Gain:** a correct quotation passes, and an invented one is now caught as what it is. **Cost:** quotation marks used for emphasis, or to repeat the reader's own words, still cost a repair, as they did before.
3. **`agent-research-18` is `agent-research-17` with one more repair rule:** quote the source exactly or drop the quotation marks, and keep every other quotation. Its instructions and tools are the same bytes. Earlier pins keep their repair text, which calls such words a title. New runs are pinned to `agent-research-18`/`research-15`.

**Not measured.** The tests use a scripted model. Whether fewer real drafts are refused needs a paid run, which needs the owner's approval; none was made.

## Amendment — 2026-12-23 (IR-1444): the reader's own images

**Status: Accepted** by Jive Tyler I. Revalde, owner, in chat on 2026-12-23, with [ADR-080](080-readers-attach-images-in-ask-iris.md), which decides it. New runs pin `agent-research-19`/`research-16`: a question may carry up to ten images the reader attached, and `view_attachment` opens one from an earlier question. The runtime may read, bind and delete rows of one Django table, `ai_chatattachment`, always as the reader its grant names. It keeps `agent-research-18`'s title and quotation checks and repair wording (IR-1156); words quoted from the reader's own image are exempt, only in a sentence that names it.

## Amendment — 2026-12-23 (IR-1448, IR-1449, IR-1450): charts from the values a paper states, under `agent-research-20`

**Status: Accepted.** Approved by Jive Tyler I. Revalde, owner, in chat on 2026-12-23, including how the reader's wish for only a chart is recognised (item 7). Drafted by an AI agent. This approves the decision, not the code, which is reviewed in its PRs.

**Why.** IRIS drew charts only from counts it computed (IR-1441). Asked to chart a paper's results, the model typed bars out of block characters inside a code block. Code is skipped when an answer's numbers are checked, so those numbers reached the reader unchecked: 7 of 728 stored answers in the development database hold such a drawing, one of them with invented numbers.

This changes one sentence of the IR-1441 amendment. A chart is still never drawn from numbers only the model wrote. It may now also be drawn from **values in the answer's own table that code has found in the cited passages**.

1. **The source is the visible table,** an ordinary Markdown table with a citation in each row.
   - **Gain:** if there is no chart, the table is still the answer, and a copied answer still makes sense. **Cost:** a table with an unclear layout is not charted.
   - **Considered:** a hidden data block that only the page reads. It is easier to parse, but a failed one leaves nothing, or code, in front of the reader.
2. **Code checks every value.** Each must appear in a passage its own row cites, and that passage must hold the main words of the row's label. A value the passage gives in another unit is refused. If one value fails, the table stays and there is no chart.
   - **Gain:** an invented number is never drawn. **Cost:** some correct tables get no chart, and the check cannot tell which value belongs to which label: a passage stating several values passes two swapped ones, and column names are not checked. So the caption says "Values as stated in the paper" and keeps the citations.
3. **Charts appear on their own** for tables of 2 to 12 rows with at least 3 values, up to 3 number columns and one shared unit, at most two per answer. With no unit written, several columns are charted only when every value is between 0 and 1, and a column named only "Value" or "Result" is not charted, because nothing shows that the values are comparable.
4. **Views:** columns and table, and a line when the rows are years or increasing numbers. No pie, since stated values are rarely parts of a whole. Columns start at zero.
5. **Estimates and made-up numbers are never charted.** A value read off a Figure or a reader's image (IR-1440, IR-1444) is not in a cited passage, and a cell holding anything but one number and its unit is refused.
6. **A chart typed with text characters is refused.** The draft goes back for correction, within the two corrections already allowed. If the drawing is still there it is removed, one line says so, and the rest of the answer is kept.
7. **A reader can ask for only the chart.** The model still writes the table, with `<!-- chart only -->` above it. IRIS removes that mark, checks the table as usual and tells the page that the chart may take the table's place. The card keeps its citations and its own Table view, and a copied answer keeps the table. If no chart can be drawn, the table is shown and one line says why.
   - **Gain:** the reader asks in their own words, in any language, and the numbers are never lost. **Cost:** the model can miss the wish, and then both are shown.
   - **Considered:** matching phrases such as "no table" in code (breaks on other wording and languages), and a button on the page that hides the table (always works, but the reader has to press it each time).
8. **`agent-research-20` is `agent-research-19` with one more paragraph and one more repair rule,** and `research-16`'s tools. It also tells the model that the page draws charts, which IR-1441 left out. Earlier pins keep their text and behaviour, and get no such chart.
9. **The values are a new kind of fact on the Turn,** `stated_values`. No migration or endpoint is added. They are withheld with the answer once a source is no longer readable.

**Not measured.** The tests use a scripted model. Whether a real model writes such tables, and how many pass the check, needs a paid run, which needs the owner's approval; none was made.
