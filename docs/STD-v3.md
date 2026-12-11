## **CEBU INSTITUTE OF TECHNOLOGY**

**UNIVERSITY**

COLLEGE OF COMPUTER STUDIES

# **Software Test Document**

## *for*

## I.R.I.S. – Intelligent Research & IP System

*Software Test Document · I.R.I.S. · Document Version: 3.0*

> **How to read this version.** This document tests the requirements in [SRS v3](SRS-v3.md) as built at commit `f48edb0c` on `main`, the commit SRS v3 and SDD v3 describe: the system after the MVP validation, including the review flow of ADR-078. It calls that commit **the pin**. Until 11 December 2026 the pin was `78c45730`. [Version 2.0](STD-v2.md) tests SRS v2 at `93bf89f4`, the last commit before any work that came from the validation; this version is numbered 3.0 to match SRS v3 and SDD v3. Every automated result comes from a run of the pin, or of a tree that differs from it only in documentation or, for L-09, in one named fix (each named in A.1); the manual results (L-12, L-13) come from the deployed site. A case is **Pass** only when a log in Appendix A.1 records its tests passing. **L-12 ran on 9 December, on the deployed site at `8761adb9` (1 December), long before the pin, so only 2 manual cases rest on it (no code they exercise changed). L-13 ran on the deployed site at the pin on 11 December: 27 manual cases rest on it, and 3 are Not executed (an Excel workbook import, a real phone and a screen-reader pass).** A case nobody has run is **Not executed**, and is not a pass. This is a thesis deliverable: the engineering authority for testing is [`docs/testing/TEST_PLAN.md`](testing/TEST_PLAN.md).

# Change History

| Version | Date | Reason | Feedback |
| :---: | :---: | ----- | :---: |
| 2.0 | November 30, 2026 | Test plan, 201 test cases, logs, results and incident report for SRS v2 at `2d8d4e4a` (IR-1358). Numbered 2.0 on December 6, 2026, to match SRS v2 and SDD v2. | Pending review |
| 2.0 | December 10, 2026 | Re-fixed at `93bf89f4`, from `2d8d4e4a` (IR-1358): 211 test cases for SRS v2 as rewritten at that commit, the last before any work from the MVP validation. | Pending review |
| 3.0 | December 5, 2026 | First text (IR-1367): 211 test cases for SRS v3 at `93bf89f4`, with FR-2.9 (Advisers' own required documents) and FR-7.4 (dark mode) specified and not built; the MVP Validation Form reported as acceptance evidence. | Pending review |
| 3.0 | December 10, 2026 | Rewritten for SRS v3 as built at `78c45730` (IR-1367): 238 test cases, of which 27 are new and 5 changed since version 2.0. Cases for the six requirements added after the validation (FR-2.9 to FR-2.12, FR-7.4, FR-7.5) and for the rewritten FR-2.1, 2.2, 2.7, 3.1, 3.4, 3.8, 5.4 and 7.3. FR-2.9 is now templates on a document request (IR-1381); Advisers' own required documents were not built. Every automated log is a run of the pin; the 32 manual cases pass by L-12, run by Ashlee on the deployed site on 9 December 2026, build pending confirmation. Still version 3. | Pending review |
| 3.0 | December 11, 2026 | Re-pinned from `78c45730` to `f48edb0c` (IR-1416), still version 3.0: 247 test cases, with 11 added, 2 retired and 29 changed, for the review flow of ADR-078 (IR-1413) and the work of IR-1398 to IR-1412. Results are from CI run 48615687238 (L-01 to L-06), smoke run 48603116449 on #1106 (L-08), core journeys run 48626313287 (L-07), and the account-lifecycle journeys re-run on the sign-up fix, IR-1417 (L-09), which is not in the pin. L-12 turned out to have run on `8761adb9`, so 30 manual cases are Not executed until a person runs them. | Pending review |
| 3.0 | December 11, 2026 | L-13 (IR-1416): the manual run on the deployed site at the pin. 27 of the 30 Not executed cases are now Pass; 3 remain Not executed (an Excel workbook import, a real phone and a screen-reader pass). 244 Pass, 0 Fail, 3 Not executed. | Pending review |
| 3.0 | December 11, 2026 | L-14 (IR-95): the JMeter concurrent-write test of NFR-R3, run on the deployed site. It adds two conditions to STD-NFR-R3-01, both Pass: 545 conditions, 542 Pass. The 247 cases and the 3 Not executed are unchanged. |
| 3.0 | December 11, 2026 | L-15: the one backend test that CI skips for want of Redis, run on a real Redis and passed. No case or condition count changes. |
| 3.0 | December 11, 2026 | Status labels (IR-1416): 37 requirements move to VERIFIED in the traceability matrix, because every case for them is Pass and a log records it, and for 12 of them because Ashlee Sean's earlier review was recorded. Table 4's status column now shows the matrix status. SRS v3 and SDD v3 are not changed. The cases, counts and results are unchanged. |
| 3.0 | December 11, 2026 | Screenshots (IR-1416): 77, numbered Screenshots 1 to 77 apart from the Figures. Each feature (FR-) starts with its screens from SRS 3.0 (55, under "Screens of FR-x.y"; a screen the SRS shows for more than one feature is shown once and named after that), and each of 22 passed manual cases has one more after its Test Procedure, showing that case's result. All are taken on a local build of the pin (Table 7, Screenshots), not on the deployed site L-13 ran on, and they illustrate the cases; the results are still L-13's. The 7 passed manual cases that need a real mailbox or a paid AI vendor (STD-1.1-05, 5.1-04, 5.4-06, 5.5-03, 5.6-03, 5.8-02, 5.8-04) and the 3 Not executed cases have no case screenshot. | Pending review |

# Table of Contents

- Change History
- Table of Contents
- 1. Introduction
  - 1.1 System Overview
  - 1.2 Test Approach
  - 1.3 Definitions and Acronyms
- 2. Test Plan
  - 2.1 Features to be Tested
  - 2.2 Features not to be Tested
  - 2.3 Testing Tools and Environment
- 3. Test Cases
  - Module 1: Accounts and Access
    - FR-1.1 Sign-up, Consent and Email Verification: cases 3.1 to 3.6
    - FR-1.2 Sign In, Stay Signed In, Sign Out: cases 3.7 to 3.10
    - FR-1.3 Account Protection: cases 3.11 to 3.13
    - FR-1.4 Account Recovery: cases 3.14 to 3.17
    - FR-1.5 Roles, Role Requests and Office Coordinators: cases 3.18 to 3.20
    - FR-1.6 Account Administration: cases 3.21 to 3.22
    - FR-1.7 Personal Data Rights: Export and Account Deletion: cases 3.23 to 3.26
  - Module 2: Records and Submission
    - FR-2.1 Publish a Record: cases 3.27 to 3.32
    - FR-2.2 Required Documents and Templates: cases 3.33 to 3.36
    - FR-2.3 Upload Checks: cases 3.37 to 3.39
    - FR-2.4 Versions: cases 3.40 to 3.42
    - FR-2.5 Download Requests and Watermarked Copies: cases 3.43 to 3.46
    - FR-2.6 Delete Requests: cases 3.47 to 3.49
    - FR-2.7 Bulk Import from Excel: cases 3.50 to 3.54
    - FR-2.8 Discover: Browse and Search Published Records: cases 3.55 to 3.58
    - FR-2.9 Templates on Document Requests: cases 3.59 to 3.61
    - FR-2.10 Record Types: cases 3.62 to 3.63
    - FR-2.11 Areas: cases 3.64 to 3.66
    - FR-2.12 Also Published In: cases 3.67 to 3.69
  - Module 3: Review Workflow (thesis core)
    - FR-3.1 Adviser-First Review: cases 3.70 to 3.76
    - FR-3.2 RDCO Reviews Last and Decides: cases 3.77 to 3.87
    - FR-3.3 Parallel Office Clearance: cases 3.88 to 3.96
    - FR-3.4 Clearance-Aware Resubmission: cases 3.97 to 3.120
    - FR-3.5 Explicit Document Requests: cases 3.121 to 3.129
    - FR-3.6 Review Threads and Comments: cases 3.130 to 3.135
    - FR-3.7 Turnaround, Reminders and Escalation: cases 3.136 to 3.141
    - FR-3.8 IP Documents and the IP Label: cases 3.142 to 3.147
    - Review workspace The Review Workspace: cases 3.148 to 3.150
  - Module 4: Notifications
    - FR-4.1 In-App and Email Notifications: cases 3.151 to 3.153
    - FR-4.2 Live Updates: cases 3.154 to 3.158
  - Module 5: Indexing and AI
    - FR-5.1 Extraction: cases 3.159 to 3.162
    - FR-5.2 Chunking and Embedding: cases 3.163 to 3.165
    - FR-5.3 Disclosure Gate: cases 3.166 to 3.169
    - FR-5.4 Ask IRIS: cases 3.170 to 3.176
    - FR-5.5 Paper Chat: cases 3.177 to 3.179
    - FR-5.6 AI Overview: cases 3.180 to 3.182
    - FR-5.7 Degradation When AI Is Unavailable: cases 3.183 to 3.184
    - FR-5.8 Index Administration: cases 3.185 to 3.187
  - Module 6: Reader Library and Discovery
    - FR-6.1 Saved Records and Reading Status: cases 3.188 to 3.189
    - FR-6.2 Folders: cases 3.190 to 3.191
    - FR-6.3 Private Notes and Highlights: cases 3.192 to 3.194
    - FR-6.4 Calls & Conferences: cases 3.195 to 3.199
    - FR-6.5 Personal Discovery: cases 3.200 to 3.202
  - Module 7: Audit and Administration
    - FR-7.1 Audit Log: cases 3.203 to 3.207
    - FR-7.2 System Admin and RDCO Consoles: cases 3.208 to 3.211
    - FR-7.3 Settings and Help: cases 3.212 to 3.219
    - FR-7.4 Appearance: Dark Mode: cases 3.220 to 3.222
    - FR-7.5 Research Performance: cases 3.223 to 3.224
  - Non-functional requirements
    - NFR-P5 Maximum Upload Size: cases 3.225 to 3.226
    - NFR-S2 Session Expiry: cases 3.227 to 3.229
    - NFR-S3 Encrypted Transmission: case 3.230
    - NFR-S4 Server-Side Authorization: cases 3.231 to 3.233
    - NFR-S5 Audit Immutability and Retention: case 3.234
    - NFR-S6 Brute-Force Protection: case 3.235
    - NFR-S7 Malware Scanning: cases 3.236 to 3.237
    - NFR-R2 Recovery and Degradation: cases 3.238 to 3.239
    - NFR-R3 Integrity Under Concurrency: cases 3.240 to 3.241
    - NFR-U3 Responsive Layout: cases 3.242 to 3.243
    - NFR-A1 Accessibility: cases 3.244 to 3.247
- Appendix (Test Logs)
  - A.1 Logs
  - A.2 Test Results
  - A.3 Incident Report
- Annex B: Conformance to the template and to IEEE Std 829-2008

---

# 1. Introduction

## 1.1 System Overview

IRIS (Intelligent Research & IP System) is a web application in which CIT-U's students, faculty and research offices submit, review, publish and search research and intellectual-property outputs. SRS v3 Section 2 describes it in full. What this document tests is:

* **Accounts and access:** sign-up with consent, sign-in and sessions, account protection and recovery, roles, administration, and personal-data rights.
* **Records and submission:** the Publish form, requirements and templates, upload checks, Versions, download and delete requests, Excel import, and Discover.
* **The review workflow:** adviser-first review, RDCO's routing and decisions, parallel clearance by ITSO, IERC and KTTO, document requests, threads, due dates, IP marks, and the review workspace's own rules. At its centre is **clearance-aware resubmission**, the thesis's research contribution: when one party asks for changes, only that party's clearance resets.
* **Notifications** and live updates.
* **Indexing and AI:** extraction, chunking and embedding behind the disclosure gate, Ask IRIS, Paper Chat, AI Overviews, and behaviour when AI is unavailable.
* **The reader's library and discovery**, and **audit and administration**, including guided tours for every role, dark mode and the System Admin's research performance counts.
* **Since the MVP validation:** templates on a document request, RDCO's own record types and Areas, *Also published in*, co-owners chosen by name, and ITSO's status for each IP document, from which a paper's public IP label now comes.

IRIS is a Django API on PostgreSQL with pgvector, a React frontend, Celery workers on Redis, a FastAPI AI runtime, ClamAV, nginx and Caddy, run as one Docker Compose stack. Three cloud vendors read paper content, behind the disclosure gate: Unstructured, Voyage and a language model reached through OpenRouter.

## 1.2 Test Approach

**Engineering testing is not user validation.** This document asks whether the code does what a requirement says. Whether the workflow is better than the manual process, and whether people find IRIS usable, are research questions with their own methods, in [`docs/mvp-validation/`](mvp-validation/). A passing test says nothing about them. The MVP Validation Form that users filled in is reported in A.2 as acceptance evidence, apart from the test results, and it decides no case.

**Levels.** Each condition is tested at the lowest level that can show it.

Table 1: Test levels

| Level | What it exercises | Where |
| --- | --- | --- |
| Unit | One function or class | `backend/apps/**/test*.py` |
| Configuration | A settings or server file, or a service started from it | `backend/apps/tests/`, CI's Compose and Server jobs |
| Integration | Services against real PostgreSQL with pgvector | `backend/apps/**/test*.py` |
| API | An endpoint, per role and ownership | `backend/apps/**/test*.py`, the access matrix |
| Component | A screen through its accessible tree, in jsdom, with axe | `frontend/src/**/*.test.*` |
| Smoke | The built frontend in a real browser, every API answer supplied by the test | `e2e/smoke/` |
| Journey | One production-settings stack, end to end | `e2e/specs/` |
| Manual | A person; L-12 ran on the deployed site before the pin | Section 3's procedures |

**A journey is not always a browser test.** Some journeys open pages; others drive the running stack through its API. Each journey case says which. The journeys ran at the pin itself (log L-07).

![Figure 1](diagrams/std-v3/png/T-1-levels.png)
*Figure 1: Test levels and what records each result*

**Techniques.** Equivalence partitioning (EP), boundary value analysis (BVA), decision tables (DT), state transition (ST), authorization matrix (AM), concurrency (CC), fault injection (FI), property-based testing (PB), and exploratory manual testing (EX).

**Priority** follows TEST_PLAN Section 4: 2 authorization, 3 workflow transitions under both resubmission policies, 4 clearance state, 5 transaction boundaries, 6 everything else. (1 is the import smoke test, which every backend run depends on.)

**Cases and conditions.** A **case** has the template's four parts. Its **conditions** are the rows inside it: an input, the expected output, and the test that checks exactly that. A case passes when every one of its conditions passes, fails when one fails, and is Not executed when its conditions have not been run.

**Where expected outputs come from.** From SRS v3. For an automated condition, the expected output is also what the named test asserts. Every test a case names was found at the pin by name, and every test that a case cites for the first time in this text was opened and read. Where a test's script, not the product, is out of date with SRS v3, the case still fails, and A.3 says so.

**What counts as evidence.** A named test that CI recorded as passed. For the backend, the result of each named test was read from the JUnit file CI stored for it. For the frontend, every test ran and the only three that did not pass are named in A.2. For the journeys and smoke tests, each result was read from the run's Playwright report. Subtests are not counted as tests. Skipped and expected-failure tests are never counted as passes, and A.2 names each one.

**What changed since version 2.0.** Version 2.0 tests SRS v2 at `93bf89f4`. This version reruns every case at the new pin. A case keeps its identifier when its requirement still says the same thing, and gets a new one when it is new; a new case of an existing requirement takes the next number. The two cases retired in version 2.0 (STD-3.5-04, STD-5.8-03) stay retired, and their identifiers are not used again; nor are STD-3.2-05 and STD-3.2-09, retired at the re-pin of 11 December 2026. **The re-pin from `78c45730` to `f48edb0c`** brought in 13 product changes (IR-1398 to IR-1413). Every test a case cites was found at the new pin by name; each whose body changed since `78c45730`, or that moved or was renamed, was read again, and its case's words were checked against it. Table 3 lists every case that is new, changed or retired; every other case is unchanged in purpose, inputs and expected outputs, and was run again.

## 1.3 Definitions and Acronyms

SRS v3 Section 1.3 defines the product's own words (Record, Version, Party, Assignment, Seat, Pool, Clearance, Decision, Embargo, Disclosure gate, and the offices). This document adds:

Table 2: Definitions and acronyms

| Term | Definition |
| --- | --- |
| **The pin** | Commit `f48edb0c864b45d79ab22a436a6b0c92ff740f80` on `main`, 11 December 2026: the merge of pull request #1107. It holds every product change up to IR-1413 (#1105, #1106). The text of 10 December pinned `78c45730`, the merge of #1084. |
| **Case** | A test with the template's four parts, identified `STD-<SRS id>-<nn>`. The review workspace's rules have no FR- id in SRS v3, so their cases are `STD-RW-<nn>`. |
| **Condition** | One row of a case: input, expected output, test. |
| **Pass / Fail / Not executed** | Every condition met its expected output in a logged run / at least one did not / nobody has run it. A manual case whose tested code changed after L-12 is Not executed until it is run again. |
| **Retired case** | A case of an earlier text whose behaviour the SRS no longer requires. Its identifier is not reused. |
| **Journey** | A Playwright test of a whole flow on a production-settings stack. |
| **Smoke test** | A Playwright test of the built frontend with the API's answers supplied by the test. |
| **Clearance-aware, RESTART_ALL** | The two resubmission policies (ADR-003, ADR-004): reset only the parties that asked, or reset every office. |
| **xfail** | A test marked as expected to fail, which failed. |
| **Incident** | A behaviour that differs from what is expected, recorded in A.3. |
| **Likert item** | A statement rated from 1 (strongly disagree) to 5 (strongly agree). |
| **CI** | Continuous integration: GitHub Actions on every pull request and push to `main`. |
| **JUnit file** | CI's per-test record of one backend shard. |
| **EICAR** | A harmless standard file every antivirus engine reports as a virus. |
| **axe** | An automatic accessibility checker. |

---

# 2. Test Plan

## 2.1 Features to be Tested

Every functional requirement of SRS v3 (all 47), the review-workspace rules SRS v3 lists in Module 3 without an FR- id, and the non-functional requirements that can be tested without a deployment, a load or participants. **Status** is SRS v3's, copied from `docs/testing/TRACEABILITY.md` at `78c45730`, the commit SRS v3 states it was copied at; a requirement added in version 3 takes the row of the tickets that built it. It is the requirement's standing, not this document's verdict: a PARTIAL requirement can have passing cases for the part that is built.

Table 3: Cases new, changed or retired since version 2.0 (rows marked 11 Dec come from the re-pin to `f48edb0c`)

| Case | Change | What and why | Result in 2.0 |
| --- | --- | --- | :---: |
| STD-2.1-05 | Added | Co-owners are chosen by name, RDCO adds an owner the same way, and Publish shows each document's description (IR-1386, IR-1383; SRS v3 FR-2.1). | (new) |
| STD-2.2-04 | Added | RDCO marks which requirements are IP documents, and of which kind (IR-1356; SRS v3 FR-2.2). | (new) |
| STD-2.7-01 | Changed | Its purpose names RDCO as the importer (IR-1390); inputs and outputs are unchanged. | Pass |
| STD-2.7-05 | Added | Other offices cannot import or download the template (IR-1390; SRS v3 FR-2.7). | (new) |
| STD-2.9-01 | Added | Attach a template to a document request (IR-1381; SRS v3 FR-2.9). | (new) |
| STD-2.9-02 | Added | Template refusals (IR-1381). | (new) |
| STD-2.9-03 | Added | Attach and download a template, by hand (IR-1381). | (new) |
| STD-2.10-01 | Added | RDCO adds, renames, retires and restores record types (IR-1380; SRS v3 FR-2.10). | (new) |
| STD-2.10-02 | Added | Record type refusals (IR-1380). | (new) |
| STD-2.11-01 | Added | RDCO keeps the Areas (IR-1397; SRS v3 FR-2.11). | (new) |
| STD-2.11-02 | Added | Retired Areas are kept where they are and taken by nothing new (IR-1397). | (new) |
| STD-2.11-03 | Added | Area refusals (IR-1397). | (new) |
| STD-2.12-01 | Added | Owners list Also published in, and RDCO decides each entry (IR-1387, ADR-076; SRS v3 FR-2.12). | (new) |
| STD-2.12-02 | Added | Also published in refusals (IR-1387). | (new) |
| STD-3.1-06 | Added | An approved Proposal's continuation is resumed while a draft (IR-1389; SRS v3 FR-3.1). | (new) |
| STD-3.4-24 | Added | After changes are requested, the owner sees open threads per reviewer and three next steps (IR-1382; SRS v3 FR-3.4). | (new) |
| STD-3.8-01 | Changed | Retitled "Mark, tag and release": office staff mark a paper as IP, and its IP kind now comes from its IP documents (IR-1356, ADR-077). | Pass |
| STD-3.8-02 | Changed | Its purpose says "marks" for "tags"; inputs and outputs are unchanged. | Pass |
| STD-3.8-03 | Changed | The manual case has ITSO set a Patent Draft Filed instead of setting the IP type by hand (IR-1356). | Not executed |
| STD-3.8-04 | Added | ITSO sets each IP document's status, and the public IP label follows (IR-1356, ADR-077; SRS v3 FR-3.8). | (new) |
| STD-3.8-05 | Added | IP document refusals (IR-1356). | (new) |
| STD-3.8-06 | Added | RDCO is warned before publishing while an IP document is in application (IR-1356). | (new) |
| STD-5.4-07 | Added | No unchecked draft text, and the latest answer in view (IR-1379, IR-1391; SRS v3 FR-5.4). | (new) |
| STD-7.3-03 | Changed | Retitled "Guided tours of a student's pages": a student's page tours stay a Student's, now that other roles have their own (IR-1392). The cited tests moved to `usePageTour.test.tsx`. | Pass |
| STD-7.3-05 | Added | Every role's tours: Advisers, reviewers, the Review workspace, Setup and the System Admin's pages (IR-1392 to IR-1394, IR-1396; SRS v3 FR-7.3). | (new) |
| STD-7.3-06 | Added | A tour taken from Help returns to Help's list (IR-1384). | (new) |
| STD-7.3-07 | Added | Every role's tours on screen, by hand. | (new) |
| STD-7.4-01 | Added | Choose and keep the appearance (IR-1372, IR-1373; SRS v3 FR-7.4). | (new) |
| STD-7.4-02 | Added | Both themes are readable, and papers' pages stay white (IR-1371, IR-1374, IR-1375, IR-1377). | (new) |
| STD-7.4-03 | Added | Dark mode on every screen, by eye (IR-1378). | (new) |
| STD-7.5-01 | Added | Count research performance per college and department (IR-1388; SRS v3 FR-7.5). | (new) |
| STD-7.5-02 | Added | Research performance names no one and is the System Admin's alone (IR-1388). | (new) |
| STD-1.1-06 | Added (11 Dec) | The accepted email domains on sign-up, and a notice read by keyboard (IR-1406; SRS v3 FR-1.1). | (new) |
| STD-2.1-06 | Added (11 Dec) | Publish asks by record type, and other publications while publishing (IR-1405, IR-1412; SRS v3 FR-2.1). | (new) |
| STD-2.9-01 | Changed (11 Dec) | The owner's copy of the requester's Template is now offered in *Your next steps*, which replaced the Action required panel and its test (IR-1401); "also on an Other item" is no longer claimed. | (new in 3.0) |
| STD-2.12-03 | Added (11 Dec) | Entries added while publishing go with the submission (IR-1412, ADR-076 as amended; SRS v3 FR-2.12). | (new) |
| STD-3.1-03 | Changed (11 Dec) | Adds condition g: the Adviser may not name offices and RDCO together (IR-1413, ADR-078 §1). | Pass |
| STD-3.1-05 | Changed (11 Dec) | The manual send is to the offices, or straight to RDCO (ADR-078 §1). | Not executed |
| STD-3.1-07 | Added (11 Dec) | The Adviser sends to the offices, or straight to RDCO (IR-1413; SRS v3 FR-3.1). | (new) |
| STD-3.2-01 | Changed (11 Dec) | RDCO routes at its turn, on a paper sent straight to it; inputs and outputs otherwise unchanged. | Pass |
| STD-3.2-02 | Changed (11 Dec) | The Adviser's out-of-graph targets are now itself, intake, nonsense and offices with RDCO; ITSO, IERC and KTTO are in its graph (ADR-078 §1). | Pass |
| STD-3.2-05 | Retired (11 Dec) | "RDCO decides while work is open": SRS v3 no longer requires it; RDCO decides only once every office has cleared (ADR-078 §3). Replaced by STD-3.2-11 and STD-3.2-12. | Pass |
| STD-3.2-06 | Changed (11 Dec) | The stale page comes from an RDCO colleague's document request, not from routing to IERC, which now refuses the Decision outright. | Pass |
| STD-3.2-07 | Changed (11 Dec) | Retitled: the journey sends to the offices and RDCO's turn opens by itself (the journey was rewritten in IR-1413). | Pass |
| STD-3.2-08 | Changed (11 Dec) | RDCO routes on a paper sent straight to it, and Finish review says it cannot decide until the offices clear. | Not executed |
| STD-3.2-09 | Retired (11 Dec) | "RDCO decides while an office is still reviewing (manual)": no longer possible. Replaced by STD-3.2-13. | Not executed |
| STD-3.2-11 | Added (11 Dec) | RDCO decides only once every office has cleared (IR-1413, ADR-078 §3; SRS v3 FR-3.2). | (new) |
| STD-3.2-12 | Added (11 Dec) | RDCO's turn opens by itself, and a Decision closes RDCO's own work (IR-1413, ADR-078 §2). | (new) |
| STD-3.2-13 | Added (11 Dec) | RDCO waits for the offices, then decides, by hand. | (new) |
| STD-3.3-03 | Changed (11 Dec) | Retitled "Clear, and findings already recorded": a finding from before ADR-078 §6 still reads as not cleared. | Pass |
| STD-3.3-04 | Changed (11 Dec) | Condition a: a finding is refused, through the office act and Finish review (ADR-078 §6). | Pass |
| STD-3.3-07 | Changed (11 Dec) | The manual case requests changes and clears instead of recording a finding. | Not executed |
| STD-3.3-09 | Added (11 Dec) | An office clears or asks for changes, and keeps the paper until it clears (IR-1413, ADR-078 §6; SRS v3 FR-3.3). | (new) |
| STD-3.4-05 | Changed (11 Dec) | The other offices clear, where one recorded a finding; both cited tests were renamed in IR-1413. | Pass |
| STD-3.4-19, 20, 21 | Changed (11 Dec) | The manual steps start from a paper the Adviser sent to the offices; RDCO's turn opens once they clear. | Not executed |
| STD-3.4-24 | Changed (11 Dec) | The owner's *Your next steps* card (IR-1401) replaced the *Revision requested* box: who asked, the steps done, current or to come, and documents alone. | (new in 3.0) |
| STD-3.5-08, 09 | Changed (11 Dec) | The reviewer's *Requested* group of the Documents tab (IR-1403) replaced the request panel, and its tests replace the two removed ones. | Pass |
| STD-3.5-10 | Added (11 Dec) | The Documents tab, grouped by what the viewer must do (IR-1403, IR-1399; SRS v3 FR-3.5). | (new) |
| STD-3.6-02 | Changed (11 Dec) | An office's own Must fix blocks its Clear; there is no finding to block. | Pass |
| STD-6.4-05 | Added (11 Dec) | One search bar and one Filters panel (IR-1407; SRS v3 FR-6.4). | (new) |
| STD-7.3-05 | Changed (11 Dec) | An Adviser is walked to *Accept & send* (IR-1413 renamed the act and its test). | (new in 3.0) |
| STD-7.3-08 | Added (11 Dec) | Profile photos in the sidebar and on comments (IR-1408; SRS v3 FR-7.3). | (new) |
| STD-7.4-01 | Changed (11 Dec) | The appearance is three preview tiles (IR-1404). | (new in 3.0) |
| STD-2.7-04 | Changed (11 Dec) | Not executed: the manual run of 9 December was on `8761adb9`, and the Import page changed (dark-mode styling) after it. | Pass |
| STD-3.7-06 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and My Reviews, the Extend dialog and `readiness.py` changed after it. | Pass |
| STD-2.5-04 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and the download request screens changed (dark-mode styling) after it. | Pass |
| STD-4.2-04 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and the Download requests page changed (dark-mode styling) after it. | Pass |
| STD-5.1-04 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and the Publish dialog, RDCO's Decision (ADR-078) and the paper page changed after it. | Pass |
| STD-5.4-06 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and the Ask IRIS reader's components changed after it. | Pass |
| STD-5.6-03 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and the paper page's AI Overview section, the PDF reader and the Publish dialog changed after it. | Pass |
| STD-5.5-03 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and the Ask IRIS reader's components changed (Paper Chat uses them) after it. | Pass |
| STD-NFR-P5-02 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and the Publish dialog and the document upload views changed after it. | Pass |
| STD-NFR-S2-03 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and the sign-in and session components changed after it. | Pass |
| STD-NFR-R2-02 | Changed (11 Dec) | Run again on the pin (L-13, 11 December). The manual run of 9 December was on `8761adb9`, and every service's code changed since the stack that was stopped after it. | Pass |

Table 4: Features to be tested

| Requirement | Name | Matrix status (11 Dec) | Cases | Pass | Fail | Not executed |
| --- | --- | --- | :---: | :---: | :---: | :---: |
| FR-1.1 | Sign-up, Consent and Email Verification | VERIFIED | 6 | 6 | 0 | 0 |
| FR-1.2 | Sign In, Stay Signed In, Sign Out | VERIFIED | 4 | 4 | 0 | 0 |
| FR-1.3 | Account Protection | VERIFIED | 3 | 3 | 0 | 0 |
| FR-1.4 | Account Recovery | VERIFIED | 4 | 4 | 0 | 0 |
| FR-1.5 | Roles, Role Requests and Office Coordinators | VERIFIED | 3 | 3 | 0 | 0 |
| FR-1.6 | Account Administration | VERIFIED | 2 | 2 | 0 | 0 |
| FR-1.7 | Personal Data Rights: Export and Account Deletion | PARTIAL | 4 | 4 | 0 | 0 |
| FR-2.1 | Publish a Record | VERIFIED | 6 | 6 | 0 | 0 |
| FR-2.2 | Required Documents and Templates | VERIFIED | 4 | 4 | 0 | 0 |
| FR-2.3 | Upload Checks | VERIFIED | 3 | 3 | 0 | 0 |
| FR-2.4 | Versions | VERIFIED | 3 | 3 | 0 | 0 |
| FR-2.5 | Download Requests and Watermarked Copies | VERIFIED | 4 | 4 | 0 | 0 |
| FR-2.6 | Delete Requests | VERIFIED | 3 | 3 | 0 | 0 |
| FR-2.7 | Bulk Import from Excel | IMPLEMENTED | 5 | 4 | 0 | 1 |
| FR-2.8 | Discover: Browse and Search Published Records | VERIFIED | 4 | 4 | 0 | 0 |
| FR-2.9 | Templates on Document Requests | VERIFIED | 3 | 3 | 0 | 0 |
| FR-2.10 | Record Types | VERIFIED | 2 | 2 | 0 | 0 |
| FR-2.11 | Areas | VERIFIED | 3 | 3 | 0 | 0 |
| FR-2.12 | Also Published In | VERIFIED | 3 | 3 | 0 | 0 |
| FR-3.1 | Adviser-First Review | VERIFIED | 7 | 7 | 0 | 0 |
| FR-3.2 | RDCO Reviews Last and Decides | VERIFIED | 11 | 11 | 0 | 0 |
| FR-3.3 | Parallel Office Clearance | VERIFIED | 9 | 9 | 0 | 0 |
| FR-3.4 | Clearance-Aware Resubmission | VERIFIED | 24 | 24 | 0 | 0 |
| FR-3.5 | Explicit Document Requests | VERIFIED | 9 | 9 | 0 | 0 |
| FR-3.6 | Review Threads and Comments | VERIFIED | 6 | 6 | 0 | 0 |
| FR-3.7 | Turnaround, Reminders and Escalation | VERIFIED | 6 | 6 | 0 | 0 |
| FR-3.8 | IP Documents and the IP Label | VERIFIED | 6 | 6 | 0 | 0 |
| Review workspace | The Review Workspace | VERIFIED (IR-1336, IR-1339, IR-1341; no FR- id) | 3 | 3 | 0 | 0 |
| FR-4.1 | In-App and Email Notifications | VERIFIED | 3 | 3 | 0 | 0 |
| FR-4.2 | Live Updates | VERIFIED | 5 | 5 | 0 | 0 |
| FR-5.1 | Extraction | IMPLEMENTED | 4 | 4 | 0 | 0 |
| FR-5.2 | Chunking and Embedding | PARTIAL | 3 | 3 | 0 | 0 |
| FR-5.3 | Disclosure Gate | VERIFIED | 4 | 4 | 0 | 0 |
| FR-5.4 | Ask IRIS | PARTIAL | 7 | 7 | 0 | 0 |
| FR-5.5 | Paper Chat | PARTIAL | 3 | 3 | 0 | 0 |
| FR-5.6 | AI Overview | VERIFIED | 3 | 3 | 0 | 0 |
| FR-5.7 | Degradation When AI Is Unavailable | IMPLEMENTED | 2 | 2 | 0 | 0 |
| FR-5.8 | Index Administration | VERIFIED | 3 | 3 | 0 | 0 |
| FR-6.1 | Saved Records and Reading Status | VERIFIED | 2 | 2 | 0 | 0 |
| FR-6.2 | Folders | VERIFIED | 2 | 2 | 0 | 0 |
| FR-6.3 | Private Notes and Highlights | VERIFIED | 3 | 3 | 0 | 0 |
| FR-6.4 | Calls & Conferences | VERIFIED | 5 | 5 | 0 | 0 |
| FR-6.5 | Personal Discovery | VERIFIED | 3 | 3 | 0 | 0 |
| FR-7.1 | Audit Log | VERIFIED for immutability; PARTIAL for retention | 5 | 5 | 0 | 0 |
| FR-7.2 | System Admin and RDCO Consoles | PARTIAL | 4 | 4 | 0 | 0 |
| FR-7.3 | Settings and Help | VERIFIED | 8 | 8 | 0 | 0 |
| FR-7.4 | Appearance: Dark Mode | VERIFIED | 3 | 3 | 0 | 0 |
| FR-7.5 | Research Performance | VERIFIED | 2 | 2 | 0 | 0 |
| NFR-P5 | Maximum Upload Size | VERIFIED | 2 | 2 | 0 | 0 |
| NFR-S2 | Session Expiry | VERIFIED | 3 | 3 | 0 | 0 |
| NFR-S3 | Encrypted Transmission | VERIFIED | 1 | 1 | 0 | 0 |
| NFR-S4 | Server-Side Authorization | PARTIAL | 3 | 3 | 0 | 0 |
| NFR-S5 | Audit Immutability and Retention | VERIFIED (immutability); PARTIAL (retention) | 1 | 1 | 0 | 0 |
| NFR-S6 | Brute-Force Protection | VERIFIED | 1 | 1 | 0 | 0 |
| NFR-S7 | Malware Scanning | VERIFIED | 2 | 2 | 0 | 0 |
| NFR-R2 | Recovery and Degradation | IMPLEMENTED | 2 | 2 | 0 | 0 |
| NFR-R3 | Integrity Under Concurrency | VERIFIED | 2 | 2 | 0 | 0 |
| NFR-U3 | Responsive Layout | PARTIAL | 2 | 1 | 0 | 1 |
| NFR-A1 | Accessibility | PARTIAL | 4 | 3 | 0 | 1 |
| | **Total** | | **247** | **244** | **0** | **3** |

**Matrix status.** The column is the status in the traceability matrix (`docs/testing/TRACEABILITY.md`) after this version's results were recorded on 11 December 2026. SRS v3 and SDD v3 describe the system as built at the pin, and still carry the statuses the matrix gave at that commit: IMPLEMENTED for 23 of the rows now VERIFIED, PARTIAL for the 12 rows named next, and NOT STARTED for NFR-P5 and NFR-R3. Those 12 (FR-1.1, FR-1.2, FR-1.3, FR-2.5, FR-2.6, FR-2.8, FR-4.1, FR-4.2, FR-7.3, FR-7.4, NFR-S3 and NFR-S6) were reviewed by Ashlee Sean before this version, and the matrix had not been updated; the review was recorded on 11 December 2026. Four rows stay IMPLEMENTED: FR-2.7 (the Excel import case is Not executed), FR-5.1 (the Unstructured cutover is not finished), and FR-5.7 and NFR-R2 (the fallback has run only against an injected outage, never a real vendor outage).

What SRS v3 marks as not complete, and so is not claimed by any pass here:

* **FR-1.3, NFR-S6:** the lockout is off by default (`AXES_ENABLED=False`, IR-865). Its cases run with it switched on.
* **FR-4.2:** the live staff queues and reading again when a tab is shown (IR-1350, IR-1351) stay PARTIAL until their browser hand test is recorded. STD-4.2-05 tests them in jsdom; STD-4.2-04 is the hand test.
* **FR-5.4, FR-5.5:** answer quality. Ask IRIS moved to the AI runtime before IR-955's bar was met; in IR-995's rerun, questions from two readers with different access scored 43.8 % against 62.5 % on the earlier path. The cases here test access, citation binding and run handling with recorded model replies. They do not measure whether answers are good.
* **FR-7.1, NFR-S5:** immutability is tested. Keeping events for at least 12 months is not.
* **NFR-S2:** 29 and 31 minutes are tested. The exact 30-minute instant is not.
* **FR-7.4:** dark mode's palette, preference and theme roles are tested in jsdom, which cannot render contrast. It stays PARTIAL until a person reads every screen in Dark (STD-7.4-03).

## 2.2 Features not to be Tested

Table 5: Requirements and activities not tested, and why

| Item | Reason |
| --- | --- |
| **NFR-P1** concurrent users, **NFR-P2** page load | A load test with 100 simulated users for 15 minutes was run on 11 December 2026 (Performance Testing Report; [IR-95](https://citiris.atlassian.net/browse/IR-95)). The targets are those of SRS v3, confirmed on 11 December 2026. NFR-P1 was met for a read-only mix of five requests: 22,012 requests, none failed, average 0.95 s. NFR-P2 was not met: the 95th percentile was 3.26 s against 2 s. The test did not cover the journeys that write or Ask IRIS, and no STD case covers these two requirements, so they are outside the case counts. |
| **NFR-P3** Ask IRIS responsiveness | Needs paid answers ([IR-903](https://citiris.atlassian.net/browse/IR-903)). Not tested. |
| **NFR-P4** indexing time | Needs paid calls to Unstructured and Voyage. Not tested. |
| **NFR-S1** encryption at rest | A property of the AWS volume. The server is switched off to save cost, and nothing here inspects it. |
| **NFR-S3** on a deployed server | Configuration is tested with a local certificate. A public certificate and real TLS are not. |
| **NFR-S8** threat model | SRS v3 validates it by review against ADR-053, not by test. |
| **NFR-R1** uptime | The server runs by schedule and is off, so there is nothing to monitor. |
| **NFR-R4** backup and recovery point | No backup is configured and no restore has been rehearsed ([IR-167](https://citiris.atlassian.net/browse/IR-167)). |
| **NFR-U1** SUS, **NFR-U2** submission time | Not measured. The MVP Validation Form (A.2) is a Likert form of the team's own, not the System Usability Scale, and it timed no submission. |
| **NFR-M1, NFR-M2, NFR-M3** | SRS v3 validates them by code and architecture review. |
| Answer quality and retrieval recall | An evaluation, in `docs/evaluation/`. Its corpus is 40 proxy papers, and it says nothing about CIT-U research. |
| Browsers other than Chromium | CI runs Chromium only. |
| Features SRS v3 removed or plans (its Appendix B and Section 3.4) | Not built, so not tested. |
| Advisers' own standing list of required documents (ADR-063's amendment of 6 December 2026) | Not built. The team decided on 10 December 2026 that FR-2.9 is what IR-1381 built, templates on a document request, which Section 3 tests. |
| Requests from the validation that are still not built (SRS v3 Appendix C) | Not requirements, so not tested. |

**Merged after the pin.** One pull request besides this document's own: #1109, the fix for IR-1417 (merged 11 December 2026, 04:16, as `5fc62d407`). It changes one line of `SignupPage.tsx` (a loading state on the Continue button, with a comment), and adds its test and traceability file. L-09 ran on it, and the four cases that rest on L-09 name it as their log.

> **Office roles.** **ITSO** is the IP office: it releases IP marks and, since IR-1356, sets each IP document's status. **KTTO** is the commercialization office (IR-1355).

## 2.3 Testing Tools and Environment

Read from `.github/workflows/`, the requirement files and the runs' own logs at the pin. (The template numbers this section 3.3; see Annex B.)

Table 6: Tools

| Tool | Version | Used for |
| --- | --- | --- |
| Python | 3.11 | Backend, AI gateway and security tests in CI |
| Django, Django REST Framework | 5.2.20, 3.18.3 (installed in CI) | The system under test |
| pytest, pytest-django, pytest-xdist | 9.2.0, 4.14.0, 3.8.0 | Backend tests, in four shards |
| pytest (AI gateway) | 9.2.0 (installed in CI) | `ai/tests` |
| Hypothesis | 6.170.40 (installed in CI; the requirement is a lower bound) | Property-based tests |
| PostgreSQL with pgvector | `pgvector/pgvector`, PostgreSQL 16; pinned by digest in the development and CI Compose files, by the `pg16` tag in the production one | Backend tests, the stack |
| Node.js | 24.22.3 | Frontend tests and Playwright |
| Vitest, jsdom, axe-core | 5.0.5, 29, 4.13 | Component tests and accessibility |
| Playwright (`@playwright/test`) and `@axe-core/playwright` | 1.64.1; `^4.11.0` | Smoke and journeys |
| ClamAV | `clamav/clamav:stable` | The real malware scan |
| Caddy | `caddy:2.11-alpine` | TLS configuration checks |
| bandit, semgrep, gitleaks, pip-audit, npm audit | as pinned in CI | Security gates |
| Mailpit | 1.27 | Catches email on the journeys' stack |

Table 7: Environments

| Environment | What it is |
| --- | --- |
| **CI** | GitHub-hosted Ubuntu runners. `IRIS_REQUIRE_DB=1` turns a missing database into a failure, so the backend suite cannot pass by skipping. No vendor key is present: vendors are test doubles. |
| **Smoke** | `frontend/dist` served to Chromium. Every `/api` request is answered by the test, so nothing here speaks for the backend. |
| **Journeys** | The production Compose file with `docker-compose.e2e.yml`: production settings, throwaway secrets, its own database and Mailpit, the lockout on, no AI gateway, and no Caddy (the proxy's header is sent instead of TLS). |
| **Manual** | The deployed site, not a local build: L-12 on 9 December 2026 at `8761adb9`, and L-13 on 11 December at the pin. The server's checkout was at the pin from 03:39 to 05:34 on 11 December (UTC+8, its `git reflog`), and at `24b8d6eb`, the merge of #1110, after that. No password is in this document or the repository. |
| **Screenshots** | A local build of the pin's application code, for the screenshots only: the development Compose stack with `seed_demo` data, the production frontend build served by `npm run preview:local`, Chromium at 1440 by 900, and no mail server, AI runtime or vendor key. The backend is Django's development server, except for STD-4.2-04, where live updates need the ASGI server of production (ADR-017), and STD-3.4-23 and STD-NFR-S2-03, run against it started with `RESUBMISSION_POLICY=restart_all` and a 2-minute inactivity limit. The case screenshots' scripts are in `e2e/manual-screens/`; the feature screens are SRS 3.0's own, taken on the same kind of local build by `docs/diagrams/srs-sdd-v3/tools/screenshots.mjs`. Papers and names are synthetic. |

![Figure 2](diagrams/std-v3/png/T-2-evidence.png)
*Figure 2: The commits the evidence comes from, against the pin*

**Entry.** The build under test is checked out at the pin and starts. **Exit for version 3.0.** Every requirement has a case or a reason in 2.2, every Pass has a log, and every Fail has an incident. Not executed cases do not block version 3.0 and are counted as plainly as passes.

**Suspension.** If the stack cannot start, or a test cannot reach the database, testing stops and the run is logged as it ended, as L-09 is.

---

# 3. Test Cases

Each case is numbered `3.n` as in the template and identified `STD-<SRS id>-<nn>`. The letters in its tables are its conditions. A manual case's result is in A.1 (L-12) when someone has run it. Its steps name a local stack of the pin; L-12 followed them on the deployed site instead. Retired cases are listed in Table 3, not here.

**Common procedure for automated cases.** Check out the pin and prepare the environment of Section 2.3. Run each test named in the case's procedure from the folder its path starts with: `python -m pytest <path>` in `backend/`, `npx vitest run <file> -t "<title>"` in `frontend/`, and `npx playwright test <file> -g "<title>"` in `e2e/` against the journeys' stack (`npm run test:smoke` for `e2e/smoke/`). Each test sets up the condition's input, performs the act and asserts the expected output. Read the result of each test from the run's record and compare it with the condition.

## Module 1: Accounts and Access

### FR-1.1 Sign-up, Consent and Email Verification

**Screens of FR-1.1, from SRS 3.0**

![Screenshot 1](diagrams/srs-sdd-v3/screens/S-1.1-sign-up.png)
*Screenshot 1: Sign-up page (local build)*

#### 3.1 Case 1: STD-1.1-01 Register with the notice and AI answer, then verify

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.1 | API | DT, ST | 6 | Automated | L-01 | **Pass** |

**3.1.1 Purpose**

A person who accepts the data notice gets a normal account whichever way they answer the AI question, and the emailed link is what verifies it.

**3.1.2 Inputs**

| | Input |
| :---: | --- |
| a | Register with the current notice accepted and the AI answer No. |
| b | Register; try to sign in; run the mail worker; post the link's token. |

**3.1.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201. The account is active, its AI answer is stored as No, and it owes no further notice answer. | Pass |
| b | Sign-in is refused with 403 before verification. Exactly one email goes to the registered address. Posting the token answers 200 and marks the account verified. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.1.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_notice.py::RegistrationAsksBothTests::test_registering_with_no_still_gives_a_normal_account` |
| b | `backend/apps/accounts/test_email_verification.py::JourneyTests::test_registration_emails_a_link_that_verifies_once_it_is_posted` |

#### 3.2 Case 2: STD-1.1-02 Registration refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.1 | API | AM, BVA, EP | 2 | Automated | L-01 | **Pass** |

**3.2.1 Purpose**

Registration and resend refuse what they should and tell a stranger nothing about who is registered.

**3.2.2 Inputs**

| | Input |
| :---: | --- |
| a | Register `juan@gmail.com`, `juan@cit.edu.evil.com`, `juan@evilcit.edu` and `juan@mail.cit.edu`, with `cit.edu` as the institution's domain. |
| b | Register with no AI answer. |
| c | Ask for the link again for an unverified, a verified, a locked, an inactive and an unknown address. |

**3.2.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 on the email field each time, naming `@cit.edu`. No account is created. | Pass |
| b | 400 naming `ai_consent`. No account is created. | Pass |
| c | Every answer is the same 202, byte for byte. Only the unverified account is sent an email. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.2.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_registration_domain.py::RegistrationEmailDomainTests::test_any_other_domain_is_refused_on_the_email_field_naming_the_domain` |
| b | `backend/apps/accounts/test_notice.py::RegistrationAsksBothTests::test_the_ai_answer_has_no_default` |
| c | `backend/apps/accounts/test_email_verification.py::EligibilityTests::test_every_address_gets_the_same_answer_and_only_the_eligible_one_mail` |

#### 3.3 Case 3: STD-1.1-03 Address and expiry boundaries

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.1 | API, Integration | BVA, EP | 6 | Automated | L-01 | **Pass** |

**3.3.1 Purpose**

The domain check ignores letter case, and the link and the unverified account end exactly on their limits.

**3.3.2 Inputs**

| | Input |
| :---: | --- |
| a | Register `juan@cit.edu` and `Maria@CIT.EDU`. |
| b | Post a token at 24 hours after issue, then at one second less. |
| c | Run the expiry job over unverified accounts aged 30 days and 30 days less one second, and a verified account aged 400 days. |

**3.3.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201 for both. | Pass |
| b | At 24 hours it is refused. One second earlier it verifies the account. | Pass |
| c | Only the 30-day unverified account is deleted, with its role request. The other two stay. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.3.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_registration_domain.py::RegistrationEmailDomainTests::test_the_institutions_domain_registers_whatever_its_case` |
| b | `backend/apps/accounts/test_email_verification.py::LinkTests::test_it_expires_exactly_24_hours_after_issuance` |
| c | `backend/apps/accounts/test_unverified_registrations.py::ExpiryTests::test_the_thirty_day_boundary` |

#### 3.4 Case 4: STD-1.1-04 Register and verify (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.1 | Journey | ST | 6 | Automated | L-09 | **Pass** |

**3.4.1 Purpose**

The three-step sign-up form and the verification link work on a production-settings build.

**3.4.2 Inputs**

| | Input |
| :---: | --- |
| a | Fill in the sign-up form as a Student, accept the notice, answer Yes to AI, and register. Then sign in, and open the emailed link and press Verify email. |

**3.4.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The form ends on "Check your email" with the address. Sign-in before verifying answers 403 "not verified". After the button, the page says "Email verified" and that approval may still be needed. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.4.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/00-account-lifecycle.spec.ts::register through the three-step form` |
| a | `e2e/specs/00-account-lifecycle.spec.ts::an unverified account is told so, and the emailed link verifies it` |

#### 3.5 Case 5: STD-1.1-05 Verification email reaches a real mailbox (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.1 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.5.1 Purpose**

A real mail provider delivers the verification email, which no automated test covers.

**3.5.2 Inputs**

| | Input |
| :---: | --- |
| a | Register with an address you can read, on a stack with a real SMTP provider. |

**3.5.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The email arrives, names the registrant, and its link verifies the account. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.5.4 Test Procedure**

1. Start a stack whose SMTP settings point at a real provider.
2. Register with a mailbox you can read.
3. Open the email in a normal mail program and follow its link.
4. Press Verify email and sign in.

#### 3.6 Case 6: STD-1.1-06 The email domain on sign-up, and the notice read by keyboard

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.1 | API, Component | EP | 6 | Automated | L-01, L-02 | **Pass** |

**3.6.1 Purpose**

Sign-up states and checks the accepted email domains before the server does, and a long notice can be read with the keyboard (IR-1406).

**3.6.2 Inputs**

| | Input |
| :---: | --- |
| a | Ask for the registration policy with domains configured, and with none. |
| b | On Identity, enter an address in an accepted domain in another case, one outside them, and load the page while the policy cannot be read. |
| c | Open a long notice and move into it from Close with Tab. |

**3.6.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The configured domains; an empty list when any domain is allowed. | Pass |
| b | The accepted domains are named; a match in any case is accepted; an address outside them keeps the person on Identity; a failed read offers Try again and keeps what was typed. | Pass |
| c | The notice's content is a named region that takes focus and scrolls. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.6.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_registration_domain.py::RegistrationPolicyTests::test_public_policy_returns_configured_domains` |
| a | `backend/apps/accounts/test_registration_domain.py::RegistrationPolicyTests::test_public_policy_returns_empty_list_when_development_allows_any_domain` |
| b | `frontend/src/features/auth/SignupPage.test.tsx::shows configured domains and keeps an unsupported email on Identity` |
| b | `frontend/src/features/auth/SignupPage.test.tsx::accepts a configured domain regardless of case` |
| b | `frontend/src/features/auth/SignupPage.test.tsx::keeps the typed identity and offers a retry if the policy cannot load` |
| c | `frontend/src/components/ui/Modal.test.tsx::lets keyboard users focus and scroll the named content region` |

### FR-1.2 Sign In, Stay Signed In, Sign Out

**Screens of FR-1.2, from SRS 3.0**

![Screenshot 2](diagrams/srs-sdd-v3/screens/S-1.2a-sign-in.png)
*Screenshot 2: Sign-in page (local build)*

![Screenshot 3](diagrams/srs-sdd-v3/screens/S-1.2b-session-ended.png)
*Screenshot 3: Session ended after 30 idle minutes (local build)*

#### 3.7 Case 7: STD-1.2-01 Sign in, refresh, sign out

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.2 | API | EP, ST | 2 | Automated | L-01 | **Pass** |

**3.7.1 Purpose**

A sign-in puts the refresh token only in a protected cookie, refresh rotates it, and sign-out ends it.

**3.7.2 Inputs**

| | Input |
| :---: | --- |
| a | Sign in and read the refresh cookie's attributes. |
| b | Refresh once. |
| c | Sign out with a live session. |

**3.7.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | It is HttpOnly, SameSite=Strict, and limited to the path `/api/v1/auth/`. | Pass |
| b | The new token differs from the old one and names the same session. | Pass |
| c | 200. The cookie is emptied, the session has an end time, and the refresh token is blacklisted. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.7.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_refresh_cookie.py::TheTokenIsOnlyInTheCookieTests::test_login_sets_an_httponly_strict_cookie_scoped_to_the_auth_endpoints` |
| b | `backend/apps/accounts/test_refresh_cookie.py::TheTokenIsOnlyInTheCookieTests::test_refresh_rotates_the_cookie` |
| c | `backend/apps/accounts/test_refresh_cookie.py::LogoutTests::test_logout_ends_the_session_blacklists_the_cookie_and_clears_it` |

#### 3.8 Case 8: STD-1.2-02 Session refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.2 | API | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.8.1 Purpose**

Refresh and the API refuse callers who have no right to the session.

**3.8.2 Inputs**

| | Input |
| :---: | --- |
| a | Refresh with the valid cookie but an `Origin` of `https://evil.example`. |
| b | Change the password giving a wrong current password, with two sessions open. |
| c | Call every declared route as an account that has not answered the current notice, except the named exempt routes. |

**3.8.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403. | Pass |
| b | 400. Both sessions still work and refresh, and no password-change event is written. | Pass |
| c | Every route answers 403 with code `notice_acceptance_required`. More than 100 routes are called, and the exempt set is exactly the one declared. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.8.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_refresh_cookie.py::OnlyIRISItselfCanRefreshTests::test_refresh_from_another_origin_is_refused` |
| b | `backend/apps/accounts/test_session_invalidation.py::PasswordChangeEndsEverySessionTests::test_wrong_old_password_ends_no_session_and_writes_no_event` |
| c | `backend/apps/tests/test_notice_block_every_route.py::UnansweredNoticeBlocksEveryRouteTests::test_every_route_but_the_exempt_ones_answers_notice_acceptance_required` |

#### 3.9 Case 9: STD-1.2-03 Password change and the 30-day limit

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.2 | API | BVA, ST | 2 | Automated | L-01 | **Pass** |

**3.9.1 Purpose**

A password change ends every session, and a remembered session ends 30 days after sign-in however much it is used.

**3.9.2 Inputs**

| | Input |
| :---: | --- |
| a | Sign in with "Keep me signed in", refresh once a day for 29 days, then once more on day 30. |
| b | Open two sessions and change the password in one. |

**3.9.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Days 1 to 29 succeed. Day 30 answers 401 `session_expired`, clears the cookie, and the session's end reason is `remembered_expired`. | Pass |
| b | Both sessions are refused with `session_ended_password_changed`. The old password answers 401, the new one 200, and one `PASSWORD_CHANGED` event is written. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.9.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_refresh_cookie.py::KeepMeSignedInTests::test_it_ends_30_days_after_sign_in_however_much_it_was_used` |
| b | `backend/apps/accounts/test_session_invalidation.py::PasswordChangeEndsEverySessionTests::test_password_change_ends_this_device_and_the_other_device` |

#### 3.10 Case 10: STD-1.2-04 Sign in and session restore (browser, API mocked)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.2 | Smoke | ST | 6 | Automated | L-08 | **Pass** |

**3.10.1 Purpose**

The sign-in screens behave in a real browser against the built frontend, with the API mocked by the test.

**3.10.2 Inputs**

| | Input |
| :---: | --- |
| a | Run the five sign-in smoke tests: a protected page while signed out, accessibility of the sign-in screen, rejected credentials, valid credentials, and a load that restores the session from the cookie. |

**3.10.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | All five pass: the visitor is sent to sign-in, told why a sign-in failed, lands on Discover when it succeeds, and stays signed in after a load. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.10.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/smoke/auth.spec.ts` (nine tests in the file; the five of Input a are "a signed-out visitor to a protected page is sent to the sign-in screen", "the sign-in screen has no serious or critical accessibility findings", "rejected credentials keep the visitor on sign-in with an explanation", "valid credentials land on Discover" and "a load restores the session from the server's cookie (ADR-072)"; the other four, on the privacy notice and the pop-up close buttons, are not cited by this case) |

### FR-1.3 Account Protection

**Screens of FR-1.3, from SRS 3.0**

![Screenshot 4](diagrams/srs-sdd-v3/screens/S-1.2c-sign-in-error.png)
*Screenshot 4: Failed sign-in: the attempts left, in a dialog that closes with an X (local build)*

#### 3.11 Case 11: STD-1.3-01 Lockout and its time boundaries

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.3 | API | BVA | 2 | Automated | L-01 | **Pass** |

**3.11.1 Purpose**

With the lockout on, repeated failures lock the account and the answer says when it lifts.

**3.11.2 Inputs**

| | Input |
| :---: | --- |
| a | Fail sign-in up to the limit. |
| b | Sign in with the right password one second before `unlock_at`. |
| c | Sign in with the right password one second after `unlock_at`. |

**3.11.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 429, code `too_many_attempts`, with `unlock_at` equal to the last failure plus the cool-off. | Pass |
| b | 429. | Pass |
| c | 200. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.11.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_lockout.py::AxesLockoutTests::test_the_lockout_reply_is_json_naming_the_lock_and_when_it_lifts` |
| b | `backend/apps/accounts/test_lockout.py::AxesLockoutTests::test_axes_still_refuses_just_before_unlock_at` |
| c | `backend/apps/accounts/test_lockout.py::AxesLockoutTests::test_axes_admits_the_next_attempt_after_unlock_at` |

#### 3.12 Case 12: STD-1.3-02 Sign-in throttle, and the lockout switched off

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.3 | API | AM, BVA, DT | 2 | Automated | L-01 | **Pass** |

**3.12.1 Purpose**

The throttle limits sign-in attempts per address, and the lockout can be off.

**3.12.2 Inputs**

| | Input |
| :---: | --- |
| a | With the lockout off, fail two times more than the limit, then use the right password. |
| b | With a limit of two sign-ins an hour, sign in three times, then register. |
| c | With a limit of one, sign in twice from one client, forging a different forwarded address each time. |

**3.12.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each failure is 401 and never a lock. The right password answers 200. | Pass |
| b | The third answers 429 with a positive `Retry-After`. Registering is not throttled. | Pass |
| c | The second answers 429: the forged address bought nothing. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.12.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_lockout.py::LockoutSwitchedOffTests::test_wrong_passwords_past_the_limit_are_refused_but_never_locked` |
| b | `backend/apps/accounts/test_auth_throttles.py::EachScopeStandsAloneTests::test_exhausting_login_answers_429_and_leaves_registration_open` |
| c | `backend/apps/accounts/test_auth_throttles.py::ClientAddressTests::test_a_forged_forwarded_address_buys_no_new_budget` |

#### 3.13 Case 13: STD-1.3-03 Lockout (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.3 | Journey | ST | 6 | Automated | L-09 | **Pass** |

**3.13.1 Purpose**

The lockout is shown to the person signing in, on a stack with the lockout switched on.

**3.13.2 Inputs**

| | Input |
| :---: | --- |
| a | Enter three wrong passwords on the sign-in screen, then call the API with the right password. |

**3.13.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The first two say "Attempt 1 of 3" and "Attempt 2 of 3". The third opens "Account Locked" with a countdown and disables the form. The right password answers 429 while locked. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.13.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/00-account-lifecycle.spec.ts::three wrong passwords lock the account, and the screen says what the server said` |

### FR-1.4 Account Recovery

**Screens of FR-1.4, from SRS 3.0**

![Screenshot 5](diagrams/srs-sdd-v3/screens/S-1.4-forgot-password.png)
*Screenshot 5: Forgot password page (local build)*

#### 3.14 Case 14: STD-1.4-01 Reset a forgotten password

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.4 | API | ST | 2 | Automated | L-01 | **Pass** |

**3.14.1 Purpose**

A forgotten password is replaced through an emailed link, and every earlier session ends.

**3.14.2 Inputs**

| | Input |
| :---: | --- |
| a | Ask for a reset, run the mail worker, and confirm the emailed token with a new password. |
| b | Open two sessions, refresh one, then reset the password. |

**3.14.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The request answers 202 and sends nothing itself. One email is sent. Confirming answers 200 `password_reset`. The old password then answers 401 and the new one 200. | Pass |
| b | Every access and refresh token, the rotated one included, answers 401, and no session is left open. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.14.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_password_recovery.py::ResetJourneyTests::test_request_email_link_confirm_then_only_the_new_password_signs_in` |
| b | `backend/apps/accounts/test_credential_invalidation.py::CredentialTests::test_a_reset_ends_every_device_access_and_refresh_alike` |

#### 3.15 Case 15: STD-1.4-02 Recovery refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.4 | API | AM, ST | 2 | Automated | L-01 | **Pass** |

**3.15.1 Purpose**

Recovery reveals no account, and a link works once.

**3.15.2 Inputs**

| | Input |
| :---: | --- |
| a | Ask for a reset for an ordinary, unknown, locked, inactive, unverified and passwordless address. |
| b | Use a reset link twice. |

**3.15.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The same 202, body and `no-store` header for all six. | Pass |
| b | The second use answers 400 as an invalid link, and the password set by the first use still signs in. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.15.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_password_recovery.py::RequestContractTests::test_every_account_state_gets_the_identical_answer` |
| b | `backend/apps/accounts/test_password_recovery.py::ConsumptionTests::test_a_used_link_is_refused_and_the_password_stays_put` |

#### 3.16 Case 16: STD-1.4-03 Recovery boundaries

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.4 | API | BVA | 2 | Automated | L-01 | **Pass** |

**3.16.1 Purpose**

The link's life and the password length end exactly on their limits.

**3.16.2 Inputs**

| | Input |
| :---: | --- |
| a | Confirm 1,799 seconds after issue with a mismatched password, then at 1,800 seconds with a good one. |
| b | Confirm with an 11-character password, then a 12-character one. |

**3.16.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | At 1,799 the link is still valid: only the mismatch is refused. At 1,800 it is an invalid link and the old password still signs in. | Pass |
| b | 11 is refused on `new_password`. 12 answers 200. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.16.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_password_recovery.py::ConsumptionTests::test_the_link_expires_exactly_thirty_minutes_after_issue` |
| b | `backend/apps/accounts/test_password_recovery.py::PasswordPolicyTests::test_twelve_characters_is_accepted_and_eleven_refused` |

#### 3.17 Case 17: STD-1.4-04 Recovery (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.4 | Journey | ST | 6 | Automated | L-09 | **Pass** |

**3.17.1 Purpose**

Recovery works in a browser, and leaves a lockout as it was.

**3.17.2 Inputs**

| | Input |
| :---: | --- |
| a | On the Forgot password screen ask for a link, open the emailed link, set a new password, and test old and new credentials. |

**3.17.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The screen says the password was updated and offers a return to sign in. A session from before the reset answers 401. The lockout outlives the reset (429). Once lifted, the new password answers 200 and the old one 401. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.17.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/00-account-lifecycle.spec.ts::recovery by emailed link sets a new password and ends old sessions` |

### FR-1.5 Roles, Role Requests and Office Coordinators

**Screens of FR-1.5, from SRS 3.0**

![Screenshot 6](diagrams/srs-sdd-v3/screens/S-1.5-role-requests.png)
*Screenshot 6: Role requests (RDCO) (local build)*

#### 3.18 Case 18: STD-1.5-01 Who may give which role

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.5 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.18.1 Purpose**

The System Admin gives office roles and the coordinator flag, and RDCO gives Student and Adviser.

**3.18.2 Inputs**

| | Input |
| :---: | --- |
| a | As System Admin, give KTTO, ITSO, IERC and RDCO to four students. |
| b | As RDCO, make a student an Adviser. |
| c | Set the coordinator flag on an ITSO member as RDCO, then as System Admin. |

**3.18.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200, and the role is stored, each time. | Pass |
| b | 200, and the role is Adviser. | Pass |
| c | RDCO answers 403. The System Admin answers 200 and the flag is set. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.18.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_system_admin.py::WhoGivesWhichRoleTests::test_the_system_admin_gives_office_roles` |
| b | `backend/apps/accounts/test_system_admin.py::WhoGivesWhichRoleTests::test_rdco_gives_student_or_adviser_to_someone_outside_the_offices` |
| c | `backend/apps/accounts/test_system_admin.py::WhoGivesWhichRoleTests::test_only_the_system_admin_grants_the_coordinator_flag` |

#### 3.19 Case 19: STD-1.5-02 Role refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.5 | API | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.19.1 Purpose**

No one can reach a role they may not give or ask for.

**3.19.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, give each office role to a student. |
| b | As System Admin, RDCO and a Django superuser, give the System Admin role. |
| c | Register asking for System Admin, RDCO, KTTO, ITSO or IERC. |

**3.19.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403 four times, and the student stays a Student. | Pass |
| b | 403 each time, and the role is unchanged. | Pass |
| c | 400 naming `role_name` each time. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.19.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_system_admin.py::WhoGivesWhichRoleTests::test_rdco_cannot_give_an_office_role` |
| b | `backend/apps/accounts/test_system_admin.py::WhoGivesWhichRoleTests::test_nobody_gives_the_system_admin_role_through_the_api` |
| c | `backend/apps/accounts/test_system_admin.py::RegistrationRoleTests::test_only_student_or_adviser_can_be_asked_for` |

#### 3.20 Case 20: STD-1.5-03 Request and approve a role (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.5 | Journey | ST | 6 | Automated | L-09 | **Pass** |

**3.20.1 Purpose**

A registered person waits without a role until RDCO approves.

**3.20.2 Inputs**

| | Input |
| :---: | --- |
| a | Sign in before approval; have RDCO approve the request; sign in on the sign-in screen. |

**3.20.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Before approval the account has no role. After approval it has the Student role, and the screen leaves the sign-in page. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.20.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/00-account-lifecycle.spec.ts::signed in before approval, the account waits; after RDCO approves, it has the Student role` |

### FR-1.6 Account Administration

**Screens of FR-1.6, from SRS 3.0**

![Screenshot 7](diagrams/srs-sdd-v3/screens/S-1.6-users.png)
*Screenshot 7: Users page (RDCO) (local build)*

#### 3.21 Case 21: STD-1.6-01 Lock and revoke

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.6 | API | EP, ST | 2 | Automated | L-01 | **Pass** |

**3.21.1 Purpose**

Locking an account or revoking a session stops it at once, and stops only what was named.

**3.21.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, lock an account with two open sessions, then unlock it. |
| b | Revoke a live session. |
| c | With two sessions open, revoke the first. |

**3.21.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Both sessions are refused as `account_locked` and leave the active list. Unlocking revives neither, and a new sign-in works. One lock and one unlock event are written, naming RDCO and the account. | Pass |
| b | 200. Its access and refresh tokens are both refused with the revoked code. | Pass |
| c | The first is refused. The second still reads and refreshes. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.21.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_session_invalidation.py::LockingEndsSessionsTests::test_lock_ends_all_sessions_and_unlock_does_not_revive_them` |
| b | `backend/apps/accounts/test_session_revoke.py::RevokingEndsTheSessionTests::test_the_access_and_refresh_tokens_stop_working_at_once` |
| c | `backend/apps/accounts/test_session_revoke.py::RevokingEndsTheSessionTests::test_only_that_session_ends` |

#### 3.22 Case 22: STD-1.6-02 Administration refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.6 | API | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.22.1 Purpose**

An unknown session, and a System Admin, are out of RDCO's reach.

**3.22.2 Inputs**

| | Input |
| :---: | --- |
| a | Revoke a session id that does not exist. |
| b | As RDCO, lock and then unlock a System Admin. |
| c | As RDCO, revoke a System Admin's session. |

**3.22.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 404, and no revocation event is written. | Pass |
| b | 403 for both, and the account's state does not change. | Pass |
| c | 403. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.22.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_session_revoke.py::RevokingEndsTheSessionTests::test_an_unknown_session_is_a_404` |
| b | `backend/apps/accounts/test_system_admin.py::RdcoLeavesSystemAdminAccountsAloneTests::test_it_cannot_lock_or_unlock_one` |
| c | `backend/apps/accounts/test_system_admin.py::RdcoLeavesSystemAdminAccountsAloneTests::test_it_cannot_revoke_one_s_session` |

### FR-1.7 Personal Data Rights: Export and Account Deletion

**Screens of FR-1.7, from SRS 3.0**

![Screenshot 8](diagrams/srs-sdd-v3/screens/S-1.7-settings-privacy.png)
*Screenshot 8: Settings: data privacy and consent (local build)*

#### 3.23 Case 23: STD-1.7-01 Download personal data

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.7 | API | EP | 2 | Automated | L-01 | **Pass** |

**3.23.1 Purpose**

A person downloads their own data, and other people in it are never named.

**3.23.2 Inputs**

| | Input |
| :---: | --- |
| a | Request the personal data download. |
| b | Export as an owner of a paper with a co-owner and an Adviser. |

**3.23.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200, a JSON attachment marked `no-store` and `private`. | Pass |
| b | The paper shows one other owner and that it has an Adviser. Neither person's name, email or id appears anywhere in the file. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.23.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_personal_data_export.py::ExportEndpointTests::test_it_is_a_json_download_that_is_never_cached` |
| b | `backend/apps/accounts/test_personal_data_export.py::ExportContentTests::test_other_owners_and_the_adviser_are_counted_never_named` |

#### 3.24 Case 24: STD-1.7-02 Request, decide and confirm account deletion

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.7 | API | AM, EP, ST | 2 | Automated | L-01 | **Pass** |

**3.24.1 Purpose**

A deletion request is decided by the System Admin alone, and confirming removes the person's data in one act.

**3.24.2 Inputs**

| | Input |
| :---: | --- |
| a | List and decide a deletion request as RDCO, ITSO, the Adviser, a co-owner, then the System Admin. |
| b | Reject with a blank reason, then with one. |
| c | Confirm a request with nothing blocking. |

**3.24.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403 for everyone but the System Admin, who sees the request, its blockers and what they may do. | Pass |
| b | 400 for the blank. With a reason: 200, the person gets it in-app and by email, and the rejection is audited. | Pass |
| c | The account becomes "Former user", inactive, without role or usable password. Its saved papers and calls, conversations, notifications and pending requests are gone. One email goes to the address it had, and the act is audited. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.24.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_account_deletion.py::DecideTests::test_only_the_system_admin_lists_and_decides` |
| b | `backend/apps/accounts/test_account_deletion.py::DecideTests::test_a_rejection_needs_a_reason_which_the_person_receives` |
| c | `backend/apps/accounts/test_account_deletion.py::ConfirmTests::test_the_person_s_details_and_private_data_go_in_one_act` |

#### 3.25 Case 25: STD-1.7-03 Personal-data refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.7 | API | AM, DT | 2 | Automated | L-01 | **Pass** |

**3.25.1 Purpose**

The download and the deletion are refused when they should be.

**3.25.2 Inputs**

| | Input |
| :---: | --- |
| a | Request the download signed out. |
| b | Confirm deletion of an Adviser whose advisee's paper waits on them. |

**3.25.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 401. | Pass |
| b | 409 with one blocker, saying RDCO must replace the Adviser. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.25.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_personal_data_export.py::ExportEndpointTests::test_it_needs_a_signed_in_caller` |
| b | `backend/apps/accounts/test_account_deletion.py::BlockerTests::test_an_adviser_the_paper_waits_on_blocks` |

#### 3.26 Case 26: STD-1.7-04 Rate and retention boundaries

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-1.7 | API, Integration | BVA, EP | 6 | Automated | L-01 | **Pass** |

**3.26.1 Purpose**

The download limit and the retention period act exactly on their limits.

**3.26.2 Inputs**

| | Input |
| :---: | --- |
| a | With a limit of two an hour, download three times, then once as another person. |
| b | Run the retention job with a blank period over a 5,000-day-old note. |
| c | Run it over notes aged exactly the period, one second less, and one second more. |

**3.26.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The third answers 429. The other person's first answers 200. Three downloads are audited. | Pass |
| b | Nothing is erased. | Pass |
| c | Only the note one second past is erased. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.26.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_personal_data_export.py::ExportEndpointTests::test_downloads_are_rate_limited_per_person` |
| b | `backend/apps/audit/tests/test_retention.py::PeriodTests::test_a_blank_period_erases_nothing` |
| c | `backend/apps/audit/tests/test_retention.py::DownloadNotesTests::test_the_boundary_day_is_kept_and_a_second_past_it_is_erased` |

## Module 2: Records and Submission

### FR-2.1 Publish a Record

**Screens of FR-2.1, from SRS 3.0**

![Screenshot 9](diagrams/srs-sdd-v3/screens/S-2.1-publish.png)
*Screenshot 9: Publish dialog (local build)*

![Screenshot 10](diagrams/srs-sdd-v3/screens/S-2.1b-publish-leave.png)
*Screenshot 10: Publish asks before closing: "Discard what you've entered?" (local build)*

#### 3.27 Case 27: STD-2.1-01 Publish a record

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.1 | API, Integration | EP, ST | 3 | Automated | L-01 | **Pass** |

**3.27.1 Purpose**

Submitting a draft writes Version 1 and opens the Adviser's review, and every new paper is embargoed.

**3.27.2 Inputs**

| | Input |
| :---: | --- |
| a | As the owner, submit a complete draft with a named Adviser. |
| b | Create a paper and read its embargo. |

**3.27.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200. The record is `in_review`, the Adviser holds the only active assignment with an entry Seat, one Version exists, and only the Adviser is notified. | Pass |
| b | It is active, with no date. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.27.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/tests.py::SubmitOwnershipTests::test_owner_can_submit_own_draft` |
| b | `backend/apps/records/test_embargo.py::EveryPaperStartsEmbargoedTests::test_a_new_paper_is_active_with_no_date` |

#### 3.28 Case 28: STD-2.1-02 Submission refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.1 | API | AM, DT, EP, ST | 2 | Automated | L-01 | **Pass** |

**3.28.1 Purpose**

A submission that breaks a rule writes nothing.

**3.28.2 Inputs**

| | Input |
| :---: | --- |
| a | Submit a record whose owner is named as its Adviser. |
| b | Submit a record with no Adviser. |
| c | Submit the same draft twice. |
| d | Submit a paper whose title matches an earlier one by the same author; acknowledge the match; change the title; submit. |

**3.28.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400, and no assignment is opened. | Pass |
| b | 400. The record stays a draft and no workflow row is written. | Pass |
| c | The second answers 400. One assignment and one Version exist. | Pass |
| d | The first submit answers 409 `acknowledgement_required`. Acknowledging answers 200. Changing the title withdraws the acknowledgement, and with no match left the submit answers 200. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.28.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/tests.py::SubmitOwnershipTests::test_owner_cannot_be_the_adviser` |
| b | `backend/apps/records/tests.py::SubmitOwnershipTests::test_missing_adviser_is_refused_without_consent_or_workflow_writes` |
| c | `backend/apps/records/tests.py::SubmitOwnershipTests::test_submitting_twice_creates_only_one_entry_and_version` |
| d | `backend/apps/records/tests/test_manuscript_duplicates.py::test_likely_matches_require_current_acknowledgement` |

#### 3.29 Case 29: STD-2.1-03 Who sees and who creates

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.1 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.29.1 Purpose**

A draft is its creator's alone, a refusal reveals nothing, and only Students and Advisers create records.

**3.29.2 Inputs**

| | Input |
| :---: | --- |
| a | Open another person's draft as RDCO. |
| b | Open another person's draft as a student, and a record id that does not exist. |
| c | Create a record as each role. |

**3.29.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 404. | Pass |
| b | The same status and the same body. | Pass |
| c | Accepted for Student and Adviser only. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.29.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/tests.py::RecordVisibilityTests::test_office_staff_cannot_retrieve_a_draft` |
| b | `backend/apps/records/tests.py::RecordVisibilityTests::test_refusal_is_indistinguishable_from_a_missing_record` |
| c | `backend/apps/tests/test_authorization_matrix.py::AuthorizationMatrixTests::test_record_creation_is_student_and_adviser_only` |

#### 3.30 Case 30: STD-2.1-04 Draft, edit and submit (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.1 | Journey | ST | 3 | Automated | L-07 | **Pass** |

**3.30.1 Purpose**

A student's submission enters adviser-first review on a production-settings stack. This journey drives the API; it opens no page.

**3.30.2 Inputs**

| | Input |
| :---: | --- |
| a | Create a Project with three offices suggested, edit its abstract, and submit it. |

**3.30.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The Adviser's turn is active, and none of ITSO, IERC or KTTO is. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.30.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/01-thesis-project.spec.ts::draft, edit, upload and submit enter adviser-first review` |

#### 3.31 Case 31: STD-2.1-05 Co-owners by name, and document descriptions in Publish

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.1 | Component | AM, EP | 2 | Automated | L-01, L-02 | **Pass** |

**3.31.1 Purpose**

Co-owners are chosen by name, RDCO adds an owner the same way, and Publish says what each document is (IR-1386, IR-1383).

**3.31.2 Inputs**

| | Input |
| :---: | --- |
| a | Search for co-owners in Publish's picker; add one; try someone already added, the Adviser and oneself; send the owners as account ids, including people the rules refuse. |
| b | As RDCO, add an owner to a paper with the name picker. |
| c | Open Publish's document step with a long RDCO description, a short one and an empty one. |

**3.31.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Only Students are offered, each with their department; someone already added is greyed out, the Adviser is never offered, and the person filling it in cannot be removed. The server applies the same rules and refusals to account ids as before. | Pass |
| b | The chosen account becomes an owner; an existing owner is greyed out and the Adviser is never offered. | Pass |
| c | A long description shows in two lines and expands, with its links still clickable; a short one shows whole; an empty one adds nothing. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.31.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_continuation.py::ContinueCreatesALinkedDraftTests::test_owners_can_be_set_by_account_id_under_the_same_rules` |
| a | `backend/apps/records/test_rdco_acts.py::AddOwnerTests::test_by_account_id_the_same_people_are_refused_with_the_same_answers` |
| a | `frontend/src/features/records/metadata/OwnerPicker.test.tsx::searches students only, and shows each with their department` |
| a | `frontend/src/features/records/metadata/OwnerPicker.test.tsx::greys out someone already added and never offers the Adviser` |
| a | `frontend/src/features/records/metadata/OwnerPicker.test.tsx::keeps the person filling it in: their tag has no ✕` |
| b | `backend/apps/records/test_rdco_acts.py::AddOwnerTests::test_the_name_picker_adds_an_owner_by_account_id` |
| b | `frontend/src/features/records/paper-view/RdcoPaperControls.test.tsx::greys out an existing owner and never offers the Adviser (IR-1386)` |
| c | `frontend/src/features/publish/PublishDialog.test.tsx::shows a long RDCO description in two lines, expands it, and keeps its links clickable` |
| c | `frontend/src/features/publish/PublishDialog.test.tsx::shows a short manuscript description and no extra content for an empty description` |

#### 3.32 Case 32: STD-2.1-06 Publish asks by record type, and other publications while publishing

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.1 | Component | EP | 6 | Automated | L-02 | **Pass** |

**3.32.1 Purpose**

Publish asks and summarizes the fields in the chosen type's words, and a Thesis may list other publications in Details while a Proposal is asked none (IR-1405, IR-1412).

**3.32.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish a Proposal with no completion or publication year. |
| b | Choose a previously published origin, then review. |
| c | Add where else a Thesis was published in Details, then review; open Details for a Proposal. |

**3.32.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | No year is asked, and it submits without one. | Pass |
| b | Publication year appears only once prior publication is confirmed, and Review lists it. | Pass |
| c | The entry goes with the submission and Review lists it. A Proposal is asked nothing about other publications. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.32.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/publish/PublishDialog.test.tsx::asks Proposal details without completion or publication years and submits without them` |
| b | `frontend/src/features/publish/PublishDialog.test.tsx::shows publication year only after the author confirms prior publication and includes it in review` |
| c | `frontend/src/features/publish/PublishDialog.test.tsx::adds where else the paper was published, going with the submission, and Review lists it (IR-1412)` |
| c | `frontend/src/features/publish/PublishDialog.test.tsx::asks nothing about other publications for a Proposal` |

### FR-2.2 Required Documents and Templates

**Screens of FR-2.2, from SRS 3.0**

![Screenshot 11](diagrams/srs-sdd-v3/screens/S-2.2a-setup.png)
*Screenshot 11: Setup: a record type's description, requirements and templates (RDCO) (local build)*

![Screenshot 12](diagrams/srs-sdd-v3/screens/S-2.2c-add-requirement.png)
*Screenshot 12: Setup: the "Add a requirement" popup (RDCO) (local build)*

![Screenshot 13](diagrams/srs-sdd-v3/screens/S-2.2b-guidelines.png)
*Screenshot 13: Guidelines, one record type at a time (local build)*

#### 3.33 Case 33: STD-2.2-01 Set requirements and templates

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.2 | API | EP, ST | 6 | Automated | L-01 | **Pass** |

**3.33.1 Purpose**

RDCO's changes in Setup show to authors at once, and files are never lost.

**3.33.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, add a requirement with a description. |
| b | Remove a requirement that one paper's upload uses. |
| c | Put one template on a requirement, then another. |
| d | Read Guidelines for Thesis / Research. |

**3.33.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201. It is listed last, is Optional, and the addition is audited by its name and the description's length, never its text. | Pass |
| b | The answer is `hidden`. The requirement leaves every list, its upload stays on the paper that used it under its name, and a paper that never used it does not show it. | Pass |
| c | Only the second downloads. The first file is gone from storage. Two events are written, the second marked as a replacement. | Pass |
| d | Exactly the listed requirements, in RDCO's order, each with its label, description and template name. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.33.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_setup_requirements.py::RequirementTests::test_an_added_requirement_shows_at_once_at_the_end_of_the_list` |
| b | `backend/apps/documents/tests/test_setup_requirements.py::RequirementTests::test_a_used_requirement_is_hidden_and_its_files_stay_on_their_paper` |
| c | `backend/apps/documents/tests/test_setup_requirements.py::TemplateTests::test_only_the_newest_template_is_offered_and_the_old_file_goes` |
| d | `backend/apps/documents/tests/test_guidelines.py::GuidelinesTests::test_only_listed_requirements_show_in_rdcos_order` |

#### 3.34 Case 34: STD-2.2-02 Requirement refusals and roles

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.2 | API | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.34.1 Purpose**

The Manuscript stays, and Setup keeps to RDCO.

**3.34.2 Inputs**

| | Input |
| :---: | --- |
| a | Patch a record type so that its manuscript is not required. |
| b | Call every declared documents route, Setup's included, as each role. |

**3.34.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400, and no slot named Manuscript is created. | Pass |
| b | Each answers as the access table declares for that role. Setup's routes are declared for RDCO only. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.34.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_setup_requirements.py::RecordTypeTextTests::test_the_manuscript_cant_be_removed_or_made_optional` |
| b | `backend/apps/tests/test_access_matrix.py::AccessMatrixTests::test_documents_routes` |

#### 3.35 Case 35: STD-2.2-03 Required never blocks, and the template size

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.2 | API, Unit | BVA, DT | 6 | Automated | L-01 | **Pass** |

**3.35.1 Purpose**

A Required label informs and never blocks, and a template's size is checked exactly.

**3.35.2 Inputs**

| | Input |
| :---: | --- |
| a | Offer a template of 50 MB plus one byte, then exactly 50 MB. |
| b | Submit a Thesis with every Required requirement empty. |

**3.35.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The first is refused naming 50 MB. The second is accepted. | Pass |
| b | 200, and the record is in review. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.35.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_setup_requirements.py::TemplateTests::test_a_file_over_50_mb_is_refused` |
| b | `backend/apps/documents/test_upload_slot_requirements.py::RequiredNeverBlocksTests::test_a_submission_with_every_required_slot_empty_is_accepted` |

#### 3.36 Case 36: STD-2.2-04 IP documents in Setup

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.2 | Component | EP | 6 | Automated | L-01, L-02 | **Pass** |

**3.36.1 Purpose**

RDCO marks which requirements are IP documents, and of which kind (IR-1356).

**3.36.2 Inputs**

| | Input |
| :---: | --- |
| a | In Setup, mark a requirement as an IP document of a kind; read the seeded requirements. |

**3.36.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The requirement is saved with its kind. The seeded IP requirements carry their kind and the others none. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.36.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_ip_documents.py::MarkingIpDocumentsTests::test_rdco_marks_a_requirement_as_an_ip_document_in_setup` |
| a | `backend/apps/documents/tests/test_ip_documents.py::MarkingIpDocumentsTests::test_the_seeded_ip_requirements_carry_their_kind_and_the_others_none` |
| a | `frontend/src/features/setup/SetupPage.test.tsx::marks a requirement as an IP document of a kind (IR-1356)` |

### FR-2.3 Upload Checks

**Screens of FR-2.3, from SRS 3.0**

*Same screen as Screenshot 9: Publish dialog.*

#### 3.37 Case 37: STD-2.3-01 Accepted and refused files

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.3 | Unit | BVA, EP | 2 | Automated | L-01 | **Pass** |

**3.37.1 Purpose**

An upload is accepted only if it really is a PDF within the size limit.

**3.37.2 Inputs**

| | Input |
| :---: | --- |
| a | Check a real PDF. |
| b | Check a program file named `.pdf`. |
| c | Check the first 60 bytes of a real PDF. |
| d | Check a file one byte over 50 MB whose content is not a PDF. |

**3.37.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | No problem is reported. | Pass |
| b | Refused as not a PDF. | Pass |
| c | Refused as not a PDF. | Pass |
| d | Refused for its size, before its content is read. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.37.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_pdf_content.py::PdfContentTests::test_a_real_pdf_is_accepted` |
| b | `backend/apps/documents/tests/test_pdf_content.py::PdfContentTests::test_a_renamed_program_is_refused` |
| c | `backend/apps/documents/tests/test_pdf_content.py::PdfContentTests::test_a_truncated_pdf_with_no_pages_left_is_refused` |
| d | `backend/apps/documents/tests/test_pdf_content.py::PdfContentTests::test_the_size_limit_still_applies_and_is_checked_before_parsing` |

#### 3.38 Case 38: STD-2.3-02 Malware scan on upload

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.3 | API, Unit | EP, FI | 2 | Automated | L-01 | **Pass** |

**3.38.1 Purpose**

Nothing is stored unless the scanner says it is clean. The scanner here is a test double; the real one is tested under NFR-S7.

**3.38.2 Inputs**

| | Input |
| :---: | --- |
| a | As an ITSO reviewer, attach a file the scanner flags. |
| b | Attach a clean file while the scanner is down. |
| c | Read the source of every caller of the PDF check. |

**3.38.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 with "This file was flagged as unsafe and was not uploaded". Nothing reaches storage. The refusal is audited with the signature, size and SHA-256, and none of its bytes. | Pass |
| b | 400 saying file checking is temporarily unavailable. Nothing is stored. | Pass |
| c | Each also scans. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.38.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_upload_scanning.py::OfficeAttachmentScanTests::test_a_flagged_file_is_refused_stored_nowhere_and_audited` |
| b | `backend/apps/documents/tests/test_upload_scanning.py::OfficeAttachmentScanTests::test_a_scanner_that_is_down_refuses_and_stores_nothing` |
| c | `backend/apps/documents/tests/test_upload_scanning.py::EveryIntakePathScansTests::test_every_caller_of_the_pdf_check_also_scans` |

#### 3.39 Case 39: STD-2.3-03 A hidden duplicate discloses nothing

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.3 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.39.1 Purpose**

A duplicate check never tells an author about a paper they may not see.

**3.39.2 Inputs**

| | Input |
| :---: | --- |
| a | Upload a file identical to one on another student's draft; be named its co-owner; then have that draft submitted. |

**3.39.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | While it is a draft, the upload succeeds and no match is shown, even to the co-owner. Once it is in review and readable, a re-upload answers 409 and names it. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.39.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/tests/test_manuscript_duplicates.py::test_hidden_file_never_changes_an_unrelated_authors_upload_outcome` |

### FR-2.4 Versions

**Screens of FR-2.4, from SRS 3.0**

![Screenshot 14](diagrams/srs-sdd-v3/screens/S-2.4-paper-view.png)
*Screenshot 14: Paper View: a published paper's Overview; its AI Overview is unavailable because no AI vendor is reached locally (local build)*

#### 3.40 Case 40: STD-2.4-01 Versions are written and read

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.4 | API, Integration | AM, ST | 2 | Automated | L-01 | **Pass** |

**3.40.1 Purpose**

Each submission is a Version with its own manuscript, readable by those taking part, and an accepted Proposal can be continued.

**3.40.2 Inputs**

| | Input |
| :---: | --- |
| a | Enter a record with a manuscript at its Adviser. |
| b | As a seated ITSO reviewer, read Version 1 of a record that has two. |
| c | As the owner, continue an accepted Proposal as a Project. |

**3.40.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Version 1 exists, caused by the submission, naming that file. | Pass |
| b | Both Versions are listed, and Version 1's own file downloads, marked "(v1)". | Pass |
| c | 201. A draft Project linked to the Proposal, with its title, abstract, classification, Adviser, owners and authors copied, and no manuscript. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.40.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_record_versions.py::NewModelVersionTests::test_entering_at_the_adviser_writes_v1` |
| b | `backend/apps/records/test_record_versions.py::VersionReadTests::test_a_participant_who_is_not_an_owner_reads_an_earlier_version` |
| c | `backend/apps/records/test_continuation.py::ContinueCreatesALinkedDraftTests::test_the_owner_gets_a_draft_of_the_chosen_type_prefilled_from_the_proposal` |

#### 3.41 Case 41: STD-2.4-02 Version refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.4 | API | AM, ST | 2 | Automated | L-01 | **Pass** |

**3.41.1 Purpose**

Versions and continuations are closed to those who may not use them.

**3.41.2 Inputs**

| | Input |
| :---: | --- |
| a | As a reader of the published paper, read its Versions and Version 1's file. |
| b | Continue a Proposal still in review. |
| c | Continue an accepted Proposal a second time. |
| d | As the owner, then RDCO, delete a file Version 1 names. |

**3.41.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The detail lists no Versions, and the file answers 404. | Pass |
| b | 400, saying its Adviser must accept it first. | Pass |
| c | 409, saying it has already been continued. One continuation exists. | Pass |
| d | 400 saying "v1 was submitted with this file", and the file stays. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.41.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_record_versions.py::VersionReadTests::test_a_reader_of_the_published_paper_sees_no_versions_and_gets_404` |
| b | `backend/apps/records/test_continuation.py::WhoMayContinueTests::test_a_proposal_still_in_review_is_refused` |
| c | `backend/apps/records/test_continuation.py::OneContinuationTests::test_a_second_continuation_is_refused_and_makes_nothing` |
| d | `backend/apps/reviews/test_version_documents.py::DeletionTests::test_a_file_a_version_names_cant_be_deleted_by_the_owner_or_staff` |

#### 3.42 Case 42: STD-2.4-03 Compare two Versions

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.4 | Unit | BVA, EP | 6 | Automated | L-01 | **Pass** |

**3.42.1 Purpose**

A comparison of two Versions says unchanged only when nothing changed.

**3.42.2 Inputs**

| | Input |
| :---: | --- |
| a | Compare a paper with itself. |
| b | Compare with one character replaced in one word. |

**3.42.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Every section is unchanged and every count is zero. | Pass |
| b | Exactly one changed passage, marking the old word deleted and the new one inserted. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.42.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_comparison.py::TestUnchanged::test_the_same_paper_reads_unchanged` |
| b | `backend/apps/reviews/test_comparison.py::TestNeverForced::test_a_one_character_change_is_changed_never_unchanged` |

### FR-2.5 Download Requests and Watermarked Copies

**Screens of FR-2.5, from SRS 3.0**

![Screenshot 15](diagrams/srs-sdd-v3/screens/S-2.5a-download-request.png)
*Screenshot 15: Paper View, Paper tab: "Request download" for a reader who does not own the paper; the manuscript is a placeholder file (local build)*

![Screenshot 16](diagrams/srs-sdd-v3/screens/S-2.5b-download-requests.png)
*Screenshot 16: Download requests (RDCO) (local build)*

#### 3.43 Case 43: STD-2.5-01 Request, grant and watermarked download

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.5 | API | AM, BVA, EP | 2 | Automated | L-01 | **Pass** |

**3.43.1 Purpose**

A reader gets a watermarked copy by request and grant, and the exempt need none.

**3.43.2 Inputs**

| | Input |
| :---: | --- |
| a | Download as an owner, the Adviser, a seated reviewer, and a member of ITSO, IERC, KTTO and RDCO, with no request. |
| b | Approve a pending request with a 7-day setting. |
| c | Download a three-page paper under a grant. |

**3.43.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each is served, and each download is audited with the reason for the exemption. | Pass |
| b | The grant ends 7 days after the decision, and the reader can download. | Pass |
| c | Each page keeps its text and carries the reader's name, email, the date and the request number. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.43.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_download_grant.py::ExemptReadersTests::test_each_exempt_reader_downloads_with_no_request` |
| b | `backend/apps/records/test_download_grant.py::ApprovalRecordsAGrantTests::test_approving_stores_an_expiry_from_the_setting_and_the_reader_can_download` |
| c | `backend/apps/records/test_download_watermark.py::MarkedCopyTests::test_every_page_names_the_holder_of_the_grant` |

#### 3.44 Case 44: STD-2.5-02 Download refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.5 | API | AM, BVA, FI, ST | 2 | Automated | L-01 | **Pass** |

**3.44.1 Purpose**

A copy is refused to anyone without a live grant, and when it cannot be watermarked.

**3.44.2 Inputs**

| | Input |
| :---: | --- |
| a | Download with no request. |
| b | Download with a grant that has expired. |
| c | Download with a revoked grant that has not yet expired. |
| d | Download an encrypted manuscript under a live grant. |

**3.44.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Refused, reason `request_needed`. | Pass |
| b | Refused, reason `grant_expired`. | Pass |
| c | Refused, reason `request_revoked`. | Pass |
| d | Refused, and the failure is audited. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.44.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_download_grant.py::GrantTests::test_no_request_is_refused` |
| b | `backend/apps/records/test_download_grant.py::GrantTests::test_an_expired_grant_is_refused` |
| c | `backend/apps/records/test_download_grant.py::GrantTests::test_a_revoked_grant_is_refused_even_before_it_expires` |
| d | `backend/apps/records/test_download_watermark.py::FailClosedTests::test_an_encrypted_manuscript_is_refused_and_audited` |

#### 3.45 Case 45: STD-2.5-03 Who decides, and the decline note

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.5 | API | AM, BVA | 2 | Automated | L-01 | **Pass** |

**3.45.1 Purpose**

RDCO alone decides, never its own request, and a decline says why.

**3.45.2 Inputs**

| | Input |
| :---: | --- |
| a | Approve and decline, by every route, as ITSO, IERC and KTTO. |
| b | Decide an RDCO member's request as that same member. |
| c | Decline with no note on both routes, and with a blank note and a 501-character note on the first route. |

**3.45.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403, and the request stays pending. | Pass |
| b | 403, and the request stays pending with no reviewer. | Pass |
| c | 400 naming the note each time, and the request stays pending. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.45.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_download_request_decisions.py::OnlyRdcoDecidesTests::test_the_other_offices_are_refused_and_nothing_changes` |
| b | `backend/apps/records/test_download_request_decisions.py::OnlyRdcoDecidesTests::test_rdco_cannot_decide_their_own_request` |
| c | `backend/apps/records/test_download_request_notes.py::TheDeclineNoteTests::test_declining_needs_a_note_on_both_routes` |

#### 3.46 Case 46: STD-2.5-04 Read the watermark on a downloaded copy (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.5 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.46.1 Purpose**

A person can read the watermark on a downloaded copy, which text extraction cannot judge.

**3.46.2 Inputs**

| | Input |
| :---: | --- |
| a | Download a granted paper and open it in a PDF reader. |

**3.46.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The tilted mark is faint enough to read the text through, the footer is legible, and both name the right person and date. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.46.4 Test Procedure**

1. Sign in as a student (seeded account) and request a download of a published paper, with a reason.
2. Sign in as RDCO and approve it.
3. As the student, download the copy and open it in a PDF reader at 100 %.
4. Read the mark, the footer and the text under the mark on the first, a middle and the last page.

**3.46.5 Screenshot**

![Screenshot 17](diagrams/std-v3/screens/M-2.5-04.png)
*Screenshot 17: The first page of a copy a student downloaded after RDCO approved the request: the tilted mark over legible text, and the footer naming the student and the date. Local build of the pin, not the run L-13 records.*

### FR-2.6 Delete Requests

**Screens of FR-2.6, from SRS 3.0**

![Screenshot 18](diagrams/srs-sdd-v3/screens/S-2.6-delete-requests.png)
*Screenshot 18: Delete requests (RDCO) (local build)*

#### 3.47 Case 47: STD-2.6-01 Request, approve and decline a deletion

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.6 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.47.1 Purpose**

An owner's request to delete published work waits for RDCO, and either answer is carried out.

**3.47.2 Inputs**

| | Input |
| :---: | --- |
| a | As the owner, delete a published Thesis. |
| b | As RDCO, approve the request. |
| c | As RDCO, decline the request. |

**3.47.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | It is not deleted. Its status is `pending_delete`, and a pending request remembers that it was published. | Pass |
| b | The request is approved by RDCO and the record is soft-deleted. | Pass |
| c | The record is published again and not deleted. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.47.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_delete_request_queue.py::DeleteRequestJourneyTests::test_deleting_accepted_work_puts_it_on_hold_and_records_where_it_was` |
| b | `backend/apps/records/test_delete_request_queue.py::DeleteRequestJourneyTests::test_approving_it_soft_deletes_the_record` |
| c | `backend/apps/records/test_delete_request_queue.py::DeleteRequestJourneyTests::test_declining_it_restores_the_previous_status` |

#### 3.48 Case 48: STD-2.6-02 Deletion refusals and boundaries

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.6 | API | AM, BVA, DT | 2 | Automated | L-01 | **Pass** |

**3.48.1 Purpose**

Only an owner asks, a draft needs no request, and the note's length is exact.

**3.48.2 Inputs**

| | Input |
| :---: | --- |
| a | Delete a draft, a record in review and a published one as ITSO, IERC and RDCO. |
| b | As the owner, delete a draft and an archived (rejected) record. |
| c | Decline with a note one character over the limit, then at the limit. |

**3.48.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 404 for the draft and 403 for the others. Nothing is deleted or requested. | Pass |
| b | Both are soft-deleted at once, with no request. | Pass |
| c | The first answers 400 and the request stays pending. The second answers 200. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.48.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_delete_policy.py::OnlyAnOwnerDeletesTests::test_no_office_deletes_or_requests_deletion_of_a_record_that_is_not_theirs` |
| b | `backend/apps/records/test_delete_policy.py::WhatADeleteDoesTests::test_a_draft_or_rejected_record_is_gone_now` |
| c | `backend/apps/records/test_delete_request_decline_note.py::DeclineNoteTests::test_a_note_over_the_limit_is_refused_and_one_at_the_limit_is_kept` |

#### 3.49 Case 49: STD-2.6-03 A record in review is withdrawn and soft-deleted at once

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.6 | Integration | DT, EP | 3 | Automated | L-01 | **Pass** |

**3.49.1 Purpose**

SRS v3 says a record in review is withdrawn from its review and soft-deleted at once, with no request to RDCO, and the people whose review work ends are told.

**3.49.2 Inputs**

| | Input |
| :---: | --- |
| a | As the owner, delete a Thesis in review while ITSO holds it and has asked for changes. |
| b | Delete it while an ITSO reviewer holds a Seat, with a co-owner and an office's Pool (IERC's) concerned. |

**3.49.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 204. The record is soft-deleted at once. Every open assignment, Seat and revision request is withdrawn and closed by the owner, no completed round changes, and the audit log records what was withdrawn. | Pass |
| b | The seated reviewer is told their review and request are closed. The other owner is told in-app and by email; the owner who acted is not. The office's Pool is not told. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.49.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_delete_withdraws_review.py::DeletingARecordInReviewTests::test_every_open_turn_is_withdrawn_and_nothing_is_completed` |
| a | `backend/apps/audit/tests/test_workflow_events.py::RecordWithdrawnTests::test_deleting_a_record_in_review_records_what_it_withdrew` |
| b | `backend/apps/notifications/test_delete_notifications.py::WithdrawingARecordInReviewTests::test_a_seated_reviewer_is_told_their_review_and_request_are_closed` |
| b | `backend/apps/notifications/test_delete_notifications.py::WithdrawingARecordInReviewTests::test_the_other_owner_is_told_in_app_and_by_email_and_the_acting_owner_is_not` |
| b | `backend/apps/notifications/test_delete_notifications.py::WithdrawingARecordInReviewTests::test_an_office_pool_is_not_told` |

### FR-2.7 Bulk Import from Excel

**Screens of FR-2.7, from SRS 3.0**

![Screenshot 19](diagrams/srs-sdd-v3/screens/S-2.7-import.png)
*Screenshot 19: Import records (RDCO) (local build)*

#### 3.50 Case 50: STD-2.7-01 Import rows

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.7 | API | EP, FI | 5 | Automated | L-01 | **Pass** |

**3.50.1 Purpose**

RDCO imports legacy records from a workbook, a row at a time, all or nothing.

**3.50.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, import a one-row `.xlsx` workbook. |
| b | Import three rows where writing the middle row's second author fails. |

**3.50.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | One record is created, none skipped. It is published, with the row's type, years and flags, RDCO as its primary owner, and both authors. | Pass |
| b | Two records are created and one row is skipped with the reason. Nothing of the failed row exists: no record, owner or author. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.50.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_excel_import.py::ExcelImportTests::test_a_real_xlsx_upload_creates_a_published_record` |
| b | `backend/apps/records/test_excel_import.py::ImportRowIsAllOrNothingTests::test_a_failed_author_write_leaves_nothing_of_its_row_and_spares_the_others` |

#### 3.51 Case 51: STD-2.7-02 Import refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.7 | API | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.51.1 Purpose**

What is not an import creates nothing.

**3.51.2 Inputs**

| | Input |
| :---: | --- |
| a | Download the template and import it unchanged. |
| b | Import a file named `.xlsx` that is not a workbook. |
| c | Import as a student. |

**3.51.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | None created, none skipped, and no record exists. | Pass |
| b | One skipped, "Could not open file" in the log, and no record. | Pass |
| c | 403. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.51.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_excel_import.py::ImportRefusesValuesItCannotAcceptTests::test_the_template_uploaded_unchanged_imports_nothing` |
| b | `backend/apps/records/test_excel_import.py::ExcelImportTests::test_a_file_that_is_not_a_spreadsheet_is_reported_and_creates_nothing` |
| c | `backend/apps/records/tests.py::DeadPermissionKwargSweepTests::test_student_cannot_bulk_import_records` |

#### 3.52 Case 52: STD-2.7-03 Year boundaries

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.7 | API | BVA | 6 | Automated | L-01 | **Pass** |

**3.52.1 Purpose**

Years are accepted from 1900 to next year, and nothing outside.

**3.52.2 Inputs**

| | Input |
| :---: | --- |
| a | Import rows with years 1066, next year plus one, next year, and 1900. |

**3.52.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Two created (next year and 1900) and two skipped, each naming its row, column and value. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.52.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_excel_import.py::ImportRefusesValuesItCannotAcceptTests::test_a_year_outside_1900_to_next_year_skips_the_row` |

#### 3.53 Case 53: STD-2.7-04 Import a workbook saved from Excel (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.7 | Manual | EX | 6 | Manual | — | **Not executed** |

**3.53.1 Purpose**

A workbook a person saved in Excel imports through the page, which no automated test covers.

**3.53.2 Inputs**

| | Input |
| :---: | --- |
| a | Fill in the template in Excel with two rows, one of them invalid, and upload it on the Import page. |

**3.53.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | One record is created. The log names the invalid row and says why. | Not executed |

Pass when the output is exactly as expected; otherwise Fail.

**3.53.4 Test Procedure**

1. Sign in as RDCO (seeded account) and open Import records.
2. Download the template, fill in one valid and one invalid row in Excel, and save it.
3. Upload it and read the import log.
4. Open Discover and find the imported paper.

#### 3.54 Case 54: STD-2.7-05 Only RDCO imports

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.7 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.54.1 Purpose**

Only RDCO imports; other offices are refused (IR-1390).

**3.54.2 Inputs**

| | Input |
| :---: | --- |
| a | As KTTO, ITSO and IERC, import a workbook and download the template. |

**3.54.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Refused each time, and no record is created. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.54.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_excel_import.py::ImportEndpointAccessTests::test_other_offices_cannot_import_or_download_the_template` |

### FR-2.8 Discover: Browse and Search Published Records

**Screens of FR-2.8, from SRS 3.0**

![Screenshot 20](diagrams/srs-sdd-v3/screens/S-2.8-discover.png)
*Screenshot 20: Discover (local build)*

![Screenshot 21](diagrams/srs-sdd-v3/screens/S-2.8b-discover-people.png)
*Screenshot 21: Discover: People, with College, Department and Role filters (local build)*

#### 3.55 Case 55: STD-2.8-01 Search, filter and sort

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.8 | Component, Journey | DT, EP | 2 | Automated | L-02, L-07 | **Pass** |

**3.55.1 Purpose**

A reader finds published papers by words, narrows them by filters and orders them.

**3.55.2 Inputs**

| | Input |
| :---: | --- |
| a | In a browser, search for words shared by two published papers and a draft; narrow the words; search for words nobody wrote. |
| b | In a browser, filter by type and by year, reopen the same address in a new sign-in, and clear the filters. |
| c | Open Discover's Sort. |
| d | Choose a type, college, classification and IP filter. |

**3.55.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The two published papers are found and the draft is not. Narrowing leaves the one named. The last search says no research matches and offers Clear filters, which empties the search. | Pass |
| b | Each filter leaves only its papers. The reopened address shows the same words, filters and results. Clear filters restores both papers. | Pass |
| c | Best, Newest, Most viewed and Trending, opening on Newest. | Pass |
| d | Each is sent to the server under its own parameter, and the control says four are active. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.55.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/07-discover.spec.ts::search finds published papers by what they say, and never an unpublished one` |
| b | `e2e/specs/07-discover.spec.ts::filters narrow the results, the address holds them, and Clear filters undoes them` |
| c | `frontend/src/features/discover/DiscoverPage.test.tsx::offers Best, Newest, Most viewed and Trending in one Sort, opening on Newest (IR-1187)` |
| d | `frontend/src/features/discover/DiscoverPage.test.tsx::maps each filter to its query param and counts active choices in one control` |

#### 3.56 Case 56: STD-2.8-02 Only the public catalogue, and 404 for the rest

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.8 | API, Journey | AM | 2 | Automated | L-01, L-07 | **Pass** |

**3.56.1 Purpose**

Nothing unpublished shows in Discover or opens for a reader.

**3.56.2 Inputs**

| | Input |
| :---: | --- |
| a | Read the year choices as a reader, an owner and RDCO, with unpublished papers from 1999. |
| b | In a browser, open a draft's address as a reader. |

**3.56.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Only the published paper's year is offered, to all three. | Pass |
| b | No reader opens and the paper's title appears nowhere on the page. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.56.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_catalogue_facets.py::CatalogueFacetTests::test_only_the_public_catalogue_contributes` |
| b | `e2e/specs/07-discover.spec.ts::a paper that is not published is the same as a missing one to a reader` |

#### 3.57 Case 57: STD-2.8-03 Open at a page (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.8 | Journey | BVA | 6 | Automated | L-07 | **Pass** |

**3.57.1 Purpose**

A link to a page of a manuscript opens the reader at that page.

**3.57.2 Inputs**

| | Input |
| :---: | --- |
| a | Open a published paper with a page number in its address. |

**3.57.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | That page is drawn with its own text, is in view, and is the one the counter names. Page 1 is out of view. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.57.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/07-discover.spec.ts::the manuscript opens at ?page=N and lands on that page` |

#### 3.58 Case 58: STD-2.8-04 Open a paper from a search and come back (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.8 | Journey | ST | 6 | Automated | L-07 | **Pass** |

**3.58.1 Purpose**

A reader opens a paper from a search and comes back to the same search. This journey opens pages in a browser, signed in as a student the journey registered.

**3.58.2 Inputs**

| | Input |
| :---: | --- |
| a | Search Discover, wait for the address to hold the search, open the paper's card, then go Back. |

**3.58.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The paper opens at its own address with its title as the heading. Back shows Discover with the same search in the box and the paper listed. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.58.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/07-discover.spec.ts::a card opens its paper, and Back returns to the same search` |

### FR-2.9 Templates on Document Requests

**Screens of FR-2.9, from SRS 3.0**

![Screenshot 22](diagrams/srs-sdd-v3/screens/S-2.9-request-template.png)
*Screenshot 22: Request documents with a Template attached (Adviser) (local build)*

#### 3.59 Case 59: STD-2.9-01 Attach a template to a document request

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.9 | API, Component | AM, EP, ST | 6 | Automated | L-01, L-02 | **Pass** |

**3.59.1 Purpose**

Whoever requests a document can attach a template to that one request, kept as the request's own copy and offered to the owners instead of RDCO's (IR-1381, ADR-022 Amendment 11).

**3.59.2 Inputs**

| | Input |
| :---: | --- |
| a | As an office reviewer (IERC), request a document with a file as its template and send it; as the owner, open the request. |
| b | Attach one of My Templates to a request, then remove that template from My Templates. |
| c | Send a request with no template, as the earlier JSON form. |
| d | In the Request documents dialog, attach a file to a chosen document; as an Adviser pick one of My Templates; as an office reviewer look for My Templates; remove a chosen file. |

**3.59.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The owner is offered the requester's template, not RDCO's, in *Your next steps*, and downloads the file once the request is sent. | Pass |
| b | The request keeps its own copy, unchanged by the removal. | Pass |
| c | It is accepted and carries no template. | Pass |
| d | The file is sent as that document's template. Only an Adviser is offered My Templates. A chosen file can be removed. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.59.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_request_templates.py::AFileSentWithTheRequestTests::test_the_owner_downloads_the_requesters_file_once_the_request_is_sent` |
| a | `frontend/src/features/records/paper-view/NextSteps.test.tsx::offers the requester's own Template` |
| b | `backend/apps/documents/tests/test_request_templates.py::OneOfMyTemplatesTests::test_the_item_keeps_its_own_copy_when_my_templates_changes` |
| c | `backend/apps/documents/tests/test_request_templates.py::AFileSentWithTheRequestTests::test_a_request_sent_as_json_still_works_and_carries_no_template` |
| d | `frontend/src/features/document-requests/RequestDocumentDialog.test.tsx::sends a file as a chosen document's template` |
| d | `frontend/src/features/document-requests/RequestDocumentDialog.test.tsx::lets an Adviser pick one of My Templates instead` |
| d | `frontend/src/features/document-requests/RequestDocumentDialog.test.tsx::offers My Templates only to an Adviser` |
| d | `frontend/src/features/document-requests/RequestDocumentDialog.test.tsx::removes a chosen file` |

#### 3.60 Case 60: STD-2.9-02 Template refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.9 | API | AM, EP, ST | 2 | Automated | L-01 | **Pass** |

**3.60.1 Purpose**

A template the request may not carry is refused, and only those who may read the request download it.

**3.60.2 Inputs**

| | Input |
| :---: | --- |
| a | Attach a file My Templates would refuse; attach someone else's template; attach both a file and a template to one item. |
| b | Download a draft request's template as someone other than its asker; download a sent request's template as someone who cannot read the request; download a template from an item that has none. |
| c | Remove an unsent request that carries a template file. |

**3.60.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Refused each time, and no request is made. | Pass |
| b | 404 each time. | Pass |
| c | It answers 204 and the template file is gone from storage. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.60.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_request_templates.py::AFileSentWithTheRequestTests::test_a_file_my_templates_would_refuse_is_refused_and_nothing_is_asked` |
| a | `backend/apps/documents/tests/test_request_templates.py::OneOfMyTemplatesTests::test_someone_elses_template_is_refused_and_nothing_is_asked` |
| a | `backend/apps/documents/tests/test_request_templates.py::OneOfMyTemplatesTests::test_a_file_and_a_template_on_one_item_is_refused` |
| b | `backend/apps/documents/tests/test_request_templates.py::WhoDownloadsTests::test_an_unsent_draft_is_its_askers_alone` |
| b | `backend/apps/documents/tests/test_request_templates.py::WhoDownloadsTests::test_someone_who_cannot_read_the_request_gets_a_404` |
| b | `backend/apps/documents/tests/test_request_templates.py::WhoDownloadsTests::test_an_item_with_no_template_is_a_404` |
| c | `backend/apps/documents/tests/test_request_templates.py::WhoDownloadsTests::test_removing_an_unsent_request_deletes_its_template_file` |

#### 3.61 Case 61: STD-2.9-03 Attach and download a template (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.9 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.61.1 Purpose**

An Adviser attaches a template and the owner downloads it, on screen.

**3.61.2 Inputs**

| | Input |
| :---: | --- |
| a | As the Adviser, request a document with one of My Templates and send it with Finish review; as the owner, download it from the request. |

**3.61.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The owner downloads the Adviser's template, not RDCO's. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.61.4 Test Procedure**

1. On the local stack of the pin, as a seeded Adviser with one of My Templates, open a submitted paper they advise and start the review.
2. In the Documents tab, request a document, attach that template, and send it with Finish review, Comment only.
3. As the paper's owner, open the request and download its template. Confirm it is the Adviser's file.

**3.61.5 Screenshot**

![Screenshot 23](diagrams/std-v3/screens/M-2.9-03.png)
*Screenshot 23: The owner's next steps after the Adviser asked for a signed endorsement letter, with the Adviser's Template to download beside the request. Local build of the pin, not the run L-13 records.*

### FR-2.10 Record Types

**Screens of FR-2.10, from SRS 3.0**

![Screenshot 24](diagrams/srs-sdd-v3/screens/S-2.10-record-types.png)
*Screenshot 24: Setup: adding a record type, and a type RDCO added (RDCO) (local build)*

#### 3.62 Case 62: STD-2.10-01 Add and keep record types

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.10 | API | DT, EP, ST | 3 | Automated | L-01, L-02 | **Pass** |

**3.62.1 Purpose**

RDCO adds its own record types, which follow the Thesis / Research workflow, and renames, retires and restores them (IR-1380).

**3.62.2 Inputs**

| | Input |
| :---: | --- |
| a | In Setup, add a record type, open it and list its requirements. |
| b | Ask whether an added type, and a Proposal, follow the Thesis / Research rules (the rule is checked directly; no paper is submitted). |
| c | Rename an added type; retire it; retire it again; restore it. |
| d | Continue an approved Proposal as an added type, and as a retired one; start a new paper of a retired type. |

**3.62.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | It lists like the three defaults, and takes its own requirements. | Pass |
| b | The added type follows the Thesis / Research rules; the Proposal does not. | Pass |
| c | The new name shows. Once retired it is marked in the list, offered to no new paper, and kept by old ones; retiring twice records it once; Restore brings it back. | Pass |
| d | The added type is offered and accepted; a retired type is offered to nothing new and refused, while an old paper keeps it. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.62.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_setup_record_types.py::AddingARecordTypeTests::test_rdco_adds_a_type_that_lists_like_the_others` |
| a | `backend/apps/documents/tests/test_setup_record_types.py::AddingARecordTypeTests::test_rdco_can_then_list_its_requirements` |
| a | `frontend/src/features/setup/SetupPage.test.tsx::adds a type and opens it` |
| b | `backend/apps/documents/tests/test_setup_record_types.py::AddingARecordTypeTests::test_an_added_type_follows_the_thesis_rules_and_a_proposal_does_not` |
| c | `backend/apps/documents/tests/test_setup_record_types.py::ChangingATypeTests::test_rdco_renames_its_own_type` |
| c | `backend/apps/documents/tests/test_setup_record_types.py::ChangingATypeTests::test_retiring_hides_it_from_new_papers_and_keeps_old_ones` |
| c | `backend/apps/documents/tests/test_setup_record_types.py::ChangingATypeTests::test_rdco_restores_a_retired_type` |
| c | `backend/apps/documents/tests/test_setup_record_types.py::ChangingATypeTests::test_retiring_twice_records_it_once` |
| c | `frontend/src/features/setup/SetupPage.test.tsx::renames its own type, and retires it after confirming` |
| c | `frontend/src/features/setup/SetupPage.test.tsx::marks a retired type in the list and offers Restore` |
| d | `backend/apps/records/test_continuation.py::ContinuingAsAnAddedTypeTests::test_a_proposal_continues_as_a_type_rdco_added` |
| d | `backend/apps/records/test_continuation.py::ContinuingAsAnAddedTypeTests::test_a_retired_type_is_refused` |
| d | `backend/apps/documents/tests/test_setup_record_types.py::ChangingATypeTests::test_a_new_paper_cant_use_a_retired_type_but_an_old_one_keeps_it` |
| d | `frontend/src/features/records/ContinueProposal.test.tsx::offers every type but a Proposal, RDCO's own included, and no retired one (IR-1380)` |

#### 3.63 Case 63: STD-2.10-02 Record type refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.10 | API | AM, EP | 2 | Automated | L-01, L-02 | **Pass** |

**3.63.1 Purpose**

A type needs a unique name, only RDCO adds one, and the defaults stay fixed.

**3.63.2 Inputs**

| | Input |
| :---: | --- |
| a | Add a type with no name, and with an existing name in another case; add one as another role; rename or retire a default. |

**3.63.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Refused each time, and the screen shows the server's reason beside the name. A default offers neither rename nor retire. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.63.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_setup_record_types.py::AddingARecordTypeTests::test_a_name_is_required_and_unique_whatever_the_case` |
| a | `backend/apps/documents/tests/test_setup_record_types.py::AddingARecordTypeTests::test_only_rdco_adds_one` |
| a | `backend/apps/documents/tests/test_setup_record_types.py::ChangingATypeTests::test_the_defaults_cant_be_renamed_or_retired` |
| a | `frontend/src/features/setup/SetupPage.test.tsx::says a default type can't be renamed or retired, and offers neither` |
| a | `frontend/src/features/setup/SetupPage.test.tsx::shows the server's refusal beside the new type's name` |

### FR-2.11 Areas

**Screens of FR-2.11, from SRS 3.0**

![Screenshot 25](diagrams/srs-sdd-v3/screens/S-2.11-areas.png)
*Screenshot 25: Setup: Areas, with the papers and Calls that carry each (RDCO) (local build)*

#### 3.64 Case 64: STD-2.11-01 Keep the Areas

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.11 | API | EP, ST | 6 | Automated | L-01, L-02 | **Pass** |

**3.64.1 Purpose**

RDCO keeps the list of Areas that papers, Calls and readers' interests use (IR-1397).

**3.64.2 Inputs**

| | Input |
| :---: | --- |
| a | In Setup, add an Area with extra spaces in its name; read the list. |
| b | Rename an Area used by a paper and a Call. |
| c | Retire an Area, then restore it. |

**3.64.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Saved with its name tidied, and Setup shows how many papers and Calls carry each Area, retired ones apart. | Pass |
| b | The new name shows on both, and Setup says so. | Pass |
| c | It is listed as retired, saying what already has it keeps it, and Restore brings it back. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.64.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_setup_areas.py::AddingAndRenamingTests::test_rdco_adds_an_area_with_its_name_tidied` |
| a | `backend/apps/documents/tests/test_setup_areas.py::AddingAndRenamingTests::test_setup_says_how_many_papers_and_calls_carry_each_area` |
| a | `frontend/src/features/setup/AreasSection.test.tsx::lists Areas in use and retired ones apart, each with how much carries it` |
| a | `frontend/src/features/setup/AreasSection.test.tsx::adds an Area and says it can be chosen` |
| b | `backend/apps/documents/tests/test_setup_areas.py::AddingAndRenamingTests::test_a_rename_shows_on_every_paper_and_call_that_uses_it` |
| b | `frontend/src/features/setup/AreasSection.test.tsx::renames an Area, saying the new name shows everywhere it is used` |
| c | `backend/apps/documents/tests/test_setup_areas.py::RetiringTests::test_a_retired_area_is_listed_as_retired_and_can_be_restored` |
| c | `frontend/src/features/setup/AreasSection.test.tsx::retires an Area, saying what already has it keeps it` |

#### 3.65 Case 65: STD-2.11-02 Retired Areas

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.11 | API | DT | 6 | Automated | L-01, L-02 | **Pass** |

**3.65.1 Purpose**

What already has a retired Area keeps it, and nothing newly takes it.

**3.65.2 Inputs**

| | Input |
| :---: | --- |
| a | Give a retired Area to a new paper, a Call and a reader's interests; check the choices an import accepts; edit a paper and a Call that already have it. |

**3.65.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Refused for anything new, the import's choices included; kept where it already was. Pickers leave it out except where it is already chosen. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.65.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_setup_areas.py::RetiringTests::test_a_paper_keeps_a_retired_area_but_cannot_newly_take_one` |
| a | `backend/apps/documents/tests/test_setup_areas.py::RetiringTests::test_a_call_keeps_a_retired_area_but_cannot_newly_take_one` |
| a | `backend/apps/documents/tests/test_setup_areas.py::RetiringTests::test_a_reader_cannot_newly_choose_a_retired_interest_but_keeps_one` |
| a | `backend/apps/documents/tests/test_setup_areas.py::RetiringTests::test_an_import_does_not_accept_a_retired_area` |
| a | `frontend/src/lib/areas.test.ts::leaves a retired Area out` |
| a | `frontend/src/lib/areas.test.ts::keeps a retired Area the paper or Call already has` |
| a | `frontend/src/features/opportunities/MyCallsPage.test.tsx::offers a retired Area only where the call already has it (IR-1397)` |

#### 3.66 Case 66: STD-2.11-03 Area refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.11 | API | AM, EP | 2 | Automated | L-01, L-02 | **Pass** |

**3.66.1 Purpose**

An Area needs a unique name, and only RDCO changes the list.

**3.66.2 Inputs**

| | Input |
| :---: | --- |
| a | Add an Area with no name, and with an existing name in another case or spacing; change the list as another role. |

**3.66.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Refused each time, and the screen shows the server's reason. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.66.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_setup_areas.py::AddingAndRenamingTests::test_a_name_is_required_and_unique_whatever_the_case_or_spacing` |
| a | `backend/apps/documents/tests/test_setup_areas.py::AddingAndRenamingTests::test_only_rdco_changes_the_list` |
| a | `frontend/src/features/setup/AreasSection.test.tsx::shows the server's reason when a name is taken` |

### FR-2.12 Also Published In

**Screens of FR-2.12, from SRS 3.0**

![Screenshot 26](diagrams/srs-sdd-v3/screens/S-2.12a-also-published-in.png)
*Screenshot 26: A paper's Also published in card, with an entry waiting for RDCO (owner) (local build)*

![Screenshot 27](diagrams/srs-sdd-v3/screens/S-2.12b-publication-entries.png)
*Screenshot 27: Publication entries, RDCO's queue (local build)*

#### 3.67 Case 67: STD-2.12-01 List and decide Also published in

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.12 | API | AM, EP, ST | 2 | Automated | L-01, L-02 | **Pass** |

**3.67.1 Purpose**

Owners list where else a paper was published, and RDCO approves or declines each entry before it is public (IR-1387, ADR-076).

**3.67.2 Inputs**

| | Input |
| :---: | --- |
| a | Add an entry to a Thesis, a Project, a paper of an added type and a Proposal; add one with neither DOI nor link, and one with a level. |
| b | As an owner, add an entry; read it as the owner, RDCO and a reader. |
| c | As RDCO, approve one entry and decline another with no reason, then with one. |
| d | As an owner, change an approved entry; RDCO declines the change; edit a declined entry. |
| e | As an owner, remove an entry; as RDCO, edit one; as a reader, try to edit. |
| f | Download an owner's personal data. |

**3.67.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Every type but the Proposal takes it. An entry needs a DOI or a link; a level is optional. | Pass |
| b | It waits for RDCO. Only owners and RDCO see it, the owner marked as waiting. | Pass |
| c | The approved entry is public, with no review fields. A decline needs a reason, which the owners see and are told. | Pass |
| d | The change waits while the approved entry stays public, and declining it keeps the approved one. An edited declined entry goes back to RDCO. | Pass |
| e | The owner's removal and RDCO's edit stand at once; the reader is refused. | Pass |
| f | It lists their entries. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.67.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_a_thesis_project_or_added_type_takes_entries_and_a_proposal_does_not` |
| a | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_an_entry_needs_a_doi_or_a_link_and_takes_an_optional_level` |
| b | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_a_new_entry_waits_for_rdco_and_only_owners_and_rdco_see_it` |
| b | `frontend/src/features/records/paper-view/AlsoPublishedIn.test.tsx::adds an entry, which is sent to RDCO` |
| b | `frontend/src/features/records/paper-view/AlsoPublishedIn.test.tsx::sees an entry waiting for RDCO and a declined one with RDCO's reason` |
| c | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_approving_makes_it_public_with_no_review_fields` |
| c | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_declining_needs_a_reason_which_the_owners_see_and_are_told` |
| c | `frontend/src/features/admin/PublicationEntriesPage.test.tsx::approves an entry and reads the queue again` |
| c | `frontend/src/features/admin/PublicationEntriesPage.test.tsx::declines with a reason the owners are sent` |
| c | `frontend/src/features/records/paper-view/AlsoPublishedIn.test.tsx::sees an approved entry with its DOI and link to follow` |
| d | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_an_owners_change_to_an_approved_entry_waits_while_the_approved_one_stays_public` |
| d | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_declining_a_change_keeps_the_approved_entry` |
| d | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_editing_a_declined_entry_sends_it_back_to_rdco` |
| d | `frontend/src/features/admin/PublicationEntriesPage.test.tsx::lists a new entry and a change, showing the change beside what is public` |
| e | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_an_owner_removes_an_entry_at_once` |
| e | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_rdcos_edit_stands_at_once_and_a_reader_cannot_edit` |
| f | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_the_owners_personal_data_export_lists_the_entries` |

#### 3.68 Case 68: STD-2.12-02 Also published in refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.12 | API | AM | 2 | Automated | L-01, L-02 | **Pass** |

**3.68.1 Purpose**

Only owners add entries, and only waiting entries are decided.

**3.68.2 Inputs**

| | Input |
| :---: | --- |
| a | Add an entry to a paper one does not own; decide an entry already decided. |

**3.68.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Refused each time, and the dialog keeps the server's reason. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.68.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_someone_who_does_not_own_the_paper_cannot_add_to_it` |
| a | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_only_waiting_entries_can_be_decided` |
| a | `frontend/src/features/records/paper-view/AlsoPublishedIn.test.tsx::keeps the server's reason in the dialog when an entry is refused` |

#### 3.69 Case 69: STD-2.12-03 Entries added while publishing go with the submission

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-2.12 | API, Component | DT, ST | 6 | Automated | L-01, L-02 | **Pass** |

**3.69.1 Purpose**

An entry added to a draft skips RDCO's queue, is seen by the paper's reviewers, and is public once the paper is published; one added after submitting still waits (IR-1412, ADR-076 as amended).

**3.69.2 Inputs**

| | Input |
| :---: | --- |
| a | Add an entry to a draft and submit the paper. |
| b | Publish it; then change the entry as an owner. |
| c | Change the entry before publication. |
| d | Add an entry after submitting, and publish. |
| e | Open the Overview as a reviewer, and the draft's card as an owner. |

**3.69.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Its state is *Public once the paper is published*; RDCO's queue is empty and approving it is refused (400); the Adviser and RDCO see it. | Pass |
| b | A reader sees it with no review fields and the owner sees it approved; the change then waits for RDCO while the approved text stays public. | Pass |
| c | It stays with the submission, and RDCO's queue stays empty. | Pass |
| d | It waits for RDCO, and a reader sees nothing. | Pass |
| e | Under the abstract the reviewer sees the authors' entry marked not yet public, with nothing to change, and nothing waiting or declined; on a draft the owner's entry is saved with the submission, not sent to RDCO. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.69.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_an_entry_added_on_a_draft_skips_rdcos_queue_and_its_reviewers_see_it` |
| b | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_it_is_public_once_the_paper_is_published_with_no_further_act` |
| c | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_an_owners_change_before_publication_stays_with_the_submission` |
| d | `backend/apps/records/test_external_publications.py::ExternalPublicationTests::test_an_entry_added_after_submitting_still_waits_for_rdco` |
| e | `frontend/src/features/records/paper-view/AlsoPublishedIn.test.tsx::under the abstract, a reviewer sees an authors' entry marked as not yet public, and nothing to change` |
| e | `frontend/src/features/records/paper-view/AlsoPublishedIn.test.tsx::under the abstract, leaves out entries waiting for RDCO or declined, and shows nothing when none is left` |
| e | `frontend/src/features/records/paper-view/AlsoPublishedIn.test.tsx::on a draft, an owner's entry is saved with the submission, not sent to RDCO` |

## Module 3: Review Workflow (thesis core)

### FR-3.1 Adviser-First Review

![Figure 3](diagrams/srs-sdd-v3/png/V-03-record-states.png)
*Figure 3: The record states the Module 3 cases move between (SDD v3's figure V-3, drawn at the pin)*

**Screens of FR-3.1, from SRS 3.0**

![Screenshot 28](diagrams/srs-sdd-v3/screens/S-3.1a-my-reviews.png)
*Screenshot 28: My Reviews (Adviser) (local build)*

![Screenshot 29](diagrams/srs-sdd-v3/screens/S-3.1b-adviser-review.png)
*Screenshot 29: Review workspace (Adviser): Accept & send, to the offices it needs or straight to RDCO (local build)*

![Screenshot 30](diagrams/srs-sdd-v3/screens/S-3.1c-request-changes.png)
*Screenshot 30: Finish review: "Request changes", which always asks for a new version and sends any draft document requests (Adviser). Its line "send documents you name, or both" predates ADR-022 Amendment 9 (Appendix C) (local build)*

#### 3.70 Case 70: STD-3.1-01 Adviser-first entry and Proposal decision

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.1 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.70.1 Purpose**

A Thesis enters review with its Adviser alone, and the Adviser alone decides a Proposal.

**3.70.2 Inputs**

| | Input |
| :---: | --- |
| a | Submit a Thesis. |
| b | As the Adviser, accept a Proposal with a comment. |

**3.70.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | `in_review`, the Adviser is the only active party, with an entry Seat, and the owner's tracker reads `submitted`. | Pass |
| b | `approved`. RDCO never gets an assignment. The Adviser's assignment and Seat are complete, and the review holds the comment. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.70.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_routing.py::EntryTests::test_a_new_model_thesis_enters_at_its_adviser_with_an_entry_seat` |
| b | `backend/apps/reviews/test_proposal_decision.py::AcceptTests::test_the_adviser_accepts_and_it_rests_approved_with_no_rdco` |

#### 3.71 Case 71: STD-3.1-02 Reject with a reason

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.1 | API | EP | 3 | Automated | L-01 | **Pass** |

**3.71.1 Purpose**

A rejection must say why, and the owner is told.

**3.71.2 Inputs**

| | Input |
| :---: | --- |
| a | Reject a Thesis as its Adviser with a blank reason, then with one. |

**3.71.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Blank: 400, still in review, no review written. With a reason: `rejected`, the owner's notice carries the reason, and the paper is neither listed nor readable to others. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.71.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_decisions.py::AdviserRejectsTests::test_a_rejection_needs_a_reason` |
| a | `backend/apps/reviews/test_decisions.py::AdviserRejectsTests::test_rejected_archived_and_the_owner_is_told_why` |

#### 3.72 Case 72: STD-3.1-03 Adviser-stage refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.1 | API | AM, DT, EP | 2 | Automated | L-01 | **Pass** |

**3.72.1 Purpose**

At the Adviser's stage, nobody else decides and no shortcut exists.

**3.72.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish and keep unlisted a Proposal, as its Adviser. |
| b | Route a Proposal to ITSO. |
| c | Accept a record as its owner and as an ITSO member. |
| d | Publish a Thesis and a Project as the Adviser. |
| e | Send with a blank reason, then with no target. |
| f | Accept a Proposal as RDCO, ITSO, IERC and KTTO. |
| g | As the Adviser, send a Thesis to ITSO and RDCO together. |

**3.72.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 naming Proposal each time, still in review. | Pass |
| b | 400, and the Adviser is still the only active party. | Pass |
| c | 403 for both. | Pass |
| d | 400 naming RDCO each time, still in review. | Pass |
| e | 400 for both, and the Adviser still holds it. | Pass |
| f | 403 for each, still in review. | Pass |
| g | 400 "Send it to the offices that need to review it, or straight to RDCO, not both." | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.72.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_proposal_decision.py::OutcomeTests::test_a_proposal_is_never_published_or_kept_unlisted` |
| b | `backend/apps/reviews/test_routing.py::RefusalTests::test_routing_a_proposal_is_refused` |
| c | `backend/apps/reviews/test_routing.py::AcceptAndRouteTests::test_only_the_records_adviser_may_accept` |
| d | `backend/apps/reviews/test_decisions.py::OnlyRdcoPublishesTests::test_the_adviser_may_not_publish_a_thesis_or_project` |
| e | `backend/apps/reviews/test_routing.py::RefusalTests::test_a_missing_reason_or_no_target_is_refused` |
| f | `backend/apps/reviews/test_proposal_decision.py::RefusalTests::test_rdco_and_the_offices_are_refused` |
| g | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_adviser_sends_to_offices_or_straight_to_rdco_never_both` |

#### 3.73 Case 73: STD-3.1-04 Decisions wait on an open revision request

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.1 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.73.1 Purpose**

A Decision cannot overtake an open revision request.

**3.73.2 Inputs**

| | Input |
| :---: | --- |
| a | Request changes on a Proposal, then accept it and reject it. |

**3.73.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 "Waiting on the author" for both, and the record's own detail says the decision is blocked for that reason. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.73.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_proposal_decision.py::RevisionOpenTests::test_accept_and_reject_wait_on_an_open_revision_request` |

#### 3.74 Case 74: STD-3.1-05 The Adviser sends a Thesis to the offices, or straight to RDCO (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.1 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.74.1 Purpose**

A person sees the Adviser's two paths on screen as SRS v3 describes them (ADR-078 §1).

**3.74.2 Inputs**

| | Input |
| :---: | --- |
| a | Send a submitted Thesis to ITSO and IERC from the Finish review dialog, with a reason. |
| b | Send another straight to RDCO. |

**3.74.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | *Where does it go next?* has neither path chosen, and nothing can be sent until a path, an office and a reason are given. Afterwards the record leaves the Adviser's To review, ITSO's and IERC's My Reviews show it, and the Review tab shows the Adviser complete and both offices active with the reason; RDCO has no turn. | Pass |
| b | RDCO's My Reviews shows it, and the Review tab shows the Adviser complete and RDCO active. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.74.4 Test Procedure**

1. As a student (seeded account), publish two Thesis / Research records naming the seeded Adviser.
2. As the Adviser, open My Reviews, open the first record and start the review.
3. Choose Finish review, Accept & send, and Choose where it goes…; try to send with no path, then with the offices path and no office, then with no reason.
4. Choose To the offices that need to review it, tick ITSO and IERC, give a reason and send.
5. Repeat for the second record with Straight to RDCO.
6. As ITSO, IERC and RDCO, open My Reviews and each record's Review tab.

**3.74.5 Screenshot**

![Screenshot 31](diagrams/std-v3/screens/M-3.1-05.png)
*Screenshot 31: The Adviser's Details tab after sending the paper to ITSO and IERC: both offices waiting for a reviewer, KTTO not requested, RDCO awaiting. Local build of the pin, not the run L-13 records.*

#### 3.75 Case 75: STD-3.1-06 Continue an approved Proposal

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.1 | API | AM, ST | 2 | Automated | L-01, L-02 | **Pass** |

**3.75.1 Purpose**

An approved Proposal's continuation is resumed while it is a draft, and nobody else learns more than they should (IR-1389).

**3.75.2 Inputs**

| | Input |
| :---: | --- |
| a | As the owner who continued an approved Proposal, open the Proposal while the continuation is a draft; submit it; delete a draft continuation; discard one. |
| b | Open the Proposal as a co-owner, and as someone who does not own it. |

**3.75.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Resume is offered instead of Continue and opens the draft. Once the continuation is no longer a draft (the test publishes it) it is not offered to resume. Deleting or discarding the draft brings Continue back, and the database allows a new continuation only beside a deleted one. | Pass |
| b | The co-owner is told who started the continuation, with nothing to open. Someone else is told nothing. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.75.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_continuation.py::StartedContinuationTests::test_the_owner_who_started_it_can_resume_it_instead_of_continuing_again` |
| a | `backend/apps/records/test_continuation.py::StartedContinuationTests::test_a_submitted_continuation_is_no_longer_a_draft_to_resume` |
| a | `backend/apps/records/test_continuation.py::StartedContinuationTests::test_deleting_the_draft_brings_the_continue_buttons_back` |
| a | `backend/apps/records/test_continuation.py::OneContinuationTests::test_a_discarded_draft_lets_the_proposal_be_continued_again` |
| a | `backend/apps/records/test_continuation.py::OneContinuationTests::test_the_database_allows_a_new_continuation_only_beside_a_deleted_one` |
| a | `frontend/src/features/records/ContinueProposal.test.tsx::offers its creator Resume instead of the Continue buttons, and opens the draft (IR-1389)` |
| b | `backend/apps/records/test_continuation.py::StartedContinuationTests::test_a_co_owner_learns_who_started_it_but_gets_nothing_to_open` |
| b | `backend/apps/records/test_continuation.py::StartedContinuationTests::test_someone_who_does_not_own_the_proposal_is_told_nothing` |
| b | `frontend/src/features/records/ContinueProposal.test.tsx::tells a co-owner who started it, with nothing to open (IR-1389)` |

#### 3.76 Case 76: STD-3.1-07 The Adviser sends to the offices, or straight to RDCO

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.1 | API, Component | DT, ST | 3 | Automated | L-01, L-02 | **Pass** |

**3.76.1 Purpose**

The Adviser chooses where an accepted Thesis or Project goes next: the specialist offices it needs, or RDCO alone, never both, with nothing chosen for them (ADR-078 §1, IR-1413).

**3.76.2 Inputs**

| | Input |
| :---: | --- |
| a | As the Adviser, send a Thesis to ITSO and IERC; send another straight to RDCO. |
| b | Ask the server which targets the Adviser may choose. |
| c | Open the Adviser's send dialog; choose a path; choose the offices path and tick ITSO with an officer and IERC; choose the RDCO path instead. |

**3.76.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | ITSO and IERC are active and RDCO has no assignment. Sent straight to RDCO, only RDCO is active. | Pass |
| b | ITSO, IERC, KTTO and RDCO, in that order, with RDCO's members. | Pass |
| c | Neither path is chosen at first and nothing can be sent. The offices path sends exactly the offices ticked, with the officer named, and never RDCO; the RDCO path sends RDCO alone and suggests no office. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.76.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_adviser_sends_to_offices_or_straight_to_rdco_never_both` |
| a | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_send_opens_only_rdco_and_preserves_suggestions` |
| b | `backend/apps/reviews/test_routing.py::RoutingOptionsTests::test_the_adviser_sees_the_offices_and_rdco_with_their_members` |
| c | `frontend/src/features/records/paper-view/RouteDialog.test.tsx::chooses nothing for the Adviser: no path, no office, and nothing to send` |
| c | `frontend/src/features/records/paper-view/RouteDialog.test.tsx::sends to the offices the Adviser ticks, never to RDCO with them` |
| c | `frontend/src/features/records/paper-view/RouteDialog.test.tsx::sends straight to RDCO's pool, and suggests no office` |

### FR-3.2 RDCO Reviews Last and Decides

**Screens of FR-3.2, from SRS 3.0**

![Screenshot 32](diagrams/srs-sdd-v3/screens/S-3.2a-rdco-decide.png)
*Screenshot 32: RDCO's view of a record ready to decide, with its embargo card (local build)*

![Screenshot 33](diagrams/srs-sdd-v3/screens/S-3.2b-rdco-offices-reviewing.png)
*Screenshot 33: RDCO's view while an office still reviews: the Decision waits, and Readiness names the office (local build)*

![Screenshot 34](diagrams/srs-sdd-v3/screens/S-3.2c-rdco-finish-review.png)
*Screenshot 34: RDCO's Finish review: every decision in one dialog; Accept & publish is unavailable while the paper is under embargo (local build)*

#### 3.77 Case 77: STD-3.2-01 RDCO routes to offices in parallel

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | API | DT, ST | 3 | Automated | L-01 | **Pass** |

**3.77.1 Purpose**

At its turn, RDCO may still request several offices in one act, and an office may request another.

**3.77.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, route to ITSO and IERC a Thesis the Adviser sent straight to RDCO. |
| b | As a seated ITSO reviewer, request KTTO. |

**3.77.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | RDCO, ITSO and IERC are active, each office in its Pool with a pending clearance. The history reads submitter to Adviser, Adviser to RDCO, RDCO to ITSO and IERC. Both offices and the owner are notified. | Pass |
| b | RDCO, ITSO and KTTO are active: ITSO keeps its own turn. One routing event comes from ITSO. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.77.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_routing.py::AcceptAndRouteTests::test_the_adviser_sends_to_rdco_which_requests_two_offices` |
| b | `backend/apps/reviews/test_routing.py::OnwardRoutingTests::test_an_itso_seat_holder_routes_to_ktto_and_keeps_its_own_turn` |

#### 3.78 Case 78: STD-3.2-02 Routing refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | API | DT, ST | 3 | Automated | L-01 | **Pass** |

**3.78.1 Purpose**

Only the routes in SRS v3's graph exist.

**3.78.2 Inputs**

| | Input |
| :---: | --- |
| a | As the Adviser, send to ITSO and RDCO together, then to the Adviser, the retired intake and a nonsense value; as ITSO, route to ITSO. |
| b | As ITSO, request KTTO twice, then KTTO with a named officer. |

**3.78.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 every time. | Pass |
| b | The second answers 400. The third answers 200. KTTO has one assignment, and the named officer holds a nominated Seat. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.78.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_routing.py::RefusalTests::test_targets_outside_the_graph_are_refused` |
| b | `backend/apps/reviews/test_routing.py::OnwardRoutingTests::test_routing_to_an_office_that_holds_it_opens_no_second_assignment` |

#### 3.79 Case 79: STD-3.2-03 RDCO's outcomes

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | API | ST | 2 | Automated | L-01 | **Pass** |

**3.79.1 Purpose**

RDCO publishes or keeps a paper unlisted.

**3.79.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, publish a Thesis the Adviser sent. |
| b | As RDCO, keep it unlisted. |

**3.79.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | `published`, with RDCO's review and comment stored and RDCO's assignment closed by that review. | Pass |
| b | `completed`, shown as Unlisted. Out of Discover, unreadable to a reader and to Ask IRIS. Open to the owner, the Adviser, ITSO and RDCO. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.79.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_decisions.py::OnlyRdcoPublishesTests::test_rdco_publishes_once_the_adviser_sends_it` |
| b | `backend/apps/reviews/test_decisions.py::RdcoOutcomeTests::test_keep_unlisted_is_out_of_discover_but_its_participants_open_it` |

#### 3.80 Case 80: STD-3.2-04 Who may not decide

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.80.1 Purpose**

Everyone but a seated RDCO member is refused a Decision.

**3.80.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish as a seated ITSO reviewer. |
| b | Reject as the Adviser after the record went to RDCO. |
| c | Publish as RDCO while the record is still the Adviser's. |

**3.80.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403. | Pass |
| b | 403 naming RDCO, still in review. | Pass |
| c | 403, still in review. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.80.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_decisions.py::RefusalTests::test_offices_are_refused` |
| b | `backend/apps/reviews/test_decisions.py::AfterRoutingTests::test_once_sent_to_rdco_the_adviser_may_not_reject` |
| c | `backend/apps/tests/test_authorization_matrix.py::OwnershipMatrixTests::test_rdco_decides_only_where_it_holds_a_seat` |

#### 3.81 Case 81: STD-3.2-11 RDCO decides only once every office has cleared

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | API | DT, ST | 3 | Automated | L-01 | **Pass** |

**3.81.1 Purpose**

RDCO reviews last: while an office is still reviewing, unclaimed, asking for changes or not cleared, every RDCO Decision is refused with the reason in words, and Readiness shows that office as a blocker (ADR-078 §3, IR-1413).

**3.81.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, route to ITSO and IERC; with ITSO cleared and IERC reviewing, publish; then with IERC cleared, publish. |
| b | As RDCO, decide while IERC has asked the owner for a revision. |
| c | As RDCO, decide while ITSO reviews and IERC's Pool is unclaimed, and read Readiness. |
| d | Across nine review states, compare what Readiness says with whether the Decision is accepted. |

**3.81.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | While IERC reviews: the detail's blocked reason and the 400 both say "IERC is still reviewing it". Once IERC clears: 200, and ITSO's clearance is still cleared. | Pass |
| b | Readiness is blocked and the reject is refused; IERC's request stays open. | Pass |
| c | ITSO's reviewing card and IERC's unclaimed card are blockers, the headline is "You can't decide yet.", and neither says a Decision would close it. | Pass |
| d | A Decision is accepted exactly when Readiness was ready, and every refusal matches a blocker Readiness already showed. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.81.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_rdco_decides_only_once_every_office_it_asked_has_cleared` |
| a | `backend/apps/reviews/test_decisions.py::OpenWorkClosesTests::test_an_office_still_reviewing_refuses_the_decision_and_keeps_its_round` |
| b | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_rdco_waits_for_an_office_whose_revision_request_is_open` |
| c | `backend/apps/reviews/test_readiness.py::PartiesReviewingAndUnclaimedPoolsTests::test_rdco_sees_itso_reviewing_and_ierc_unclaimed_as_blockers` |
| c | `backend/apps/reviews/test_readiness.py::PartiesReviewingAndUnclaimedPoolsTests::test_rdco_is_not_told_a_decision_closes_an_office` |
| d | `backend/apps/reviews/test_readiness.py::ReadinessExplainsEveryRefusalTests::test_a_refused_decision_is_always_explained_by_a_blocker_already_shown` |

#### 3.82 Case 82: STD-3.2-12 RDCO's turn opens by itself, and a Decision closes RDCO's own work

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.82.1 Purpose**

Once every office the Adviser chose has cleared, IRIS opens RDCO's turn in its Pool; when RDCO already holds the paper nothing new opens; and a Decision closes only RDCO's own open work (ADR-078 §2–§3).

**3.82.2 Inputs**

| | Input |
| :---: | --- |
| a | The Adviser sends to ITSO and IERC; ITSO clears; then IERC clears. |
| b | RDCO already holds the paper and asked ITSO; ITSO clears. |
| c | RDCO publishes while a second RDCO member holds an unfinished Seat and RDCO has asked the owner for a document. |

**3.82.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | After ITSO alone, only IERC is active and RDCO has no assignment. After IERC, only RDCO is active, its routing event reads "Every office it was sent to has cleared it.", and its claim leads to "Every office has cleared it. Ready for RDCO's Decision." with nothing blocked. | Pass |
| b | RDCO keeps its one assignment, no routing event is added, and RDCO is told ITSO finished. | Pass |
| c | RDCO's assignment completes; the colleague's Seat and the document request are withdrawn, each naming the Decision; the owner and the colleague are told. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.82.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_rdco_opens_by_itself_once_every_office_has_cleared` |
| a | `backend/apps/reviews/test_readiness.py::ReadinessTests::test_rdco_is_told_every_office_has_cleared` |
| b | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_office_completion_does_not_open_or_recreate_rdco` |
| c | `backend/apps/reviews/test_decisions.py::OpenWorkClosesTests::test_every_other_assignment_seat_and_request_is_withdrawn` |
| c | `backend/apps/reviews/test_decisions.py::OpenWorkClosesTests::test_the_owners_and_the_reviewers_cut_off_are_told` |

#### 3.83 Case 83: STD-3.2-06 Embargo and stale page at the Decision

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | API | CC, DT | 3 | Automated | L-01 | **Pass** |

**3.83.1 Purpose**

A Decision is refused on an embargoed paper and from a page that is out of date.

**3.83.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish a paper under an undated embargo, then one dated 1 January 2099. |
| b | Open the Decision dialog; have an RDCO colleague join the review and ask the owner for a document; publish from the first dialog. |

**3.83.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 saying "Under embargo. Release" and "Under embargo until 01 Jan 2099. Release". Both stay in review. | Pass |
| b | 409 saying the record changed, listing the document request among what would now close, with a new token. Nothing is decided. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.83.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_decisions.py::EmbargoAtDecisionTests::test_publishing_an_embargoed_paper_is_refused_and_says_why` |
| b | `backend/apps/reviews/test_decisions.py::StaleTests::test_a_record_that_moved_is_a_409_describing_what_it_would_now_close` |

#### 3.84 Case 84: STD-3.2-07 Send to the offices, clear, and RDCO decides (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | Journey | ST | 3 | Automated | L-07 | **Pass** |

**3.84.1 Purpose**

The whole route runs on a production-settings stack. This journey drives the API; it opens no page.

**3.84.2 Inputs**

| | Input |
| :---: | --- |
| a | The Adviser sends to ITSO, IERC (naming an officer) and KTTO; the offices clear (the round in which IERC asks for a revision is STD-3.4-17); RDCO claims its turn, releases the embargo and publishes. |

**3.84.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The send makes the three offices active and gives RDCO no turn. The last clearance notifies RDCO and opens RDCO's turn in its Pool. After the Decision, an unrelated reader can open the paper. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.84.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/01-thesis-project.spec.ts::the Adviser sends to three offices in parallel pools, and RDCO waits` |
| a | `e2e/specs/01-thesis-project.spec.ts::IERC clears, RDCO's turn opens by itself, and RDCO decides` |

#### 3.85 Case 85: STD-3.2-08 RDCO routes with a reason (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.85.1 Purpose**

A person routes to several offices on screen.

**3.85.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, request two offices with a reason. |

**3.85.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The dialog refuses without a reason. Afterwards both offices show on the Review tab, unclaimed, with the reason in the history, and RDCO's Finish review says it cannot decide until they clear. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.85.4 Test Procedure**

1. Sign in as RDCO and open a record the Adviser sent straight to RDCO; claim it and start the review.
2. Open Request review, choose ITSO and IERC, and try to send with no reason.
3. Give a reason and send.
4. Read the Review tab's parties and history, and open Finish review.

**3.85.5 Screenshot**

![Screenshot 35](diagrams/std-v3/screens/M-3.2-08.png)
*Screenshot 35: RDCO's Finish review dialog while ITSO and IERC are still reviewing: the Decision is unavailable and says why. Local build of the pin, not the run L-13 records.*

#### 3.86 Case 86: STD-3.2-13 RDCO waits for the offices, then decides (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.86.1 Purpose**

A person sees RDCO's turn open by itself once the offices clear, and the Decision held until then (ADR-078 §2–§3).

**3.86.2 Inputs**

| | Input |
| :---: | --- |
| a | With a Thesis the Adviser sent to ITSO and IERC, have ITSO clear; then IERC clear; then decide as RDCO. |

**3.86.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | After ITSO clears, RDCO's My Reviews does not list it. After IERC clears, it is in RDCO's Pool. Once claimed, Readiness says every office has cleared, publishing is refused while the paper is embargoed, and succeeds once the embargo is released. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.86.4 Test Procedure**

1. As the Adviser, send a submitted Thesis to ITSO and IERC (STD-3.1-05).
2. As ITSO, claim it, start the review and Finish review with Clear for ITSO.
3. As RDCO, look for it in My Reviews.
4. As IERC, claim it, start the review and Finish review with Clear for IERC.
5. As RDCO, claim it from the Pool, start the review, read Readiness, and try to publish.
6. Release the embargo, confirming the warning, and publish.

**3.86.5 Screenshot**

![Screenshot 36](diagrams/std-v3/screens/M-3.2-13.png)
*Screenshot 36: RDCO's review once ITSO and IERC have both cleared: "Every office has cleared it. Ready for RDCO's Decision.". Local build of the pin, not the run L-13 records.*

#### 3.87 Case 87: STD-3.2-10 RDCO's one Finish review

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.2 | Component | ST | 3 | Automated | L-02 | **Pass** |

**3.87.1 Purpose**

RDCO, like every reviewer, decides from one Finish review, and an embargo that holds publishing is named under it (IR-1340).

**3.87.2 Inputs**

| | Input |
| :---: | --- |
| a | Open RDCO's review footer on a paper in review; then on an embargoed paper, as an RDCO member the server lets release it and as one it does not. |

**3.87.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | One Finish review, which opens its dialog with no decision chosen. On the embargoed paper a line says why publishing is held, and Release embargo… is offered only to the member the server lets release it. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.87.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/records/paper-view/ReviewFooterActions.test.tsx::gives RDCO one Finish review, which opens the dialog with no verdict chosen` |
| a | `frontend/src/features/records/paper-view/ReviewFooterActions.test.tsx::says why publishing is held on an embargoed paper, and offers the release` |
| a | `frontend/src/features/records/paper-view/ReviewFooterActions.test.tsx::does not offer the release to someone the server does not let release it` |

### FR-3.3 Parallel Office Clearance

**Screens of FR-3.3, from SRS 3.0**

![Screenshot 37](diagrams/srs-sdd-v3/screens/S-3.3-office-console.png)
*Screenshot 37: IERC office console: ITSO and KTTO clearances kept from v1 (local build)*

#### 3.88 Case 88: STD-3.3-01 Claim, assign and reassign

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | API | AM, ST | 3 | Automated | L-01 | **Pass** |

**3.88.1 Purpose**

An office's work is claimed by a member, or assigned and moved by its coordinator.

**3.88.2 Inputs**

| | Input |
| :---: | --- |
| a | As an ITSO member, claim from ITSO's Pool. |
| b | As ITSO's coordinator, assign an ITSO member. |
| c | As ITSO's coordinator, reassign a Seat with no reason, a blank one, and a real one. |

**3.88.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201. A Seat marked claimed is the only live one. | Pass |
| b | 201. The Seat is marked assigned and names the coordinator. | Pass |
| c | 400 twice, with nothing moved. Then the old Seat is withdrawn and the new one keeps the reason and which Seat it came from. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.88.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_seats.py::ClaimTests::test_a_member_of_the_office_claims_from_its_pool` |
| b | `backend/apps/reviews/test_seats.py::CoordinatorTests::test_a_coordinator_assigns_a_member_of_their_office` |
| c | `backend/apps/reviews/test_seats.py::CoordinatorTests::test_a_coordinator_reassigns_a_seat` |
| c | `backend/apps/reviews/test_seats.py::CoordinatorTests::test_a_reassignment_needs_a_reason` |

#### 3.89 Case 89: STD-3.3-02 Pool and Seat refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.89.1 Purpose**

A Pool and its Seats are closed to anyone outside the office, and to owners.

**3.89.2 Inputs**

| | Input |
| :---: | --- |
| a | Claim from ITSO's Pool as an IERC member. |
| b | Claim as the record's owner. |
| c | Assign as an ITSO member who is not a coordinator. |
| d | As a seated ITSO reviewer, add an IERC member as a colleague. |

**3.89.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403, no Seat. | Pass |
| b | 403. | Pass |
| c | 403, no Seat. | Pass |
| d | 400, no Seat and no IERC assignment. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.89.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_seats.py::ClaimTests::test_a_member_of_another_office_cannot_claim` |
| b | `backend/apps/reviews/test_seats.py::ClaimTests::test_an_owner_cannot_claim_their_own_record` |
| c | `backend/apps/reviews/test_seats.py::CoordinatorTests::test_a_non_coordinator_cannot_assign` |
| d | `backend/apps/reviews/test_seats.py::AddReviewerTests::test_adding_a_reviewer_from_another_office_is_refused` |

#### 3.90 Case 90: STD-3.3-03 Clear, and findings already recorded

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | API | DT, ST | 4 | Automated | L-01 | **Pass** |

**3.90.1 Purpose**

Each office's outcome is recorded on its own clearance, when all its reviewers are done. A finding recorded before ADR-078 §6 still reads as not cleared.

**3.90.2 Inputs**

| | Input |
| :---: | --- |
| a | As the only ITSO reviewer, clear with a comment. |
| b | With two IERC reviewers, clear as one, then the other. |
| c | One IERC reviewer's finding from before ADR-078 §6 stands, and the other reviewer clears. |
| d | ITSO clears then IERC, and in the other order. |

**3.90.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The Seat is done, ITSO's assignment is complete and its clearance is cleared. The review holds the comment. | Pass |
| b | After the first, IERC is active and pending. After the second, it is complete and cleared. | Pass |
| c | IERC's clearance is not cleared. Both verdicts and the finding's text show on the tracker. | Pass |
| d | The first office's completion moves nothing of the second's. Both end cleared, and RDCO's assignment is the same one throughout. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.90.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_office_review.py::ClearOneSeatTests::test_an_itso_seat_holder_clears_and_itso_completes` |
| b | `backend/apps/reviews/test_office_review.py::TwoSeatsTests::test_two_seats_complete_only_when_both_are_done` |
| c | `backend/apps/reviews/test_office_review.py::FindingTests::test_one_finding_makes_the_office_not_cleared` |
| d | `backend/apps/reviews/test_office_review.py::OfficeCompletionNotifiesRdcoTests::test_offices_complete_independently_in_either_order` |

#### 3.91 Case 91: STD-3.3-04 Office refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | API | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.91.1 Purpose**

An office cannot act beyond its own clearance.

**3.91.2 Inputs**

| | Input |
| :---: | --- |
| a | As a seated office reviewer, record a finding with no comment and with one, through the office act and through Finish review. |
| b | Send rejected, published, approved, declined, an empty value, nothing and a list as an office's outcome. |
| c | Clear for ITSO as an IERC member, the owner and RDCO. |

**3.91.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 each time, saying "request changes". The Seat is still in review, the office still active, and no review is written. | Pass |
| b | 400 each time, nothing written, still in review. | Pass |
| c | Refused, and ITSO is still active. ITSO's own reviewer is not refused. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.91.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_office_review.py::FindingTests::test_a_finding_is_refused_and_nothing_is_written` |
| a | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_an_office_cannot_record_a_finding` |
| b | `backend/apps/reviews/test_office_review.py::NoRejectTests::test_an_office_cannot_reject_or_publish` |
| c | `backend/apps/tests/test_authorization_matrix.py::OwnershipMatrixTests::test_an_office_cannot_record_another_offices_clearance` |

#### 3.92 Case 92: STD-3.3-05 Routing keeps a cleared clearance

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | API | ST | 4 | Automated | L-01 | **Pass** |

**3.92.1 Purpose**

Requesting an office again does not undo what it decided.

**3.92.2 Inputs**

| | Input |
| :---: | --- |
| a | As ITSO, request IERC, which has already cleared. |

**3.92.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200. IERC is active again and its clearance is still cleared. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.92.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_routing.py::OnwardRoutingTests::test_routing_to_an_office_that_already_cleared_keeps_its_clearance` |

#### 3.93 Case 93: STD-3.3-06 Simultaneous claims (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | Journey | CC | 5 | Automated | L-07 | **Pass** |

**3.93.1 Purpose**

A race for one Pool cannot give a reviewer two Seats. This journey drives the API; it opens no page.

**3.93.2 Inputs**

| | Input |
| :---: | --- |
| a | Send four claims of one Pool at once, two from each of two ITSO members. |

**3.93.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each reviewer holds at most one Seat, and one claim is audited per Seat. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.93.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/06-integrity.spec.ts::simultaneous claims of one pool make one Seat per reviewer` |

#### 3.94 Case 94: STD-3.3-07 Claim, assign, and clear or request changes (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.94.1 Purpose**

A person claims, assigns, clears and requests changes on screen, and finds no way to record a finding (ADR-078 §6).

**3.94.2 Inputs**

| | Input |
| :---: | --- |
| a | As an ITSO member claim one record; as KTTO's coordinator assign another; as IERC request changes, then clear the next version. |

**3.94.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The claim moves the record to In review. The assignment shows in the member's My Reviews. Finish review offers Comment only, Clear for the office and Request changes, and no finding. Request changes is refused without a summary; afterwards IERC still holds the record and offers Withdraw revision request. Once the owner sends a new version, IERC's Clear for IERC shows as Cleared on the Review tab. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.94.4 Test Procedure**

1. As an ITSO member, claim a record in My Reviews and start the review.
2. As KTTO's coordinator, assign a KTTO member to another.
3. As an IERC reviewer, open Finish review and read its choices; choose Request changes, first with no summary, then with one.
4. As the owner, submit a new version (STD-3.4-19).
5. As the IERC reviewer, Finish review with Clear for IERC.
6. Read the three offices on the Review tab.

**3.94.5 Screenshot**

![Screenshot 38](diagrams/std-v3/screens/M-3.3-07.png)
*Screenshot 38: IERC's Finish review dialog: Comment only, Clear for IERC and Request changes. Local build of the pin, not the run L-13 records.*

#### 3.95 Case 95: STD-3.3-08 Add a colleague, under the viewer's own office

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | Component | AM | 2 | Automated | L-02 | **Pass** |

**3.95.1 Purpose**

A reviewer adds a colleague from a link under their own office, not from a menu (IR-1340).

**3.95.2 Inputs**

| | Input |
| :---: | --- |
| a | Open the footer as an office reviewer; open Details, Reviewers, with and without the right to add a reviewer. |

**3.95.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | One Finish review and no colleague in a menu. *+ Add a colleague* appears under the viewer's own office only with that right, and Request review is not offered without targets. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.95.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/records/paper-view/ReviewFooterActions.test.tsx::gives an office reviewer one Finish review, and no colleague in a menu` |
| a | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::offers no Request review without targets, and Add a colleague only with add_reviewer, under the viewer's office (IR-685, IR-1340)` |

#### 3.96 Case 96: STD-3.3-09 An office clears or asks for changes, and keeps the paper until it clears

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.3 | API, Component | DT, ST | 3 | Automated | L-01, L-02 | **Pass** |

**3.96.1 Purpose**

An office finishes only by clearing; asking for changes keeps its review open, and Finish review offers no finding (ADR-078 §6, IR-1413).

**3.96.2 Inputs**

| | Input |
| :---: | --- |
| a | With ITSO and IERC sent the paper, IERC clears; ITSO requests changes; the owner sends a new version; ITSO clears. |
| b | While IERC's request is open, clear as each of its two reviewers; clear as ITSO and KTTO. |
| c | Open an office reviewer's Finish review. |

**3.96.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | After the request ITSO still holds the paper and may withdraw the request, the owner is told, and RDCO has no turn. The new version reopens only ITSO; IERC's clearance is kept. When ITSO clears, RDCO's turn opens. | Pass |
| b | Both IERC reviewers are refused with "IERC has asked the author for a revision"; ITSO and KTTO clear. | Pass |
| c | Comment only, Clear for the office and Request changes, in that order, and no Record a finding. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.96.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_rdco_executive.py::ExecutiveReviewTests::test_an_office_asking_for_changes_keeps_the_paper_and_alone_reviews_again` |
| b | `backend/apps/reviews/test_revisions.py::BlockedWhileOpenTests::test_the_asking_office_may_not_clear` |
| b | `backend/apps/reviews/test_revisions.py::BlockedWhileOpenTests::test_another_office_may_still_clear` |
| c | `frontend/src/features/records/paper-view/threads/threadModel.test.ts::offers Comment only, then exactly the verdicts the capabilities grant` |
| c | `frontend/src/features/records/paper-view/threads/FinishReviewDialog.test.tsx::offers only the granted verdicts, and says why a held one is unavailable` |

### FR-3.4 Clearance-Aware Resubmission

This requirement is the thesis contribution and is tested most fully. Table 8 is the decision table its cases cover: who asked, under which policy, and what one new Version then does to each office.

Table 8: Who asked, and what one new Version resets

| Policy | Who asked | Office that cleared, and did not ask | Office that asked | Office still reviewing | Who reviews again | Case |
| --- | --- | --- | --- | --- | --- | --- |
| Clearance-aware | One office | Kept, marked preserved | Reset to pending | Unchanged | That office | STD-3.4-01 |
| Clearance-aware | Two offices | Kept | Both reset | Unchanged | Both | STD-3.4-02 |
| Clearance-aware | RDCO | Kept | (none) | Unchanged | RDCO | STD-3.4-03 |
| Clearance-aware | The Adviser | (no clearance row) | (none) | (none) | The Adviser | STD-3.4-03 |
| Clearance-aware | One of an office's two reviewers | Kept | Reset | Unchanged | Both its reviewers | STD-3.4-04 |
| RESTART_ALL | One office | Reset | Reset | Keeps its Seat | Every office that had finished, and the asker | STD-3.4-11 |

![Figure 4](diagrams/srs-sdd-v3/png/V-04-clearance-aware-resubmission.png)
*Figure 4: Clearance-aware resubmission, as tested (SDD v3's figure V-4, drawn at the pin)*

**Screens of FR-3.4, from SRS 3.0**

*Same screen as Screenshot 30: Finish review: "Request changes", which always asks for a new version and sends any draft document requests (Adviser). Its line "send documents you name, or both" predates ADR-022 Amendment 9 (Appendix C).*

![Screenshot 39](diagrams/srs-sdd-v3/screens/S-3.4-owner-revision.png)
*Screenshot 39: Owner's Documents tab: changes requested by IERC; "Submit new version" waits for a change, and ITSO and KTTO keep their clearances (local build)*

![Screenshot 40](diagrams/srs-sdd-v3/screens/S-3.4b-preserved-clearances.png)
*Screenshot 40: Review details: ITSO and KTTO kept on v2 while IERC reviews again; the demo record has no manuscript file (local build)*

#### 3.97 Case 97: STD-3.4-01 One office asks

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | EP, ST | 3 | Automated | L-01 | **Pass** |

**3.97.1 Purpose**

The thesis contribution, in its simplest form: one office asks for changes, and only that office's clearance resets. ITSO has cleared and IERC has an open request.

**3.97.2 Inputs**

| | Input |
| :---: | --- |
| a | As the owner, edit the title and submit a new Version. |
| b | Read the record after that Version. |
| c | Read the assignments after that Version. |
| d | Read the notifications sent by that Version. |

**3.97.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Version 2 exists, caused by a revision, naming Version 1's manuscript. IERC's request is `resubmitted` by the owner. IERC is pending and its reviewer is back in review. ITSO is cleared, its reviewer is done, and its clearance row was not written to. | Pass |
| b | In review, not awaiting resubmission, with one resubmission counted. ITSO is marked preserved and IERC is not. No request is open. | Pass |
| c | ITSO's is complete and its Seat done. Only RDCO and IERC are active. | Pass |
| d | Exactly one, to IERC's reviewer, naming v2. None to ITSO. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.97.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_new_version.py::MetadataOnlyVersionTests::test_only_ierc_is_reset_and_itso_s_clearance_is_preserved` |
| b | `backend/apps/reviews/test_new_version.py::MetadataOnlyVersionTests::test_itso_s_clearance_is_marked_preserved_and_the_record_is_back_in_review` |
| c | `backend/apps/reviews/test_new_version.py::ClearanceAwareReopensNobodyElseTests::test_the_office_that_cleared_keeps_its_completed_review` |
| d | `backend/apps/reviews/test_new_version.py::MetadataOnlyVersionTests::test_ierc_s_reviewers_are_told_and_itso_s_are_not` |

#### 3.98 Case 98: STD-3.4-02 Two offices ask

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | DT | 3 | Automated | L-01 | **Pass** |

**3.98.1 Purpose**

Several offices may ask, and one Version answers them all. ITSO has cleared; IERC and KTTO both ask.

**3.98.2 Inputs**

| | Input |
| :---: | --- |
| a | As the owner, submit one new Version. |

**3.98.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Both requests are resubmitted and none is open. ITSO is cleared; IERC and KTTO are pending. ITSO's reviewer is done; IERC's and KTTO's are back in review. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.98.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_new_version.py::TwoRequestsTests::test_one_version_resets_exactly_the_two_parties_that_asked` |

#### 3.99 Case 99: STD-3.4-03 RDCO or the Adviser asks

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | DT | 3 | Automated | L-01 | **Pass** |

**3.99.1 Purpose**

When RDCO or the Adviser asks, no office loses its clearance.

**3.99.2 Inputs**

| | Input |
| :---: | --- |
| a | ITSO has cleared and RDCO asks. Submit a new Version. |
| b | The Adviser of a Proposal asks. Submit a new Version. |

**3.99.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Only RDCO is active and back in review. ITSO is done, cleared, and marked preserved. | Pass |
| b | Only the Adviser is active and back in review. No clearance row exists. Two Versions exist. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.99.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_new_version.py::RdcoOrAdviserRevisionTests::test_if_rdco_asked_only_rdco_re_reviews` |
| b | `backend/apps/reviews/test_new_version.py::RdcoOrAdviserRevisionTests::test_if_the_adviser_asked_only_the_adviser_re_reviews` |

#### 3.100 Case 100: STD-3.4-04 A finished Seat of the asking office

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.100.1 Purpose**

An asking office reviews the new Version whole, including a colleague who had finished.

**3.100.2 Inputs**

| | Input |
| :---: | --- |
| a | One IERC reviewer has cleared and another asks. Submit a new Version. |

**3.100.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Both IERC reviewers are in review, and the first one's finish time is cleared. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.100.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_new_version.py::TwoRequestsTests::test_a_requesting_office_s_finished_seat_returns_to_review` |

#### 3.101 Case 101: STD-3.4-05 What other offices may do meanwhile

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | DT | 3 | Automated | L-01 | **Pass** |

**3.101.1 Purpose**

While one office waits for a revision, the others may clear and the asking office may not.

**3.101.2 Inputs**

| | Input |
| :---: | --- |
| a | With IERC's request open, ITSO and KTTO clear. |
| b | With IERC's request open, clear as each of two IERC reviewers. |

**3.101.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | ITSO and KTTO are cleared. RDCO, which asked the offices, still holds the record. | Pass |
| b | 400 both times, saying IERC has asked for a revision. Nothing but the request's own review is written. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.101.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_revisions.py::BlockedWhileOpenTests::test_another_office_may_still_clear` |
| b | `backend/apps/reviews/test_revisions.py::BlockedWhileOpenTests::test_the_asking_office_may_not_clear` |

#### 3.102 Case 102: STD-3.4-06 What counts as a change

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | BVA, EP | 3 | Automated | L-01 | **Pass** |

**3.102.1 Purpose**

A Version must answer the request with a real change made after it.

**3.102.2 Inputs**

| | Input |
| :---: | --- |
| a | Answer by uploading a document. |
| b | Submit with nothing changed. |
| c | Edit the title while the record is a draft, submit it, have IERC ask, then submit a new Version. |

**3.102.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Only the asking office resets. The others are cleared and marked preserved. | Pass |
| b | 400 with a reason. The record still awaits resubmission and every clearance is as it was. | Pass |
| c | Refused as unchanged: an edit made before the request does not answer it. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.102.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_resubmission_regression.py::ResubmissionRegressionTests::test_resubmission_after_an_upload_resets_only_the_requesting_office` |
| b | `backend/apps/reviews/test_resubmission_regression.py::ResubmissionRegressionTests::test_resubmission_with_no_revision_is_refused_and_still_awaits_resubmission` |
| c | `backend/apps/reviews/test_new_version.py::NothingChangedTests::test_an_edit_made_before_the_request_does_not_answer_it` |

#### 3.103 Case 103: STD-3.4-07 Must fix threads and the new Version

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | DT | 3 | Automated | L-01 | **Pass** |

**3.103.1 Purpose**

A Must fix from an asking party must be answered, by either answer. Another party's does not hold the Version.

**3.103.2 Inputs**

| | Input |
| :---: | --- |
| a | ITSO asks with a Must fix thread. Edit, submit, answer the thread, submit again. |
| b | ITSO has an open Must fix, but IERC is the one asking. Edit and submit. |
| c | Answer ITSO's Must fix as Declined, with a reason. |

**3.103.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The first answers 400 naming one thread from ITSO. After the answer the Version is submitted, and the thread is still open: only the reviewer resolves it. | Pass |
| b | The Version is submitted. | Pass |
| c | The Version is submitted. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.103.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_review_threads.py::WhatMustFixBlocksTests::test_the_owner_s_next_version_waits_for_an_answer_to_each_must_fix` |
| b | `backend/apps/reviews/test_review_threads.py::WhatMustFixBlocksTests::test_only_a_requesting_party_s_must_fix_holds_the_version` |
| c | `backend/apps/reviews/test_review_threads.py::WhatMustFixBlocksTests::test_a_declined_answer_also_lets_the_version_through` |

#### 3.104 Case 104: STD-3.4-08 Held uploads and the response letter

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.104.1 Purpose**

Held files travel with the Version, and the owner's answers are frozen beside it.

**3.104.2 Inputs**

| | Input |
| :---: | --- |
| a | With a revision open, upload a file, send it alone, then submit the new Version. |
| b | Answer a thread, submit the Version, then change the answer. |

**3.104.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Sending alone answers 409. Submitting sends the file, and the Version names it. | Pass |
| b | Version 2's response letter keeps the first answer. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.104.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_held_uploads.py::SubmitAddedDocumentsTests::test_an_open_revision_sends_with_the_new_version_instead` |
| b | `backend/apps/reviews/test_response_letter.py::AssembledTests::test_submitting_freezes_the_letter_onto_the_new_version` |

#### 3.105 Case 105: STD-3.4-09 Discard the revision

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.105.1 Purpose**

An owner can take back a revised manuscript before submitting it.

**3.105.2 Inputs**

| | Input |
| :---: | --- |
| a | Upload a revised manuscript and discard it. |

**3.105.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The record reads Version 1's file again, by name and by content, and nothing is reported as unsubmitted. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.105.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_discard_revised_manuscript.py::DiscardPutsTheSubmittedManuscriptBack::test_the_record_reads_the_submitted_version_again` |

#### 3.106 Case 106: STD-3.4-10 Who may not submit a Version

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | AM, ST | 2 | Automated | L-01 | **Pass** |

**3.106.1 Purpose**

Only an owner, answering an open request, submits a Version.

**3.106.2 Inputs**

| | Input |
| :---: | --- |
| a | Submit it as the IERC reviewer. |
| b | Submit it as someone who cannot see the record. |
| c | Submit a changed record on which nobody has asked. |

**3.106.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403, and the request is still open. | Pass |
| b | 404. | Pass |
| c | 400 "No reviewer has asked for a revision". One Version exists. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.106.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_new_version.py::WhoMaySubmitTests::test_a_reviewer_is_refused_with_403` |
| b | `backend/apps/reviews/test_new_version.py::WhoMaySubmitTests::test_someone_who_cannot_see_the_record_gets_404` |
| c | `backend/apps/reviews/test_new_version.py::WhoMaySubmitTests::test_with_no_open_request_there_is_nothing_to_answer` |

#### 3.107 Case 107: STD-3.4-11 RESTART_ALL resets every office

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | DT | 3 | Automated | L-01 | **Pass** |

**3.107.1 Purpose**

The comparison arm: RESTART_ALL sends every completed office back, whoever asked. ITSO has cleared and IERC asks.

**3.107.2 Inputs**

| | Input |
| :---: | --- |
| a | Submit a new Version under RESTART_ALL. |
| b | Read the reviewers after it. |
| c | Do the same with KTTO still reviewing. |

**3.107.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Both ITSO and IERC are pending, and no office is reported as preserved. | Pass |
| b | ITSO's reviewer is back in review on the same assignment, active again. IERC's is in review. RDCO, ITSO and IERC are active. | Pass |
| c | KTTO's reviewer keeps the same Seat, still in review, and KTTO has one assignment. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.107.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_new_version.py::RestartAllTests::test_every_clearance_resets` |
| b | `backend/apps/reviews/test_new_version.py::RestartAllTests::test_a_completed_office_reviews_again_with_the_same_reviewer` |
| c | `backend/apps/reviews/test_new_version.py::RestartAllTests::test_an_office_still_reviewing_keeps_its_seat` |

#### 3.108 Case 108: STD-3.4-12 RESTART_ALL still reaches a Decision

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.108.1 Purpose**

Under RESTART_ALL the review can still end.

**3.108.2 Inputs**

| | Input |
| :---: | --- |
| a | After the Version, both offices clear, RDCO releases the embargo and publishes. |

**3.108.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | `published`, with both offices cleared. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.108.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_new_version.py::RestartAllTests::test_the_record_still_reaches_a_decision` |

#### 3.109 Case 109: STD-3.4-13 Nothing is deleted under either policy

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | DT | 5 | Automated | L-01 | **Pass** |

**3.109.1 Purpose**

Neither arm destroys history.

**3.109.2 Inputs**

| | Input |
| :---: | --- |
| a | Submit a new Version under each policy, comparing row ids before and after. |

**3.109.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Every review, routing event, clearance, request, Version, Seat and assignment that existed still exists. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.109.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_new_version.py::NoDeletionsTests::test_nothing_is_deleted_under_either_policy` |

#### 3.110 Case 110: STD-3.4-14 The policy setting

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Unit | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.110.1 Purpose**

The policy is deployment configuration with a safe default and no silent fallback.

**3.110.2 Inputs**

| | Input |
| :---: | --- |
| a | Read the policy with an empty workflow table. |
| b | Read it with a value that is not a policy. |
| c | Search every application module for the policy's names. |

**3.110.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Clearance-aware. | Pass |
| b | An error. It does not fall back to a default. | Pass |
| c | Only the modules on the permitted list name it, so no serializer, view or endpoint does. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.110.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_lifecycle.py::ResubmissionPolicyTests::test_the_production_default_is_clearance_aware` |
| b | `backend/apps/records/test_lifecycle.py::ResubmissionPolicyTests::test_an_unrecognised_policy_refuses_rather_than_defaulting` |
| c | `backend/apps/records/test_lifecycle.py::PolicyIsNotReachableThroughTheApiTests::test_only_the_permitted_modules_mention_the_policy` |

#### 3.111 Case 111: STD-3.4-15 Preserved and reset, as state

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API, Unit | BVA, DT, EP | 4 | Automated | L-01 | **Pass** |

**3.111.1 Purpose**

The words preserved and reset are computed from state and never flattered.

**3.111.2 Inputs**

| | Input |
| :---: | --- |
| a | Compute preserved for a clearance decided at the exact instant of the resubmission. |
| b | Compute carry-over for an office cleared on v1 and kept through v2, and for one set back to pending by v2. |
| c | Read a record with one cleared office that was never resubmitted. |

**3.111.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Not preserved: ties go against the count. | Pass |
| b | "Cleared on v1, preserved" and "Reset by v2". | Pass |
| c | Not preserved, and the list of preserved offices is empty. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.111.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_clearance_state.py::IsPreservedTests::test_the_boundary_is_strict` |
| b | `backend/apps/reviews/test_clearance_state.py::CarryoverTests::test_a_clearance_that_survived_the_version_names_the_version_it_was_cleared_on` |
| b | `backend/apps/reviews/test_clearance_state.py::CarryoverTests::test_a_clearance_the_version_set_back_to_pending_is_reset_by_it` |
| c | `backend/apps/reviews/test_clearance_payload.py::ClearancePayloadTests::test_nothing_is_preserved_before_a_resubmission` |

#### 3.112 Case 112: STD-3.4-16 Preserved and reset, in the audit log

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | API | ST | 4 | Automated | L-01 | **Pass** |

**3.112.1 Purpose**

The audit log alone is enough to compute, for each resubmission, what was reset and what was kept. The thesis evaluation depends on it.

**3.112.2 Inputs**

| | Input |
| :---: | --- |
| a | Read the events of one resubmission under each policy. |

**3.112.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Clearance-aware: version 2, the policy, the request, IERC to re-review and reset, ITSO preserved, and one preserved event for ITSO. RESTART_ALL: ITSO and IERC reset and re-reviewed, none preserved, and no preserved event. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.112.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/audit/tests/test_workflow_events.py::ResubmissionTests::test_clearance_aware_keeps_itso_and_resets_ierc` |
| a | `backend/apps/audit/tests/test_workflow_events.py::ResubmissionTests::test_restart_all_preserves_nothing_and_names_its_policy` |

#### 3.113 Case 113: STD-3.4-17 Two offices clear and IERC asks (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Journey | ST | 3 | Automated | L-07 | **Pass** |

**3.113.1 Purpose**

The contribution end to end on a production-settings stack, then read on the owner's page. ITSO and KTTO clear and IERC asks. The acts go through the API; the result is read in a browser.

**3.113.2 Inputs**

| | Input |
| :---: | --- |
| a | Clear as ITSO and KTTO, ask as IERC, submit a new Version, and open the record as the owner. |

**3.113.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | IERC shows changes requested, the others cleared. After the Version, ITSO and KTTO are preserved, IERC is not and is active. On the page, ITSO's and KTTO's rows read "Preserved" and IERC's does not. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.113.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/01-thesis-project.spec.ts::two offices clear and IERC asks for a revision` |
| a | `e2e/specs/01-thesis-project.spec.ts::a new Version resets only IERC; ITSO and KTTO are preserved` |

#### 3.114 Case 114: STD-3.4-18 A double new Version (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Journey | CC | 5 | Automated | L-07 | **Pass** |

**3.114.1 Purpose**

Pressing twice makes one Version. This journey drives the API; it opens no page.

**3.114.2 Inputs**

| | Input |
| :---: | --- |
| a | Send the new-Version request twice at once. |

**3.114.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | One answers 200 and the other 400. Versions 1 and 2 exist, and one resubmission is audited. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.114.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/06-integrity.spec.ts::a double new Version makes one Version` |

#### 3.115 Case 115: STD-3.4-19 One office asks (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.115.1 Purpose**

A person performs the contribution's basic case on screen, from each role's side.

**3.115.2 Inputs**

| | Input |
| :---: | --- |
| a | ITSO and KTTO clear; IERC requests changes; the owner answers with a new Version. |

**3.115.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The owner's Documents tab names IERC and what is not sent. After Submit new version, ITSO and KTTO read as kept from v1, IERC as reset by v2, only IERC's reviewer has it in My Reviews, and ITSO's and KTTO's reviewers do not. RDCO has no turn until IERC clears v2. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.115.4 Test Procedure**

1. Using a Thesis the Adviser sent to ITSO, KTTO and IERC (STD-3.1-05), clear as ITSO and as KTTO.
2. As IERC, Finish review, Request changes, with a summary.
3. As the student, open My Library (Waiting on you), then the record; read Your next steps and the Documents tab, who asked and what is kept.
4. Upload a revised manuscript. Before submitting it, check as IERC that you still read v1.
5. As the student, Submit new version.
6. As IERC, ITSO, KTTO and RDCO in turn, read My Reviews and the Review tab.

**3.115.5 Screenshot**

![Screenshot 41](diagrams/std-v3/screens/M-3.4-19.png)
*Screenshot 41: The owner's Details tab after v2 answered IERC's request: ITSO and KTTO kept, only IERC in review again. Local build of the pin, not the run L-13 records.*

#### 3.116 Case 116: STD-3.4-20 Two offices ask (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.116.1 Purpose**

A person sees one Version answer two offices.

**3.116.2 Inputs**

| | Input |
| :---: | --- |
| a | ITSO clears; IERC and KTTO both request changes; the owner submits one Version. |

**3.116.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The Documents tab names both askers. One Version is made. IERC and KTTO read as reset by it, and ITSO as kept. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.116.4 Test Procedure**

1. Using a fresh Thesis the Adviser sent to the three offices, clear as ITSO.
2. As IERC and as KTTO, Request changes.
3. As the student, change one detail and Submit new version once.
4. Read the Review tab and the version menu.

**3.116.5 Screenshot**

![Screenshot 42](diagrams/std-v3/screens/M-3.4-20.png)
*Screenshot 42: The owner's Details tab after one v2 answered two offices' requests: ITSO kept, IERC and KTTO in review again. Local build of the pin, not the run L-13 records.*

#### 3.117 Case 117: STD-3.4-21 RDCO asks (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.117.1 Purpose**

A person sees that RDCO's own request costs no office its clearance.

**3.117.2 Inputs**

| | Input |
| :---: | --- |
| a | All requested offices clear; RDCO requests changes; the owner submits a Version. |

**3.117.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Every office reads as kept, and only RDCO has the record to review. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.117.4 Test Procedure**

1. Clear as each office the Adviser sent the Thesis to, so that RDCO's turn opens; claim it as RDCO and start the review.
2. As RDCO, Finish review, Request changes.
3. As the student, change one detail and Submit new version.
4. Read the Review tab as RDCO, and My Reviews as each office.

**3.117.5 Screenshot**

![Screenshot 43](diagrams/std-v3/screens/M-3.4-21.png)
*Screenshot 43: RDCO's Details tab after v2 answered RDCO's own request: every office kept, RDCO in review. Local build of the pin, not the run L-13 records.*

#### 3.118 Case 118: STD-3.4-22 Refused resubmissions (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.118.1 Purpose**

A person is told why a Version is refused, and a discard restores the paper.

**3.118.2 Inputs**

| | Input |
| :---: | --- |
| a | With changes requested and one Must fix thread open, try to submit with nothing changed, then with a change but no answer, then discard, then answer and submit. |

**3.118.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The first attempt is refused or unavailable, saying nothing changed. The second names the unanswered thread. Discarding restores v1's manuscript. After answering, the Version is submitted. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.118.4 Test Procedure**

1. As IERC, open a Must fix thread on a passage, then Finish review with Request changes.
2. As the student, try Submit new version at once.
3. Upload a revised manuscript and try again.
4. Discard the revised manuscript and read the paper.
5. Upload it again, answer the thread (Addressed), and submit.

**3.118.5 Screenshot**

![Screenshot 44](diagrams/std-v3/screens/M-3.4-22.png)
*Screenshot 44: The owner's Overview after IERC asked for a revision and nothing has changed since: Submit is refused and says why. Local build of the pin, not the run L-13 records.*

#### 3.119 Case 119: STD-3.4-23 RESTART_ALL (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.119.1 Purpose**

A person sees the comparison arm behave differently on the same steps. It needs the stack restarted with `RESUBMISSION_POLICY=restart_all`.

**3.119.2 Inputs**

| | Input |
| :---: | --- |
| a | Repeat STD-3.4-19 on the comparison arm. |

**3.119.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | After the Version, ITSO, KTTO and IERC are all reset by v2 and all three have the record to review again. Nothing reads as kept. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.119.4 Test Procedure**

1. Restart the test stack's backend with `RESUBMISSION_POLICY=restart_all`.
2. Repeat the steps of STD-3.4-19 with a fresh Thesis.
3. Compare the Review tab with STD-3.4-19's.
4. Put the setting back and restart.

**3.119.5 Screenshot**

![Screenshot 45](diagrams/std-v3/screens/M-3.4-23.png)
*Screenshot 45: The same steps as Screenshot 41 with the backend started as RESUBMISSION_POLICY=restart_all: ITSO, IERC and KTTO all in review again, nothing kept. Local build of the pin, not the run L-13 records.*

#### 3.120 Case 120: STD-3.4-24 Next steps after changes are requested

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.4 | Component | EP, FI | 6 | Automated | L-02 | **Pass** |

**3.120.1 Purpose**

When changes or documents are requested, the owner sees one *Your next steps* card with who asked and why, what is open per reviewer, and the steps to take (IR-1382, IR-1401).

**3.120.2 Inputs**

| | Input |
| :---: | --- |
| a | Open a paper whose review asked for changes and documents, and My Library's card for it. |
| b | Answer every comment; then ask for documents alone. |
| c | Open it while reviewers' comments, or the requests, cannot be loaded. |

**3.120.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The card names who asked for changes and documents, with their words as text; per reviewer, the open-thread and answered counts and a link to that reviewer's open Threads only where comments are open; the Threads filter by reviewer; the steps Answer the comments, Upload what was asked and Submit new version, the first current; the requester's Template; Continue in Documents opens Documents. My Library's card opens the request. | Pass |
| b | Answering moves the current step on, and each requested document shows its status. For documents alone there are two steps, ending in Submit added documents. | Pass |
| c | It says so, and still shows the reason for the request and the steps. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.120.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::shows open-thread counts and opens one reviewer's open Threads (IR-1382)` |
| a | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::shows each reviewer's counts, omits links for reviewers without open comments, and offers all three next steps (IR-1382)` |
| a | `frontend/src/features/records/paper-view/NextSteps.test.tsx::after a revision, names who asked and why, and numbers three steps with the first current` |
| a | `frontend/src/features/records/paper-view/NextSteps.test.tsx::opens each asker's comments and the Documents tab` |
| a | `frontend/src/features/records/paper-view/NextSteps.test.tsx::offers the requester's own Template` |
| a | `frontend/src/features/records/paper-view/NextSteps.test.tsx::shows the reviewer's words as text, never as markup` |
| a | `frontend/src/features/records/paper-view/threads/ReviewThreads.test.tsx::filters open threads by reviewer through the accessible reviewer selector (IR-1382)` |
| a | `frontend/src/features/library/MyLibraryPage.test.tsx::opens a revision request on its Overview card, with no button of its own (IR-1382)` |
| b | `frontend/src/features/records/paper-view/NextSteps.test.tsx::moves on once every comment is answered, and lists each document with its status` |
| b | `frontend/src/features/records/paper-view/NextSteps.test.tsx::for documents alone, has two steps ending in Submit added documents` |
| c | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::explains when reviewer comments cannot be loaded, while keeping the revision reason and next steps (IR-1382)` |
| c | `frontend/src/features/records/paper-view/NextSteps.test.tsx::says so when the requests cannot be loaded, instead of showing nothing` |

### FR-3.5 Explicit Document Requests

**Screens of FR-3.5, from SRS 3.0**

![Screenshot 46](diagrams/srs-sdd-v3/screens/S-3.5-document-request.png)
*Screenshot 46: Owner's Documents tab: an upload held as "Added, not sent yet", and "Submit added documents" (local build)*

![Screenshot 47](diagrams/srs-sdd-v3/screens/S-3.5b-request-documents.png)
*Screenshot 47: Request documents: added to the reviewer's review as a draft, sent when they finish it (Adviser) (local build)*

![Screenshot 48](diagrams/srs-sdd-v3/screens/S-3.5c-supplied-new.png)
*Screenshot 48: The Adviser's Documents tab after the owner sent the upload: the request reads "Supplied", and the upload "New" until the Adviser opens it. The demo record has no manuscript, so the reader shows the upload (local build)*

#### 3.121 Case 121: STD-3.5-01 Draft and send a document request

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | API | AM, ST | 2 | Automated | L-01 | **Pass** |

**3.121.1 Purpose**

A document request waits as the reviewer's draft until their review is finished.

**3.121.2 Inputs**

| | Input |
| :---: | --- |
| a | As IERC, draft a request. |
| b | Finish the review with Request changes. |
| c | Finish the review with Comment only, with no summary. |

**3.121.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | It is a draft listed to its asker only. The owner is told nothing and no request is audited. | Pass |
| b | IERC has an open revision request. The owner sees the document request, open, with the message as written, and is notified. The request is audited. | Pass |
| c | No revision request exists. The round is recorded as comment only and the document request is open. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.121.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_held_uploads.py::DraftRequestsGoWithFinishReviewTests::test_a_new_request_is_a_draft_only_its_asker_sees_and_nobody_is_told` |
| b | `backend/apps/documents/tests/test_held_uploads.py::DraftRequestsGoWithFinishReviewTests::test_request_changes_sends_the_drafts_with_the_revision` |
| c | `backend/apps/documents/tests/test_held_uploads.py::DraftRequestsGoWithFinishReviewTests::test_comment_only_sends_the_drafts_alone_with_no_revision` |

#### 3.122 Case 122: STD-3.5-02 Hold, delete and send the files

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | API | AM, ST | 2 | Automated | L-01 | **Pass** |

**3.122.1 Purpose**

The owner's files are theirs until sent, and sending answers the request once.

**3.122.2 Inputs**

| | Input |
| :---: | --- |
| a | As the owner, upload a document to a submitted record. |
| b | With two items requested, upload both and send. |
| c | Delete a held file, then try to delete one that was sent to answer a request. |

**3.122.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | It is held. The owner sees it. IERC, the Adviser and RDCO neither see it listed nor may download it: 404, as if it did not exist. | Pass |
| b | Two sent and one request fulfilled. Each item names its upload, IERC is notified once, and IERC now sees both files. | Pass |
| c | The held file is deleted (204). The sent one is refused (400). | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.122.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_held_uploads.py::AnUploadIsHeldTests::test_an_owners_upload_to_a_submitted_record_is_held_and_theirs_alone` |
| b | `backend/apps/documents/tests/test_held_uploads.py::SubmitAddedDocumentsTests::test_sending_answers_the_request_and_tells_the_party_once` |
| c | `backend/apps/documents/tests/test_held_uploads.py::AnUploadIsHeldTests::test_the_owner_deletes_a_held_first_version_but_not_one_that_was_sent` |

#### 3.123 Case 123: STD-3.5-03 A request moves no status, clearance or assignment

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | API | ST | 4 | Automated | L-01 | **Pass** |

**3.123.1 Purpose**

Asking for a file is not asking for a revision: it costs no office its clearance.

**3.123.2 Inputs**

| | Input |
| :---: | --- |
| a | Open a request and fulfil it, comparing the record's status, clearances and assignments before, between and after. |

**3.123.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | All three are identical. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.123.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_document_requests.py::NothingElseChangesTests::test_opening_and_fulfilling_a_request_moves_no_status_clearance_or_assignment` |

#### 3.124 Case 124: STD-3.5-05 Document-request refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | API | AM, BVA, DT, EP | 2 | Automated | L-01 | **Pass** |

**3.124.1 Purpose**

Requests keep to their party and their rules.

**3.124.2 Inputs**

| | Input |
| :---: | --- |
| a | Clear as IERC while a drafted request waits. |
| b | Send with nothing held. |
| c | Send the owner's held file as IERC, then as a stranger. |
| d | Withdraw the request as the owner, ITSO and KTTO, who may all read it but did not ask. |
| e | Draft a request with no item. |

**3.124.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 naming one document request waiting. No round is recorded and the draft is still a draft. | Pass |
| b | 400. | Pass |
| c | 403, then 404. | Pass |
| d | 403 every time. The item is still uploaded and the request fulfilled. | Pass |
| e | 400. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.124.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_held_uploads.py::DraftRequestsGoWithFinishReviewTests::test_every_other_verdict_is_refused_while_drafts_wait` |
| b | `backend/apps/documents/tests/test_held_uploads.py::SubmitAddedDocumentsTests::test_nothing_held_is_refused` |
| c | `backend/apps/documents/tests/test_held_uploads.py::SubmitAddedDocumentsTests::test_only_an_owner_may_send` |
| d | `backend/apps/documents/tests/test_document_request_decisions.py::OnlyTheRequestingPartyTests::test_the_owner_and_other_parties_may_not_withdraw` |
| e | `backend/apps/documents/tests/test_document_requests.py::ValidationTests::test_a_request_needs_at_least_one_item` |

#### 3.125 Case 125: STD-3.5-06 Ask and fulfil (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | Journey | ST | 3 | Automated | L-07 | **Pass** |

**3.125.1 Purpose**

The Adviser asks and the owner fulfils, on a production-settings stack. This journey drives the API; it opens no page.

**3.125.2 Inputs**

| | Input |
| :---: | --- |
| a | The Adviser drafts a request and finishes with Comment only; the owner uploads and sends. |

**3.125.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The Adviser's party awaits a document, and no longer does once the file is sent. The document is supplied, with nothing for the Adviser to accept (SRS v3 FR-3.5). | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.125.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/01-thesis-project.spec.ts::the Adviser requests a document and the owner fulfils it` |

#### 3.126 Case 126: STD-3.5-07 Draft, send, upload, submit and open (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.126.1 Purpose**

A person runs a whole document request on screen, up to the reviewer opening what was sent.

**3.126.2 Inputs**

| | Input |
| :---: | --- |
| a | Draft, send, upload, submit, then open it as the reviewer. |

**3.126.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The draft shows to its reviewer only. Before Submit added documents the reviewer does not see the file; after, it reads Supplied and New. Opening it in the reader clears New for that reviewer only. No clearance changes. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.126.4 Test Procedure**

1. As a seated reviewer, open Documents, Request documents, and draft one item.
2. As the student, check that nothing is asked yet.
3. As the reviewer, Finish review with Comment only.
4. As the student, upload the file; check as the reviewer that it isn't visible; then Submit added documents.
5. As the reviewer, read the Documents tab: the request reads Supplied and the upload New.
6. Open it in the reader; read the tab again as that reviewer and as another reviewer of the paper. Read the clearances throughout.

**3.126.5 Screenshot**

![Screenshot 49](diagrams/std-v3/screens/M-3.5-07.png)
*Screenshot 49: The reviewer's Documents tab after the owner submitted the requested document: the upload marked New, the request Supplied. Local build of the pin, not the run L-13 records.*

#### 3.127 Case 127: STD-3.5-08 A sent document is Supplied, and New to each reviewer

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | API | AM, ST | 2 | Automated | L-01, L-02 | **Pass** |

**3.127.1 Purpose**

A sent document is supplied: there is no Accept or Reject, and New is each reviewer's own until they open that version (ADR-022 Amendment 10).

**3.127.2 Inputs**

| | Input |
| :---: | --- |
| a | IERC asks for an Ethics Clearance and the owner sends one; IERC then tries the item route that used to accept it. |
| b | Read the upload as IERC and as KTTO, mark it seen as IERC twice, read it as the owner, and send a file no one asked for. |
| c | Mark it seen as someone who cannot read the paper. |

**3.127.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The item is answered by the upload. The route is gone (404), and in the reviewer's *Requested* group it reads Supplied, with no Accept or Reject. | Pass |
| b | New for both reviewers. Once IERC opens it (204), New is cleared for IERC alone and one mark is kept. The owner never sees New, and a file no one asked for is not New. | Pass |
| c | 404, as for a missing file, and no mark is written. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.127.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_supplied_documents.py::SuppliedDocumentTests::test_a_sent_requested_document_is_supplied_with_nothing_left_to_decide` |
| a | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::lists what the viewer's party asked for under Requested, its message once, a sent document as Supplied` |
| b | `backend/apps/documents/tests/test_supplied_documents.py::SuppliedDocumentTests::test_a_supplied_version_is_new_to_each_reviewer_until_they_open_it` |
| b | `backend/apps/documents/tests/test_supplied_documents.py::SuppliedDocumentTests::test_opening_it_twice_keeps_one_mark` |
| b | `backend/apps/documents/tests/test_supplied_documents.py::SuppliedDocumentTests::test_the_owner_never_sees_new` |
| b | `backend/apps/documents/tests/test_supplied_documents.py::SuppliedDocumentTests::test_a_file_no_one_asked_for_is_not_new` |
| c | `backend/apps/documents/tests/test_supplied_documents.py::SuppliedDocumentTests::test_someone_who_cannot_read_the_paper_gets_the_404_a_missing_file_gets` |

#### 3.128 Case 128: STD-3.5-09 New on screen, and rejections from before the change

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | Component | EP, ST | 6 | Automated | L-02 | **Pass** |

**3.128.1 Purpose**

On screen, only opening a version in the reader clears New, and items rejected before the change keep their reason.

**3.128.2 Inputs**

| | Input |
| :---: | --- |
| a | Open the Documents tab as a reviewer with a supplied version not yet opened; open it in the reader; separately, download it. |
| b | Show a document accepted before IR-1338, and an item rejected before it. |

**3.128.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | New on the document and on the version. Opening it clears New and tells the server; a download keeps New. | Pass |
| b | The accepted one reads Supplied, with nothing more to upload. The rejected one keeps the reason its reviewer gave. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.128.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::shows New on the document and on the version not yet opened` |
| a | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::clears New once the version is opened in the reader, and says so to the server` |
| a | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::keeps New after a download: only opening it counts` |
| b | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::shows a document accepted before IR-1338 as Supplied, with nothing more to upload` |
| b | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::shows the reason given on a document asked for again` |

#### 3.129 Case 129: STD-3.5-10 The Documents tab, grouped by what the viewer must do

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.5 | Component | EP | 6 | Automated | L-02 | **Pass** |

**3.129.1 Purpose**

The Documents tab groups documents by what the viewer must do, one line each, and shows each request once (IR-1403, IR-1399).

**3.129.2 Inputs**

| | Input |
| :---: | --- |
| a | Open the Documents tab as the owner of a record with an open request. |
| b | Open it as a reviewer whose party has an open request, a draft, and requests that another party made or that were withdrawn or fulfilled. |
| c | Open the reviewer's strip when the API names a party to ask for. |

**3.129.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | *Needs your upload* lists the request once, naming who asked, over the documents it asks for; Upload is offered only on those, and nothing asked for no one is offered. | Pass |
| b | *Requested* lists the party's open request with its message once and each document's state, each document listed once; a draft reads "Not sent yet · goes with your review" with Remove; another party's, withdrawn and fulfilled requests are not listed there. | Pass |
| c | *Request documents* is offered. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.129.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::offers an upload only on what was asked for, and says who asked` |
| b | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::lists what the viewer's party asked for under Requested, its message once, a sent document as Supplied` |
| b | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::offers Remove on a draft not sent yet, saying it goes with the review` |
| b | `frontend/src/features/records/paper-view/DocumentsTab.test.tsx::lists no request under Requested that another party made, was withdrawn or is fulfilled` |
| c | `frontend/src/features/document-requests/ReviewerDocumentRequests.test.tsx::offers Request documents when the API names a party` |

### FR-3.6 Review Threads and Comments

**Screens of FR-3.6, from SRS 3.0**

![Screenshot 50](diagrams/srs-sdd-v3/screens/S-3.2a-rdco-decide.png)
*Screenshot 50: Review workspace (RDCO): the Threads tab beside Documents; the demo data has no threads (local build)*

#### 3.130 Case 130: STD-3.6-01 Threads: severity, draft, resolve, reopen

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.6 | API | AM, EP, ST | 2 | Automated | L-01 | **Pass** |

**3.130.1 Purpose**

Threads carry a severity, are private until sent, and can be resolved and reopened.

**3.130.2 Inputs**

| | Input |
| :---: | --- |
| a | Open a thread with no severity, one with Must fix, and one with "urgent". |
| b | As ITSO, open a thread, then finish the review. |
| c | Resolve ITSO's thread as RDCO, then reopen it as the owner. |

**3.130.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | A Suggestion by the Adviser's party, a Must fix, and 400. | Pass |
| b | Before: the owner, Adviser, RDCO and another ITSO member see it nowhere, the tracker and detail included. After: all four see it. | Pass |
| c | Resolved, naming RDCO; then open. Both acts are in its history. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.130.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_review_threads.py::AThreadOnTheWireTests::test_a_reviewer_s_thread_is_a_suggestion_unless_they_choose_must_fix` |
| b | `backend/apps/reviews/test_review_threads.py::DraftsTests::test_a_seated_reviewer_s_thread_is_seen_by_nobody_else_until_sent` |
| c | `backend/apps/reviews/test_review_threads.py::ResolvingTests::test_any_participant_resolves_and_reopens_a_reviewer_s_thread` |

#### 3.131 Case 131: STD-3.6-02 A Must fix blocks its own office

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.6 | API | DT | 3 | Automated | L-01 | **Pass** |

**3.131.1 Purpose**

An office cannot finish over its own unresolved Must fix.

**3.131.2 Inputs**

| | Input |
| :---: | --- |
| a | With an open Must fix of its own, clear as ITSO. |

**3.131.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400, naming one open Must fix, and the record's own detail says the same. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.131.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_review_threads.py::WhatMustFixBlocksTests::test_an_office_s_open_must_fix_blocks_its_clear` |

#### 3.132 Case 132: STD-3.6-03 A thread follows the text into a new Version

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.6 | Integration | ST | 6 | Automated | L-01 | **Pass** |

**3.132.1 Purpose**

A thread follows its passage into a new Version, and says when it no longer can.

**3.132.2 Inputs**

| | Input |
| :---: | --- |
| a | Place a thread whose passage was edited in v2. |
| b | Place a thread whose passage is deleted in v3. |

**3.132.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Changed, with its new page and text. Outdated since v2, still open, and its original anchor unmoved. | Pass |
| b | Removed, with no page and no text. Outdated since v3. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.132.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_thread_places.py::PlacesTests::test_an_edited_passage_makes_the_thread_outdated_beside_the_new_text` |
| b | `backend/apps/reviews/test_thread_places.py::FollowingTests::test_a_deleted_passage_reads_removed_and_is_followed_no_further` |

#### 3.133 Case 133: STD-3.6-04 Discussion privacy and moderation

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.6 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.133.1 Purpose**

Review discussion, public comments and reports reach only those who may see them.

**3.133.2 Inputs**

| | Input |
| :---: | --- |
| a | Read a record's drafts and discussion as a stranger. |
| b | List and post comments on a draft, a paper in review and an unlisted paper, as a reader and as its owner. |
| c | Read the reported-comments queue as RDCO, the System Admin, a student, an owner and ITSO. |

**3.133.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 404, and no tracker shows them. | Pass |
| b | 404 each time, the same as a missing record. | Pass |
| c | 200 for the first two, 403 for the rest. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.133.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_review_threads.py::DraftsAndStrangersTests::test_a_stranger_reads_neither_the_draft_nor_the_discussion` |
| b | `backend/apps/records/test_public_comments.py::OnlyPublishedPapersTests::test_a_paper_that_is_not_published_answers_like_a_hidden_record` |
| c | `backend/apps/records/test_comment_reports.py::QueueTests::test_rdco_and_the_system_admin_read_it_and_nobody_else_does` |

#### 3.134 Case 134: STD-3.6-05 Discussion privacy and history (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.6 | Journey | AM | 2 | Automated | L-07 | **Pass** |

**3.134.1 Purpose**

Comments stay private and stay on their Version. This journey drives the API; it opens no page.

**3.134.2 Inputs**

| | Input |
| :---: | --- |
| a | Comment as the Adviser, reply as the owner, and read the discussion as a stranger and as an office not on the record. |

**3.134.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Comment and reply are on v1. The comment is a draft until the review is finished. The stranger gets 404 and the office 403 or 404. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.134.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/05-discussion-history.spec.ts::a comment and its reply are bound to the Version they were made on` |
| a | `e2e/specs/05-discussion-history.spec.ts::the discussion is private to the Record's participants` |

#### 3.135 Case 135: STD-3.6-06 A thread on a passage (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.6 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.135.1 Purpose**

A person anchors a thread to a passage and sees it after a new Version.

**3.135.2 Inputs**

| | Input |
| :---: | --- |
| a | Select a passage, open a Must fix thread, and send it; the owner edits that passage in a new Version and answers. |

**3.135.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The thread shows beside the new text, marked changed, with the owner's answer, still open until the reviewer resolves it. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.135.4 Test Procedure**

1. As a seated reviewer, select a sentence in the manuscript and open a Must fix thread.
2. Finish review with Request changes.
3. As the student, upload a manuscript with that sentence changed, answer Addressed, and Submit new version.
4. As the reviewer, open the thread, read what it says about the passage, and resolve it.

**3.135.5 Screenshot**

![Screenshot 51](diagrams/std-v3/screens/M-3.6-06.png)
*Screenshot 51: The reviewer's Threads tab after v2: the Must fix thread followed into the new text ("Now in v2"), marked Outdated since v2, with the owner's Addressed answer, still open. Local build of the pin, not the run L-13 records.*

### FR-3.7 Turnaround, Reminders and Escalation

**Screens of FR-3.7, from SRS 3.0**

![Screenshot 52](diagrams/srs-sdd-v3/screens/S-3.7-analytics.png)
*Screenshot 52: Workflow analytics (RDCO) (local build)*

#### 3.136 Case 136: STD-3.7-01 Due dates and overdue

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.7 | Unit | BVA, EP | 6 | Automated | L-01 | **Pass** |

**3.136.1 Purpose**

A due date is computed in working days, in Manila time.

**3.136.2 Inputs**

| | Input |
| :---: | --- |
| a | Two working days from Thursday 25 March 2027, with the Friday a holiday. |
| b | Read overdue at 08:00 on the due day, at 23:59:00, at 23:59:01, and at 23:59:01 with the clock paused. |
| c | Start a clock for a party with no turnaround. |

**3.136.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Tuesday 30 March 2027. | Pass |
| b | No, no, yes, no. | Pass |
| c | No due date. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.136.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_deadline_calendar.py::DeadlineCalendarTests::test_count_starts_after_opening_day_skips_weekend_and_holiday` |
| b | `backend/apps/reviews/test_deadline_calendar.py::DeadlineCalendarTests::test_due_at_2359_not_in_the_due_morning_and_pauses_suppress_overdue` |
| c | `backend/apps/reviews/test_deadline_calendar.py::DeadlineCalendarTests::test_no_turnaround_means_no_deadline` |

#### 3.137 Case 137: STD-3.7-02 Extend and pause

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.7 | API, Integration | AM, ST | 2 | Automated | L-01 | **Pass** |

**3.137.1 Purpose**

Only the office's own coordinator extends, and a party's own document request pauses its clock.

**3.137.2 Inputs**

| | Input |
| :---: | --- |
| a | Extend ITSO's review as the owner, the Adviser, an ITSO member, IERC's coordinator, RDCO, a stranger, and ITSO's coordinator with a blank reason, a real one, and the same date again. |
| b | Open two overlapping ITSO document requests and an IERC one; close ITSO's. |

**3.137.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403 for five, 404 for the stranger, 400, 200, 400. The original date is kept beside the new one, with one extension. | Pass |
| b | ITSO is not overdue while either of its own is open. When the last closes, the due date moves later once, by one audited extension. IERC's request changes nothing. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.137.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_deadlines.py::AssignmentDeadlineTests::test_only_own_coordinator_extends_with_reason_and_later_date` |
| b | `backend/apps/reviews/test_deadlines.py::AssignmentDeadlineTests::test_overlapping_own_requests_pause_once_other_party_does_not` |

#### 3.138 Case 138: STD-3.7-03 Reminders and escalation

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.7 | Integration | BVA, DT | 6 | Automated | L-01 | **Pass** |

**3.138.1 Purpose**

Reminders and escalation go out on their day, once, to the right people.

**3.138.2 Inputs**

| | Input |
| :---: | --- |
| a | Run the job three and two working days before the due date. |
| b | Run it late on the due day, then three times on the first overdue days. |
| c | Run it on overdue days through the fifth, then after a long gap. |
| d | Run it for an overdue Adviser. |

**3.138.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Nothing, then "Review Due Soon" to the seat holder. | Pass |
| b | Nothing on the due day. One "Review Overdue" to the office's coordinator, naming the paper, the reviewer and one working day overdue. | Pass |
| c | A second notice on the fifth working day. After the gap, only the latest owed one. | Pass |
| d | Nothing is sent and nothing is recorded. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.138.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_reminders.py::ReminderTests::test_seat_holder_is_told_two_working_days_before` |
| b | `backend/apps/reviews/test_reminders.py::EscalationTests::test_first_working_day_overdue_tells_the_coordinator_once` |
| c | `backend/apps/reviews/test_reminders.py::EscalationTests::test_repeats_every_five_working_days_and_catches_up_only_latest` |
| d | `backend/apps/reviews/test_reminders.py::EscalationTests::test_adviser_never_escalates` |

#### 3.139 Case 139: STD-3.7-04 A due date decides nothing, and analytics is RDCO's

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.7 | API, Integration | AM, ST | 2 | Automated | L-01 | **Pass** |

**3.139.1 Purpose**

Lateness is visible and decides nothing, and analytics belongs to RDCO.

**3.139.2 Inputs**

| | Input |
| :---: | --- |
| a | Escalate an overdue review, and search the workflow code for reads of a due date. |
| b | Read workflow analytics as ITSO, with and without naming its own office. |

**3.139.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The escalation is audited. The record, assignment, Seats and clearances are identical before and after. No decision, office review, routing, revision or withdrawal code reads a due date. | Pass |
| b | 403 both times. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.139.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_reminders.py::EscalationTests::test_escalation_records_audit_without_changing_workflow_or_clearances_or_seats` |
| a | `backend/apps/reviews/test_deadlines.py::AssignmentDeadlineTests::test_no_transition_clearance_or_decision_reads_deadline` |
| b | `backend/apps/reviews/test_analytics.py::AnalyticsEndpointTests::test_offices_are_refused_the_endpoint` |

#### 3.140 Case 140: STD-3.7-05 Extension and escalation (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.7 | Journey | ST | 6 | Automated | L-07 | **Pass** |

**3.140.1 Purpose**

Extension and escalation on a production-settings stack. The acts go through the API; the overdue list is read in a browser.

**3.140.2 Inputs**

| | Input |
| :---: | --- |
| a | Extend without a reason, as a member, and as the coordinator; then move the due date two working days back and run the job. |

**3.140.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400, 403, then a later date. The coordinator is notified. The turn is still ITSO's, pending, and the record's status is unchanged. My Reviews, Overdue only, shows the paper. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.140.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/04-coordination.spec.ts::an Extension needs a reason and moves the Due date later, beside the original` |
| a | `e2e/specs/04-coordination.spec.ts::an overdue turn escalates to the coordinators and decides nothing` |

#### 3.141 Case 141: STD-3.7-06 Overdue row, filter and extension (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.7 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.141.1 Purpose**

A person finds an overdue review and extends it on screen.

**3.141.2 Inputs**

| | Input |
| :---: | --- |
| a | As ITSO's coordinator, find the overdue record, filter to it, and extend it. |

**3.141.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The row says how many days overdue. Overdue only leaves just that row. An extension is refused without a reason, and afterwards shows the new date beside the original. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.141.4 Test Procedure**

1. Set ITSO a turnaround and put one of its reviews two working days overdue with the test command.
2. As ITSO's coordinator, open My Reviews and tick Overdue only.
3. Extend the review: first with no reason, then with one.
4. Read the date on the row and in the Review tab.

**3.141.5 Screenshot**

![Screenshot 53](diagrams/std-v3/screens/M-3.7-06.png)
*Screenshot 53: Left: ITSO's coordinator with Overdue only on, one review two working days overdue. Right: after an extension with a reason, the review's Details show the new date and the original. Local build of the pin, not the run L-13 records.*

### FR-3.8 IP Documents and the IP Label

**Screens of FR-3.8, from SRS 3.0**

![Screenshot 54](diagrams/srs-sdd-v3/screens/S-3.8-itso-ip-documents.png)
*Screenshot 54: An IP-marked paper as ITSO sees it: each IP document's status, the IP Status it gives (Patent) and "Release IP mark" (local build)*

*Same screen as Screenshot 32: RDCO's view of a record ready to decide, with its embargo card.*

#### 3.142 Case 142: STD-3.8-01 Mark, tag and release

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.8 | API, Component | AM, EP, ST | 2 | Automated | L-01, L-02 | **Pass** |

**3.142.1 Purpose**

Office staff mark a paper as IP, Discover filters by IP kind, and ITSO releases the mark (IR-1355, IR-1356).

**3.142.2 Inputs**

| | Input |
| :---: | --- |
| a | As KTTO, mark a record as IP. |
| b | As ITSO, release the mark of a paper that meets every other condition. |
| c | In Discover's filters choose Patent. |

**3.142.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200, stored as IP. Its IP kind comes from its IP documents (3.8-10), not from this mark. | Pass |
| b | 200. The gate refused it only for the mark before, and allows it after. The mark stays, with who released it and when. | Pass |
| c | The server is asked for IP type patent. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.142.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/tests.py::TagsPermissionTests::test_staff_can_set_tags` |
| b | `backend/apps/records/test_ip_release.py::WhoReleasesTests::test_itso_releases_it_with_who_and_when_and_the_mark_stays` |
| c | `frontend/src/features/discover/DiscoverPage.test.tsx::filters by one IP type through ip_type` |

#### 3.143 Case 143: STD-3.8-02 IP refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.8 | API, Component | AM | 2 | Automated | L-01, L-02 | **Pass** |

**3.143.1 Purpose**

Nobody else marks, releases or clears.

**3.143.2 Inputs**

| | Input |
| :---: | --- |
| a | As the owner, mark the record. |
| b | Release the mark as KTTO, RDCO, IERC, the Adviser, an owner and a reader of the published paper. |
| c | Clear the mark as KTTO, RDCO, ITSO and IERC. |
| d | Read a marked paper's offered acts as each role, and open its card with and without the right to release. |

**3.143.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403. | Pass |
| b | 403 each time, still unreleased. | Pass |
| c | 400 each time. The paper is still marked and the gate still refuses it. | Pass |
| d | Only ITSO is offered the release. The card offers it only where the server does, and asks before releasing. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.143.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/tests.py::TagsPermissionTests::test_owner_cannot_set_tags` |
| b | `backend/apps/records/test_ip_release.py::WhoReleasesTests::test_no_other_role_can_release_it` |
| b | `backend/apps/records/test_ip_release.py::WhoReleasesTests::test_a_reader_of_the_published_paper_cannot` |
| c | `backend/apps/records/test_ip_release.py::TagsCannotClearTheMarkTests::test_no_office_can_clear_it_ktto_included` |
| d | `backend/apps/records/test_ip_release.py::OfferedTests::test_only_itso_is_offered_it_on_a_marked_paper` |
| d | `frontend/src/features/records/paper-view/EmbargoCard.test.tsx::is offered only where the server offers it, and asks first` |
| d | `frontend/src/features/records/paper-view/EmbargoCard.test.tsx::is absent without the capability` |

#### 3.144 Case 144: STD-3.8-03 Set an IP document Filed, then ITSO releases (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.8 | Manual | EX | 3 | Manual | L-13 | **Pass** |

**3.144.1 Purpose**

A person sees ITSO set an IP document Filed, the label follow, and ITSO release the mark, on screen.

**3.144.2 Inputs**

| | Input |
| :---: | --- |
| a | As ITSO set a sent Patent Draft to Filed; as RDCO and as KTTO look for a release; as ITSO release it. |

**3.144.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The paper's label shows Patent once published, and Discover's Patent filter finds it. Only ITSO is offered the status change and the release, and the record then shows it as released. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.144.4 Test Procedure**

1. As the owner of a submitted paper marked as IP, send its Patent Draft.
2. As an ITSO member, open the paper's IP documents and set the Patent Draft to Filed.
3. As RDCO, then as KTTO, look for the status change and the release act.
4. As ITSO, release it. As RDCO, publish it. As a reader, read its label and filter Discover by Patent.

**3.144.5 Screenshot**

![Screenshot 55](diagrams/std-v3/screens/M-3.8-03.png)
*Screenshot 55: An ITSO member's IP filing panel after setting the sent Patent Draft to Filed. Local build of the pin, not the run L-13 records.*

#### 3.145 Case 145: STD-3.8-04 IP document statuses and the public label

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.8 | API | AM, DT, ST | 2 | Automated | L-01, L-02 | **Pass** |

**3.145.1 Purpose**

ITSO sets each IP document's status, the public IP label follows the documents, and a release records who and which kinds (IR-1356, ADR-077).

**3.145.2 Inputs**

| | Input |
| :---: | --- |
| a | As ITSO, move a sent IP document from For Application to Filed; submit a new Version. |
| b | Set one IP document Filed, another Reviewed; filter Discover by the filed kind; try to set the IP kind by hand. |
| c | Read the statuses as the owner, an office and a reader of the published paper. |
| d | As ITSO, release a marked paper. |

**3.145.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The status is saved and audited, on that document only, and kept across the new Version. ITSO's screen offers the change only on a sent document. | Pass |
| b | The public label shows only the Filed or Approved kinds, Discover finds the paper by the filed kind, and the IP kind cannot be set by hand. | Pass |
| c | The owner and offices see where each IP document stands, the owner with nothing to change. A reader of the published paper gets 403, and the screen neither shows nor asks for them. | Pass |
| d | The release is recorded with who released it and the IP kinds at that moment. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.145.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_ip_documents.py::SettingAStatusTests::test_itso_moves_a_sent_document_and_it_is_audited` |
| a | `backend/apps/documents/tests/test_ip_documents.py::SettingAStatusTests::test_each_document_has_its_own_status_kept_across_new_versions` |
| a | `frontend/src/features/records/paper-view/IpDocuments.test.tsx::lets ITSO move a sent document, and offers nothing for one not sent` |
| b | `backend/apps/documents/tests/test_ip_documents.py::WhoSeesTests::test_the_public_label_shows_only_filed_or_approved_kinds` |
| b | `backend/apps/documents/tests/test_ip_documents.py::WhoSeesTests::test_discover_filters_by_a_filed_kind` |
| b | `backend/apps/documents/tests/test_ip_documents.py::WhoSeesTests::test_the_ip_kind_is_no_longer_set_by_hand` |
| c | `backend/apps/documents/tests/test_ip_documents.py::WhoSeesTests::test_the_owner_and_offices_read_the_statuses_and_a_reader_does_not` |
| c | `frontend/src/features/records/paper-view/IpDocuments.test.tsx::shows an owner where each IP document stands, with nothing to change` |
| c | `frontend/src/features/records/paper-view/IpDocuments.test.tsx::is not shown, nor read, to someone who doesn't read the paper's documents` |
| d | `backend/apps/records/test_ip_release.py::AuditTests::test_a_release_is_recorded_with_who_and_the_ip_kinds` |

#### 3.146 Case 146: STD-3.8-05 IP document refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.8 | API | AM | 2 | Automated | L-01, L-02 | **Pass** |

**3.146.1 Purpose**

Nobody but ITSO sets a status, and only on a sent IP document.

**3.146.2 Inputs**

| | Input |
| :---: | --- |
| a | Set a status as KTTO, RDCO and the owner; set one on a document that is not an IP document, on one never sent, and on a draft. |

**3.146.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Refused each time (a draft with 400 or 404), with nothing changed, and the screen keeps the server's reason. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.146.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_ip_documents.py::SettingAStatusTests::test_only_itso_sets_one` |
| a | `backend/apps/documents/tests/test_ip_documents.py::SettingAStatusTests::test_a_document_must_be_an_ip_document_that_was_sent` |
| a | `backend/apps/documents/tests/test_ip_documents.py::SettingAStatusTests::test_a_draft_takes_no_status` |
| a | `frontend/src/features/records/paper-view/IpDocuments.test.tsx::keeps the server's reason when a status is refused` |

#### 3.147 Case 147: STD-3.8-06 RDCO is warned before publishing

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-3.8 | Component | DT | 6 | Automated | L-01, L-02 | **Pass** |

**3.147.1 Purpose**

RDCO is warned before publishing a paper whose IP filing is still in application, and may still publish (IR-1356).

**3.147.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, publish a paper with an IP document not yet filed (For Application or Reviewed); keep one unlisted; publish one whose IP documents are all filed, and one with none. |

**3.147.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Only the first warns, naming the documents, and RDCO can still publish. The dialog tests supply the server's flags for the unlisted, all-filed and none cases. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.147.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_ip_documents.py::RdcoWarningTests::test_rdco_is_warned_before_publishing_while_an_ip_document_is_in_application` |
| a | `frontend/src/features/records/paper-view/DecisionDialog.test.tsx::warns before publishing, naming the documents, and still lets RDCO publish` |
| a | `frontend/src/features/records/paper-view/DecisionDialog.test.tsx::says nothing when keeping it unlisted, or when everything is filed` |
| a | `frontend/src/features/records/paper-view/DecisionDialog.test.tsx::says nothing when no IP document is in application` |

### The Review Workspace (SRS v3 Module 3, no FR- id)

SRS v3 lists these rules for the review screen in Module 3's introduction ([ADR-032](adr/032-adviser-first-review-and-office-reviewer-pools.md) §10, as amended from 25 to 27 November 2026). What the server allows is unchanged by them. Each is IMPLEMENTED under its ticket.

#### 3.148 Case 148: STD-RW-01 Start review

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| Review workspace | Component | FI, ST | 3 | Automated | L-02 | **Pass** |

**3.148.1 Purpose**

A review not yet started is covered by a grey layer with Start review in its middle; the paper beside it stays readable (IR-1336).

**3.148.2 Inputs**

| | Input |
| :---: | --- |
| a | Open the Review tab on a review not yet started, then press Start review. |
| b | Press Start review when the start cannot be recorded. |

**3.148.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The pane is covered and nothing under it can be reached; Start review is the cover's one action, over the footer. Pressing it starts the review and lifts the cover. | Pass |
| b | The cover stays and says the start failed. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.148.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/records/paper-view/threads/ThreadsWorkspace.test.tsx::covers the panel with Start review, and leaves nothing under it to reach` |
| a | `frontend/src/features/records/paper-view/threads/ThreadsWorkspace.test.tsx::starts the review from the cover` |
| a | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::puts an unopened review's one action, Start review, on the cover over the footer (IR-681, IR-1336)` |
| b | `frontend/src/features/records/paper-view/threads/ThreadsWorkspace.test.tsx::says so and keeps the cover when the start could not be recorded` |

#### 3.149 Case 149: STD-RW-02 Comment waits for the start

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| Review workspace | Component | ST | 6 | Automated | L-02 | **Pass** |

**3.149.1 Purpose**

The reader's Comment waits for the viewer's own review to start (IR-1341).

**3.149.2 Inputs**

| | Input |
| :---: | --- |
| a | Before starting, select a passage on a seated review and on an office review nobody has claimed. |

**3.149.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Comment is greyed out with "Start your review to comment", in the reader and in the Threads workspace, even on a passage. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.149.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/records/paper-view/threads/ThreadsWorkspace.test.tsx::greys out the reader's Comment until the review is started, saying why` |
| a | `frontend/src/features/records/paper-view/threads/ThreadsWorkspace.test.tsx::greys out Comment on an office review nobody has claimed yet` |
| a | `frontend/src/features/records/paper-view/PaperPdfReader.test.tsx::stays greyed out, saying why, while the review is not started, even on a passage` |

#### 3.150 Case 150: STD-RW-03 A published paper reads like anyone's unless its review is asked for

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| Review workspace | Component | EP | 6 | Automated | L-02 | **Pass** |

**3.150.1 Purpose**

A published paper shows its author and reviewers what a reader sees, unless it was opened for its review (IR-1339).

**3.150.2 Inputs**

| | Input |
| :---: | --- |
| a | Open a published paper from Discover as its owner, and as a reader at an address that asks for Review. |
| b | Open it for its review from My Library and from My Reviews, and leave an old Review link for Overview. |

**3.150.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Overview and Paper, with no Review tab, both times. | Pass |
| b | Overview, Paper and Review; the review stays open. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.150.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::gives its owner, from Discover, what a reader sees: Overview and Paper, no review` |
| a | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::gives a reader no Review, whatever the address asks` |
| b | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::opens its review from My Library, beside the reader's Paper tab` |
| b | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::opens a reviewer's published paper from My Reviews at its Overview, with Review there` |
| b | `frontend/src/features/records/paper-view/PaperViewPage.test.tsx::keeps the review open when an old Review link is left for Overview` |
| b | `frontend/src/features/library/MyLibraryPage.test.tsx::opens a published paper's review, and one still in review at its Overview (IR-1339)` |

## Module 4: Notifications

### FR-4.1 In-App and Email Notifications

**Screens of FR-4.1, from SRS 3.0**

![Screenshot 56](diagrams/srs-sdd-v3/screens/S-4.1-notifications.png)
*Screenshot 56: Notifications, with answered requests marked (local build)*

#### 3.151 Case 151: STD-4.1-01 A task notice opens and resolves

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-4.1 | API | ST | 3 | Automated | L-01 | **Pass** |

**3.151.1 Purpose**

A notice that asks for an act is open until that act is done, whoever does it.

**3.151.2 Inputs**

| | Input |
| :---: | --- |
| a | Route to ITSO's Pool and read its notice as a member. |
| b | Claim from the Pool and read the notice as both ITSO members. |
| c | Ask the owner for a revision, then submit the new Version. |

**3.151.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Unread and unresolved. | Pass |
| b | Resolved for both, labelled "Claimed by …", and out of the unread list. Whether each has read it is unchanged. | Pass |
| c | The owner's notice is labelled "Answered with a new version on …" and leaves the unread list. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.151.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/notifications/test_resolved_notifications.py::PoolNoticeTests::test_it_is_open_and_unread_until_someone_claims_it` |
| b | `backend/apps/notifications/test_resolved_notifications.py::PoolNoticeTests::test_claiming_resolves_it_for_every_member_and_leaves_read_state_alone` |
| c | `backend/apps/notifications/test_resolved_notifications.py::RevisionNoticeTests::test_a_new_version_resolves_it` |

#### 3.152 Case 152: STD-4.1-02 Notices that never resolve, and refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-4.1 | API | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.152.1 Purpose**

Informational notices stay as they are, and a notice belongs to its recipient.

**3.152.2 Inputs**

| | Input |
| :---: | --- |
| a | Have ITSO clear, and read the owner's notice of it. |
| b | Mark another person's notice as read. |

**3.152.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | It never resolves, and names no task. | Pass |
| b | 404, and nothing is written. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.152.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/notifications/test_resolved_notifications.py::NeverResolvesTests::test_an_informational_notification_never_resolves` |
| b | `backend/apps/notifications/test_failures_and_scope.py::MarkReadScopeTests::test_another_users_direct_notification_is_404_and_writes_nothing` |

#### 3.153 Case 153: STD-4.1-03 A failed notice leaves the act standing

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-4.1 | API | FI | 5 | Automated | L-01 | **Pass** |

**3.153.1 Purpose**

A notice that cannot be written never undoes the act.

**3.153.2 Inputs**

| | Input |
| :---: | --- |
| a | Reject a paper while writing notices fails. |

**3.153.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The record is rejected. No notice exists, and one error naming the record is logged. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.153.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/notifications/test_failures_and_scope.py::NotifyFailureIsLoggedTests::test_a_failed_notice_leaves_the_decision_standing_and_logs_one_error` |

### FR-4.2 Live Updates

#### 3.154 Case 154: STD-4.2-01 A hint is published

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-4.2 | Integration | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.154.1 Purpose**

A hint says what changed, and goes only to the channels of the people concerned.

**3.154.2 Inputs**

| | Input |
| :---: | --- |
| a | Create a notice for a reader about a record. |
| b | Read the channels an ITSO member's stream listens on. |

**3.154.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | One hint, on that reader's channel, naming the library, notifications, reviews and that record. | Pass |
| b | Their own and ITSO's role channel, and no other. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.154.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/live/test_live.py::PublishingTests::test_a_notification_hints_its_recipient_with_the_record` |
| b | `backend/apps/live/test_live.py::StreamViewTests::test_the_stream_listens_on_its_users_and_roles_channels_only` |

#### 3.155 Case 155: STD-4.2-02 Hints and failure

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-4.2 | Integration | FI, ST | 5 | Automated | L-01 | **Pass** |

**3.155.1 Purpose**

Hints follow commits, and a failing publisher harms nothing.

**3.155.2 Inputs**

| | Input |
| :---: | --- |
| a | Create a notice without committing. |
| b | Create a notice while publishing raises a connection error. |

**3.155.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Nothing is sent. | Pass |
| b | The notice exists. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.155.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/live/test_live.py::PublishingTests::test_nothing_is_sent_for_a_rolled_back_write` |
| b | `backend/apps/live/test_live.py::PublishingTests::test_a_failing_publisher_never_fails_the_write` |

#### 3.156 Case 156: STD-4.2-03 Stream refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-4.2 | API | AM, BVA | 2 | Automated | L-01 | **Pass** |

**3.156.1 Purpose**

The stream refuses anyone without a live session and never keeps one alive.

**3.156.2 Inputs**

| | Input |
| :---: | --- |
| a | Open the stream with no token. |
| b | Open the stream on a session idle for 31 minutes. |

**3.156.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 401. | Pass |
| b | 401. The session is neither ended nor touched. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.156.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/live/test_live.py::StreamViewTests::test_no_token_is_refused` |
| b | `backend/apps/live/test_live.py::StreamViewTests::test_an_idle_session_is_refused_and_opening_records_no_activity` |

#### 3.157 Case 157: STD-4.2-04 A queue updates itself between two browsers (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-4.2 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.157.1 Purpose**

Two people watch one queue, which no automated test covers in a browser.

**3.157.2 Inputs**

| | Input |
| :---: | --- |
| a | Keep RDCO's queue open in one browser while a student asks for a download in another. |

**3.157.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The request appears in RDCO's queue without a reload. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.157.4 Test Procedure**

1. Open RDCO's Download requests in one browser and a published paper as a student in another.

**3.157.5 Screenshot**

![Screenshot 57](diagrams/std-v3/screens/M-4.2-04.png)
*Screenshot 57: RDCO's Download requests before and after a student asked in another browser: the new request appears without a reload. Local build of the pin, not the run L-13 records.*

#### 3.158 Case 158: STD-4.2-05 Live staff queues, and reading again when the tab is shown

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-4.2 | Component | FI, ST | 6 | Automated | L-02 | **Pass** |

**3.158.1 Purpose**

Pages where several people act on the same items update on a hint; read-mostly pages read again when the tab is shown, never on a hint (ADR-073 amendment of 2026-11-28; IR-1350, IR-1351).

**3.158.2 Inputs**

| | Input |
| :---: | --- |
| a | Keep the System Admin's Account deletions and RDCO's Reported comments open while a request and a report are made elsewhere, and a hint for another page arrives. |
| b | Make the live read, or the read when the tab is shown, fail. |
| c | Hide and show the tab, give it focus, and send hints of every topic to a page read again when shown; on the Audit log, choose filters first. |

**3.158.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each appears once its queues hint arrives. The other page's hint changes nothing. | Pass |
| b | The list, queue or rows already shown stay. The Reported comments and Audit log pages show no error banner. | Pass |
| c | It reads again when shown (once when focus and visibility arrive together), not when hidden, and never on a hint. The Audit log shows events written meanwhile, with the same filters. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.158.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/admin/AccountDeletionRequestsPage.test.tsx::shows a request made elsewhere once a queues hint arrives` |
| a | `frontend/src/features/admin/ReportedCommentsPage.test.tsx::shows a comment reported elsewhere once a queues hint arrives` |
| a | `frontend/src/features/admin/ReportedCommentsPage.test.tsx::ignores hints for other pages` |
| b | `frontend/src/features/admin/AccountDeletionRequestsPage.test.tsx::keeps the list when the live read fails` |
| b | `frontend/src/features/admin/ReportedCommentsPage.test.tsx::keeps the queue when the live read fails` |
| b | `frontend/src/features/audit/AuditLogPage.test.tsx::keeps the rows when reading again fails, with no error banner` |
| c | `frontend/src/hooks/useFocusRefresh.test.ts::reloads when the page becomes visible, and not when it is hidden` |
| c | `frontend/src/hooks/useFocusRefresh.test.ts::ignores live hints of every topic` |
| c | `frontend/src/hooks/useFocusRefresh.test.ts::reloads once when focus and visibility arrive together` |
| c | `frontend/src/features/audit/AuditLogPage.test.tsx::shows events written meanwhile when the tab is shown again, with the same filters and page` |

## Module 5: Indexing and AI

### FR-5.1 Extraction

#### 3.159 Case 159: STD-5.1-01 Publishing queues the read

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.1 | Integration | ST | 6 | Automated | L-01 | **Pass** |

**3.159.1 Purpose**

Publishing is what sends a paper to be read.

**3.159.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, publish a paper whose owner consented. |
| b | Complete a read, then fail one. |

**3.159.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Exactly that paper is queued. | Pass |
| b | The completed read queues chunking of that extraction. The failed one queues nothing. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.159.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_publishing_sends_to_ai.py::PublishingSendsThePaperTests::test_rdco_publishing_a_paper_queues_it` |
| b | `backend/apps/documents/tests/test_manuscript_extraction_task.py::test_a_successful_extraction_queues_chunking` |
| b | `backend/apps/documents/tests/test_manuscript_extraction_task.py::test_a_failed_extraction_does_not_queue_chunking` |

#### 3.160 Case 160: STD-5.1-02 What queues nothing

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.1 | Integration | DT | 2 | Automated | L-01 | **Pass** |

**3.160.1 Purpose**

A paper that is not published is not read.

**3.160.2 Inputs**

| | Input |
| :---: | --- |
| a | Keep a released, consented paper unlisted. |
| b | Release the embargo of a paper still in review. |

**3.160.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Nothing is queued. | Pass |
| b | Nothing is queued. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.160.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_publishing_sends_to_ai.py::PublishingSendsThePaperTests::test_keeping_it_unlisted_queues_nothing` |
| b | `backend/apps/reviews/test_publishing_sends_to_ai.py::PublishingSendsThePaperTests::test_releasing_a_paper_still_in_review_queues_nothing` |

#### 3.161 Case 161: STD-5.1-03 Retries, the extractor and its price

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.1 | Integration, Unit | BVA, EP | 6 | Automated | L-01 | **Pass** |

**3.161.1 Purpose**

A failed read is retried, one extractor exists, and no read is sent unpriced.

**3.161.2 Inputs**

| | Input |
| :---: | --- |
| a | Fail every attempt as unavailable. |
| b | List the extractors that can be configured. |
| c | Start with debugging off and no Unstructured key. |
| d | Read with admission enforced and no price set. |

**3.161.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Four attempts, 60, 180 and 540 seconds apart, then failed with the message for temporary trouble. | Pass |
| b | Unstructured only. | Pass |
| c | Startup is refused, naming the key. | Pass |
| d | Refused as not configured. The vendor is not called and nothing is reserved. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.161.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_extraction_failures.py::test_a_transient_failure_retries_after_one_three_and_nine_minutes` |
| b | `backend/apps/ai/extraction/tests/test_selection.py::test_unstructured_is_the_only_backend` |
| c | `backend/apps/ai/extraction/tests/test_selection.py::test_production_refuses_to_start_without_an_unstructured_key` |
| d | `backend/apps/documents/tests/test_unstructured_admission.py::test_a_missing_unstructured_price_refuses_as_not_configured` |

#### 3.162 Case 162: STD-5.1-04 A real paper is read by the real service (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.1 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.162.1 Purpose**

The real Unstructured service reads a real paper. It spends credits, so it needs approval first.

**3.162.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish a consented, released paper with the vendor key and admission limits set. |

**3.162.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The extraction completes with text, tables and figures, and chunking follows. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.162.4 Test Procedure**

1. Set the Unstructured key and the admission limits, with approval to spend.
2. Publish a released paper whose Contact person answered Yes.
3. Read the extraction's state and its figures on the paper's page.

### FR-5.2 Chunking and Embedding

#### 3.163 Case 163: STD-5.2-01 Chunking guarantees

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.2 | Unit | PB | 6 | Automated | L-01 | **Pass** |

**3.163.1 Purpose**

Chunking never exceeds its ceiling and never loses text, for generated documents as well as examples.

**3.163.2 Inputs**

| | Input |
| :---: | --- |
| a | Chunk generated documents with generated ceilings, by every registered strategy. |
| b | Chunk generated documents with a ceiling of 16 and rejoin them. |

**3.163.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | No chunk's token count, stored or recounted, is over the ceiling. | Pass |
| b | The words rejoin to the original. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.163.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/chunking/tests/test_chunker_core.py::test_property_token_ceiling_is_a_guarantee` |
| b | `backend/apps/ai/chunking/tests/test_chunker_core.py::test_property_no_content_is_lost` |

#### 3.164 Case 164: STD-5.2-02 The chunk-set swap

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.2 | Integration | CC, FI | 5 | Automated | L-01 | **Pass** |

**3.164.1 Purpose**

Replacing a paper's chunks is atomic.

**3.164.2 Inputs**

| | Input |
| :---: | --- |
| a | Read the active set on another connection in the middle of a swap. |
| b | Make the swap fail half way. |

**3.164.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Exactly the old set. After the commit, exactly the new one. | Pass |
| b | The old set is still the active one. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.164.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_incremental_rechunk.py::TestAtomicSwap::test_a_concurrent_reader_never_observes_zero_or_two` |
| b | `backend/apps/ai/tests/test_incremental_rechunk.py::TestAtomicSwap::test_a_failed_swap_leaves_the_previous_set_active` |

#### 3.165 Case 165: STD-5.2-03 Embedding

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.2 | Integration | BVA, DT, EP | 6 | Automated | L-01 | **Pass** |

**3.165.1 Purpose**

Vectors are written once, for the right text, at the right width.

**3.165.2 Inputs**

| | Input |
| :---: | --- |
| a | Embed a three-chunk paper. |
| b | Change one of two chunks and embed again. |
| c | Embed with a provider of 8 dimensions. |

**3.165.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Three vectors in the active space, each of the column's width (1,024 at this commit). | Pass |
| b | One chunk is sent. One is embedded and one skipped. | Pass |
| c | Refused, naming 8 dimensions, before the vendor is called. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.165.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_chunk_embedding.py::ChunkEmbeddingTests::test_a_chunked_record_gets_a_vector_per_chunk_under_the_active_space` |
| b | `backend/apps/ai/tests/test_chunk_embedding.py::IdempotencyTests::test_a_re_chunk_pays_only_for_the_chunks_whose_text_changed` |
| c | `backend/apps/ai/tests/test_chunk_embedding.py::SpaceConsistencyTests::test_a_provider_of_the_wrong_width_is_refused_before_the_vendor_call` |

### FR-5.3 Disclosure Gate

**Screens of FR-5.3, from SRS 3.0**

*Same screen as Screenshot 32: RDCO's view of a record ready to decide, with its embargo card.*

#### 3.166 Case 166: STD-5.3-01 The gate's conditions

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.3 | Unit | DT | 2 | Automated | L-01 | **Pass** |

**3.166.1 Purpose**

The gate is a conjunction: published, released, unmarked or released, and consented.

**3.166.2 Inputs**

| | Input |
| :---: | --- |
| a | Ask with every condition met. |
| b | Ask with each condition failing alone. |
| c | Ask for a paper that is released and consented but not published. |

**3.166.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Allowed. | Pass |
| b | Refused each time. | Pass |
| c | Refused, with unpublished as the only reason. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.166.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/policy/tests/test_disclosure_policy.py::EmbargoStateTests::test_a_release_allows` |
| b | `backend/apps/ai/policy/tests/test_disclosure_policy.py::IndependentInputTests::test_any_single_failing_input_refuses_on_its_own` |
| c | `backend/apps/ai/policy/tests/test_disclosure_policy.py::PublicationTests::test_an_unpublished_paper_is_refused_though_released_and_consented` |

#### 3.167 Case 167: STD-5.3-02 Embargo dates and releases

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.3 | API, Integration | AM, BVA | 2 | Automated | L-01 | **Pass** |

**3.167.1 Purpose**

A person ends an embargo. A date never does.

**3.167.2 Inputs**

| | Input |
| :---: | --- |
| a | Read a dated paper on the date and after it. |
| b | Release an undated and a dated paper, as the Adviser and as RDCO. |
| c | Set a missing, empty, worded and past date, then today's. |

**3.167.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Still active and refused. | Pass |
| b | 200. Released, with who and when, the date kept, and the gate allows it. | Pass |
| c | 400 naming the field for the first five, with nothing stored. Today's is accepted. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.167.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/policy/tests/test_embargo_rows.py::TestADatedPaper::test_a_date_arriving_or_passing_opens_nothing` |
| b | `backend/apps/records/test_embargo_acts.py::ReleasingAnEmbargoTests::test_the_adviser_and_rdco_release_it_with_who_and_when` |
| c | `backend/apps/records/test_embargo_acts.py::SettingADateTests::test_it_needs_a_date_from_today_on` |
| c | `backend/apps/records/test_embargo_acts.py::SettingADateTests::test_todays_date_is_accepted_because_it_has_not_passed` |

#### 3.168 Case 168: STD-5.3-03 Gate refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.3 | API, Integration | AM, DT, ST | 2 | Automated | L-01 | **Pass** |

**3.168.1 Purpose**

No one else releases, and a refused paper sends nothing anywhere.

**3.168.2 Inputs**

| | Input |
| :---: | --- |
| a | Release as the student owner and co-owner of the paper. |
| b | Index an embargoed paper, and read its Overview. |
| c | Set an embargo on a released, published paper. |
| d | Change a person's answer from Yes to No. |

**3.168.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403, still active. | Pass |
| b | No chunk reaches the vendor and no vector is stored. The Overview is unavailable and the model is not called. | Pass |
| c | The answer says what was already sent can't be recalled. Afterwards neither passages nor the summary are sent. | Pass |
| d | Earlier papers keep Yes. A new draft gets No. The change is stored as an answer, and no earlier paper is updated. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.168.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_embargo_acts.py::ReleasingAnEmbargoTests::test_a_student_owner_cannot_even_on_their_own_paper` |
| b | `backend/apps/ai/tests/test_embargo_every_way_out.py::TestIndexing::test_a_blocked_paper_sends_no_chunk` |
| b | `backend/apps/ai/tests/test_embargo_every_way_out.py::TestAiOverview::test_a_blocked_paper_gets_no_overview` |
| c | `backend/apps/ai/tests/test_embargo_every_way_out.py::TestTheActsThroughTheRealGate::test_setting_one_stops_further_sending_and_says_what_left` |
| d | `backend/apps/records/test_ai_answer.py::TestChangingTheAnswer::test_yes_to_no_reaches_forward_only` |

#### 3.169 Case 169: STD-5.3-04 The AI runtime and the gate agree

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.3 | Integration | AM | 2 | Automated | L-01 | **Pass** |

**3.169.1 Purpose**

The AI runtime's database check and Django's gate admit exactly the same papers.

**3.169.2 Inputs**

| | Input |
| :---: | --- |
| a | Read every paper in a fixture of published, unreleased, marked, unconsented and other papers, as every role, through the runtime's role. |

**3.169.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each reader reads exactly the published, released ones, which is exactly what the gate allows that reader. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.169.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_ai_disclosure_reads_db.py::test_only_published_released_papers_reach_the_runtime` |
| a | `backend/apps/ai/tests/test_ai_disclosure_reads_db.py::test_the_database_check_agrees_with_the_python_gate` |

### FR-5.4 Ask IRIS

**Screens of FR-5.4, from SRS 3.0**

![Screenshot 58](diagrams/srs-sdd-v3/screens/S-5.4-ask-iris.png)
*Screenshot 58: Ask IRIS: the conversation history on the left; it cannot load conversations because the AI runtime is not running locally (local build)*

#### 3.170 Case 170: STD-5.4-01 A cited answer from readable sources

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.4 | Integration | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.170.1 Purpose**

An answer rests on passages, counts and details that are exactly what the record holds and the reader may read.

**3.170.2 Inputs**

| | Input |
| :---: | --- |
| a | Search, open a passage, read its page and outline, and answer with a citation. |
| b | Count a research area as a reader and as the owner of a draft in it. |
| c | Ask for a paper's details. |

**3.170.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | One paper found of two inspected. The passage's text, page, section and revision are the stored ones. The stored citation carries the same page, quote and revision. | Pass |
| b | 2 for both, "of the records you can see". The draft is in neither count. | Pass |
| c | Title, authors, the Adviser by name, three years, type, area, PSCED, keywords, abstract and date added as recorded. The Adviser's account is not in them. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.170.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_ai_runtime_research_db.py::test_a_reader_finds_a_paper_and_opens_its_passage_at_the_exact_revision` |
| b | `backend/apps/ai/tests/test_ai_runtime_metadata_db.py::test_an_area_count_is_exact_over_each_readers_own_population` |
| c | `backend/apps/ai/tests/test_ai_runtime_paper_details_db.py::test_a_reader_gets_everything_the_publish_form_recorded` |

#### 3.171 Case 171: STD-5.4-02 Runs: once, whole, resumable

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.4 | API, Integration | FI, ST | 5 | Automated | L-01 | **Pass** |

**3.171.1 Purpose**

A question is one run, committed whole, that survives the reader leaving.

**3.171.2 Inputs**

| | Input |
| :---: | --- |
| a | Submit the same question twice with one key. |
| b | Commit a Turn whose second citation breaks a database rule. |
| c | Leave a queued run, let the worker finish it, and reconnect from the cursor. |

**3.171.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201, then 200 with the same run. One Turn, journalled admitted, started, completed. | Pass |
| b | The run ends failed with `commit_failed`. No Turn is written and the Conversation's revision has not moved. | Pass |
| c | The journal after the cursor, in order, ending completed. One attempt, and the allowance is unchanged. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.171.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_ai_runtime_runs_db.py::test_a_repeated_submission_is_one_run_and_one_turn` |
| b | `backend/apps/ai/tests/test_ai_runtime_runs_db.py::test_turn_citations_revision_and_journal_commit_together` |
| c | `backend/apps/ai/tests/test_ai_runtime_lifecycle_db.py::test_a_reader_who_left_a_queued_run_reconnects_with_a_cursor_and_is_replayed_in_order` |

#### 3.172 Case 172: STD-5.4-03 Ask IRIS refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.4 | API, Integration | AM, EP, FI, ST | 2 | Automated | L-01 | **Pass** |

**3.172.1 Purpose**

Ask IRIS answers nobody from what they may not read, and its old path is closed.

**3.172.2 Inputs**

| | Input |
| :---: | --- |
| a | Search for a draft's words as its owner and as another reader, and open a forged handle. |
| b | Inspect, stop, reopen, delete and follow up another reader's run. |
| c | Replace a cited source while the run is answering. |
| d | Cite a paper the reader excluded, in the draft and in both repairs. |
| e | Call Django's retired answer routes. |

**3.172.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | No match, nothing inspected, the handle unknown. The draft's title appears nowhere. | Pass |
| b | 404 each time, the same as a run that does not exist. The same key from another reader is that reader's own run. | Pass |
| c | The run stops with `source_changed`. | Pass |
| d | The answer carries no citation of it. | Pass |
| e | 410 `retired`. No Turn and no run is written. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.172.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_ai_runtime_research_db.py::test_a_draft_discloses_nothing_even_to_its_owner` |
| b | `backend/apps/ai/tests/test_ai_runtime_runs_db.py::test_another_reader_cannot_inspect_stop_reopen_or_delete` |
| c | `backend/apps/ai/tests/test_ai_runtime_agent_loop_contract.py::test_a_cited_source_replaced_before_commit_fails_safely` |
| d | `backend/apps/ai/tests/test_ai_runtime_agent_loop_contract.py::test_a_citation_of_a_paper_the_reader_excluded_never_reaches_the_answer` |
| e | `backend/apps/ai/tests/test_django_answer_path_retired.py::test_the_old_answer_routes_are_gone_and_write_nothing` |

#### 3.173 Case 173: STD-5.4-04 Queue boundary

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.4 | API | BVA | 6 | Automated | L-01 | **Pass** |

**3.173.1 Purpose**

A full queue says so and starts nothing.

**3.173.2 Inputs**

| | Input |
| :---: | --- |
| a | With a limit of one active run a reader and two queued in all, submit four questions from three readers, repeating one. |

**3.173.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201; then 503 `reader_queue_full`; the repeat 200; the second reader 201; the third 503 `queue_full`. Two runs exist. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.173.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_ai_runtime_dispatch_db.py::test_full_queues_answer_busy_and_write_nothing` |

#### 3.174 Case 174: STD-5.4-05 A failing draft is repaired up to twice

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.4 | Integration | BVA | 6 | Automated | L-01 | **Pass** |

**3.174.1 Purpose**

SRS v3's use case M5-4.1 says the worker repairs a failing draft up to twice.

**3.174.2 Inputs**

| | Input |
| :---: | --- |
| a | Have every draft fail its checks. |

**3.174.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Two repairs are sent, never a third. The failing draft is then delivered whole, its unsupported sentences marked. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.174.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_ai_runtime_agent_loop_contract.py::test_a_draft_still_invalid_after_two_repairs_keeps_every_sentence_and_marks_the_unsupported` |

#### 3.175 Case 175: STD-5.4-06 A real question gets a cited, streamed answer (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.4 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.175.1 Purpose**

A real question is answered by the real models. It spends credits and needs approval first (IR-903).

**3.175.2 Inputs**

| | Input |
| :---: | --- |
| a | Ask a question about a published, indexed paper. |

**3.175.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The answer streams, cites passages, each citation opens the paper at its page, and the Conversation keeps it. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.175.4 Test Procedure**

1. Set the runtime's provider settings and limits, with approval to spend, and index at least one published paper.
2. Ask a question its text answers. Open a citation.
3. Ask a follow-up, reload, and reopen the Conversation.

#### 3.176 Case 176: STD-5.4-07 What the reader sees while a run works

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.4 | Component | EP, ST | 6 | Automated | L-02 | **Pass** |

**3.176.1 Purpose**

While a run works, the reader sees no unchecked text, and the latest answer is in view (IR-1379, IR-1391).

**3.176.2 Inputs**

| | Input |
| :---: | --- |
| a | Ask a follow-up while a run drafts; start a new conversation and wait for its first answer. |
| b | Open a conversation; ask a follow-up. |

**3.176.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Unchecked draft text never shows, and the previous answer shows once. The first answer appears when its run ends, without reopening the conversation. | Pass |
| b | The page scrolls to the start of the latest answer, and a follow-up's answer is brought into view when it lands. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.176.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/ai/components/RuntimeReader.draft.test.tsx::unchecked draft text is never shown, and a follow-up shows the previous answer once (IR-1379)` |
| a | `frontend/src/features/ai/components/RuntimeReader.draft.test.tsx::a new conversation's first answer appears when its run ends, without reopening it (IR-1379)` |
| b | `frontend/src/features/ai/components/RuntimeReader.scroll.test.tsx::opening a conversation scrolls to the start of its latest answer (IR-1391)` |
| b | `frontend/src/features/ai/components/RuntimeReader.scroll.test.tsx::a follow-up's answer is brought into view when it lands (IR-1391)` |

### FR-5.5 Paper Chat

**Screens of FR-5.5, from SRS 3.0**

*Same screen as Screenshot 14: Paper View: a published paper's Overview; its AI Overview is unavailable because no AI vendor is reached locally.*

#### 3.177 Case 177: STD-5.5-01 Paper Chat stays on its paper

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.5 | API, Integration | AM | 2 | Automated | L-01 | **Pass** |

**3.177.1 Purpose**

A Paper Chat reads its paper and nothing else.

**3.177.2 Inputs**

| | Input |
| :---: | --- |
| a | Issue a grant scoped to one paper, and one scoped to a draft the reader cannot see. |
| b | In a Paper Chat, search, and read a page by a handle from another run. |

**3.177.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The first reads that paper only. The second is issued alike and reads nothing. | Pass |
| b | Only its paper is found and inspected. The other handle is unknown. A follow-up on another paper answers 409, and the scoped grant reaches no other Conversation. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.177.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_reader_session_grant_http.py::test_a_paper_chat_session_reads_its_record_alone` |
| b | `backend/apps/ai/tests/test_ai_runtime_research_db.py::test_paper_chat_stays_on_its_record` |

#### 3.178 Case 178: STD-5.5-02 Paper Chat refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.5 | API, Integration | AM, DT | 2 | Automated | L-01 | **Pass** |

**3.178.1 Purpose**

Paper Chat is closed on an unpublished paper and to anyone signed out.

**3.178.2 Inputs**

| | Input |
| :---: | --- |
| a | Read a paper in review through a Paper Chat scope, as its owner. |
| b | Ask for a grant signed out. |

**3.178.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Nothing. A published paper's scope reads that paper. | Pass |
| b | 401 or 403. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.178.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_ai_disclosure_reads_db.py::test_a_paper_chat_scope_on_an_unpublished_paper_reads_nothing` |
| b | `backend/apps/ai/tests/test_reader_session_grant_http.py::test_anonymous_readers_get_nothing` |

#### 3.179 Case 179: STD-5.5-03 A real question about one paper (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.5 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.179.1 Purpose**

A real question about one paper is answered by the real models. It spends credits (IR-903).

**3.179.2 Inputs**

| | Input |
| :---: | --- |
| a | From a published, indexed paper, ask about its method. |

**3.179.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The answer cites only this paper. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.179.4 Test Procedure**

1. As for STD-5.4-06, then open Paper Chat on one paper.
2. Ask about its method, then about a different paper.

### FR-5.6 AI Overview

**Screens of FR-5.6, from SRS 3.0**

*Same screen as Screenshot 14: Paper View: a published paper's Overview; its AI Overview is unavailable because no AI vendor is reached locally.*

#### 3.180 Case 180: STD-5.6-01 The Overview is generated, cited and refreshed

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.6 | API, Integration | CC, EP, ST | 6 | Automated | L-01 | **Pass** |

**3.180.1 Purpose**

An Overview is written once, cites its paper, and follows the manuscript.

**3.180.2 Inputs**

| | Input |
| :---: | --- |
| a | Two readers open a paper with no Overview. |
| b | Generate with a page marker in the reply. |
| c | Re-chunk the paper and read it again. |
| d | Open a paper brief twice, with the job run between. |

**3.180.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Both see it as generating. One job is queued and no model is called by the request. | Pass |
| b | The stored citation names page 9 and that page's passage, and the text shows it as a citation. | Pass |
| c | It is generating again. | Pass |
| d | Generating, then ready: the finding cites page 4, the method is marked not reported, and the model is called once in all. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.180.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_overview_http.py::GeneratedOnceAndCachedTests::test_two_readers_share_one_queued_generation` |
| b | `backend/apps/ai/tests/test_overview_page_citations.py::OverviewPageCitationTests::test_the_stored_overview_cites_a_page` |
| c | `backend/apps/ai/tests/test_overview_http.py::InvalidationTests::test_re_chunking_the_record_invalidates_the_cached_row` |
| d | `backend/apps/ai/tests/test_paper_brief_http.py::test_first_use_queues_and_second_use_reuses_cited_brief` |

#### 3.181 Case 181: STD-5.6-02 Overview refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.6 | API | AM, DT | 2 | Automated | L-01 | **Pass** |

**3.181.1 Purpose**

An Overview is withheld for the right reason, and an embargo is never named.

**3.181.2 Inputs**

| | Input |
| :---: | --- |
| a | Open the Overview of a paper whose owner said No. |
| b | The same, with an embargo too. |
| c | Open the stored Overview of a draft as a stranger. |

**3.181.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Unavailable, with consent as the reason. Nothing is queued, called or stored. | Pass |
| b | Consent is the reason. The word embargo is nowhere in the answer. | Pass |
| c | 404, the same body as a missing paper, and no model is called. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.181.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/tests/test_no_consent_refusal.py::TestAiOverview::test_a_no_paper_says_the_owner_did_not_consent_and_sends_nothing` |
| b | `backend/apps/ai/tests/test_no_consent_refusal.py::TestAiOverview::test_a_no_and_embargoed_paper_names_consent_and_never_the_embargo` |
| c | `backend/apps/ai/tests/test_overview_security.py::test_invisible_cached_record_is_identical_to_missing_and_calls_no_model` |

#### 3.182 Case 182: STD-5.6-03 A real Overview is generated and read (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.6 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.182.1 Purpose**

A real Overview is written by the real model. It spends credits (IR-903).

**3.182.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish and index a paper, then open it. |

**3.182.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | An Overview with citations that open the cited pages. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.182.4 Test Procedure**

1. As for STD-5.1-04, with the summary model configured.
2. Open the paper once its Overview is ready, and follow two citations.

### FR-5.7 Degradation When AI Is Unavailable

**Screens of FR-5.7, from SRS 3.0**

*Same screen as Screenshot 15: Paper View, Paper tab: "Request download" for a reader who does not own the paper; the manuscript is a placeholder file.*

#### 3.183 Case 183: STD-5.7-01 Keyword search answers when AI does not

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.7 | Integration | AM, FI | 2 | Automated | L-01 | **Pass** |

**3.183.1 Purpose**

When the AI vendor fails, keyword search answers under the same rule.

**3.183.2 Inputs**

| | Input |
| :---: | --- |
| a | Retrieve while the vendor's circuit is open. |
| b | Retrieve a draft's words by keyword as a stranger and as its author. |

**3.183.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The keyword match is returned and marked degraded. | Pass |
| b | Nothing for the stranger. The passage for its author, on this keyword path; Ask IRIS's own retrieval discloses nothing of a draft even to its author (STD-5.4-03). | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.183.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/retrieval/tests/test_degraded.py::DegradationTests::test_an_open_circuit_degrades_rather_than_raising` |
| b | `backend/apps/ai/retrieval/tests/test_degraded.py::FullTextFallbackTests::test_it_applies_the_same_visibility_predicate_as_the_vector_path` |

#### 3.184 Case 184: STD-5.7-02 Failures are reported, not hidden

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.7 | API, Integration | FI, ST | 6 | Automated | L-01 | **Pass** |

**3.184.1 Purpose**

A failure is said, and never passed off as something else.

**3.184.2 Inputs**

| | Input |
| :---: | --- |
| a | Retrieve while our own query raises an error. |
| b | Read an unavailable Overview, then retry it. |
| c | Queue a manuscript's read while the queue is down. |

**3.184.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The error is raised. It is not turned into keyword results. | Pass |
| b | Unavailable, then generating, with one job queued. | Pass |
| c | The extraction is marked failed with the message that it could not be queued, and the cause is logged. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.184.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/ai/retrieval/tests/test_degraded.py::DegradationTests::test_an_ordinary_bug_is_not_swallowed_as_an_outage` |
| b | `backend/apps/ai/tests/test_overview_http.py::UnavailableIsNeverCachedTests::test_an_unavailable_generation_is_reported_and_can_be_retried` |
| c | `backend/apps/documents/tests/test_queue_down.py::test_a_manuscript_read_is_marked_failed_when_the_queue_is_down` |

### FR-5.8 Index Administration

#### 3.185 Case 185: STD-5.8-01 Index routes keep to their roles

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.8 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.185.1 Purpose**

Index administration belongs to office staff, and the single-record route does not reach a draft even for them.

**3.185.2 Inputs**

| | Input |
| :---: | --- |
| a | Call every declared AI route as each role. |
| b | As RDCO, re-embed another person's draft. |

**3.185.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each answers as the access table declares: the embed routes are declared for the offices only. | Pass |
| b | 404, the same as a missing record, and no job is created. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.185.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/tests/test_access_matrix.py::AccessMatrixTests::test_ai_routes` |
| b | `backend/apps/records/test_draft_visibility.py::NobodyButItsOwnerOpensADraftTests::test_an_office_cannot_queue_a_draft_for_indexing` |

#### 3.186 Case 186: STD-5.8-02 Re-embed and read the job (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.8 | Manual | EX | 6 | Manual | L-12 | **Pass** |

**3.186.1 Purpose**

The main flow of FR-5.8 has no automated test of its result, so a person runs it. It spends credits if a vendor key is set.

**3.186.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, re-embed one published record, then read the job list. |

**3.186.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | A job is returned with its task id, and the list shows it with its final state. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.186.4 Test Procedure**

1. Sign in as RDCO and call `POST /api/v1/ai/embed/<id>/` for a published record.
2. Call `GET /api/v1/ai/embed/jobs/` until the job ends.
3. Call `GET /api/v1/ai/status/` and read the index's state.

#### 3.187 Case 187: STD-5.8-04 Queue every record with no vector, then read the newest jobs (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-5.8 | Manual | EX | 6 | Manual | L-12 | **Pass** |

**3.187.1 Purpose**

SRS v3's FR-5.8 queues every record with no record vector and lists the 50 newest jobs. No automated test checks either result, so a person runs it. It spends credits if a vendor key is set.

**3.187.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, on a stack holding published records with and without a record vector and more than 50 embedding jobs, queue every record, then read the job list. |

**3.187.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Only the records with no record vector are queued. The list holds the 50 newest jobs, newest first, and takes no filter. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.187.4 Test Procedure**

1. Sign in as RDCO and call `POST /api/v1/ai/embed/all/` on a stack holding records with and without a record vector.
2. Read which records were queued.
3. Call `GET /api/v1/ai/embed/jobs/`, and count the jobs and read their order.

## Module 6: Reader Library and Discovery

### FR-6.1 Saved Records and Reading Status

**Screens of FR-6.1, from SRS 3.0**

![Screenshot 59](diagrams/srs-sdd-v3/screens/S-6.1-my-library.png)
*Screenshot 59: My Library: the count badge, and Waiting on you in the right column (local build)*

![Screenshot 60](diagrams/srs-sdd-v3/screens/S-6.1b-my-library-empty.png)
*Screenshot 60: My Library with nothing submitted yet (Adviser) (local build)*

![Screenshot 61](diagrams/srs-sdd-v3/screens/S-6.1c-reading-history.png)
*Screenshot 61: My Library: the reading history pop-up, cleared by choice (local build)*

#### 3.188 Case 188: STD-6.1-01 Save, change status and follow the account

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.1 | API | ST | 6 | Automated | L-01 | **Pass** |

**3.188.1 Purpose**

A save, its status and the place in the paper belong to the account.

**3.188.2 Inputs**

| | Input |
| :---: | --- |
| a | Save as Want to read, then as Completed. |
| b | Save as Reading on one device and list on another. |
| c | Save a position on page 12, replace the manuscript, and reopen. |

**3.188.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200, and the one save reads Completed. | Pass |
| b | The paper, with Reading. | Pass |
| c | No position, and none is kept. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.188.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/library/tests.py::SaveAndUnsaveTests::test_a_status_saves_the_record_and_a_new_status_replaces_the_old` |
| b | `backend/apps/library/tests.py::TwoDevicesTests::test_a_save_on_one_device_is_seen_with_its_status_on_another` |
| c | `backend/apps/library/test_positions.py::ManuscriptIdentityTests::test_a_replaced_manuscript_never_inherits_the_old_files_place` |

#### 3.189 Case 189: STD-6.1-02 Library refusals and history

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.1 | API | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.189.1 Purpose**

The library refuses what it should and lists only its owner's papers.

**3.189.2 Inputs**

| | Input |
| :---: | --- |
| a | Save with a status of "finished". |
| b | Save another person's draft, and a record that does not exist. |
| c | List while another reader has saved a different paper. |
| d | Visit three papers and clear two of them. |

**3.189.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400, and nothing is saved. | Pass |
| b | 404 with the same body, and nothing is saved. | Pass |
| c | Only the caller's own. | Pass |
| d | 204, and the third is still listed. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.189.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/library/tests.py::SaveAndUnsaveTests::test_an_unknown_status_is_refused_and_writes_nothing` |
| b | `backend/apps/library/tests.py::VisibilityTests::test_saving_an_unreadable_record_is_the_same_404_as_a_missing_one` |
| c | `backend/apps/library/tests.py::OwnershipTests::test_the_list_holds_only_the_callers_own_saves` |
| d | `backend/apps/library/test_history.py::RemoveChosenTests::test_removes_only_the_chosen_papers` |

### FR-6.2 Folders

**Screens of FR-6.2, from SRS 3.0**

*Same screen as Screenshot 59: My Library: the count badge, and Waiting on you in the right column.*

#### 3.190 Case 190: STD-6.2-01 Folders

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.2 | API | ST | 6 | Automated | L-01 | **Pass** |

**3.190.1 Purpose**

Folders hold saves, and nothing but saves.

**3.190.2 Inputs**

| | Input |
| :---: | --- |
| a | Create a folder named Methods. |
| b | File one paper in two folders, then unsave it. |

**3.190.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201, listed, and empty. | Pass |
| b | Both folders are empty. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.190.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/library/test_folders.py::CreateFolderTests::test_a_reader_creates_a_folder_and_finds_it_listed_empty` |
| b | `backend/apps/library/test_folders.py::FilingTests::test_unsaving_takes_the_record_out_of_every_folder` |

#### 3.191 Case 191: STD-6.2-02 Folder refusals and boundaries

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.2 | API | AM, BVA | 2 | Automated | L-01 | **Pass** |

**3.191.1 Purpose**

Folder names and counts are exact, and folders are private.

**3.191.2 Inputs**

| | Input |
| :---: | --- |
| a | Create with an empty, blank, missing, numeric and 61-character name, then 60 characters. |
| b | Create folders to the limit, one more, an existing name, then delete one and create again. |
| c | Rename and file into another reader's folder, and into one that does not exist. |

**3.191.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 naming the field five times, then 201. | Pass |
| b | The extra one is refused with the limit. The existing name answers 200. After deleting, 201. | Pass |
| c | 404 with the same body, and the other reader's folder is unchanged. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.191.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/library/test_folders.py::CreateFolderTests::test_a_name_is_required_and_at_most_sixty_characters` |
| b | `backend/apps/library/test_folders.py::CreateFolderTests::test_the_limit_refuses_a_new_folder_and_deleting_one_makes_room` |
| c | `backend/apps/library/test_folders.py::OwnershipTests::test_another_readers_folder_reads_exactly_like_a_missing_one` |

### FR-6.3 Private Notes and Highlights

#### 3.192 Case 192: STD-6.3-01 Notes keep their revision

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.3 | API | CC, ST | 5 | Automated | L-01 | **Pass** |

**3.192.1 Purpose**

Every save of a note adds a revision, and a save from an old one overwrites nothing.

**3.192.2 Inputs**

| | Input |
| :---: | --- |
| a | Save a note at revision 0, then at revision 1. |
| b | Save from two devices that both opened revision 0. |

**3.192.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Revisions 1 and 2, and the second text is stored. | Pass |
| b | The second answers 409 with the stored text and revision. The stored note is the first. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.192.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/library/test_notes.py::ReadAndWriteTests::test_the_first_save_is_revision_one_and_each_save_adds_one` |
| b | `backend/apps/library/test_notes.py::ConflictTests::test_a_stale_revision_is_a_409_carrying_the_servers_text_and_writes_nothing` |

#### 3.193 Case 193: STD-6.3-02 Note and highlight refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.3 | API | AM, DT | 2 | Automated | L-01 | **Pass** |

**3.193.1 Purpose**

A note and a highlight are their reader's alone, on published papers.

**3.193.2 Inputs**

| | Input |
| :---: | --- |
| a | Read, overwrite and delete a note as KTTO, RDCO, ITSO, IERC, an Adviser, the System Admin, the paper's author and another reader. |
| b | Read, write and delete a note on one's own draft and paper in review. |
| c | Highlight a paper, lose access to it, and list. |

**3.193.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | None sees a word of it, and it is unchanged after each. | Pass |
| b | 404 each time, the same as a missing record. No note is stored. | Pass |
| c | The paper's list answers 404. The account's list says only that one highlight is unavailable: no quote, region or manuscript. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.193.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/library/test_notes.py::OwnershipTests::test_nobody_else_can_read_change_or_delete_it` |
| b | `backend/apps/library/test_notes.py::VisibilityTests::test_an_unpublished_record_takes_no_note_even_its_owners` |
| c | `backend/apps/library/test_highlights.py::RevokedAccessTests::test_revoked_access_withholds_the_quote_and_the_anchor_everywhere` |

#### 3.194 Case 194: STD-6.3-03 Cap and staleness

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.3 | API | BVA, ST | 6 | Automated | L-01 | **Pass** |

**3.194.1 Purpose**

The note's length is exact, and a highlight never moves to new bytes.

**3.194.2 Inputs**

| | Input |
| :---: | --- |
| a | Save a note exactly at the cap, then one character over. |
| b | Highlight, then replace the manuscript. |

**3.194.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200, then 400, and the stored note is the first. | Pass |
| b | The highlight is stale. Its revision and hash are the old ones. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.194.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/library/test_notes.py::ReadAndWriteTests::test_the_body_may_be_exactly_the_cap_and_no_longer` |
| b | `backend/apps/library/test_highlights.py::ManuscriptIdentityTests::test_a_replaced_manuscript_makes_the_old_highlight_stale_and_never_moves_it` |

### FR-6.4 Calls & Conferences

**Screens of FR-6.4, from SRS 3.0**

![Screenshot 62](diagrams/srs-sdd-v3/screens/S-6.4-calls.png)
*Screenshot 62: Calls & Conferences: one search bar, Filters, and each call on its own card (local build)*

![Screenshot 63](diagrams/srs-sdd-v3/screens/S-6.4b-call-requests.png)
*Screenshot 63: Call requests (RDCO) (local build)*

#### 3.195 Case 195: STD-6.4-01 Post and confirm a call

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.4 | API | DT, EP, ST | 6 | Automated | L-01 | **Pass** |

**3.195.1 Purpose**

RDCO's calls are listed at once, an Adviser's waits, and RDCO decides and removes.

**3.195.2 Inputs**

| | Input |
| :---: | --- |
| a | Post a call as RDCO. |
| b | Post a call as an Adviser. |
| c | As RDCO, confirm it. |
| d | As RDCO, remove an Adviser's call with no reason, then with one. |

**3.195.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201, confirmed, and on the board. | Pass |
| b | 201, "Waiting for RDCO", and on nobody's board. | Pass |
| c | 200. It is on the board with the time of review, and the Adviser is told. | Pass |
| d | 400. Then 204, the call is gone, and the Adviser receives the reason. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.195.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/opportunities/test_call_review.py::StartingStatusTests::test_rdcos_call_is_confirmed_at_once` |
| b | `backend/apps/opportunities/test_call_review.py::StartingStatusTests::test_an_advisers_call_waits_off_the_board` |
| c | `backend/apps/opportunities/test_call_review.py::DecisionTests::test_rdco_confirms_a_request_onto_the_board_and_the_adviser_is_told` |
| d | `backend/apps/opportunities/test_call_review.py::RemovalTests::test_rdco_removes_an_advisers_call_with_a_reason_they_receive` |

#### 3.196 Case 196: STD-6.4-02 Call refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.4 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.196.1 Purpose**

Nobody else posts or decides.

**3.196.2 Inputs**

| | Input |
| :---: | --- |
| a | Confirm and reject as the Adviser. |
| b | Post as a student, and as ITSO, IERC and KTTO. |

**3.196.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403 twice. | Pass |
| b | 403 each time. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.196.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/opportunities/test_call_review.py::DecisionTests::test_only_rdco_decides` |
| b | `backend/apps/opportunities/tests.py::OpportunityPermissionTests::test_student_cannot_create` |
| b | `backend/apps/opportunities/tests.py::OpportunityPermissionTests::test_clearing_offices_cannot_create` |

#### 3.197 Case 197: STD-6.4-03 Deadline and state boundaries

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.4 | API, Integration, Unit | BVA | 6 | Automated | L-01 | **Pass** |

**3.197.1 Purpose**

Deadlines and states turn on the right day, in Manila.

**3.197.2 Inputs**

| | Input |
| :---: | --- |
| a | Post as an Adviser with a deadline of today, then yesterday. |
| b | Read each state on every boundary day of deadline, start and end, and at 1 a.m. Manila time on the 16th for a deadline of the 15th. |
| c | Run the lapse job the day after a deadline over waiting, rejected, later and confirmed calls. |

**3.197.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 201, then 400 on the deadline, with nothing stored. | Pass |
| b | Papers and event states are as the table gives for each day. On the 16th the call reads closed, minus one day left, and one with no event has left the list. | Pass |
| c | Only the waiting and rejected ones past their deadline are deleted, and each poster is told. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.197.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/opportunities/test_call_review.py::PastDeadlineTests::test_a_deadline_of_today_is_accepted` |
| a | `backend/apps/opportunities/test_call_review.py::PastDeadlineTests::test_an_adviser_cannot_post_a_call_whose_deadline_has_passed` |
| b | `backend/apps/opportunities/test_call_states.py::CallStateTests::test_each_boundary_day` |
| b | `backend/apps/opportunities/test_call_states.py::ManilaDateTests::test_a_deadline_of_the_15th_reads_closed_at_1am_on_the_16th_in_manila` |
| c | `backend/apps/opportunities/test_lapsed_requests.py::RemoveLapsedRequestsTests::test_waiting_and_rejected_requests_past_their_deadline_are_deleted` |

#### 3.198 Case 198: STD-6.4-04 The calendar file opens in a calendar program (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.4 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.198.1 Purpose**

A person's calendar program accepts the file, which the automated check of its text cannot judge.

**3.198.2 Inputs**

| | Input |
| :---: | --- |
| a | Add a call to a calendar program. |

**3.198.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | One all-day event on the right Manila date, with the call's title and details. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.198.4 Test Procedure**

1. Open Calls & Conferences and choose Add to calendar on a call.
2. Open the file in a calendar program.
3. Compare its date and text with the call.

**3.198.5 Screenshot**

![Screenshot 64](diagrams/std-v3/screens/M-6.4-04.png)
*Screenshot 64: Add to calendar on a call, beside the .ics file it saved: one all-day event on the call's Manila date, with its title and details. Local build of the pin, not the run L-13 records.*

#### 3.199 Case 199: STD-6.4-05 One search bar and one Filters panel

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.4 | Component | EP | 6 | Automated | L-02 | **Pass** |

**3.199.1 Purpose**

The Calls & Conferences board has one search bar with one Filters button, as Discover has (IR-1407).

**3.199.2 Inputs**

| | Input |
| :---: | --- |
| a | Open the board, turn filters on, and close the panel with Escape. |
| b | Filter so that nothing matches. |

**3.199.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Every filter is in one Filters panel, whose button says how many are on, and Escape closes it. | Pass |
| b | It offers to clear the filters. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.199.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/opportunities/CallsAndConferencesPage.test.tsx::keeps every filter in one Filters panel that says how many are on and closes with Escape (IR-1407)` |
| b | `frontend/src/features/opportunities/CallsAndConferencesPage.test.tsx::offers to clear the filters when nothing matches` |

### FR-6.5 Personal Discovery

**Screens of FR-6.5, from SRS 3.0**

*Same screen as Screenshot 20: Discover.*

#### 3.200 Case 200: STD-6.5-01 The recipe orders the feed

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.5 | API | DT | 6 | Automated | L-01 | **Pass** |

**3.200.1 Purpose**

The order and its reasons come from the reader's own signals.

**3.200.2 Inputs**

| | Input |
| :---: | --- |
| a | Choose two Areas, with papers in both and one in neither. |
| b | Save one paper in an Area. |

**3.200.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The Areas take turns, newest first, then the rest, each row saying why it is there. | Pass |
| b | The Area's new paper, then the saved one, then the rest, with the saved Area as the reason. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.200.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_discovery_feed.py::DiscoveryFeedTests::test_selected_areas_round_robin_by_stable_area_id_with_actual_reasons` |
| b | `backend/apps/records/test_discovery_feed.py::DiscoveryFeedTests::test_a_saved_record_makes_its_area_an_interest_with_its_own_reason` |

#### 3.201 Case 201: STD-6.5-02 Not interested, Undo and Reset

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.5 | API | ST | 6 | Automated | L-01 | **Pass** |

**3.201.1 Purpose**

A reader can refuse a paper, take it back, and start over.

**3.201.2 Inputs**

| | Input |
| :---: | --- |
| a | Mark a paper Not interested while paging, then undo it. |
| b | Choose an Area, dismiss a paper, and reset. |

**3.201.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | It leaves the next page and a new feed, and the cursor still works. Undo brings it back in a fresh feed. | Pass |
| b | Both are cleared, the old cursor answers 409, and the paper is back in a plain latest feed. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.201.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_discovery_feed.py::DiscoveryFeedTests::test_not_interested_removes_at_once_and_persists_without_staling_the_cursor` |
| a | `backend/apps/records/test_discovery_feed.py::DiscoveryFeedTests::test_undo_restores_the_item_under_a_fresh_snapshot` |
| b | `backend/apps/records/test_discovery_feed.py::DiscoveryFeedTests::test_reset_clears_areas_and_feedback_and_invalidates_the_feed` |

#### 3.202 Case 202: STD-6.5-03 Discovery refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-6.5 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.202.1 Purpose**

Signals stay with their account and never reveal a hidden record.

**3.202.2 Inputs**

| | Input |
| :---: | --- |
| a | Mark another person's draft Not interested. |
| b | Read the interests and feed of another account. |

**3.202.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 404. Once published, it is in the feed. | Pass |
| b | No interests, in the plain latest order. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.202.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_discovery_feed.py::DiscoveryFeedTests::test_not_interested_needs_a_record_the_reader_can_read` |
| b | `backend/apps/records/test_discovery_feed.py::DiscoveryFeedTests::test_interests_are_private_to_each_account` |

## Module 7: Audit and Administration

### FR-7.1 Audit Log

**Screens of FR-7.1, from SRS 3.0**

![Screenshot 65](diagrams/srs-sdd-v3/screens/S-7.1-audit-log.png)
*Screenshot 65: Audit Log (System Admin) (local build)*

#### 3.203 Case 203: STD-7.1-01 Events cannot be changed

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.1 | API, Integration | AM, EP | 2 | Automated | L-01 | **Pass** |

**3.203.1 Purpose**

An audit event cannot be changed or removed, by any route or by SQL.

**3.203.2 Inputs**

| | Input |
| :---: | --- |
| a | Run UPDATE and DELETE on the audit table in raw SQL. |
| b | Send POST, PUT, PATCH and DELETE to the log, and GET, PUT, PATCH and DELETE to one event's address. |

**3.203.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Both are refused by the database. | Pass |
| b | 405 four times, then 404 four times. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.203.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/audit/tests/test_immutability.py::AuditRowsAreInsertOnlyTests::test_raw_sql_update_is_refused` |
| a | `backend/apps/audit/tests/test_immutability.py::AuditRowsAreInsertOnlyTests::test_raw_sql_delete_is_refused` |
| b | `backend/apps/audit/tests/test_immutability.py::NoRouteMutatesTheAuditLogTests::test_every_write_method_is_not_allowed` |
| b | `backend/apps/audit/tests/test_immutability.py::NoRouteMutatesTheAuditLogTests::test_no_url_under_the_audit_prefix_addresses_a_single_event` |

#### 3.204 Case 204: STD-7.1-02 Who reads the log, and what an export holds

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.1 | API | AM, DT, EP | 2 | Automated | L-01 | **Pass** |

**3.204.1 Purpose**

The System Admin alone reads the log, and an export is the filtered list, safe to open.

**3.204.2 Inputs**

| | Input |
| :---: | --- |
| a | Read the log, its export and its event types as the System Admin, RDCO, a Django superuser, ITSO and a student. |
| b | Filter by record, person, type and one day, and export the same. |
| c | Export an event whose reason starts with a formula. |

**3.204.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200 for the System Admin, 403 for the rest, on all three. | Pass |
| b | 25 rows in both, all of that record. | Pass |
| c | The cell is escaped so that it is not a formula, and the original is kept in the metadata column. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.204.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_system_admin.py::AuditLogAndSettingsTests::test_only_the_system_admin_reads_the_audit_log_and_its_export` |
| b | `backend/apps/audit/tests/test_csv_export.py::AuditCsvTests::test_date_record_actor_and_type_filters_match_the_screen` |
| c | `backend/apps/audit/tests/test_csv_export.py::AuditCsvTests::test_csv_escaping_lists_and_formula_protection_preserve_metadata` |

#### 3.205 Case 205: STD-7.1-03 Events and their act's transaction

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.1 | API, Integration | EP, ST | 5 | Automated | L-01 | **Pass** |

**3.205.1 Purpose**

An act that did not happen leaves no event.

**3.205.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish inside a transaction that then rolls back. |
| b | Send without a reason, and decide as an office. |

**3.205.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The events are what they were before. | Pass |
| b | Both refused, and no event is written. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.205.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/audit/tests/test_workflow_events.py::TransactionTests::test_a_rolled_back_decision_leaves_no_event` |
| b | `backend/apps/audit/tests/test_workflow_events.py::TransactionTests::test_a_refused_act_writes_nothing` |

#### 3.206 Case 206: STD-7.1-04 An act whose event cannot be written stands, and the failure is logged

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.1 | Integration | FI | 5 | Automated | L-01 | **Pass** |

**3.206.1 Purpose**

SRS v3 says an act whose audit event cannot be written stands: the audit write is rolled back alone and logged (IR-1359).

**3.206.2 Inputs**

| | Input |
| :---: | --- |
| a | Send a Thesis to RDCO while writing audit events fails. |

**3.206.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The act succeeds (200), no event is written, and the failure is logged with the event type and record. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.206.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/audit/tests/test_workflow_events.py::AuditFailureTests::test_a_workflow_transition_succeeds_when_its_events_cannot_be_written` |

#### 3.207 Case 207: STD-7.1-05 Filter and export (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.1 | Journey | DT | 6 | Automated | L-07 | **Pass** |

**3.207.1 Purpose**

The log is filtered and exported on a production-settings stack. This journey drives the API; it opens no page.

**3.207.2 Inputs**

| | Input |
| :---: | --- |
| a | As the System Admin, filter to one record's resubmissions and export the record; try both as a student, the Adviser, KTTO and RDCO. |

**3.207.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Every listed row is a resubmission. The export has as many rows as the list. 403 for the others. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.207.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/05-discussion-history.spec.ts::the System Admin filters the audit log and the CSV export carries every matching row` |

### FR-7.2 System Admin and RDCO Consoles

**Screens of FR-7.2, from SRS 3.0**

![Screenshot 66](diagrams/srs-sdd-v3/screens/S-7.2a-retention.png)
*Screenshot 66: Retention (System Admin) (local build)*

![Screenshot 67](diagrams/srs-sdd-v3/screens/S-7.2b-deletion-requests.png)
*Screenshot 67: Account deletion requests (System Admin) (local build)*

*Same screen as Screenshot 7: Users page (RDCO).*

#### 3.208 Case 208: STD-7.2-01 Retention periods and notices

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.2 | API | BVA, ST | 6 | Automated | L-01 | **Pass** |

**3.208.1 Purpose**

The System Admin sets retention, and RDCO publishes notices.

**3.208.2 Inputs**

| | Input |
| :---: | --- |
| a | As the System Admin, set a period to 365. |
| b | Set it to a word, 0, -1, 1.5 and "one year". |
| c | As RDCO, publish a notice. |

**3.208.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200, stored, and audited with the old and new values. | Pass |
| b | 400 each time. The stored value is unchanged and nothing is audited. | Pass |
| c | 201. It is the next version and current at once, with its line breaks kept and RDCO named as publisher. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.208.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/audit/tests/test_retention.py::SettingsApiTests::test_the_system_admin_sets_a_period_and_the_change_is_audited` |
| b | `backend/apps/audit/tests/test_retention.py::SettingsApiTests::test_a_period_that_is_not_whole_days_is_refused_and_changes_nothing` |
| c | `backend/apps/accounts/test_notice_publish.py::PublishTests::test_rdco_publishes_the_next_version_which_is_current_at_once` |

#### 3.209 Case 209: STD-7.2-02 Console refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.2 | API, Configuration, Integration | AM | 2 | Automated | L-01, L-06 | **Pass** |

**3.209.1 Purpose**

Each console keeps to its role.

**3.209.2 Inputs**

| | Input |
| :---: | --- |
| a | As RDCO, set a period. |
| b | Read the System Admin's workflow standing. |
| c | Read and change a system setting as RDCO and the System Admin; read one as a Django superuser. |
| d | Resolve Django's admin under `/admin/`, and ask nginx for `/django-admin/`. |

**3.209.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403, unchanged. | Pass |
| b | Not among the staff or reviewer roles, and in no office. | Pass |
| c | RDCO is refused both ways with 403, the superuser is refused the read with 403, and the System Admin gets 200 with the change stored. | Pass |
| d | Nothing of Django's answers under `/admin/`. nginx refuses `/django-admin/` unless the address is allowlisted. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.209.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/audit/tests/test_retention.py::SettingsApiTests::test_rdco_cannot_set_a_period` |
| b | `backend/apps/accounts/test_system_admin.py::TheRoleTests::test_it_carries_no_workflow_access` |
| c | `backend/apps/accounts/test_system_admin.py::AuditLogAndSettingsTests::test_only_the_system_admin_reads_and_changes_a_setting` |
| d | `backend/apps/tests/test_django_admin_address.py::DjangoAdminAddressTests::test_nothing_of_djangos_answers_under_admin` |
| d | CI job "Docker Compose", step "nginx closes /django-admin/ unless allowlisted" |

#### 3.210 Case 210: STD-7.2-03 Only RDCO publishes a data notice

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.2 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.210.1 Purpose**

SRS v3 says only RDCO publishes data notices (ADR-063, amending ADR-051).

**3.210.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish a notice as a student, an Adviser, KTTO, ITSO, IERC, the System Admin, an account with no role, and no one signed in. |

**3.210.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403 for each role, 401 signed out, and the current version is unchanged. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.210.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_notice_publish.py::PublishTests::test_no_other_role_can_publish` |

#### 3.211 Case 211: STD-7.2-04 Grant a coordinator (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.2 | Journey | AM | 2 | Automated | L-07 | **Pass** |

**3.211.1 Purpose**

The coordinator grant is what permits assigning. This journey drives the API; it opens no page.

**3.211.2 Inputs**

| | Input |
| :---: | --- |
| a | Grant the flag as RDCO, then as the System Admin, then remove it, trying to open Assign after each. |

**3.211.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | RDCO is refused (403). Assigning answers 403 before the grant, 200 after it, and 403 once removed. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.211.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/04-coordination.spec.ts::the System Admin grants and removes a coordinator, and the grant is what permits assigning` |

### FR-7.3 Settings and Help

**Screens of FR-7.3, from SRS 3.0**

![Screenshot 68](diagrams/srs-sdd-v3/screens/S-7.3-settings-help.png)
*Screenshot 68: Settings: Help, with the guided tours and "Don't show tours again" (local build)*

![Screenshot 69](diagrams/srs-sdd-v3/screens/S-7.3b-reviewer-tour.png)
*Screenshot 69: The guided tour on My Reviews, step 1 of 3, with "Don't show tours again" (Adviser) (local build)*

#### 3.212 Case 212: STD-7.3-01 Settings and Help

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.3 | Component | EP, ST | 6 | Automated | L-02 | **Pass** |

**3.212.1 Purpose**

Settings holds its sections, and Help opens inside it.

**3.212.2 Inputs**

| | Input |
| :---: | --- |
| a | Open Settings. |
| b | Choose Help. |
| c | Open `/settings?tab=help#discover`. |
| d | Open `/help#ask-iris`. |

**3.212.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Profile, Account & security, Data privacy & consent, Role & access, Help, opening on Profile. | Pass |
| b | Still in Settings, on its Help tab. | Pass |
| c | Help is the current section and "Finding research" is scrolled to. | Pass |
| d | Lands on `/settings?tab=help#ask-iris`. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.212.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/settings/SettingsPage.test.tsx::has Profile first, then the account sections, opening on Profile` |
| b | `frontend/src/features/settings/SettingsPage.test.tsx::opens Help as one of its sections, without leaving Settings (IR-1245)` |
| c | `frontend/src/features/settings/SettingsPage.test.tsx::opens straight on Help from its address, and on the section it names` |
| d | `frontend/src/router/redirects.test.tsx::keeps the section it named` |

#### 3.213 Case 213: STD-7.3-02 Settings refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.3 | API | AM, DT | 2 | Automated | L-01 | **Pass** |

**3.213.1 Purpose**

A person cannot change what is not theirs to change.

**3.213.2 Inputs**

| | Input |
| :---: | --- |
| a | Change the AI answer from No to Yes without choosing what happens to earlier papers. |
| b | Change one's own email. |
| c | Set oneself verified, staff, RDCO and consented. |

**3.213.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 asking for that choice. Nothing is written or audited. | Pass |
| b | The email is unchanged. | Pass |
| c | None of it is changed. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.213.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_ai_answer.py::TestChangingTheAnswer::test_no_to_yes_without_a_papers_choice_is_refused_and_writes_nothing` |
| b | `backend/apps/accounts/tests.py::SelfProfileUpdateTests::test_user_cannot_change_their_own_email` |
| c | `backend/apps/accounts/tests.py::SelfProfileUpdateTests::test_verification_and_role_cannot_be_self_granted` |

#### 3.214 Case 214: STD-7.3-03 Guided tours of a student's pages

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.3 | Component | EP, ST | 6 | Automated | L-01, L-02 | **Pass** |

**3.214.1 Purpose**

A new person is walked through each of their pages once, remembered on the account; a student's page tours are a Student's alone, earlier accounts count as toured, and tours can be switched off (IR-1342, IR-1349, IR-1392).

**3.214.2 Inputs**

| | Input |
| :---: | --- |
| a | As a new student, open a page for the first time, finish its tour and open the page again; open Publish twice. |
| b | Ask for a student page's tour as an Adviser, an office role, RDCO and an account waiting for a role; read accounts that existed before the tours, and seeded accounts. |
| c | Tick Don't show tours again, then open a page not yet toured; start a tour from Help; untick it. |

**3.214.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The tour starts once the page is ready, Done marks it seen once on the account, and it does not start again. Publish's tour runs inside the dialog the first time only. | Pass |
| b | No student tour for any of them. Earlier and seeded accounts count as toured. | Pass |
| c | The setting is saved to the account. No tour starts by itself while it is set, Help's links still start one, and unticking turns tours back on, keeping the tours already seen. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.214.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_tours.py::MarkSeenTests::test_a_new_account_has_seen_no_tour` |
| a | `backend/apps/accounts/test_tours.py::MarkSeenTests::test_marks_a_known_key` |
| a | `backend/apps/accounts/test_tours.py::MarkSeenTests::test_marking_again_changes_nothing` |
| a | `frontend/src/features/onboarding/usePageTour.test.tsx::starts the tour once the page is ready, and Done marks it seen once` |
| a | `frontend/src/features/onboarding/usePageTour.test.tsx::does not start again once seen` |
| a | `frontend/src/features/publish/PublishTour.test.tsx::runs the tour inside the dialog, from the form's first step` |
| a | `frontend/src/features/publish/PublishTour.test.tsx::a second opening shows no tour` |
| b | `frontend/src/features/onboarding/usePageTour.test.tsx::%s sees no tour, even when asked for one` |
| b | `backend/apps/accounts/test_tours.py::test_the_migration_marks_existing_accounts_only` |
| b | `backend/apps/records/test_seed_demo.py::SeedDemoRecordTests::test_no_seeded_account_starts_a_student_tour` |
| c | `backend/apps/accounts/test_tours_off.py::ToursOffTests::test_sets_and_unsets_it` |
| c | `backend/apps/accounts/test_tours_off.py::ToursOffTests::test_unsetting_it_keeps_the_tours_seen` |
| c | `frontend/src/features/onboarding/usePageTour.test.tsx::while set, no tour starts by itself on a page not yet toured (AC 3)` |
| c | `frontend/src/features/onboarding/usePageTour.test.tsx::while set, Help's link still starts a tour, ticked, and unticking it turns tours back on` |
| c | `frontend/src/features/onboarding/GuidedToursHelp.test.tsx::ticking it saves it to the account and says so` |
| c | `frontend/src/features/onboarding/GuidedToursHelp.test.tsx::unticking it turns tours back on` |

#### 3.215 Case 215: STD-7.3-04 Tour refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.3 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.215.1 Purpose**

Tour flags belong to the person who holds them.

**3.215.2 Inputs**

| | Input |
| :---: | --- |
| a | Mark an unknown tour, mark one signed out, mark one for another person, write the flags through PATCH, and set the switch to something not true or false. |

**3.215.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | An unknown tour and a non-boolean: 400. Signed out: 401. Only the caller's own flags change, and PATCH writes neither. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.215.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_tours.py::MarkSeenTests::test_an_unknown_key_is_refused` |
| a | `backend/apps/accounts/test_tours.py::MarkSeenTests::test_signed_out_is_refused` |
| a | `backend/apps/accounts/test_tours.py::MarkSeenTests::test_marks_the_caller_only` |
| a | `backend/apps/accounts/test_tours.py::MarkSeenTests::test_patch_cannot_write_it` |
| a | `backend/apps/accounts/test_tours_off.py::ToursOffTests::test_anything_but_a_boolean_is_refused` |
| a | `backend/apps/accounts/test_tours_off.py::ToursOffTests::test_sets_the_caller_only` |
| a | `backend/apps/accounts/test_tours_off.py::ToursOffTests::test_patch_cannot_write_it` |

#### 3.216 Case 216: STD-7.3-05 Every role's tours

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.3 | Component | AM, ST | 6 | Automated | L-01, L-02 | **Pass** |

**3.216.1 Purpose**

Every role has its own guided tours, offered by the same rules as the pages they explain (IR-1392 to IR-1394, IR-1396).

**3.216.2 Inputs**

| | Input |
| :---: | --- |
| a | As a new Adviser, open a page of theirs; ask for the Adviser's tour as a Student, RDCO and the System Admin; open Help as each. |
| b | Open My Reviews as an Adviser, an office member and an RDCO coordinator; open the Office Console as a coordinator and as a plain member. |
| c | Open a paper to review as a reviewer who has not seen the Review workspace tour, then as one who has, in a new browser, and as someone with no review work; take it as an Adviser and as RDCO. |
| d | Take RDCO's Setup tour and the System Admin's Users, Retention and Audit Log tours; open Users as RDCO. |

**3.216.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The Adviser's tour starts on the first visit and is marked seen for that role. Nobody else's starts. Help lists each role its own tours and none of another's, and none to a role with no tour. Every tour key the server knows has a tour. | Pass |
| b | Each sees only the steps for what is on their screen. The Office Console tour is a coordinator's only, and My Reviews' is never a Student's or the System Admin's. | Pass |
| c | It is offered once per account, not per browser, and never without review work. An Adviser is walked to Accept & send, and RDCO to Request review and Accept & publish. | Pass |
| d | Each walks through its page's sections. The Users tour is not RDCO's, though RDCO opens the same page. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.216.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_tours.py::test_another_roles_tour_is_marked_for_that_role` |
| a | `frontend/src/features/onboarding/tourRoles.test.tsx::starts on an Adviser's first visit and is marked seen` |
| a | `frontend/src/features/onboarding/tourRoles.test.tsx::never starts for %s, even when asked` |
| a | `frontend/src/features/onboarding/tourRoles.test.tsx::lists an Adviser its own tours, none of a Student's` |
| a | `frontend/src/features/onboarding/tourRoles.test.tsx::lists a Student no Adviser tour` |
| a | `frontend/src/features/onboarding/tourRoles.test.tsx::is not shown to a role with no tour` |
| a | `frontend/src/features/onboarding/tourPages.test.ts::names each built tour once, under a key the server knows` |
| a | `frontend/src/features/onboarding/tourPages.test.ts::every key the server knows has its tour (IR-1394)` |
| b | `frontend/src/features/review/reviewerTours.test.tsx::walks an Adviser through their reviews, with nothing of an office's, and marks it seen` |
| b | `frontend/src/features/review/reviewerTours.test.tsx::tells an office member how a paper offered to the office is taken on` |
| b | `frontend/src/features/review/reviewerTours.test.tsx::walks a coordinator through the workload, the open reviews and what they can do` |
| b | `frontend/src/features/review/reviewerTours.test.tsx::is not a plain member's` |
| b | `frontend/src/features/onboarding/tourPages.test.ts::My Reviews is never a Student's or the System Admin's` |
| c | `frontend/src/features/records/paper-view/ReviewTour.test.tsx::offers it to a reviewer who has not seen it, without starting it` |
| c | `frontend/src/features/records/paper-view/ReviewTour.test.tsx::is not offered once the account has seen it, though this browser never kept anything` |
| c | `frontend/src/features/records/paper-view/ReviewTour.test.tsx::is never offered to someone without review work` |
| c | `frontend/src/features/records/paper-view/ReviewTour.test.tsx::walks an Adviser to Accept & send, and nothing of an office's or RDCO's` |
| c | `frontend/src/features/records/paper-view/ReviewTour.test.tsx::walks RDCO to Request review after Details, and to Accept & publish at the end` |
| d | `frontend/src/features/setup/SetupTour.test.tsx::walks RDCO through the sections, the record types and their requirements, and marks it seen` |
| d | `frontend/src/features/admin/adminTours.test.tsx::walks the System Admin through finding someone, the list and each row's actions` |
| d | `frontend/src/features/admin/adminTours.test.tsx::is not RDCO's, which opens the same page` |
| d | `frontend/src/features/admin/adminTours.test.tsx::says a blank period erases nothing, then what each kind of data shows` |
| d | `frontend/src/features/admin/adminTours.test.tsx::walks the System Admin through the filters and the events` |

#### 3.217 Case 217: STD-7.3-06 Back to Help's list

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.3 | Component | ST | 6 | Automated | L-02 | **Pass** |

**3.217.1 Purpose**

A tour started from Help returns to Help's list (IR-1384).

**3.217.2 Inputs**

| | Input |
| :---: | --- |
| a | Start a tour from Help and end it with Done, then Skip tour; let a tour start by itself and end it. |

**3.217.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | From Help, each ending goes back to Guided tours, naming the tour just taken, with focus on its link. A tour that started by itself leaves the person on the page. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.217.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/features/onboarding/usePageTour.test.tsx::Done goes back to Guided tours, naming the tour just taken (AC 1)` |
| a | `frontend/src/features/onboarding/usePageTour.test.tsx::Skip tour goes back too (AC 1)` |
| a | `frontend/src/features/onboarding/usePageTour.test.tsx::a tour that started by itself leaves the person on the page (AC 2)` |
| a | `frontend/src/features/onboarding/GuidedToursHelp.test.tsx::focuses the link of the tour just taken, so the next is one Tab away` |

#### 3.218 Case 218: STD-7.3-07 Every role's tours (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.3 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.218.1 Purpose**

A person sees every role's tours on screen, as SRS v3 describes them.

**3.218.2 Inputs**

| | Input |
| :---: | --- |
| a | Sign in as each role with a fresh account, open each page that has a tour, and Help's Guided tours. |

**3.218.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each role's tours start once on first visit, Help lists only that role's tours, and Don't show tours again stops them. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.218.4 Test Procedure**

1. On the local stack of the pin, sign in as a new Student, Adviser, office member, office coordinator, RDCO and System Admin in turn.
2. As each, open every page Help lists for that role; let its tour run and finish it.
3. Open each page again; confirm its tour does not start again.
4. Open Help's Guided tours; confirm it lists that role's tours only, and start one from there.

**3.218.5 Screenshot**

![Screenshot 70](diagrams/std-v3/screens/M-7.3-07.png)
*Screenshot 70: Help's Guided tours for an ITSO coordinator: only the tours of that role. Local build of the pin, not the run L-13 records.*

#### 3.219 Case 219: STD-7.3-08 Profile photos in the sidebar and on comments

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.3 | API, Component | EP, FI | 6 | Automated | L-01, L-02 | **Pass** |

**3.219.1 Purpose**

A saved profile photo shows in the sidebar's account block and beside the person's comments on published papers, with their initials where there is none (IR-1408).

**3.219.2 Inputs**

| | Input |
| :---: | --- |
| a | Open the sidebar, open and collapsed, with a saved photo, with none, and when the photo cannot be loaded. |
| b | Read a published paper's comments by someone with a photo; deactivate that account. |
| c | Open the comments as a reader and as a writer with photos. |

**3.219.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The photo, read through the authenticated reader; the initials with no photo and after a failed load. | Pass |
| b | Each comment carries the writer's versioned photo address; an inactive writer's carries none. | Pass |
| c | Commenters' and the writer's photos are shown through authenticated reads. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.219.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/components/layout/Sidebar.test.tsx::shows the saved profile photo in the %s sidebar and initials when there is no photo` |
| a | `frontend/src/components/layout/Sidebar.test.tsx::falls back to the user's initials if the saved photo cannot be loaded` |
| b | `backend/apps/records/test_public_comments.py::WritingAndReplyingTests::test_a_visible_comment_carries_the_writers_versioned_photo_url` |
| c | `frontend/src/features/records/paper-view/CommentsSection.test.tsx::shows saved photos for visible commenters and the signed-in writer through authenticated reads` |

### FR-7.4 Appearance: Dark Mode

**Screens of FR-7.4, from SRS 3.0**

![Screenshot 71](diagrams/srs-sdd-v3/screens/S-7.4a-appearance-menu.png)
*Screenshot 71: The account menu's Appearance choice (local build)*

![Screenshot 72](diagrams/srs-sdd-v3/screens/S-7.4b-discover-dark.png)
*Screenshot 72: Discover in the Dark theme (local build)*

#### 3.220 Case 220: STD-7.4-01 Choose and keep the appearance

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.4 | Component, Unit | EP, ST | 6 | Automated | L-02 | **Pass** |

**3.220.1 Purpose**

Each signed-in person chooses Light, Dark or System from the account menu, kept in that browser, and Light is the default (IR-1371 to IR-1378).

**3.220.2 Inputs**

| | Input |
| :---: | --- |
| a | Open IRIS with nothing saved, with each saved value (none, invalid, light, dark) on a dark system, with System chosen while the system changes, and with storage unavailable. |
| b | In the account menu, read the appearance and change it by keyboard. |

**3.220.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Light with nothing saved; each saved choice restored; System follows the system until an explicit choice; choices still apply without storage. | Pass |
| b | Three preview tiles, Light, Dark and System in that order, each a radio button (IR-1404). The saved choice is selected even when the page resolves Dark, and it changes by keyboard without leaving the page. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.220.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/store/theme.test.ts::restores %s on a dark OS` |
| a | `frontend/src/store/theme.test.ts::restores System, follows OS changes and stops listening after an explicit choice` |
| a | `frontend/src/store/theme.test.ts::defaults to Light and still applies choices when storage is unavailable` |
| b | `frontend/src/components/layout/Sidebar.test.tsx::shows the saved appearance and changes it by keyboard without leaving the page` |

#### 3.221 Case 221: STD-7.4-02 Both themes are readable

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.4 | Component, Unit | BVA, EP | 6 | Automated | L-02 | **Pass** |

**3.221.1 Purpose**

Both themes are readable, and a paper's pages keep their own colours.

**3.221.2 Inputs**

| | Input |
| :---: | --- |
| a | Read both palettes' colour pairs, and every role's variable. |
| b | Read the routed screens, the PDF reader and a disabled button in each theme. |

**3.221.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Every pair meets its contrast target, and each role maps to one shared CSS variable. | Pass |
| b | Screens use the theme's roles; the rendered paper stays white; disabled controls use the disabled roles in every theme. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.221.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `frontend/src/components/ui/surfaceRoles.test.ts::%s palette meets applicable contrast targets` |
| a | `frontend/src/components/ui/surfaceRoles.test.ts::pins light values and maps every role to a shared CSS variable` |
| b | `frontend/src/test/workspaceThemeAdoption.test.ts::uses semantic roles across routed workspaces while preserving document colors` |
| b | `frontend/src/features/records/paper-view/PaperPdfReader.test.tsx::themes the reader toolbar while keeping the rendered paper white` |
| b | `frontend/src/components/ui/Button.test.tsx::uses the disabled semantic roles in every theme` |

#### 3.222 Case 222: STD-7.4-03 Dark mode by eye (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.4 | Manual | EX | 6 | Manual | L-13 | **Pass** |

**3.222.1 Purpose**

A person reads every screen in Dark by eye. FR-7.4 stays PARTIAL until this is recorded; jsdom cannot check rendered contrast.

**3.222.2 Inputs**

| | Input |
| :---: | --- |
| a | Choose Dark, then System on a dark system, and open every screen of each role. |

**3.222.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Every screen is readable in Dark, statuses keep their meaning, and papers' pages stay white. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.222.4 Test Procedure**

1. On the local stack of the pin, in Chromium, sign in as each role and choose Dark in the account menu.
2. Open every page that role can reach, including a paper's reader, its review screen and Ask IRIS.
3. Note any text or control that is hard to read, any status that loses its colour meaning, and any page whose paper is not white.
4. Choose System with the operating system dark, then light; confirm IRIS follows it.

**3.222.5 Screenshot**

![Screenshot 73](diagrams/std-v3/screens/M-7.4-03.png)
*Screenshot 73: RDCO's review screen in Dark; the paper's page stays white. Local build of the pin, not the run L-13 records.*

### FR-7.5 Research Performance

**Screens of FR-7.5, from SRS 3.0**

![Screenshot 74](diagrams/srs-sdd-v3/screens/S-7.5-research-performance.png)
*Screenshot 74: Research performance, by college and department (System Admin) (local build)*

#### 3.223 Case 223: STD-7.5-01 Count research performance

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.5 | API, Component | BVA, DT, EP | 6 | Automated | L-01, L-02 | **Pass** |

**3.223.1 Purpose**

The System Admin reads counts of research per college and department by completion year (IR-1388).

**3.223.2 Inputs**

| | Input |
| :---: | --- |
| a | Count papers with two owners in two departments of one college, with a faculty owner and with an owner with no department. |
| b | Read each measure and the ranking; include drafts and deleted papers; narrow to one year. |
| c | Read a median with four measured papers, then five. |
| d | Open the page with counts, narrow to a year, and open it with nothing to count. |

**3.223.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each paper counts once per department and once per college; a faculty owner counts through their Adviser profile; no department counts under "No department on file". | Pass |
| b | The measures and ranking are as computed; drafts and deleted papers never count; the year keeps papers completed that year. | Pass |
| c | Shown only with five; with fewer the page says so. | Pass |
| d | Colleges in ranked order with their departments beneath, how papers are counted before the table, the year narrowed, a message when there is nothing, and no blocking accessibility violation. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.223.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_a_paper_counts_once_per_department_and_once_per_college` |
| a | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_a_faculty_owner_counts_through_their_adviser_profile` |
| a | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_an_owner_with_no_department_counts_under_no_department_on_file` |
| b | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_each_measure_and_the_ranking` |
| b | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_drafts_and_deleted_papers_never_count` |
| b | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_a_year_narrows_to_papers_completed_that_year` |
| c | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_a_median_shows_only_with_five_measured_papers` |
| c | `frontend/src/features/admin/ResearchPerformancePage.test.tsx::says when a median has too few papers behind it` |
| d | `frontend/src/features/admin/ResearchPerformancePage.test.tsx::lists colleges in ranked order with their departments beneath` |
| d | `frontend/src/features/admin/ResearchPerformancePage.test.tsx::narrows to a year` |
| d | `frontend/src/features/admin/ResearchPerformancePage.test.tsx::says so when there is nothing to count` |
| d | `frontend/src/features/admin/ResearchPerformancePage.test.tsx::explains how papers are counted before the table` |
| d | `frontend/src/features/admin/ResearchPerformancePage.test.tsx::has no blocking accessibility violations` |

#### 3.224 Case 224: STD-7.5-02 Research performance names no one and is the System Admin's

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| FR-7.5 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.224.1 Purpose**

Research performance names no one, and is the System Admin's alone.

**3.224.2 Inputs**

| | Input |
| :---: | --- |
| a | Read it as RDCO, a Student and a faculty Adviser, and signed out. |
| b | Read the whole answer. |

**3.224.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 403 for each account, 401 signed out. | Pass |
| b | It names no paper and no person. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.224.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_only_the_system_admin_may_read_it` |
| b | `backend/apps/records/test_research_performance.py::ResearchPerformanceTests::test_it_names_no_paper_and_no_person` |

## Non-functional requirements

### NFR-P5 Maximum Upload Size

#### 3.225 Case 225: STD-NFR-P5-01 The upload limit

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-P5 | API, Configuration | BVA | 6 | Automated | L-01 | **Pass** |

**3.225.1 Purpose**

A PDF over 50 MB is refused by Django, and nginx leaves room for one at the limit and bounds the rest.

**3.225.2 Inputs**

| | Input |
| :---: | --- |
| a | Upload a PDF over the limit (the test lowers the limit to 10 bytes). |
| b | Read nginx's request limits. |

**3.225.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 400 on the manuscript, naming the limit. | Pass |
| b | One server-wide limit, above 50 MB and at most twice it, and a smaller one for the AI reader only. SRS v3 states 55 MB, which the file holds. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.225.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/records/tests.py::ManuscriptValidationTests::test_a_file_over_the_limit_is_refused_naming_the_limit` |
| b | `backend/apps/documents/tests/test_upload_size_limit.py::NginxBodyLimitTests::test_nginx_accepts_a_pdf_at_the_django_limit_and_bounds_the_rest` |

#### 3.226 Case 226: STD-NFR-P5-02 A real 51 MB PDF (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-P5 | Manual | BVA | 6 | Manual | L-13 | **Pass** |

**3.226.1 Purpose**

The validation SRS v3 names: a real 51 MB file. No automated test sends one.

**3.226.2 Inputs**

| | Input |
| :---: | --- |
| a | Upload a 51 MB and a 49 MB PDF through the page. |

**3.226.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The first is refused naming 50 MB. The second is accepted. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.226.4 Test Procedure**

1. Make a valid 51 MB PDF and a valid 49 MB one.
2. Upload each on Publish, through nginx.
3. Upload a 60 MB file and read the answer.

**3.226.5 Screenshot**

![Screenshot 75](diagrams/std-v3/screens/M-NFR-P5-02.png)
*Screenshot 75: Publish refusing a 51 MB PDF, naming the 50 MB limit (in the browser, before any upload; not through nginx). Local build of the pin, not the run L-13 records.*

### NFR-S2 Session Expiry

#### 3.227 Case 227: STD-NFR-S2-01 Inactivity boundary

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S2 | API | BVA | 2 | Automated | L-01 | **Pass** |

**3.227.1 Purpose**

A session ends between 29 and 31 minutes of inactivity. The 30-minute instant itself is not asserted as the moment a session ends.

**3.227.2 Inputs**

| | Input |
| :---: | --- |
| a | Read the account 31 minutes after signing in, with no activity between. |
| b | Read it after 29 minutes. |

**3.227.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 401 `session_idle`. | Pass |
| b | 200. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.227.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_sessions.py::InactivityExpiryTests::test_a_session_idle_for_31_minutes_is_refused` |
| b | `backend/apps/accounts/test_sessions.py::InactivityExpiryTests::test_a_session_idle_for_29_minutes_is_not` |

#### 3.228 Case 228: STD-NFR-S2-02 What counts as activity

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S2 | API | EP | 2 | Automated | L-01 | **Pass** |

**3.228.1 Purpose**

Only a person's activity counts.

**3.228.2 Inputs**

| | Input |
| :---: | --- |
| a | Act every 20 minutes for 8 hours. |
| b | Poll every 5 minutes from an untouched tab, to 31 minutes. |

**3.228.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 200 every time. | Pass |
| b | 200 to 30 minutes, then 401. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.228.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_sessions.py::InactivityExpiryTests::test_eight_active_hours_are_not_expired_by_elapsed_time` |
| b | `backend/apps/accounts/test_sessions.py::BackgroundRequestsDoNotCountTests::test_polling_from_an_untouched_tab_does_not_extend_the_session` |

#### 3.229 Case 229: STD-NFR-S2-03 Inactivity in a browser (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S2 | Manual | EX | 2 | Manual | L-13 | **Pass** |

**3.229.1 Purpose**

A browser returns to sign-in after inactivity. The journey that checks it is opt-in and was skipped in the recorded run.

**3.229.2 Inputs**

| | Input |
| :---: | --- |
| a | Leave a signed-in page untouched past the limit, then reload. |

**3.229.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The sign-in screen. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.229.4 Test Procedure**

1. Start the stack with a 2-minute inactivity limit.
2. Sign in and leave the page for 3 minutes.
3. Reload it.

**3.229.5 Screenshot**

![Screenshot 76](diagrams/std-v3/screens/M-NFR-S2-03.png)
*Screenshot 76: A page left untouched for three minutes under a two-minute limit, reloaded: the sign-in screen. Local build of the pin, not the run L-13 records.*

### NFR-S3 Encrypted Transmission

#### 3.230 Case 230: STD-NFR-S3-01 HTTPS only

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S3 | Configuration | EP | 2 | Automated | L-01, L-06 | **Pass** |

**3.230.1 Purpose**

Production redirects to HTTPS, and Caddy alone faces the network, with TLS 1.2 and 1.3. CI uses a local certificate; a real one is in 2.2.

**3.230.2 Inputs**

| | Input |
| :---: | --- |
| a | Ask production settings for a page over plain HTTP. |
| b | Read the Caddyfile's protocols, and connect to Caddy with each TLS version. |
| c | Read the production services that publish a port. |

**3.230.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 301 to HTTPS. | Pass |
| b | TLS 1.2 and 1.3 only. The CI step also checks the redirect and HSTS. | Pass |
| c | Caddy only. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.230.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/tests/test_transport_security.py::test_a_plain_request_is_redirected_to_https` |
| b | `backend/apps/tests/test_tls_topology.py::test_caddyfile_allows_only_tls_12_and_13` |
| b | CI job "Docker Compose", step "Caddy serves HTTPS only, with strong TLS and HSTS" |
| c | `backend/apps/tests/test_tls_topology.py::test_only_caddy_publishes_a_port` |

### NFR-S4 Server-Side Authorization

#### 3.231 Case 231: STD-NFR-S4-01 Every route against every role

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S4 | API | AM | 2 | Automated | L-01 | **Pass** |

**3.231.1 Purpose**

Every route has a declared answer for every role, and gives it.

**3.231.2 Inputs**

| | Input |
| :---: | --- |
| a | List every route and compare with the access table. |
| b | Call every declared records, accounts, documents and review route as every role in the table. |

**3.231.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | None is undeclared. | Pass |
| b | Every cell answers as declared. A 404 that differs from a missing id's, and a 403 that confirms a hidden object, both fail. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.231.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/tests/test_access_matrix.py::RouteDeclarationTests::test_every_route_is_declared` |
| b | `backend/apps/tests/test_access_matrix.py::AccessMatrixTests::test_records_routes` |
| b | `backend/apps/tests/test_access_matrix.py::AccessMatrixTests::test_accounts_routes` |
| b | `backend/apps/tests/test_access_matrix.py::AccessMatrixTests::test_documents_routes` |
| b | `backend/apps/tests/test_access_matrix.py::AccessMatrixTests::test_review_routes` |

#### 3.232 Case 232: STD-NFR-S4-02 Ownership and visibility refusals

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S4 | API, Integration | AM | 2 | Automated | L-01 | **Pass** |

**3.232.1 Purpose**

Ownership and visibility hold at the endpoint, whatever the role.

**3.232.2 Inputs**

| | Input |
| :---: | --- |
| a | Submit another student's draft, then as its owner. |
| b | Send a record to RDCO as another Adviser, ITSO, IERC, RDCO and the owner, then as its Adviser. |
| c | Retrieve a draft's words as a stranger. |
| d | Call every document endpoint of a record as someone with no claim on it. |

**3.232.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 404. The owner is not refused. | Pass |
| b | Refused five times, with the Adviser still the only active party. Its Adviser is not refused. | Pass |
| c | No passage. | Pass |
| d | Every one is refused. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.232.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/tests/test_authorization_matrix.py::OwnershipMatrixTests::test_a_student_cannot_submit_another_students_draft` |
| b | `backend/apps/tests/test_authorization_matrix.py::OwnershipMatrixTests::test_only_the_named_adviser_may_accept_and_route` |
| c | `backend/apps/ai/retrieval/tests/test_visibility.py::VisibilityTests::test_a_stranger_never_receives_another_users_draft` |
| d | `backend/apps/documents/tests/test_record_document_authorization.py::RecordDocumentAuthorizationTests::test_stranger_is_refused_by_every_document_endpoint` |

#### 3.233 Case 233: STD-NFR-S4-03 Guessed ids, cross-office acts and revoked access (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S4 | Journey | AM | 2 | Automated | L-07 | **Pass** |

**3.233.1 Purpose**

Guessing and stale permission gain nothing on a production-settings stack. These journeys drive the API; they open no page.

**3.233.2 Inputs**

| | Input |
| :---: | --- |
| a | Guess a hidden upload's id and listings; clear IERC's review as ITSO; act from a withdrawn Seat. |

**3.233.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 404, the same as a missing id, and the listings refused. 403 or 404 with IERC's clearance untouched. Refused. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.233.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/02-adversarial-access.spec.ts::guessed file ids: a hidden Record's upload answers as a missing one` |
| a | `e2e/specs/02-adversarial-access.spec.ts::cross-office: ITSO cannot act on IERC's turn` |
| a | `e2e/specs/02-adversarial-access.spec.ts::revoked permission: a withdrawn seat can no longer act` |

### NFR-S5 Audit Immutability and Retention

#### 3.234 Case 234: STD-NFR-S5-01 Audit rows outlive the account and the retention job

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S5 | Integration | EP, ST | 2 | Automated | L-01 | **Pass** |

**3.234.1 Purpose**

What was recorded stays recorded.

**3.234.2 Inputs**

| | Input |
| :---: | --- |
| a | Delete the account an event names. |
| b | Run the retention job, watching every statement it sends to the audit table. |

**3.234.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | The event still holds the account's id and its metadata. | Pass |
| b | Only inserts and reads. Every earlier row is identical. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.234.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/audit/tests/test_immutability.py::AuditRowsAreInsertOnlyTests::test_deleting_the_user_leaves_the_row_exactly_as_it_was` |
| b | `backend/apps/audit/tests/test_retention.py::AuditTests::test_the_job_never_updates_or_deletes_an_audit_row` |

### NFR-S6 Brute-Force Protection

#### 3.235 Case 235: STD-NFR-S6-01 Refused attempts are recorded and counted apart

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S6 | API | DT, EP | 2 | Automated | L-01 | **Pass** |

**3.235.1 Purpose**

Guessing leaves a trace, and the throttle and the lockout do not feed each other.

**3.235.2 Inputs**

| | Input |
| :---: | --- |
| a | Lock an account, then try the right password. |
| b | With a limit of one, fail twice. |

**3.235.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 429, and both refusals are recorded as too many attempts. No sign-in is recorded and no password is stored. | Pass |
| b | The second is throttled, and only one failure is counted against the account. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.235.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/accounts/test_sign_in_audit.py::LockoutTests::test_every_attempt_refused_during_the_lock_is_recorded_even_with_the_right_password` |
| b | `backend/apps/accounts/test_auth_throttles.py::LockoutIsUnaffectedTests::test_a_throttled_attempt_counts_no_failure_against_the_account` |

### NFR-S7 Malware Scanning

#### 3.236 Case 236: STD-NFR-S7-01 The real scanner

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S7 | Integration | BVA, EP | 2 | Automated | L-05 | **Pass** |

**3.236.1 Purpose**

The real ClamAV engine judges real bytes, in its own CI job.

**3.236.2 Inputs**

| | Input |
| :---: | --- |
| a | Scan the EICAR test file. |
| b | Scan a clean PDF. |
| c | Scan a 49 MB file. |

**3.236.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Flagged with an Eicar signature, and refused as unsafe. | Pass |
| b | Clean. | Pass |
| c | Clean, not cut off by the engine's size limit. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.236.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_real_clamav.py::test_clamav_flags_the_eicar_file` |
| b | `backend/apps/documents/tests/test_real_clamav.py::test_clamav_passes_a_clean_pdf` |
| c | `backend/apps/documents/tests/test_real_clamav.py::test_clamav_takes_a_file_near_the_upload_cap` |

#### 3.237 Case 237: STD-NFR-S7-02 Production needs a scanner

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-S7 | Unit | EP | 2 | Automated | L-01 | **Pass** |

**3.237.1 Purpose**

Production does not run without a scanner.

**3.237.2 Inputs**

| | Input |
| :---: | --- |
| a | Configure the scanner for production with none set. |

**3.237.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Startup is refused. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.237.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/documents/tests/test_scanning.py::test_production_refuses_to_run_without_a_scanner` |

### NFR-R2 Recovery and Degradation

#### 3.238 Case 238: STD-NFR-R2-01 Services recover by themselves

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-R2 | Configuration | EP, FI | 6 | Automated | L-06 | **Pass** |

**3.238.1 Purpose**

Services come back, and nginx finds them.

**3.238.2 Inputs**

| | Input |
| :---: | --- |
| a | Recreate the backend container under a running nginx, and run two. |
| b | Read every production service's restart and log settings. |

**3.238.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | nginx follows the new address and shares requests between the two. | Pass |
| b | Each restarts by itself and rotates its logs. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.238.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | CI job "Docker Compose", step "nginx follows a recreated backend and shares requests between two" |
| b | CI job "Server bootstrap", step "Check every service restarts by itself and rotates its logs" |

#### 3.239 Case 239: STD-NFR-R2-02 Stop a service and an AI vendor (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-R2 | Manual | FI | 6 | Manual | L-13 | **Pass** |

**3.239.1 Purpose**

The validation SRS v3 names, on a running stack. Nobody has recorded one at this commit.

**3.239.2 Inputs**

| | Input |
| :---: | --- |
| a | Stop the backend, the AI gateway and Redis in turn. |

**3.239.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each recovers when started. Meanwhile keyword search answers and AI screens say they are unavailable. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.239.4 Test Procedure**

1. Start the production-settings stack with data.
2. Stop one service at a time, use Discover, Publish and Ask IRIS, and start it again.
3. Write down what each screen said.

**3.239.5 Screenshot**

![Screenshot 77](diagrams/std-v3/screens/M-NFR-R2-02.png)
*Screenshot 77: With no AI runtime running, Ask IRIS says it couldn't load conversations, while Discover's keyword search still answers. Local build of the pin, not the run L-13 records.*

### NFR-R3 Integrity Under Concurrency

#### 3.240 Case 240: STD-NFR-R3-01 Transactions and races

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-R3 | Integration | CC, FI | 5 | Automated | L-01, L-14 | **Pass** |

**3.240.1 Purpose**

A failure half way through leaves nothing, and a race has one winner. SRS v3 also asks for a JMeter concurrent-write test; conditions c and d are that test, run on the deployed site (L-14).

**3.240.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish inside a transaction that rolls back. |
| b | Sign in with the old password while a password change is being committed. |
| c | 20 saves of one draft sent at the same instant, each naming the revision the draft had at the start. |
| d | 29 accounts each create a draft and save it three times, each save naming the revision the last one returned. |

**3.240.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | No review, no notification, no email, still in review. | Pass |
| b | 401: the old password gets no session. | Pass |
| c | One save accepted and 19 refused with 409 `stale_edit`, none failed any other way, and the revision moved by exactly one. | Pass |
| d | Every save accepted, and each draft ends three revisions on: none lost, none counted twice. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.240.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `backend/apps/reviews/test_transition_transactions.py::TransitionTransactionTests::test_publish_rolls_back_its_review_and_notification` |
| b | `backend/apps/accounts/test_session_invalidation.py::ConcurrentPasswordChangeTests::test_an_old_password_login_cannot_create_a_session_after_password_change` |
| c | `docs/testing/load/iris_concurrent_writes.jmx`, the Race group and the check in its tear-down group |
| d | `docs/testing/load/iris_concurrent_writes.jmx`, the Writers group |

#### 3.241 Case 241: STD-NFR-R3-02 Integrity (end-to-end journey)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-R3 | Journey | CC | 5 | Automated | L-07 | **Pass** |

**3.241.1 Purpose**

Stale and repeated acts are refused on a production-settings stack. These journeys drive the API; they open no page.

**3.241.2 Inputs**

| | Input |
| :---: | --- |
| a | Change a record under an open Decision form, then decide with the old form. |
| b | Submit one draft twice at once. |

**3.241.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | 409. Still the Adviser's turn, and no decision is audited. | Pass |
| b | One 200 and one 400. One submission is audited and one Version exists. | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.241.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/06-integrity.spec.ts::a stale decision form is refused and changes nothing` |
| b | `e2e/specs/06-integrity.spec.ts::a double submit makes one submission` |

### NFR-U3 Responsive Layout

#### 3.242 Case 242: STD-NFR-U3-01 Widths and cut text

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-U3 | Smoke | BVA, EP | 6 | Automated | L-08 | **Pass** |

**3.242.1 Purpose**

Every routed screen works from 360 px up, in a real browser against the built frontend, with the API mocked.

**3.242.2 Inputs**

| | Input |
| :---: | --- |
| a | Open 48 screens at 360, 768, 1280 and 1745 px. |
| b | Open every screen at each width and look for cut text. |

**3.242.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | All 192 checks pass: no horizontal overflow, and the primary action can be reached. | Pass |
| b | None is cut (48 tests). | Pass |

Pass when every row is exactly as expected; otherwise Fail.

**3.242.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/smoke/viewport-matrix.spec.ts (192 tests)` |
| b | `e2e/smoke/full-text.spec.ts (51 tests)` |

#### 3.243 Case 243: STD-NFR-U3-02 A real phone (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-U3 | Manual | EX | 6 | Manual | — | **Not executed** |

**3.243.1 Purpose**

A person uses a real phone, which a resized browser does not replace.

**3.243.2 Inputs**

| | Input |
| :---: | --- |
| a | Search, read a paper and submit a draft on a phone. |

**3.243.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each can be completed without scrolling sideways. | Not executed |

Pass when the output is exactly as expected; otherwise Fail.

**3.243.4 Test Procedure**

1. On a phone, sign in, search, open a paper and read two pages.
2. Start a Publish draft, upload a manuscript and submit it.

### NFR-A1 Accessibility

#### 3.244 Case 244: STD-NFR-A1-01 axe on every screen, state and dialog

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-A1 | Smoke | EP | 6 | Automated | L-08 | **Pass** |

**3.244.1 Purpose**

No screen, state or dialog has a serious or critical WCAG 2.1 A or AA finding that axe can detect, contrast included.

**3.244.2 Inputs**

| | Input |
| :---: | --- |
| a | Run axe on every routed screen (48), matrix state (58) and dialog (73), in a real browser with the API mocked. |

**3.244.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | No serious or critical finding. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.244.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/smoke/axe-routes.spec.ts (48 tests)` |
| a | `e2e/smoke/axe-states.spec.ts (58 tests)` |
| a | `e2e/smoke/axe-dialogs.spec.ts (73 tests)` |

#### 3.245 Case 245: STD-NFR-A1-02 Keyboard and reflow

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-A1 | Smoke | EP | 6 | Automated | L-08 | **Pass** |

**3.245.1 Purpose**

The core acts work without a mouse and at 400 % reflow.

**3.245.2 Inputs**

| | Input |
| :---: | --- |
| a | Publish, request a revision, resubmit, open a paper and ask a question by keyboard, and repeat the core acts at 320 CSS px. |

**3.245.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each completes with visible focus, dialogs trap and restore focus, and nothing overflows (12 tests). | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.245.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/smoke/keyboard-zoom.spec.ts (12 tests)` |

#### 3.246 Case 246: STD-NFR-A1-03 axe on the journeys' key screens

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-A1 | Journey | EP | 6 | Automated | L-07 | **Pass** |

**3.246.1 Purpose**

The same bar on the real application, with a real backend.

**3.246.2 Inputs**

| | Input |
| :---: | --- |
| a | Run axe on the key screens of the Thesis and Discover journeys. |

**3.246.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | No serious or critical finding. | Pass |

Pass when the output is exactly as expected; otherwise Fail.

**3.246.4 Test Procedure**

Common procedure, with:

| | Test |
| :---: | --- |
| a | `e2e/specs/01-thesis-project.spec.ts::accessibility: no serious or critical findings on this journey's key screens` |
| a | `e2e/specs/07-discover.spec.ts::accessibility: no serious or critical findings on this journey's key screens` |

#### 3.247 Case 247: STD-NFR-A1-04 A screen-reader pass (manual)

| Requirement | Level | Technique | Priority | Type | Log | Result |
| --- | --- | --- | :---: | --- | --- | :---: |
| NFR-A1 | Manual | EX | 6 | Manual | — | **Not executed** |

**3.247.1 Purpose**

A person who uses a screen reader, or tests with one, completes the two core tasks. axe cannot judge this.

**3.247.2 Inputs**

| | Input |
| :---: | --- |
| a | Submit a paper and answer a revision with a screen reader. |

**3.247.3 Expected Outputs & Pass/Fail Criteria**

| | Expected output | Result |
| :---: | --- | :---: |
| a | Each step is announced, and both tasks are completed. | Not executed |

Pass when the output is exactly as expected; otherwise Fail.

**3.247.4 Test Procedure**

1. With NVDA and the keyboard only, sign in and submit a paper.
2. Answer a revision request with a new Version.
3. Write down anything that was not announced or could not be reached.

---

# Appendix (Test Logs)

## A.1 Logs

One log describes one run and lists every case it is evidence for. **Tester** is a role: automated runs are GitHub Actions, and hand runs name the team member's role. Times are Philippine time (UTC+8) unless marked.

**L-01 Backend tests**

| Field | Value |
| --- | --- |
| Build | `f48edb0c864b45d79ab22a436a6b0c92ff740f80` (the pin), push to `main` (the merge of #1107) |
| Date | 11 December 2026, 02:23 to 02:38 |
| Environment | CI, Python 3.11, PostgreSQL 16 with pgvector, four shards |
| Tester | GitHub Actions (automated) |
| Evidence | [Run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238), jobs Backend tests (1/4) to (4/4) |
| Result | 2,019 + 2,111 + 1,737 + 2,240 = **8,107 passed**; 6 skipped; 5 expected failures; 1 unexpected pass (`test_two_stage.py::ScanDepthTests::test_a_limit_above_forty_is_reached`, an expected failure at the earlier pin); 0 failed. 8,119 collected. |
| Cases | STD-1.1-01, 02, 03, 06; STD-1.2-01, 02, 03; STD-1.3-01, 02; STD-1.4-01, 02, 03; STD-1.5-01, 02; STD-1.6-01, 02; STD-1.7-01, 02, 03, 04; STD-2.1-01, 02, 03, 05; STD-2.2-01, 02, 03, 04; STD-2.3-01, 02, 03; STD-2.4-01, 02, 03; STD-2.5-01, 02, 03; STD-2.6-01, 02, 03; STD-2.7-01, 02, 03, 05; STD-2.8-02; STD-2.9-01, 02; STD-2.10-01, 02; STD-2.11-01, 02, 03; STD-2.12-01, 02, 03; STD-3.1-01, 02, 03, 04, 06, 07; STD-3.2-01, 02, 03, 04, 11, 12, 06; STD-3.3-01, 02, 03, 04, 05, 09; STD-3.4-01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16; STD-3.5-01, 02, 03, 05, 08; STD-3.6-01, 02, 03, 04; STD-3.7-01, 02, 03, 04; STD-3.8-01, 02, 04, 05, 06; STD-4.1-01, 02, 03; STD-4.2-01, 02, 03; STD-5.1-01, 02, 03; STD-5.2-01, 02, 03; STD-5.3-01, 02, 03, 04; STD-5.4-01, 02, 03, 04, 05; STD-5.5-01, 02; STD-5.6-01, 02; STD-5.7-01, 02; STD-5.8-01; STD-6.1-01, 02; STD-6.2-01, 02; STD-6.3-01, 02, 03; STD-6.4-01, 02, 03; STD-6.5-01, 02, 03; STD-7.1-01, 02, 03, 04; STD-7.2-01, 02, 03; STD-7.3-02, 03, 04, 05, 08; STD-7.5-01, 02; STD-NFR-P5-01; STD-NFR-S2-01, 02; STD-NFR-S3-01; STD-NFR-S4-01, 02; STD-NFR-S5-01; STD-NFR-S6-01; STD-NFR-S7-02; STD-NFR-R3-01 |

**L-02 Frontend tests**

| Field | Value |
| --- | --- |
| Build | The pin |
| Date | 11 December 2026, 02:23 to 02:31 |
| Environment | CI, Node 24.22.3, Vitest 5.0.5 in jsdom |
| Tester | GitHub Actions (automated) |
| Evidence | [Run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238), job Frontend |
| Result | **4,069 passed**, 3 skipped, 0 failed, in 273 files. Coverage: statements 91.58 %, branches 86.92 %, functions 89.01 %, lines 94.16 %. |
| Cases | STD-1.1-06; STD-2.1-05, 06; STD-2.2-04; STD-2.8-01; STD-2.9-01; STD-2.10-01, 02; STD-2.11-01, 02, 03; STD-2.12-01, 02, 03; STD-3.1-06, 07; STD-3.2-10; STD-3.3-08, 09; STD-3.4-24; STD-3.5-08, 09, 10; STD-3.8-01, 02, 04, 05, 06; STD-RW-01, 02, 03; STD-4.2-05; STD-5.4-07; STD-6.4-05; STD-7.3-01, 03, 05, 06, 08; STD-7.4-01, 02; STD-7.5-01 |

**L-03 AI gateway tests**

| Field | Value |
| --- | --- |
| Build, date, environment, tester | The pin; 11 December 2026, 02:23 to 02:24; CI, Python 3.11, no database; GitHub Actions (automated) |
| Evidence | [Run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238), job AI gateway |
| Result | **136 passed** |
| Cases | Supporting evidence; no case rests on it alone |

**L-04 Security gates**

| Field | Value |
| --- | --- |
| Build, date, environment, tester | The pin; 11 December 2026, 02:23 to 02:28; CI; GitHub Actions (automated) |
| Evidence | [Run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238), job Security |
| Result | **47 passed** (the gate's own tests). The job succeeded. |
| Cases | Supporting evidence; no case rests on it alone |

**L-05 Malware scan with the real ClamAV**

| Field | Value |
| --- | --- |
| Build, date, environment, tester | The pin; 11 December 2026, 02:23 to 02:24; CI with a ClamAV container; GitHub Actions (automated) |
| Evidence | [Run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238), job Malware scan (real ClamAV) |
| Result | **3 passed**. The job fails if any of them is skipped. |
| Cases | STD-NFR-S7-01 |

**L-06 Configuration checks**

| Field | Value |
| --- | --- |
| Build, date, environment, tester | The pin; 11 December 2026, 02:23 to 02:27; CI with Docker; GitHub Actions (automated) |
| Evidence | [Run 48615687238](https://github.com/moisturicer/IRIS/actions/runs/48615687238), jobs Docker Compose and Server bootstrap |
| Result | Both jobs succeeded. With L-01 to L-05 and the gate job, all 11 jobs of the run succeeded. |
| Cases | STD-7.2-02; STD-NFR-S3-01; STD-NFR-R2-01 |

**L-07 Core journeys**

| Field | Value |
| --- | --- |
| Build | `f48edb0c864b45d79ab22a436a6b0c92ff740f80` (the pin), dispatched by commit with the workflow's `ref` input from `main`; the run's name and artifact name the pin |
| Date | 11 December 2026, 03:17 to 03:27 (tests from 03:20) |
| Environment | The journeys' stack of Section 2.3, on a GitHub runner; production settings |
| Tester | GitHub Actions (automated), started by the project's documentation session |
| Evidence | [Run 48626313287](https://github.com/moisturicer/IRIS/actions/runs/48626313287), artifact `core-journeys-f48edb0c…` (Playwright report, traces, screenshots and videos) |
| Result | **54 passed, 1 failed, 1 skipped, 6 did not run**, 0 flaky. The one failure is the first journey, "register through the three-step form": the click on Continue came before the registration policy had loaded and was ignored (IR-1417); the six after it in that file did not run because the file's tests depend on one another. The skipped test is opt-in by design (Table 12). **No case rests on the failure or the six: L-09 re-ran them.** |
| Cases | STD-2.1-04; STD-2.8-01, 02, 03, 04; STD-3.2-07; STD-3.3-06; STD-3.4-17, 18; STD-3.5-06; STD-3.6-05; STD-3.7-05; STD-7.1-05; STD-7.2-04; STD-NFR-S4-03; STD-NFR-R3-02; STD-NFR-A1-03 |

**L-08 Frontend smoke**

| Field | Value |
| --- | --- |
| Build | The head of pull request #1106 (`220f72e18`), whose tree (`ba79eb124…`) **differs from the pin's only in documentation**: `README.md`, `docs/adr/032`, `043`, `047`, `078`, `docs/adr/README.md`, `docs/testing/TRACEABILITY.md` and `docs/testing/traceability/IR-1413.md` (checked with `git diff --name-only 220f72e18 f48edb0c`). The run of #1107, the pull request that produced the pin, changed only documentation, so its smoke job skipped the tests and is not used. |
| Date | 11 December 2026, 01:22 to 01:30 |
| Environment | Built frontend in Chromium, API answers supplied by the tests |
| Tester | GitHub Actions (automated) |
| Evidence | [Run 48603116449](https://github.com/moisturicer/IRIS/actions/runs/48603116449) |
| Result | **626 passed**, 0 failed |
| Cases | STD-1.2-04; STD-NFR-U3-01; STD-NFR-A1-01, 02 |

**L-09 Core journeys: account lifecycle, on the IR-1417 fix**

| Field | Value |
| --- | --- |
| Build | `cf800220ffa89231ad2b2f5fde22d13eb09880c6`, the commit of the fix for L-07's failure (IR-1417, branch `fix/IR-1417-signup-continue-loading`). **It differs from the pin in one line of product code**: the sign-up page's forward button shows as loading (`loading={loadingRef}` in `SignupPage.tsx`), plus its new test and traceability file. |
| Date | 11 December 2026, 03:53 to 03:57 |
| Environment | The same journeys' stack, on a GitHub runner; production settings; the workflow's `grep` input chose the account-lifecycle journeys and the accessibility checks |
| Tester | GitHub Actions (automated), started by the project's documentation session |
| Evidence | [Run 48633391709](https://github.com/moisturicer/IRIS/actions/runs/48633391709) |
| Result | **11 passed**, 1 skipped (the opt-in inactivity journey), 0 failed. Register, verify, approval, lockout, recovery and the accessibility check of that file all passed. |
| Cases | STD-1.1-04; STD-1.3-03; STD-1.4-04; STD-1.5-03 |

The runs of `93bf89f4` (version 2.0's evidence, and this version's first text's) are not repeated here.

**L-12 Manual workflow run**

| Field | Value |
| --- | --- |
| Build | The deployed site's checkout on 9 December was **`8761adb9234da2a00f6c34100643480d650d5b0c`** (the merge of #1050, 1 December 2026), from the server's `git reflog`, read on 11 December: it moved to `7f177476` on 10 December at 13:19 and to `2f4a2376` at 15:54, so nothing newer was deployed on 9 December. The reflog records the checkout, which the deploy script builds; the running containers were not inspected. The server was updated to the pin on 11 December. |
| Date | 9 December 2026 |
| Environment | The deployed site (not a local build) |
| Tester | Ashlee Sean, project team member |
| Evidence | Ashlee's statement of 10 December 2026 that every manual case was run on 9 December 2026 and each passed |
| Result | Ashlee reports all 32 manual cases as passed. No screenshots or per-step notes were supplied, and none are claimed. **Only 2 are carried here, because the code each exercises is identical at the pin** (`git diff 8761adb9 f48edb0c`): the files of `backend/apps/ai` that STD-5.8-02 and 5.8-04 exercise (`views/embedding.py` and `urls.py`). The other 30 are Not executed (A.2). |
| Cases | STD-5.8-02, 04 |

**L-13 Manual run on the pin**

| Field | Value |
| --- | --- |
| Build | **`f48edb0c864b45d79ab22a436a6b0c92ff740f80`** (the pin), from the server's `git reflog`, read on 11 December: the checkout moved to the pin at 03:39 on 11 December (UTC+8; 19:39 UTC on 10 December) and to `24b8d6eb` (the merge of #1110, which holds the IR-1417 fix) at 05:34. The reflog records the checkout; it does not record when the running containers were rebuilt. |
| Date | 11 December 2026, between 03:39 and 05:34 (UTC+8). The time of the run was not recorded; the project lead places it inside this window. |
| Environment | The deployed site (not a local build) |
| Tester | Ashlee Sean, project team member |
| Evidence | Ashlee's statement, relayed by the project lead on 11 December 2026: the cases were tested by hand on the deployed site, by browsing and using the system, and every case in the list below was done and okay |
| Result | Ashlee reports the 27 cases below as done and okay. Three were not part of the run and stay Not executed: STD-2.7-04 (importing a workbook saved from Excel), STD-NFR-U3-02 (a real phone) and STD-NFR-A1-04 (a screen-reader pass). No screenshots or per-step notes were supplied, and none are claimed. |
| Cases | STD-1.1-05; STD-2.5-04; STD-2.9-03; STD-3.1-05; STD-3.2-08, 13; STD-3.3-07; STD-3.4-19, 20, 21, 22, 23; STD-3.5-07; STD-3.6-06; STD-3.7-06; STD-3.8-03; STD-4.2-04; STD-5.1-04; STD-5.4-06; STD-5.5-03; STD-5.6-03; STD-6.4-04; STD-7.3-07; STD-7.4-03; STD-NFR-P5-02; STD-NFR-S2-03; STD-NFR-R2-02 |

**L-14 Concurrent-write run (JMeter)**

| Field | Value |
| --- | --- |
| Build | The deployed site's checkout was **`24b8d6eb285348e873461f12e62bb4b97bcd5f95`** (the merge of #1110, which holds the IR-1417 fix), read from the server at 08:47 on 11 December 2026, five minutes after the run. It was the checkout since 05:34, so it was the same at the time of the run. The checkout does not record when the running containers were rebuilt. |
| Date | 11 December 2026, 08:42 to 08:43 (UTC+8) |
| Environment | The deployed site (not a local build), from the tester's laptop. Apache JMeter 5.6.3, plan `docs/testing/load/iris_concurrent_writes.jmx`, 30 test student accounts created for the run |
| Tester | Hermoine Zozobrado, project team member |
| Evidence | The plan and its README in the repository under `docs/testing/load/` (IR-95); JMeter's console summary and log line, as given in Result; `r3.jtl` and `r3.log` on the tester's laptop |
| Result | 258 requests in 28 seconds, 0 errors. The race: 20 saves of one draft at once, **1 accepted, 19 refused with 409 `stale_edit`, 0 other**, revision 0 to 1. The writers: 29 accounts, each 3 saves, no save refused, and every draft ended three revisions on. A short check of 3 racers and 2 writers ran first (25 requests, 0 errors). The run covers saving one draft, the one concurrent act every student account may do; review acts are covered one at a time by STD-NFR-R3-01. One client and one run. |
| Cases | STD-NFR-R3-01 (conditions c and d) |

**L-15 Redis-dependent backend test (local run)**

| Field | Value |
| --- | --- |
| Build | Branch `docs/IR-1416-status-labels` at `4d933f1a4`. The files under `backend/apps/ai` and `ai` are identical to the pin (`git diff f48edb0c HEAD` over those two folders is empty), so the code this test exercises is the pin's. |
| Date | 11 December 2026, about 09:25 (UTC+8) |
| Environment | A local run, not CI: Redis 7.0.15 on `localhost:6379` started for the run and stopped after it, PostgreSQL, Python 3.13. Run by the project's documentation session. |
| Tester | The project's documentation session (automated test, started by hand) |
| Evidence | The console output of `python -m pytest apps/ai/tests/test_ai_runtime_dispatch_db.py -n 0 -q -rs`, and of the same test alone with `-k redelivered`. No CI run records it. |
| Result | The whole file: **11 passed**, 0 skipped. The test that L-01 skipped, `test_redelivered_wakeups_and_restarted_workers_deliver_one_turn`, **passed** when run alone. It checks that Redis wakeups are redelivered, that a restarted worker takes the run over, and that exactly one turn is delivered. |
| Cases | None. No case cites this test, so no count changes. It answers the Redis row of Table 12. |

## A.2 Test Results

### Results by module

Counted by script from the case list that Section 3 is generated from. No percentage is given: it would hide the cases nobody has run.

Table 9: Results by module

| Module | Cases designed | Passed | Failed | Not executed | Conditions |
| --- | :---: | :---: | :---: | :---: | :---: |
| 1 Accounts and Access | 26 | 26 | 0 | 0 | 59 |
| 2 Records and Submission | 43 | 42 | 0 | **1** | 107 |
| 3 Review Workflow (thesis core) | 81 | 81 | 0 | 0 | 170 |
| 4 Notifications | 8 | 8 | 0 | 0 | 16 |
| 5 Indexing and AI | 29 | 29 | 0 | 0 | 65 |
| 6 Reader Library and Discovery | 15 | 15 | 0 | 0 | 37 |
| 7 Audit and Administration | 22 | 22 | 0 | 0 | 49 |
| Non-functional requirements | 23 | 21 | 0 | **2** | 42 |
| **Total** | **247** | **244** | **0** | **3** | **545** |

The 545 conditions: 542 passed, 0 failed, 3 not executed. They name 714 different automated tests, apart from the smoke files, CI steps and the two JMeter groups of L-14. The suites hold many more: 8,107 backend and 4,069 frontend tests passed in the same run. The two cases retired in version 2.0 and the two retired on 11 December (STD-3.2-05 and 3.2-09) are not counted.

Table 10: Results by how a case is run

| | Cases | Passed | Failed | Not executed |
| --- | :---: | :---: | :---: | :---: |
| Automated | 215 | 215 | 0 | 0 |
| Manual | 32 | 29 | 0 | 3 |

### Not executed

3 cases are Not executed, and all are manual. L-12 ran on 9 December on build `8761adb9`, 57 merged pull requests before the pin, and 2 cases rest on it, because `git diff 8761adb9 f48edb0c` shows nothing changed in the code they exercise. **L-13 ran on the deployed site at the pin on 11 December, and 27 manual cases rest on it.** The 3 that remain were not part of L-13: no workbook saved from Excel was imported, no real phone was used and no screen-reader pass was made. To run one, follow its procedure in Section 3, then add a log naming the build (`git log -1` on the server) and change the case's Log and Result.

Table 11: Cases that are Not executed

| Case | Title | Why |
| --- | --- | --- |
| STD-2.7-04 | Import a workbook saved from Excel | Not part of L-13: no workbook saved from Excel was imported. |
| STD-NFR-U3-02 | A real phone | Not part of L-13: no real phone was used. |
| STD-NFR-A1-04 | A screen-reader pass | Not part of L-13: no screen-reader pass was made. |

### Failed

No case failed. One test failed inside a run: the first account-lifecycle journey in L-07, "register through the three-step form". It is not counted as a failed case because L-09 re-ran it on the fix (IR-1417), and it passed. See A.3.

### Tests that did not simply pass

Table 12: Every skipped, failed, did-not-run, unexpectedly passing and expected-failure test in the runs used

| Run | Test | Outcome | Why |
| --- | --- | --- | --- |
| L-01 | `test_ai_runtime_dispatch_db.py::test_redelivered_wakeups_and_restarted_workers_deliver_one_turn` | Skipped | No Redis in the backend CI job, so this run does not evidence it. It was run on a real Redis in L-15, a local run, and passed. CI still skips it. |
| L-01 | `test_record_document_authorization.py::AdviserReadsDocumentsTests::test_office_staff_reach_no_document_of_a_draft` | Skipped | Inherited by a class whose record is submitted. It runs, and passed, in the class whose record is a draft. |
| L-01 | `test_formula_crops.py::test_off_linux_nothing_is_cropped` | Skipped | Checks the refusal on systems other than Linux. CI is Linux. |
| L-01 | `test_real_clamav.py` (3 tests) | Skipped | No ClamAV in the backend job. All three ran and passed in L-05. |
| L-01 | `TestUnstructuredContract::test_clause[figures-reading_order]` and `[figures-boxes]` | Expected failure (2) | Formula text read by OCR is withheld until transcribed (ADR-067). |
| L-01 | `TestUnstructuredContract::test_clause[table_across_pages-reading_order]` and `[table_across_pages-boxes]` | Expected failure (2) | Unruled pipe-separated text is read as a one-column table and loose rows. |
| L-01 | `TestUnstructuredContract::test_clause[two_columns-reading_order]` | Expected failure (1) | Rows aligned across short columns are read row by row. |
| L-01 | `test_two_stage.py::ScanDepthTests::test_a_limit_above_forty_is_reached` | Unexpected pass (1) | Marked as an expected failure since IR-469 because its result varies between CI runs. Here it passed. Either way it is not counted as a pass. |
| L-02 | `entryHeadings.test.tsx`, "makes its visible headline that heading (IR-1093)", 3 screens | Skipped (3) | The check runs only on entry screens that have a visible headline. |
| L-07 | `00-account-lifecycle.spec.ts`, "register through the three-step form" | Failed | The click on Continue came before the registration policy had loaded and was ignored; the page stayed on step 1 (IR-1417, A.3). L-09 re-ran it on the fix and it passed. |
| L-07 | `00-account-lifecycle.spec.ts`, the six tests after it (verify, approval, lockout, recovery, inactivity, accessibility) | Did not run | The file's tests depend on one another and stop after a failure. L-09 re-ran them; all passed except the opt-in one. |
| L-09 | `00-account-lifecycle.spec.ts`, "inactivity ends the session and the next request needs reauthentication" | Skipped | Opt-in: it needs a stack with a 2-minute limit. The server rule is tested by STD-NFR-S2-01; the browser's side is STD-NFR-S2-03. |
| L-07 | `08-csp-walkthrough.spec.ts`, "the Django admin reports no CSP violation" | Skipped | Opt-in: Django's admin is closed to the runner's network. |

### User acceptance: the MVP Validation Form

This is acceptance evidence, not a test result: it decides no case and is not counted in the tables above. It is reported as SRS v3 Section 2.6 reads it, from the responses received from 23 November to 4 December 2026, read on 5 December 2026. The survey results are acceptance evidence for SRS v3 as a whole, given in aggregate. Respondents are given by role and count only; with groups of one or two, counts are given, not percentages.

**What was used.** The **IRIS MVP Validation Form**, an online form of the team's own: 1-to-5 agreement items (5 = strongly agree), role-specific items and free text. It is a Likert form. It is **not** the System Usability Scale, so it does not measure NFR-U1, and it timed no submission, so it does not measure NFR-U2. **It was filled in on the deployed MVP of late November, before the pin**, so it speaks for the system as users met it then, before the work that answered it, and not for any case here.

Table 13: Respondents

| Role | Responses |
| --- | :---: |
| Student | 27 (22 in fourth year, 4 in third year, 1 in second year) |
| Faculty Adviser | 2 |
| Office Head or Administrator | 1 |
| Office staff who review submissions (KTTO / TBI, as they named their office) | 1 |
| **Total, form** | **31** |

Besides the form, the SE2 professor gave two oral responses on 1 December, one as RDCO and one as an Adviser: **33 responses from 32 people** in all. The oral responses gave no ratings, so every figure below comes from the 31 form responses only. The RDCO response asked that Advisers be able to require their own documents. That standing list was not built; FR-2.9 is instead a template on each document request (IR-1381), which an Adviser can attach (STD-2.9-01).

Form respondents came from CCS (18), CEA (7), CMBA (3) and CNAHS (1), and two gave no college. 26 agreed to a follow-up evaluation.

Table 14: Items every respondent answered (n = 31)

| Item | Mean | Answers of 5 / 4 / 3 |
| --- | :---: | :---: |
| IRIS was easy to use | 4.68 | 21 / 10 / 0 |
| I always knew what to do next | 4.39 (lowest) | 15 / 13 / 3 |
| I could tell where a submission was in the review process | 4.74 | 23 / 8 / 0 |
| The words and labels made sense to me | 4.74 | 23 / 8 / 0 |
| I would use IRIS for real submissions | 4.71 | 24 / 5 / 2 |
| Ask IRIS: the answers were relevant to my question | 4.68 | 22 / 8 / 1 |
| Ask IRIS: the cited pages supported the answers | 4.65 | 22 / 7 / 2 |
| I would trust Ask IRIS to help me find related research | 4.61 | 22 / 6 / 3 |

No answer was below 3.

**Role items.**

* **Students (n = 27):** submitting was straightforward, mean 4.70 (20 / 6 / 1); when revisions were requested it was clear what to fix, mean 4.56 (18 / 6 / 3).
* **Advisers (n = 2):** both answered 5 to finding the submissions waiting for their review and to approving, sending to the offices or asking for changes.
* **Office Head (n = 1):** answered 5 to "IRIS addresses a real problem for our institution" and to supporting IRIS for actual submissions. Their condition for approving it was third-party publications in the system. That is met in part: a CIT-U paper can now list where else it was published (FR-2.12), and other institutions' papers are not added (SRS v3 Appendix C).
* **Office staff (n = 1, KTTO / TBI):** answered 5 that after a resubmission they could see which offices' approvals were kept, and 5 that when another office asks for changes, their office usually needs to review the paper again. Asked whether their office, having already approved a paper, would need to check the revised version again after another office's changes, they answered **No**. **These two answers disagree.** The "No" agrees with clearance-aware resubmission (FR-3.4, tested by STD-3.4); the 5 points the other way. Both are reported and neither is chosen. They also answered 5 that the adviser deciding which offices review a paper matches how it should work; in IRIS the Adviser only suggests offices and RDCO routes (FR-3.2), so the item's wording differs from the system.

**Free text, in aggregate.** What confused people: the comment workflow; an earlier Ask IRIS conversation being recalled as if it were the answer; the Publish documents section; finding the adviser's feedback; the name "Research-to-IP" while the IP process is not automated; and one adviser's "panel sequence". Four said nothing confused them. SRS v3 Section 2.6 lists what was built after the validation and where each came from: dark mode (FR-7.4), guided tours for every role (FR-7.3), short descriptions in Publish's document section (FR-2.1), co-owners chosen by name (FR-2.1, the team's answer to "co-authors as editors") and a template on a document request (FR-2.9, the SE2 professor's advice) are tested here. Requests still not built are in SRS v3 Appendix C. None is a test failure.

**What it does and does not show.** It shows how 31 people who used the MVP rated it: every item all 31 answered had a mean between 4.39 and 4.74. It does not measure NFR-U1 or NFR-U2, which stay NOT STARTED; the office and adviser groups are too small to generalize from; and the Ask IRIS ratings are impressions, not the answer-quality measurement of FR-5.4.

## A.3 Incident Report

**Severity** here is the effect on a user of the pin, judged for this report: *High* (a requirement's main purpose is defeated or data is exposed), *Medium* (a requirement is met differently or a path misbehaves), *Low* (appearance, wording or tooling). A Jira priority is how soon the team means to act, and is shown separately. No High incident was found.

### Incidents found at this pin

**One, found by the journeys and fixed.** Table 15 gives it. Ashlee reports that the manual cases that rest on L-12 and L-13 passed (L-12, L-13). The Jira bugs that bear on the pin are in Table 16.

Table 15: Incidents found at this pin

| Incident | Severity | Jira | Found by | Cause | Status |
| --- | :---: | --- | --- | --- | --- |
| On sign-up, Continue on Identity ignores a press made before the registration policy has loaded, and nothing says to wait. | Medium | [IR-1417](https://citiris.atlassian.net/browse/IR-1417) | L-07: "register through the three-step form" timed out, and six tests after it did not run. | IR-1406's `handleContinue` returns silently until `GET /api/v1/auth/registration-policy/` has answered, and the button stayed enabled. The trace shows the press at 1.22 s and the request, started at about 0.8 s, still in flight. A person on a slow connection gets the same no-op. | Fixed in [#1109](https://github.com/moisturicer/IRIS/pull/1109), merged on 11 December after the pin (branch commit `cf800220`): the button is disabled and shows a spinner until the form has loaded. L-09 passed on it. The fix is **not in the pin**, so at the pin the incident is open. Cases STD-1.1-04, 1.3-03, 1.4-04 and 1.5-03 rest on L-09. |

### Earlier incidents

None is open at this pin. Version 2.0's journeys run of `93bf89f4` stopped at two out-of-date scripts (IR-1369), corrected in pull request #1055 before this pin. The six incidents of version 2.0's first text (IR-1359) were decided in SRS v2 and SRS v3, and their cases pass (STD-2.6-03, STD-5.4-05, STD-7.1-04, STD-7.2-03).

### Jira bugs that concern the pin

Queried on 10 December 2026 and checked again on 11 December: bugs not Done that bear on the pin. IR-1285, IR-1362, IR-1369 and IR-1417 moved to Done on 11 December, their fixes being merged; IR-1417 was raised that day, and its fix is not in the pin. **At the pin** was established from the code and history, not from the ticket's status.

Table 16: Jira bugs and the pin

| Issue | Summary | Severity | Jira priority | Jira status | At the pin? | Case that covers it |
| --- | --- | :---: | --- | --- | --- | --- |
| [IR-1395](https://citiris.atlassian.net/browse/IR-1395) | The admin Sessions page has no route, so no one can open it | Medium | Medium | To Do | **Yes.** `SessionsPage.tsx` exists, and no route in `frontend/src/router/` opens it. The sessions API works. | STD-1.6-01 tests the API only; no case opens the page. |
| [IR-1363](https://citiris.atlassian.net/browse/IR-1363) | A dead ClamAV scanner is never restarted, so every upload is refused until someone restarts it | Medium | High | In Review | **Yes.** Its pull request, #1052, is not merged. | None. STD-NFR-S7 tests the scan, not a scanner that dies. |
| [IR-1317](https://citiris.atlassian.net/browse/IR-1317) | An owner cannot remove the first upload of a wrong supporting document | Medium | Medium | In Review | **Yes.** Its pull request, #998, is not merged. Held uploads can be deleted at the pin. | STD-3.5-02 covers held uploads only. |
| [IR-1146](https://citiris.atlassian.net/browse/IR-1146) | A password set in Django's admin notifies no one and ends no sessions | Medium | Medium | To Do | **Yes.** `UserAdmin` still uses Django's own password form. | None. The path is closed to outside networks (STD-7.2-02). |
| [IR-123](https://citiris.atlassian.net/browse/IR-123) | The RA 10173 consent notice needs the Data Protection Officer's review | Medium | Medium | In Progress | **Yes.** The review has not happened. No test can settle it. | None. |
| [IR-1026](https://citiris.atlassian.net/browse/IR-1026) | The loading icon is not centred in the page | Low | Medium | In Progress | **Not established.** No commit up to the pin names it, and nobody has looked on screen. | None. |
| [IR-214](https://citiris.atlassian.net/browse/IR-214) | Sign-up asks consent to documents that do not exist | — | High | To Do | **Not as described.** Sign-up has no placeholder link and names no Terms of Service; it shows the current data notice. What the notice should say is IR-123. | STD-1.1-01, STD-1.1-04 |
| [IR-1148](https://citiris.atlassian.net/browse/IR-1148) | The core-journeys stack cannot start or sign in | — | Medium | To Do | **No.** The environment script writes the gateway secret and the accounts use `@iris.test`; L-07's stack started and signed in. The ticket is still open. | L-07 |
| [IR-1417](https://citiris.atlassian.net/browse/IR-1417) | Sign-up Continue ignores a click until the registration policy has loaded | Medium | Medium | Done (11 Dec) | **Yes.** The fix (#1109) was merged after the pin (Table 15). | STD-1.1-04 (L-09) |
| [IR-1362](https://citiris.atlassian.net/browse/IR-1362) | Core journeys keep no stack log when startup fails | — | High | Done (11 Dec) | **No.** Its fix (#1049) merged on 1 December, before the pin. | L-07 |
| [IR-1369](https://citiris.atlassian.net/browse/IR-1369) | Core journeys: two scripts out of date at `93bf89f4` | — | Medium | Done (11 Dec) | **No.** Its fix (#1055) merged on 6 December, before the pin; L-07 ran the corrected scripts. | STD-3.5-06, STD-2.8-04 |
| [IR-1285](https://citiris.atlassian.net/browse/IR-1285) | Ask IRIS fails on every question after a migration | — | Medium | Done (11 Dec) | **No.** Its fix (#971) merged on 23 November, before the pin. | STD-5.4-01 |

IR-1224 (Duplicate) and IR-1182 (Closed) are not Done in Jira's terms; neither is an open defect. IR-469 (Done) is the unstable test of Table 12.

### Observations

Not failures, and worth a reader's attention:

* **The Finish review dialog's line for Request changes predates ADR-022 Amendment 9.** It reads "The authors revise, send documents you name, or both"; since that amendment, Request changes always asks for a new version, and documents are asked for in the Documents tab. SRS v3 Appendix C records it. No case tests the wording.
* **Templates reach further than SRS v3 suggests.** SRS v3 says an Adviser shares proposal templates. The pin shows an active Adviser's templates to anyone signed in (`test_anyone_signed_in_sees_and_downloads_an_active_advisers_template`).
* **FR-5.8's main flow has no automated test of its result.** Only its permissions are tested. Two manual cases cover it (L-12).
* **The admin Sessions page cannot be opened** (IR-1395, Table 16). FR-1.6's sessions are tested through the API.

---

# Annex B: Conformance to the template and to IEEE Std 829-2008

## B.1 The CIT-U template

| Template | Here | Note |
| --- | --- | --- |
| Cover, Change History, Table of Contents | Same | The history keeps version 2.0's rows and this version's first text's row as they were. |
| 1.1, 1.2, 1.3 | Same | |
| 2.1, 2.2 | Same | 2.1 adds Table 3, the cases changed since version 2.0. |
| "3.3 Testing Tools and Environment", inside section 2 | **2.3** | Corrected numbering: 3.3 would collide with the third test case and break the order. The heading is unchanged. |
| 3.n Case-n, with 3.n.1 to 3.n.4 | Same, for every case | Cases are grouped by SRS v3 module and requirement, and each also has an identifier that names its requirement. |
| A.1 Log for Test n | A.1 | One log per run, listing the cases it is evidence for, because one run checks many cases. |
| A.2, A.3 | Same | A.2 adds the MVP Validation Form as acceptance evidence, kept apart from the results. |
| Running header naming another project | I.R.I.S. | The template's header names the project it was copied from. |

## B.2 IEEE Std 829-2008

This document is **structured on** IEEE Std 829-2008, *IEEE Standard for Software and System Test Documentation*. It does not claim compliance or certification. IEEE 829-2008 is superseded by the ISO/IEC/IEEE 29119 series (2013); its Part 3, test documentation, is now ISO/IEC/IEEE 29119-3:2021. The template is a shortened 829 layout, so 829 is the standard it is compared with. *Met* means the item's content is here; *tailored* means it is here in a reduced or merged form; *omitted* means it is not.

| IEEE 829 documentation item | Here | Conformance | Why |
| --- | --- | :---: | --- |
| Master test plan | None | Omitted | One product, one level of plan. The team's standing plan is `docs/testing/TEST_PLAN.md`. |
| Level test plan: scope, references, features to be and not to be tested | 1, 2.1, 2.2 | Met | |
| Level test plan: approach | 1.2 | Met | |
| Level test plan: item pass/fail criteria, suspension, entry and exit | 1.2, 2.3 | Tailored | One rule for all cases, stated once. |
| Level test plan: environment and tools | 2.3 | Met | |
| Level test plan: schedule, staffing, training, risks | None | Omitted | The template has no place for them. The project's schedule and roles belong to its project management plan. |
| Level test design | 1.2 (techniques), Table 8, each requirement's group of cases | Tailored | Merged with the cases. |
| Level test case | 3.n.1 to 3.n.3 | Met | Identifier, objective, inputs, expected results; environment and dependencies are stated once in 2.3. |
| Level test procedure | 3.n.4 and the common procedure | Tailored | One procedure per case. Automated cases share one, and name the test that carries it out. |
| Level test log | A.1 | Met | One per run. |
| Anomaly report | A.3 | Tailored | A row per incident with its severity, cause and Jira issue. Jira holds the full report. |
| Level interim test status report | None | Omitted | Version 2.0 and this version are each one round of testing; Table 3 carries what changed between them. |
| Level test report | A.2 | Tailored | Summary, variances and the acceptance evidence. It draws no recommendation on release: that is the team's. |
| Master test report | None | Omitted | No master test plan. |
| Requirement traceability | 2.1, the identifiers, `docs/testing/TRACEABILITY.md` | Met | |
| Integrity levels | None | Omitted | The project assigns none. Priority (1.2) orders the work instead. |

References for this annex: <https://standards.ieee.org/ieee/829/1218> and <https://standards.ieee.org/ieee/29119-3/5310>, read on 30 November 2026. The table names the standard's documentation items; it does not reproduce its text.
