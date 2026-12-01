# Core application journeys — check plan (IR-631)

IR-631 verifies that the application works **as one integrated build**: one
pinned `main` commit, production settings, every service running, and every
core journey driven end to end. A set of separately green feature tests does
not establish that, because each one stubs or skips what the others provide.

This file is the plan: which checks prove which acceptance criterion (AC),
how each is run, and what it reuses. The *results* of a run go in a run
record under [`runs/`](runs/), copied from
[`runs/TEMPLATE-core-journeys.md`](runs/TEMPLATE-core-journeys.md).

## How a run works

| | |
|---|---|
| Build | One commit SHA, chosen when the delivery gates (below) have landed |
| Stack | `docker-compose.prod.yml` + [`docker-compose.e2e.yml`](../../docker-compose.e2e.yml): production settings, gunicorn + UvicornWorker, every Celery worker and beat, Docling (CPU), nginx. Feature flags at their defaults; no disclosure bypass |
| Data | Fresh database; `seed_demo --accounts-only`; a 5-working-day Turnaround per party (`review_clock_for_testing`). Every Record is created by the journey that uses it, with a unique `[E2E …]` title, origin `synthetic` |
| Runner | `.github/workflows/core-journeys.yml`, started by hand with the SHA, and on a schedule against the head of `main` (IR-905; cadence is a team choice, set by the `cron` line). A scheduled failure opens or updates one issue labelled `core-journeys-failure`. Locally: [`e2e/README.md`](../../e2e/README.md) |
| Browser | Chromium, one journey at a time, no retries — a pass on a second attempt is not a pass |
| Evidence | Playwright HTML report, JSON results, traces/video of failures, axe results per key screen, `build.json` (SHA, settings, Turnaround) and the stack log, each container's state, ClamAV's memory counters and any kernel out-of-memory line (saved even when the stack doesn't start, IR-1362), uploaded as one artifact named for the SHA |

**Limitations a run record must restate.** TLS is out of scope: nothing in
the repository terminates it, so the run sends `X-Forwarded-Proto: https` as
the fronting proxy would, and follows emailed links' paths on the plain-HTTP
address. Mail goes to Mailpit inside the stack. The Turnaround is
demonstration data, not an agreed value. The inactivity-expiry check runs in
a separate short pass with `SESSION_IDLE_TIMEOUT_MINUTES=2`, because the
server enforces the 30-minute default. DRF's per-minute request bursts
(IR-999) are raised to 6000/minute for the run: through nginx every signed-out
request comes from one address, and a run is faster than a person. The daily
backstops keep their defaults. No acceptance criterion measures them; the
lockout under test (axes, three failures) is unchanged. These two are the only
settings that differ.

## Statuses

Every row of a run record ends in exactly one of:

- **Passed** — the check ran on the pinned build and every assertion held.
- **Failed** — it ran and an assertion did not hold, or it errored. Linked to a
  defect key (an existing one where it exists; a new ticket only for a genuinely
  uncovered defect, created after a person confirms it). **A failed required
  journey blocks IR-631's completion.**
- **Unmeasured** — it did not run, with the reason. Not a pass, and not
  quietly dropped.

## Delivery gates

The final run waits for: IR-630 (upload → grounded answer → page citation),
IR-414 (accessibility verification) and IR-95 (DEV-20 performance/reliability).
IR-250 (embargo field) was a gate and is Done. Status on 2026-11-05: IR-630
Closed, IR-414 Done, IR-95 To Do. Whether a Closed IR-630 still gates the run
is for IR-631's owner to say. Every other gate named on IR-631 was Done on
2026-11-01.

## Checks by acceptance criterion

| AC | What is checked | How | Spec / instrument | Reuses |
|---|---|---|---|---|
| 1 · Account lifecycle | Register, verify by emailed link, await approval, RDCO approves the requested role, sign in, three failures lock out with the server's notice, recovery by emailed link, inactivity expiry and reauthentication | Browser + Mailpit; expiry in the short idle pass | `e2e/specs/00-account-lifecycle.spec.ts` | IR-166, IR-555, IR-642 |
| 2 · Thesis/Project | Draft, edit, upload, submit; adviser-first; document request and fulfilment; the Adviser sends to RDCO and RDCO routes to three parallel pools (ADR-047); member claim and coordinator assignment; IERC Revision request; new Version resets only IERC while ITSO and KTTO are **Preserved** (API and Paper View); RDCO holds the record from the send onward, with no Hand-back, and decides once every office has cleared; published Record readable anonymously | API acts, browser for what the owner is shown | `e2e/specs/01-thesis-project.spec.ts` | IR-624, IR-625 |
| 3 · Proposal | Adviser accepts; non-owner refused; two simultaneous `continue-as` requests make exactly one Continuation (201 + 409); the Continuation cannot be submitted without its own manuscript, then is, after the owner acknowledges the likely matches Publish shows (IR-832); lineage both ways in API and on the page | API + browser | `e2e/specs/03-proposal-continuation.spec.ts` | IR-417 |
| 4 · Coordination | The System Admin grants and removes a coordinator (RDCO refused, IR-781), and the grant is what permits assigning; assign and reassign with reason; Extension needs a reason, is coordinator-only and moves the date later; an overdue turn escalates to coordinators and changes no state; analytics scoped to own office, RDCO sees all | API + browser (My Reviews overdue) + `review_clock_for_testing` | `e2e/specs/04-coordination.spec.ts` | IR-478, IR-619–IR-623, IR-626 |
| 5 · Discussion/history | Comments and replies bound to their Version; private to participants; owner's next action follows a Revision request and the new Version; both Versions in history; the System Admin's audit filters; CSV export row count equals the filtered total; everyone else, RDCO included, refused (IR-781) | API + browser | `e2e/specs/05-discussion-history.spec.ts` | IR-419, IR-529, IR-625 |
| 6a · Discovery and reading (no Ask IRIS) | A signed-in reader with no tie to a paper finds published research by search (and an unpublished draft with the same words never appears); narrows it with the Type filter and the Year from–to range, which the address holds across a reload; opens a paper from its card and Back returns to the same search; opens the manuscript at `?page=N` and lands on that page, with the reader's counter, view and the page's own text agreeing. No embedding, model or paid provider is called | Browser; papers created and published through the API by the spec | `e2e/specs/07-discover.spec.ts` | IR-902, IR-560, IR-565, IR-947 |
| 6b · Ask IRIS | Truthful author/origin/provenance in an answer, citation to manuscript and page, follow-up, conversation switching, retry/cancel/reload, one logical Turn | **Reused, not re-run here**: IR-630 and IR-605/IR-608 evidence from the same SHA. Unmeasured: needs an approved way to answer without spending provider credits (IR-903, a decision for Jive) | — | IR-630, IR-605, IR-608, IR-563 |
| 7 · Adversarial access | Anonymous, another user, cross-office, guessed file ids and a withdrawn Seat fail safely; a hidden Record answers exactly as a missing id; the UI shows a stranger no part of it; private Records stay out of search, notifications and exports | API + browser | `e2e/specs/02-adversarial-access.spec.ts` | IR-153, IR-615/616, IR-627 |
| 8 · Integrity | Double submit → one submission; simultaneous claims → one Seat per reviewer; a stale decision form → 409 and nothing changed; double new Version → one Version; a retried reminder job → each notification once | Simultaneous API requests | `e2e/specs/06-integrity.spec.ts` | IR-561, IR-370 |
| 9 · Keyboard, zoom, 360px | axe (serious/critical, WCAG 2.1 A/AA, contrast included) and 360px reflow on each journey's key screen (Discover results and filters, and the paper at a page, included, IR-902); keyboard, 400% zoom and screen-reader use by a person | Automated in each spec; manual checklist in the run record | `support/a11y.ts` + run record §Manual | IR-414 and its linked defects |
| 10 · Concurrency and recovery | Consistency after concurrent and retried requests (AC8). Latency recorded as observed numbers with **no verdict**: no application target is agreed | Annotations in AC8's spec | `e2e/specs/06-integrity.spec.ts` | IR-95, DEV-20 defects |
| 11 · Evidence | Every row passed, failed or unmeasured with the build, settings and data | The run record | `docs/testing/runs/` | — |
| 12 · Completion | All applicable ACs, migrations, UI/backend integration, executed evidence and human approval under `docs/engineering/DEFINITION_OF_DONE.md` §4 | A person | — | — |

## What this plan does not do

It does not re-implement or re-own any feature: a failure is a defect in the
ticket that owns the feature. It does not enable a proposed AI engine,
spend provider credits, measure capacity or throughput, or exercise hosting,
TLS, backups or production provisioning (IR-631 §Scope).
