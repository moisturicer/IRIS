## **CEBU INSTITUTE OF TECHNOLOGY**

**UNIVERSITY**

COLLEGE OF COMPUTER STUDIES

# **Software Project Management Plan**

## *for*

## I.R.I.S. – Intelligent Research & IP System

| Software Project Management Plan | I.R.I.S. – Intelligent Research & IP System |
| :--- | :--- |
| **Document Version** | 3.0 (final: the plan as carried out) |
| **Published Date** | 13 December 2026 |
| **Issued by** | Group 7, team code 2526-sem2-cs342-07, College of Computer Studies, Cebu Institute of Technology – University |

> **Version 3.0 is the final plan: how the project was actually run, from March to December 2026, the results of its validation, and everything the team did after it, up to commit `f48edb0c` (11 December 2026), the commit SRS v3, SDD v3 and STD 3.0 describe. It is numbered 3 to match them. Version 2.1 (`docs/SPMP-v2.md`) stops at `78c45730` (9 December 2026) and is kept unchanged; version 1.0 (`docs/SPMP.md`) keeps the original plan of March-May 2026.**

---

**Signature Page**

IEEE Std 1058-1998 asks for the signatures of the persons responsible for approving the plan. **This version is unsigned.**

| Role | Name | Signature | Date |
| :--- | :--- | :--- | :--- |
| Adviser and Thesis Instructor | Mr. Chris Jordan G. Aliac | | |
| Software Engineering 2 Professor | | | |
| Project owner and deployment lead | Hermoine Joyce J. Zozobrado | | |
| Documentation epic owner | Jive Tyler I. Revalde | | |

---

**Change History**

Project: I.R.I.S. – Intelligent Research & IP System

| Version | Date of release | Pages changed | Nature of change | Previous versions |
| :---: | :---: | :---: | ----- | :---: |
| 1.0 | 1 December 2026 | All (first issue) | The original plan, compiled in November 2026 from the planning documents of March-May 2026 (IR-1357). File `docs/SPMP.md` | None |
| 2.0 | 7 December 2026 | All (new document) | The plan as carried out: process, roles, schedule, tools and controls as they really were, the results of the MVP validation, and the status of every item version 1.0 left undefined (IR-1368). File `docs/SPMP-v2.md` | 1.0, 1 December 2026 |
| 2.1 | 10 December 2026 | Preface; 1.1.1, 1.1.3, 1.1.4, 1.2; 2; 3; 4.2; 5.2.2 (Figure 5.2-2); 5.3.6, 5.3.8; 6.4; 7.1, 7.2, 7.3, 7.5; 8; Annex A; Index | The work done after the validation, 6 to 9 December 2026, as carried out: each item, its Jira issue, pull request and who did it, and which came from the validation (Table 7.2-5). Replaces version 2.0's plan of two changes, of which one was built as planned and one in another form. Cites SRS v2 and SDD v2 as re-fixed at `93bf89f4`, SRS v3 and SDD v3 as built at `78c45730`, STD 2.0 as re-fixed and STD 3.0 (IR-1368). Corrects version 2.0's statement that every pull request was reviewed by another member. Budget unchanged. Same file | 2.0, 7 December 2026 |
| 3.0 | 11 December 2026 | Preface; 1.1.1, 1.1.3, 1.1.4, 1.2; 4.2, 4.3; 5.2.2; 5.3.7, 5.3.8; 2 (R2 to R4, R8, R9); 6.4; 7.2 (Tables 7.2-1, 7.2-6), 7.3, 7.5; Annex A | The final version, to commit `f48edb0c` (11 December 2026): the work of 10 and 11 December, among it the review flow of ADR-078 (IR-1413), in which the Adviser sends a Thesis or Project to the offices or straight to RDCO and RDCO reviews last (Table 7.2-6). Cites SRS v3, SDD v3 and STD 3.0 as re-pinned to `f48edb0c` (IR-1416). Records the team's decision of 11 December 2026 that version 3 is the final set, and who wrote which document. Budget unchanged. New file `docs/SPMP-v3.md`; version 2.1 stays as it was (IR-1368) | 2.1, 10 December 2026 |
| 3.0 | 13 December 2026 | Preface; 1.1.1; 2 (R8, R14); 5.2.2; 5.3.6, 5.3.7, 5.3.8; 6.2; 6.4; 7.2 (Tables 7.2-1, 7.2-2, new 7.2-7); Index | Results recorded after the text of 11 December, still version 3.0 and still the system at `f48edb0c`: STD 3.0's manual run on the pin (244 of 247 cases pass), the load tests of 11 December (IR-95), the final user evaluation of 11 December with its SUS score, and Ask IRIS's latest answer-quality run in place of an earlier one (IR-1420). Budget unchanged (IR-1368) | 3.0, 11 December 2026 |

---

**Preface**

**What this document is.** A Software Project Management Plan (SPMP) says who does a project, what work they do, when, with what resources, and how the work is controlled. Version 1.0 recorded the plan as it stood on 26 May 2026. This version records **what was actually done**, up to the cut-off below, and reports how the system was validated.

**Why the two differ.** In the second semester the team changed how it worked: it moved from Scrum sprints to a pull-based Kanban board in Jira, made Architecture Decision Records (ADRs) the authority for requirements and design, and replaced most of the planned technologies. Clause 1.2 lists every change with its date and source.

**Cut-off.** Version 2.0's facts are as of **5 December 2026**: Jira and Git as read that day, and the validation form as read that day, its last response being from 4 December 2026. The counts of issues, commits and pull requests (Tables 4.3-2 and 5.3-1, clause 5.1.1) and the spending (clause 5.2.4) stay as of that day. **Version 2.1** added the work done after the validation, up to commit `78c45730` (9 December 2026). **Version 3.0** extends it to commit `f48edb0c` (11 December 2026), the pin of SRS v3, SDD v3 and STD 3.0, and reports the companion documents and the Jira issues named in clause 7.2 as read on **11 December 2026**, except the test results, load tests, final user evaluation and answer-quality run in clause 7.2, and IR-1416's status, which are as of **13 December 2026**.

**Sources.** Every statement comes from a dated record: an ADR, a merged pull request, a commit, a Jira issue, the validation form, or the team's own account where no record exists. Where a fact comes only from a team member's account, the text says whose and when. Where nothing records something the template asks for, the clause says **"Not recorded"** and why.

**Companion documents.** The system as validated is specified in SRS v2 and SDD v2, fixed at commit `93bf89f4` (1 December 2026), and tested in STD 2.0. The system as built after the validation is specified in SRS v3 and SDD v3 and tested in STD 3.0, all three pinned to commit `f48edb0c` (11 December 2026, IR-1416; until that day the pin was `78c45730`). With this plan, the requirements inventory and the traceability matrix, they are the final set (clause 7.3).

**Audience.** The thesis adviser, panel and Software Engineering 2 evaluators, the project team, and the CIT-U offices named in clause 4.1.

**Authority.** This is a thesis deliverable. It is not an engineering authority: the ADRs in `docs/adr/` are.

**Privacy.** The validation is reported by role and in totals only. No respondent is named or identified.

---

**Table of Contents**

- Signature Page
- Change History
- Preface
- 1. Overview
  - 1.1 Project Summary
    - 1.1.1 Purpose, Scope and Objectives
    - 1.1.2 Assumptions and Constraints
    - 1.1.3 Project Deliverables
    - 1.1.4 Schedule and Budget Summary
  - 1.2 Evolution of Plan
- 2. References
- 3. Definitions
- 4. Project Organization
  - 4.1 External Structure
  - 4.2 Internal Structure
  - 4.3 Roles and Responsibilities
- 5. Managerial Process Plans
  - 5.1 Start-up Plan
    - 5.1.1 Estimation Plan
    - 5.1.2 Staffing Plan
    - 5.1.3 Resource Acquisition Plan
    - 5.1.4 Project Staff Training Plan
  - 5.2 Work Plan
    - 5.2.1 Work Activities
    - 5.2.2 Schedule Allocation
    - 5.2.3 Resource Allocation
    - 5.2.4 Budget Allocation
  - 5.3 Control Plan
    - 5.3.1 Requirements Control Plan
    - 5.3.2 Schedule Control Plan
    - 5.3.3 Budget Control Plan
    - 5.3.4 Quality Control Plan
    - 5.3.5 Reporting Plan
    - 5.3.6 Metrics Collection Plan
    - 5.3.7 Risk Management Plan
    - 5.3.8 Project Closeout Plan
- 6. Technical Process Plans
  - 6.1 Process Model
  - 6.2 Methods, Tools, and Techniques
  - 6.3 Infrastructure Plan
  - 6.4 Product Acceptance Plan
- 7. Supporting Process Plans
  - 7.1 Configuration Management Plan
  - 7.2 Verification and Validation Plan
  - 7.3 Documentation Plan
  - 7.4 Quality Assurance Plan
  - 7.5 Reviews and Audits
  - 7.6 Problem Resolution Plan
  - 7.7 Subcontractor Management Plan
  - 7.8 Process Improvement Plan
- 8. Additional Plans
- 9. Plan Annexes
  - Annex A: Conformance to IEEE Std 1058-1998
  - Annex B: Version 1.0's Open Items
- 10. Index

**List of Figures**

- Figure 4.1-1: External structure, as carried out
- Figure 4.2-1: Internal structure, as carried out
- Figure 5.2-1: Work breakdown, as carried out
- Figure 5.2-2: Actual timeline
- Figure 6.1-1: Process model, as carried out

**List of Tables**

- Table 1.1-1: Objectives and what happened
- Table 1.1-2: Project deliverables
- Table 1.2-1: How the plan changed
- Table 3-1: Definitions and acronyms
- Table 4.3-1: Role and responsibilities
- Table 4.3-2: Jira activity by member
- Table 5.2-1: Work breakdown, as carried out
- Table 5.2-2: Dated events
- Table 5.2-3: Version 1.0's milestones and what happened
- Table 5.2-4: Spending to 5 December 2026
- Table 5.2-5: AI credits by activity
- Table 5.3-1: Board states
- Table 5.3-2: Quality gates, as carried out
- Table 5.3-3: CI checks
- Table 5.3-4: Metrics, as collected
- Table 6.2-1: Technologies, planned and used
- Table 6.4-1: Version 1.0's acceptance criteria and what happened
- Table 7.2-1: Test results, STD 2.0 and STD 3.0
- Table 7.2-2: Validation planned and done
- Table 7.2-3: Validation form, all respondents
- Table 7.2-4: Validation form, role-specific items
- Table 7.2-5: Work done after the validation, 6 to 9 December 2026
- Table 7.2-6: Work done on 10 and 11 December 2026
- Table 7.2-7: Final user evaluation
- Table 7.3-1: Documents produced

