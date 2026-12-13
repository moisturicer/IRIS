## **CEBU INSTITUTE OF TECHNOLOGY**

**UNIVERSITY**

COLLEGE OF COMPUTER STUDIES

# **Software Design Description**

## *for*

## I.R.I.S. – Intelligent Research & IP System

**Version 3.0 (as built)**

**Change History Signature**

| Date | Reason | Feedback |
| :---: | ----- | :---: |
| May 2026 | v1: initial design for the planned system (seven modules, Qdrant, LangChain, OpenDataLoader, on-premise hosting). | |
| November 2026 | **v2: rewritten to the built MVP; see SRS v2 Appendix A: v1 → v2 mapping.** Re-shaped into the seven SRS v2 modules. Architecture, technology stack, data model and every sequence are redrawn from the code. Designs for removed features (Auth PIN, file storage, KPI dashboard, `RAGConfiguration`) are dropped. | Pending review (IR-1275) |
| November 24, 2026 | Re-pinned from `a46d7fc4` to `c01f0ef1`, after IR-1322. Review workflow components, sequences and schema updated for *Request changes* and held uploads (ADR-022 Amendment 8); `ai-migrate` added to the services; screens retaken from a local build. | Pending review (IR-1275) |
| November 25, 2026 | Re-pinned from `c01f0ef1` to `2d8d4e4a`, after IR-1325. Document requests are drafts that *Finish review* sends (`send_drafts`, `documents.0030`); `RequestChangesFields` removed; notes and highlights on published papers only (IR-1326, `library.0009`); reading history as a pop-up (IR-1331). Each feature gains a seventh part, Tests. | Pending review (IR-1275) |
| December 6, 2026 | **v3: the design as built at `93bf89f4`; see SRS v3.** IP release moves to ITSO (`records.0045`); document requests lose accept and reject and gain `UploadSeen` (`documents.0031`); the review workspace's *Start review* cover, *Finish review* footer, *Add a colleague* link and `useViewLocation`; `useFocusRefresh` and the queue hints; student tours (`accounts.0025`, `0026`); the frontend shell's page frame, sidebar groups and close X. §3 gives the test runs at the pin, and Annex A maps IEEE 1016. Proposes, not built, the designs of the two requirements the MVP validation called for: §3.2.9, Advisers' required documents (under an ADR-063 amendment accepted on 2026-12-06), and §3.7.4, dark mode. Diagrams redrawn at the pin and screens retaken from a local build. | |
| December 10, 2026 | **v2 re-fixed** from `2d8d4e4a` to `93bf89f4`, the last commit before any work that came from the MVP validation (IR-1275). | Pending review (IR-1275) |
| December 10, 2026 | **v3 rewritten as built at `78c45730`; see SRS v3.** The text of 6 December gave a proposed design for FR-2.9 (Advisers' own required documents) and FR-7.4 (dark mode). FR-7.4 is now described as built: a browser-kept preference applied by `theme-v1.js` before the first paint, and semantic theme tokens, with no backend field. FR-2.9 now describes the Template on a document request (IR-1381, `documents.0032`); the Advisers' list was not built. New designs for record types (`records.0047`), Areas (`records.0049`), Also published in (`records.0048`), IP document status (`records.0050`, ADR-077) and research performance; updated owner picker, continuation drafts (`records.0046`), next steps, RDCO-only import and guided tours for every role. Diagrams redrawn and screens retaken at `78c45730`. | IRIS MVP Validation Form; the SE2 professor (RDCO and Adviser) |
| December 11, 2026 | **v3 re-pinned from `78c45730` to `f48edb0c`; see SRS v3** (IR-1416), still version 3. The review flow follows ADR-078 (IR-1413): `routing.accept_and_route` sends to the offices or to RDCO, never both; `routing.hand_back` opens RDCO's turn once every office has cleared, and `decisions` refuses RDCO's Decision until then; offices finish only by clearing, and the *Clear* and *Record finding* dialog is gone. Also the *Your next steps* card (IR-1401), the Documents tab's groups (IR-1403, IR-1399), Publish by record type and *Also published in* while publishing (`records.0051`; IR-1405, IR-1412), the registration policy (IR-1406), the Calls filters (IR-1407), appearance tiles (IR-1404) and profile photos (IR-1408). Every test file named here was checked to exist at `f48edb0c`; the three end-to-end titles quoted inexactly at `78c45730` are corrected. Sequence diagrams of FR-3.1 to FR-3.3 redrawn; the affected screens retaken from a local build at `f48edb0c`. | Hermoine Zozobrado (ADR-078) |
| December 13, 2026 | **Statuses brought up to date; see SRS v3** (IR-1420), still version 3 and still the design at `f48edb0c`. 31 features' statuses follow the matrix as it stands after STD 3.0's results were recorded (PR #1118). The load-testing row says what was run on 11 December (IR-95). Removes a leftover line that called Sections 3.2.9 and 3.7.4 proposed and not started: both are built, and described here as built. No design changes. | Pending review |

**Preface**

This Software Design Description (SDD) describes how IRIS is built: its services, data model, components and the main interactions between them. It is derived from the Architecture Decision Records in `docs/adr/` and from the code at commit `f48edb0c` on `main`. **Where they differ from this document, they win.** It is a thesis deliverable, not an engineering authority. Requirements are those of SRS v3 (`docs/SRS-v3.md`), and its requirement IDs (FR-1.1 … FR-7.3) are used here.

**Table of Contents**

- 1. Introduction
  - 1.1 Purpose
  - 1.2 Scope
  - 1.3 Definitions and Acronyms
  - 1.4 References
- 2. Architectural Design
  - 2.1 System Architecture Diagram
    - Cross-cutting design
    - Data model
  - 2.2 Technology Stack
- 3. Detailed Design
    - Module 1: Accounts and Access
      - 3.1.1 Sign-up, Consent and Email Verification (FR-1.1)
      - 3.1.2 Sign In, Stay Signed In, Sign Out (FR-1.2)
      - 3.1.3 Account Protection (FR-1.3)
      - 3.1.4 Account Recovery (FR-1.4)
      - 3.1.5 Roles, Role Requests and Office Coordinators (FR-1.5)
      - 3.1.6 Account Administration (FR-1.6)
      - 3.1.7 Personal Data Rights (FR-1.7)
    - Module 2: Records and Submission
      - 3.2.1 Publish a Record (FR-2.1)
      - 3.2.2 Required Documents and Templates (FR-2.2)
      - 3.2.3 Upload Checks (FR-2.3)
      - 3.2.4 Versions (FR-2.4)
      - 3.2.5 Download Requests and Watermarked Copies (FR-2.5)
      - 3.2.6 Delete Requests (FR-2.6)
      - 3.2.7 Bulk Import from Excel (FR-2.7)
      - 3.2.8 Discover: Browse and Search (FR-2.8)
      - 3.2.9 Advisers' Required Documents (FR-2.9, proposed)
    - Module 3: Review Workflow (Thesis Core)
      - 3.3.1 Adviser-First Review (FR-3.1)
      - 3.3.2 RDCO Routes and Decides at Any Time (FR-3.2)
      - 3.3.3 Parallel Office Clearance (FR-3.3)
      - 3.3.4 Clearance-Aware Resubmission (FR-3.4)
      - 3.3.5 Explicit Document Requests (FR-3.5)
      - 3.3.6 Review Threads and Comments (FR-3.6)
      - 3.3.7 Turnaround, Reminders and Escalation (FR-3.7)
      - 3.3.8 IP Type on Published Records (FR-3.8)
    - Module 4: Notifications
      - 3.4.1 In-App and Email Notifications (FR-4.1)
      - 3.4.2 Live Updates (FR-4.2)
    - Module 5: Indexing and AI (Thesis-Critical)
      - 3.5.1 Extraction (FR-5.1)
      - 3.5.2 Chunking and Embedding (FR-5.2)
      - 3.5.3 Disclosure Gate (FR-5.3)
      - 3.5.4 Ask IRIS (FR-5.4)
      - 3.5.5 Paper Chat (FR-5.5)
      - 3.5.6 AI Overview (FR-5.6)
      - 3.5.7 Degradation When AI Is Unavailable (FR-5.7)
      - 3.5.8 Index Administration (FR-5.8)
    - Module 6: Reader Library and Discovery
      - 3.6.1 Saved Records and Reading Status (FR-6.1)
      - 3.6.2 Folders (FR-6.2)
      - 3.6.3 Private Notes and Highlights (FR-6.3)
      - 3.6.4 Calls & Conferences (FR-6.4)
      - 3.6.5 Personal Discovery (FR-6.5)
    - Module 7: Audit and Administration
      - 3.7.1 Audit Log (FR-7.1)
      - 3.7.2 System Admin and RDCO Consoles (FR-7.2)
      - 3.7.3 Settings and Help (FR-7.3)
      - 3.7.4 Appearance: Dark Mode (FR-7.4, proposed)
- Annex A: Conformance to IEEE Std 1016-2009

---

# 1. Introduction

## 1.1 Purpose

This SDD turns the requirements of SRS v3 into a concrete design: which service does what, which tables hold what, which modules enforce which rules, and how a request flows through them. It is written for the thesis panel, for new team members and for anyone who maintains IRIS. It explains why each part exists before saying how it works.

## 1.2 Scope

The design covers the MVP as built, in the seven modules of SRS v3:

* **Module 1:** Accounts and Access
* **Module 2:** Records and Submission
* **Module 3:** Review Workflow (the thesis contribution: clearance-aware resubmission)
* **Module 4:** Notifications
* **Module 5:** Indexing and AI (thesis-critical)
* **Module 6:** Reader Library and Discovery
* **Module 7:** Audit and Administration

Work planned beyond the MVP (SRS v3 §3.4) has no design here. Everything designed here exists at `f48edb0c`. The text of 6 December proposed designs for FR-2.9 and FR-7.4; FR-7.4 was built differently from that proposal, and FR-2.9 now names what was built instead (SRS v3 Section 2.6).

## 1.3 Definitions and Acronyms

* **API-first Django:** Django serves only a REST API under `/api/v1/`. Every screen is the React single-page application (SPA); no Django template renders a page for users.
* **ORM:** Object-Relational Mapping. Django models are Python classes that read and write PostgreSQL tables.
* **Service module:** a plain Python module that holds a business rule (for example `apps/reviews/new_version.py`). Views stay thin and call it, so the rule lives in one place and is tested there.
* **Version:** one submitted state of a Record, with its own manuscript, documents and review text.
* **Clearance:** one specialist office's recorded outcome for a Record, stored per office (`RecordClearance`).
* **Assignment / Seat:** an Assignment means a party holds the Record; a Seat means a named person is reviewing it for that party.
* **Disclosure gate:** the single check (`apps/ai/policy/disclosure.py`) that decides whether any of a paper's text may leave IRIS for an AI vendor: published, embargo released, IP mark released, and AI consent given.
* **AI runtime:** the FastAPI service `ai-gateway` and its worker `ai-runs-worker` (package `ai/`), which answer Ask IRIS and Paper Chat.
* **Reader grant:** a short-lived, signed authorization Django issues, saying which reader is asking and what they may read. The AI runtime verifies it inside PostgreSQL.
* **Chunk / Passage:** a retrievable piece of a manuscript, about 700 tokens. A chunk set belongs to one manuscript revision and is swapped in atomically.
* **Embedding space:** a named model, dimension and metric under which vectors are stored, so a model change can be built beside the live one and promoted in one step.
* **Admission:** reserving a paid AI call's worst-case cost against spending limits before it is sent (ADR-041, proposed, off by default).
* **Hint:** a short server-sent message naming what changed, which makes a page refetch (ADR-073).
* **Celery / Redis:** background task workers (Celery) and the message broker and cache they use (Redis).

## 1.4 References

* Institute of Electrical and Electronics Engineers. (2009). *IEEE Std 1016-2009: IEEE standard for information technology — Systems design — Software design descriptions*. Inactive-reserved since 2020 (Annex A).
* ISO/IEC/IEEE. (2022). *ISO/IEC/IEEE 42010:2022: Software, systems and enterprise — Architecture description*.
* Abac, A. S. B., Adolfo, L. J. R., Revalde, J. T. I., & Zozobrado, H. J. J. (2026). *Software requirements specification for I.R.I.S. – Intelligent Research & IP System* (Version 3.0). College of Computer Studies, Cebu Institute of Technology – University. (`docs/SRS-v3.md`)
* IRIS Architecture Decision Records, `docs/adr/`, at commit `f48edb0c`.
* Django Software Foundation. *Django 5.2 documentation*. https://docs.djangoproject.com/en/5.2/
* Encode. *Django REST Framework documentation*. https://www.django-rest-framework.org/
* The PostgreSQL Global Development Group. *PostgreSQL 16 documentation*. https://www.postgresql.org/docs/16/
* pgvector. https://github.com/pgvector/pgvector
* Voyage AI. *Documentation*. https://docs.voyageai.com/
* Unstructured. *Platform API documentation*. https://docs.unstructured.io/
* Caddy. *Automatic HTTPS*. https://caddyserver.com/docs/automatic-https
* FastAPI. https://fastapi.tiangolo.com/

---

# 2. Architectural Design

## 2.1 System Architecture Diagram

![Figure 1](diagrams/section-d/png/D-16-architecture-deployment.png)
*Figure 1: System Architecture Diagram (production deployment)*

**Why it is shaped this way.** IRIS must run cheaply on one machine (ADR-010), keep the workflow's rules in one place (Django), and keep the AI work, which is slow, costly and talks to outside vendors, from blocking or weakening the rest. The result is one Docker Compose stack on one AWS EC2 instance, with the AI runtime as a separate service that can read only what each reader may read.

1. **Browser → Caddy** (`caddy`): HTTPS on 443 with an automatic Let's Encrypt certificate for the DuckDNS name. Plain HTTP is redirected. Caddy is the only container that publishes ports (ADR-057).
2. **Caddy → nginx** (`frontend`): serves the built React SPA, proxies `/api/` to Django, and is the **same-origin edge** for the AI runtime. Requests to `/api/v1/ai/runtime/…` are first authorized by an `auth_request` to Django's `runtime/edge-grant/`, then forwarded to `ai-gateway` with a service secret.
3. **Django** (`backend`): Django 5 + DRF, served over **ASGI** by Gunicorn with Uvicorn workers (ADR-017), so that streams (live hints, run journals) don't tie up a worker. It owns accounts, the workflow, visibility, the disclosure gate, indexing and the audit log.
4. **AI runtime** (`ai-gateway`, `ai-runs-worker`): FastAPI accepts and reports runs. The worker claims queued runs from PostgreSQL and runs the bounded agent loop (ADR-049). It has no public port and no CORS. It connects as `iris_ai_runtime`, a least-privilege login that reads Django's tables only through row policies tied to the reader's grant.
5. **Data:** `db` (PostgreSQL 16 + pgvector: Django's tables plus the AI-owned `iris_ai` schema), `redis` (Celery broker, cache, live-hint channels, run wake-ups) and a `media_files` volume for uploads.
6. **Workers:** `celery-default` (chunking, notifications, email, reminders), `celery-extraction` (concurrency 2), `celery-embedding` (concurrency 4) and `celery-beat` (schedules, in Manila time).
7. **`clamav`:** scans every upload during the request (ADR-074).
8. **`migrate`** and **`ai-migrate`:** one-shot services. `migrate` runs `manage.py migrate` before the application services start (ADR-039); `ai-migrate` then runs `python -m ai.runs.migrate` for the `iris_ai` schema, and the AI services wait for it (IR-1320).

**Networks.** `private` is internal-only: the database and Redis live there and have no outside access. Containers that call a vendor (`backend`, `ai-gateway`, `ai-runs-worker`, the Celery workers, `clamav` for signature updates, `caddy`) also join `egress`. Outbound calls go to Unstructured, Voyage, OpenRouter and SMTP only.

**Hosting** (`deploy/aws/iris-demo.yaml`, proposed ADR-010 amendment): `m7i-flex.large` (8 GB) plus 4 GB swap, Ubuntu 24.04, an encrypted 64 GiB gp3 volume, an Elastic IP, a security group open on 80 and 443 only, and Session Manager instead of SSH keys. Guards (`iris-guards.yaml`): a budget alert, automatic recovery and a daily stop/start schedule. Updates go through `scripts/deploy.sh`.

**Built but not deployed.** `ai/ingestion` and `apps/publication` (IR-737/738) implement a durable outbox and an isolated ingestion worker that reads manuscripts under an ingestion grant. No production service runs that worker yet; production indexing uses the Celery path in Module 5.

### Cross-cutting design

**One visibility predicate.** `Record.objects.visible_to(user)` decides which records a person may read. Every record queryset uses it, and so do retrieval, citations, reminders and the AI runtime's row policies. A refusal is a **404 identical to a missing record** (IR-153), so existence is never confirmed. An unsubmitted draft is visible to its creator alone (IR-1227, VERIFIED).

**Roles in one place.** `core/enums.py` `RoleName` defines seven roles, and `core/permissions.py` the permission classes: `IsStaff` (the four offices), `IsAdmin` (RDCO), `IsAccountAdmin` (RDCO or System Admin), `IsSystemAdmin`, and `IsCommentModerator`. `is_staff` and `is_superuser` grant nothing in the API (ADR-009, IR-165).

**Acts lock and audit in one transaction.** Workflow acts lock the record (`select_for_update`). They refuse a stale page with 409, and write their `AuditEvent` inside the same transaction (`apps/audit/workflow.py`), so an act and its audit row commit or fail together. Notifications, live hints and queued tasks run in `transaction.on_commit`, so nobody is told about something that then rolls back.

**Configuration from the environment.** Every secret and limit is an environment variable (`backend/.env.example`, `ai/.env.example`). With `DEBUG` off, Django refuses to start without required secrets, a malware scanner, or the Unstructured key.

**Fail closed for paid AI.** Every outbound AI call passes the disclosure gate. When `AI_PROVIDER_ADMISSION=enforce`, each call also reserves its worst-case cost against campaign limits through a separate `admission` database alias, and an unset limit refuses all paid work (ADR-041, proposed, off by default).

**Frontend shell (NFR-U3).** The app shell keeps the sidebar state in `useUIStore` (`frontend/src/store/ui.store.ts`): full sidebar on desktop, icon rail on tablets, a drawer on phones. Since v2:

- **Sidebar groups** (IR-1337): My Reviews, and an Adviser's My Templates, sit in a group named for the user's role (Adviser, ITSO, IERC or KTTO; for RDCO the group comes first); a Student's sidebar is unchanged. The sidebar and the sign-in screens' footer say what IRIS stands for, "Intelligent Research and IP System" (IR-1360).
- **One page frame** (IR-1353): every page and role has the same margin and width, a 16 / 28 px gutter outside a centred 1440 px cap, defined once in `PageContainer`. Only Ask IRIS, the PDF reader and the review workspace fill the window. A page keeps its width whether or not it scrolls (`scrollbar-gutter: stable`, IR-1335).
- **Sign in and register** (IR-1352): tighter spacing between fields, and no *Help* link, so `EntryFrame` has none.
- **Pop-ups close with one X** (IR-1364, IR-1365): `Modal` and `DialogCloseX` share one inline drawing, `CloseIcon`, so the X shows even when the icon font's CDN fails; Data privacy and Terms have one close button, and the entry error pop-up opens with no outline on its X.
- **The account menu** keeps a long email on one line with "…", whole on hover, to screen readers and on Profile (IR-1307, PARTIAL).

IR-1360, IR-1364 and IR-1365 have no matrix row; the others are IMPLEMENTED unless marked.

![Figure 2](diagrams/srs-sdd-v2/v1-kept/SDD-v1-image21-mobile-sidebar-sequence.png)
*Figure 2: Mobile sidebar sequence (v1, kept)*

### Data model

The ERDs are **generated from the models and SQL migrations**, not drawn by hand (Section D set, IR-1021). They show every key and up to four other fields per table.

| Figure | Area | Main tables |
| --- | --- | --- |
| D-8 | Overview | domains and the links between them |
| D-9 | Accounts, roles and consent | `User`, `Role`, `RoleRequest`, `UserSession`, `DataNotice`, `NoticeAnswer`, `AccountDeletionRequest`, `SystemSetting`, recovery tables |
| D-10 | Records, versions and publication | `Record`, `RecordOwner`, `RecordVersion`, `RecordVersionDocument`, `ReviewText`, `DownloadRequest`, `DeleteRequest`, `PublicComment`, `EmbargoReminder` |
| D-11 | Review workflow | `RecordAssignment`, `ReviewerSeat`, `RecordClearance`, `ResubmissionRequest`, `Review`, `RoutingEvent`, `ReviewComment`, `ReviewThreadEvent`, `Turnaround`, `Holiday`, `Extension` |
| D-12 | Documents and extraction | `UploadSlot`, `RecordUpload`, `RecordFile`, `DocumentRequest`, `DocumentRequestItem`, `PdfExtraction`, `ExtractionFigure`, `AdviserTemplate` |
| D-13 | AI in Django | `ChunkSet`, `DocumentChunk`, `ChunkEmbedding`, `EmbeddingSpace`, `RecordEmbedding`, `RecordOverview`, `ProviderCampaign`, `ProviderReservation`, earlier `Conversation`/`Turn` (read-only) |
| D-14 | AI runtime schema `iris_ai` | `ask_run`, `run_event`, `conversation`, `turn`, `citation`, `research_handle`, `run_checkpoint`, `conversation_handoff` |
| D-15 | Notifications, audit, library, opportunities | `Notification`, `AuditEvent`, `SavedRecord`, `LibraryFolder`, `ReadingNote`, `ReadingHighlight`, `Opportunity`, `SavedCall` |

`apps/storage` and its tables no longer exist. The `iris_ai` schema is migrated only by `python -m ai.runs.migrate` (SQL files `ai/runs/migrations/0001`–`0021`) and written only by `iris_ai_runtime`.

---

## 2.2 Technology Stack

Table 1: Technology Stack

| Layer / Domain | Technology | Version | Role within IRIS |
| :---- | :---- | :---- | :---- |
| Backend framework | Django + Django REST Framework | 5.2 / ≥ 3.18 | API, ORM, permissions, workflow services |
| ASGI server | Gunicorn + `uvicorn.workers.UvicornWorker` | ≥ 22 / ≥ 0.29 | Serves Django, including long-lived streams (ADR-017) |
| Authentication | djangorestframework-simplejwt, with the refresh token in an HttpOnly cookie | ≥ 5.3 | 30-minute access token; rotating, blacklisted refresh token (ADR-072) |
| Brute-force protection | django-axes; DRF throttles | ≥ 6.4 | Lockout per account and address; 429 per user, address and sign-in |
| Database | PostgreSQL + pgvector | 16 / ≥ 0.3 | Relational data, weighted FTS (GIN), vectors (HNSW cosine), the `iris_ai` schema |
| Task queue and cache | Celery + Redis | ≥ 5.3 / 7 | Background work on three queues; schedules; live-hint channels |
| AI runtime | FastAPI (`ai/`) | n/a | Ask IRIS and Paper Chat runs, research tools, agent executor (ADR-049) |
| Extraction | Unstructured Platform API (`hi_res`) | API | The only extractor, no fallback (ADR-067) |
| Embedding and rerank | Voyage `voyage-context-4` (1024-d) + Voyage rerank | API | Contextualized chunk vectors; reordering retrieved passages (ADR-015) |
| Language model | OpenAI-compatible endpoint through OpenRouter | API | Answers and AI Overviews; the model is configuration (ADR-036) |
| Malware scanning | ClamAV (`clamav/clamav:stable`) | stable | Scan during upload; fail closed (ADR-074) |
| PDF handling | pypdf, reportlab, pdfplumber, pdf.js | 6 / 5 / n/a / 6 | Validation, watermarking, local review text, in-browser reader |
| Spreadsheets | pyexcel (+ xls/xlsx plugins), openpyxl | 0.7 / ≥ 3.1 | Excel import and the styled template |
| Frontend | React + TypeScript + Vite + Tailwind CSS + Zustand | 18 / 5 / 8 / 3 / 4 | The SPA |
| Forms | react-hook-form + zod | 7 / 4 | Form state and validation (ADR-060, proposed) |
| TLS and web server | Caddy; nginx | 2.11 | TLS termination and HSTS; SPA serving, API proxy, AI edge |
| Deployment | Docker Compose on AWS EC2, CloudFormation | n/a | One stack per instance (ADR-005, ADR-010 amendment proposed) |
| CI | GitHub Actions | n/a | Backend suite on PostgreSQL, frontend suite, lint, Compose checks |
| Testing | pytest; Vitest + axe-core; Playwright | n/a | Backend, frontend with accessibility checks, end-to-end smoke |
| Load testing | Apache JMeter | 5.6.3 | Run on 11 December 2026: 100 users on read-only requests, and concurrent writes (NFR-P1, NFR-P2, NFR-R3; IR-95) |

Removed from v1's table: LUKS, Qdrant Cloud, LangChain, Cohere Rerank, OpenDataLoader and PyMuPDF, `text-embedding-3-small` and GPT-4.1-mini as fixed choices.

# 3. Detailed Design

Each feature follows v1's six parts: user interface design, frontend components, backend components, class diagram, sequence diagram(s) and schema. v2 adds a seventh, **Tests**, which traces the feature to the tests that check it: the files its rows in `docs/testing/TRACEABILITY.md` name, each confirmed to exist at `f48edb0c`, and the Playwright tests that drive it. How they run, and the latest results at the time of writing:

- **Backend (pytest) and frontend (Vitest, with axe-core accessibility checks)** run in CI on every pull request and on `main`. On `main` at `f48edb0c` every job passed ([run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238)): 8,107 backend tests passed across the four shards, 6 skipped, none failed; 4,069 frontend tests passed, 3 skipped; 136 AI gateway tests passed.
- **Smoke tests** (`e2e/smoke/`, Playwright, IR-904) run on every pull request. On #1106 (IR-1413), 626 passed ([run 48603116449](https://github.com/moisturicer/IRIS/actions/runs/48603116449)); its tree differs from `f48edb0c` only in documentation (#1107, README and ADRs), whose own run skipped the tests as docs-only.
- **Core journeys** (`e2e/specs/`, Playwright, IR-631) drive a production-settings stack end to end and are run by hand and on a schedule ([plan](testing/CORE_JOURNEYS.md)). **Run on `f48edb0c` on 11 December 2026** ([run 48626313287](https://github.com/moisturicer/IRIS/actions/runs/48626313287)): 54 passed, 1 failed, 1 skipped (the Django admin CSP check) and 6 did not run. The failure was a real defect: the sign-up Continue button ignored a press made before the registration policy had loaded (IR-1417). It was fixed after the pin (#1109, one line of `SignupPage.tsx`), and the journeys for sign-up, lockout, recovery and role approval passed on the fix ([run 48633391709](https://github.com/moisturicer/IRIS/actions/runs/48633391709): 11 passed, 1 skipped, the opt-in inactivity journey). The full set was not run again after the fix. The earlier run on `78c45730` (2026-12-09, [run 48368653603](https://github.com/moisturicer/IRIS/actions/runs/48368653603)) predates the ADR-078 review flow, so it is not evidence for FR-3.1 to FR-3.3. The STD records each case's result.

A test listed here shows where a requirement is checked. It is not a claim that the requirement is VERIFIED: that is the status the matrix records. Paths are relative to the repository root. Screens are from a production build of this repository on a local machine with `seed_demo` data (local build, not the live site).

### Module 1: Accounts and Access

#### 3.1.1 Sign-up, Consent and Email Verification (FR-1.1)

A person needs an account tied to an institutional email, with the data notice and the AI question answered before anything else, so consent is on record from the first moment (ADR-045, ADR-054).

1. User Interface Design

![Figure 3](diagrams/srs-sdd-v3/screens/S-1.1-sign-up.png)
*Figure 3: Sign-up page (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **SignupPage** frontend/src/features/auth/SignupPage.tsx | Three-step registration (identity, affiliation, security and agreement); loads the current notice, the reference lists and the registration policy, names the accepted email domains on Identity and keeps the registrant there when the address does not match (IR-1406). | React page component |
| **Modal** frontend/src/components/ui/Modal.tsx | Its body is a named, keyboard-focusable region, so a long notice scrolls with Page Down or End (IR-1406). | React component |
| **VerifyEmailPage / ResendVerificationPage** frontend/src/features/auth/ | Confirms the emailed token; asks for a new link without saying whether an address exists. | React page component |
| **authApi, noticeApi, referenceLists** frontend/src/api/ | Typed calls for register, notice and colleges/departments/courses. | API client module |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RegisterView** backend/apps/accounts/views.py | Creates the user, profile, NoticeAnswer and AI consent in one transaction. | DRF APIView (AllowAny) |
| **RegisterSerializer** backend/apps/accounts/serializers.py | Institutional domain, password policy, role-specific fields. | DRF serializer |
| **DataNotice, NoticeAnswer** backend/apps/accounts/models.py | The versioned notice and each answer with its version and time. | Django model |
| **recovery.service, recovery.delivery** backend/apps/accounts/recovery/ | Verification tokens, durable delivery intents, rate limits, audit. | Service module |
| **expire_unverified_registrations** backend/apps/accounts/tasks.py | Daily: removes unverified registrations nothing links to. | Celery task |

**API:** `POST /api/v1/auth/register/` · `GET /api/v1/auth/registration-policy/` (IR-1406) · `GET /api/v1/auth/notice/` · `POST /api/v1/auth/notice/answer/` · `POST /api/v1/auth/verification/resend/` · `POST /api/v1/auth/verification/confirm/`

4. Class Diagram

![Figure 4](diagrams/srs-sdd-v3/png/C-1.1-sign-up.png)
*Figure 4: Classes: sign-up, notice and recovery*

5. Sequence Diagrams

![Figure 5](diagrams/srs-sdd-v3/png/Q-1.1-sign-up.png)
*Figure 5: Sequence Diagram for register and verify*

6. Schema

![Figure 6](diagrams/srs-sdd-v3/png/E-1.1-accounts.png)
*Figure 6: Database Schema for accounts, notice and recovery*

7. Tests

Requirement status **VERIFIED**, from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M6-06](testing/traceability/FR-M6-06.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/tests.py` | Backend (pytest) | [FR-M6-06](testing/traceability/FR-M6-06.md) |
| `frontend/src/features/auth/SignupPage.test.tsx` | Frontend (Vitest) | [FR-M6-06](testing/traceability/FR-M6-06.md) |
| `e2e/specs/00-account-lifecycle.spec.ts`: "register through the three-step form"; "an unverified account is told so, and the emailed link verifies it" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.1.2 Sign In, Stay Signed In, Sign Out (FR-1.2)

A person should not sign in again in every tab, yet no page script may read a long-lived credential, and an unattended session must end (ADR-072, NFR-S2).

1. User Interface Design

![Figure 7](diagrams/srs-sdd-v3/screens/S-1.2a-sign-in.png)
*Figure 7: Sign-in page (local build)*

![Figure 8](diagrams/srs-sdd-v3/screens/S-1.2b-session-ended.png)
*Figure 8: Session ended after 30 idle minutes (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **LoginPage** frontend/src/features/auth/LoginPage.tsx | Email, password, Keep me signed in; shows the server's lockout countdown. | React page component |
| **apiClient, sessionRefresh** frontend/src/api/client.ts, sessionRefresh.ts | Adds the Bearer token; refreshes once across tabs on 401 or load, then retries. | API client module |
| **authSession, authStorage** frontend/src/lib/ | Session-ended messages by code; clears any legacy stored token. | Utility module |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **LoginView, RefreshView, LogoutView** backend/apps/accounts/views.py | Issue, rotate and revoke tokens; audit sign-in and sign-out. | DRF APIView |
| **refresh_cookie** backend/apps/accounts/refresh_cookie.py | Sets and reads iris_refresh (HttpOnly, Secure, SameSite=Strict); checks Origin and X-IRIS-Auth. | Service module |
| **sessions** backend/apps/accounts/sessions.py | UserSession lifecycle: start, touch, idle and remembered expiry, end reasons. | Service module |
| **UserSession** backend/apps/accounts/models.py | One row per signed-in session. | Django model |

**API:** `POST /api/v1/auth/login/` · `POST /api/v1/auth/token/refresh/` · `POST /api/v1/auth/logout/` · `POST /api/v1/auth/password/change/`

4. Class Diagram

![Figure 9](diagrams/srs-sdd-v3/png/C-1.2-sessions.png)
*Figure 9: Classes: sessions and the refresh cookie*

5. Sequence Diagrams

![Figure 10](diagrams/srs-sdd-v3/png/Q-1.2-sign-in.png)
*Figure 10: Sequence Diagram for sign in, refresh and sign out*

![Figure 11](diagrams/srs-sdd-v3/png/V-05-sign-in-and-refresh.png)
*Figure 11: Sequence Diagram for Sign in, stay signed in, and the inactivity limit*

6. Schema

See Figure 6 (Database Schema for accounts, notice and recovery).

7. Tests

Requirement status **VERIFIED** (FR-M6-01; IR-1222), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M6-01](testing/traceability/FR-M6-01.md), [IR-1222](testing/traceability/IR-1222.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/test_refresh_cookie.py` | Backend (pytest) | [IR-1222](testing/traceability/IR-1222.md) |
| `frontend/src/api/auth.test.ts` | Frontend (Vitest) | [IR-1222](testing/traceability/IR-1222.md) |
| `frontend/src/api/client.test.ts` | Frontend (Vitest) | [IR-1222](testing/traceability/IR-1222.md) |
| `frontend/src/components/auth/ProtectedRoute.test.tsx` | Frontend (Vitest) | [FR-M6-01](testing/traceability/FR-M6-01.md) |
| `frontend/src/features/auth/LoginPage.test.tsx` | Frontend (Vitest) | [FR-M6-01](testing/traceability/FR-M6-01.md) |
| `frontend/src/lib/authStorage.test.ts` | Frontend (Vitest) | [IR-1222](testing/traceability/IR-1222.md) |
| `frontend/src/lib/redirectTarget.test.ts` | Frontend (Vitest) | [FR-M6-01](testing/traceability/FR-M6-01.md) |
| `frontend/src/lib/tokenRefresh.test.ts` | Frontend (Vitest) | [IR-1222](testing/traceability/IR-1222.md) |
| `frontend/src/store/hydrateAuth.test.ts` | Frontend (Vitest) | [IR-1222](testing/traceability/IR-1222.md) |
| `e2e/smoke/auth.spec.ts`: "rejected credentials keep the visitor on sign-in with an explanation"; "valid credentials land on Discover"; "a load restores the session from the server" | Smoke (Playwright) | IR-904, run on every pull request |
| `e2e/specs/00-account-lifecycle.spec.ts`: "inactivity ends the session and the next request needs reauthentication" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.1.3 Account Protection (FR-1.3)

Password guessing must be slow and visible, without hard-coding limits (NFR-S6).

1. User Interface Design

![Figure 12](diagrams/srs-sdd-v3/screens/S-1.2c-sign-in-error.png)
*Figure 12: Failed sign-in: the attempts left, in a dialog that closes with an X (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **LoginPage** frontend/src/features/auth/LoginPage.tsx | Shows the attempts left and the countdown from a 429. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **AnonBurstThrottle, UserBurstThrottle** backend/core/throttling.py | Burst scopes on top of DRF's daily anon/user rates. | DRF throttle class |
| **django-axes** AUTHENTICATION_BACKENDS | Counts failures by username and address; locks for the cool-off (off by default, IR-865). | Third-party backend |
| **lockout_response** backend/apps/accounts/lockout.py | JSON 429 naming the lock and the next allowed time. | Service module |

**API:** `POST /api/v1/auth/login/ (throttled: auth_login, auth_login_burst)`

4. Class Diagram

![Figure 13](diagrams/srs-sdd-v3/png/C-1.3-protection.png)
*Figure 13: Classes: lockout and throttles*

5. Sequence Diagrams

![Figure 14](diagrams/srs-sdd-v3/png/Q-1.3-protection.png)
*Figure 14: Sequence Diagram for lockout and throttling*

![Figure 15](diagrams/srs-sdd-v2/v1-kept/SDD-v1-image19-throttle-sequence.png)
*Figure 15: Sequence Diagram for throttle middleware (v1, kept)*

6. Schema

![Figure 16](diagrams/srs-sdd-v2/v1-kept/SDD-v1-image12-axes-accessattempt-schema.png)
*Figure 16: Database Schema for django-axes AccessAttempt (v1, kept)*

7. Tests

Requirement status **VERIFIED** (NFR-S6), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([NFR-S6](testing/traceability/NFR-S6.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/test_auth_throttles.py` | Backend (pytest) | [NFR-S6](testing/traceability/NFR-S6.md) |
| `backend/apps/accounts/test_lockout.py` | Backend (pytest) | [NFR-S6](testing/traceability/NFR-S6.md) |
| `frontend/src/features/auth/LoginPage.test.tsx` | Frontend (Vitest) | [NFR-S6](testing/traceability/NFR-S6.md) |
| `e2e/specs/00-account-lifecycle.spec.ts`: "three wrong passwords lock the account, and the screen says what the server said" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.1.4 Account Recovery (FR-1.4)

A person who forgot a password must get back in without IRIS ever revealing whether an account exists (ADR-045).

1. User Interface Design

![Figure 17](diagrams/srs-sdd-v3/screens/S-1.4-forgot-password.png)
*Figure 17: Forgot password page (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ForgotPasswordPage, ResetPasswordPage** frontend/src/features/auth/ | Request a link; set a new password from it. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **recovery.service** backend/apps/accounts/recovery/service.py | admit_request, confirm_reset; bumps credential_version so every session ends. | Service module |
| **dispatch_recovery_intents** backend/apps/accounts/recovery/tasks.py | Delivers and retries recovery email (celery-beat). | Celery task |
| **RecoveryToken, RecoveryIntent** backend/apps/accounts/models.py | Single-use digests and durable delivery intents. | Django model |

**API:** `POST /api/v1/auth/password/reset/request/` · `POST /api/v1/auth/password/reset/confirm/`

4. Class Diagram

See Figure 4 (Classes: sign-up, notice and recovery).

5. Sequence Diagrams

![Figure 18](diagrams/srs-sdd-v3/png/Q-1.4-recovery.png)
*Figure 18: Sequence Diagram for reset a forgotten password*

6. Schema

See Figure 6 (Database Schema for accounts, notice and recovery).

7. Tests

Requirement status **VERIFIED** (IR-641), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-641](testing/traceability/IR-641.md), [IR-642](testing/traceability/IR-642.md), [IR-643](testing/traceability/IR-643.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/test_activation_retired.py` | Backend (pytest) | [IR-643](testing/traceability/IR-643.md) |
| `backend/apps/accounts/test_credential_invalidation.py` | Backend (pytest) | [IR-642](testing/traceability/IR-642.md) |
| `backend/apps/accounts/test_email_verification.py` | Backend (pytest) | [IR-642](testing/traceability/IR-642.md) |
| `backend/apps/accounts/test_password_recovery.py` | Backend (pytest) | [IR-642](testing/traceability/IR-642.md) |
| `backend/apps/accounts/test_recovery_delivery.py` | Backend (pytest) | [IR-642](testing/traceability/IR-642.md) |
| `backend/apps/accounts/test_role_request_notification.py` | Backend (pytest) | [IR-643](testing/traceability/IR-643.md) |
| `backend/apps/tests/test_notice_block_every_route.py` | Backend (pytest) | [IR-643](testing/traceability/IR-643.md) |
| `backend/apps/tests/test_settings_validation.py` | Backend (pytest) | [IR-642](testing/traceability/IR-642.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-643](testing/traceability/IR-643.md) |
| `frontend/src/features/audit/AuditLogPage.test.tsx` | Frontend (Vitest) | [IR-642](testing/traceability/IR-642.md) |
| `frontend/src/features/auth/ForgotPasswordPage.test.tsx` | Frontend (Vitest) | [IR-643](testing/traceability/IR-643.md) |
| `frontend/src/features/auth/ResendVerificationPage.test.tsx` | Frontend (Vitest) | [IR-643](testing/traceability/IR-643.md) |
| `frontend/src/features/auth/VerifyEmailPage.test.tsx` | Frontend (Vitest) | [IR-643](testing/traceability/IR-643.md) |
| `e2e/specs/00-account-lifecycle.spec.ts`: "recovery by emailed link sets a new password and ends old sessions" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.1.5 Roles, Role Requests and Office Coordinators (FR-1.5)

Who may give which role is a rule, not a screen: RDCO gives Student and Adviser, the System Admin gives office roles and the coordinator flag (ADR-051 decision 4).

1. User Interface Design

![Figure 19](diagrams/srs-sdd-v3/screens/S-1.5-role-requests.png)
*Figure 19: Role requests (RDCO) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RoleRequestsPage** frontend/src/features/accounts/RoleRequestsPage.tsx | RDCO's queue of role requests. | React page component |
| **UserListPage** frontend/src/features/accounts/UserListPage.tsx | Users page with role and coordinator actions. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **permissions** backend/core/permissions.py | IsStaff, IsAdmin, IsAccountAdmin, IsSystemAdmin; role_change_refusal. | DRF permission class |
| **ChangeUserRoleView, OfficeCoordinatorView, RoleRequestDetailView** backend/apps/accounts/views.py | Role change, coordinator flag, request decisions; each audited. | DRF APIView |
| **Role, RoleRequest** backend/apps/accounts/models.py | Seven RoleName values; pending requests. | Django model |

**API:** `GET|PATCH /api/v1/users/role-requests/…` · `PATCH /api/v1/users/<id>/role/` · `POST /api/v1/users/<id>/coordinator/`

4. Class Diagram

![Figure 20](diagrams/srs-sdd-v3/png/C-1.5-roles.png)
*Figure 20: Classes: roles, requests and account administration*

5. Sequence Diagrams

![Figure 21](diagrams/srs-sdd-v3/png/Q-1.5-roles.png)
*Figure 21: Sequence Diagram for a role request*

6. Schema

![Figure 22](diagrams/srs-sdd-v3/png/E-1.5-roles.png)
*Figure 22: Database Schema for roles, requests, deletion and settings*

7. Tests

Requirement status **VERIFIED** (FR-M6-03 role-based access; IR-478), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M6-03](testing/traceability/FR-M6-03.md), [IR-478](testing/traceability/IR-478.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_seed_demo.py` | Backend (pytest) | [IR-478](testing/traceability/IR-478.md) |
| `frontend/src/features/accounts/UserListPage.test.tsx` | Frontend (Vitest) | [IR-478](testing/traceability/IR-478.md) |
| `frontend/src/lib/access.test.ts` | Frontend (Vitest) | [IR-478](testing/traceability/IR-478.md) |
| `e2e/specs/00-account-lifecycle.spec.ts`: "signed in before approval, the account waits; after RDCO approves, it has the Student role" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/04-coordination.spec.ts`: "the System Admin grants and removes a coordinator, and the grant is what permits assigning" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.1.6 Account Administration (FR-1.6)

RDCO keeps accounts and sessions safe; every act is audited (ADR-051).

1. User Interface Design

![Figure 23](diagrams/srs-sdd-v3/screens/S-1.6-users.png)
*Figure 23: Users page (RDCO) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **UserListPage** frontend/src/features/accounts/UserListPage.tsx | Search, lock and unlock users. | React page component |
| **SessionsPage** frontend/src/features/admin/SessionsPage.tsx | Active sessions and revoke. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **LockUserView, UnlockUserView, LockedUsersView** backend/apps/accounts/views.py | Lock (refused for a System Admin), unlock; end sessions. | DRF APIView (IsAdmin) |
| **ActiveSessionsView, RevokeSessionView** backend/apps/accounts/views.py | List and revoke sessions. | DRF APIView (IsAdmin) |

**API:** `POST /api/v1/users/<id>/lock/` · `POST /api/v1/users/<id>/unlock/` · `GET /api/v1/users/sessions/` · `DELETE /api/v1/users/sessions/<jti>/`

4. Class Diagram

See Figure 20 (Classes: roles, requests and account administration).

5. Sequence Diagrams

![Figure 24](diagrams/srs-sdd-v3/png/Q-1.6-account-admin.png)
*Figure 24: Sequence Diagram for lock an account and revoke a session*

6. Schema

See Figure 22 (Database Schema for roles, requests, deletion and settings).

7. Tests

Requirement status **VERIFIED** (FR-M6-05), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M6-05](testing/traceability/FR-M6-05.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/test_session_revoke.py` | Backend (pytest) | [FR-M6-05](testing/traceability/FR-M6-05.md) |

#### 3.1.7 Personal Data Rights (FR-1.7)

RA 10173 gives each person access to their data and its erasure (ADR-051).

1. User Interface Design

![Figure 25](diagrams/srs-sdd-v3/screens/S-1.7-settings-privacy.png)
*Figure 25: Settings: data privacy and consent (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **YourDataPanels, AiAnswerPanel** frontend/src/features/settings/ | Export, deletion request, AI answer. | React component |
| **AccountDeletionRequestsPage, RetentionPage** frontend/src/features/admin/ | System Admin's deletion queue and retention settings. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **personal_data.export** backend/apps/accounts/personal_data/export.py | Builds the person's export. | Service module |
| **deletion.service, deletion.blockers** backend/apps/accounts/deletion/ | Request, confirm, reject; what blocks a deletion. | Service module |
| **erase_expired_personal_data** backend/apps/audit/tasks.py | Daily erasure by retention period; blank erases nothing. | Celery task |

**API:** `GET /api/v1/users/me/data/` · `POST|DELETE /api/v1/users/me/deletion-request/` · `GET /api/v1/users/deletion-requests/` · `POST /api/v1/users/deletion-requests/<id>/confirm/ · /reject/` · `GET|PATCH /api/v1/settings/<key>/`

4. Class Diagram

![Figure 26](diagrams/srs-sdd-v3/png/C-1.7-data-rights.png)
*Figure 26: Classes: personal data rights*

5. Sequence Diagrams

![Figure 27](diagrams/srs-sdd-v3/png/Q-1.7-data-rights.png)
*Figure 27: Sequence Diagram for export data and delete an account*

6. Schema

See Figure 22 (Database Schema for roles, requests, deletion and settings).

7. Tests

Requirement status **PARTIAL** (IR-794, IR-795), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-794](testing/traceability/IR-794.md), [IR-795](testing/traceability/IR-795.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/audit/tests/test_retention.py` | Backend (pytest) | [IR-794](testing/traceability/IR-794.md) |
| `backend/apps/audit/tests/test_retention_preview.py` | Backend (pytest) | [IR-795](testing/traceability/IR-795.md) |
| `frontend/src/components/layout/Sidebar.test.tsx` | Frontend (Vitest) | [IR-795](testing/traceability/IR-795.md) |
| `frontend/src/features/admin/RetentionPage.test.tsx` | Frontend (Vitest) | [IR-795](testing/traceability/IR-795.md) |
| `frontend/src/lib/access.test.ts` | Frontend (Vitest) | [IR-795](testing/traceability/IR-795.md) |

### Module 2: Records and Submission

#### 3.2.1 Publish a Record (FR-2.1)

A record must enter review with a named Adviser who is not an owner, starting embargoed, with one Version (ADR-032, IR-882).

1. User Interface Design

![Figure 28](diagrams/srs-sdd-v3/screens/S-2.1-publish.png)
*Figure 28: Publish dialog (local build)*

![Figure 29](diagrams/srs-sdd-v3/screens/S-2.1b-publish-leave.png)
*Figure 29: Publish asks before closing: "Discard what you've entered?" (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **PublishDialog** frontend/src/features/publish/PublishDialog.tsx | Multi-step form: ManuscriptStep, DocumentsStep, ReviewStep; autosaves the draft. Asks and summarizes the fields in the chosen record type's words (IR-1405); Details holds *Also published in* for every type but a Proposal (IR-1412). | React dialog component |
| **recordsApi, documentsApi, peopleApi** frontend/src/api/ | Record, upload and people-search calls. | API client module |
| **OwnerPicker** frontend/src/features/records/metadata/OwnerPicker.tsx | Co-owners by name over people search: active, verified Students with photo and department; the Adviser never offered; existing owners greyed; sends `owner_ids` (IR-1386). RDCO's *Add owner* uses it too. | React component |
| **DocumentsStep** frontend/src/features/publish/DocumentsStep.tsx | Each requirement with RDCO's description, cut to two lines with *More* (IR-1383). | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RecordViewSet** backend/apps/records/views.py | create, partial_update, submit, duplicate matches; queryset always visible_to(user). | DRF ViewSet action |
| **versions.write_version** backend/apps/records/versions.py | The one writer of Versions. | Service module |
| **duplicates** backend/apps/records/duplicates.py | Exact-manuscript matches among records the author may read. | Service module |
| **Record, RecordOwner, RecordVersion** backend/apps/records/models.py | The record, its owners and Versions. | Django model |

**API:** `POST /api/v1/records/` · `PATCH /api/v1/records/<id>/` · `POST /api/v1/records/<id>/submit/` · `GET /api/v1/records/<id>/duplicate-matches/` · `POST /api/v1/records/<id>/acknowledge-duplicates/`

4. Class Diagram

![Figure 30](diagrams/srs-sdd-v3/png/C-2.1-records.png)
*Figure 30: Classes: records and submission*

5. Sequence Diagrams

![Figure 31](diagrams/srs-sdd-v3/png/Q-2.1-publish.png)
*Figure 31: Sequence Diagram for create and submit a record*

6. Schema

![Figure 32](diagrams/srs-sdd-v3/png/E-2.1-records.png)
*Figure 32: Database Schema for records and Versions*

7. Tests

Requirement status **VERIFIED** (FR-M2-01), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M2-01](testing/traceability/FR-M2-01.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `frontend/src/features/publish/PublishDialog.test.tsx` | Frontend (Vitest) | [FR-M2-01](testing/traceability/FR-M2-01.md) |
| `frontend/src/features/publish/draft.test.ts` | Frontend (Vitest) | [FR-M2-01](testing/traceability/FR-M2-01.md) |
| `frontend/src/router/redirects.test.tsx` | Frontend (Vitest) | [FR-M2-01](testing/traceability/FR-M2-01.md) |
| `e2e/specs/01-thesis-project.spec.ts`: "draft, edit, upload and submit enter adviser-first review" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/02-adversarial-access.spec.ts`: "anonymous: a draft answers as if it did not exist"; "another student: the same draft is a 404 like a missing id, and never listed" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/06-integrity.spec.ts`: "a double submit makes one submission" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `frontend/src/features/records/metadata/OwnerPicker.test.tsx` | Frontend (Vitest) | [IR-1386](testing/traceability/IR-1386.md) |
| `frontend/src/features/publish/PublishDialog.test.tsx` | Frontend (Vitest) | [IR-1383](testing/traceability/IR-1383.md), [IR-1386](testing/traceability/IR-1386.md) |
| `frontend/src/features/records/paper-view/RdcoPaperControls.test.tsx` | Frontend (Vitest) | [IR-1386](testing/traceability/IR-1386.md) |
| `backend/apps/records/test_rdco_acts.py` | Backend (pytest) | [IR-1386](testing/traceability/IR-1386.md) |

#### 3.2.2 Required Documents and Templates (FR-2.2)

RDCO, not a deployment, decides what each record type asks for (ADR-063).

1. User Interface Design

![Figure 33](diagrams/srs-sdd-v3/screens/S-2.2a-setup.png)
*Figure 33: Setup: a record type's description, requirements and templates (RDCO) (local build)*

![Figure 34](diagrams/srs-sdd-v3/screens/S-2.2c-add-requirement.png)
*Figure 34: Setup: the "Add a requirement" popup (RDCO) (local build)*

![Figure 35](diagrams/srs-sdd-v3/screens/S-2.2b-guidelines.png)
*Figure 35: Guidelines, one record type at a time (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **SetupPage** frontend/src/features/setup/SetupPage.tsx | Requirements, templates and the data notice, per record type. | React page component |
| **GuidelinesPage** frontend/src/features/guidelines/GuidelinesPage.tsx | What every type needs, with templates. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **setup** backend/apps/documents/setup.py | Add, edit, reorder, remove requirements (each optionally an IP document of a kind, `ip_kind`, IR-1356); templates; record types and Areas (Sections 3.2.10 and 3.2.11). | Service module |
| **setup_views** backend/apps/documents/setup_views.py | RDCO-only endpoints. | DRF APIView |
| **UploadSlot, AdviserTemplate** backend/apps/documents/models.py | Requirements and Advisers' templates. | Django model |

**API:** `/api/v1/documents/setup/record-types/…` · `/api/v1/documents/setup/requirements/…` · `GET /api/v1/documents/guidelines/` · `/api/v1/documents/my-templates/…`

4. Class Diagram

![Figure 36](diagrams/srs-sdd-v3/png/C-2.2-requirements.png)
*Figure 36: Classes: requirements and templates*

5. Sequence Diagrams

![Figure 37](diagrams/srs-sdd-v3/png/Q-2.2-requirements.png)
*Figure 37: Sequence Diagram for set requirements and templates*

6. Schema

![Figure 38](diagrams/srs-sdd-v3/png/E-2.2-documents.png)
*Figure 38: Database Schema for requirements and uploads*

7. Tests

Requirement status **VERIFIED** (IR-971), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-971](testing/traceability/IR-971.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/documents/test_upload_slot_requirements.py` | Backend (pytest) | [IR-971](testing/traceability/IR-971.md) |
| `backend/apps/documents/tests/test_setup_requirements.py` | Backend (pytest) | [IR-971](testing/traceability/IR-971.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-971](testing/traceability/IR-971.md) |
| `frontend/src/features/setup/SetupPage.test.tsx` | Frontend (Vitest) | [IR-971](testing/traceability/IR-971.md) |
| `frontend/src/lib/access.test.ts` | Frontend (Vitest) | [IR-971](testing/traceability/IR-971.md) |
| `frontend/src/router/roleNavigation.test.tsx` | Frontend (Vitest) | [IR-971](testing/traceability/IR-971.md) |
| `frontend/src/features/setup/SetupPage.test.tsx` | Frontend (Vitest) | [IR-1356](testing/traceability/IR-1356.md), [IR-1380](testing/traceability/IR-1380.md), [IR-1397](testing/traceability/IR-1397.md) |
| `backend/apps/documents/tests/test_setup_requirements.py` | Backend (pytest) | [IR-1380](testing/traceability/IR-1380.md) |

#### 3.2.3 Upload Checks (FR-2.3)

Nothing unchecked may be stored: a real PDF, a size limit, and a malware scan during the upload (ADR-074).

1. User Interface Design

See Figure 28 (Publish dialog (local build)).

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ManuscriptStep, DocumentsStep** frontend/src/features/publish/ | Upload areas showing the 50 MB limit and refusal reasons. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **validators.pdf_upload_problem** backend/apps/documents/validators.py | PDF signature, page count, MAX_PDF_SIZE_BYTES. | Service module |
| **scanning** backend/apps/documents/scanning.py | ClamdScanner (zINSTREAM over TCP 3310); fails closed. | Service module |
| **RecordUpload, RecordFile** backend/apps/documents/models.py | Stored only after both checks pass. | Django model |

**API:** `POST /api/v1/documents/uploads/create/` · `POST /api/v1/documents/files/upload/`

4. Class Diagram

![Figure 39](diagrams/srs-sdd-v3/png/C-2.3-uploads.png)
*Figure 39: Classes: upload checks*

5. Sequence Diagrams

![Figure 40](diagrams/srs-sdd-v3/png/Q-2.3-upload.png)
*Figure 40: Sequence Diagram for check and store an upload*

6. Schema

See Figure 38 (Database Schema for requirements and uploads).

7. Tests

Requirement status **VERIFIED** (IR-665, IR-666), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-665](testing/traceability/IR-665.md), [IR-666](testing/traceability/IR-666.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/documents/tests/test_pdf_content.py` | Backend (pytest) | [IR-665](testing/traceability/IR-665.md) |
| `backend/apps/documents/tests/test_real_clamav.py` | Backend (pytest) | [IR-666](testing/traceability/IR-666.md) |
| `backend/apps/documents/tests/test_scanning.py` | Backend (pytest) | [IR-666](testing/traceability/IR-666.md) |
| `backend/apps/documents/tests/test_upload_scanning.py` | Backend (pytest) | [IR-666](testing/traceability/IR-666.md) |
| `backend/apps/tests/test_container_egress.py` | Backend (pytest) | [IR-666](testing/traceability/IR-666.md) |

#### 3.2.4 Versions (FR-2.4)

Each Version keeps its own manuscript, documents and review text, so reviewers can compare rounds (ADR-058).

1. User Interface Design

![Figure 41](diagrams/srs-sdd-v3/screens/S-2.4-paper-view.png)
*Figure 41: Paper View: a published paper's Overview; its AI Overview is unavailable because no AI vendor is reached locally (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **VersionPicker, NewVersionDialog** frontend/src/features/records/paper-view/ | Pick a Version; submit a new one. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **versions** backend/apps/records/versions.py | write_version, served_manuscript. | Service module |
| **review_text** backend/apps/records/review_text/ | Local pdfplumber read of each Version, no AI. | Service module |
| **version_comparison** backend/apps/reviews/version_comparison.py | Section-by-section comparison. | Service module |
| **RecordVersion, RecordVersionDocument, ReviewText** backend/apps/records/models.py | Versions and their text. | Django model |

**API:** `GET /api/v1/records/<id>/versions/<n>/manuscript/` · `GET /api/v1/records/<id>/versions/<n>/text/` · `GET /api/v1/records/<id>/versions/compare/` · `POST /api/v1/records/<id>/continue-as/`

4. Class Diagram

![Figure 42](diagrams/srs-sdd-v3/png/C-2.4-versions.png)
*Figure 42: Classes: Versions and review text*

5. Sequence Diagrams

![Figure 43](diagrams/srs-sdd-v3/png/Q-2.4-versions.png)
*Figure 43: Sequence Diagram for compare two Versions*

6. Schema

See Figure 32 (Database Schema for records and Versions).

7. Tests

Requirement status **VERIFIED** (IR-871), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-871](testing/traceability/IR-871.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_record_versions.py` | Backend (pytest) | [IR-871](testing/traceability/IR-871.md) |
| `backend/apps/records/test_review_text.py` | Backend (pytest) | [IR-871](testing/traceability/IR-871.md) |
| `backend/apps/records/test_review_text_isolation.py` | Backend (pytest) | [IR-871](testing/traceability/IR-871.md) |
| `backend/apps/records/test_review_text_reader.py` | Backend (pytest) | [IR-871](testing/traceability/IR-871.md) |
| `backend/apps/records/test_review_text_sandbox.py` | Backend (pytest) | [IR-871](testing/traceability/IR-871.md) |
| `backend/apps/reviews/test_new_version.py` | Backend (pytest) | [IR-871](testing/traceability/IR-871.md) |
| `backend/apps/reviews/test_version_documents.py` | Backend (pytest) | [IR-871](testing/traceability/IR-871.md) |
| `backend/apps/tests/test_enum_vocabulary.py` | Backend (pytest) | [IR-871](testing/traceability/IR-871.md) |
| `e2e/specs/03-proposal-continuation.spec.ts`: "the Continuation cannot be submitted without its own manuscript"; "lineage reads both ways, in the API and on the page" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/06-integrity.spec.ts`: "a double new Version makes one Version" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.2.5 Download Requests and Watermarked Copies (FR-2.5)

Reading stays open, saving a copy needs RDCO's approval, and every copy names who took it (ADR-048).

1. User Interface Design

![Figure 44](diagrams/srs-sdd-v3/screens/S-2.5a-download-request.png)
*Figure 44: Paper View, Paper tab: "Request download" for a reader who does not own the paper; the manuscript is a placeholder file (local build)*

![Figure 45](diagrams/srs-sdd-v3/screens/S-2.5b-download-requests.png)
*Figure 45: Download requests (RDCO) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **PaperDownloadControl, ReaderWatermark** frontend/src/features/records/paper-view/ | Request, cancel, download; the per-page mark in the reader. | React component |
| **DownloadRequestsView** frontend/src/features/library/DownloadRequestsView.tsx | The reader's requests in My Library. | React page component |
| **DownloadRequestsPage** frontend/src/features/admin/DownloadRequestsPage.tsx | RDCO's queue. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **DownloadRequestViewSet** backend/apps/records/views.py | create, approve, decline, revoke, cancel. | DRF ViewSet action |
| **download_service** backend/apps/records/download_service.py | Exemptions, grants, audit of each download. | Service module |
| **watermark** backend/apps/records/watermark.py | Per-download copy with reportlab and pypdf; never stored. | Service module |
| **DownloadRequest** backend/apps/records/models.py | Note, RDCO note, grant_expires_at. | Django model |

**API:** `POST /api/v1/records/download-requests/` · `POST …/<id>/approve/ · /decline/ · /revoke/ · /cancel/` · `GET /api/v1/records/<id>/download/`

4. Class Diagram

![Figure 46](diagrams/srs-sdd-v3/png/C-2.5-downloads.png)
*Figure 46: Classes: download requests and watermarks*

5. Sequence Diagrams

![Figure 47](diagrams/srs-sdd-v3/png/Q-2.5-download.png)
*Figure 47: Sequence Diagram for request and download a copy*

6. Schema

![Figure 48](diagrams/srs-sdd-v3/png/E-2.5-requests.png)
*Figure 48: Database Schema for download and delete requests*

7. Tests

Requirement status **VERIFIED** (FR-M2-02/03; IR-676), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M2-02](testing/traceability/FR-M2-02-03.md), [IR-676](testing/traceability/IR-676.md), [IR-674](testing/traceability/IR-674.md), [IR-675](testing/traceability/IR-675.md), [IR-677](testing/traceability/IR-677.md), [IR-688](testing/traceability/IR-688.md), [IR-743](testing/traceability/IR-743.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_download_grant.py` | Backend (pytest) | [IR-675](testing/traceability/IR-675.md) |
| `backend/apps/records/test_download_request_decisions.py` | Backend (pytest) | [IR-674](testing/traceability/IR-674.md) |
| `backend/apps/records/test_download_request_notes.py` | Backend (pytest) | [IR-688](testing/traceability/IR-688.md) |
| `backend/apps/records/test_download_state.py` | Backend (pytest) | [IR-677](testing/traceability/IR-677.md) |
| `backend/apps/records/test_download_watermark.py` | Backend (pytest) | [IR-676](testing/traceability/IR-676.md) |
| `backend/apps/records/test_my_download_requests.py` | Backend (pytest) | [IR-743](testing/traceability/IR-743.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-675](testing/traceability/IR-675.md) |
| `frontend/src/features/admin/DownloadRequestsPage.test.tsx` | Frontend (Vitest) | [IR-688](testing/traceability/IR-688.md) |
| `frontend/src/features/library/MyLibraryPage.test.tsx` | Frontend (Vitest) | [IR-743](testing/traceability/IR-743.md) |
| `frontend/src/features/records/paper-view/PaperDownloadControl.test.tsx` | Frontend (Vitest) | [IR-677](testing/traceability/IR-677.md) |
| `frontend/src/features/records/paper-view/PaperPdfReader.test.tsx` | Frontend (Vitest) | [IR-677](testing/traceability/IR-677.md) |

#### 3.2.6 Delete Requests (FR-2.6)

An owner may ask for removal; RDCO decides, and a decline restores the record.

1. User Interface Design

![Figure 49](diagrams/srs-sdd-v3/screens/S-2.6-delete-requests.png)
*Figure 49: Delete requests (RDCO) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **DeleteRequestsPage** frontend/src/features/admin/DeleteRequestsPage.tsx | RDCO's queue. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **DeleteRequestViewSet** backend/apps/records/views.py | create, approve, decline, counts. | DRF ViewSet action |
| **DeleteRequest** backend/apps/records/models.py | Keeps previous_pipeline_status. | Django model |

**API:** `/api/v1/records/delete-requests/…`

4. Class Diagram

![Figure 50](diagrams/srs-sdd-v3/png/C-2.6-delete-import.png)
*Figure 50: Classes: delete requests and Excel import*

5. Sequence Diagrams

![Figure 51](diagrams/srs-sdd-v3/png/Q-2.6-delete.png)
*Figure 51: Sequence Diagram for a delete request*

6. Schema

See Figure 48 (Database Schema for download and delete requests).

7. Tests

Requirement status **VERIFIED** (FR-M2-02/03), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M2-02](testing/traceability/FR-M2-02-03.md), [IR-1076](testing/traceability/IR-1076.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_delete_request_queue.py` | Backend (pytest) | [IR-1076](testing/traceability/IR-1076.md) |
| `frontend/src/features/admin/DeleteRequestsPage.test.tsx` | Frontend (Vitest) | [IR-1076](testing/traceability/IR-1076.md) |
| `frontend/src/router/documentTitle.test.tsx` | Frontend (Vitest) | [IR-1076](testing/traceability/IR-1076.md) |
| `frontend/src/test/fontSize.test.ts` | Frontend (Vitest) | [IR-1076](testing/traceability/IR-1076.md) |

#### 3.2.7 Bulk Import from Excel (FR-2.7)

Records finished before IRIS come in by spreadsheet, row by row, all-or-nothing per row (IR-637).

1. User Interface Design

![Figure 52](diagrams/srs-sdd-v3/screens/S-2.7-import.png)
*Figure 52: Import records (RDCO) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ImportRecordsPage** frontend/src/features/records/ImportRecordsPage.tsx | Template download, upload, import log (shown to RDCO). | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RecordViewSet.download_template, import_excel** backend/apps/records/views.py | Styled template (openpyxl); import. RDCO only (`IsAdmin`) since IR-1390; any other role gets 403. | DRF ViewSet action |
| **services.parse_excel_import, check_import_row** backend/apps/records/services.py | Parse and validate rows. | Service module |

**API:** `GET /api/v1/records/download_template/` · `POST /api/v1/records/import_excel/`

4. Class Diagram

See Figure 50 (Classes: delete requests and Excel import).

5. Sequence Diagrams

![Figure 53](diagrams/srs-sdd-v3/png/Q-2.7-import.png)
*Figure 53: Sequence Diagram for import records from Excel*

![Figure 54](diagrams/srs-sdd-v2/v1-kept/SDD-v1-image36-excel-import-sequence.png)
*Figure 54: Sequence Diagram for bulk record import (v1, kept)*

![Figure 55](diagrams/srs-sdd-v2/v1-kept/SDD-v1-image94-template-and-import-sequence.png)
*Figure 55: Sequence Diagram for template download and import (v1, kept)*

6. Schema

See Figure 32 (Database Schema for records and Versions).

7. Tests

Requirement status **IMPLEMENTED** (FR-M2-04; IR-639 VERIFIED), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M2-04](testing/traceability/FR-M2-04.md), [IR-639](testing/traceability/IR-639.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_excel_import.py` | Backend (pytest) | [FR-M2-04](testing/traceability/FR-M2-04.md) |
| `frontend/src/features/records/ImportRecordsPage.test.tsx` | Frontend (Vitest) | [IR-639](testing/traceability/IR-639.md) |
| `frontend/src/router/documentTitle.test.tsx` | Frontend (Vitest) | [IR-639](testing/traceability/IR-639.md) |
| `backend/apps/records/test_excel_import.py` | Backend (pytest) | [IR-1390](testing/traceability/IR-1390.md), [IR-1380](testing/traceability/IR-1380.md) |

#### 3.2.8 Discover: Browse and Search (FR-2.8)

Readers find published research by keyword and filters, and a refusal looks like a missing record (IR-153).

1. User Interface Design

![Figure 56](diagrams/srs-sdd-v3/screens/S-2.8-discover.png)
*Figure 56: Discover (local build)*

![Figure 57](diagrams/srs-sdd-v3/screens/S-2.8b-discover-people.png)
*Figure 57: Discover: People, with College, Department and Role filters (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **DiscoverPage** frontend/src/features/discover/DiscoverPage.tsx | Search, filters, Sort. | React page component |
| **PaperViewPage, PaperReader, PaperPdfReader** frontend/src/features/records/paper-view/ | Paper View with pdf.js. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RecordViewSet.list, facets** backend/apps/records/views.py | visible_to ∩ published; counts. | DRF ViewSet action |
| **filters** backend/apps/records/filters.py | Year, type, classification, PSCED, IP type. | django-filter FilterSet (RecordFilter) |
| **signals.on_record_saved, services.update_search_vector** backend/apps/records/ | Weighted title (A) and abstract (B) index. | Service module |

**API:** `GET /api/v1/records/?search=…` · `GET /api/v1/records/facets/` · `GET /api/v1/records/<id>/` · `GET /api/v1/records/<id>/manuscript/`

4. Class Diagram

![Figure 58](diagrams/srs-sdd-v2/v1-kept/SDD-v1-image46-search-vector-class.png)
*Figure 58: Class Diagram for Search index class diagram (v1, kept)*

5. Sequence Diagrams

![Figure 59](diagrams/srs-sdd-v3/png/Q-2.8-discover.png)
*Figure 59: Sequence Diagram for search Discover*

![Figure 60](diagrams/srs-sdd-v2/v1-kept/SDD-v1-image47-search-vector-sequence.png)
*Figure 60: Sequence Diagram for search index update on save (v1, kept)*

6. Schema

See Figure 32 (Database Schema for records and Versions).

7. Tests

Requirement status **VERIFIED** (IR-902, IR-697, IR-1082, IR-1187), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-902](testing/traceability/IR-902.md), [IR-697](testing/traceability/IR-697.md), [IR-1082](testing/traceability/IR-1082.md), [IR-1187](testing/traceability/IR-1187.md), [IR-1188](testing/traceability/IR-1188.md), [IR-947](testing/traceability/IR-947.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/test_public_profile_search.py` | Backend (pytest) | [IR-697](testing/traceability/IR-697.md) |
| `backend/apps/library/tests.py` | Backend (pytest) | [IR-947](testing/traceability/IR-947.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-697](testing/traceability/IR-697.md) |
| `frontend/src/features/discover/DiscoverPage.test.tsx` | Frontend (Vitest) | [IR-1082](testing/traceability/IR-1082.md) |
| `frontend/src/features/discover/discoverQuery.test.ts` | Frontend (Vitest) | [IR-1187](testing/traceability/IR-1187.md) |
| `frontend/src/lib/urlPrivacy.test.ts` | Frontend (Vitest) | [IR-947](testing/traceability/IR-947.md) |
| `e2e/smoke/discover-toolbar.spec.ts`: "sit in one row that neither wraps nor scrolls, and the page does not scroll sideways" | Smoke (Playwright) | IR-904, run on every pull request |
| `e2e/smoke/discover.spec.ts`: "Discover lists the papers the catalogue returns and opens one"; "Discover says so when the catalogue is empty" | Smoke (Playwright) | IR-904, run on every pull request |
| `e2e/smoke/filter-widths.spec.ts`: "Discover People: College, Department and Role" | Smoke (Playwright) | IR-904, run on every pull request |
| `e2e/specs/07-discover.spec.ts` | End-to-end journey (Playwright) | [IR-1188](testing/traceability/IR-1188.md) |
| `e2e/specs/07-discover.spec.ts`: "search finds published papers by what they say, and never an unpublished one"; "filters narrow the results, the address holds them, and Clear filters undoes them"; "the manuscript opens at ?page=N and lands on that page" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.2.9 Templates on Document Requests (FR-2.9)

A reviewer gives the owners the form to fill in with the request itself, instead of only RDCO's Template ([ADR-022](adr/022-explicit-document-requests.md) Amendment 11, Proposed; IR-1381). The text of 6 December proposed a design for an Adviser's standing list here; it was not built ([ADR-063](adr/063-rdco-sets-requirements-and-templates.md) amendment of 2026-12-06: "Not built; superseded for FR-2.9 by IR-1381's request templates, Ashlee Sean, 2026-12-10").

1. User Interface Design

![Figure 61](diagrams/srs-sdd-v3/screens/S-2.9-request-template.png)
*Figure 61: Request documents with a Template attached (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RequestDocumentDialog** frontend/src/features/document-requests/RequestDocumentDialog.tsx | *Templates (optional)*: a file, or one of the Adviser's My Templates, per requested item. | React dialog component |
| **RequestedTemplate** frontend/src/features/document-requests/RequestedTemplate.tsx | The owners' download link beside the requested document, in the Action required panel and the Documents tab. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **DocumentRequestItem.template, template_name** backend/apps/documents/models.py | The item's own copy and its file name (migration `documents.0032`). Removing an unsent request deletes its copies. | Django model fields |
| **request_templates.template_for, readable_item** backend/apps/documents/request_templates.py | Checks the file with Setup's rules and the malware scan, or copies the Adviser's own My Template (another Adviser's is refused); finds an item only for someone who may read its request, and an unsent draft only for its asker. | Service module |
| **requests** backend/apps/documents/requests.py | Adds the item with its Template inside the same transaction, so a refused file adds no request. | Service module |
| **DocumentRequestItemTemplateView** backend/apps/documents/views.py | Always an attachment, never inline; 404 for anyone else. | DRF APIView |

**API:** `POST /api/v1/records/<id>/document-requests/` (multipart, a file or `my_template` per item) · `GET /api/v1/document-requests/items/<id>/template/`

4. Class Diagram

See Figure 36 (Classes: requirements and templates); the request item's Template is in Figure 62's participants.

5. Sequence Diagrams

![Figure 62](diagrams/srs-sdd-v3/png/Q-2.9-request-templates.png)
*Figure 62: Sequence Diagram for request a document with its Template*

6. Schema

See Figure 38 (Database Schema for requirements and uploads): `documents_documentrequestitem.template`, `template_name` (`documents.0032`).

7. Tests

Requirement status **VERIFIED** (IR-1381; no `FR-` row), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix row names ([IR-1381](testing/traceability/IR-1381.md)), each found in the repository at `f48edb0c`.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/documents/tests/test_request_templates.py` | Backend (pytest) | [IR-1381](testing/traceability/IR-1381.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-1381](testing/traceability/IR-1381.md) |
| `frontend/src/features/document-requests/RequestDocumentDialog.test.tsx` | Frontend (Vitest) | [IR-1381](testing/traceability/IR-1381.md) |
| `frontend/src/features/records/paper-view/NextSteps.test.tsx` | Frontend (Vitest) | [IR-1401](testing/traceability/IR-1401.md), which moved IR-1381's owner-side Template test here from the removed `ActionRequiredPanel.test.tsx` |


#### 3.2.10 Record Types (FR-2.10)

RDCO adds the kinds of paper IRIS did not have, and the review steps still find the defaults by name ([ADR-063](adr/063-rdco-sets-requirements-and-templates.md) amendment of 2026-12-08, Proposed; IR-1380).

1. User Interface Design

![Figure 63](diagrams/srs-sdd-v3/screens/S-2.10-record-types.png)
*Figure 63: Setup: adding a record type, and a type RDCO added (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **SetupPage** frontend/src/features/setup/SetupPage.tsx | *Add record type*; rename, retire and restore an added type; the defaults say they are fixed. | React page component |
| **PublishDialog, ContinueProposal** frontend/src/features/ | Offer every type that is not retired; a Proposal continues as any of them but a Proposal. | React components |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RecordType.retired_at** backend/apps/records/models.py | Retire instead of delete (migration `records.0047`). | Django model field |
| **setup.add_record_type, describe_record_type** backend/apps/documents/setup.py | Add, rename, retire and restore; names unique whatever the case; the three defaults refused; each change audited (`RECORD_TYPE_ADDED`, `_RENAMED`, `_RETIRED`, `_RESTORED`, `audit.0035`). | Service module |
| **lifecycle.follows_research_rules** backend/apps/records/lifecycle.py | An added type takes the Thesis / Research workflow everywhere the defaults were named (routing, decisions, unlisted, continuation). | Service module |
| **SetupRecordTypeListView, SetupRecordTypeView** backend/apps/documents/setup_views.py | RDCO only. | DRF APIView |

**API:** `GET|POST /api/v1/documents/setup/record-types/` · `PATCH /api/v1/documents/setup/record-types/<id>/` (`name`, `retired`) · `GET /api/v1/records/record-types/` (not retired)

4. Class Diagram

See Figure 36 (Classes: requirements and templates).

5. Sequence Diagrams

![Figure 64](diagrams/srs-sdd-v3/png/Q-2.10-record-types.png)
*Figure 64: Sequence Diagram for add and retire a record type*

6. Schema

See Figure 32 (Database Schema for records and Versions): `records_recordtype.retired_at` (`records.0047`).

7. Tests

Requirement status **VERIFIED** (IR-1380; no `FR-` row), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix row names ([IR-1380](testing/traceability/IR-1380.md)), each found in the repository at `f48edb0c`.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/documents/tests/test_setup_record_types.py` | Backend (pytest) | [IR-1380](testing/traceability/IR-1380.md) |
| `backend/apps/records/test_continuation.py` | Backend (pytest) | [IR-1380](testing/traceability/IR-1380.md) |
| `backend/apps/records/test_excel_import.py` | Backend (pytest) | [IR-1380](testing/traceability/IR-1380.md) |
| `frontend/src/features/setup/SetupPage.test.tsx` | Frontend (Vitest) | [IR-1380](testing/traceability/IR-1380.md) |
| `frontend/src/features/records/ContinueProposal.test.tsx` | Frontend (Vitest) | [IR-1380](testing/traceability/IR-1380.md) |


#### 3.2.11 Areas (FR-2.11)

One list of Areas, kept by RDCO, replaces the list seed data made ([ADR-050](adr/050-calls-for-papers-and-rdco-confirmation.md) amendment of 2026-12-08, Proposed; IR-1397). An Area is the existing `Classification` row, so a rename shows everywhere at once.

1. User Interface Design

![Figure 65](diagrams/srs-sdd-v3/screens/S-2.11-areas.png)
*Figure 65: Setup: Areas (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **AreasSection** frontend/src/features/setup/AreasSection.tsx | Add, rename, retire and restore, with how many papers and Calls carry each Area. | React component |
| **choosableAreas** frontend/src/lib/areas.ts | Every picker offers only Areas that are not retired, keeping one already on the item. | Function |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **Classification.retired_at** backend/apps/records/models.py | Retire, never delete (migration `records.0049`). | Django model field |
| **setup.add_area, change_area, area_payload** backend/apps/documents/setup.py | Names unique ignoring case and repeated spaces; each change audited (`AREA_ADDED`, `AREA_RENAMED` with both names, `AREA_RETIRED`, `AREA_RESTORED`, `audit.0036`). | Service module |
| **SetupAreaListView, SetupAreaView** backend/apps/documents/setup_views.py | Everyone signed in reads; RDCO changes. | DRF APIView |
| **Record, Call and interest serializers** backend/apps/records/serializers.py, backend/apps/opportunities/serializers.py | Refuse a retired Area newly chosen. | DRF serializer |

**API:** `GET|POST /api/v1/documents/setup/areas/` · `PATCH /api/v1/documents/setup/areas/<id>/` (`name`, `retired`)

4. Class Diagram

See Figure 30 (Classes: records).

5. Sequence Diagrams

![Figure 66](diagrams/srs-sdd-v3/png/Q-2.11-areas.png)
*Figure 66: Sequence Diagram for rename and retire an Area*

6. Schema

See Figure 32 (Database Schema for records and Versions): `records_classification.retired_at` (`records.0049`).

7. Tests

Requirement status **VERIFIED** (IR-1397; no `FR-` row), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix row names ([IR-1397](testing/traceability/IR-1397.md)), each found in the repository at `f48edb0c`.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/documents/tests/test_setup_areas.py` | Backend (pytest) | [IR-1397](testing/traceability/IR-1397.md) |
| `frontend/src/features/setup/AreasSection.test.tsx` | Frontend (Vitest) | [IR-1397](testing/traceability/IR-1397.md) |
| `frontend/src/lib/areas.test.ts` | Frontend (Vitest) | [IR-1397](testing/traceability/IR-1397.md) |
| `frontend/src/features/opportunities/MyCallsPage.test.tsx` | Frontend (Vitest) | [IR-1397](testing/traceability/IR-1397.md) |


#### 3.2.12 Also Published In (FR-2.12)

Readers can follow a paper to its other published versions, and nothing is public until RDCO checks it ([ADR-076](adr/076-also-published-in-checked-by-rdco.md), Proposed; IR-1387).

1. User Interface Design

![Figure 67](diagrams/srs-sdd-v3/screens/S-2.12a-also-published-in.png)
*Figure 67: Also published in, on a paper's Record details (local build)*

![Figure 68](diagrams/srs-sdd-v3/screens/S-2.12b-publication-entries.png)
*Figure 68: Publication entries, RDCO's queue (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **AlsoPublishedIn** frontend/src/features/records/paper-view/AlsoPublishedIn.tsx | The card in Record details: entries, add, change, remove; waiting and declined states for owners; DOI linked through `https://doi.org/`. Since IR-1412 also a Publish variant (entries go with the submission) and an Overview variant under the abstract, read-only. | React component |
| **PublicationEntriesPage** frontend/src/features/admin/PublicationEntriesPage.tsx | RDCO's queue: approve, decline with a reason, edit. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ExternalPublication** backend/apps/records/models.py | Kind, where, year, DOI, link, level; the approved version and a waiting change; who decided and when (migration `records.0048`). Not audited; in the personal data export and the deletion registry. | Django model |
| **external_publications** backend/apps/records/external_publications.py | `clean` (a DOI or a link required), `add`, `edit` (a change to an approved entry waits), `remove`, `approve`, `decline` (reason required; owners notified), `entries_for` (owners and RDCO see waiting entries; readers only approved; the paper's reviewers also see the entries going with the submission), `waiting_queue`. An entry added to a draft is `with_submission` (`records/0051`, IR-1412): it skips RDCO's queue and is public once the paper is published. | Service module |
| **RecordViewSet.external_publications; PublicationEntryQueueView, PublicationEntryView** backend/apps/records/views.py | Owners on their paper (never a Proposal or a deleted paper); RDCO's queue. | DRF ViewSet action, APIView |

**API:** `GET|POST /api/v1/records/<id>/external-publications/` · `GET /api/v1/records/publication-entries/` (RDCO's queue) · `PATCH|DELETE /api/v1/records/publication-entries/<id>/` (an owner's change waits, RDCO's stands; an owner or RDCO removes) · `POST …/<id>/approve/` · `POST …/<id>/decline/` (`reason`)

4. Class Diagram

![Figure 69](diagrams/srs-sdd-v3/png/C-2.12-external-publications.png)
*Figure 69: Classes: Also published in*

5. Sequence Diagrams

![Figure 70](diagrams/srs-sdd-v3/png/Q-2.12-also-published-in.png)
*Figure 70: Sequence Diagram for add an entry and RDCO's check*

6. Schema

![Figure 71](diagrams/srs-sdd-v3/png/E-2.12-external-publications.png)
*Figure 71: Database Schema for Also published in*

7. Tests

Requirement status **VERIFIED** (IR-1387; no `FR-` row), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix row names ([IR-1387](testing/traceability/IR-1387.md)), each found in the repository at `f48edb0c`.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_external_publications.py` | Backend (pytest) | [IR-1387](testing/traceability/IR-1387.md) |
| `backend/apps/records/test_capabilities.py` | Backend (pytest) | [IR-1387](testing/traceability/IR-1387.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-1387](testing/traceability/IR-1387.md) |
| `frontend/src/features/records/paper-view/AlsoPublishedIn.test.tsx` | Frontend (Vitest) | [IR-1387](testing/traceability/IR-1387.md) |
| `frontend/src/features/admin/PublicationEntriesPage.test.tsx` | Frontend (Vitest) | [IR-1387](testing/traceability/IR-1387.md) |
| `frontend/src/lib/access.test.ts` | Frontend (Vitest) | [IR-1387](testing/traceability/IR-1387.md) |


### Module 3: Review Workflow (Thesis Core)

**Why this design.** The thesis claims that per-office clearance state makes resubmission cheaper: only the office that asked looks again (ADR-003). That needs three separate facts that v1 merged into one status column: **who holds the record** (Assignments and Seats), **what each office concluded** (Clearances), and **what is being asked of the owner** (revision and document requests). `pipeline_status` is kept to one value while in review, and the API derives a readable `workflow_state` from those facts (ADR-021 §4). Figure 72 shows the states; the core classes are in each feature's class diagram.

![Figure 72](diagrams/srs-sdd-v3/png/V-03-record-states.png)
*Figure 72: Record lifecycle and review states*

#### 3.3.1 Adviser-First Review (FR-3.1)

Every record enters with its Adviser, who alone decides a Proposal and sends a Thesis or Project on to RDCO (ADR-032, ADR-047).

1. User Interface Design

![Figure 73](diagrams/srs-sdd-v3/screens/S-3.1a-my-reviews.png)
*Figure 73: My Reviews (Adviser) (local build)*

![Figure 74](diagrams/srs-sdd-v3/screens/S-3.1b-adviser-review.png)
*Figure 74: Review workspace (Adviser): Accept & send, to the offices it needs or straight to RDCO (local build)*

![Figure 75](diagrams/srs-sdd-v3/screens/S-3.1c-request-changes.png)
*Figure 75: Finish review: "Request changes", which always asks for a new version and sends any draft document requests (Adviser). Its line "send documents you name, or both" predates ADR-022 Amendment 9 (SRS v3 Appendix C) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **MyReviewsPage** frontend/src/features/review/MyReviewsPage.tsx | To review, In review, Done; sort; Overdue only. | React page component |
| **ReviewWorkspaceLayout, ReviewActionBar, DecisionDialog, RouteDialog** frontend/src/features/records/paper-view/ | The review workspace and its acts. An unstarted review is covered by a grey layer with *Start review*, which records `opened_at` and keeps the cover if it fails (IR-1336); the reader's *Comment* waits for the start (IR-1341, `DocumentInReader`, `readerAnnotations`). | React component |
| **ReviewFooterActions, YourPartFooter, AddColleagueLink, ReviewDetails** frontend/src/features/records/paper-view/ | Every reviewer's footer has one *Finish review…*; RDCO picks its Decision in the dialog, and a held embargo is stated under the button (IR-1340). *+ Add a colleague* sits under the viewer's own office in Details → Reviewers. | React component |
| **useViewLocation** frontend/src/features/records/paper-view/useViewLocation.ts | A published paper shows its Review tab only when the address asks for the review (`?review=open` and the older forms); otherwise its author and reviewers see a reader's Overview and Paper (IR-1339). | React hook |
| **FinishReviewDialog** frontend/src/features/records/paper-view/threads/FinishReviewDialog.tsx | *Finish review*: summary and verdict; shows verdicts other than *Request changes* and *Comment only* as unavailable while document requests wait. *Accept & send* leads on to *Choose where it goes…* (RouteDialog). | React dialog component |
| **RouteDialog** frontend/src/features/records/paper-view/RouteDialog.tsx | For the Adviser, *Where does it go next?*: **To the offices that need to review it** (ITSO, IERC, KTTO, each with the author's flag and an officer picker) or **Straight to RDCO**, neither chosen at first; for an office or RDCO, *Request review* of another office (IR-1413). | React dialog component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **routing.accept_and_route** backend/apps/reviews/routing.py | Complete the Adviser's assignment; open the assignments of the offices it chose, or RDCO's; refuse offices and RDCO together (ADR-078 §1). | Service module |
| **decisions.decide** backend/apps/reviews/decisions.py | Accept (Proposal) or reject. | Service module |
| **continuation** backend/apps/records/continuation.py | Continue an accepted Proposal as any non-retired type but a Proposal; `started_continuation` gives the creator *Resume your … draft* and co-owners who started it; deleting the draft frees the Proposal (`records.0046`, IR-1389). | Service module |
| **ContinueProposal** frontend/src/features/records/ContinueProposal.tsx | The Continue buttons, or the draft to resume. | React component |
| **finish_review** backend/apps/reviews/finish_review.py | Sends the reviewer's draft threads and draft document requests with the verdict, in one transaction; refuses other verdicts while document requests wait. | Service module |
| **RecordAssignment, ReviewerSeat, Review** backend/apps/reviews/models.py | Who holds the record; the Adviser's Review. | Django model |

**API:** `POST /api/v1/records/<id>/accept-and-route/` · `POST /api/v1/records/<id>/decide/` · `POST /api/v1/records/<id>/finish-review/` · `GET /api/v1/reviews/mine/`

4. Class Diagram

![Figure 76](diagrams/section-d/png/D-20-class-workflow-core.png)
*Figure 76: Class Diagram for Workflow core classes (Section D-20)*

5. Sequence Diagrams

![Figure 77](diagrams/srs-sdd-v3/png/Q-3.1-adviser.png)
*Figure 77: Sequence Diagram for the Adviser accepts and sends to the offices, or straight to RDCO*

6. Schema

![Figure 78](diagrams/srs-sdd-v3/png/E-3.1-workflow.png)
*Figure 78: Database Schema for assignments, Seats, clearances and revision requests*

7. Tests

Requirement status **VERIFIED** (IR-271, IR-270, IR-1413), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-271](testing/traceability/IR-271.md), [IR-270](testing/traceability/IR-270.md), [IR-1413](testing/traceability/IR-1413.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature. The review workspace's own rows, IR-1336, IR-1339, IR-1340 and IR-1341 (all IMPLEMENTED, no FR- id), are listed here too.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_complete_authority.py` | Backend (pytest) | [IR-271](testing/traceability/IR-271.md) |
| `backend/apps/records/test_seed_demo.py` | Backend (pytest) | [IR-271](testing/traceability/IR-271.md) |
| `backend/apps/reviews/test_decisions.py` | Backend (pytest) | [IR-270](testing/traceability/IR-270.md) |
| `backend/apps/reviews/test_proposal_decision.py` | Backend (pytest) | [IR-271](testing/traceability/IR-271.md) |
| `backend/apps/reviews/test_routing.py` | Backend (pytest) | [IR-271](testing/traceability/IR-271.md) |
| `frontend/src/features/library/MyLibraryPage.test.tsx` | Frontend (Vitest) | [IR-271](testing/traceability/IR-271.md) |
| `frontend/src/features/records/capabilities.test.ts` | Frontend (Vitest) | [IR-271](testing/traceability/IR-271.md) |
| `frontend/src/features/records/paper-view/DecisionDialog.test.tsx` | Frontend (Vitest) | [IR-271](testing/traceability/IR-271.md) |
| `frontend/src/features/records/paper-view/ReviewActionBar.test.tsx` | Frontend (Vitest) | [IR-271](testing/traceability/IR-271.md) |
| `frontend/src/features/records/paper-view/threads/ThreadsWorkspace.test.tsx` | Frontend (Vitest) | [IR-1336](testing/traceability/IR-1336.md), [IR-1341](testing/traceability/IR-1341.md) |
| `frontend/src/features/records/paper-view/PaperPdfReader.test.tsx` | Frontend (Vitest) | [IR-1341](testing/traceability/IR-1341.md) |
| `frontend/src/features/records/paper-view/ReviewFooterActions.test.tsx` | Frontend (Vitest) | [IR-1340](testing/traceability/IR-1340.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [IR-1336](testing/traceability/IR-1336.md), [IR-1339](testing/traceability/IR-1339.md), [IR-1340](testing/traceability/IR-1340.md) |
| `frontend/src/features/review/MyReviewsPage.test.tsx` | Frontend (Vitest) | [IR-1339](testing/traceability/IR-1339.md) |
| `e2e/smoke/forced-cells.spec.ts` | Smoke (Playwright) | [IR-1339](testing/traceability/IR-1339.md) |
| `backend/apps/reviews/test_rdco_executive.py` | Backend (pytest) | [IR-1413](testing/traceability/IR-1413.md) |
| `frontend/src/features/records/paper-view/RouteDialog.test.tsx` | Frontend (Vitest) | [IR-1413](testing/traceability/IR-1413.md) |
| `frontend/src/features/records/paper-view/threads/FinishReviewDialog.test.tsx` | Frontend (Vitest) | [IR-1413](testing/traceability/IR-1413.md) |
| `e2e/specs/01-thesis-project.spec.ts`: "the Adviser sends to three offices in parallel pools, and RDCO waits" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/03-proposal-continuation.spec.ts`: "the Adviser accepts the Proposal, and it rests as Accepted" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `backend/apps/records/test_continuation.py` | Backend (pytest) | [IR-1389](testing/traceability/IR-1389.md) |
| `backend/apps/records/test_my_research_list.py` | Backend (pytest) | [IR-1389](testing/traceability/IR-1389.md) |
| `frontend/src/features/records/ContinueProposal.test.tsx` | Frontend (Vitest) | [IR-1389](testing/traceability/IR-1389.md) |

#### 3.3.2 RDCO Reviews Last and Decides (FR-3.2)

RDCO reviews last: its turn opens by itself once every office has cleared, it alone publishes, and it decides only once every office has cleared; a Decision closes RDCO's own open work with itself as the reason (ADR-047 as superseded in part by ADR-078).

1. User Interface Design

![Figure 79](diagrams/srs-sdd-v3/screens/S-3.2a-rdco-decide.png)
*Figure 79: RDCO's view of a record ready to decide, with its embargo card (local build)*

![Figure 80](diagrams/srs-sdd-v3/screens/S-3.2b-rdco-offices-reviewing.png)
*Figure 80: RDCO's view while an office still reviews: the Decision waits, and Readiness names the office (local build)*

![Figure 81](diagrams/srs-sdd-v3/screens/S-3.2c-rdco-finish-review.png)
*Figure 81: RDCO's Finish review: every decision in one dialog; Accept & publish is unavailable while the paper is under embargo (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RouteDialog, DecisionDialog, RdcoPaperControls, ReviewRoutingTracker** frontend/src/features/records/paper-view/ | Route, decide, the party tracker, RDCO controls. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **routing.route** backend/apps/reviews/routing.py | Assignment per office; RoutingEvent. | Service module |
| **routing.hand_back, routing.rdco_wait_reason** backend/apps/reviews/routing.py | Open RDCO's turn in its Pool once every office has cleared and no revision request is open; say which office RDCO waits for (ADR-078 §2–§3). | Service module |
| **decisions.decide** backend/apps/reviews/decisions.py | Publish, keep unlisted, reject, only once every office has cleared (`_blocked_reason`); close RDCO's own open work. | Service module |
| **readiness** backend/apps/reviews/readiness.py | For RDCO, an office still reviewing, unclaimed, or asking is a blocker; RDCO is never told a Decision closes an office. | Service module |
| **unlisted, embargo** backend/apps/records/ | Publish an Unlisted paper later; refuse while embargoed. | Service module |

**API:** `GET /api/v1/records/<id>/route-options/` · `POST /api/v1/records/<id>/route/` · `POST /api/v1/records/<id>/decide/` · `POST /api/v1/records/<id>/publish-unlisted/` · `GET /api/v1/records/<id>/tracker/`

4. Class Diagram

See Figure 76 (Class Diagram for Workflow core classes (Section D-20)).

5. Sequence Diagrams

![Figure 82](diagrams/srs-sdd-v3/png/Q-3.2-rdco.png)
*Figure 82: Sequence Diagram for RDCO's turn opening once the offices clear, then RDCO decides*

6. Schema

See Figure 78 (Database Schema for assignments, Seats, clearances and revision requests).

7. Tests

Requirement status **VERIFIED** (FR-M5-01), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M5-01](testing/traceability/FR-M5-01.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_complete_authority.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/records/test_lifecycle.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/records/test_tracker.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_clearance_payload.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_clearance_state.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_cutover_journeys.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_decisions.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_itso_for_thesis.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_new_version.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_office_review.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_proposal_decision.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_resubmission_regression.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_revisions.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_routing.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_shadow_backfill_migration.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_workflow_tables.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_workflow_tables_migration.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/tests/test_enum_vocabulary.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/features/records/paper-view/ReviewRoutingTracker.test.tsx` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/lib/pipelineVocabulary.test.ts` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_rdco_executive.py` | Backend (pytest) | [IR-1413](testing/traceability/IR-1413.md) |
| `backend/apps/reviews/test_readiness.py` | Backend (pytest) | [IR-1413](testing/traceability/IR-1413.md) |
| `e2e/specs/01-thesis-project.spec.ts`: "the Adviser sends to three offices in parallel pools, and RDCO waits"; "IERC clears, RDCO's turn opens by itself, and RDCO decides" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/06-integrity.spec.ts`: "a stale decision form is refused and changes nothing" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.3.3 Parallel Office Clearance (FR-3.3)

Each office reviews through its own Pool and records its own clearance (ADR-032 §4). An office finishes only by clearing; to get something changed it requests changes and keeps the record (ADR-078 §6).

1. User Interface Design

![Figure 83](diagrams/srs-sdd-v3/screens/S-3.3-office-console.png)
*Figure 83: IERC office console: ITSO and KTTO clearances kept from v1 (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **OfficeConsolePage** frontend/src/features/review/OfficeConsolePage.tsx | An office's workload, due dates, assign. | React page component |
| **AssignReviewerDialog, ReassignDialog** frontend/src/features/ | Assign, reassign. An office clears in *Finish review* (FinishReviewDialog, under FR-3.1); the separate *Clear* and *Record finding* dialog was removed in IR-1413. | React dialog component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **seats** backend/apps/reviews/seats.py | Claim, assign, add reviewer, reassign, withdraw. | Service module |
| **office_review, finish_review** backend/apps/reviews/ | Record the clearance; complete the assignment and call `routing.hand_back`; refuse a finding (ADR-078 §6). An office's outcome is each reviewer's latest review. | Service module |
| **RecordClearance** backend/apps/reviews/models.py | Unique per (record, office). | Django model |

**API:** `POST /api/v1/assignments/<id>/claim/ · /assign/ · /add-reviewer/` · `POST /api/v1/seats/<id>/open/ · /reassign/ · /withdraw/` · `POST /api/v1/records/<id>/office-review/` · `POST /api/v1/records/<id>/finish-review/` · `GET /api/v1/reviews/office/`

4. Class Diagram

See Figure 76 (Class Diagram for Workflow core classes (Section D-20)).

5. Sequence Diagrams

![Figure 84](diagrams/srs-sdd-v3/png/Q-3.3-office.png)
*Figure 84: Sequence Diagram for an office claims and clears, or requests changes*

6. Schema

See Figure 78 (Database Schema for assignments, Seats, clearances and revision requests).

7. Tests

Requirement status **VERIFIED** (FR-M5-01), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M5-01](testing/traceability/FR-M5-01.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_complete_authority.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/records/test_lifecycle.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/records/test_tracker.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_clearance_payload.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_clearance_state.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_cutover_journeys.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_decisions.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_itso_for_thesis.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_new_version.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_office_review.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_proposal_decision.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_resubmission_regression.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_revisions.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_routing.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_shadow_backfill_migration.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_workflow_tables.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_workflow_tables_migration.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/tests/test_enum_vocabulary.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/features/records/paper-view/ReviewRoutingTracker.test.tsx` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/lib/pipelineVocabulary.test.ts` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `e2e/specs/01-thesis-project.spec.ts`: "a member claims from the pool and a coordinator assigns a seat"; "two offices clear and IERC asks for a revision" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/02-adversarial-access.spec.ts`: "cross-office: ITSO cannot act on IERC"; "revoked permission: a withdrawn seat can no longer act" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/06-integrity.spec.ts`: "simultaneous claims of one pool make one Seat per reviewer" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.3.4 Clearance-Aware Resubmission (FR-3.4)

The thesis contribution: on a new Version, only the asking parties' clearances reset (ADR-003); restart-all is the comparison arm (ADR-004). A reviewer asks with *Request changes*, and the owner uploads and submits from the Documents tab; uploads are held until *Submit new version* sends them (ADR-022 Amendments 8 and 9, IR-1318).

1. User Interface Design

See Figure 75 (Finish review: "Request changes", which always asks for a new version and sends any draft document requests (Adviser). Its line "send documents you name, or both" predates ADR-022 Amendment 9 (SRS v3 Appendix C) (local build)).

![Figure 85](diagrams/srs-sdd-v3/screens/S-3.4-owner-revision.png)
*Figure 85: Owner's Documents tab: changes requested by IERC; "Submit new version" waits for a change, and ITSO and KTTO keep their clearances (local build)*

![Figure 86](diagrams/srs-sdd-v3/screens/S-3.4b-preserved-clearances.png)
*Figure 86: Review details: ITSO and KTTO kept on v2 while IERC reviews again; the demo record has no manuscript file (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **FinishReviewDialog, RequestRevisionDialog** frontend/src/features/records/paper-view/ | *Request changes* (the `request_revision` verdict), from *Finish review* or the footer; it always asks for a new Version. | React dialog component |
| **DocumentsTab, SubmitChangesBar, NewVersionDialog** frontend/src/features/records/paper-view/ | The owner uploads in the Documents tab, sees what is not sent yet, and submits the new Version (IR-1318, IR-1322). | React component |
| **NextSteps, ReviewThreads, readerFacing** frontend/src/features/records/paper-view/ | *Your next steps* (IR-1401, replacing IR-1382's *Revision requested* box and the *Action required* panel): who asked, when and why; per reviewer, open *Must fix* and *Suggestion* counts and answered counts, with a link to that reviewer's open threads; numbered steps, each done, current or to come, with one *Continue in Documents*; a reviewer filter in Threads. `isReaderFacing` shows AI Overview, Related works, Save, Cite and Share only on a published paper that is not a Proposal. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **finish_review** backend/apps/reviews/finish_review.py | *Request changes* opens the revision request and sends the caller's draft document requests, in one transaction. | Service module |
| **revisions** backend/apps/reviews/revisions.py | Request and withdraw revision requests. | Service module |
| **requests.send_held_uploads** backend/apps/documents/requests.py | Called inside `submit_new_version`: sends every held upload, so the Version names it. | Service module |
| **new_version.submit_new_version** backend/apps/reviews/new_version.py | The one transaction: Version, resolve requests, reset only the asking parties, reopen their Seats. | Service module |
| **lifecycle** backend/apps/records/lifecycle.py | RESUBMISSION_POLICY: CLEARANCE_AWARE (default) or RESTART_ALL (WORKFLOW_TABLE). | Service module |
| **clearance_state.is_preserved** backend/apps/reviews/clearance_state.py | Tells a kept clearance from a reset one. | Service module |

**API:** `POST /api/v1/records/<id>/finish-review/` · `POST /api/v1/records/<id>/request-revision/` · `POST /api/v1/records/<id>/revision-requests/<rid>/withdraw/` · `POST /api/v1/records/<id>/new-version/` · `POST /api/v1/records/<id>/discard-revised-manuscript/` · `GET /api/v1/records/<id>/response-letters/`

4. Class Diagram

See Figure 76 (Class Diagram for Workflow core classes (Section D-20)).

5. Sequence Diagrams

![Figure 87](diagrams/srs-sdd-v3/png/Q-3.4-resubmission.png)
*Figure 87: Sequence Diagram for clearance-aware resubmission*

![Figure 88](diagrams/srs-sdd-v3/png/V-04-clearance-aware-resubmission.png)
*Figure 88: Sequence Diagram for Clearance-aware resubmission (the thesis contribution)*

How `submit_new_version` (`apps/reviews/new_version.py`) works, in one transaction:

- **Step 1: Lock and check.** Lock the record. The actor must be an owner, the record in review, and at least one revision request open. Something must have changed since the newest request: a different manuscript, a document uploaded since, an upload still held, or an edited detail. Every *Must fix* thread from an asking party must be answered. The resubmission policy is read first, so a misconfiguration refuses cleanly.
- **Step 2: Work out who reviews again.** `_parties` lists the asking parties. `_reset_offices` decides which clearances reset: **under `CLEARANCE_AWARE`, only the asking parties'**; under `RESTART_ALL`, every office's. `_kept_offices` records which `cleared` clearances survive, counted per office for the evaluation (IR-144).
- **Step 3: Write.** `send_held_uploads` sends every held upload (sets `sent_at`) and answers any requested document it fills. `write_version(…, REVISION)` then writes Version n+1, which names those uploads. The response letter is frozen from the open threads. The requests are marked `resubmitted`. Earlier action notifications are settled (ADR-069). The record's resubmission count is bumped before the reset, so every reset row is dated after it.
- **Step 4: Reset and reopen.** `RecordClearance.update(...)` resets only the chosen offices to `pending`. The asking parties' completed assignments reopen with the **same Seats**, so the same reviewers look again in parallel. An office still reviewing keeps its Seats under both policies.
- **Step 5: After commit.** The revised manuscript gets its review text, and is read for AI only once the record is published. Threads are re-placed on the new Version. The asking reviewers are notified, and live hints sent. Each post-commit step is independent: a failing step is logged and the rest still run (IR-1049).

**Why it is correct by construction.** The two policies differ only in step 2's set of offices. Seats and assignments follow the reset rather than reading the policy, so the comparison arm changes exactly one thing (ADR-004). Nothing is deleted, so every round stays visible.

6. Schema

See Figure 78 (Database Schema for assignments, Seats, clearances and revision requests).

7. Tests

Requirement status **VERIFIED** (FR-M5-01), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M5-01](testing/traceability/FR-M5-01.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_complete_authority.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/records/test_lifecycle.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/records/test_tracker.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_clearance_payload.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_clearance_state.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_cutover_journeys.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_decisions.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_itso_for_thesis.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_new_version.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_office_review.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_proposal_decision.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_resubmission_regression.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_revisions.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_routing.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_shadow_backfill_migration.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_workflow_tables.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/reviews/test_workflow_tables_migration.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `backend/apps/tests/test_enum_vocabulary.py` | Backend (pytest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/features/records/paper-view/ReviewRoutingTracker.test.tsx` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `frontend/src/lib/pipelineVocabulary.test.ts` | Frontend (Vitest) | [FR-M5-01](testing/traceability/FR-M5-01.md) |
| `e2e/specs/01-thesis-project.spec.ts`: "two offices clear and IERC asks for a revision"; "a new Version resets only IERC; ITSO and KTTO are preserved" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [IR-1382](testing/traceability/IR-1382.md) |
| `frontend/src/features/records/paper-view/threads/ReviewThreads.test.tsx` | Frontend (Vitest) | [IR-1382](testing/traceability/IR-1382.md) |
| `frontend/src/features/library/MyLibraryPage.test.tsx` | Frontend (Vitest) | [IR-1382](testing/traceability/IR-1382.md) |

#### 3.3.5 Explicit Document Requests (FR-3.5)

Asking for a file must not send the paper back for resubmission (ADR-022). Since Amendment 8 an owner's uploads are held until the owner sends them; since Amendment 9 a request is the reviewer's draft until their *Finish review* sends it; since Amendment 10 (IR-1338) a sent document is *Supplied*, with no Accept or Reject, and is *New* to each reviewer until they open it.

1. User Interface Design

![Figure 89](diagrams/srs-sdd-v3/screens/S-3.5-document-request.png)
*Figure 89: Owner's Documents tab: an upload held as "Added, not sent yet", and "Submit added documents" (local build)*

![Figure 90](diagrams/srs-sdd-v3/screens/S-3.5b-request-documents.png)
*Figure 90: Request documents: added to the reviewer's review as a draft, sent when they finish it (Adviser) (local build)*

![Figure 91](diagrams/srs-sdd-v3/screens/S-3.5c-supplied-new.png)
*Figure 91: The Adviser's Documents tab after the owner sent the upload: the request reads "Supplied", and the upload "New" until the Adviser opens it. The demo record has no manuscript, so the reader shows the upload (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RequestDocumentDialog, ReviewerDocumentRequests** frontend/src/features/document-requests/ | Draft a request in the Documents tab, from the reviewer's slim *Ask the authors for a document* strip with **+ Request documents** (IR-1399, IR-1403); see each item *Supplied*. The owner's to-do is the *Your next steps* card (NextSteps, FR-3.4), which replaced the *Action required* panel (IR-1401). | React component |
| **DocumentsTab, DocumentRow, SubmitChangesBar** frontend/src/features/records/paper-view/ | Groups the documents by what the viewer must do, one line each (IR-1403): *Needs your upload* (owner) or *Requested* (reviewer), each request shown once over the documents it asks for; *Submitted*; *Attachments*. *Upload* only on what an open request names; *Added, not sent yet* with a trash can; *Submit added documents*; *New* on a supplied version until the reviewer opens it in the reader, which tells the server. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **requests** backend/apps/documents/requests.py | create_request (a draft), send_drafts, send_held_uploads, withdraw_request (deletes a draft). Migration `documents.0030` adds the `draft` state. IR-1338 removed accept_item and reject_item: an answered item stays `uploaded`. | Service module |
| **RecordViewSet.send_documents** backend/apps/records/views.py | *Submit added documents*: 409 while a revision is open, 400 when nothing is held, 403 for anyone but an owner. | DRF ViewSet action |
| **DocumentRequest, DocumentRequestItem** backend/apps/documents/models.py | The request and its items. | Django model |
| **RecordUpload.sent_at, RecordUploadQuerySet.visible_to** backend/apps/documents/models.py | Null while held; a held upload is the owners' alone, a 404 to anyone else. Migration `documents.0029` adds it, with existing uploads marked sent. | Django model |
| **UploadSeen, RecordUpload.is_new, RecordUploadSeenView** backend/apps/documents/ | One reviewer's mark of having opened one upload (`documents.0031`); `is_new` is true for a non-owner on a sent upload that answered a request, until they have a mark. Personal data: exported as `uploads_seen` and deleted with the account. | Django model, serializer field and APIView |

**API:** `POST /api/v1/records/<id>/document-requests/` · `POST /api/v1/records/<id>/documents/send/` · `PATCH /api/v1/document-requests/<id>/` · `POST /api/v1/documents/uploads/<id>/seen/` (204; 404 for a paper the caller can't see, 403 without document access). `PATCH /api/v1/document-request-items/<id>/` is removed (404).

4. Class Diagram

![Figure 92](diagrams/srs-sdd-v3/png/C-3.5-doc-requests.png)
*Figure 92: Classes: document requests*

5. Sequence Diagrams

![Figure 93](diagrams/srs-sdd-v3/png/Q-3.5-doc-request.png)
*Figure 93: Sequence Diagram for a document request*

6. Schema

![Figure 94](diagrams/srs-sdd-v3/png/E-3.5-doc-requests.png)
*Figure 94: Database Schema for document requests*

7. Tests

Requirement status **VERIFIED** (FR-M5-03; IR-1322, IR-1325, IR-1338), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M5-03](testing/traceability/FR-M5-03.md), [IR-1322](testing/traceability/IR-1322.md), [IR-1325](testing/traceability/IR-1325.md), [IR-1338](testing/traceability/IR-1338.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/documents/tests/test_document_request_decisions.py` | Backend (pytest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `backend/apps/documents/tests/test_document_request_read_access.py` | Backend (pytest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `backend/apps/documents/tests/test_document_requests.py` | Backend (pytest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `backend/apps/documents/tests/test_held_uploads.py` | Backend (pytest) | [IR-1322](testing/traceability/IR-1322.md) |
| `backend/apps/documents/tests/test_supplied_documents.py` | Backend (pytest) | [IR-1338](testing/traceability/IR-1338.md) |
| `backend/apps/notifications/test_delete_notifications.py` | Backend (pytest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `backend/apps/records/test_tracker.py` | Backend (pytest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `backend/apps/reviews/test_decisions.py` | Backend (pytest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `backend/apps/reviews/test_discussion.py` | Backend (pytest) | [IR-1325](testing/traceability/IR-1325.md) |
| `backend/apps/reviews/test_proposal_decision.py` | Backend (pytest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `backend/apps/reviews/test_review_comments.py` | Backend (pytest) | [IR-1325](testing/traceability/IR-1325.md) |
| `backend/apps/reviews/test_submitter_status.py` | Backend (pytest) | [IR-1322](testing/traceability/IR-1322.md) |
| `backend/apps/tests/test_enum_vocabulary.py` | Backend (pytest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-1322](testing/traceability/IR-1322.md) |
| `frontend/src/features/records/paper-view/NextSteps.test.tsx` | Frontend (Vitest) | [IR-1401](testing/traceability/IR-1401.md), replacing the removed `ActionRequiredPanel.test.tsx` |
| `frontend/src/features/document-requests/RequestDocumentDialog.test.tsx` | Frontend (Vitest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `frontend/src/features/document-requests/ReviewerDocumentRequests.test.tsx` | Frontend (Vitest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `frontend/src/features/records/paper-view/DocumentsTab.test.tsx` | Frontend (Vitest) | [IR-1322](testing/traceability/IR-1322.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `frontend/src/features/records/paper-view/ReviewRoutingTracker.test.tsx` | Frontend (Vitest) | [FR-M5-03](testing/traceability/FR-M5-03.md) |
| `frontend/src/features/records/paper-view/threads/FinishReviewDialog.test.tsx` | Frontend (Vitest) | [IR-1322](testing/traceability/IR-1322.md) |
| `e2e/specs/01-thesis-project.spec.ts`: "the Adviser requests a document and the owner fulfils it" (out of date since IR-1338: it still accepts the document; Section 3) | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.3.6 Review Threads and Comments (FR-3.6)

Reviewers' points and the owner's answers stay with the Version they were made on (ADR-032 §7).

1. User Interface Design

See Figure 79 (RDCO's view of a record ready to decide): its Threads tab. The demo data has no threads.

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **SelectionMenu, SavedReplies, Mentions, CommentsSection** frontend/src/features/records/paper-view/ | Open threads on a passage, mention, saved replies, public comments. | React component |
| **ReportedCommentsPage** frontend/src/features/admin/ReportedCommentsPage.tsx | Moderation queue (RDCO and System Admin). | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **threads, thread_places** backend/apps/reviews/ | Severity, answers, resolve/reopen, placement on new Versions. | Service module |
| **RecordViewSet.review_thread_act** backend/apps/records/views.py | severity | resolve | reopen | answer | post. | DRF ViewSet action |
| **ReviewComment, ThreadPlace, ReviewThreadEvent** backend/apps/reviews/models.py | Threads and their history. | Django model |

**API:** `GET|POST /api/v1/records/<id>/review-comments/` · `POST /api/v1/records/<id>/review-comments/<cid>/<act>/` · `/api/v1/reviews/saved-replies/…` · `/api/v1/moderation/comments/…`

4. Class Diagram

![Figure 95](diagrams/srs-sdd-v3/png/C-3.6-threads.png)
*Figure 95: Classes: review threads*

5. Sequence Diagrams

![Figure 96](diagrams/srs-sdd-v3/png/Q-3.6-threads.png)
*Figure 96: Sequence Diagram for a review thread*

6. Schema

![Figure 97](diagrams/srs-sdd-v3/png/E-3.6-threads.png)
*Figure 97: Database Schema for review threads*

7. Tests

Requirement status **VERIFIED** (IR-877), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-877](testing/traceability/IR-877.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/test_personal_data_export.py` | Backend (pytest) | [IR-877](testing/traceability/IR-877.md) |
| `backend/apps/reviews/test_mentions.py` | Backend (pytest) | [IR-877](testing/traceability/IR-877.md) |
| `backend/apps/reviews/test_saved_replies.py` | Backend (pytest) | [IR-877](testing/traceability/IR-877.md) |
| `backend/apps/reviews/test_viewed_marks.py` | Backend (pytest) | [IR-877](testing/traceability/IR-877.md) |
| `backend/apps/tests/test_enum_vocabulary.py` | Backend (pytest) | [IR-877](testing/traceability/IR-877.md) |
| `frontend/src/features/records/paper-view/Mentions.test.tsx` | Frontend (Vitest) | [IR-877](testing/traceability/IR-877.md) |
| `frontend/src/features/records/paper-view/ReviewTimeline.test.tsx` | Frontend (Vitest) | [IR-877](testing/traceability/IR-877.md) |
| `frontend/src/features/records/paper-view/SavedReplies.test.tsx` | Frontend (Vitest) | [IR-877](testing/traceability/IR-877.md) |
| `frontend/src/features/records/paper-view/changes/ChangesTab.test.tsx` | Frontend (Vitest) | [IR-877](testing/traceability/IR-877.md) |
| `frontend/src/features/records/paper-view/threads/ReviewThreads.test.tsx` | Frontend (Vitest) | [IR-877](testing/traceability/IR-877.md) |
| `e2e/specs/05-discussion-history.spec.ts`: "a comment and its reply are bound to the Version they were made on"; "the discussion is private to the Record"; "history keeps both Versions and each comment" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.3.7 Turnaround, Reminders and Escalation (FR-3.7)

Late reviews must be visible, but a date never decides anything (ADR-043).

1. User Interface Design

![Figure 98](diagrams/srs-sdd-v3/screens/S-3.7-analytics.png)
*Figure 98: Workflow analytics (RDCO) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ExtendDueDateDialog** frontend/src/features/review/ExtendDueDateDialog.tsx | Coordinator extends with a reason. | React dialog component |
| **ReviewAnalyticsPage** frontend/src/features/review/ReviewAnalyticsPage.tsx | RDCO's workflow analytics. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **deadlines** backend/apps/reviews/deadlines.py | Working days, holidays, pauses, extensions. | Service module |
| **reminders.run_deadline_notifications** backend/apps/reviews/reminders.py | Each moment once per assignment and due date. | Service module |
| **send_deadline_notifications** backend/apps/reviews/tasks.py | Hourly on celery-beat. | Celery task |
| **analytics** backend/apps/reviews/analytics.py | Reads workflow audit events. | Service module |

**API:** `POST /api/v1/assignments/<id>/extend/` · `GET /api/v1/reviews/analytics/`

4. Class Diagram

![Figure 99](diagrams/srs-sdd-v3/png/C-3.7-deadlines.png)
*Figure 99: Classes: turnaround and reminders*

5. Sequence Diagrams

![Figure 100](diagrams/srs-sdd-v3/png/Q-3.7-reminders.png)
*Figure 100: Sequence Diagram for reminders and escalation*

6. Schema

![Figure 101](diagrams/srs-sdd-v3/png/E-3.7-deadlines.png)
*Figure 101: Database Schema for turnaround*

7. Tests

Requirement status **VERIFIED** (IR-1216), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-1216](testing/traceability/IR-1216.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/reviews/test_analytics.py` | Backend (pytest) | [IR-1216](testing/traceability/IR-1216.md) |
| `backend/apps/reviews/test_analytics_access.py` | Backend (pytest) | [IR-1216](testing/traceability/IR-1216.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-1216](testing/traceability/IR-1216.md) |
| `frontend/src/components/layout/Sidebar.test.tsx` | Frontend (Vitest) | [IR-1216](testing/traceability/IR-1216.md) |
| `frontend/src/lib/access.test.ts` | Frontend (Vitest) | [IR-1216](testing/traceability/IR-1216.md) |
| `e2e/specs/04-coordination.spec.ts`: "an Extension needs a reason and moves the Due date later, beside the original"; "an overdue turn escalates to the coordinators and decides nothing"; "analytics are RDCO's: RDCO reads every party, and an office or a student is refused" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |
| `e2e/specs/06-integrity.spec.ts`: "a retried reminder job sends each notification once" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.3.8 IP Documents and the IP Label (FR-3.8)

ITSO records where each IP document's filing stands, and the public IP label follows from it instead of being set by hand ([ADR-077](adr/077-ip-document-status-set-by-itso.md), Proposed; IR-1356). An IP-marked paper still waits for ITSO before AI (ADR-052, amended by IR-1355).

1. User Interface Design

![Figure 102](diagrams/srs-sdd-v3/screens/S-3.8-itso-ip-documents.png)
*Figure 102: An IP-marked paper as ITSO sees it: each IP document's status, the IP Status it gives (Patent) and "Release IP mark" (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **IpDocuments** frontend/src/features/records/paper-view/IpDocuments.tsx | The IP filing card: each IP document with its status; ITSO sets it. | React component |
| **IpTagger, EmbargoCard** frontend/src/features/records/paper-view/ | The IP mark, embargo state and release; no hand-set IP type. | React component |
| **DecisionDialog** frontend/src/features/records/paper-view/DecisionDialog.tsx | Warns RDCO before publishing while an IP document is For Application or Reviewed (`ip_in_application`). | React dialog component |
| **Discover filters and result card** frontend/src/features/discover/ | Filter and badge by the derived IP kinds. | React components |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **UploadSlot.ip_kind, IpDocumentStatus** backend/apps/documents/models.py | A requirement's IP kind (Patent, Utility Model, Industrial Design, Trademark, Copyright); one status per paper and requirement, kept across Versions. | Django model |
| **ip_documents** backend/apps/documents/ip_documents.py | `documents`, `set_status` (any ITSO member, a submitted paper, a document a file was sent for; audited `IP_DOCUMENT_STATUS_SET` with before and after), `public_kinds` and `refresh_public_kinds` (Filed or Approved), `in_application`, `records_filed_as`. | Service module |
| **Record.ip_kinds** backend/apps/records/models.py | The derived label; replaces `ip_type`, and Trade Secret is dropped (`records.0050`). | Django model field |
| **ip_release, embargo** backend/apps/records/ | Release the IP mark (ITSO's since IR-1355; `records.0045`); set and release embargoes. | Service module |
| **decisions** backend/apps/reviews/decisions.py | Returns `ip_in_application` to RDCO's decision; never refuses on it. `POST /documents/upload-reviews/` is removed. | Service module |

**API:** `GET /api/v1/records/<id>/ip-documents/` · `PUT /api/v1/records/<id>/ip-documents/<slot>/` · `POST /api/v1/records/<id>/ip-release/` · `POST /api/v1/records/<id>/embargo-set/ · /embargo-release/`

4. Class Diagram

![Figure 103](diagrams/srs-sdd-v3/png/C-3.8-ip-embargo.png)
*Figure 103: Classes: IP documents, the IP label and embargo*

5. Sequence Diagrams

![Figure 104](diagrams/srs-sdd-v3/png/Q-3.8-ip.png)
*Figure 104: Sequence Diagram for set an IP document's status*

6. Schema

![Figure 105](diagrams/srs-sdd-v3/png/E-3.8-embargo.png)
*Figure 105: Database Schema for IP documents and embargo*

7. Tests

Requirement status **VERIFIED** (FR-M5-05; IR-1356), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M5-05](testing/traceability/FR-M5-05.md), [IR-1356](testing/traceability/IR-1356.md)), each found in the repository at `f48edb0c`.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/tests.py` | Backend (pytest) | [FR-M5-05](testing/traceability/FR-M5-05.md) |
| `backend/apps/documents/tests/test_ip_documents.py` | Backend (pytest) | [IR-1356](testing/traceability/IR-1356.md) |
| `backend/apps/records/test_ip_release.py` | Backend (pytest) | [IR-1356](testing/traceability/IR-1356.md) |
| `backend/apps/documents/tests/test_guidelines.py` | Backend (pytest) | [IR-1356](testing/traceability/IR-1356.md) |
| `backend/apps/tests/test_enum_vocabulary.py` | Backend (pytest) | [IR-1356](testing/traceability/IR-1356.md) |
| `frontend/src/features/records/paper-view/IpDocuments.test.tsx` | Frontend (Vitest) | [IR-1356](testing/traceability/IR-1356.md) |
| `frontend/src/features/records/paper-view/DecisionDialog.test.tsx` | Frontend (Vitest) | [IR-1356](testing/traceability/IR-1356.md) |
| `frontend/src/features/discover/DiscoverPage.test.tsx` | Frontend (Vitest) | [IR-1356](testing/traceability/IR-1356.md) |


### Module 4: Notifications

#### 3.4.1 In-App and Email Notifications (FR-4.1)

People hear about events that concern them, and an action notice settles when its task ends (ADR-069).

1. User Interface Design

![Figure 106](diagrams/srs-sdd-v3/screens/S-4.1-notifications.png)
*Figure 106: Notifications, with answered requests marked (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **NotificationsPage** frontend/src/features/notifications/NotificationsPage.tsx | All, unread, open the record. | React page component |
| **notifications store** frontend/src/store/notifications.store.ts | Unread count in the shell. | Zustand store |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **notifications.services** backend/apps/notifications/services.py | notify_* per event; recipients checked with visible_to. | Service module |
| **settling** backend/apps/notifications/settling.py | resolved_at and resolved_label. | Service module |
| **Notification, NotificationRead** backend/apps/notifications/models.py | Notices and reads. | Django model |

**API:** `GET /api/v1/notifications/` · `POST /api/v1/notifications/<id>/read/` · `POST /api/v1/notifications/mark-all-read/`

4. Class Diagram

![Figure 107](diagrams/srs-sdd-v3/png/C-4.1-notifications.png)
*Figure 107: Classes: notifications and live hints*

5. Sequence Diagrams

![Figure 108](diagrams/srs-sdd-v3/png/Q-4.1-notify.png)
*Figure 108: Sequence Diagram for notify and settle*

6. Schema

![Figure 109](diagrams/srs-sdd-v3/png/E-4.1-notifications.png)
*Figure 109: Database Schema for notifications*

7. Tests

Requirement status **VERIFIED** (IR-1075), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-1075](testing/traceability/IR-1075.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/notifications/test_resolved_notifications.py` | Backend (pytest) | [IR-1075](testing/traceability/IR-1075.md) |
| `frontend/src/features/notifications/NotificationsPage.test.tsx` | Frontend (Vitest) | [IR-1075](testing/traceability/IR-1075.md) |
| `frontend/src/features/notifications/notificationLabels.test.ts` | Frontend (Vitest) | [IR-1075](testing/traceability/IR-1075.md) |

#### 3.4.2 Live Updates (FR-4.2)

Pages refresh themselves through hints, so permission checks stay in the API (ADR-073).

1. User Interface Design

No screen of its own: every wired page refreshes itself.

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **live** frontend/src/lib/live.ts | One fetch stream per tab; maps topics to refetches; reconnects. | Utility module |
| **useFocusRefresh, useLiveRefresh** frontend/src/hooks/ | Read again when the tab is shown, coalesced (IR-1351); `useLiveRefresh` reuses it for its own focus handling, so the two can't drift apart. | React hook |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **LiveStreamView, live.stream** backend/apps/live/ | Async text/event-stream; one PSUBSCRIBE per worker. | Async Django view |
| **live.channels, live.publish, live.signals** backend/apps/live/ | Server-chosen channels; publish on commit. A comment report made or closed publishes `queues` to RDCO and the System Admin (`close_reports` publishes itself, since its `update()` sends no signal); an account deletion act publishes `queues` to the System Admin (IR-1350). | Service module |

**API:** `GET /api/v1/live/`

4. Class Diagram

See Figure 107 (Classes: notifications and live hints).

5. Sequence Diagrams

![Figure 110](diagrams/srs-sdd-v3/png/Q-4.2-live.png)
*Figure 110: Sequence Diagram for a live hint*

![Figure 111](diagrams/srs-sdd-v3/png/V-06-live-hints.png)
*Figure 111: Sequence Diagram for Live updates by server-sent hints*

6. Schema

No tables: hints travel over Redis channels (`live:user:<id>`, `live:office:<party>`, `live:role:rdco`) and are never stored.

7. Tests

Requirement status **VERIFIED** (IR-1213), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-1213](testing/traceability/IR-1213.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature. IR-1350 and IR-1351 (both PARTIAL, no FR- id) extend which pages are live, and their tests are listed here too.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/live/test_live.py` | Backend (pytest) | [IR-1213](testing/traceability/IR-1213.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-1213](testing/traceability/IR-1213.md) |
| `frontend/src/hooks/useApiRead.test.ts` | Frontend (Vitest) | [IR-1213](testing/traceability/IR-1213.md) |
| `frontend/src/hooks/useLiveRefresh.test.ts` | Frontend (Vitest) | [IR-1213](testing/traceability/IR-1213.md) |
| `frontend/src/lib/live.test.ts` | Frontend (Vitest) | [IR-1213](testing/traceability/IR-1213.md) |
| `backend/apps/live/test_moderation_hints.py` | Backend (pytest) | [IR-1350](testing/traceability/IR-1350.md) |
| `frontend/src/features/admin/ReportedCommentsPage.test.tsx` | Frontend (Vitest) | [IR-1350](testing/traceability/IR-1350.md) |
| `frontend/src/features/admin/AccountDeletionRequestsPage.test.tsx` | Frontend (Vitest) | [IR-1350](testing/traceability/IR-1350.md) |
| `frontend/src/hooks/useFocusRefresh.test.ts` | Frontend (Vitest) | [IR-1351](testing/traceability/IR-1351.md) |
| `frontend/src/features/discover/DiscoverPage.test.tsx` | Frontend (Vitest) | [IR-1351](testing/traceability/IR-1351.md) |
| `frontend/src/features/audit/AuditLogPage.test.tsx` | Frontend (Vitest) | [IR-1351](testing/traceability/IR-1351.md) |
| `frontend/src/features/review/ReviewAnalyticsPage.test.tsx` | Frontend (Vitest) | [IR-1351](testing/traceability/IR-1351.md) |
| `frontend/src/features/accounts/UserListPage.test.tsx` | Frontend (Vitest) | [IR-1351](testing/traceability/IR-1351.md) |
| `frontend/src/features/profile/PersonProfilePage.test.tsx` | Frontend (Vitest) | [IR-1351](testing/traceability/IR-1351.md) |

### Module 5: Indexing and AI (Thesis-Critical)

#### 3.5.1 Extraction (FR-5.1)

A published paper's PDF is read by the one extractor, Unstructured, with no fallback (ADR-067).

1. User Interface Design

No screen of its own.

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ManuscriptStep (retry), DocumentsTab** frontend/src/features/ | Retry a failed read. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **extract_manuscript_text** backend/apps/documents/tasks.py | Queued on publication (extraction queue). | Celery task |
| **UnstructuredExtractor** backend/apps/ai/extraction/unstructured_client.py | Platform API hi_res; the StructuredExtractor port. | Adapter |
| **shaping_unstructured** backend/apps/ai/extraction/shaping_unstructured.py | Shapes elements into the document IRIS chunks. | Service module |
| **PdfExtraction, ExtractionFigure** backend/apps/documents/models.py | Stored read and figures. | Django model |

**API:** `POST /api/v1/records/<id>/retry-extraction/` · `GET /api/v1/records/<id>/figures/<figure_id>/`

4. Class Diagram

![Figure 112](diagrams/srs-sdd-v3/png/C-5.1-extraction.png)
*Figure 112: Classes: extraction*

5. Sequence Diagrams

![Figure 113](diagrams/srs-sdd-v3/png/Q-5.1-extract.png)
*Figure 113: Sequence Diagram for extract a published manuscript*

6. Schema

![Figure 114](diagrams/srs-sdd-v3/png/E-5.1-extraction.png)
*Figure 114: Database Schema for extraction*

7. Tests

Requirement status **IMPLEMENTED** (FR-M3-01; the Unstructured cutover, IR-988, is PARTIAL), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M3-01](testing/traceability/FR-M3-01.md), [IR-988](testing/traceability/IR-988.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/ai/admission/tests/test_limits.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |
| `backend/apps/ai/admission/tests/test_unstructured_price.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |
| `backend/apps/ai/extraction/tests/test_contract.py` | Backend (pytest) | [FR-M3-01](testing/traceability/FR-M3-01.md) |
| `backend/apps/ai/extraction/tests/test_selection.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |
| `backend/apps/ai/extraction/tests/test_shared_shaping.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |
| `backend/apps/ai/tests/test_figure_descriptions.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |
| `backend/apps/ai/tests/test_reextraction.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |
| `backend/apps/documents/tests/test_offcampus_extraction.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |
| `backend/apps/documents/tests/test_shaped_extraction.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |
| `backend/apps/documents/tests/test_unstructured_admission.py` | Backend (pytest) | [IR-988](testing/traceability/IR-988.md) |

#### 3.5.2 Chunking and Embedding (FR-5.2)

The chunk is the retrievable unit; only changed chunks are re-embedded (ADR-013, ADR-015, ADR-024).

1. User Interface Design

No screen: indexing runs in background workers.

2. ##### Frontend Components

None: this feature has no screen.

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **chunk_extraction** backend/apps/ai/tasks.py | Chunk and swap the ChunkSet (default queue). | Celery task |
| **chunking** backend/apps/ai/chunking/ | labeled-structure-v1; voyage-context-4 token counts. | Service module |
| **embed_chunk_set, indexing** backend/apps/ai/tasks.py, indexing.py | Contextualized Voyage embeddings (embedding queue). | Celery task |
| **ChunkSet, DocumentChunk, ChunkEmbedding, EmbeddingSpace** backend/apps/ai/models/ | Chunks and vectors (HNSW cosine). | Django model |

4. Class Diagram

![Figure 115](diagrams/srs-sdd-v3/png/C-5.2-indexing.png)
*Figure 115: Classes: chunks and vectors*

5. Sequence Diagrams

![Figure 116](diagrams/srs-sdd-v3/png/Q-5.2-index.png)
*Figure 116: Sequence Diagram for chunk and embed*

6. Schema

![Figure 117](diagrams/srs-sdd-v3/png/E-5.2-indexing.png)
*Figure 117: Database Schema for chunks and vectors*

7. Tests

Requirement status **PARTIAL** (FR-M3-03), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M3-03](testing/traceability/FR-M3-03.md), [FR-M3-02](testing/traceability/FR-M3-02.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/ai/answers/tests/test_reasoning.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/chunking/tests/test_token_unit_migration.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/inference/tests/test_profiles.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/providers/tests/test_errors.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/providers/tests/test_llm_contracts.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/providers/tests/test_voyage_adapter.py` | Backend (pytest) | [FR-M3-03](testing/traceability/FR-M3-03.md) |
| `backend/apps/ai/resilience/tests/test_llm.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/resilience/tests/test_retry.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/retrieval/tests/test_degradation_crosses_the_seam.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/tests/test_ask_http.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/tests/test_backfill_and_promotion.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/tests/test_chunk_embedding.py` | Backend (pytest) | [FR-M3-03](testing/traceability/FR-M3-03.md) |
| `backend/apps/ai/tests/test_composition_llm.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/ai/tests/test_indexing_does_not_use_the_gateway.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/documents/tests/test_chunking_is_keyed_on_document_kind.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/documents/tests/test_extraction_task.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `backend/apps/documents/tests/test_manuscript_extraction_task.py` | Backend (pytest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `frontend/src/features/ai/components/ChatMessageBubble.test.tsx` | Frontend (Vitest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |
| `frontend/src/features/ai/components/StreamingMessageBubble.test.tsx` | Frontend (Vitest) | [FR-M3-02](testing/traceability/FR-M3-02.md) |

#### 3.5.3 Disclosure Gate (FR-5.3)

No part of a paper reaches an AI vendor unless it is published, released, IP-released and consented (ADR-052, ADR-054).

1. User Interface Design

See Figure 79 (RDCO's view of a record ready to decide, with its embargo card (local build)).

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **EmbargoCard** frontend/src/features/records/paper-view/EmbargoCard.tsx | Embargo state, date, release. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **disclosure.may_disclose** backend/apps/ai/policy/disclosure.py | One decision with reason codes; every outbound path calls it. | Service module |
| **embargo, ip_release** backend/apps/records/ | Release acts; publishing queues the read. | Service module |
| **iris_authz row policies** backend/apps/ai/grants/, iris_ai migrations | The runtime reads only what the gate and visibility allow. | PostgreSQL row policy |

**API:** `POST /api/v1/records/<id>/embargo-release/` · `POST /api/v1/records/<id>/ip-release/`

4. Class Diagram

See Figure 103 (Classes: IP documents, the IP label and embargo).

5. Sequence Diagrams

![Figure 118](diagrams/srs-sdd-v3/png/Q-5.3-gate.png)
*Figure 118: Sequence Diagram for release an embargo, then publish*

6. Schema

See Figure 105 (Database Schema for IP documents and embargo).

7. Tests

Requirement status **VERIFIED** (IR-1252; IR-882 and IR-791 IMPLEMENTED), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-1252](testing/traceability/IR-1252.md), [IR-882](testing/traceability/IR-882.md), [IR-791](testing/traceability/IR-791.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/ai/policy/tests/test_disclosure_policy.py` | Backend (pytest) | [IR-1252](testing/traceability/IR-1252.md) |
| `backend/apps/ai/policy/tests/test_embargo_rows.py` | Backend (pytest) | [IR-1252](testing/traceability/IR-1252.md) |
| `backend/apps/ai/policy/tests/test_record_adapter.py` | Backend (pytest) | [IR-1252](testing/traceability/IR-1252.md) |
| `backend/apps/ai/tests/test_ai_disclosure_reads_db.py` | Backend (pytest) | [IR-1252](testing/traceability/IR-1252.md) |
| `backend/apps/ai/tests/test_ai_runtime_metadata_db.py` | Backend (pytest) | [IR-1252](testing/traceability/IR-1252.md) |
| `backend/apps/ai/tests/test_ai_runtime_research_db.py` | Backend (pytest) | [IR-1252](testing/traceability/IR-1252.md) |
| `backend/apps/ai/tests/test_embargo_every_way_out.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/documents/tests/test_offcampus_extraction.py` | Backend (pytest) | [IR-1252](testing/traceability/IR-1252.md) |
| `backend/apps/records/test_ai_answer.py` | Backend (pytest) | [IR-791](testing/traceability/IR-791.md) |
| `backend/apps/records/test_capabilities.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/records/test_edit_policy.py` | Backend (pytest) | [IR-791](testing/traceability/IR-791.md) |
| `backend/apps/records/test_embargo.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/records/test_embargo_acts.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/records/test_embargo_migration.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/records/test_load_corpus.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/records/test_mark_corpus_cleared.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/records/test_seed_demo.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/records/tests.py` | Backend (pytest) | [IR-791](testing/traceability/IR-791.md) |
| `backend/apps/reviews/test_decisions.py` | Backend (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `backend/apps/reviews/test_publishing_sends_to_ai.py` | Backend (pytest) | [IR-1252](testing/traceability/IR-1252.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-882](testing/traceability/IR-882.md) |
| `frontend/src/api/records.test.ts` | Frontend (Vitest) | [IR-791](testing/traceability/IR-791.md) |
| `frontend/src/features/publish/PublishDialog.test.tsx` | Frontend (Vitest) | [IR-882](testing/traceability/IR-882.md) |
| `frontend/src/features/publish/draft.test.ts` | Frontend (Vitest) | [IR-882](testing/traceability/IR-882.md) |
| `frontend/src/features/records/paper-view/DecisionDialog.test.tsx` | Frontend (Vitest) | [IR-882](testing/traceability/IR-882.md) |
| `frontend/src/features/records/paper-view/EmbargoCard.test.tsx` | Frontend (Vitest) | [IR-882](testing/traceability/IR-882.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [IR-1252](testing/traceability/IR-1252.md) |

#### 3.5.4 Ask IRIS (FR-5.4)

Questions are answered by the AI runtime from passages the reader may read, streamed and cited (ADR-049).

1. User Interface Design

![Figure 119](diagrams/srs-sdd-v3/screens/S-5.4-ask-iris.png)
*Figure 119: Ask IRIS: the conversation history on the left; it cannot load conversations because the AI runtime is not running locally (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **RAGChatPage, RuntimeReader** frontend/src/features/ai/ | Conversation list, streamed answers, citations. | React page component |
| **runtimeReader** frontend/src/api/runtimeReader.ts | Same-origin edge calls; resume with ?after=N. | API client module |
| **RuntimeReader** frontend/src/features/ai/components/RuntimeReader.tsx | While a run works, shows its progress, never the unchecked draft (IR-1379, which removed the typewriter); a new or reopened answer opens at its first line (IR-1391). | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ReaderSessionGrantView, RuntimeEdgeGrantView** backend/apps/ai/views/grants.py | Reader and edge grants. | DRF APIView |
| **ai/api, ai/runs** ai/ | Runs: submit, status, cancel, retry; worker claim with lease and fence. | FastAPI router / worker |
| **ai/agent, ai/research** ai/ | Bounded tool loop; read-only research tools: `search`, `open_passage`, `read_manuscript`, `resolve_papers`, `count_records`, `list_records`, `recover_turn`, and `paper_details` (IR-1278); three dates and a fixed "recent" (IR-1316). Both of the last rest on proposed ADR-049 amendments. | Runtime module |
| **ask_run, run_event, turn, citation** ai/runs/migrations/*.sql | The iris_ai schema. | SQL table |

**API:** `POST /api/v1/ai/runtime/edge-grant/ (nginx auth_request)` · `/api/v1/ai/runtime/runs, /runs/<id>?after=N, /runs/<id>/cancel, /runs/<id>/retry` · `/api/v1/ai/runtime/conversations/…`

4. Class Diagram

![Figure 120](diagrams/section-d/png/D-21-component-ai-runtime.png)
*Figure 120: Class Diagram for AI runtime classes: ports and adapters (Section D-21)*

5. Sequence Diagrams

![Figure 121](diagrams/srs-sdd-v3/png/Q-5.4-ask.png)
*Figure 121: Sequence Diagram for an Ask IRIS run*

![Figure 122](diagrams/section-d/png/D-18-architecture-ask-iris-flow.png)
*Figure 122: Sequence Diagram for Ask IRIS request flow (Section D-18)*

**Run lifecycle:** submitted → `queued` → claimed by a worker (leased, fenced) → tool loop within Bounds → final draft checked (repaired up to twice if needed) and sources rechecked → Turn and citations committed under the fence → delivered. A page that closes does not cancel the run, and reconnecting replays the journal from the cursor. A run that ended `cancelled`, `expired` or `failed` can be retried as a new linked run with fresh limits. A source replaced during the run stops it with `source_changed` rather than cite stale text. Django's old answer routes (`/ai/ask/`, `/ai/ask/stream/`, `/ai/search/`) answer **410 Gone**.

6. Schema

![Figure 123](diagrams/section-d/png/D-14-erd-iris-ai.png)
*Figure 123: Database Schema for AI runtime schema iris_ai (Section D-14)*

7. Tests

Requirement status **PARTIAL** (FR-M4-01; IR-957, IR-1278, IR-1316), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M4-01](testing/traceability/FR-M4-01.md), [IR-957](testing/traceability/IR-957.md), [IR-1278](testing/traceability/IR-1278.md), [IR-1316](testing/traceability/IR-1316.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/ai/tests/test_ai_runtime_executor_selection_db.py` | Backend (pytest) | [IR-1278](testing/traceability/IR-1278.md) |
| `backend/apps/ai/tests/test_ai_runtime_metadata_db.py` | Backend (pytest) | [IR-1316](testing/traceability/IR-1316.md) |
| `backend/apps/ai/tests/test_ai_runtime_paper_details_contract.py` | Backend (pytest) | [IR-1278](testing/traceability/IR-1278.md) |
| `backend/apps/ai/tests/test_ai_runtime_paper_details_db.py` | Backend (pytest) | [IR-1278](testing/traceability/IR-1278.md) |
| `backend/apps/ai/tests/test_ai_runtime_prompts_contract.py` | Backend (pytest) | [IR-1278](testing/traceability/IR-1278.md) |
| `backend/apps/ai/tests/test_ai_runtime_recent_contract.py` | Backend (pytest) | [IR-1316](testing/traceability/IR-1316.md) |
| `backend/apps/ai/tests/test_ai_runtime_recent_db.py` | Backend (pytest) | [IR-1316](testing/traceability/IR-1316.md) |
| `backend/apps/ai/tests/test_ai_runtime_selection_agent_contract.py` | Backend (pytest) | [IR-1278](testing/traceability/IR-1278.md) |
| `backend/apps/ai/tests/test_ask_http.py` | Backend (pytest) | [FR-M4-01](testing/traceability/FR-M4-01.md) |
| `backend/apps/ai/tests/test_conversations_http.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_django_answer_path_retired.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_embargo_every_way_out.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_figure_description_never_reaches_a_reader.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_inference_tasks_http.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_ir1172_paper_text_exposure_contract.py` | Backend (pytest) | [IR-1278](testing/traceability/IR-1278.md) |
| `backend/apps/ai/tests/test_ir886_hybrid_search_db.py` | Backend (pytest) | [IR-1316](testing/traceability/IR-1316.md) |
| `backend/apps/ai/tests/test_overview_page_citations.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_runtime_reader_e2e.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_runtime_reader_edge.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/records/test_catalogue_facets.py` | Backend (pytest) | [IR-1316](testing/traceability/IR-1316.md) |
| `backend/apps/records/test_discovery_feed.py` | Backend (pytest) | [IR-1316](testing/traceability/IR-1316.md) |
| `backend/apps/records/test_excel_import.py` | Backend (pytest) | [IR-1316](testing/traceability/IR-1316.md) |
| `backend/apps/records/test_fill_test_years.py` | Backend (pytest) | [IR-1316](testing/traceability/IR-1316.md) |
| `ai/tests/test_agent_profile.py` | AI runtime (pytest) | [IR-1278](testing/traceability/IR-1278.md) |
| `ai/tests/test_embedding_provider_contract.py` | AI runtime (pytest) | [IR-1278](testing/traceability/IR-1278.md) |
| `frontend/src/api/ai.test.ts` | Frontend (Vitest) | [IR-957](testing/traceability/IR-957.md) |
| `frontend/src/features/ai/RAGChatPage.runtime.test.tsx` | Frontend (Vitest) | [IR-957](testing/traceability/IR-957.md) |
| `frontend/src/features/records/paper-view/PaperChatDock.test.tsx` | Frontend (Vitest) | [IR-957](testing/traceability/IR-957.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [IR-957](testing/traceability/IR-957.md) |
| `e2e/smoke/forced-states.spec.ts` | Smoke (Playwright) | [IR-957](testing/traceability/IR-957.md) |
| `frontend/src/features/ai/components/RuntimeReader.draft.test.tsx` | Frontend (Vitest) | IR-1379 (no traceability note) |
| `frontend/src/features/ai/components/RuntimeReader.scroll.test.tsx` | Frontend (Vitest) | IR-1391 (no traceability note) |

#### 3.5.5 Paper Chat (FR-5.5)

Ask IRIS with its grant scoped to one record (ADR-049).

1. User Interface Design

See Figure 41 (Paper View: a published paper's Overview; its AI Overview is unavailable because no AI vendor is reached locally (local build)).

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **PaperChatDock, AskIrisFab** frontend/src/features/records/paper-view/ | Chat about this paper. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **grants** backend/apps/ai/grants/ | Grant scoped to one Record. | Service module |

**API:** (as Ask IRIS, with a scoped grant)

4. Class Diagram

See Figure 120 (Class Diagram for AI runtime classes: ports and adapters (Section D-21)).

5. Sequence Diagrams

![Figure 124](diagrams/srs-sdd-v3/png/Q-5.5-paper-chat.png)
*Figure 124: Sequence Diagram for Paper Chat*

6. Schema

See Figure 123 (Database Schema for AI runtime schema iris_ai (Section D-14)).

7. Tests

Requirement status **PARTIAL** (FR-M4-01; IR-957), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M4-01](testing/traceability/FR-M4-01.md), [IR-957](testing/traceability/IR-957.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/ai/tests/test_ask_http.py` | Backend (pytest) | [FR-M4-01](testing/traceability/FR-M4-01.md) |
| `backend/apps/ai/tests/test_conversations_http.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_django_answer_path_retired.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_embargo_every_way_out.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_figure_description_never_reaches_a_reader.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_inference_tasks_http.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_overview_page_citations.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_runtime_reader_e2e.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `backend/apps/ai/tests/test_runtime_reader_edge.py` | Backend (pytest) | [IR-957](testing/traceability/IR-957.md) |
| `frontend/src/api/ai.test.ts` | Frontend (Vitest) | [IR-957](testing/traceability/IR-957.md) |
| `frontend/src/features/ai/RAGChatPage.runtime.test.tsx` | Frontend (Vitest) | [IR-957](testing/traceability/IR-957.md) |
| `frontend/src/features/records/paper-view/PaperChatDock.test.tsx` | Frontend (Vitest) | [IR-957](testing/traceability/IR-957.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [IR-957](testing/traceability/IR-957.md) |
| `e2e/smoke/forced-states.spec.ts` | Smoke (Playwright) | [IR-957](testing/traceability/IR-957.md) |

#### 3.5.6 AI Overview (FR-5.6)

Each indexed paper has a stored, cited summary; reviewers get a brief (ADR-020).

1. User Interface Design

See Figure 41 (Paper View: a published paper's Overview; its AI Overview is unavailable because no AI vendor is reached locally (local build)).

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **PaperAiOverview** frontend/src/features/records/paper-view/PaperAiOverview.tsx | The overview or why it is unavailable. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **overview.service** backend/apps/ai/overview/service.py | Queue and generate the overview. | Service module |
| **generate_record_overview, generate_paper_brief** backend/apps/ai/tasks.py | Embedding queue. | Celery task |
| **RecordOverview, PaperBrief** backend/apps/ai/models/ | Stored outputs. | Django model |

**API:** `GET /api/v1/ai/records/<id>/overview/` · `GET /api/v1/ai/records/<id>/brief/`

4. Class Diagram

![Figure 125](diagrams/srs-sdd-v3/png/C-5.6-overview.png)
*Figure 125: Classes: AI Overview, paper brief and index jobs*

5. Sequence Diagrams

![Figure 126](diagrams/srs-sdd-v3/png/Q-5.6-overview.png)
*Figure 126: Sequence Diagram for the AI Overview*

6. Schema

![Figure 127](diagrams/srs-sdd-v3/png/E-5.6-overview.png)
*Figure 127: Database Schema for overviews, briefs and index jobs*

7. Tests

Requirement status **VERIFIED** (FR-M4-02), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M4-02](testing/traceability/FR-M4-02.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/ai/tests/test_overview_whole_paper.py` | Backend (pytest) | [FR-M4-02](testing/traceability/FR-M4-02.md) |

#### 3.5.7 Degradation When AI Is Unavailable (FR-5.7)

Non-AI features keep working and no answer is ever made up (ADR-008).

1. User Interface Design

See Figure 44 (Paper View, Paper tab: "Request download" for a reader who does not own the paper; the manuscript is a placeholder file (local build)).

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **AI status in RAGChatPage and PaperAiOverview** frontend/src/features/ | Say AI is unavailable. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **AIStatusView** backend/apps/ai/views/chatbot.py | GET /ai/status/: whether AI answers. | DRF APIView |

**API:** `GET /api/v1/ai/status/`

4. Class Diagram

See Figure 120 (Class Diagram for AI runtime classes: ports and adapters (Section D-21)).

5. Sequence Diagrams

![Figure 128](diagrams/srs-sdd-v3/png/Q-5.7-degrade.png)
*Figure 128: Sequence Diagram for when AI is unavailable*

6. Schema

No tables of its own.

7. Tests

Requirement status **IMPLEMENTED** (NFR-R2), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([NFR-R2](testing/traceability/NFR-R2.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/ai/retrieval/tests/test_degradation_crosses_the_seam.py` | Backend (pytest) | [NFR-R2](testing/traceability/NFR-R2.md) |
| `backend/apps/ai/tests/test_ask_http.py` | Backend (pytest) | [NFR-R2](testing/traceability/NFR-R2.md) |

#### 3.5.8 Index Administration (FR-5.8)

Staff can rebuild vectors and read the job log; there is no screen.

1. User Interface Design

No screen: index administration is API-only.

2. ##### Frontend Components

None: this feature has no screen.

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **EmbedRecordView, EmbedAllView, EmbeddingJobListView** backend/apps/ai/views/embedding.py | Re-embed and job log (IsStaff). | DRF APIView |
| **EmbeddingJob** backend/apps/ai/models/ | Job status and error. | Django model |

**API:** `POST /api/v1/ai/embed/<id>/` · `POST /api/v1/ai/embed/all/` · `GET /api/v1/ai/embed/jobs/`

4. Class Diagram

See Figure 125 (Classes: AI Overview, paper brief and index jobs).

5. Sequence Diagrams

![Figure 129](diagrams/srs-sdd-v3/png/Q-5.8-index-admin.png)
*Figure 129: Sequence Diagram for re-embed records*

6. Schema

See Figure 127 (Database Schema for overviews, briefs and index jobs).

7. Tests

Requirement status **VERIFIED** (FR-M8-03), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M8-03](testing/traceability/FR-M8-03.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/ai/tests/test_backfill_and_promotion.py` | Backend (pytest) | [FR-M8-03](testing/traceability/FR-M8-03.md) |
| `backend/apps/ai/tests/test_index_health.py` | Backend (pytest) | [FR-M8-03](testing/traceability/FR-M8-03.md) |

### Module 6: Reader Library and Discovery

#### 3.6.1 Saved Records and Reading Status (FR-6.1)

A reader's library follows the account (ADR-044).

1. User Interface Design

![Figure 130](diagrams/srs-sdd-v3/screens/S-6.1-my-library.png)
*Figure 130: My Library: the count badge, and Waiting on you in the right column (local build)*

![Figure 131](diagrams/srs-sdd-v3/screens/S-6.1b-my-library-empty.png)
*Figure 131: My Library with nothing submitted yet (Adviser) (local build)*

![Figure 132](diagrams/srs-sdd-v3/screens/S-6.1c-reading-history.png)
*Figure 132: My Library: the reading history pop-up, cleared by choice (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **MyLibraryPage, SavedView** frontend/src/features/library/ | Overview, submissions, saved papers, saved calls, download requests. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **library views** backend/apps/library/views.py | Saves, history, positions, preferences. | DRF APIView |
| **SavedRecord, ReadingVisit, ReadingPosition** backend/apps/library/models.py | Owner-only rows. | Django model |

**API:** `/api/v1/library/saves/…` · `/api/v1/library/history/…` · `/api/v1/library/positions/<id>/`

4. Class Diagram

![Figure 133](diagrams/srs-sdd-v3/png/C-6.1-library.png)
*Figure 133: Classes: the reader's library*

5. Sequence Diagrams

![Figure 134](diagrams/srs-sdd-v3/png/Q-6.1-library.png)
*Figure 134: Sequence Diagram for save, file and annotate*

6. Schema

![Figure 135](diagrams/srs-sdd-v3/png/E-6.1-library.png)
*Figure 135: Database Schema for the reader's library*

7. Tests

Requirement status **VERIFIED** (IR-579, IR-756, IR-573, IR-1331), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-579](testing/traceability/IR-579.md), [IR-756](testing/traceability/IR-756.md), [IR-573](testing/traceability/IR-573.md), [IR-1331](testing/traceability/IR-1331.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/test_account_deletion.py` | Backend (pytest) | [IR-756](testing/traceability/IR-756.md) |
| `backend/apps/accounts/test_personal_data_export.py` | Backend (pytest) | [IR-756](testing/traceability/IR-756.md) |
| `backend/apps/library/test_history.py` | Backend (pytest) | [IR-756](testing/traceability/IR-756.md) |
| `backend/apps/library/test_positions.py` | Backend (pytest) | [IR-573](testing/traceability/IR-573.md) |
| `backend/apps/tests/test_access_matrix.py` | Backend (pytest) | [IR-1331](testing/traceability/IR-1331.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-756](testing/traceability/IR-756.md) |
| `frontend/src/features/library/MyLibraryPage.test.tsx` | Frontend (Vitest) | [IR-579](testing/traceability/IR-579.md) |
| `frontend/src/features/records/paper-view/PaperPdfReader.test.tsx` | Frontend (Vitest) | [IR-573](testing/traceability/IR-573.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [IR-756](testing/traceability/IR-756.md) |
| `frontend/src/lib/authStorage.test.ts` | Frontend (Vitest) | [IR-579](testing/traceability/IR-579.md) |
| `frontend/src/router/documentTitle.test.tsx` | Frontend (Vitest) | [IR-1331](testing/traceability/IR-1331.md) |
| `frontend/src/store/history.store.test.ts` | Frontend (Vitest) | [IR-756](testing/traceability/IR-756.md) |
| `e2e/smoke/axe-dialogs.spec.ts` | Smoke (Playwright) | [IR-1331](testing/traceability/IR-1331.md) |
| `e2e/smoke/dialog-coverage.spec.ts` | Smoke (Playwright) | [IR-1331](testing/traceability/IR-1331.md) |
| `e2e/smoke/filter-widths.spec.ts`: "My Library Saved papers: Sort, and a long folder name" | Smoke (Playwright) | IR-904, run on every pull request |

#### 3.6.2 Folders (FR-6.2)

Folders are the reader's alone and never a discovery signal (ADR-070).

1. User Interface Design

See Figure 130 (My Library: the count badge, and Waiting on you in the right column (local build)).

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **MyLibraryPage** frontend/src/features/library/MyLibraryPage.tsx | Folder management. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **folders** backend/apps/library/folders.py | Names, entries, duplicates. | Service module |
| **LibraryFolder, FolderMembership** backend/apps/library/models.py | Folders and their saves. | Django model |

**API:** `/api/v1/library/folders/…`

4. Class Diagram

See Figure 133 (Classes: the reader's library).

5. Sequence Diagrams

See Figure 134 (Sequence Diagram for save, file and annotate).

6. Schema

See Figure 135 (Database Schema for the reader's library).

7. Tests

Requirement status **VERIFIED** (IR-579), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-579](testing/traceability/IR-579.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `frontend/src/features/library/MyLibraryPage.test.tsx` | Frontend (Vitest) | [IR-579](testing/traceability/IR-579.md) |
| `frontend/src/lib/authStorage.test.ts` | Frontend (Vitest) | [IR-579](testing/traceability/IR-579.md) |

#### 3.6.3 Private Notes and Highlights (FR-6.3)

Notes never overwrite silently; highlights are bound to the bytes they were made on (ADR-064, ADR-065, proposed).

1. User Interface Design

No screen of its own.

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **NotesPanel, ReaderHighlights** frontend/src/features/records/paper-view/ | Autosaved notes and highlights. | React component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ReadingNoteView, highlights** backend/apps/library/ | Revision conflicts; stale and withheld highlights. | DRF APIView |
| **ReadingNote, ReadingHighlight** backend/apps/library/models.py | Owner-only rows. | Django model |

**API:** `GET|PUT|DELETE /api/v1/library/notes/<id>/` · `/api/v1/library/highlights/…`

4. Class Diagram

See Figure 133 (Classes: the reader's library).

5. Sequence Diagrams

See Figure 134 (Sequence Diagram for save, file and annotate).

6. Schema

See Figure 135 (Database Schema for the reader's library).

7. Tests

Requirement status **VERIFIED** (IR-580, IR-583, IR-1326), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-580](testing/traceability/IR-580.md), [IR-583](testing/traceability/IR-583.md), [IR-1326](testing/traceability/IR-1326.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/accounts/test_account_deletion.py` | Backend (pytest) | [IR-580](testing/traceability/IR-580.md) |
| `backend/apps/accounts/test_personal_data_export.py` | Backend (pytest) | [IR-580](testing/traceability/IR-580.md) |
| `backend/apps/library/test_highlights.py` | Backend (pytest) | [IR-583](testing/traceability/IR-583.md) |
| `backend/apps/library/test_notes.py` | Backend (pytest) | [IR-580](testing/traceability/IR-580.md) |
| `backend/apps/records/test_manuscript.py` | Backend (pytest) | [IR-583](testing/traceability/IR-583.md) |
| `backend/apps/tests/access/table.py` | Access matrix (pytest) | [IR-580](testing/traceability/IR-580.md) |
| `frontend/src/features/records/paper-view/NotesPanel.test.tsx` | Frontend (Vitest) | [IR-580](testing/traceability/IR-580.md) |
| `frontend/src/features/records/paper-view/PaperPdfReader.test.tsx` | Frontend (Vitest) | [IR-583](testing/traceability/IR-583.md) |
| `frontend/src/features/records/paper-view/PaperViewPage.test.tsx` | Frontend (Vitest) | [IR-580](testing/traceability/IR-580.md) |

#### 3.6.4 Calls & Conferences (FR-6.4)

Calls are listed after RDCO confirms them (ADR-050).

1. User Interface Design

![Figure 136](diagrams/srs-sdd-v3/screens/S-6.4-calls.png)
*Figure 136: Calls & Conferences: one search bar, Filters, and each call on its own card (local build)*

![Figure 137](diagrams/srs-sdd-v3/screens/S-6.4b-call-requests.png)
*Figure 137: Call requests (RDCO) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **CallsAndConferencesPage, CallsFilters, MyCallsPage, OpportunityFormDialog** frontend/src/features/opportunities/ | Browse, save, post. One search bar with one Filters button; the panel holds Type, Area and *Saved only*; each call its own card (IR-1407). | React page component |
| **CallRequestsPage** frontend/src/features/opportunities/CallRequestsPage.tsx | RDCO's queue. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **OpportunityViewSet** backend/apps/opportunities/views.py | create, confirm, reject, remove, save, calendar. | DRF ViewSet action |
| **Opportunity, SavedCall** backend/apps/opportunities/models.py | Calls and saves. | Django model |

**API:** `/api/v1/opportunities/…`

4. Class Diagram

![Figure 138](diagrams/srs-sdd-v3/png/C-6.4-calls.png)
*Figure 138: Classes: Calls & Conferences*

5. Sequence Diagrams

![Figure 139](diagrams/srs-sdd-v3/png/Q-6.4-calls.png)
*Figure 139: Sequence Diagram for post and confirm a call*

6. Schema

![Figure 140](diagrams/srs-sdd-v3/png/E-6.4-calls.png)
*Figure 140: Database Schema for Calls & Conferences*

7. Tests

Requirement status **VERIFIED** (IR-760 to IR-763), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-760](testing/traceability/IR-760.md), [IR-763](testing/traceability/IR-763.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/audit/tests/test_event_types.py` | Backend (pytest) | [IR-763](testing/traceability/IR-763.md) |
| `backend/apps/opportunities/test_call_audit.py` | Backend (pytest) | [IR-763](testing/traceability/IR-763.md) |
| `backend/apps/opportunities/test_call_fields_migration.py` | Backend (pytest) | [IR-760](testing/traceability/IR-760.md) |
| `backend/apps/opportunities/tests.py` | Backend (pytest) | [IR-760](testing/traceability/IR-760.md) |
| `frontend/src/features/opportunities/CallsAndConferencesPage.test.tsx` | Frontend (Vitest) | [IR-760](testing/traceability/IR-760.md) |
| `frontend/src/lib/auditEventGroups.test.ts` | Frontend (Vitest) | [IR-763](testing/traceability/IR-763.md) |
| `e2e/smoke/filter-widths.spec.ts`: "Calls & Conferences: Area" | Smoke (Playwright) | IR-904, run on every pull request |

#### 3.6.5 Personal Discovery (FR-6.5)

Suggestions come from a transparent recipe the reader can see and reset (ADR-062).

1. User Interface Design

See Figure 56 (Discover (local build)).

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **DiscoverPage** frontend/src/features/discover/DiscoverPage.tsx | Sort: Best and For you. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **discovery** backend/apps/records/discovery.py | Interests, feed snapshots, dismissals. | Service module |
| **DiscoveryInterests, DiscoveryDismissal, DiscoveryFeedSnapshot** backend/apps/records/models.py | Account-owned signals. | Django model |

**API:** `GET /api/v1/records/for-you/` · `GET|PUT /api/v1/records/interests/` · `POST /api/v1/records/<id>/not-interested/`

4. Class Diagram

![Figure 141](diagrams/srs-sdd-v3/png/C-6.5-discovery.png)
*Figure 141: Classes: personal discovery*

5. Sequence Diagrams

![Figure 142](diagrams/srs-sdd-v3/png/Q-6.5-discovery.png)
*Figure 142: Sequence Diagram for personal discovery*

6. Schema

![Figure 143](diagrams/srs-sdd-v3/png/E-6.5-discovery.png)
*Figure 143: Database Schema for personal discovery*

7. Tests

Requirement status **VERIFIED** (IR-576), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-576](testing/traceability/IR-576.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_discovery_feed.py` | Backend (pytest) | [IR-576](testing/traceability/IR-576.md) |
| `frontend/src/features/discover/DiscoverPage.test.tsx` | Frontend (Vitest) | [IR-576](testing/traceability/IR-576.md) |

### Module 7: Audit and Administration

#### 3.7.1 Audit Log (FR-7.1)

Every act and its audit row commit together; no role can edit the log (NFR-S5).

1. User Interface Design

![Figure 144](diagrams/srs-sdd-v3/screens/S-7.1-audit-log.png)
*Figure 144: Audit Log (System Admin) (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **AuditLogPage** frontend/src/features/audit/AuditLogPage.tsx | Filters and CSV export. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **audit.workflow** backend/apps/audit/workflow.py | Workflow events written inside each act's transaction. | Service module |
| **AuditEventListView, AuditEventExportView** backend/apps/audit/views.py | Read-only (IsSystemAdmin). | DRF APIView |
| **AuditEvent** backend/apps/audit/models.py | Actor, type, time, target, metadata. | Django model |

**API:** `GET /api/v1/audit/` · `GET /api/v1/audit/export/` · `GET /api/v1/audit/event-types/`

4. Class Diagram

![Figure 145](diagrams/srs-sdd-v3/png/C-7.1-audit.png)
*Figure 145: Classes: audit and administration*

5. Sequence Diagrams

![Figure 146](diagrams/srs-sdd-v3/png/Q-7.1-audit.png)
*Figure 146: Sequence Diagram for write and read audit events*

6. Schema

![Figure 147](diagrams/srs-sdd-v3/png/E-7.1-audit.png)
*Figure 147: Database Schema for audit and settings*

7. Tests

Requirement status **VERIFIED for immutability** (NFR-S5); **PARTIAL for retention** (FR-M8-02), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([NFR-S5](testing/traceability/NFR-S5.md), [FR-M8-02](testing/traceability/FR-M8-02.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/audit/tests/test_immutability.py` | Backend (pytest) | [NFR-S5](testing/traceability/NFR-S5.md) |
| `e2e/smoke/filter-widths.spec.ts`: "Audit log: Event type" | Smoke (Playwright) | IR-904, run on every pull request |
| `e2e/specs/05-discussion-history.spec.ts`: "the System Admin filters the audit log and the CSV export carries every matching row" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.7.2 System Admin and RDCO Consoles (FR-7.2)

The System Admin runs IRIS with no workflow access; RDCO runs the workflow (ADR-051).

1. User Interface Design

![Figure 148](diagrams/srs-sdd-v3/screens/S-7.2a-retention.png)
*Figure 148: Retention (System Admin) (local build)*

![Figure 149](diagrams/srs-sdd-v3/screens/S-7.2b-deletion-requests.png)
*Figure 149: Account deletion requests (System Admin) (local build)*

See Figure 23 (Users page (RDCO) (local build)).

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **Administration pages** frontend/src/features/admin/ | Retention, deletions, reported comments. | React page component |
| **RDCO pages** frontend/src/features/accounts, setup, review | Users, requests, Setup, analytics. | React page component |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **SystemSettingView, RetentionPreviewView** backend/apps/accounts/views.py | Settings and erasure preview (IsSystemAdmin). | DRF APIView |
| **QueueCountsView** backend/apps/records/views_dashboard.py | Live sidebar counts. | DRF APIView |

**API:** `GET|PATCH /api/v1/settings/<key>/` · `GET /api/v1/settings/<key>/erasure-preview/` · `GET /api/v1/dashboard/queue-counts/`

4. Class Diagram

See Figure 145 (Classes: audit and administration).

5. Sequence Diagrams

![Figure 150](diagrams/srs-sdd-v3/png/Q-7.2-consoles.png)
*Figure 150: Sequence Diagram for a System Admin setting*

6. Schema

See Figure 147 (Database Schema for audit and settings).

7. Tests

Requirement status **PARTIAL** (FR-M8-02; IR-795), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([FR-M8-02](testing/traceability/FR-M8-02.md), [IR-795](testing/traceability/IR-795.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/audit/tests/test_immutability.py` | Backend (pytest) | [FR-M8-02](testing/traceability/FR-M8-02.md) |
| `backend/apps/audit/tests/test_retention.py` | Backend (pytest) | [IR-795](testing/traceability/IR-795.md) |
| `backend/apps/audit/tests/test_retention_preview.py` | Backend (pytest) | [IR-795](testing/traceability/IR-795.md) |
| `frontend/src/components/layout/Sidebar.test.tsx` | Frontend (Vitest) | [IR-795](testing/traceability/IR-795.md) |
| `frontend/src/features/admin/RetentionPage.test.tsx` | Frontend (Vitest) | [IR-795](testing/traceability/IR-795.md) |
| `frontend/src/lib/access.test.ts` | Frontend (Vitest) | [IR-795](testing/traceability/IR-795.md) |
| `e2e/smoke/filter-widths.spec.ts`: "Users list (<id>): Role"; "Workflow analytics: Office" | Smoke (Playwright) | IR-904, run on every pull request |
| `e2e/specs/04-coordination.spec.ts`: "the System Admin grants and removes a coordinator, and the grant is what permits assigning" | End-to-end journey (Playwright) | [IR-631 core journeys](testing/CORE_JOURNEYS.md) |

#### 3.7.3 Settings and Help (FR-7.3)

Each person manages their account in one place, with Help inside it.

1. User Interface Design

![Figure 151](diagrams/srs-sdd-v3/screens/S-7.3-settings-help.png)
*Figure 151: Settings: Help, with the guided tours and "Don't show tours again" (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **SettingsPage** frontend/src/features/settings/SettingsPage.tsx | Account & security, privacy & consent, role & access, Help. | React page component |
| **GuidedTour, usePageTour, tourPages, GuidedToursHelp** frontend/src/components/tour/, frontend/src/features/onboarding/ | One table names each tour's page and roles (`tourPages.ts`); `usePageTour` (was `useStudentTour`, IR-1392) runs a tour the first time a person of those roles opens the page; *Don't show tours again*; Help lists each person's own tours, and one started there returns to Help (IR-1342, IR-1349, IR-1384). The highlight's corner is the `rounded-spotlight` token (IR-1344). | React component and hook |
| **Tours of other roles** frontend/src/features/review/reviewerTours.ts, frontend/src/features/admin/staffTours.ts; frontend/src/features/records/paper-view/tour/tourSteps.ts | My Reviews and the Office Console (IR-1393); Setup, Users, Retention and the Audit Log (IR-1394); the Review workspace once per account (IR-1396). | Tour definitions |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **MeView, ChangePasswordView, AiAnswerView** backend/apps/accounts/views.py | Profile, password, AI answer. | DRF APIView |
| **User.tours_seen, User.tours_off, apps/accounts/tours** backend/apps/accounts/ | The tours a person has seen (a closed list of keys, `TOUR_KEYS`, which IR-1392 extended with the other roles' keys and no migration) and the one setting that stops them (migrations `0025_tours_seen` and `0026_tours_off`). Both are in the personal data export. | Django model fields, service module |

**API:** `GET|PATCH /api/v1/users/me/` · `POST /api/v1/auth/password/change/` · `PATCH /api/v1/users/me/ai-answer/` · `POST /api/v1/users/me/tours/<key>/` (idempotent; 400 for an unknown key) · `/api/v1/users/me/tours-off/`

4. Class Diagram

See Figure 26 (Classes: personal data rights).

5. Sequence Diagrams

![Figure 152](diagrams/srs-sdd-v3/png/Q-7.3-settings.png)
*Figure 152: Sequence Diagram for change the AI answer*

6. Schema

See Figure 6 (Database Schema for accounts, notice and recovery).

7. Tests

Requirement status **VERIFIED** (IR-1245), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix rows name ([IR-1245](testing/traceability/IR-1245.md)), each found in the repository at `f48edb0c`, plus the Playwright tests that drive the feature. The guided tours' rows, IR-1342, IR-1344, IR-1349, IR-1384 and IR-1392 to IR-1396 (IMPLEMENTED, no FR- id), are listed here too.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `frontend/src/features/help/HelpGuide.test.tsx` | Frontend (Vitest) | [IR-1245](testing/traceability/IR-1245.md) |
| `frontend/src/features/settings/SettingsPage.test.tsx` | Frontend (Vitest) | [IR-1245](testing/traceability/IR-1245.md) |
| `frontend/src/router/redirects.test.tsx` | Frontend (Vitest) | [IR-1245](testing/traceability/IR-1245.md) |
| `backend/apps/accounts/test_tours.py` | Backend (pytest) | [IR-1342](testing/traceability/IR-1342.md) |
| `backend/apps/accounts/test_tours_off.py` | Backend (pytest) | [IR-1349](testing/traceability/IR-1349.md) |
| `frontend/src/features/onboarding/usePageTour.test.tsx` | Frontend (Vitest) | [IR-1342](testing/traceability/IR-1342.md), [IR-1349](testing/traceability/IR-1349.md), [IR-1392](testing/traceability/IR-1392.md) (renamed from `useStudentTour.test.tsx`) |
| `frontend/src/features/onboarding/GuidedToursHelp.test.tsx` | Frontend (Vitest) | [IR-1349](testing/traceability/IR-1349.md) |
| `frontend/src/features/publish/PublishTour.test.tsx` | Frontend (Vitest) | [IR-1342](testing/traceability/IR-1342.md), [IR-1344](testing/traceability/IR-1344.md) |
| `e2e/smoke/dialog-coverage.spec.ts` | Smoke (Playwright) | [IR-1342](testing/traceability/IR-1342.md) |
| `frontend/src/features/onboarding/tourPages.test.ts` | Frontend (Vitest) | [IR-1392](testing/traceability/IR-1392.md), [IR-1393](testing/traceability/IR-1393.md), [IR-1394](testing/traceability/IR-1394.md), [IR-1396](testing/traceability/IR-1396.md) |
| `frontend/src/features/onboarding/tourRoles.test.tsx` | Frontend (Vitest) | [IR-1392](testing/traceability/IR-1392.md), [IR-1393](testing/traceability/IR-1393.md) |
| `frontend/src/features/review/reviewerTours.test.tsx` | Frontend (Vitest) | [IR-1393](testing/traceability/IR-1393.md) |
| `frontend/src/features/setup/SetupTour.test.tsx` | Frontend (Vitest) | [IR-1394](testing/traceability/IR-1394.md) |
| `frontend/src/features/admin/adminTours.test.tsx` | Frontend (Vitest) | [IR-1394](testing/traceability/IR-1394.md) |
| `frontend/src/features/records/paper-view/ReviewTour.test.tsx` | Frontend (Vitest) | [IR-1396](testing/traceability/IR-1396.md) |

#### 3.7.4 Appearance: Dark Mode (FR-7.4)

Six students asked for dark mode in the validation (SRS v3 Section 2.6). It is built as a preference kept in the browser, applied before the first paint, over semantic theme tokens, so no component names a colour (IR-1371 to IR-1378). The design of 6 December, a field on the account and a choice in Settings, was not built. The palette is proposed in `docs/ui-ux/01-design-system.md`, pending approval (IR-1371).

1. User Interface Design

![Figure 153](diagrams/srs-sdd-v3/screens/S-7.4a-appearance-menu.png)
*Figure 153: The account menu's Appearance choice (local build)*

![Figure 154](diagrams/srs-sdd-v3/screens/S-7.4b-discover-dark.png)
*Figure 154: Discover in the Dark theme (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **theme-v1.js** frontend/public/theme-v1.js | Loaded from `index.html` before the stylesheet: reads `iris_theme_preference` from `localStorage` (default `light`), sets `data-theme` and `color-scheme` on `<html>`, and for `system` follows `prefers-color-scheme` as it changes. A file, not an inline script, because the Content-Security-Policy allows none. | Script |
| **index.css** frontend/src/index.css | The semantic roles (surfaces, text, control outlines, focus, statuses, highlights) as CSS variables, with light values on `:root` and dark values under `[data-theme="dark"]`. | Stylesheet |
| **ui.store** frontend/src/store/ui.store.ts | `themePreference` and `setThemePreference`, which call `theme-v1.js` to apply and keep the choice. | Zustand store |
| **AccountMenu, AppearanceSelector** frontend/src/components/ | *Appearance*: Light, Dark and System as three preview tiles, each a native radio button (IR-1404). | React component |
| **Themed surfaces** frontend/src/components/, frontend/src/features/ | Shared controls, tables, dialogs, menus (IR-1374); Discover, Library and Paper View (IR-1375); authentication and the remaining workspaces (IR-1377). PDF pages and annotation colours stay fixed. | React components |

3. ##### Backend Components

None. The preference is not on the account, and no request carries it.

4. Class Diagram

Not applicable: no model changes.

5. Sequence Diagrams

![Figure 155](diagrams/srs-sdd-v3/png/Q-7.4-appearance.png)
*Figure 155: Sequence Diagram for choose the appearance*

6. Schema

No change.

7. Tests

Requirement status **VERIFIED** (IR-1371, IR-1374, IR-1375, IR-1377; no `FR-` row), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones those rows' notes name and the tests their changes added, each found in the repository at `f48edb0c`. A person checked the screens in Dark on the deployed site on 11 December 2026 (STD-7.4-03, log L-13); the screens of [IR-1378](testing/traceability/IR-1378.md) are in `docs/testing/evidence/IR-1378/`.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `frontend/src/components/ui/surfaceRoles.test.ts` | Frontend (Vitest) | [IR-1371](testing/traceability/IR-1371.md), [IR-1377](testing/traceability/IR-1377.md), [IR-1378](testing/traceability/IR-1378.md) |
| `frontend/src/store/theme.test.ts` | Frontend (Vitest) | [IR-1372](testing/traceability/IR-1372.md), [IR-1378](testing/traceability/IR-1378.md) |
| `frontend/src/test/workspaceThemeAdoption.test.ts` | Frontend (Vitest) | [IR-1377](testing/traceability/IR-1377.md) |
| `frontend/src/components/layout/Sidebar.test.tsx` | Frontend (Vitest) | [IR-1373](testing/traceability/IR-1373.md), [IR-1378](testing/traceability/IR-1378.md) |
| `frontend/src/components/ui/highlightRoles.test.ts` | Frontend (Vitest) | [IR-1374](testing/traceability/IR-1374.md) |
| `frontend/src/components/ui/fieldContrast.test.tsx` | Frontend (Vitest) | [IR-1374](testing/traceability/IR-1374.md) |
| `frontend/src/features/records/paper-view/PaperPdfReader.test.tsx` | Frontend (Vitest) | [IR-1375](testing/traceability/IR-1375.md) |


#### 3.7.5 Research Performance (FR-7.5)

The System Admin reads the institution's research output in counts, without opening any paper or seeing any person ([ADR-051](adr/051-system-admin-account-deletion-and-consent.md) amendment of 2026-12-08, Proposed; IR-1388).

1. User Interface Design

![Figure 156](diagrams/srs-sdd-v3/screens/S-7.5-research-performance.png)
*Figure 156: Research performance (local build)*

2. ##### Frontend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **ResearchPerformancePage** frontend/src/features/admin/ResearchPerformancePage.tsx | `/admin/research-performance`: per college and department, a year filter, published as the default ranking. | React page component |
| **performanceApi** frontend/src/api/performance.ts | The one call. | API client module |

3. ##### Backend Components

| Component Name | Description & Purpose | Component Format |
| :---: | ----- | ----- |
| **performance.research_performance** backend/apps/records/performance.py | Counts published, in review, IP and commercialization flags per college and department, by completion year; a paper counts once toward each owner's department and college; drafts and deleted papers never count. The median days to publish come from the workflow audit log and show only from five measured papers. | Service module |
| **ResearchPerformanceView** backend/apps/records/views.py | System Admin only (`IsSystemAdmin`); 400 for a year that is not a year. | DRF APIView |

**API:** `GET /api/v1/records/performance/?year=`

4. Class Diagram

Not applicable: it reads Records, owners and audit events and stores nothing.

5. Sequence Diagrams

![Figure 157](diagrams/srs-sdd-v3/png/Q-7.5-research-performance.png)
*Figure 157: Sequence Diagram for read research performance*

6. Schema

No change.

7. Tests

Requirement status **VERIFIED** (IR-1388; no `FR-` row), from `TRACEABILITY.md` on 13 December 2026. The tests below are the ones its matrix row names ([IR-1388](testing/traceability/IR-1388.md)), each found in the repository at `f48edb0c`.

| Test | Kind | Recorded in |
| ----- | ----- | ----- |
| `backend/apps/records/test_research_performance.py` | Backend (pytest) | [IR-1388](testing/traceability/IR-1388.md) |
| `frontend/src/features/admin/ResearchPerformancePage.test.tsx` | Frontend (Vitest) | [IR-1388](testing/traceability/IR-1388.md) |
| `frontend/src/components/layout/Sidebar.test.tsx` | Frontend (Vitest) | [IR-1388](testing/traceability/IR-1388.md) |


---

# Annex A: Conformance to IEEE Std 1016-2009

This document is **structured on** IEEE Std 1016-2009, *IEEE Standard for Information Technology — Systems Design — Software Design Descriptions*, because the CIT-U template is. It does not claim certification or full conformance. IEEE lists 1016-2009 as **inactive-reserved** since 2020-03-05: it was withdrawn without a direct successor. The active standard nearest to it is ISO/IEC/IEEE 42010:2022, *Software, systems and enterprise — Architecture description*, which covers the architecture views of Section 2 but not the detailed design of Section 3.

| IEEE 1016-2009 element | Here |
| --- | --- |
| SDD identification and context (5.2) | The cover, Change History and Section 1 |
| Design stakeholders and concerns (5.3, 5.4) | Section 1.1 and the reason given at the start of each feature |
| Design views (5.5): context, composition, logical, dependency, information, interaction, state dynamics | Section 2.1 (architecture, cross-cutting design and data model), each feature's components (composition), class diagram (logical), schema (information), sequence diagrams (interaction), and the record-state figure in SRS v3 Module 3 (state dynamics) |
| Design rationale (5.8) | The ADRs in `docs/adr/`, cited where each decision is used |
| Design languages (5.9) | UML (class and sequence diagrams) and entity-relationship schema extracts |

Part 7, Tests, of each feature is not an IEEE 1016 element; it is kept from v2 to trace each design to the tests that check it.
