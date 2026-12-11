# NFR-R3-R4

[Back to the matrix](../TRACEABILITY.md)

## NFR-R3, R4

**Requirement:** Reliability and recovery

**Implementation:** NFR-R3 (integrity under concurrency): workflow acts lock the record, and a save from a stale page is refused with 409 `stale_edit`. NFR-R4 (backup and recovery point): no backups, no rehearsed restore.

**Evidence:**

- NFR-R3: STD-NFR-R3-01 and STD-NFR-R3-02 (automated), and the JMeter concurrent-write run of 11 December 2026 (L-14, plan `docs/testing/load/iris_concurrent_writes.jmx`, IR-95). 20 saves of one draft at once from the same revision: 1 accepted, 19 refused with 409 `stale_edit`, 0 other, revision moved once. 29 accounts each saving their own draft three times: all accepted, none lost. 258 requests, 0 errors. The run covers saving one draft; review acts are covered one at a time. One client, one run.
- NFR-R4: none.

**Status:** **PARTIAL** (NFR-R3 tested; NFR-R4 not started)
