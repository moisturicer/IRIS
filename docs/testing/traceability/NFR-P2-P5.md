# NFR-P2-P5

[Back to the matrix](../TRACEABILITY.md)

## NFR-P2…P5

**Requirement:** Performance and processing. One row for four requirements; the status below is the most that can be said of all of them together, and each is stated on its own here.

| Requirement | Result | Evidence |
|---|---|---|
| NFR-P2 page response, 95th percentile within 2 s | **Tested, not met.** 95th percentile of all requests 3.26 s in the 100-user run of 11 December 2026. Home page 0.25 s (within); Discover list 3.98 s, search 4.10 s, saved records 2.99 s, notifications 2.94 s (above). Measured per request, not per page. Cause not investigated. | [`docs/testing/load/`](../load/README.md), Performance Testing Report, [IR-95](IR-95.md) |
| NFR-P3 Ask IRIS responsiveness | Not tested: needs paid calls to an AI vendor. The team lead decided on 11 December 2026 not to spend on it. | STD v3 Table 5 |
| NFR-P4 indexing time | Not tested: needs paid calls to Unstructured and Voyage. The team lead decided on 11 December 2026 not to spend on it. | STD v3 Table 5 |
| NFR-P5 maximum upload size | **Tested.** The server side passes automatically (STD-NFR-P5-01); a real 51 MB PDF through the page was run by hand in L-13 (STD-NFR-P5-02); on 11 December a 51 MB file was refused in the Publish dialog and a 56 MB file got HTTP 413 from nginx. A file just under the limit was not uploaded. | STD v3 (L-13), Performance Testing Report |

**Implementation:** Implemented; NFR-P2 and NFR-P5 tested, NFR-P3 and NFR-P4 not.

**Status:** **PARTIAL**
