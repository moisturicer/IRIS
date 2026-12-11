# NFR-S6

[Back to the matrix](../TRACEABILITY.md)

## NFR-S6

**Requirement:** Account protection

**Implementation:** Lockout events defined in the audit model. **IR-536:** the browser counter counts only rejected credentials; outages and unverified accounts do not count. **IR-555:** axes returns JSON 429 with `code: too_many_attempts` and `unlock_at` computed from its persisted attempts and configured cool-off. Login authenticates the underlying Django request so axes' lockout flag reaches both WSGI and ASGI middleware, and axes keys attempts by the submitted username. A manual lock returns 403 `locked_by_admin` with no unlock time. The dialog counts down only to a known end, names RDCO for manual locks, and retains the older plain-text 429 fallback without inventing a duration. The browser's own counter retains its separate 15-minute duration. **IR-661:** login and registration have scoped rate limits per client address, apart from the lockout

**Evidence:** `apps/accounts/test_auth_throttles.py` (IR-661). `apps/accounts/test_lockout.py`: six REST cases (lockout JSON/time, a refused attempt moving the deadline, admission after expiry, refusal before expiry, ASGI, manual lock). `features/auth/LoginPage.test.tsx`: server deadline, manual lock, old-server fallback, browser lock, axe, and unchanged IR-536 cases. 2026-10-30: all six lockout tests and all 57 accounts tests passed in the isolated PostgreSQL container; frontend/full-suite evidence on the IR-555 PR

**Status:** **PARTIAL** *(The matrix status is now VERIFIED: see Evidence below.)*

## Evidence (STD v3.0, IR-1416)

Verified by the cases of Software Test Document v3.0 for FR-1.3, NFR-S6, run against `f48edb0c` on 11 December 2026. Every case below is Pass; a case counts as Pass only when a log in Appendix A.1 records it.

- STD-1.3-01 (automated, log L-01): Lockout and its time boundaries. Pass.
- STD-1.3-02 (automated, log L-01): Sign-in throttle, and the lockout switched off. Pass.
- STD-1.3-03 (automated, log L-09): Lockout (end-to-end journey). Pass.
- STD-NFR-S6-01 (automated, log L-01): Refused attempts are recorded and counted apart. Pass.

Reviewed by Ashlee Sean. The review was made before this version and was not recorded in the matrix at the time; it was recorded on 11 December 2026 by Hermoine Zozobrado. Any open item named earlier in this file is covered by that review.

**CI runs behind the logs:** L-01 in [run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238); L-09 in [run 48633391709](https://github.com/moisturicer/IRIS/actions/runs/48633391709). Logs without a CI run (L-12, L-13, L-14) are manual or JMeter runs on the deployed site.

**Status:** **VERIFIED** (was PARTIAL)