---

# 1. Overview

## 1.1 Project Summary

### 1.1.1 Purpose, Scope and Objectives

**Purpose.** As planned: to deliver IRIS, a web system for submitting, reviewing, approving, publishing and searching CIT-U's research and intellectual-property (IP) records, with AI services that answer from the university's own papers and cite them.

**Scope as delivered.** The minimum viable product (MVP) that was validated, described in SRS v2 at `93bf89f4`:

- three record types with their own review routes: a Proposal is decided by its Adviser; a Thesis/Research or Project goes from the Adviser to RDCO, which may ask ITSO, IERC, KTTO and TBI to review in parallel, and only RDCO publishes (ADR-032, ADR-047, ADR-068). *As built at `f48edb0c`, the route changed (ADR-078, below);*
- **clearance-aware resubmission**: when one reviewer asks for changes, only that reviewer's clearance resets (ADR-003). This and the AI retrieval below are the thesis contributions (ADR-013, amended 4 September 2026);
- extraction, indexing and Ask IRIS, which answers questions about the library with citations to pages the reader may read;
- discovery, reading and a private reader library;
- role-based access, consent, malware scanning of uploads, an audit log, and a responsive interface.

After the validation, from 6 to 9 December 2026, the team added dark mode, guided tours for every role, record types and Areas that RDCO maintains, templates on document requests, "Also published in", IP document status set by ITSO, research performance for the System Admin, and smaller changes. On 10 and 11 December 2026 the team changed the review route (ADR-078, accepted 11 December 2026): **the Adviser sends a Thesis/Research or Project to the offices it needs (ITSO, IERC, KTTO) or straight to RDCO; RDCO reviews last, its turn opening once every office has cleared; and an office finishes only by clearing or asking for changes, no longer recording findings.** Clearance-aware resubmission is unchanged: when one office asks for changes, only its clearance resets. Smaller changes followed (Table 7.2-6). SRS v3 describes the system with all of them, at `f48edb0c` (clause 7.2, Tables 7.2-5 and 7.2-6).

**Dropped from the plan.** The KPI dashboard (Module 7) was cut by ADR-001 on 1 September 2026; queues and RDCO's workflow analytics cover its purpose. PIN-gated access and the file-storage modules were also cut (SRS v2, Appendix B).

Table 1.1-1: Objectives and what happened

| # | Objective (proposal) | What happened |
| :---: | --- | --- |
| 1 | Support at least 100 concurrent users | Met in part. On 11 December 2026 Apache JMeter ran 100 users for 15 minutes on the deployed site: 22,012 requests, none failed, 0.95 s on average. They only read pages; submitting, reviewing, uploading and Ask IRIS were not load tested (clause 7.2) |
| 2 | A retrieval-based AI module | Built. It runs on cloud services, not locally (clause 1.2). Retrieval quality is measured on a proxy corpus, never on CIT-U research (clause 7.2) |
| 3 | Role-based access and security in line with RA 10173 | Built. Data residency changed: everything is stored on one cloud server (clause 1.2) |
| 4 | Evaluate performance and user acceptance | 33 responses: 31 to a validation form and 2 oral, from the SE2 professor as RDCO and as an Adviser (clause 7.2). A final user evaluation on 11 December 2026 (25 responses) gave a mean System Usability Scale score of 78.3 (Table 7.2-7). The Technology Acceptance Model was not administered. After the validation form, the team built what the validation asked for in part, from 6 to 11 December 2026 (Tables 7.2-5, 7.2-6) |

**Statement of requirements.** SRS v2 for the system as validated; SRS v3 (IR-1366) for the system as built after the validation. For engineering, the ADRs.

### 1.1.2 Assumptions and Constraints

What happened to version 1.0's assumptions and constraints:

| Item in version 1.0 | What happened | Source |
| --- | --- | --- |
| Existing CIT-U servers host the system | Not used. Production is one AWS EC2 instance, made on 11 November 2026 | IR-1013; ADR-010 amendment, proposed 23 November 2026, awaiting approval |
| Raw files, records and audit logs stay on-premise | Not met. Everything is stored on the EC2 instance in one AWS region | ADR-010 amendment |
| Cloud AI on anonymized text only | Changed: a paper's text reaches cloud services only after it is published, a person has released its embargo, and its owner has consented | ADR-052, ADR-054 |
| Refactor the IPAMS code | Not done. IRIS was built as a new codebase; the first commit is from 19 May 2026 | Git history |
| Review order provisional | Settled: adviser-first review, RDCO routes and decides; changed on 11 December 2026 so that the Adviser routes and RDCO reviews last | ADR-032, ADR-047, ADR-078 |
| 28 weeks, two-week sprints | Ran from May to December 2026, with a gap in June to August (clause 5.2.2), without sprints (clause 6.1) | Git, Jira, SDLC §11 |
| Budget: hardware and hours only | US$46.58 paid for cloud services to 5 December 2026 (clause 5.2.4) | AWS invoice; team's credit statement |

### 1.1.3 Project Deliverables

Table 1.1-2: Project deliverables

