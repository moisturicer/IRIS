# IRIS Documentation

**Purpose.** The map of IRIS documentation and the authority hierarchy between the parts.
**Owns.** Which document is authoritative for what, and where to find it.
**Does not own.** Any subject matter itself — every fact lives in exactly one document, and this file points at it.
**Update when.** A document is added, removed, or changes responsibility.

> **`SRS.md` and `SDD.md` are frozen (2026-09-03)** — retained as thesis deliverables, out of date, and **not an authority for engineering work.** `docs/adr/` is the baseline. See the hierarchy below.

---

## Source-of-truth hierarchy

| # | Authority | Location | Owns |
|---|---|---|---|
| 1 | **Decisions, requirements and design** | [`adr/`](adr/README.md) | What the system must do, how it is structured, and why. **The authority** |
| 2 | **Engineering** | [`engineering/`](engineering/) | How the team builds, tests, reviews, releases, maintains |
| 3 | **Code and tests** | `backend/`, `frontend/` | Actual behaviour |
| 4 | **Jira** | [project IR](https://citiris.atlassian.net/browse/IR) | Planning and tracking. **Never a requirements authority** |
| — | **Frozen** | [`SRS.md`](SRS.md), [`SDD.md`](SDD.md) | **Thesis deliverables. Out of date, unmaintained, and not consulted or cited for engineering work.** `FR-`/`NFR-` ids survive as labels only |

**When these conflict, the higher one wins and the lower one is corrected.** A contradiction is a defect: record it, do not silently reconcile it.

A requirement is not satisfied because code exists for it. It is satisfied when a test demonstrates it and the evidence is recorded.

---

## The map

### Decisions
| Document | Owns |
|---|---|
| [`adr/`](adr/README.md) | Every decision, with its status |

ADRs are immutable once accepted. A changed decision gets a **new** ADR that supersedes the old one, or a dated amendment.

### Design
| Document | Owns |
|---|---|
| [`workflow_routing_architecture.md`](workflow_routing_architecture.md) | The workflow's data model, state mapping and migration. Companion to [ADR-021](adr/021-reviewer-directed-routing.md) and [ADR-022](adr/022-explicit-document-requests.md) |
| [`document_requirements_architecture.md`](document_requirements_architecture.md) | Document templates and office checklists (FR-M2-01) |
| [`institution_configuration_boundary.md`](institution_configuration_boundary.md) | What an institution may configure and what stays fixed |
| [`review_workspace_roadmap.md`](review_workspace_roadmap.md) | **Proposed.** Reviewing Versions of a paper the way a pull request is reviewed |
| [`client_caching_spec.md`](client_caching_spec.md) | **Proposed.** Client-side caching between pages, the input to IR-1032 |
| [`chunker_architecture.md`](chunker_architecture.md) | The chunk as the retrievable unit, the design [ADR-013](adr/013-chunk-level-rag-pipeline.md) adopts |
| [`rag_architecture.md`](rag_architecture.md) · [`rag_third_party_services_architecture.md`](rag_third_party_services_architecture.md) | The September 2026 pipeline design and provider survey. [ADR-049](adr/049-dedicated-ai-runtime-and-local-research.md) and [ADR-056](adr/056-manuscript-extraction-moves-to-llamaparse.md) win where they differ |
| [`superpowers/specs/`](superpowers/specs/2026-10-31-ai-runtime/README.md) | The AI runtime's accepted specification, which ADR-049 cites |

### Engineering
| Document | Owns |
|---|---|
| [`engineering/SDLC.md`](engineering/SDLC.md) | Branching, PRs, CI, review, release and the board |
| [`engineering/DEFINITION_OF_DONE.md`](engineering/DEFINITION_OF_DONE.md) | **The Definition of Done** |
| [`engineering/CODING_STANDARDS.md`](engineering/CODING_STANDARDS.md) | What review checks that tools cannot |
| [`engineering/DEVELOPMENT.md`](engineering/DEVELOPMENT.md) | Setup, commands, environment, troubleshooting |
| [`engineering/AI_RUNTIME_LIMITS.md`](engineering/AI_RUNTIME_LIMITS.md) | The AI runtime's limits and who approved them |
| [`engineering/PDF_INTAKE.md`](engineering/PDF_INTAKE.md) · [`RESEARCH_METADATA.md`](engineering/RESEARCH_METADATA.md) · [`RESPONSIVE_LAYOUT.md`](engineering/RESPONSIVE_LAYOUT.md) | Uploaded PDF checks, correcting declared metadata, layout rules |
| [`engineering/IR-260-cutover.md`](engineering/IR-260-cutover.md) · [`DOCLING_RESOURCES.md`](engineering/DOCLING_RESOURCES.md) · [`RESEARCH_LANE_ROLLOUT.md`](engineering/RESEARCH_LANE_ROLLOUT.md) | **Historical.** Kept because traceability or an ADR cites them |

### Testing, security and privacy
| Document | Owns |
|---|---|
| [`testing/TEST_PLAN.md`](testing/TEST_PLAN.md) | Test strategy, levels, execution, evidence rules |
| [`testing/TRACEABILITY.md`](testing/TRACEABILITY.md) | **The single traceability mechanism**, one file per requirement or ticket in `testing/traceability/`, evidence in `testing/evidence/` |
| [`testing/load/`](testing/load/README.md) | The load and concurrent-write test plans and results |
| [`security/SECURITY.md`](security/SECURITY.md) | Authentication, authorization, file access, secrets, boundaries, known defects |
| [`security/DATA_INVENTORY.md`](security/DATA_INVENTORY.md) · [`compliance/`](compliance/IR-123-processing-review.md) · [`policy/`](policy/privacy-proposed.md) | Personal data held, the processing review, and the proposed privacy notice and terms |

### Research and product
| Document | Owns |
|---|---|
| [`evaluation/`](evaluation/README.md) | Retrieval and answer-quality evaluation, with every run's raw result |
| [`mvp-validation/`](mvp-validation/00-validation-strategy.md) | **Research validation methodology.** ISO 9241-11, GQM, SUS, the controlled comparison, respondent plan, analysis plan |
| [`ui-ux/`](ui-ux/01-design-system.md) | The design system and per-screen specifications |
| [`frontend_redesign_spec.md`](frontend_redesign_spec.md) · [`frontend_ui_audit_spec.md`](frontend_ui_audit_spec.md) | The redesign's decisions, and those from the November 2026 audit in `iris-uiux-audit/` |
| [`brand/`](brand/README.md) | The Folio Ribbon identity files |

> **Research validation and engineering testing are deliberately separate.** `mvp-validation/` answers *does the workflow model improve on the manual process?* `testing/` answers *does the code do what the requirement says?* Do not merge them.

### Thesis deliverables
Not an authority for engineering work.

| Document | Versions |
|---|---|
| Requirements | [`SRS.md`](SRS.md) (frozen), [`SRS-v2.md`](SRS-v2.md), [`SRS-v3.md`](SRS-v3.md) |
| Design | [`SDD.md`](SDD.md) (frozen), [`SDD-v2.md`](SDD-v2.md), [`SDD-v3.md`](SDD-v3.md) |
| Tests | [`STD-v2.md`](STD-v2.md), [`STD-v3.md`](STD-v3.md) |
| Project plan | [`SPMP.md`](SPMP.md), [`SPMP-v2.md`](SPMP-v2.md), [`SPMP-v3.md`](SPMP-v3.md) |
| Traceability matrix and inventory | [`RTM-v2.md`](RTM-v2.md), [`RTM-v3.md`](RTM-v3.md), [`REQ-INVENTORY-v2.md`](REQ-INVENTORY-v2.md), [`REQ-INVENTORY-v3.md`](REQ-INVENTORY-v3.md) |
| Figures | `diagrams/` |
| Jira tickets | [`jira-tickets.md`](jira-tickets.md), a dated copy of ticket titles, types and statuses |
| Google Doc | [IRIS Software Engineering](https://docs.google.com/document/d/11x7HHxNPOQNLI91OU1QJ-aPWFKvK1yDwb4p-PaFHVcE/edit?usp=sharing), the team's software engineering documents |

### Agents
| Document | Owns |
|---|---|
| [`agents/issue-tracker.md`](agents/issue-tracker.md) | Jira access via MCP, the state mapping and the label taxonomy |
| [`agents/triage-labels.md`](agents/triage-labels.md) | The five canonical triage roles mapped onto IRIS labels |
| [`agents/domain.md`](agents/domain.md) | How agents read `CONTEXT.md` and `docs/adr/` before exploring |

### Kept as cited evidence
Superseded, and not a source of current facts. ADRs or active documents cite them.

| Folder | What it was |
|---|---|
| [`architecture-review/`](architecture-review/00-review-summary.md) | The August 2026 audit that produced the first ADRs, and later AI proposals |
| [`architecture-tasks/`](architecture-tasks/00-index.md) | The first backlog, now tracked in Jira |
| [`prototypes/`](prototypes/) | Interface prototypes cited by ADR-032 and ADR-047 |
| [`archive/`](archive/README.md) | Older documents, each with what replaced it |

---

## Known contradictions

Recorded rather than silently reconciled. Each needs a decision.

| # | Contradiction | Status |
|---|---|---|
| 1 | **Docling-serve** deferred by ADR-006 while the chunker needs structured input | **Resolved 2026-09-03** — [ADR-016](adr/016-docling-structured-extraction.md) amends ADR-006. No SRS amendment needed; the SRS is frozen |
| 2 | `docker_compose_rag_services.md` and `rag_pipeline_service_map.md` describe an **eleven-phase RAG pipeline**; two phases exist | **Resolved 2026-09-02** — both moved to [`archive/`](archive/README.md). ADR-006 owns the pipeline scope |
| 3 | Both Compose files declare an **`ai-gateway`** service; ADR-010 and ADR-012 reject it | **Resolved** — [ADR-014](adr/014-ai-gateway-as-a-service.md) supersedes ADR-012 and adopts it, and [ADR-049](adr/049-dedicated-ai-runtime-and-local-research.md) covers the AI runtime |
| 4 | `backend_frontend_architecture_review.md` predates the verified review | **Resolved 2026-09-02** — moved to [`archive/`](archive/README.md); [`architecture-review/`](architecture-review/) supersedes it |
| 5 | `main` and `refactor/docker-service` carried different documentation sets | **Resolved 2026-09-02** — merged. The legacy per-module `software-requirements/M01-M08`, and the byte-identical `SRS (2).md` / `SDD (2).md` copies, were removed |
| 6 | **ADR-011**, [`mvp-validation/FRAMEWORK_DECISION.md`](mvp-validation/FRAMEWORK_DECISION.md) and [`mvp-validation/01-framework-selection.md`](mvp-validation/01-framework-selection.md) each state the evaluation-framework decision | Open — three statements of one decision. ADR-011 is authoritative; the other two should be reduced to the evaluation detail the ADR does not carry |
| 7 | The **SRS service table** lists no FastAPI gateway; [ADR-014](adr/014-ai-gateway-as-a-service.md) deploys one | **Moot 2026-09-03** — the SRS is frozen and is no longer an authority. ADR-014 stands alone |
| 8 | `security/SECURITY.md` §8 recorded external AI transmission as **UNCONFIRMED**; [ADR-015](adr/015-voyage-embedding-and-reranking.md) sends chunk text to Voyage | **Resolved 2026-11-02 (IR-670)** — ADR-015 dropped the sign-off precondition on 2026-09-04, and [`security/SECURITY.md`](security/SECURITY.md) §8 now lists its remaining conditions |
| 9 | [`architecture-review/04-ai-rag-architecture.md`](architecture-review/04-ai-rag-architecture.md) states `ai/` has no source directory | Stale — `ai/` exists. It predates ADR-014. `security/SECURITY.md` no longer says so (IR-670) |

---

## Conventions

Every engineering document states, at the top: its purpose · what it owns · what it does **not** own · its authority · what it depends on · when to update it.

**No fact appears in two documents.** If it is needed in two places, one states it and the other links.

**File naming.** `SCREAMING_SNAKE.md` for a standalone named document (`SRS.md`, `TEST_PLAN.md`, `DEFINITION_OF_DONE.md`). `NN-kebab-case.md` for an ordered series (`architecture-review/`, `architecture-tasks/`, `mvp-validation/`, `ui-ux/`, `adr/`). `kebab-case` for directories. No spaces, parentheses, or version suffixes in filenames.

*Baseline: `main`. Last reviewed: 2026-12-25.*
