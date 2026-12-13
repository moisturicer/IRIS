# NFR-P2

[Back to the matrix](../TRACEABILITY.md)

## NFR-P2

**Requirement:** Page response. The 95th percentile of response times is within 2 seconds for up to 100 users.

**Implementation:** Implemented.

**Evidence:** The 100-user load test of 11 December 2026 ([IR-95](IR-95.md), [`docs/testing/load/`](../load/README.md), Performance Testing Report): 95th percentile of all requests 3.26 s. Home page 0.25 s (within); Discover list 3.98 s, search 4.10 s, saved records 2.99 s, notifications 2.94 s (above). Measured per request, not per page. **Tested, not met.** The cause was not investigated.

**Status:** **PARTIAL** (tested; the target is not met for the Discover list, search, notifications and saved records)