| Deliverable | State on 11 December 2026 | Where |
| --- | --- | --- |
| SRS | v1 (24 May 2026). v2: merged 28 November 2026 at `2d8d4e4a` (PR #1039), re-fixed 10 December 2026 at `93bf89f4`, the last commit before any work from the validation (PR #1085). v3: merged 5 December 2026 (PR #1054) and amended 6 December 2026 (PR #1056), then rewritten as built at `78c45730` (IR-1366, PR #1087), then re-pinned to `f48edb0c` for ADR-078 (IR-1416, PR #1108) | `docs/SRS.md`, `docs/SRS-v2.md`, `docs/SRS-v3.md` |
| SDD | Same as the SRS | `docs/SDD.md`, `docs/SDD-v2.md`, `docs/SDD-v3.md` |
| SPMP | v1.0, merged 5 December 2026 (PR #1044); 2.0, merged 6 December 2026 (PR #1058); 2.1, merged 10 December 2026 (PR #1089); this version, 3.0, the final (IR-1368) | `docs/SPMP.md`, `docs/SPMP-v2.md`, `docs/SPMP-v3.md` |
| STD | 2.0: merged 6 December 2026 (PR #1053), re-fixed 10 December 2026 at `93bf89f4` (PR #1086). 3.0: merged 6 December 2026 (PR #1057), then rewritten for SRS v3 at `78c45730` (IR-1367, PR #1088), then re-pinned to `f48edb0c` (IR-1416, PR #1110) | `docs/STD-v2.md`, `docs/STD-v3.md` |
| Requirements inventory and traceability matrix | For SRS v2 and SRS v3, merged 10 December 2026 (IR-1402, PR #1094); the v3 pair is regenerated for the re-pinned SRS v3 | `docs/REQ-INVENTORY-v2.md`, `docs/REQ-INVENTORY-v3.md`, `docs/RTM-v2.md`, `docs/RTM-v3.md` |
| Test results | The Functional, Integration/System/Regression and Performance Testing reports, written by Zozobrado from STD 3.0 | Not in this repository at the cut-off |
| Research Paper | Not tracked in this repository | – |
| IRIS web application | On `main`; deployed to the demonstration server | GitHub `moisturicer/IRIS` |
| Validation results | Validation form, 23 November to 4 December 2026 | Clause 7.2 |

Delivery is by merge to `main` in the GitHub repository. Delivery dates for the documents were set by the course and are **not recorded** in the project's sources.

### 1.1.4 Schedule and Budget Summary

**Schedule.** The first commit is from 19 May 2026. Version 2.0's cut-off is 5 December 2026; the work after the validation ran to commit `f48edb0c` on 11 December 2026, the final pin. Most of the work was done from September to November 2026 (clause 5.2.2).

**Budget.** No budget was set. US$46.58 was paid up to the cut-off: US$29.09 for the AWS server in November 2026 and US$17.49 for AI model credits (clause 5.2.4).

## 1.2 Evolution of Plan

Table 1.2-1: How the plan changed

| Area | Version 1.0 (26 May 2026) | As carried out | When and source |
| --- | --- | --- | --- |
| Process | Scrum, two-week sprints | Pull-based Kanban in Jira; no sprints | 1 September 2026, SDLC §11 |
| Requirements authority | The SRS | The ADRs; SRS and SDD frozen as thesis deliverables | 1–3 September 2026, ADR-001, CLAUDE.md |
| Work tracking | GitHub Issues | Jira project IR (first issue IR-50, 31 August 2026) | Jira |
| Vector database | Qdrant, self-hosted | pgvector inside PostgreSQL | 1 September 2026, ADR-007 |
| Retrieval pipeline | LangChain | No orchestration framework | 1 September 2026, ADR-006 |
| Embedding and reranking | sentence-transformers or OpenAI; Cohere | Voyage | 2 September 2026, ADR-015 |
| AI's place in the thesis | Supporting | Thesis-critical | 4 September 2026, ADR-013 amendment |
| Extraction | OpenDataLoader, PyMuPDF, Tesseract | Docling (4 September), then LlamaParse (2 November), then Unstructured | ADR-016, ADR-056, ADR-067 (13 November 2026) |
| Language model | GPT-4.1-mini | An OpenAI-compatible endpoint through OpenRouter, run by a dedicated AI runtime | ADR-036 (proposed), ADR-049 (accepted 4 November 2026) |
| Review route | One chain to RDCO | Adviser-first; RDCO routed to offices in parallel and decided at any time, TBI a specialist office (to 10 December 2026). Since 11 December 2026 the Adviser sends to the offices or straight to RDCO, and RDCO reviews last, once every office has cleared | ADR-018, ADR-032, ADR-047, ADR-068; ADR-078 (accepted 11 December 2026) |
| KPI dashboard | Module 7, Phase 2 | Cut | 1 September 2026, ADR-001 |
| Hosting | CIT-U on-premise server | One AWS EC2 instance; Caddy for TLS | ADR-057; IR-1013 (11 November 2026); ADR-010 amendment, proposed |
| Upload safety | File type and size checks | Malware scanning with ClamAV | ADR-074 (19 November 2026) |
| Response to the validation | Not planned (version 1.0 ends before the validation) | Version 2.0 planned two changes (6 December 2026). Dark mode was built; the Advisers' standing list of required documents was not, and a template on a document request was built in its place. Twelve other items were built, some asked for in the validation and some not. More followed on 10 and 11 December, among them the review route above | 7 to 11 December 2026; clause 7.2, Tables 7.2-5, 7.2-6; SRS v3 §2.6 |
| Final documents | Not planned | Version 3 of the SRS, SDD, STD and SPMP is the final set, from the end of version 2 (`93bf89f4`) to the last commit, pinned at `f48edb0c`. Decided by the team on 11 December 2026; no version 4 | The team's account, 11 December 2026 (Ashlee Sean Abac) |

**Control of this plan.** As for every document: a branch, a pull request, review, then merge to `main` (SDLC §10). Version 1.0 is not edited; a change of the plan is a new version.

---

# 2. References

| Label | Document | Date | Where |
| :---: | --- | --- | --- |
| R1 | *Software Project Management Plan for I.R.I.S.*, version 1.0 | 1 December 2026 | `docs/SPMP.md` |
| R2 | *Software Requirements Specification* and *Software Design Description* for I.R.I.S., version 2 (at `93bf89f4`) and version 3 (at `f48edb0c`) | 11 December 2026 | `docs/SRS-v2.md`, `docs/SDD-v2.md` (IR-1275); `docs/SRS-v3.md`, `docs/SDD-v3.md` (IR-1366) |
| R3 | *Software Test Document* for I.R.I.S., versions 2.0 and 3.0 (3.0 at `f48edb0c`) | 11 December 2026 | `docs/STD-v2.md` (IR-1358); `docs/STD-v3.md` (IR-1367) |
| R4 | Architecture Decision Records ADR-001 to ADR-078 | 1 September to 11 December 2026 | `docs/adr/` |
| R5 | *SDLC — How work moves from intent to production* | First committed 1 September 2026 | `docs/engineering/SDLC.md` |
| R6 | *Definition of Done* | First committed 6 September 2026 | `docs/engineering/DEFINITION_OF_DONE.md` |
| R7 | Requirements traceability matrix | Current | `docs/testing/TRACEABILITY.md` |
| R8 | Jira project IR | Read 5 December 2026; the issues of Table 7.2-5 read 10 December 2026, those of Table 7.2-6 and clause 7.2 read 11 December 2026; IR-1416 read 13 December 2026 | `citiris.atlassian.net` |
| R9 | Git history and pull requests of `moisturicer/IRIS` | Read 5 December 2026; 6 to 9 December read 10 December 2026, 10 and 11 December read 11 December 2026 | GitHub |
| R10 | *IRIS MVP Validation Form* (responses) | 23 November to 4 December 2026; read 5 December 2026 | Team's Google Drive; not published |
| R11 | Oral feedback of the SE2 professor (RDCO) at the presentation | 1 December 2026 | Team's notes |
| R12 | IEEE Std 1058-1998, *IEEE Standard for Software Project Management Plans* | 1998; superseded | <https://standards.ieee.org/ieee/1058/1542> |
| R13 | ISO/IEC/IEEE 16326:2019, *Systems and software engineering – Life cycle processes – Project management* | 2019; active | <https://standards.ieee.org/ieee/16326/6769/> |
| R14 | *Final User Evaluation* form (first 25 responses) | 11 December 2026 | Team's Google Drive; not published |

Version 1.0's references R1 to R16 still apply to the original plan.

---

# 3. Definitions

Version 1.0's definitions apply. Added:

Table 3-1: Definitions and acronyms

| Term | Meaning |
| --- | --- |
| ADR | Architecture Decision Record: a short document that records one decision, its reasons and its status |
| AI runtime | The separate service that answers Ask IRIS questions (ADR-049) |
| Ask IRIS | The question-answering feature, with citations |
| CI | Continuous integration: checks that run automatically on each change |
| Definition of Done and gates | The conditions an item must meet before it is Done (R6) |
| EC2 | Amazon Elastic Compute Cloud: a rented virtual server |
| Epic | A large body of work in Jira, made of smaller issues |
| Kanban (pull-based) | Work waits unassigned on a board; a person who starts an item assigns it to themselves |
| Likert item | A statement rated from 1 (strongly disagree) to 5 (strongly agree) |
| MVP | Minimum viable product |
| Pull request (PR) | A proposed change that is checked, and asked to be reviewed, before it is merged |
| Validation form | The *IRIS MVP Validation Form*, a questionnaire to users (clause 7.2) |

---

# 4. Project Organization

## 4.1 External Structure

![Figure 4.1-1](diagrams/spmp-v2/png/SPMP2-1-external-structure.png)
*Figure 4.1-1: External structure, as carried out*

What changed from version 1.0:

- **RDCO.** The SE2 professor also acts as RDCO and as an Adviser, and gave the project feedback in both roles (clause 7.2).
- **TBI** is a specialist office for commercialization (ADR-068).
- **Service providers.** IRIS pays for or uses Amazon Web Services (the server), OpenRouter (language models), Voyage (embedding and reranking) and Unstructured (extraction). They are services bought, not subcontractors (clause 7.7).
- **CIT-U IT Administration** hosts nothing: the server is rented (clause 1.2).

## 4.2 Internal Structure

![Figure 4.2-1](diagrams/spmp-v2/png/SPMP2-2-internal-structure.png)
*Figure 4.2-1: Internal structure, as carried out*

The team organized work by **Jira epics**, each with an owner, not by Scrum roles. Anyone could pull any item (SDLC §11). Epic owners as recorded in Jira:

- **Zozobrado:** Backend (IR-671), Deployment (IR-805, "Owner: Hermoine Zozobrado, as CI/CD owner"), MVP Validation (IR-55) and Commercialization (IR-808). She also made several decisions as project owner (ADR-068, ADR-074).
- **Revalde:** RAG / AI Pipeline (IR-146) and SWE2 Documentation Deliverables (IR-1066). He decided the AI runtime (ADR-049) and the extractor (ADR-067).
- **Adolfo:** Frontend (IR-518) and Frontend UI/UX Redesign (IR-920). She set up the first epics and the Jira and Git convention in September 2026 (IR-52 to IR-54, IR-105).
- **Abac:** QA & Security (IR-687).

**Approval.** The Definition of Done asks for a review by someone other than the author, and an item is Done only with a human reviewer's approval recorded (R6 §3–4). **Merging did not wait for that review.** Of the pull requests merged by 5 December 2026 (1,029, as read on 10 December 2026), 49 have a review recorded on GitHub, and 936 were merged by their own authors once CI passed. None of the 26 pull requests of 7 to 9 December 2026 has a recorded review (Table 7.2-5), nor any of the 18 of 10 and 11 December up to the pin (Table 7.2-6). ADR-078 records its approval by Ashlee Sean Abac, relayed by Zozobrado, when PR #1106 merged; GitHub records no review on that pull request. Any review given outside GitHub is not recorded. *Version 2.0 said that every pull request was reviewed by another member; the GitHub record does not support that, and version 2.1 corrects it.*

## 4.3 Roles and Responsibilities

Table 4.3-1: Role and responsibilities

| Team member | Role & responsibilities: SEM 1 (planned, version 1.0) | SEM 2 (as carried out) |
| --- | --- | --- |
| Abac, Ashlee Sean B. | Security and QA Engineer | **QA and security:** QA & Security epic (IR-687), network security and load balancing. **Final documents:** SRS, SDD and SPMP, the requirements inventory and the traceability matrix; the guided tours (IR-1385) |
| Adolfo, Lee Jasmin R. | Frontend Engineer, Scrum Master | **Frontend:** Frontend and UI/UX Redesign epics. Set up the first epics and the Jira and Git convention (September 2026). Scrum Master: see below |
| Revalde, Jive Tyler I. | AI and RAG Engineer | **AI and RAG:** RAG / AI Pipeline epic, AI runtime owner (ADR-049). **Coordination:** owner of the SWE2 Documentation epic; reported the most Jira issues (Table 4.3-2) |
| Zozobrado, Hermoine Joyce J. | Backend, Systems and DevOps Engineer, Product Owner; led deployment, logging and monitoring | **Backend and DevOps:** Backend epic; the review route of ADR-078 (IR-1413); **final documents:** STD 3.0 and the three test-result reports, and the re-pin of the SRS and SDD to `f48edb0c` (IR-1416). Owner of the Deployment epic and its work (the EC2 template, cost guards, log rotation, deploy script and AI-schema step: IR-1013, IR-1015, IR-1017, IR-1018, IR-1320, all November 2026). Project owner in ADR-074 |

**Deployment lead.** Jira records Zozobrado as owner of the Deployment epic (IR-805, 1 November 2026) and assignee of every deployment task: Zozobrado is the team's DevOps engineer.

**Document owners, 11 December 2026.** By the team's account of that day (Ashlee Sean Abac), Zozobrado writes STD 3.0 and the three test-result reports, and Abac the SRS, SDD and SPMP, the requirements inventory and the traceability matrix. Jira still assigns IR-1358 and IR-1367, the STD tickets, to Abac.

**Scrum Master.** The team stopped running sprints on 1 September 2026 (SDLC §11), so the role had no formal holder after that. Ashlee Sean Abac's account, given on 1 December 2026, is that Revalde did the coordinating work more than Adolfo. Jira shows Revalde reported the most issues (500 of 1,246) and owns the documentation epic. Adolfo set up the board and its first epics in September.

Table 4.3-2: Jira activity by member, 5 December 2026

| Member | Issues assigned | Issues reported |
| --- | ---: | ---: |
| Abac | 132 | 134 |
| Adolfo | 509 | 441 |
| Revalde | 433 | 500 |
| Zozobrado | 171 | 171 |
| Unassigned | 1 | – |
| **Total** | **1,246** | **1,246** |

Counts of issues are not a measure of effort: issues differ greatly in size.

---

# 5. Managerial Process Plans

## 5.1 Start-up Plan

### 5.1.1 Estimation Plan

The April estimate of 658 hours was not tracked or revised. No hours were logged in Jira, and no issue has a story-point estimate.

**Actual effort: Not recorded.** Activity is shown instead: 2,343 commits (merges excluded) and 1,028 merged pull requests up to 5 December 2026, and the Jira counts in Table 4.3-2.

### 5.1.2 Staffing Plan

The same four members worked throughout. No one joined or left.

### 5.1.3 Resource Acquisition Plan

Resources were acquired as they were needed, by the member owning the work:

| Resource | How it was obtained | When |
| --- | --- | --- |
| GitHub repository and Actions | Free; repository `moisturicer/IRIS` | 19 May 2026 |
| Jira | Atlassian site `citiris` | By 31 August 2026 |
| Server | AWS EC2, by CloudFormation template (IR-1013) | 11 November 2026 |
| Domain name | DuckDNS | Not recorded |
| Language models | OpenRouter account | Not recorded |
| Embedding and reranking | Voyage account | Not recorded |
| Extraction | Unstructured account | Not recorded |

### 5.1.4 Project Staff Training Plan

**No formal training took place.** The members learned the tools as they used them. Written guides took the place of training: `docs/engineering/DEVELOPMENT.md` for local setup, `CLAUDE.md` for working rules, and the ADRs.

## 5.2 Work Plan

### 5.2.1 Work Activities

Work was broken down by Jira epics, not by the planned WBS.

![Figure 5.2-1](diagrams/spmp-v2/png/SPMP2-3-wbs.png)
*Figure 5.2-1: Work breakdown, as carried out*

Table 5.2-1: Work breakdown, as carried out

| Area | Epics (owner) |
| --- | --- |
| Platform and security | S2 Epic A: Platform Stability and Security, IR-52 (Adolfo); QA & Security, IR-687 (Abac) |
| Workflow and backend | S2 Epic B: Workflow and Thesis Contribution, IR-53 (Adolfo); Backend, IR-671 (Zozobrado) |
| AI | S2 Epic F: RAG / AI Pipeline, IR-146 (Revalde) |
| Frontend | Frontend, IR-518; Frontend UI/UX Redesign, IR-920 (Adolfo) |
| Delivery | S2 Epic C: Engineering Practice and Delivery, IR-54 (Adolfo); Core application completion, IR-629 (Adolfo); Deployment, IR-805 (Zozobrado) |
| Validation and documents | S2 Epic D: MVP Validation and Research Evaluation, IR-55 (Zozobrado); SWE2 Documentation Deliverables, IR-1066 (Revalde) |
| Commercialization | Commercialization and Sustainability, IR-808 (Zozobrado) |

*The grouping into areas is this document's; the epics and owners are Jira's.* Two epic-type issues are left out: IR-807, a placeholder named "Unassigned", and IR-1345, a single feature filed as an epic.

### 5.2.2 Schedule Allocation

![Figure 5.2-2](diagrams/spmp-v2/png/SPMP2-4-timeline.png)
*Figure 5.2-2: Actual timeline, to 9 December 2026 (version 2.1's figure; the events of 10 and 11 December are in Table 5.2-2)*

Table 5.2-2: Dated events

| Date | Event | Source |
| --- | --- | --- |
| March 2026 | Software Project Proposal | Proposal |
| 7 April 2026 | Project Planning document (version 1.0's schedule) | Planning PDF |
| 19 May 2026 | First commit | Git |
| 22 May 2026 | First pull request merged (#1) | GitHub |
| 23–24 May 2026 | Engineering documents; SRS 1.0 and SDD 1.0 | Git; PDFs |
| 5 June 2026 | Tag `v0.1.0` | Git |
| June–August 2026 | Little activity: 12 commits in June and 3 in August | Git |
| 31 August–1 September 2026 | Jira project starts (IR-50); ADR-001 to ADR-011; SDLC with Kanban; CI | Jira, Git |
| 4 September 2026 | AI retrieval made thesis-critical | ADR-013 |
| 1 November 2026 | Deployment epic; browser journey tests (core journeys) | IR-805; Git |
| 11 November 2026 | Demonstration server on AWS EC2 | IR-1013 |
| 23 November 2026 | Validation form opens | R10 |
| 28 November 2026 | SRS v2 and SDD v2 merged | PR #1039 |
| 1 December 2026 | Presentation of the current version | R11 |
| 4 December 2026 | Last validation response | R10 |
| 5 December 2026 | SPMP v1.0 merged; cut-off of version 2.0 | PR #1044 |
| 6 December 2026 | SRS/SDD v3 amended, STD 2.0 and the first text of STD 3.0 merged; SPMP 2.0 merged with a plan of two changes | PRs #1053 to #1058 |
| 7 December 2026 | Dark mode merged (IR-1371 to IR-1378) | PRs #1059 to #1066 |
| 8 December 2026 | Sixteen pull requests of work after the validation merged: tours for every role, record types, Areas, request templates, "Also published in" and others | PRs #1067 to #1083, except #1072 (Table 7.2-5) |
| 9 December 2026 | Ask IRIS opens at the latest answer (PR #1072); IP document status merged, commit `78c45730`: the fix point of SRS/SDD v3 and STD 3.0; STD 3.0's manual cases run on the deployed site (log L-12) | PR #1084; STD 3.0 |
| 10 December 2026 | SRS/SDD v2 and STD 2.0 re-fixed at `93bf89f4`; version 2.1 of this plan; requirements inventory and traceability matrix (IR-1402); 14 pull requests of further work (IR-1398 to IR-1412); ADR-078 proposed by Zozobrado | PRs #1085 to #1104 |
| 11 December 2026 | ADR-078's review route merged (IR-1413, PRs #1105 and #1106, 01:38) and accepted; README updated, commit `f48edb0c`: the final pin of SRS v3, SDD v3 and STD 3.0. The team decides that version 3 is the final document set. STD 3.0 re-pinned (PR #1110); a sign-up fix after the pin (IR-1417, PR #1109). STD 3.0's manual cases run on the pin (log L-13); load tests with 100 users and of concurrent writes (IR-95); final user evaluation, 25 responses counted | PRs #1105 to #1120; R14 |

**Commits by month** (merges excluded): May 32, June 12, August 3, September 318, October 498, November 1,465, December (to 5th) 15. From `93bf89f4` to `78c45730` (1 to 9 December 2026), 84 commits, merges excluded, in 33 merged pull requests: 7 for documents (5 and 6 December) and 26 for the work after the validation (7 to 9 December). From `78c45730` to `f48edb0c` (10 and 11 December 2026), 48 commits, merges excluded, in 18 merged pull requests (#1090 to #1107): 13 by Zozobrado, 16 by Adolfo and 19 by Abac.

Table 5.2-3: Version 1.0's milestones and what happened

| Milestone | Planned | What happened |
| --- | --- | --- |
| M0 – Engineering baseline | Week 0–1 | Done 23 May 2026: engineering documents, local stack |
| M1 – Authentication | Week 2–4 | Built; the authentication requirements are tracked in the traceability matrix |
| M2 – Disclosure MVP | Week 5–8 | Built as submission with versions (ADR-058) |
| M3 – Workflow alpha | After the workflow specification | Built: ADR-003, ADR-032, ADR-047 |
| M4 – AI beta | Not dated | Built: Ask IRIS on the AI runtime (ADR-049) |
| M5 – Acceptance testing | Not dated | Replaced by the validation form (clause 7.2); no signed acceptance |
| M6 – Production | Not dated | A demonstration server on EC2 (11 November 2026), not a production service for CIT-U |

**Critical path: Not recorded.** No schedule network was kept.

### 5.2.3 Resource Allocation

Work was allocated by pulling: each member took the next item from the board in their area (SDLC §11). There was no allocation table.

### 5.2.4 Budget Allocation

No budget was set, so this clause reports what was spent. The figures are those the team supplied on 5 December 2026, from the AWS invoice and from the team's statement of AI credit top-ups.

Table 5.2-4: Spending to 5 December 2026

| Item | Period | Paid (US$) | Source |
| --- | --- | ---: | --- |
| AWS, EC2 server (charges 23.52, VAT 2.82) | 1–30 November 2026 | 26.34 | AWS invoice |
| AWS, Virtual Private Cloud (charges 2.45, VAT 0.30) | 1–30 November 2026 | 2.75 | AWS invoice |
| AWS, other services (S3, CloudFormation, SNS, CloudWatch, Data Transfer, Glue) | 1–30 November 2026 | 0.00 | AWS invoice |
| **AWS subtotal** | | **29.09** | |
| AI model credits: three US$5 top-ups at US$5.83 each, fees included | Not stated | 17.49 | Team's statement |
| **Total paid** | | **46.58** | |

The AI credits were used as follows. The team's statement spreads the top-up fees (US$2.49) across the activities in proportion to cost, at US$1 = ₱64.13.

Table 5.2-5: AI credits by activity

| Activity | Credit used (US$) | Paid (US$) | Paid (₱) |
| --- | ---: | ---: | ---: |
| Sonnet figure-transcription jobs that ran away (IR-1054) | 7.00 | 8.16 | 523 |
| Nine answer-quality evaluation runs | 4.26 | 4.97 | 319 |
| Not tied to any recorded run | 2.00 | 2.33 | 150 |
| Five capacity bursts (IR-1007, IR-1012) | 1.34 | 1.56 | 100 |
| First paid smoke tests (IR-889) | 0.09 | 0.10 | 7 |
| **Spent** | **14.69** | **17.13** | **1,098** |
| Unused credit | 0.31 | 0.36 | 23 |
| **Total paid** | **15.00** | **17.49** | **1,122** |

Rows may not add to the totals exactly because of rounding. **Not included:** AWS charges for December 2026, not yet billed at the cut-off; and any other service. No spending was reported for Voyage or Unstructured. Who paid each amount is not recorded here.

## 5.3 Control Plan

### 5.3.1 Requirements Control Plan

- Requirements and design changes are made by **writing or amending an ADR**. The SRS and SDD were frozen on 3 September 2026 and are rewritten only as thesis deliverables (SRS v2, v3).
- Every item has a Jira issue, and its key names the branch, the commits and the pull request (SDLC §2–4).
- A change that implements or alters a requirement adds a traceability file, `docs/testing/traceability/IR-XXX.md`, and updates the matrix row (ADR-055).
- **Change control board: none.** An ADR is proposed in a pull request, and accepted by the team member who owns the area or by the team; each ADR records who decided.

### 5.3.2 Schedule Control Plan

Progress was followed on the Jira board, not against dates. Deadlines came from the course. **Comparison of planned and actual dates: Not recorded** during the project; this version makes it afterwards (Table 5.2-3).

### 5.3.3 Budget Control Plan

The server template includes an optional monthly budget alert, US$100 by default (IR-1015). Calls to paid AI services pass an admission check against limits that must be configured before any call is sent (ADR-041). The demonstration server has been kept stopped since 15 November 2026 to save cost and is started when needed. **Comparison of spending with a budget: Not possible**, because no budget was set. Against the limits that did exist: the November AWS bill, US$29.09, was below the alert's US$100 default, and the AI credits used, US$14.69, were below the US$30 development ceiling set on 4 November 2026 (IR-861). Almost half of that credit, US$7.00, went to figure-transcription jobs that ran away (Table 5.2-5).

### 5.3.4 Quality Control Plan

Table 5.3-1: Board states (Jira, 5 December 2026)

| State | Meaning | Issues |
| --- | --- | ---: |
| To Do | Ready, waiting to be pulled | 159 |
| In Progress | Someone is working on it | 19 |
| In Review | A pull request exists; waiting for review | 20 |
| Done | Met the Definition of Done | 999 |
| Deferred, Closed, Duplicate | Not done, for a stated reason | 49 |
| **Total** | | **1,246** |

Table 5.3-2: Quality gates, as carried out (R6)

| Gate | Conditions |
| --- | --- |
| Ready | Objective, scope, checkable acceptance criteria, dependencies and an ADR reference where needed |
| Entering review | Implementation complete; each criterion self-checked; a pull request; CI passing or explained |
| Review → Done | Independent review by another person against the acceptance criteria; human approval recorded |
| Done | Criteria met; CI passing on the merged result; reviewed and approved; merged; evidence recorded |

Table 5.3-3: CI checks, run on every pull request and push to `main`

| Check | What it shows |
| --- | --- |
| Backend tests, in four parts | The backend's behaviour, against PostgreSQL |
| Backend | Django configuration and migrations |
| Frontend | Type check, lint, build and the frontend tests |
| Frontend smoke | The built application loads in a browser |
| AI gateway | The AI services' tests |
| Docker Compose | The stack definition is valid |
| Server bootstrap | The server set-up and deploy scripts pass their checks |
| Malware scan (real ClamAV) | Uploads are scanned |
| Security | Secret scan, dependency audit and static security checks |

A separate workflow runs the browser journeys (core journeys) on a schedule.

### 5.3.5 Reporting Plan

Status was reported through the Jira board, pull requests, and the traceability matrix. Each ticket's evidence is in its traceability file. **Meetings and their minutes: Not recorded** in the project's sources.

### 5.3.6 Metrics Collection Plan

Table 5.3-4: Metrics, as collected

| Metric | Collected | Where |
| --- | --- | --- |
| Requirement status | Yes | Traceability matrix |
| Test results | Yes, every CI run | GitHub Actions; STD 2.0, STD 3.0 |
| Retrieval quality (recall@10) | Yes, on a proxy corpus of 40 arXiv papers | `docs/evaluation/runs/` |
| Issues by state | Yes | Jira |
| Concurrent users (NFR-P1) | Yes, once: 100 users on read-only requests, 11 December 2026 | `docs/testing/load/`; IR-95 |
| Usability (SUS, NFR-U1) | Yes, in the final user evaluation of 11 December 2026 | Clause 7.2, Table 7.2-7 |
| Answer quality of Ask IRIS | Yes, nine paid runs to 17 November 2026, on the same proxy corpus | `docs/evaluation/runs/` |
| User perception | Yes, by the validation form | Clause 7.2 |
| Effort | No | – |

### 5.3.7 Risk Management Plan

Risks were managed through ADRs, which record each decision's consequences and risks, and through a threat model (ADR-053). Version 1.0's risks ended as follows:

| Risk (version 1.0) | Outcome |
| --- | --- |
| Model hallucination | Ask IRIS cites pages, and answers without support are a distinct state (ADR-034, proposed). The latest paid comparison (IR-1196, 17 November 2026) answered 82.4% of 108 questions correctly against 36.1% on the earlier path. It still fails its bar on one of twelve families, F09 (long conversations), whose questions use a step since removed. The current model has not been measured |
| Performance degradation | Measured under load on 11 December 2026. No request failed, but the slowest 5% took 3.26 s or more, over NFR-P2's 2 s. The cause is not known (IR-95) |
| Low user adoption | Validation form: 24 of its 31 respondents would use IRIS for real submissions (clause 7.2) |
| Legacy code vulnerabilities | Avoided: IRIS is a new codebase |
| Document access leakage | One visibility rule applies everywhere, including AI retrieval (CLAUDE.md, IR-153) |
| Specification changes | Handled by ADRs |
| Small team | Documentation, traceability and review by another member |
| Late change to the thesis-critical route (new in 3.0) | ADR-078 changed the review route on 10 and 11 December 2026, the day before the final pin, with no review recorded on GitHub. Its tests ran in CI, and its manual cases passed on the pin on 11 December 2026 (STD 3.0, log L-13) |
| Documents behind the code (new in 3.0) | The v3 documents written at `78c45730` were stale within a day; they were re-pinned to `f48edb0c` (IR-1416). Anything merged after the pin, such as IR-1417, is outside them |

**Risk register.** The security risk register of May 2026 was removed from the repository on 31 August 2026; ADR-053's threat model took its place. Its entries are not reproduced in this public document.

### 5.3.8 Project Closeout Plan

Version 1.0 made closing the project depend on the acceptance criteria of clause 6.4 and on a TAM and SUS evaluation before handover. Neither was met in full: no acceptance was signed (clause 6.4), and TAM was not administered. SUS was, in the final user evaluation of 11 December 2026 (clause 7.2). How the project closes instead:

- **Final deliverables.** SRS v2, SDD v2 and STD 2.0 (the system as validated, at `93bf89f4`), SRS v3, SDD v3 and STD 3.0 (the system as built after the validation, at `f48edb0c`), the requirements inventory and traceability matrix, the test-result reports, and this SPMP, delivered by merge to `main`. The MVP was presented on 1 December 2026 and validated (clause 7.2).
- **Work after the validation.** Built from 7 to 11 December 2026 (Tables 7.2-5, 7.2-6). Still open on 11 December 2026: IR-1395, the System Admin's Sessions page, which has no route (To Do), and IR-1378, the dark-mode accessibility check, merged and In Review. 26 of the form's respondents agreed to a short final evaluation; it was held on 11 December 2026 (Table 7.2-7).
- **Demonstration server.** Stopped since 15 November 2026 and started when needed (clause 5.3.3). No backup exists (clause 6.3).
- **Archiving.** The repository, the Jira project and the documents remain the project's archive.
- **Staff reassignment, a post-mortem and a final report with lessons learned: Not recorded.** The Research Paper is not tracked in this repository.

---

# 6. Technical Process Plans

## 6.1 Process Model

![Figure 6.1-1](diagrams/spmp-v2/png/SPMP2-5-process-model.png)
*Figure 6.1-1: Process model, as carried out*

From 1 September 2026 the team worked in a **pull-based Kanban** (SDLC §11): no sprints, no planning ceremony. Items wait on the board unassigned; a member pulls one, assigns themselves and moves it to In Progress, and it reaches Done only through the gates in Table 5.3-2. Requirements and design are settled in ADRs before building. Before September, from May to June 2026, the team built the first version with GitHub pull requests and no tracker.

**Version 1.0's Scrum events** (sprint planning, daily standups, reviews and retrospectives) were not held as planned. **Records of meetings that were held: Not recorded.**

## 6.2 Methods, Tools, and Techniques

Table 6.2-1: Technologies, planned and used

| Area | Planned (version 1.0) | Used |
| --- | --- | --- |
| Backend | Django 5, Django REST Framework | Same; served by Gunicorn with Uvicorn workers |
| Frontend | React 18, TypeScript, Vite, Tailwind | Same, with Zustand, react-hook-form and zod (ADR-060) |
| Database | PostgreSQL 16 | PostgreSQL with pgvector |
| Vector search | Qdrant | pgvector (ADR-007) |
| Extraction | OpenDataLoader, PyMuPDF, Tesseract | Unstructured (ADR-067) |
| Embedding, reranking | sentence-transformers or OpenAI; Cohere | Voyage (ADR-015) |
| Language model | GPT-4.1-mini | OpenAI-compatible models through OpenRouter (ADR-036, ADR-049) |
| Background work | Celery and Redis | Same |
| Web server | NGINX | NGINX behind Caddy (ADR-057) |
| Upload scanning | None | ClamAV (ADR-074) |
| Deployment | Docker Compose on a CIT-U server | Docker Compose on AWS EC2 |
| Tracking | GitHub Issues | Jira |
| Tests | pytest-django, Playwright (planned), Vitest | pytest, Vitest with axe-core, Playwright |
| Load test | Apache JMeter | Apache JMeter 5.6.3, run on 11 December 2026 (IR-95) |

**AI assistance.** The team used AI coding assistants. Their output went through the same pull requests, CI and human review as any other change, and an AI review never counts as approval (R6 §3).

## 6.3 Infrastructure Plan

| Environment | As carried out |
| --- | --- |
| Local | Each member's machine, Docker Compose |
| CI | GitHub Actions |
| Demonstration server | One AWS EC2 instance (Ubuntu 24.04), Docker Compose, an encrypted disk, ports 80 and 443 only, reached by AWS Session Manager; updated with `scripts/deploy.sh` (ADR-010 amendment, IR-1013, IR-1018) |

**Backups.** Nothing in the deployment sets up a backup (ADR-010 amendment); IR-167 "Backups and a rehearsed restore" is still To Do.

## 6.4 Product Acceptance Plan

Version 1.0 planned acceptance testing by RDCO and KTTO, with results recorded per requirement and signed. What happened instead: the system was tested by the team (STD 2.0 and STD 3.0, clause 7.2), validated by its users through the validation form, and presented to the SE2 professor on 1 December 2026. **No acceptance test was held with RDCO or the offices, and no acceptance was signed.**

Table 6.4-1: Version 1.0's acceptance criteria and what happened

| Criterion in version 1.0 | What happened |
| --- | --- |
| All P0 requirements *Verified* in the traceability matrix | Not met as written: of the 59 requirements with test cases in STD 3.0, the matrix marks 45 VERIFIED; the other 14 are IMPLEMENTED or PARTIAL, in whole or in part. In testing, STD 2.0 passes 182 of 211 test cases at `93bf89f4` and leaves 29 manual cases not executed; STD 3.0 passes 244 of 247 at `f48edb0c`, fails none and leaves 3 manual cases not executed (Table 7.2-1) |
| NFR-S2, S3, S4 and S5 addressed | Not reported separately here; see STD 3.0 |
| No open Critical or High item in the security risk register | The register was replaced by ADR-053's threat model on 31 August 2026 (clause 5.3.7) |
| Role boundary tests pass | Not reported separately here; see STD 3.0 |
| Designated CIT-U stakeholders sign off the acceptance test | Not done. Replaced by the validation form and the SE2 professor's oral feedback (clause 7.2) |
| The runbook covers backup, restore and incident contact | Not met: no backup exists (IR-167 To Do, clause 6.3) |

**Formal agreement: Not recorded.** No acceptance criteria were signed by the team and CIT-U.

---

# 7. Supporting Process Plans

## 7.1 Configuration Management Plan

- **Identification.** One Git repository. Branches are named `<type>/IR-XXX-short-description`; commits use the Jira key as their scope (SDLC §2–3). Documents carry a version, and requirement documents are pinned to a commit.
- **Control.** Every change goes through a pull request with CI. Review by another person is asked for, but merging did not wait for it (clause 4.2). `main` is the only trunk.
- **Status accounting.** Jira, the traceability matrix and the Git history.
- **Release.** Deployment is by `scripts/deploy.sh`: pull, check, rebuild, wait for health (IR-1018). One tag exists, `v0.1.0` (5 June 2026).
- **Change control board: none**, as in clause 5.3.1.

## 7.2 Verification and Validation Plan

**Verification.** Testing is recorded in two Software Test Documents: STD 2.0, which tests SRS v2 at `93bf89f4` (the system as validated), and STD 3.0, which tests SRS v3 at `f48edb0c` (the system as built after the validation). Each test case's result is Pass, Fail or Not executed, and a case passes only when a log records it.

Table 7.2-1: Test results, STD 2.0 and STD 3.0

| | STD 2.0 | STD 3.0 |
| --- | ---: | ---: |
| Tests | SRS v2 at `93bf89f4` | SRS v3 at `f48edb0c` |
| Functional requirements with test cases | 41 of 41 | 47 of 47 |
| Test cases | 211 | 247 |
| Pass | 182 | 244 |
| Fail | 0 | 0 |
| Not executed | 29 (all manual) | 3 (all manual) |
| Manual cases | 29, not executed | 32: 27 Pass by log L-13, 2 Pass by log L-12, 3 Not executed |
| Test conditions | 452 (423 Pass, 0 Fail, 29 Not executed) | 545 (542 Pass, 0 Fail, 3 Not executed) |

**STD 2.0** was first written on 30 November 2026 for SRS v2 at `2d8d4e4a`: 201 cases, 168 Pass, 4 Fail, 29 Not executed, 431 conditions. Re-fixed at `93bf89f4` on 10 December 2026, it kept 199 of those cases, added 12 and retired 2, and the four that had failed pass. **STD 3.0** was written for `78c45730` on 10 December 2026 (238 cases) and re-pinned to `f48edb0c` on 11 December 2026: 11 cases added, 2 retired and 29 changed, for ADR-078's review route and the work of IR-1398 to IR-1412. Its automated cases rest on runs of the pin. Requirements that need a deployment, a load or participants are listed as not tested, with the reason, in each STD's §2.2.

**STD 3.0's manual cases.** Log L-12 ran them on the deployed site on 9 December 2026, which turned out to be running `8761adb9` (1 December), long before the pin. 30 of the 32 test code that changed after that build, so they were run again: log L-13, on the deployed site at the pin on 11 December 2026, passed 27 of them. Three remain Not executed: importing a workbook saved from Excel, a real phone, and a screen-reader pass. The other 2 rest on L-12. A scripted rerun of four routing cases on a local build (IR-1414) is not part of STD 3.0.

**Validation planned and done.**

Table 7.2-2: Validation planned and done

| Planned in the proposal | Done? |
| --- | --- |
| Apache JMeter, 100 concurrent users | Yes, on 11 December 2026, for read-only requests. NFR-P1 is PARTIAL: its target was met for that mix. NFR-P2 is PARTIAL: its target was not met |
| Retrieval accuracy against ground truth | Yes, on a proxy corpus of 40 arXiv papers, never on CIT-U research (ADR-023) |
| System Usability Scale (SUS) | Yes, on 11 December 2026: mean 78.3 against a target of 75. NFR-U1 is PARTIAL, because two of the three role groups are below 75 (Table 7.2-7) |
| Technology Acceptance Model (TAM) | No |
| — | **Added:** the IRIS MVP Validation Form, 23 November to 4 December 2026 |
| — | **Added:** paid comparisons of Ask IRIS's answers with the path it replaced, nine runs to 17 November 2026 |

**Load tests, 11 December 2026 (IR-95).** 100 simulated users signed in and repeated five read-only requests for 15 minutes on the deployed site, from one laptop. Of 22,012 requests none failed; the mean was 0.95 s, the median 0.51 s and the 95th percentile 3.26 s. NFR-P1 asks for an average within 2 s and no failures, and was met for this mix. NFR-P2 asks for a 95th percentile within 2 s, and was not met; Discover's list and search were the slowest. A second test sent 20 saves of one draft at once: 1 was accepted and 19 were refused as stale, so no save overwrote another (NFR-R3). Why the slow requests are slow was not investigated.

**Ask IRIS's answers.** The same 108 questions were put to the path Ask IRIS used until November and to the AI runtime that replaced it. In the latest run (IR-1196, 17 November 2026) the runtime answered 82.4% correctly against 36.1%, and no answer used a paper its reader may not open. The team's bar also requires that none of the twelve question families drop by more than ten points. One does: F09, long conversations, whose questions condense the conversation by a manual step IRIS no longer has. The test stops there, so those 8 questions were never asked and count as failed; they are not wrong answers (IR-1119). The papers are a proxy corpus, not CIT-U research. The model and its instructions changed after that run and have not been measured.

**The validation form is neither SUS nor TAM.** It asks its own statements, rated 1 to 5, some for everyone and some for one role, plus open questions. Its results show what these respondents thought; they are not a SUS score and cannot be compared with one. SUS was asked later, in the final user evaluation (Table 7.2-7).

**Responses.** 33 responses from 32 people:

- **31 to the validation form**, from 23 November to 4 December 2026, read on 5 December 2026;
- **2 oral**, from the SE2 professor at the presentation on 1 December 2026: one as RDCO and one as an Adviser (the team's account, 5 December 2026).

The oral responses carry no ratings, so the tables below count the 31 form responses only. The form's respondents:

| Role | n |
| --- | ---: |
| Student | 27 (22 in 4th year, 4 in 3rd year, 1 in 2nd year) |
| Faculty Adviser | 2 |
| Office Head or Administrator | 1 |
| Office staff who review submissions | 1 (KTTO/TBI) |

Colleges: CCS 18, CEA 7, CMBA 3, CNAHS 1, not given 2. The respondents chose to take part; they are not a random sample, and most are students of one college.

Table 7.2-3: Validation form, all respondents (n = 31; 1 to 5)

| Statement | Mean | Ratings 5 / 4 / 3 |
| --- | :---: | :---: |
| IRIS was easy to use | 4.68 | 21 / 10 / 0 |
| I always knew what to do next | 4.39 | 15 / 13 / 3 |
| I could tell where a submission was in the review process | 4.74 | 23 / 8 / 0 |
| The words and labels made sense to me | 4.74 | 23 / 8 / 0 |
| I would use IRIS for real submissions | 4.71 | 24 / 5 / 2 |
| Ask IRIS: the answers were relevant to my question | 4.68 | 22 / 8 / 1 |
| Ask IRIS: the cited pages supported the answers | 4.65 | 22 / 7 / 2 |
| I would trust Ask IRIS to help me find related research | 4.61 | 22 / 6 / 3 |

No rating was below 3. The lowest mean is for knowing what to do next.

Table 7.2-4: Validation form, role-specific items

| Role (n) | Statement | Result |
| --- | --- | --- |
| Student (27) | Submitting my paper was straightforward | Mean 4.70 (5: 20, 4: 6, 3: 1) |
| Student (27) | When revisions were requested, it was clear what to fix | Mean 4.56 (5: 18, 4: 6, 3: 3) |
| Faculty Adviser (2) | I could easily find the submissions waiting for my review | Both rated 5 |
| Faculty Adviser (2) | Approving, sending to the offices, or asking for changes was easy | Both rated 5 |
| Office staff (1) | The adviser decides which offices review a paper; this matches how it should work | 5 |
| Office staff (1) | After a resubmission I could see which offices' approvals were kept | 5 |
| Office staff (1) | When another office asks for changes, my office usually needs to review it again | 5 |
| Office staff (1) | Would your office need to check the revised version again after it had approved? | "No" |
| Office Head (1) | IRIS addresses a real problem for our institution | 5 |
| Office Head (1) | I would support using IRIS for actual submissions | 5 |

**Two answers disagree.** The one office-staff respondent rated 5 that their office usually reviews again after another office's changes, and answered "No" when asked whether it would need to check the revised version again. The second answer supports clearance-aware resubmission; the first points the other way. With one respondent this cannot be settled; a follow-up question is needed.

**Open answers** (paraphrased; "none" and similar left out):

- Confusing: the comment workflow; an AI answer that recalled an earlier conversation looked like the answer itself; the Publish page's documents section may intimidate new users; the adviser's feedback was hard to find; the "Research-to-IP" name when the IP process is not automated; the panel sequence.
- Wanted: dark mode (6 students); a walkthrough of new features; third-party publications in the system (the Office Head's condition for approving IRIS); a history of one's own comments and notes; short descriptions in the documents section; co-authors as editors; more references behind Ask IRIS answers; submission that copes with a poor connection.

**Feedback from the SE2 professor (as RDCO and as an Adviser), oral, 1 December 2026.** At the presentation of the current version he advised that Advisers should be able to set their own required documents, each with its own template and purpose, separate from RDCO's list: for example, an SRS and SDD for students doing software-engineering research. **This is oral feedback; no written answer has been received.** At the version that was validated, IRIS let RDCO set each record type's requirements and let Advisers share Proposal templates (ADR-063), and any reviewer could ask for documents during a review (ADR-022), but an Adviser could not keep a standing list of required documents. What was built in response is below.

**Response planned, 6 December 2026.** Version 2.0 recorded the team's plan to make two changes, both specified in the text of SRS v3 of that day: Advisers' own required documents (FR-2.9, under an ADR-063 amendment accepted on 6 December 2026) and dark mode (FR-7.4). It said no other request was planned.

**Response carried out, 7 to 9 December 2026.** The team built more than it planned, and one planned change in another form:

- **Dark mode** was built (FR-7.4). SRS v3 rates it PARTIAL: its palette awaits approval and no person has yet checked every role's screens in Dark (IR-1378).
- **Advisers' standing list of required documents was not built.** A template attached to one document request was built in its place (IR-1381, ADR-022 Amendment 11), and SRS v3's FR-2.9 now specifies that. The ADR-063 amendment of 6 December 2026 is marked "Not built; superseded for FR-2.9 by IR-1381's request templates, Ashlee Sean, 2026-12-10". An Adviser still cannot set a list every advisee sees before submitting.
- **Twelve other items** were built. Some were asked for in the validation and some were not.

Every item is listed in Table 7.2-5, with its Jira issue, pull request and who did it. Whether an item came from the validation follows SRS v3 §2.6, which takes it from each item's traceability note, not from this document's reading of the form. "Jira assignee" is the issue's assignee and "PR author" the pull request's author, both read on 10 December 2026; for every item they are the same member.

Table 7.2-5: Work done after the validation, 6 to 9 December 2026 (to `78c45730`)

| Item | Requirement (SRS v3) | Jira issues | Pull requests (merged) | Jira assignee and PR author | From the validation? |
| --- | --- | --- | --- | --- | --- |
| Dark mode | FR-7.4 | IR-1370 (specification), IR-1371 to IR-1378 | #1059 to #1066 (7 December) | Adolfo | Yes: asked for by 6 students |
| Guided tours for Advisers, office staff, RDCO and the System Admin | FR-7.3 | IR-1385, with IR-1384, IR-1392, IR-1393, IR-1394, IR-1396 | #1074, #1076, #1078, #1079, #1081 (8 December) | Abac | Yes: students asked for a walkthrough; tours for students already existed |
| Short descriptions under each document in Publish | FR-2.1, FR-2.2 | IR-1383 | #1069 (8 December) | Adolfo | Yes: asked for by a student |
| Co-owners chosen by name | FR-2.1 | IR-1386 | #1075 (8 December) | Zozobrado | Yes, in part: the team's answer to a student's "co-authors as editors" |
| Where else a paper was published, checked by RDCO (ADR-076) | FR-2.12 | IR-1387 | #1082 (8 December) | Zozobrado | Yes: faculty in the validation. It meets the Office Head's "third-party publications" only in part |
| A template on one document request (ADR-022 Amendment 11) | FR-2.9 | IR-1381 | #1073 (8 December) | Zozobrado | Yes: the SE2 professor's advice as an Adviser, built in place of the standing list |
| RDCO's own record types | FR-2.10 | IR-1380 | #1080 (8 December) | Zozobrado | Yes: the SE2 professor as RDCO |
| Resuming a started continuation of a Proposal | FR-3.1 | IR-1389 | #1071 (8 December) | Zozobrado | A defect found while following up the validation |
| Next steps for the owners after a revision request | FR-3.4 | IR-1382 | #1070 (8 December) | Adolfo | Not attributed to the validation in its note; the lowest-rated item was "I always knew what to do next" |
| Ask IRIS shows only checked answers, and opens at the latest answer | FR-5.4 | IR-1379, IR-1391 | #1067 (8 December), #1072 (9 December) | Revalde | Not attributed to the validation; it removes what one respondent found confusing |
| RDCO's Areas | FR-2.11 | IR-1397 | #1083 (8 December) | Zozobrado | No (decided 8 December 2026) |
| Research performance for the System Admin | FR-7.5 | IR-1388 | #1077 (8 December) | Zozobrado | No (decided 8 December 2026) |
| IP document status set by ITSO (ADR-077) | FR-3.8 | IR-1356 | #1084 (9 December) | Zozobrado | No (decided 28 November 2026, before the form closed) |
| Importing records limited to RDCO | FR-2.7 | IR-1390 | #1068 (8 December) | Adolfo | No |

*Members by surname, as in Table 4.3-1. Merge dates are Philippine time.*

**Work done on 10 and 11 December 2026, to `f48edb0c`.** Whether an item came from the validation follows SRS v3 §2.6 as re-pinned (IR-1416).

Table 7.2-6: Work done on 10 and 11 December 2026 (to `f48edb0c`)

| Item | Requirement (SRS v3) | Jira issues | Pull requests (merged) | Jira assignee and PR author | From the validation? |
| --- | --- | --- | --- | --- | --- |
| The Adviser sends a Thesis/Research or Project to the offices or straight to RDCO; RDCO reviews last; offices clear or ask for changes (ADR-078) | FR-3.1, FR-3.2, FR-3.3 | IR-1413 | #1105 (10 December), #1106 (11 December) | Zozobrado | Decided by Zozobrado on 10 December 2026 while preparing the final validation; it makes true the office staff's item on the Adviser choosing offices |
| One *Your next steps* card for the owners; only review information on a paper in review | FR-3.4 | IR-1401 | #1093 | Zozobrado | Yes: the lowest-rated item, "I always knew what to do next" |
| A calmer Documents tab, each request shown once, and Request documents as a button | FR-3.5 | IR-1403, IR-1399 | #1095, #1090 | Zozobrado | Yes: every account found it cluttered, in the team's reading of the open answers |
| "Also published in" added while publishing, going with the submission | FR-2.1, FR-2.12 | IR-1412 | #1104 | Zozobrado | A follow-up of the Office Head's condition |
| One search bar and one Filters button on Calls & Conferences | FR-6.4 | IR-1407 | #1098 | Zozobrado | Yes: a cluttered board, in the open answers |
| Publish asks and summarizes fields by record type | FR-2.1 | IR-1405 | #1097 | Adolfo | Not attributed to the validation in its note |
| Appearance tiles, and the Review panel in Dark | FR-7.4 | IR-1404, IR-1409 | #1096, #1100 | Adolfo | A follow-up of dark mode |
| The email domain stated on sign-up; the data notice scrollable by keyboard | FR-1.1 | IR-1406 | #1099 | Adolfo | No |
| Profile photos in the sidebar and on comments | FR-7.3 | IR-1408 | #1101 | Adolfo | No |
| A visible delete confirmation, and the Proposal continuation link | – | IR-1398, IR-1400 | #1091, #1092 | Adolfo | No (defects) |
| ClamAV's memory during a signature update, measured on the demonstration server | – | IR-1411 | #1103 | Zozobrado | No |
| README rewritten, then updated for ADR-078 | – | IR-1410, IR-1415 | #1102, #1107 (11 December) | Zozobrado | No |
| Requirements inventory and traceability matrix for SRS v2 and v3 | All | IR-1402 | #1094 | Abac | No |

*All merged on 10 December 2026 unless dated. Members by surname. After the pin, IR-1417 fixed a sign-up button that ignored a click until the registration policy had loaded (PR #1109, Zozobrado); it is outside the v3 documents.*

**Still open on 11 December 2026.**

- **IR-1395**, the System Admin's Sessions page has no route, so no one can open it: To Do (Abac).
- **In Review**, merged but without a recorded approval: IR-1378, the dark-mode accessibility check (Adolfo).
- **The v3 documents:** IR-1366 (SRS, SDD), IR-1367 (STD), IR-1368 (this plan) and IR-1402 (inventory and matrix) are In Review; IR-1416, the re-pin, is Done (Zozobrado; read 13 December 2026); IR-1414, the scripted rerun of STD 3.0's manual cases, is In Progress (Abac).
- The requests still not built are in SRS v3, Appendix C: among them the Advisers' standing list, other institutions' publications, a history of one's own comments and notes, more references behind Ask IRIS answers, and submitting on a poor connection.

None of the 44 pull requests of 7 to 11 December has a recorded review (clause 4.2), and none was put before the validation's respondents on its own. The final user evaluation below asked 25 people, 18 of them from the validation, about several: the *Your next steps* card, "Also published in", co-owners, Templates on a request, and the review order.

**Final user evaluation, 11 December 2026.** Respondents were walked through the tasks of their role and filled in a second form, which includes the ten SUS items. The first 25 responses are counted: 21 Students, 3 Faculty Advisers and 1 office head; 18 of them had also taken part in the MVP validation. **No office staff and no RDCO staff answered.**

Table 7.2-7: Final user evaluation (n = 25)

| Measure | Result |
| --- | --- |
| System Usability Scale, 0 to 100 (NFR-U1, target 75) | Mean 78.3 (95% confidence interval 70.4 to 86.2), median 77.5. Students 79.6; Advisers 71.7; the one office head below 75 |
| First-time Students publishing a paper (NFR-U2, 5 of 5 within 10 minutes) | 6 of 6 within 10 minutes, as they reported it; nobody timed them |
| All Students publishing a paper | 21 of 21; 19 within 10 minutes |
| Students finding what to fix after a revision request | 21 of 21 |
| Students adding a co-owner | 20 of 21 |
| Students adding "Also published in" (18 had a paper to add) | 13 on their own, 5 with help |
| Advisers finding a submission, commenting, and requesting a document with a Template | 3 of 3 for each |
| Advisers accepting a paper and sending it on | 2 of 3 |
| "I would use IRIS for real submissions", 1 to 5 | Mean 4.76 |
| Ask IRIS: answers relevant / citations support them / trusted to find research / a follow-up's answer clear, 1 to 5 | Means 4.72 / 4.68 / 4.72 / 4.68 |

**What it does not show.** The groups of 3 and 1 are too small to generalize from, the lower end of the SUS interval is below the target, and most respondents are Students. How office and RDCO staff would find IRIS is not known. The Ask IRIS ratings are impressions, not a measure of whether the answers were right.

**Independence.** The validation was designed and run by the team. **An independent evaluator: Not recorded.**

## 7.3 Documentation Plan

Table 7.3-1: Documents produced

| Document | Purpose | Owner or source |
| --- | --- | --- |
| ADRs (78) | Requirements, design and decisions | Each records its decider |
| `docs/engineering/` | How the team builds, tests, reviews and releases | Team |
| Traceability files, one per ticket | Evidence for each change | Author of the change (ADR-055) |
| SRS, SDD, SPMP, STD | Thesis deliverables | SWE2 Documentation epic, IR-1066 (Revalde). Version 3, the final: SRS, SDD and SPMP by Abac, STD 3.0 by Zozobrado (clause 4.3) |
| Requirements inventory, traceability matrix | Each requirement's goal, status, owner and trace to the SRS, SDD, code and STD | Abac (IR-1402) |
| Test-result reports | Functional; Integration, System and Regression; Performance | Zozobrado |
| README, CHANGELOG | Overview and release notes | Team |

Documents follow the same branch, pull request and review as code (SDLC §10).

## 7.4 Quality Assurance Plan

Quality assurance rests on the gates (Table 5.3-2), CI on every change (Table 5.3-3), review by another member, and the requirement that nothing is Done without evidence (R6 §4). **Process audits: Not recorded.**

## 7.5 Reviews and Audits

| Review | As carried out |
| --- | --- |
| Peer review | Asked for on every pull request; recorded on GitHub for 49 of the 1,029 merged by 5 December 2026, and for none of those of 7 to 11 December (clause 4.2) |
| Design review | ADRs proposed in pull requests and accepted by their decider |
| Adviser review | The adviser's feedback on SRS 1.0 (23 May 2026) |
| Review by the acquirer | The presentation of 1 December 2026; the validation form |
| Audits | Not recorded |

## 7.6 Problem Resolution Plan

Defects are Jira issues of type Bug: 113 by 5 December 2026, 102 of them done. A fix goes through the same branch, pull request, CI and review (SDLC §8 for emergencies). A failure found by CI is reported as a GitHub issue: for example, issue #1043 (30 November 2026) records a scheduled run of the browser journeys that failed on `main`.

## 7.7 Subcontractor Management Plan

**Absent, with this justification.** No work was subcontracted. The cloud services in clause 4.1 are services bought, used through their published interfaces and admitted against spending limits (ADR-041).

## 7.8 Process Improvement Plan

The process changed when it proved wrong in practice: the move to Kanban (1 September 2026), the Definition of Done (6 September 2026), the rule that traceability lives in one file per ticket (ADR-055), and the coding standards that a review enforces. Each change is a pull request to `docs/engineering/`. **Retrospectives: Not recorded.**

---

# 8. Additional Plans

**Security and privacy.** Consent at sign-up, one visibility rule applied everywhere including AI retrieval, malware scanning of uploads, an immutable audit log, and the right to export one's data and delete one's account (ADR-051, ADR-053, ADR-054, ADR-074).

**Training of users.** The validation asked for a walkthrough of new features. Guided tours for students were added in IR-1342 (PR #1029), and for Advisers, office staff, RDCO and the System Admin on 8 December 2026 (IR-1385; Table 7.2-5). **A training plan for CIT-U staff: Not recorded.**

**Transition and maintenance.** IRIS runs as a demonstration, not as CIT-U's production system. **Handover to CIT-U and maintenance after the project: Not recorded.**

---

# 9. Plan Annexes

## Annex A: Conformance to IEEE Std 1058-1998

Version 1.0's Annex A applies, including its numbering notes. Changes in this version:

| Clause | Version 1.0 | Versions 2.0, 2.1 and 3.0 |
| --- | --- | --- |
| 1.1.4, 5.2.4 Budget | Not defined | Partly: spending reported (Tables 5.2-4, 5.2-5); no budget was set |
| 4.2 Internal structure | Partly | Met: epic owners and the approval rule |
| 4.3 Roles | Met | Met, with SEM 2 as carried out |
| 5.1.1 Estimation | Partly | Partly: actual effort not recorded |
| 5.1.4 Training | Not defined | Partly: guides in place of training |
| 5.2.1 Work activities | Partly | Met: epics with owners |
| 5.2.2 Schedule | Partly | Met: dated events and milestone outcomes |
| 5.3.1 Requirements control | Partly | Met: ADRs and traceability; no change control board, justified |
| 5.3.4 Quality control | Partly | Met: gates and CI |
| 6.1 Process model | Met | Met, as carried out |
| 6.4 Product acceptance | Partly | Partly: criteria compared with what happened; no signed acceptance |
| 7.2 Verification and validation | Partly | Met: test results (STD 2.0, STD 3.0), the validation, and the work done after it (2.1) reported |
| 7.6 Problem resolution | Partly | Met |

Version 2.0 is a separate document beside version 1.0, not a revision of its pages, because version 1.0 must keep the original plan. The standard's change history asks for the pages changed; for version 2.0 that is the whole document. Version 2.1 revises version 2.0 in the same file; its change-history row lists the clauses it changed. Version 3.0 is a new file, `docs/SPMP-v3.md`, so that the final set carries one version number; its change-history row lists the clauses it changed from 2.1.

## Annex B: Version 1.0's Open Items

Each item version 1.0 marked "Not defined in the original plan", and its status now:

| Clause | Not defined in version 1.0 | Status now |
| --- | --- | --- |
| 1.1.3 | Delivery dates, places, media | Partly: delivery by merge to `main`; dates set by the course, not recorded |
| 1.1.4, 5.1.1, 5.2.4, 5.3.3 | Budget, cost estimate, budget control | Partly: spending reported, US$46.58 (clause 5.2.4); no budget or cost estimate was made; spending limits existed (clause 5.3.3) |
| 1.2 | Scheduled updates of the SPMP; dissemination | Closed: a new version per change, by pull request |
| 4.1 | A signed project agreement | Still none |
| 4.2 | A project manager; a line of authority; a configuration management owner | Closed: epic owners and review approval; no project manager. Configuration management is shared, through pull requests |
| 4.3 | Roles by semester | Closed (Table 4.3-1) |
| 5.1.1 | Confidence level; re-estimation | Still none: the estimate was not revised |
| 5.1.2 | Hours per week; hours and people per phase | Not recorded: activity counts instead (Table 4.3-2) |
| 5.1.3 | Timing of acquisition; purchasing process | Partly (clause 5.1.3) |
| 5.1.4 | Staff training | Closed: no formal training; written guides |
| 5.2.1 | Detail per work package | Closed: Jira issues carry acceptance criteria (Definition of Ready) |
| 5.2.2 | Calendar dates; start date; critical path | Closed except the critical path: first commit 19 May 2026, first Jira issue 31 August 2026 |
| 5.2.3 | Resources per work package | Closed: pulled by members (clause 5.2.3) |
| 5.3.1, 7.1, 7.6 | A change control board; impact of requirement changes | Closed: ADRs record consequences; no board, justified |
| 5.3.2 | Threshold for corrective action; planned against actual | Not recorded |
| 5.3.4, 7.4, 7.5 | Audits and process assessment | Still none |
| 5.3.5 | Report formats; reporting outside the team | Partly: traceability files; meetings not recorded |
| 5.3.6 | Some targets and frequencies; actual effort | Partly (Table 5.3-4); effort not recorded |
| 5.3.7 | Contingency plans; communicating risk | Partly: ADR consequences and the threat model |
| 5.3.8 | Reassignment, archiving, post-mortem, final report | Partly: the repository is the archive; closeout stated (clause 5.3.8); no post-mortem or final report |
| 6.1 | Tailoring of a process model | Closed: Kanban, as carried out |
| 6.3 | Facilities | Closed: no facilities beyond members' machines and the cloud server |
| 6.4 | A signed agreement on acceptance | Still none (clause 6.4) |
| 7 | Schedule, budget and resources per supporting process | Not recorded |
| 7.1 | Notification of new baselines | Closed: merges to `main` and pull requests |
| 7.2 | An independent verifier | Still none |
| 7.3 | Reviewers, due dates, distribution | Closed: pull-request review; due dates set by the course |
| 7.5 | Agencies that approve or regulate | Still none named |
| 7.6 | Who verifies a fix; rework effort | Partly: the reviewer verifies; effort not recorded |
| 7.8 | Periodic assessment; root-cause analysis | Partly (clause 7.8) |
| 8 | Safety; training schedule; data conversion; changeover; maintenance | Mostly open: IRIS is a demonstration, not CIT-U's production system |

---

# 10. Index

Numbers are clauses; letters are annexes.

| Term | Clauses |
| --- | --- |
| Acceptance | 1.1.1, 5.2.2, 5.3.4, 5.3.8, 6.4, 7.2, A, B |
| ADR (Architecture Decision Record) | 1.1.1, 1.1.2, 1.2, 2, 3, 4.2, 4.3, 5.2.2, 5.3.1, 5.3.7, 6.2, 6.3, 7.2, 7.3, 8, B |
| Adviser | 1.1.1, 1.1.2, 1.2, 4.1, 7.2, 7.5 |
| Amazon Web Services (AWS), EC2 | 1.1.2, 1.2, 5.1.3, 5.2.2, 5.2.4, 6.2, 6.3 |
| Apache JMeter | 1.1.1, 6.2, 7.2 |
| Ask IRIS | 1.1.1, 3, 5.2.2, 5.3.7, 7.2 |
| Backup | 5.3.8, 6.3, 6.4 |
| Budget | 1.1.2, 1.1.4, 5.2.4, 5.3.3, A, B |
| Bugs | 7.6 |
| Change control board | 5.3.1, 7.1, A, B |
| Closeout | 5.3.8, B |
| Commits | 1.1.2, 1.1.4, 5.1.1, 5.2.2, 5.3.1, 7.1, B |
| Configuration management | 7.1, B |
| Consent | 1.1.1, 1.1.2, 8 |
| Continuous integration (CI) | 5.3.4, 7.6 |
| Dark mode | 1.1.1, 1.2, 5.2.2, 5.3.8, 7.2 |
| Definition of Done and gates | 2, 3, 5.3.4, 6.1, 7.4, 7.8, A |
| Deliverables | 1.1.3, 1.2, 4.2, 5.2.1, 5.3.1, 5.3.8, 7.3 |
| Deployment | 4.3, 6.3, 7.1 |
| Effort | 4.3, 5.1.1, 5.3.6, A, B |
| Epics | 3, 4.2, 4.3, 5.2.1, 5.2.2, 7.3, A, B |
| FR-2.9, FR-7.4 | 7.2 |
| Guided tours | 7.2, 8 |
| IERC | 1.1.1 |
| ITSO | 1.1.1 |
| Jira | 1.2, 4.2, 4.3, 5.1.1, 5.2.1, 5.2.2, 7.1, 7.2, B |
| Kanban | 1.2, 3, 5.2.2, 6.1, 7.8, B |
| KPI dashboard | 1.1.1, 1.2 |
| KTTO | 1.1.1, 6.4, 7.2 |
| Milestones | 5.2.2, A |
| OpenRouter | 1.2, 4.1, 5.1.3, 6.2 |
| Oral feedback | 1.1.1, 2, 6.4, 7.2 |
| Peer review | 4.2, 7.1, 7.5 |
| pgvector | 1.2, 6.2 |
| Process model | 6.1, A, B |
| Pull request | 1.1.3, 4.2, 5.2.2, 5.3.1, 5.3.4, 7.1, 7.2, 7.5, B |
| RDCO | 1.1.1, 1.1.2, 1.2, 2, 4.1, 6.4, 7.2 |
| Requirements | 2, 5.3.1, 6.4, 7.2 |
| Risk | 5.3.7, 6.4, B |
| Roles | 1.1.1, 4.1, 4.2, 4.3, 6.4, 7.2, A, B |
| Scrum Master | 4.3 |
| SDD | 1.1.3, 1.2, 5.2.2, 5.3.1, 5.3.8, 7.2, 7.3 |
| Security | 1.1.1, 4.2, 4.3, 5.2.1, 5.3.4, 5.3.7, 6.4, 8 |
| Sprints | 1.1.2, 1.2, 4.3, 6.1 |
| SRS | 1.1.1, 1.1.3, 1.2, 5.2.2, 5.3.1, 5.3.8, 7.2 |
| STD | 1.1.3, 5.3.6, 5.3.8, 6.4, 7.2, 7.3, A |
| System Usability Scale (SUS) | 5.3.6, 5.3.8, 7.2 |
| TBI | 1.1.1, 1.2, 4.1, 7.2 |
| Technology Acceptance Model (TAM) | 5.3.8, 7.2 |
| Traceability | 2, 5.3.1, 5.3.5, 5.3.6 |
| Unstructured | 1.2, 4.1, 5.1.3, 5.2.4, 6.2 |
| Validation form | 3, 5.2.2, 6.4, 7.2 |
| Verification and validation | 1.1.3, 3, 5.2.1, 5.2.2, 6.4, 7.2, A |
| Voyage | 1.2, 4.1, 5.1.3, 5.2.4, 6.2 |
| Work breakdown structure | 5.2.1 |
