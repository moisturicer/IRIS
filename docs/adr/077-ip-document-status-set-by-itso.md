# ADR-077: ITSO sets each IP document's status, and a paper's public IP label comes from its filed documents

## Status

**Proposed** — 2026-12-09 ([IR-1356](https://citiris.atlassian.net/browse/IR-1356)). Decisions by Hermoine Zozobrado on 2026-11-28 (recorded in IR-1356) and 2026-12-08, the second set while building. Accepted when the IR-1356 PR merges with a reviewer's approval.

It builds what [ADR-066](066-ip-applications-beside-publishing.md)'s superseding note of 2026-11-28 left to IR-1356, and refines that note on two points: the status no longer lives on `UploadReview`/`UploadStatus`, and the old any-staff endpoint that set it is removed (decision 9).

## Context

A paper's IP is in the main paper flow ([ADR-068](068-tbi-is-a-specialist-office.md) as amended by IR-1355). Before this:

| Thing | What it did | Problem |
|---|---|---|
| `Record.is_ip` | the author's "possible IP" mark; holds the paper's text from the AI until ITSO releases it | kept as it is |
| `Record.ip_type` | Patent, Copyright, Trade Secret or Utility Model, set by any office by hand (FR-M5-05), shown and filtered in Discover | said nothing about whether anything was filed; Trade Secret has no document and is never filed |
| IP document slots | Patent Draft, Utility Model, Industrial Design, Trademark, Copyright (plus Patent Search Report and IP Application Status) | known only by name, and RDCO can now rename slots and add types (IR-971, IR-1380) |
| `POST /documents/upload-reviews/` | any office staff put an `UploadStatus` on one uploaded version | nothing in the app called it; a new file version had no status |

## Decision

1. **RDCO marks a Requirement as an IP document of a kind**, in Setup: Patent, Utility Model, Industrial Design, Trademark or Copyright (`UploadSlot.ip_kind`). A migration marks the five seeded documents by their seeded names; Patent Search Report and IP Application Status are not filings and stay unmarked.
2. **One status per IP document on a paper** (`IpDocumentStatus`, one row per paper and Requirement): **For Application, Reviewed, Filed, Approved or Disapproved**. It belongs to the document, not to one uploaded version, so a corrected file keeps it: ITSO only applies once the document is final.
3. **Any ITSO member sets it**, seated or not, as for releasing an IP mark (ADR-052 §11). Only on a submitted paper, and only on a document a file was sent for. Any of the five can be chosen, so a mistake can be undone. Each change is audited (`IP_DOCUMENT_STATUS_SET`, with the before and after).
4. **Who reads the statuses:** whoever reads the paper's documents (its owners, its Adviser, every office). `GET /records/<id>/ip-documents/`; `PUT /records/<id>/ip-documents/<slot>/` for ITSO.
5. **The public IP label is derived, never set by hand.** It is the kinds whose IP document is **Filed or Approved**. A document For Application or Reviewed shows nothing publicly; a Disapproved one shows nothing either. `Record.ip_type` is removed, and `PATCH /records/<id>/tags/` refuses it.
6. **The label is stored on the paper** as `Record.ip_kinds`, recomputed whenever ITSO changes a status or RDCO changes a Requirement's kind. Discover's IP filter (`ip_type=<kind>`, the parameter name kept so saved feeds keep working) and the AI runtime's `paper_details` read the column, so the runtime needs no new grant or row policy.
7. **RDCO is warned, never stopped,** before publishing a paper with an IP document still For Application or Reviewed: publishing before filing can cost an invention its novelty. The warning is in RDCO's decision data (`decision.ip_in_application`), sent to the deciding RDCO alone.
8. **Trade Secret is dropped**, and the old hand-set values are dropped with the column, not migrated: turning them into statuses would record filings nobody made. `seed_demo` gives its IP papers real IP documents with statuses instead.
9. **The old `POST /documents/upload-reviews/` is removed.** `UploadReview` and `UploadStatus` rows stay, unread, and the people who wrote reviews still find them in their personal-data download.

## Consequences

**Gains:**
- A paper's IP label now means something: an application was filed.
- ITSO tracks each document separately, as IPAMS did, and a corrected file doesn't lose its place.
- RDCO sees a risk before publishing instead of finding out later.
- Renaming a Requirement or adding a record type keeps IP tracking working.

**Costs:**
- On a real database, hand-set labels disappear until ITSO sets statuses.
- A stored label can drift if something writes statuses outside `apps.documents.ip_documents`; that module is the only writer.
- Rolling back the migration restores an empty `ip_type` column, not the old values.
- ITSO must move a status back by hand if a new file needs another look.
