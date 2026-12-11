# NFR-P5

[Back to the matrix](../TRACEABILITY.md)

## NFR-P5

**Requirement:** Maximum upload size. The system refuses any PDF larger than 50 MB (`MAX_PDF_SIZE_BYTES`); nginx refuses request bodies over 55 MB with 413.

**Implementation:** Enforced in code and at nginx.

**Evidence:**

- STD-NFR-P5-01 (automated): the server side refuses a PDF over the limit. Pass.
- STD-NFR-P5-02 (manual, log L-13): a real 51 MB PDF through the page. Pass, on the tester's report.
- 11 December 2026 ([IR-95](IR-95.md), Performance Testing Report): a 51 MB file was refused in the Publish dialog, and a 56 MB file got HTTP 413 from nginx.

**Limits:** A file just under the limit was not uploaded.

**Status:** **VERIFIED**
