# NFR-P1

[Back to the matrix](../TRACEABILITY.md)

## NFR-P1

**Requirement:** 100 concurrent sessions: at least 100 simultaneous authenticated sessions, average response within 2 seconds, zero session failures.

**Implementation:** Implemented; load tested once, on 11 December 2026.

**Evidence:** A 100-user Apache JMeter run for 15 minutes against the deployed site (plan and summary in [`docs/testing/load/`](../load/README.md); method and limits in the Performance Testing Report; recorded in [IR-95](IR-95.md)). 22,012 requests, none failed, average 0.95 s. Met for a read-only mix of five requests. The journeys that write (submit, review, upload) and Ask IRIS were not load tested, so the requirement's wording, "across the core journeys", is not fully covered.

**Status:** **PARTIAL**
