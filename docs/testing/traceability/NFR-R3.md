# NFR-R3

[Back to the matrix](../TRACEABILITY.md)

## NFR-R3

**Requirement:** Integrity under concurrency. The system keeps records intact under concurrent acts; workflow acts lock the record and a stale page is refused with 409.

**Implementation:** Workflow acts take a row lock on the record (`select_for_update`), and a save from a stale page is refused with 409 `stale_edit` (`expected_details_revision`).

**Evidence:**

- STD-NFR-R3-01 (integration, log L-01): a failure half way through leaves nothing, and a race has one winner. Pass.
- STD-NFR-R3-02 (journey, log L-07): a stale decision form and a double submit are refused and change nothing. Pass.
- The JMeter concurrent-write run of 11 December 2026 (log L-14; plan `docs/testing/load/iris_concurrent_writes.jmx`, IR-95): 20 saves of one draft at once from the same revision gave 1 accepted and 19 refused with 409 `stale_edit`, 0 other, and the revision moved once; 29 accounts each saving their own draft three times lost no save. 258 requests, 0 errors.

**CI runs behind the logs:** L-01 in [run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238) (backend tests at the pin) and L-07 in [run 48626313287](https://github.com/moisturicer/IRIS/actions/runs/48626313287) (core journeys at the pin). L-14 is a JMeter run on the deployed site and has no CI run.

**Limits:** The JMeter run covers saving one draft, from one client, in one run. Review acts are covered one at a time by STD-NFR-R3-01 and STD-NFR-R3-02.

**Status:** **VERIFIED**
