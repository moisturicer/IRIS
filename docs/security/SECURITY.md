# Security

**Purpose.** How IRIS protects institutional research and IP data, and what is still open.
**Owns.** Authentication, authorization, file access, API security, secrets, boundaries, external AI, privacy, audit, dependencies, and the open risk list.
**Does not own.** The authorization decision ([ADR-009](../adr/009-authorization-model.md)) · the threat model and ASVS checklist ([IR-617](https://citiris.atlassian.net/browse/IR-617)) · process ([`../engineering/SDLC.md`](../engineering/SDLC.md)).
**Authority.** Authoritative for security posture and known defects.
**Update when.** A control changes, a defect is found or closed, or a boundary moves.
**Checked against.** `main` on 2026-11-02. Every statement about behaviour below was read from the code that day.

> **A separate risk register is not maintained.** §11 is the register, and §12 lists what has closed.

---

## 1 · What is being protected

Unpublished research, IP disclosures before filing, ethics submissions, and personal data of students, advisers and reviewers. **A disclosure leak before filing can destroy patentability**, so the consequence is legal and irreversible, not only reputational.

Under RA 10173 (Data Privacy Act), personal data in submissions and consent records is in scope.

**Every kind of sensitive data, where it lives, who reads it and where it goes** is listed in [`DATA_INVENTORY.md`](DATA_INVENTORY.md) ([IR-824](https://citiris.atlassian.net/browse/IR-824)).

---

## 2 · Authentication

JWT through SimpleJWT, with rotation and blacklist after rotation.

| Control | How it works today |
|---|---|
| Access token | 30 minutes by default |
| Refresh token | 7 days by default, counted from the last refresh: rotation gives each new token a fresh 7 days (simplejwt `set_exp`), so this is not an absolute limit on a session; the 30-minute inactivity rule ends sessions long before it (ADR-072 §Context). Used once, then blacklisted. Kept only in the `iris_refresh` cookie: `HttpOnly`, `Secure`, `SameSite=Strict`, path `/api/v1/auth/`, never in a response body or the browser's own storage; the access token lives in memory only ([ADR-072](../adr/072-stay-signed-in-with-a-secure-cookie.md), [IR-1222](https://citiris.atlassian.net/browse/IR-1222)) |
| Refresh in the client | `refreshOnce` shares one refresh between concurrent 401s, and the new pair goes through `setTokens` (`frontend/src/api/client.ts`) |
| Inactivity | A session idle for 30 minutes is ended on the server for good, and polling doesn't count as activity ([IR-166](https://citiris.atlassian.net/browse/IR-166), `apps/accounts/sessions.py`). A "Keep me signed in" session is exempt (below) |
| Keep me signed in | Off by default on the sign-in form. Ticked, the cookie survives a browser restart and the session lasts 30 days from sign-in (`REMEMBERED_SESSION_DAYS`), outside the inactivity rule, then ends with `session_expired` ([ADR-072](../adr/072-stay-signed-in-with-a-secure-cookie.md)) |
| Refresh and logout | Read the token from its cookie only, and refuse a request without `X-IRIS-Auth: 1` or from an `Origin` outside `CORS_ALLOWED_ORIGINS` (ADR-072 decision 5). Tabs refresh one at a time under a Web Lock, so rotation never signs one out (decision 6) |
| Failed sign-ins | **Switched off by default for now** ([IR-865](https://citiris.atlassian.net/browse/IR-865)); `AXES_ENABLED=True` turns it on. When on, `django-axes` locks a username and client address pair after 3 failures for 10 minutes by default, answering 429 with `unlock_at`. The address comes from `TRUSTED_PROXY_COUNT`, so it is the real client behind nginx ([IR-656](https://citiris.atlassian.net/browse/IR-656)) |
| Manual lock | `User.is_locked`, set by an administrator. It never lifts on its own and ends the person's sessions at once ([IR-644](https://citiris.atlassian.net/browse/IR-644)) |
| Password change or reset | Ends every session and revokes unused reset links. API passwords meet `AUTH_PASSWORD_VALIDATORS` ([IR-644](https://citiris.atlassian.net/browse/IR-644)) |
| Session revoke | An administrator's revoke ends the session, so its access token stops working on the next request ([IR-657](https://citiris.atlassian.net/browse/IR-657)) |
| Rate limits | Each budget has a per-minute burst, whose refusal clears in under a minute, and a daily backstop ([IR-999](https://citiris.atlassian.net/browse/IR-999)). By default, per client address: sign-in 120/minute and 3000/day, registration 60/minute and 750/day ([IR-661](https://citiris.atlassian.net/browse/IR-661)), other signed-out requests 180/minute and 30000/day. Per signed-in person: 180/minute and 75000/day, Ask IRIS 15/minute and 750/day |
| Password recovery | Self-service by email, [ADR-045](../adr/045-account-recovery-contract.md) ([IR-642](https://citiris.atlassian.net/browse/IR-642)) |
| Registration | Accepts any email domain. **Open:** [IR-660](https://citiris.atlassian.net/browse/IR-660) |
| Sign-in audit | Refused sign-ins of locked or unverified accounts, lockouts, registration and activation leave no audit row. **Open:** [IR-659](https://citiris.atlassian.net/browse/IR-659) |
| SSO and MFA | **Deliberately deferred**, not a gap: they need CIT-U IT to provide an identity provider ([IR-652](https://citiris.atlassian.net/browse/IR-652)) |

---

## 3 · Authorization

Governed by [ADR-009](../adr/009-authorization-model.md).

- **Record visibility** is one predicate, `Record.objects.visible_to(user)`, applied on every `RecordViewSet` action and inside RAG retrieval. A refused record answers 404, the same as a missing one ([IR-153](https://citiris.atlassian.net/browse/IR-153)).
- **Document endpoints** resolve their record through `authorize_record_documents()` ([IR-153](https://citiris.atlassian.net/browse/IR-153)).
- **Authorization reads the application role only.** The `is_staff` bypass is gone ([IR-165](https://citiris.atlassian.net/browse/IR-165)).
- **The route matrix** in `apps/tests/access/` declares every URLconf route, with no pending exemption ([IR-615](https://citiris.atlassian.net/browse/IR-615), [IR-616](https://citiris.atlassian.net/browse/IR-616)).
- **`apps/storage`** and its unauthorized endpoints were deleted ([IR-62](https://citiris.atlassian.net/browse/IR-62)).

### Who holds administrator powers

[ADR-051](../adr/051-system-admin-account-deletion-and-consent.md) splits them between two roles ([IR-781](https://citiris.atlassian.net/browse/IR-781), `core/permissions.py`):

| Power | Who |
|---|---|
| The Users page, and giving Student or Adviser to someone outside the offices | RDCO or the System Admin (`IsAccountAdmin`) |
| Locks, sessions and role requests | RDCO (`IsAdmin`) |
| Office roles, the coordinator flag, system settings and the Audit Log | The System Admin (`IsSystemAdmin`) |
| Giving or removing the System Admin role | A Django superuser, in Django's admin site only |

The System Admin holds no workflow access. No API act changes a System Admin's account: RDCO can't edit, lock or unlock one, or revoke its sessions, so a compromised System Admin is stopped in Django's admin site. The role can't be held together with `is_staff` or `is_superuser`.

Django's admin site is separate. It is guarded by Django's own `is_staff` flag, and §7 describes its exposure.

---

## 4 · File and document access

Files are served only through Django views that authorize the reader and write a `DOWNLOAD` audit event: `RecordUploadDownloadView`, `RecordFileDownloadView` and `RecordFileDownloadAllView`. There is no public `/media/` route in nginx, in the production web container or in Django ([IR-152](https://citiris.atlassian.net/browse/IR-152)).

If download throughput ever matters, the answer is `X-Accel-Redirect`, where nginx serves the bytes and Django still authorizes. It is never a public alias.

- **Uploads:** a file is accepted only if it opens as a PDF with at least one page ([IR-665](https://citiris.atlassian.net/browse/IR-665)). Every upload is scanned for known malware by ClamAV before it is stored, and refused if flagged or if the scanner is down ([ADR-074](../adr/074-uploads-scanned-for-malware.md), [IR-666](https://citiris.atlassian.net/browse/IR-666)). The scanner restarts itself when clamd dies or hasn't answered for 5 minutes, and refuses uploads until it is back ([IR-1363](https://citiris.atlassian.net/browse/IR-1363)). ClamAV finds known malware only.
- **Manuscript downloads:** an approved request becomes a time-limited grant, 30 days by default, used while signed in. No link is emailed ([IR-675](https://citiris.atlassian.net/browse/IR-675)).
- **Downloaded copies:** each carries a footer naming the downloader, a diagonal "CIT-U" background and matching PDF metadata ([IR-676](https://citiris.atlassian.net/browse/IR-676)).

---

## 5 · API security

- Endpoints require authentication except those a signed-out person needs, such as login, registration, activation and recovery. Each route's rule is declared in the matrix (§3).
- 404 and 403 must be indistinguishable for a record the user may not see, because a 403 confirms the record exists.
- Result counts must be computed after visibility filtering.
- Responses carry Referrer-Policy, nosniff and X-Frame-Options ([IR-663](https://citiris.atlassian.net/browse/IR-663)). **The Content-Security-Policy is enforced in production** on both nginx and Django ([IR-823](https://citiris.atlassian.net/browse/IR-823)), after `e2e/specs/08-csp-walkthrough.spec.ts` walked 66 screens, as a student, an Adviser with a paper in review, RDCO, ITSO, IERC and KTTO members, an office coordinator, the System Admin, signed out, and the Django admin, with no violation. Development only reports, because the debug toolbar and DRF's browsable API carry inline code.
- Production trusts the proxy's scheme header and redirects to HTTPS without a loop ([IR-662](https://citiris.atlassian.net/browse/IR-662)).

---

## 6 · Secrets and configuration

- `SECRET_KEY` and the database credentials are required, and Django refuses to start without them ([IR-154](https://citiris.atlassian.net/browse/IR-154)).
- Production also requires `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` and `TRUSTED_PROXY_COUNT`, and `config/settings/validation.py` refuses `DEBUG`, a `*` host or allow-all CORS ([IR-154](https://citiris.atlassian.net/browse/IR-154)).
- System settings are read and changed only by administrators, and each change writes an audit event ([IR-667](https://citiris.atlassian.net/browse/IR-667)).
- `backend/.env.example` documents the keys and holds no real values.
- CI's `Security` job runs gitleaks, `pip-audit`, `npm audit`, bandit and semgrep under a high/critical gate with a reviewed allowlist, `security/allowlist.yml` ([IR-613](https://citiris.atlassian.net/browse/IR-613), [IR-614](https://citiris.atlassian.net/browse/IR-614), [IR-633](https://citiris.atlassian.net/browse/IR-633)).

---

## 7 · Boundaries

**Production** (`docker-compose.prod.yml`) publishes only `frontend`. `db`, `redis`, `backend`, `ai-gateway` and the Celery services stay on the Compose network. Redis requires a password ([IR-669](https://citiris.atlassian.net/browse/IR-669)).

**Development** (`docker-compose.yml`) publishes Postgres and Redis on `127.0.0.1` only, and Redis requires a password ([IR-669](https://citiris.atlassian.net/browse/IR-669)). `backend` and `frontend` are still published on every interface (§11). The `docling` service was removed by IR-843.

**TLS.** nginx listens on plain 8080 and takes the scheme from the proxy in front of it, so TLS ends upstream. In production that proxy is Caddy (`deploy/caddy/Caddyfile`, ADR-057, [IR-847](https://citiris.atlassian.net/browse/IR-847)). It allows only TLS 1.2 and 1.3, redirects plain HTTP with a 308, and adds HSTS to every response. All three were checked on iris-demo on 2026-11-11 ([IR-806](https://citiris.atlassian.net/browse/IR-806)). A full cipher scan of the deployed domain is still owed (ASVS 9.1.2).

**Django admin.** Django serves its admin only at `/django-admin/` ([IR-782](https://citiris.atlassian.net/browse/IR-782)), and nginx closes that path except to `DJANGO_ADMIN_ALLOWED_NETWORKS` ([IR-668](https://citiris.atlassian.net/browse/IR-668)). `/admin/...` and `/rdco/...` are IRIS's own pages: nginx serves them the app and proxies nothing there to Django.

**`ai-gateway`** is adopted by [ADR-014](../adr/014-ai-gateway-as-a-service.md) under preconditions. It sets no CORS, publishes no port and refuses any request without the shared service secret (`ai/main.py`). It no longer receives Django's `DATABASE_URL` ([IR-826](https://citiris.atlassian.net/browse/IR-826)). **It connects to PostgreSQL as `iris_ai_runtime`** for AI-owned runs, which ADR-014's IR-826 amendment allows (§11). A running service refuses runs while it holds the maintenance login.

**Tenancy** is one instance per tenant ([ADR-005](../adr/005-instance-per-tenant.md)). Each institution gets its own database and media volume, so a missing tenant filter can't leak across institutions.


### Outbound traffic

In production, `private` is an internal Compose network with no route to the internet ([IR-825](https://citiris.atlassian.net/browse/IR-825)).

| Service | Reaches outside | Why |
|---|---|---|
| `db`, `redis`, `migrate` | Nothing | Internal only |
| `frontend` | Nothing | It serves files and forwards to `backend` |
| `celery-beat` | Nothing | It only queues tasks |
| `backend`, `celery-default` | AI vendors, mail server | Answers and email |
| `celery-embedding`, `celery-shadow` | AI vendors | Embedding, overviews and evidence decisions |
| `celery-extraction` | Unstructured | It sends each permitted PDF to be read ([ADR-067](../adr/067-unstructured-replaces-llamaparse.md), [IR-988](https://citiris.atlassian.net/browse/IR-988)). It also checks uploads with `pypdf`, so a hostile PDF that exploits that check now has a route out |
| `ai-gateway` | AI vendors | Chat |
| `caddy` | The certificate authority | Getting and renewing certificates |

**Services on `egress` can reach any host, not only those listed.** Compose can't filter by hostname, and vendors' addresses change, so limiting them needs an outbound proxy, which IRIS doesn't run.

---

## 8 · External AI services

[ADR-015](../adr/015-voyage-embedding-and-reranking.md) sends chunk text to Voyage, and it dropped the earlier written sign-off precondition on 2026-09-04. Its remaining conditions:

1. **A disclosure check before sending.** `apps/ai/policy/disclosure.py` refuses on IP status, embargo state and missing consent. An Unknown embargo is refused until someone answers: Publish asks first, and after submission owners or the Adviser set an embargo and the Adviser or RDCO release it ([IR-812](https://citiris.atlassian.net/browse/IR-812)).
2. **Voyage's training opt-out**, an account setting. The repository can't show whether it was exercised (§11).
3. **`VOYAGE_API_KEY` as a production secret.**

[ADR-056](../adr/056-manuscript-extraction-moves-to-llamaparse.md) sends **whole Manuscript PDFs** to an outside Extractor: LlamaParse until [IR-988](https://citiris.atlassian.net/browse/IR-988), Unstructured since ([ADR-067](../adr/067-unstructured-replaces-llamaparse.md)). Its conditions:

1. **The same disclosure check**, read when a read is queued and again just before sending ([IR-850](https://citiris.atlassian.net/browse/IR-850)).
2. **ADR-041 admission**, which refuses every read unless admission enforces.
3. **No vendor copy kept.** Every job sets `disable_cache`, and the uploaded file is deleted afterwards. Retention in writing and the region are still ADR-056's open conditions, and no-training evidence is [IR-827](https://citiris.atlassian.net/browse/IR-827)'s (§11).
4. **`UNSTRUCTURED_PLATFORM_API_KEY` as a production setting.** Django won't start without it (IR-988).

The threat model's Django ↔ LlamaParse boundary ([ADR-053](../adr/053-threat-model.md), [IR-864](https://citiris.atlassian.net/browse/IR-864)) lists what each condition is for.

IR-317's development bypass is deleted ([IR-815](https://citiris.atlassian.net/browse/IR-815)), and the indexing path no longer accepts a substitute for the check. Test papers get an answer instead: `load_corpus --clear-for-ai` and `mark_corpus_cleared` refuse with `DEBUG` off, and `--force` doesn't change that. Neither answers for a paper declared `institutional`, but neither can recognise a real paper whose origin was never declared, so they depend on `DEBUG` and on who runs them. `seed_demo` answers only for its own synthetic papers, whose text it wrote.

An earlier chat answer citing a paper the check now refuses stays out of history, recall and the answer backfill ([IR-812](https://citiris.atlassian.net/browse/IR-812)), because it holds that paper's text. It goes by what a Turn cites, so an answer repeating a paper without citing it isn't caught.

`apps/ai/policy/outbound.py` rechecks withheld or revoked sources before each provider attempt ([IR-720](https://citiris.atlassian.net/browse/IR-720), partially implemented and awaiting review). Retrieval is filtered by `visible_to(user)` before anything is scored.

---

## 9 · Privacy

- **Consent at submission:** `Record.dpa_accepted_at` and `dpa_accepted_by` are stamped by `RecordViewSet.submit` alone. They record who and when, **not the IP address**, and no serializer can write them.
- **Consent at signup:** `User.consent_given` is a separate boolean.
- **Consent has no version and can't be withdrawn.** **Open:** [IR-789](https://citiris.atlassian.net/browse/IR-789), [IR-791](https://citiris.atlassian.net/browse/IR-791).
- **The notice itself** needs DPO review, and existing consent needs re-collecting. **Open:** [IR-123](https://citiris.atlassian.net/browse/IR-123).
- **Account deletion, a copy of one's data and retention** are accepted in ADR-051 and not built. **Open:** [IR-785](https://citiris.atlassian.net/browse/IR-785), [IR-786](https://citiris.atlassian.net/browse/IR-786), [IR-794](https://citiris.atlassian.net/browse/IR-794).

Research artefacts aggregate; they do not copy institutional records.

---

## 10 · Audit

`AuditEvent` covers authentication, files, accounts, settings, recovery, download requests and the workflow. Workflow events are written inside each act's transaction ([IR-144](https://citiris.atlassian.net/browse/IR-144), `apps/audit/workflow.py`), with no backfill for earlier acts.

A PostgreSQL trigger refuses every changing UPDATE and every DELETE ([IR-166](https://citiris.atlassian.net/browse/IR-166), `audit/0005_auditevent_insert_only`). TRUNCATE isn't caught, and a table owner can drop the trigger by a deliberate migration.

Only administrators read the log (`apps/audit/views.py`, §3).

---

## 11 · Open risks

Severity is this document's estimate. [IR-617](https://citiris.atlassian.net/browse/IR-617)'s threat model is where it gets reviewed.

| # | Risk | Severity | Why | Closed by |
|---|---|---|---|---|
| 1 | Django's admin has no MFA. Since IR-782 it is served only at `/django-admin/`, and nginx's network allowlist is the one control in front of `is_staff` | **High** | One stolen staff password, from an allowlisted network, opens a separate path to the database | MFA, once CIT-U IT provides an identity provider ([IR-652](https://citiris.atlassian.net/browse/IR-652)); the allowlist is [IR-668](https://citiris.atlassian.net/browse/IR-668) |
| 2 | Uploads are scanned for known malware only (ADR-074); a new, targeted exploit can pass ClamAV | **Medium** | A hostile file no signature knows reaches the parser and the people who download it | Scanning: [IR-666](https://citiris.atlassian.net/browse/IR-666) (spec [IR-654](https://citiris.atlassian.net/browse/IR-654)); the sandboxed PDF checks ([IR-830](https://citiris.atlassian.net/browse/IR-830)) remain the defence against parser exploits |
| 3 | No backups and no rehearsed restore | **High** | A lost disk loses records that can't be recreated | [IR-167](https://citiris.atlassian.net/browse/IR-167) (parent [IR-151](https://citiris.atlassian.net/browse/IR-151)) |
| 5 | Security-relevant sign-in events leave no audit row | **Medium** | Password guessing leaves nothing to investigate | [IR-659](https://citiris.atlassian.net/browse/IR-659) (spec [IR-652](https://citiris.atlassian.net/browse/IR-652)) |
| 6 | Registration accepts any email domain | **Medium** | Anyone can get a signed-in account | [IR-660](https://citiris.atlassian.net/browse/IR-660) (spec [IR-652](https://citiris.atlassian.net/browse/IR-652)) |
| 8 | Consent has no version and can't be withdrawn, and the notice lacks DPO review | **Medium** | RA 10173 duties stay unmet once real people's data is held | [IR-789](https://citiris.atlassian.net/browse/IR-789), [IR-791](https://citiris.atlassian.net/browse/IR-791), [IR-123](https://citiris.atlassian.net/browse/IR-123) |
| 9 | No account deletion, personal data copy or retention job | **Medium** | RA 10173 duties stay unmet once real people's data is held | [IR-785](https://citiris.atlassian.net/browse/IR-785), [IR-786](https://citiris.atlassian.net/browse/IR-786), [IR-794](https://citiris.atlassian.net/browse/IR-794) (spec [IR-779](https://citiris.atlassian.net/browse/IR-779)) |
| 10 | `ai-gateway` reads Records as `iris_ai_runtime`, as ADR-014's IR-826 amendment allows | **Medium** | A compromised gateway could read whatever the row policy lets a reader read under that reader's grant. `test_research_read_policy_db.py` holds the policy to Django's visibility rule | [IR-826](https://citiris.atlassian.net/browse/IR-826) |
| 11 | Voyage's training opt-out has no recorded evidence | **Medium** | Nothing shows the vendor isn't training on unpublished text | [IR-827](https://citiris.atlassian.net/browse/IR-827) |
| 12 | The ASVS checklist is a draft awaiting review | **Medium** | Its statuses come from reading code, and nobody has confirmed them | [IR-617](https://citiris.atlassian.net/browse/IR-617) (spec [IR-611](https://citiris.atlassian.net/browse/IR-611)) |
| 13 | LlamaParse's retention and region aren't confirmed in writing, and there's no recorded no-training evidence for it | **Medium** | Whole unpublished Manuscripts would go to it at the cutover | ADR-056 open conditions 1–2 ([IR-848](https://citiris.atlassian.net/browse/IR-848)), [IR-827](https://citiris.atlassian.net/browse/IR-827) |
| 14 | `celery-extraction` gets a route out at the LlamaParse cutover | **Medium** | A PDF that exploits the worker's own checks could then send data out, and `egress` can't filter by host (§7) | Accepted at the cutover ([IR-842](https://citiris.atlassian.net/browse/IR-842)). An outbound proxy would narrow it |
| 15 | The sign-in lockout is switched off by default for now | **High** | Wrong passwords never lock an account. Only the per-address throttle (300 an hour) slows guessing, and SSO and MFA are deferred | Set `AXES_ENABLED=True` before launch ([IR-865](https://citiris.atlassian.net/browse/IR-865)) |

[`SECURITY_CHECKLIST.md`](../testing/SECURITY_CHECKLIST.md) lists further Level 1 gaps: [IR-819](https://citiris.atlassian.net/browse/IR-819), [IR-820](https://citiris.atlassian.net/browse/IR-820), [IR-821](https://citiris.atlassian.net/browse/IR-821), [IR-822](https://citiris.atlassian.net/browse/IR-822), [IR-823](https://citiris.atlassian.net/browse/IR-823), [IR-824](https://citiris.atlassian.net/browse/IR-824), [IR-825](https://citiris.atlassian.net/browse/IR-825).

**Deferred deliberately:** SSO and MFA, until CIT-U IT provides an identity provider ([IR-652](https://citiris.atlassian.net/browse/IR-652)).

**Fails closed until finished:** the embargo answer. Unanswered records are refused for AI use until [IR-250](https://citiris.atlassian.net/browse/IR-250) is complete, so this delays RAG and leaks nothing.

---

## 12 · Closed

| Was | Closed by |
|---|---|
| Every uploaded document publicly readable through `/media/` | [IR-152](https://citiris.atlassian.net/browse/IR-152) |
| Any signed-in user could read any record, and document endpoints had no ownership check | [IR-153](https://citiris.atlassian.net/browse/IR-153) |
| Hardcoded credentials, permissive CORS, unset `ALLOWED_HOSTS` | [IR-154](https://citiris.atlassian.net/browse/IR-154) |
| The `is_staff` bypass, and the Audit Log open to every office | [IR-165](https://citiris.atlassian.net/browse/IR-165) |
| No inactivity expiry, and an audit log that could be changed | [IR-166](https://citiris.atlassian.net/browse/IR-166) |
| `apps/storage` endpoints with no authorization | [IR-62](https://citiris.atlassian.net/browse/IR-62) |
| Locking an account or changing a password left sessions running | [IR-644](https://citiris.atlassian.net/browse/IR-644) |
| Lockout counted the proxy's address, not the client's | [IR-656](https://citiris.atlassian.net/browse/IR-656) |
| A revoked session's access token kept working | [IR-657](https://citiris.atlassian.net/browse/IR-657) |
| CI didn't run `ai/tests`, including the gateway's service authentication test | [IR-844](https://citiris.atlassian.net/browse/IR-844) |
| Development `backend` and `frontend` listened on every interface (`docling` removed by IR-843) | [IR-828](https://citiris.atlassian.net/browse/IR-828) |
| One office held workflow and system administration powers together | [IR-781](https://citiris.atlassian.net/browse/IR-781) |
| Production HTTPS redirect loop behind the proxy | [IR-662](https://citiris.atlassian.net/browse/IR-662) |
| No browser security headers | [IR-663](https://citiris.atlassian.net/browse/IR-663) |
| Uploads accepted without checking the content was a PDF | [IR-665](https://citiris.atlassian.net/browse/IR-665) |
| System settings not limited to administrators or audited | [IR-667](https://citiris.atlassian.net/browse/IR-667) |
| Manuscript downloads without a time-limited, signed-in grant | [IR-675](https://citiris.atlassian.net/browse/IR-675) |
| Downloaded manuscripts didn't identify the downloader | [IR-676](https://citiris.atlassian.net/browse/IR-676) |
| No authorization matrix across every route | [IR-615](https://citiris.atlassian.net/browse/IR-615), [IR-616](https://citiris.atlassian.net/browse/IR-616) |
| TLS configured but never run on a deployed domain, and HSTS not confirmed there | [IR-847](https://citiris.atlassian.net/browse/IR-847), [IR-806](https://citiris.atlassian.net/browse/IR-806) |

---

## 13 · Reporting a vulnerability

Report privately to the team lead. Do not open a public issue. Include what you found, how to reproduce it, and what it exposes. During the pilot, a vulnerability affecting real institutional data is escalated immediately and the instance is taken offline if disclosure is ongoing.
