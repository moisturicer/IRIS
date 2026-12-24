# IRIS — Intelligent Research & IP System

IRIS is the research and intellectual-property disclosure system of **Cebu Institute of Technology – University (CIT-U)**. It takes a piece of research from draft, through review by an Adviser and the specialist offices, to a published record that anyone signed in can read, cite, save and ask questions about.

It is a four-person capstone thesis with a commercial track. The thesis contribution is the **review workflow**, and **Ask IRIS**, the cited question-answering over the institution's own papers, is thesis-critical too.

**Live:** https://iris-citu.duckdns.org/ · **Decisions:** [`docs/adr/`](docs/adr/README.md) · **Issue tracker:** [Jira project `IR`](https://citiris.atlassian.net/browse/IR) (team only; [public ticket list](docs/jira-tickets.md)) · **Thesis documents:** [IRIS Software Engineering](https://docs.google.com/document/d/11x7HHxNPOQNLI91OU1QJ-aPWFKvK1yDwb4p-PaFHVcE/edit?usp=sharing)

---

## Contents

- [What IRIS does](#what-iris-does)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Repository layout](#repository-layout)
- [Running locally with Docker (recommended)](#running-locally-with-docker-recommended)
- [Running without Docker](#running-without-docker)
- [Ask IRIS and the AI services](#ask-iris-and-the-ai-services)
- [Configuration](#configuration)
- [Tests](#tests)
- [Contributing](#contributing)
- [Deployment](#deployment)
- [Documentation](#documentation)

---

## What IRIS does

### Who uses it

| Role | What they do |
| --- | --- |
| **Student** | Writes up a Proposal, Thesis / Research or Project, publishes it through the Publish dialog, and answers reviewers' comments and document requests. |
| **Adviser** | Reviews their advisees' work first. Accepts or rejects a Proposal; sends a Thesis / Research or Project to the offices it needs, or straight to RDCO, or rejects it. Advisers can author research of their own. |
| **Office reviewers** | **ITSO** (intellectual property and patents), **IERC** (ethics) and **KTTO / TBI** (commercialization) each review what is sent to them, and clear it or ask for changes. **RDCO** (the research office, which also runs the system) reviews last, once every office has cleared, and publishes, keeps unlisted or rejects the paper. Each office has members, who claim work from the office's pool, and coordinators, who assign it. |
| **System Admin** | Manages staff accounts and system settings. |
| **Everyone signed in** | Searches and reads the published catalogue (Discover), saves papers to My Library, browses Calls & Conferences, and asks Ask IRIS questions. |

New accounts ask for their role when they sign up. RDCO approves Student and Adviser requests on its **Role requests** page; staff accounts are given by the System Admin.

### The review workflow

```text
Draft ──► Adviser review ──► the offices it needs ──────► RDCO, last ──► published
              │              (ITSO · IERC · KTTO / TBI,    (once every     or unlisted
              │               in parallel)                  office cleared)
              │                     │
              │   or straight to RDCO, when no office needs to see it
              ▼                     ▼
       changes requested ◄──────────┘
              │
              ▼
   the author submits a new version
   → only the office that asked reviews it again; the others' clearances are kept
```

A Proposal ends with its Adviser. An office finishes its review by clearing the paper or asking for changes; its review stays open until it clears ([ADR-078](docs/adr/078-adviser-routes-to-offices-rdco-reviews-last.md)).

- **Type-differentiated routing.** What a paper needs depends on its record type: Proposal, Thesis / Research or Project.
- **Parallel multi-office clearance.** The offices review at the same time, not one after another.
- **Clearance-aware resubmission.** When one office asks for changes, only that office reviews the new version; the clearances the others already gave are kept.
- **Document requests.** A reviewer can ask the authors for a specific document, with a Template, and the request is sent when they finish their review.
- **Embargo and disclosure.** A paper can be embargoed, and nothing embargoed is shown to readers or sent to an AI provider.
- **Audit.** Every workflow act writes an audit event.

### Other features

- **Discover:** search and filter the published catalogue; each paper has its own reader with a PDF viewer.
- **Ask IRIS and Paper Chat:** questions answered from passages of the institution's own papers. Each citation opens the paper at the cited page. See [Ask IRIS and the AI services](#ask-iris-and-the-ai-services).
- **My Library:** saved papers, folders and saved calls.
- **Calls & Conferences:** calls for papers posted by RDCO and Advisers.
- **Notifications** in the app and by email, with **live updates** while a page is open.
- **Analytics** for RDCO, and guided **tours** of the main pages.

---

## Architecture

```text
             browser
                │ HTTPS
        ┌───────▼────────┐
        │     Caddy      │  TLS (production only)
        └───────┬────────┘
        ┌───────▼────────┐
        │     nginx      │  serves the React app; routes /api and the Ask IRIS edge
        └──┬──────────┬──┘
           │          │ /api/v1/ai/runtime/…
  ┌────────▼──────┐  ┌▼──────────────────┐
  │ Django + DRF  │  │ AI runtime        │  FastAPI gateway + run workers
  │ (ASGI)        │  │ (ai/)             │  answers Ask IRIS and Paper Chat
  └──┬────────┬───┘  └──┬───────────┬────┘
     │        │         │           │
┌────▼──────┐ │   ┌─────▼──────┐ ┌──▼──────────────────────────┐
│PostgreSQL │◄┼───┤   Redis    │ │ outside providers:          │
│+ pgvector │ │   └─────▲──────┘ │ Voyage, Unstructured, an    │
└───────────┘ │         │        │ OpenAI-compatible chat model│
       ┌──────▼─────────┴────┐   └─────────────────────────────┘
       │   Celery workers    │  default · extraction · embedding · beat
       └─────────────────────┘
```

- **Django** owns the data, the workflow, permissions and visibility. One rule decides who may read a record, and it is used everywhere, including AI retrieval, so a citation can never point at a paper the reader may not open.
- **The AI runtime** (`ai/`) answers Ask IRIS. It has no public port and authenticates to Django. It reads the database only through restricted PostgreSQL roles and only what the reader may read ([ADR-014](docs/adr/014-ai-gateway-as-a-service.md), [ADR-049](docs/adr/049-dedicated-ai-runtime-and-local-research.md)).
- **Celery workers** extract text from uploaded PDFs, split it into chunks, embed it, and send reminders. Each kind of work has its own queue.
- **Uploads** are scanned for malware (ClamAV) before they are stored, in production, and served only through Django's permission checks.

---

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, TypeScript 5, Vite, Tailwind CSS 3, React Router 7, Zustand, React Hook Form + Zod, TanStack Table, Axios |
| Backend | Python 3.12, Django 5.2, Django REST Framework, SimpleJWT, Celery 5, django-axes |
| Database | PostgreSQL 16 with pgvector (HNSW indexes) |
| Queue and cache | Redis 7 |
| AI runtime | Python 3.11, FastAPI, asyncpg, httpx |
| AI providers | Unstructured (PDF extraction), Voyage `voyage-context-4` (embedding and reranking), any OpenAI-compatible chat model (OpenRouter by default) |
| Serving | Gunicorn with Uvicorn workers (ASGI), nginx, Caddy for HTTPS |
| Infrastructure | Docker Compose, one AWS EC2 instance |
| Tests | pytest, Vitest + Testing Library + axe-core, Playwright |

---

## Repository layout

```text
IRIS/
├── backend/                 Django project
│   ├── apps/
│   │   ├── accounts/        users, roles, role requests, colleges and departments
│   │   ├── records/         research records, workflow state, embargo
│   │   ├── reviews/         Adviser review, office pools, clearances, comments
│   │   ├── documents/       uploads, document slots and requests, IP document status
│   │   ├── notifications/   in-app and email notifications
│   │   ├── live/            live updates to open pages
│   │   ├── audit/           audit events
│   │   ├── library/         saved papers and folders
│   │   ├── opportunities/   Calls & Conferences
│   │   ├── publication/     processing work for published papers
│   │   ├── ai/              extraction, chunking, embedding, reader grants, AI Overview
│   │   └── tests/           cross-app tests (the access matrix)
│   ├── config/settings/     base, development, production
│   └── core/                shared permissions, enums, utilities
├── ai/                      AI runtime: gateway, run workers, research agent and tools
├── frontend/                React app (src/features, src/components, src/api, …)
├── e2e/                     Playwright: smoke tests and core journeys
├── contracts/               recorded API response contracts
├── deploy/                  Caddyfile, AWS template, server bootstrap
├── scripts/                 setup_env.py, deploy.sh and helpers
└── docs/                    ADRs, engineering process, testing, security, evaluation
```

---

## Running locally with Docker (recommended)

This starts everything the app needs: PostgreSQL, Redis, Django, the Celery workers, the frontend and the AI runtime.

**Needs:** Docker with Docker Compose, Python 3 (for the setup script) and Git.

```bash
# 1. Create the environment files. Never overwrites a file that exists; on a
#    fresh checkout it generates a SECRET_KEY, a database password and the
#    recovery secrets Django refuses to start without.
python scripts/setup_env.py

# 2. The AI runtime reads ai/.env; Compose stops without it.
cp ai/.env.example ai/.env

# 3. Build and start. A one-off `migrate` service applies the migrations
#    before Django and the workers start.
docker compose up --build

# 4. In another terminal: demo accounts, papers in every workflow state, and
#    published papers for Discover.
docker compose exec backend python manage.py seed_demo
```

Then open **http://localhost:8080**. Also published: the Vite dev server at http://localhost:5173 and Django at http://localhost:8000.

**Demo logins** (password `IrisDemo123!` for all):

| Account | Role |
| --- | --- |
| `student@iris.test` | Student |
| `adviser@iris.test` | Adviser |
| `rdco@iris.test`, `itso@iris.test`, `ierc@iris.test`, `ktto@iris.test` | Office members |
| `rdco.coordinator@iris.test`, `itso.coordinator@iris.test`, `ierc.coordinator@iris.test`, `ktto.coordinator@iris.test` | Office coordinators |
| `admin@iris.test` | System Admin (also a Django superuser) |

`seed_demo` refuses to run with `DEBUG` off. It can be run again; it resets the demo passwords and leaves existing records alone.

Useful commands:

```bash
docker compose logs -f backend          # follow one service
docker compose logs migrate             # what the migration run said
docker compose down                     # stop (add -v to delete the database too)
docker compose --profile scan up        # also start ClamAV, to scan uploads locally
```

Without vendor keys the app works, except that uploaded PDFs are not read: extraction needs `UNSTRUCTURED_PLATFORM_API_KEY`, and with `DEBUG` on each read fails as unavailable instead of stopping Django.

---

## Running without Docker

**Needs:** Python 3.12, Node.js 20.19 or newer (CI uses 24), PostgreSQL 16 with the `pgvector` extension, and Redis.

**1. Environment and database**

```bash
python scripts/setup_env.py      # writes backend/.env and prints the SQL for step 2
```

Create the database user and database it printed, for example in `psql`:

```sql
CREATE USER <db_user> WITH PASSWORD '<db_password>' CREATEDB;  -- CREATEDB lets the test suite build its databases
CREATE DATABASE <db_name> OWNER <db_user>;
```

**2. Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate              # Windows: venv\Scripts\activate
pip install -r requirements/development.txt
python manage.py migrate
python manage.py seed_demo            # the demo logins above
python manage.py runserver            # http://localhost:8000
```

**3. Workers** (each in its own terminal, from `backend/` with the venv active). Uploaded PDFs are extracted, chunked and embedded only by these:

```bash
celery -A config worker -Q default,extraction,embedding -l info
celery -A config beat -l info         # review-deadline and embargo reminders
```

**4. Frontend**

```bash
cd frontend
npm install
npm run dev                           # http://localhost:5173
```

Vite sends `/api` to Django. Ask IRIS's requests go through the nginx edge at `VITE_RUNTIME_PROXY_TARGET` (default `http://localhost:8080`), so Ask IRIS needs the Docker `edge` and AI services running.

To judge speed or appearance, use the production build instead of the dev server: `npm run preview:local` serves it at http://localhost:4173 against the local stack.

---

## Ask IRIS and the AI services

Ask IRIS is answered by the **AI runtime** in `ai/`, not by Django. It needs:

1. **Keys and limits in `ai/.env`.** `ai/.env.example` lists every setting with a working value except the secrets:
   - the chat model endpoint and key (`AGENT_LLM_*`);
   - `VOYAGE_API_KEY`;
   - the `RUNS_*` limits;
   - the spending limits (`AI_ADMISSION_*`), which have no defaults: an unset limit refuses all paid work.
2. **The restricted database roles and the AI schema**, after `manage.py migrate`:
   ```bash
   docker compose exec backend python manage.py provision_research_roles
   python -m ai.runs.migrate      # from the repo root, as RUNS_MIGRATION_DATABASE_URL
   ```
   `provision_research_roles` needs a database login that may create roles; the Compose database user can. `RUNS_MIGRATION_DATABASE_URL` is a maintenance login given only to `ai.runs.migrate`; it never goes in `ai/.env`. In production, the `ai-migrate` service runs this step on every start.
3. **Papers it may read.** Only papers whose embargo is released and whose authors consented are ever extracted, embedded or sent to a provider ([ADR-052](docs/adr/052-each-paper-states-its-embargo-and-a-person-ends-it.md)). `seed_demo` releases most of its papers. `manage.py load_corpus` and `mark_corpus_cleared` load and release test papers.

Indexing costs money, so check before running it:

```bash
python manage.py backfill_embeddings --dry-run   # records, chunks, tokens and an approximate cost
python manage.py provider_campaign               # spending so far against the limit
```

[`CLAUDE.md`](CLAUDE.md) lists every AI management command with what it costs and when it was last verified. [`docs/evaluation/README.md`](docs/evaluation/README.md) covers the evaluation sets and harnesses.

---

## Configuration

All configuration comes from environment variables. Each `.env.example` lists every variable with a comment and holds no real value. The real `.env` files are gitignored; never commit one.

| File | Read by | Holds |
| --- | --- | --- |
| [`.env.example`](.env.example) | Docker Compose | database credentials, the gateway's shared secret; in production also the domain, Redis password and proxy settings |
| [`backend/.env.example`](backend/.env.example) | Django and Celery | see below |
| [`ai/.env.example`](ai/.env.example) | AI runtime | service secret, database and Redis URLs, `RUNS_*` limits, `RUNS_AGENT_*` and `AGENT_LLM_*` model settings, `VOYAGE_API_KEY`, `AI_ADMISSION_*` limits |

The main groups in `backend/.env`:

| Group | Variables |
| --- | --- |
| Required (Django will not start without them) | `SECRET_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `RECOVERY_COUNTER_HMAC_KEY`, `RECOVERY_MAIL_ENCRYPTION_KEY` |
| Also required in production | `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `TRUSTED_PROXY_COUNT`, `REGISTRATION_EMAIL_DOMAINS`, `UNSTRUCTURED_PLATFORM_API_KEY`, `MALWARE_SCAN_HOST` |
| Database, queue and cache | `DB_HOST`, `DB_PORT`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `REDIS_URL`, `REDIS_CACHE_URL` |
| General | `DEBUG`, `FRONTEND_URL`, `SESSION_IDLE_TIMEOUT_MINUTES`, `AXES_*`, `API_THROTTLE_*`, `MALWARE_SCAN` |
| Email | `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` |
| Extraction | `EXTRACTION_BACKEND`, `UNSTRUCTURED_*` |
| Embedding and AI | `VOYAGE_*`, `LLM_*`, `AI_GATEWAY_SERVICE_SECRET`, `AI_PROVIDER_ADMISSION`, `AI_ADMISSION_*` |

A required value that is missing stops the app at startup instead of falling back to a default.

---

## Tests

```bash
# Backend (needs PostgreSQL; tests that need it are skipped when it is not running)
cd backend
python -m pytest -n 4 -q          # full suite, 4 workers, one database each
python -m pytest -m "not slow"    # skip the migration tests locally; CI runs everything
python manage.py check

# Frontend
cd frontend
npm run lint
npm test                          # Vitest + Testing Library + axe-core
npm run test:changed              # every test affected by your changes; run before pushing
npm run build                     # type-check and build

# Smoke tests (built app, mocked API; needs `npm run build` in frontend first)
cd e2e
npm ci && npx playwright install chromium
npm run test:smoke
```

- Only one backend test run can use a PostgreSQL server at a time; a second exits at once.
- Tests never read vendor keys from your `.env`, so they cannot spend money.
- Frontend tests find elements by role and accessible name, not by class or test id.
- CI (`.github/workflows/ci.yml`) runs the backend and frontend suites on every pull request and push to `main`; `frontend-smoke.yml` runs the smoke tests on every pull request.
- The core journeys in `e2e/specs/` run against a full production-mode stack, started by hand or on a schedule; see [`e2e/README.md`](e2e/README.md).

---

## Contributing

Every change starts from a Jira issue in project `IR`, and the issue key ties it together:

| | Convention | Example |
| --- | --- | --- |
| Branch | `<type>/IR-XXX-short-description`, cut from `main` | `feature/IR-124-rag-retrieval` |
| Commit | Conventional Commits, key as scope | `feat(IR-124): implement RAG retrieval` |
| Pull request | `IR-XXX Title`, into `main` | `IR-124 Implement RAG retrieval` |

Types: `feature`, `fix`, `refactor`, `test`, `docs`, `chore`.

- **Before starting:** read the issue and its acceptance criteria, and plan anything bigger than a small fix.
- **Tests:** add or update tests with the code. Never change a test just to make it pass; if a test is wrong, fix it on purpose and say so in the PR.
- **Migrations:** every model change ships with a migration, tested against a realistic database, not only an empty one.
- **Traceability:** a change that implements or alters a requirement adds `docs/testing/traceability/IR-XXX.md` and its row in [`TRACEABILITY.md`](docs/testing/TRACEABILITY.md).
- **Decisions:** a design decision is written as an ADR in [`docs/adr/`](docs/adr/README.md).
- **Security:**
  - Never commit secrets.
  - Never widen CORS.
  - Every endpoint checks object-level permissions.
  - Every file is served through Django's permission layer.
- **Done:** a change is Done only when it is reviewed, approved, merged and backed by evidence, per [`DEFINITION_OF_DONE.md`](docs/engineering/DEFINITION_OF_DONE.md) §4. Writing the code is not enough.

The full process is in [`docs/engineering/SDLC.md`](docs/engineering/SDLC.md); review standards are in [`CODING_STANDARDS.md`](docs/engineering/CODING_STANDARDS.md).

---

## Deployment

Production runs `docker-compose.prod.yml` on one AWS EC2 instance (Ubuntu 24.04) at **https://iris-citu.duckdns.org/**.

- **Caddy** handles TLS 1.2/1.3 ([ADR-057](docs/adr/057-caddy-terminates-tls.md)) and is the only published service; nginx, Django, the AI runtime and the workers are reachable only inside Docker.
- Migrations run in one-off `migrate` and `ai-migrate` services before anything else starts.
- The server template, `deploy/bootstrap_server.sh` and the update script `scripts/deploy.sh` are described in [`deploy/README.md`](deploy/README.md).

---

## Documentation

When these sources disagree, the higher one wins and the lower one is corrected:

1. [`docs/adr/`](docs/adr/README.md): requirements, design and decisions
2. [`docs/engineering/`](docs/engineering/): how the team builds, tests, reviews and releases
3. the code and tests: what actually happens
4. [Jira](https://citiris.atlassian.net/browse/IR): planning and tracking only, never requirements

| Guide | What it covers |
| --- | --- |
| [Documentation hub](docs/README.md) | Index of what is authoritative and what is kept only for the record |
| [Architecture decisions](docs/adr/README.md) | Every ADR, with its status |
| [SDLC](docs/engineering/SDLC.md) | Branching, commits, PRs, review, release |
| [Definition of Done](docs/engineering/DEFINITION_OF_DONE.md) | When a change counts as Done |
| [Coding standards](docs/engineering/CODING_STANDARDS.md) | What review checks that tools cannot |
| [Development guide](docs/engineering/DEVELOPMENT.md) | Detailed setup, demo data, Celery, troubleshooting |
| [Security](docs/security/SECURITY.md) | Threat model and controls |
| [Test plan](docs/testing/TEST_PLAN.md) | Test levels and evidence |
| [Traceability](docs/testing/TRACEABILITY.md) | Each requirement's status, code, tests and evidence |
| [Software test document](docs/STD-v3.md) | Test cases and results for the thesis |
| [Evaluation](docs/evaluation/README.md) | Retrieval and answer-quality evaluation |
| [Deployment](deploy/README.md) | Server setup and updates |
| [Changelog](CHANGELOG.md) | Version history |
| [Jira project `IR`](https://citiris.atlassian.net/browse/IR) | The backlog and board; needs a Jira account |
| [Jira tickets](docs/jira-tickets.md) | Every ticket's title, type and status, for readers without a Jira account |
| [IRIS Software Engineering](https://docs.google.com/document/d/11x7HHxNPOQNLI91OU1QJ-aPWFKvK1yDwb4p-PaFHVcE/edit?usp=sharing) (Google Doc) | The team's software engineering documents for the thesis |

`docs/SRS.md` and `docs/SDD.md` are frozen thesis deliverables (2026-09-03). They are not maintained and are not an authority for engineering work.
