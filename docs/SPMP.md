## **CEBU INSTITUTE OF TECHNOLOGY**

**UNIVERSITY**

COLLEGE OF COMPUTER STUDIES

# **Software Project Management Plan**

## *for*

## I.R.I.S. – Intelligent Research & IP System

| Software Project Management Plan | I.R.I.S. – Intelligent Research & IP System |
| :--- | :--- |
| **Document Version** | 1.0 (the original plan) |
| **Published Date** | 30 November 2026 |
| **Issued by** | Group 7, team code 2526-sem2-cs342-07, College of Computer Studies, Cebu Institute of Technology – University |

> **Compiled in November 2026 from the planning documents of March-May 2026. It records the plan as it stood then, not the system as built.**

---

**Signature Page**

IEEE Std 1058-1998 asks for the signatures of the persons responsible for approving the plan. **This version is unsigned.** No signed approval of the original plan was found in the sources.

| Role | Name | Signature | Date |
| :--- | :--- | :--- | :--- |
| Adviser and Thesis Instructor | Mr. Chris Jordan G. Aliac | | |
| Software Engineering 2 Professor | | | |
| Product Owner | Hermoine Joyce J. Zozobrado | | |
| Scrum Master | Lee Jasmin R. Adolfo | | |

The first two roles are from the approval sheet of November 2026. The last two are from the Project Planning document of April 2026.

---

**Change History**

Project: I.R.I.S. – Intelligent Research & IP System

| Version | Date of release | Pages changed | Nature of change | Previous versions |
| :---: | :---: | :---: | ----- | :---: |
| 1.0 | 30 November 2026 | All (first issue) | First issue. Compiled in November 2026 from the planning documents of March-May 2026. Records the original plan (IR-1357). | None |

---

**Preface**

**What this document is.** A Software Project Management Plan (SPMP) says who does a project, what work they do, when, with what resources, and how the work is controlled. This one records the plan behind the first Software Requirements Specification (SRS) and Software Design Description (SDD) of IRIS.

**When it was written.** The team planned IRIS in March to May 2026, but in several separate documents and not in the SPMP template. This document was compiled in November 2026 from those documents. It was not written in May, and it is not dated as if it were. The dates in the references and the commit dates in the repository show this.

**It disagrees with today's system on purpose.** It describes Qdrant as the vector database, LangChain for the retrieval pipeline, local deployment on CIT-U servers and a KPI dashboard, because those were planned. Later decisions changed them. Version 1.0 is not corrected to match. A later version will record what happened.

**Cut-off date.** The plan is recorded as it stood on **26 May 2026**, the date of the last May entry in the change history of the SRS. Where the planning documents disagree, the latest one up to that date is used, in this order:

1. the change-history entry of 26 May 2026 in the SRS [R1];
2. SRS 1.0 and SDD 1.0 [R2, R3], as they stood on 24 May 2026, the SRS first;
3. the engineering documents of 23 May 2026 [R4–R10];
4. the Project Planning document of April 2026 [R11];
5. the Software Project Proposal of March 2026 [R12].

Every disagreement found is listed in Annex B with all the values. Later text was not used, even where it carries an earlier date (Annex B, note 1).

**Missing information.** Nothing was invented. Where no source states something the template asks for, the clause says **"Not defined in the original plan"** and why. Annex D lists those places.

**Audience.** The thesis adviser, panel and Software Engineering 2 evaluators, the project team, and the CIT-U offices named in clause 4.1.

**Authority.** This is a thesis deliverable. It is not an engineering authority for the IRIS repository: the Architecture Decision Records in `docs/adr/` are.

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
  - Annex B: Disagreements Between the Planning Documents
  - Annex C: Cost Drafts Not Used
  - Annex D: What the Original Plan Does Not Define
- 10. Index

**List of Figures**

- Figure 4.1-1: External structure
- Figure 4.2-1: Internal structure
- Figure 5.2-1: Work breakdown structure
- Figure 5.2-2: Planned schedule
- Figure 6.1-1: Process model

**List of Tables**

- Table 1.1-1: Objectives and how each is judged
- Table 1.1-2: Project deliverables
- Table 1.1-3: Schedule and effort summary
- Table 3-1: Definitions and acronyms
- Table 4.1-1: External organizations
- Table 4.3-1: Role and responsibilities
- Table 4.3-2: Activities and responsible parties
- Table 5.1-1: Effort estimate
- Table 5.1-2: Estimated hours by lead
- Table 5.2-1: How the two sets of phases relate
- Table 5.2-2: Phases and weeks
- Table 5.2-3: Milestones
- Table 5.3-1: Open requirement decisions
- Table 5.3-2: Quality gates
- Table 5.3-3: Meetings
- Table 5.3-4: Metrics
- Table 5.3-5: Project risks, April 2026
- Table 5.3-6: Project risks, 23 May 2026
- Table 6.2-1: Planned technologies
- Table 6.3-1: Environments
- Table 6.3-2: Planned server
- Table 7.2-1: Test levels
- Table 7.3-1: Documents
- Table 7.6-1: Defect and incident levels

---

# 1. Overview

## 1.1 Project Summary

### 1.1.1 Purpose, Scope and Objectives

**Need.** CIT-U manages its research and intellectual property (IP) records in the Intellectual Property Asset Management System (IPAMS). The proposal [R12] names three problems:

- IPAMS becomes slow and loses sessions when more than about ten people use it at once.
- Its AI feature is a thin layer over a language model with no institutional content, so its answers cannot be checked.
- It has no approval workflow that matches the university's offices, and its data protection needs strengthening to meet the Data Privacy Act of 2012 (RA 10173).

**Purpose.** To deliver IRIS, an upgraded and production-ready version of IPAMS [R11 B1], for submitting, reviewing, approving and publishing research and IP records, with AI services that answer from the university's own documents and cite their sources.

**In scope** [R11 B1, R2]:

- record and document management: create, read, update, delete, file uploads, versions, classification, bulk import and export;
- an approval workflow across the student, the Faculty Adviser and the research offices. The change-history entry of 26 May 2026 makes the route depend on the record type (Proposal, Thesis/Research or Project) [R1]. It does not list the offices on each route; the routes in the earlier documents are in Annex B;
- automatic text extraction and semantic indexing of uploaded PDFs;
- a chatbot over the research library, with citations;
- a summarizer of full papers, with links to the source;
- role-based access control, login tracking, consent capture and audit logs;
- notifications and role dashboards;
- a responsive web interface for desktop and mobile;
- support for at least 100 concurrent users, with a design that can grow to 1,000.

**KPI dashboard.** The entry of 26 May 2026 places the KPI (key performance indicator) dashboard, Module 7, in "Phase 2" [R1].

**Out of scope** [R11 B1, R2]:

- financial transactions, billing or commercialization;
- integration with external bibliometric services;
- a native mobile application;
- replacing the learning management, student information or enterprise resource planning systems;
- managing hardware, networks or servers beyond what deployment needs;
- sending raw files, personal information or unprocessed IP disclosures to external cloud services;
- legal advice or formal IP valuation.

**Out of scope for the phase then current** [R4 §2.2]: the production hosting contract and hardware purchase; the IERC actor in the interface until the role list is confirmed; final screens for KTTO routing and RDCO archiving until the workflow specification is signed off; and the 1,000-user test until the 100-user baseline passes.

**Objectives.** The general objectives are the proposal's [R12 Part 2].

Table 1.1-1: Objectives and how each is judged

| # | Objective | How it is judged |
| :---: | --- | --- |
| 1 | Support at least 100 concurrent users with stable response times | Apache JMeter: 100 virtual users, 30 minutes, average response within 2 seconds, no session failures (NFR-P1) [R2] |
| 2 | Deliver a retrieval-based AI module for indexing, summarization and questions. The proposal says "local"; later plans use cloud inference (Annex B) | Answers compared with a ground-truth set of institutional data to measure retrieval precision [R12 Part 3] |
| 3 | Strengthen governance with hierarchical role-based access control and security features that follow RA 10173 | Role-boundary, session, encryption and audit tests (NFR-S1 to NFR-S5) [R2] |
| 4 | Evaluate performance and user acceptance at CIT-U | System Usability Scale (SUS) mean of at least 75 (NFR-U1) [R2]; Technology Acceptance Model (TAM) survey [R12 Part 3] |

**Relationship to other projects.** IRIS replaces IPAMS. SRS 1.0 plans to refactor the existing Django code rather than move to another backend language (§2.4). The team also used its experience from an earlier project, NarraLink, when estimating effort [R11 B4]. The sources name no other related project.

**Statement of requirements.** The official statement of product requirements is the *Software Requirements Specification for I.R.I.S., version 1.0* [R2], as amended by its change-history entry of 26 May 2026 [R1].

### 1.1.2 Assumptions and Constraints

**Assumptions** [R2 §2.5, R4 §2.3]:

- The review order of IERC, ITSO, KTTO and RDCO is provisional. It will be settled after interviews with the department heads.
- Existing CIT-U servers can host the Django application, PostgreSQL and the background workers. Heavy AI computation is excluded because it runs on cloud services.
- The IPAMS database schema will be accessible for refactoring and data migration.
- PostgreSQL and Redis run on-premise, or on a cloud that CIT-U IT policy approves.
- Users have institutional email, and accounts are verified by email.
- PDF is the main document type, up to about 50 MB.
- Documentation will be given to faculty, department officers and staff before rollout.
- Apache JMeter is available in the CIT-U development environment.
- The team is small: the engineering plan allows for two to six developers, and the Project Planning document names four.

**Constraints:**

- **Law.** RA 10173: consent, encryption and audit logging.
- **Hosting.** Raw files, relational data and audit logs stay on existing CIT-U servers. The entry of 26 May 2026 also moves the vector database, Qdrant, from a cloud service to a self-hosted one on-premise [R1].
- **AI.** Language-model inference may use cloud services, because the hardware to run models locally for the whole student population costs too much. The calls must be stateless, must carry only anonymized extracted text, and must not be used to train the provider's models [R2 §1.2, §2.4].
- **Framework.** Django; minimum version 5.0 [R1].
- **Performance.** 100 concurrent users for the first release; a design that scales to 1,000.
- **Sign-in.** Integration with existing CIT-U authentication where available and feasible.
- **Schedule.** 28 weeks [R11 B5].
- **Budget.** Costs are limited to hardware and developer hours [R11 B2]. Monthly spending on cloud services may not pass a ceiling that CIT-U IT Administration was to define before deployment [R2 §2.5].

**Dependencies** [R4 §2.4, R2 §2.5]:

| Dependency | Owner | If unavailable |
| --- | --- | --- |
| Final workflow order (Module 5) | Product / RDCO / KTTO | Review screens and state machine are reworked |
| Final KPI metrics (Module 7) | RDCO | Dashboard scope grows |
| Email service | IT | No verification emails |
| Language model and embedding services | DevOps and developers | AI features degrade; the rest keeps working |
| Stakeholder time for acceptance testing | CIT-U | Sign-off is delayed |

### 1.1.3 Project Deliverables

Table 1.1-2: Project deliverables

| Deliverable | Source | Delivery date, place, quantity, medium, packaging |
| --- | --- | --- |
| Software Requirements Specification (SRS) | [R11 B4] | Not defined in the original plan |
| Software Design Description (SDD) | [R11 B4] | Not defined in the original plan |
| Software Project Management Plan (SPMP) | [R11 B4] | Not defined in the original plan |
| Software Test Document (STD) | [R11 B4] | Not defined in the original plan |
| Research Paper | [R11 B4] | Not defined in the original plan |
| User stories with acceptance criteria | [R11 B4] | Not defined in the original plan |
| IRIS web application | [R11 B1] | Deployed on local CIT-U servers [R11 B6]; the rest is not defined in the original plan |
| Acceptance-test package for RDCO and KTTO | [R8 §10] | Test environment address, test accounts, printed role matrix and demonstration script; date not defined in the original plan |

**Not defined in the original plan:** delivery dates, places, quantities, media and packaging. The sources list the documents as academic deliverables and give week ranges for the work (clause 5.2.2) but no delivery terms.

### 1.1.4 Schedule and Budget Summary

The plan spans 28 weeks in two-week sprints, in eight phases, with an estimated 658 hours of work [R11 B4, B5].

Table 1.1-3: Schedule and effort summary

| Phase | Weeks |
| --- | :---: |
| P1 – Planning & Design | 1–8 |
| P2 – Backend Refactoring | 5–12 |
| P3 – RAG Pipeline Development | 7–18 |
| P4 – Security & Compliance | 9–20 |
| P5 – Workflow Engine & Dashboard | 11–18 |
| P6 – UI/UX Redesign | 11–26 |
| P7 – Testing & Validation | 5–28 |
| P8 – Documentation & Submission | 1–28 |
| **Estimated effort, all phases** | **658 hours** |

**Budget: Not defined in the original plan.** No planning document gives an amount of money. Project Planning B2 says only that the main costs are hardware and developer hours. Hours are not divided among the eight phases in the source.

## 1.2 Evolution of Plan

| Version | Content | Date |
| :---: | --- | --- |
| 1.0 | The original plan, compiled from the documents of March-May 2026 | 30 November 2026 |
| Later version | What actually happened (dates, effort, process, roles), following the newer SRS and SDD | To be set |

**Updates.** The engineering plan, on which much of this document rests, was to be updated at each milestone or scope change [R4 §11], and its milestones and open decisions after stakeholder meetings [R4 §14]. **Scheduled updates of the SPMP itself: Not defined in the original plan**, because the SPMP was listed as a deliverable without a schedule.

**Control of changes.** This document is kept in the project's Git repository as `docs/SPMP.md`. Changes follow the planned process for documents: a `docs/` branch, a pull request, review by another member, then merge to `main` [R5 §4]. Version 1.0 is the first baseline. A correction to it is a new row in the Change History; a change of the plan is a new version.

**Dissemination: Not defined in the original plan.** The sources name no distribution list. Documents in the repository are visible to the whole team.

---

# 2. References

The labels R1 to R16 are used in the text. Documents in the repository are identified by commit. "Saved" is the date of the copy used, where the document itself has no date.

| Label | Document | Date | Where |
| :---: | --- | --- | --- |
| R1 | *Software Requirements Specifications for I.R.I.S.*, Change History, entry of May 26, 2026 only | 26 May 2026 | `docs/SRS.md` |
| R2 | *Software Requirements Specifications for I.R.I.S.*, version 1.0. Group 7, CIT-U College of Computer Studies (60 pages) | Header 17/04/2026; last entry 23 May 2026; saved 24 May 2026 | Team file `Group7_SoftwareEngineering_SRS.pdf` |
| R3 | *Software Design Description for IRIS*, version 1.0. Group 7 (58 pages) | Header 17/04/2026; saved 24 May 2026 | Team file `Group7_SoftwareEngineering_SDD.pdf` |
| R4 | *IRIS Software Engineering Plan*, version 1.0 | 23 May 2026 | Commit `a451ee0f`, `docs/SOFTWARE_ENGINEERING_PLAN.md` |
| R5 | *IRIS SDLC Process*, version 1.0 | 23 May 2026 | Commit `a451ee0f`, `docs/SDLC_PROCESS.md` |
| R6 | *IRIS Security Overview*, version 1.0 | 23 May 2026 | Commit `a451ee0f`, `docs/SECURITY.md` |
| R7 | *IRIS Security Risk Register* | 23 May 2026 | Commit `a451ee0f`, `docs/SECURITY_RISK_REGISTER.md` |
| R8 | *IRIS Test Plan*, version 1.0 | 23 May 2026 | Commit `a451ee0f`, `docs/TEST_PLAN.md` |
| R9 | *IRIS Requirements Traceability Matrix* | 23 May 2026 | Commit `a451ee0f`, `docs/TRACEABILITY_MATRIX.md` |
| R10 | *IRIS documentation index*, *Step-by-Step Development Guide* and *Changelog* | 23 May 2026 | Commit `a451ee0f`, `docs/README.md`, `docs/DEVELOPMENT_GUIDE.md`, `CHANGELOG.md` |
| R11 | *Project Planning*, parts B1 to B6. Group 7 | No date in the document; saved 7 April 2026 | Team file `Group7_SoftwareEngineering_ProjectPlanning.pdf` |
| R12 | *Software Project Proposal*. Group 7 | March 2026 | Team file `Group7_SoftwareProjectProposal.pdf` |
| R13 | *IRIS Approval Sheet* (names and titles only) | November 2026 | Team file, not reproduced |
| R14 | *Software Project Management Plan template*. CIT-U College of Computer Studies | No date | Course file `SPMP TEMPLATE.pdf` |
| R15 | IEEE Std 1058-1998, *IEEE Standard for Software Project Management Plans*. IEEE Computer Society | 1998; superseded | <https://standards.ieee.org/ieee/1058/1542> |
| R16 | ISO/IEC/IEEE 16326:2019, *Systems and software engineering – Life cycle processes – Project management* | 2019; active | <https://standards.ieee.org/ieee/16326/6769/> |

Republic Act 10173, the Data Privacy Act of 2012 (Philippines), is cited as a legal constraint.

**Deviations from referenced standards:** see Annex A.

---

# 3. Definitions

Definitions follow SRS 1.0 §1.3 [R2] unless another source is given.

Table 3-1: Definitions and acronyms

| Term | Meaning |
| --- | --- |
| API | Application Programming Interface: a set of rules that lets software systems communicate |
| Baseline | A work product that has been reviewed and accepted, and changes only through change control |
| CCS | College of Computer Studies, CIT-U |
| CI | Continuous integration: checks that run automatically on each change |
| CIT-U | Cebu Institute of Technology – University |
| FR, NFR | Functional requirement, non-functional requirement (labels in the SRS) |
| Gate | A check that must pass before work moves to the next step |
| IERC | Institutional Ethics Review Committee: ethics review of research submissions |
| IP | Intellectual property |
| IPAMS | Intellectual Property Asset Management System, the system IRIS replaces |
| IRIS | Intelligent Research & IP System |
| ITSO | Innovation & Technology Support Office: technical review (SRS 1.0 §2.2) |
| JWT | JSON Web Token: a signed token that carries a user's session |
| KPI | Key performance indicator |
| KTTO | Knowledge and Technology Transfer Office: evaluates commercial potential |
| LLM | Large language model |
| MVP | Minimum viable product: the first production release |
| OD | Open decision: a requirement question waiting for a stakeholder's answer [R4] |
| Priority P0–P3 | The order of the engineering plan's work, P0 first [R4]. Not to be confused with phases P1–P8 |
| Phase P1–P8 | The eight phases of the April schedule [R11] |
| RA 10173 | The Data Privacy Act of 2012 |
| RACI | Responsible, Accountable, Consulted, Informed: a way of listing who does what |
| RAG | Retrieval-augmented generation: the AI finds passages in a document collection and answers from them |
| RBAC | Role-based access control |
| RDCO | Research and Development Coordinating Office: final approval and archiving |
| RTM | Requirements traceability matrix |
| SDD, SPMP, SRS, STD | Software Design Description, Software Project Management Plan, Software Requirements Specification, Software Test Document |
| SDLC | Software development life cycle |
| Sprint | A fixed period of work in Scrum; two weeks in this plan |
| SUS, TAM | System Usability Scale; Technology Acceptance Model |
| TBI | Technology Business Incubator, named as a reviewing office in the April plan [R11] |
| UAT | User acceptance testing |
| V&V | Verification and validation |
| WBS | Work breakdown structure |
| Work package | The smallest unit of planned work in the WBS |

---

# 4. Project Organization

## 4.1 External Structure

![Figure 4.1-1](diagrams/spmp/png/SPMP-1-external-structure.png)
*Figure 4.1-1: External structure*

Table 4.1-1: External organizations

| Organization | Relationship to the project | Source |
| --- | --- | --- |
| Cebu Institute of Technology – University (CIT-U) | Parent organization and the institution that receives the product. The project is an internal university project | [R11 B2] |
| College of Computer Studies (CCS) | Academic home of the project | [R2] |
| Mr. Chris Jordan G. Aliac | Gave the SRS feedback of 23 May 2026 [R2]. His title, Adviser and Thesis Instructor, is from the approval sheet [R13] | [R2, R13] |
| RDCO | Answers requirement questions, finalizes the workflow and the KPI metrics, takes part in acceptance testing | [R4 §2.4, §6] |
| KTTO | Finalizes the workflow with RDCO; receives the acceptance-test package | [R4 §2.4, R8 §10] |
| ITSO, IERC | Review offices and intended readers of the SRS | [R2 §1.1, §2.2] |
| CIT-U IT Administration | Servers, email, hosting policy, security acceptance, the cloud budget ceiling | [R2 §1.1, §2.5, R4 §6] |
| Students and Faculty Advisers | Users. A student representative is consulted in acceptance testing | [R2 §2.2, R4 §6] |
| Cloud service providers | Supply language model, embedding and reranking services. They are services used, not subcontractors | [R2 §3.1.3] |

**Acquirer.** IEEE Std 1058-1998 calls the organization that specifies and accepts the product the acquirer. The sources treat CIT-U as that organization, with RDCO accountable for requirements and acceptance [R4 §6]. **A signed project agreement naming the acquirer: Not defined in the original plan;** none was found.

**Subcontracted organizations:** none in the sources.

## 4.2 Internal Structure

![Figure 4.2-1](diagrams/spmp/png/SPMP-2-internal-structure.png)
*Figure 4.2-1: Internal structure*

The team has four members. Two of them also hold a Scrum role: the Product Owner decides what is built and in what order, and approves completed features each sprint; the Scrum Master runs the meetings, tracks progress and removes blockers [R11 B6].

**Interfaces within the team** follow the support column of the effort table (Table 5.1-1): the backend supports the AI module with database integration and its APIs, the frontend supports the AI module with the chatbot and summary screens and the workflow with its pipeline screens, and the backend supports security with API authentication and deployment with operations [R11 B4].

**Supporting processes.** Quality assurance, testing and deployment belong to the Security, QA, and DevOps Engineer. Documentation is led by the Scrum Master. All members support testing and documentation [R11 B4, B6].

**Not defined in the original plan:** a project manager, a line of authority beyond the Product Owner's approval of features, and a named owner of configuration management. The sources assign these activities to roles such as "Dev" and "Lead" without naming the person.

## 4.3 Roles and Responsibilities

Table 4.3-1: Role and responsibilities [R11 B6]

| Team member | Role & responsibilities: SEM 1 | SEM 2 |
| --- | --- | --- |
| Abac, Ashlee Sean B. | **Security, QA, and DevOps Engineer.** Encrypt stored IP data and uploads. Enforce Data Privacy Act compliance in data handling and consent. Build role-based access control across Student, Adviser, KTTO and RDCO. Secure API endpoints and authentication. Run network traffic tests. Monitor latency, errors and stability under load. Validate RAG outputs against ground-truth data. Manage deployment on local servers and environment configuration. Set up logging, monitoring and backups. | Same; the original plan records no separate role |
| Adolfo, Lee Jasmin R. | **Frontend Engineer, Scrum Master.** Build the responsive interface, a dashboard for each role, the document upload interface with indexing feedback, the chatbot screens with source-linked responses, the full-text summary view and the real-time approval pipeline view. Keep the experience consistent across modules. Run sprint planning, daily standups, reviews and retrospectives. Track progress and timelines. Coordinate feedback from RDCO and KTTO. Remove blockers. | Same; the original plan records no separate role |
| Revalde, Jive Tyler I. | **AI and RAG Engineer.** Design the RAG pipeline with embeddings and a vector database. Implement chunking and semantic indexing. Extract metadata and keywords. Build the chatbot and the source-grounded summarizer. Optimize retrieval accuracy. Engineer prompts. Integrate RAG services with the backend APIs. Keep outputs auditable and traceable to sources. | Same; the original plan records no separate role |
| Zozobrado, Hermoine Joyce J. | **Backend and Systems Engineer, Product Owner.** Refactor the Django backend for high concurrency. Optimize queries and caching. Design and manage the SQL database. Build APIs for the frontend and RAG services. Implement the hierarchical workflow engine. Keep sessions stable under load. Define the product backlog from the research objectives. Prioritize features. Write user stories with acceptance criteria. Review and approve completed features each sprint. Align outputs with CIT-U research requirements. | Same; the original plan records no separate role |

The template's two semester columns are kept. The source gives one role per member and does not split them by semester.

Table 4.3-2: Activities and responsible parties [R4 §6]

| Activity | Student rep. | Developers | QA | Product / RDCO | IT / Security |
| --- | :---: | :---: | :---: | :---: | :---: |
| SRS clarification | I | C | I | **A/R** | I |
| Architecture / SDD | I | **R** | C | A | C |
| Implementation | I | **R** | C | I | I |
| Code review | I | **R** | C | I | C |
| Security review | I | R | C | I | **A** |
| User acceptance testing | C | C | **R** | **A** | I |
| Deployment / operations | I | C | I | I | **A/R** |

R = responsible, A = accountable, C = consulted, I = informed. The source names roles in this table, not persons.

---

# 5. Managerial Process Plans

## 5.1 Start-up Plan

### 5.1.1 Estimation Plan

**Method.** Each major feature was broken into development tasks, and hours were estimated per feature. The basis was the team's experience with the existing IPAMS code and with comparable work in the NarraLink project [R11 B4]. This is estimation by decomposition and analogy with local history.

Table 5.1-1: Effort estimate [R11 B4]

| # | Feature / module | Key tasks | Lead | Support | Hours |
| :---: | --- | --- | --- | --- | ---: |
| 1 | Backend Architecture Refactoring | Query optimization, caching, throttled load balancing, stable sessions under heavy load | Zozobrado | All members | 40 |
| 2 | Legacy Code Cleanup | Security audit; secret, environment and host configuration | Zozobrado | All members | 40 |
| 3 | Database Design & Vector DB Integration | SQL schema design, query optimization, vector database setup and backend integration | Zozobrado | Revalde (vector DB) | 24 |
| 4 | Backend APIs (Frontend & RAG Communication) | REST API design and implementation connecting frontend, RAG services and workflow engine | Zozobrado | Revalde (RAG APIs) | 40 |
| 5 | Hierarchical Workflow Engine | Approval routing (Student → Adviser → KTTO → RDCO), role states, notifications | Zozobrado | Adolfo (UI pipeline) | 30 |
| 6 | Semantic Indexing | PDF chunking, metadata extraction, embedding generation, vector store indexing | Revalde | Zozobrado (DB integration) | 30 |
| 7 | LLM and RAG pipeline integration | Natural-language query pipeline, retrieval chain, prompt engineering | Revalde | Adolfo (chatbot UI) | 80 |
| 8 | RAG Full-Text AI Summarizer | Full-document summarization, transparency and traceability | Revalde | Adolfo (summary UI) | 40 |
| 9 | Security and Compliance | Field-level encryption, strict RBAC for file views, token hardening, auto-logout, privacy consent gateway, audit logs | Abac | Zozobrado (API auth) | 72 |
| 10 | Deployment, Logging & Monitoring | Local server deployment, environment configuration, logging, backups, monitoring | Abac | Zozobrado (backend operations) | 40 |
| 11 | Testing & Validation | Load stress tests, RAG accuracy, unit and integration tests, usability surveys | Abac | All members | 40 |
| 12 | Responsive UI / UX Redesign | Mobile-first layouts, role dashboards, document upload interface, consistent experience across modules | Adolfo | Zozobrado (PO review) | 64 |
| 13 | Chatbot UI and Summary Display | Source-linked response rendering, full-text summary view with traceable sections | Adolfo | Revalde (RAG integration) | 20 |
| 14 | Approval Pipeline and Real-Time Dashboard | KPI widgets, live pipeline status per role, real-time updates for RDCO and KTTO | Adolfo | Zozobrado (PO alignment) | 40 |
| 15 | Scrum Ceremonies and Sprint Management | Sprint planning, standups, reviews, retrospectives, blocker resolution, RDCO/KTTO coordination | Adolfo | Zozobrado (backlog) | 28 |
| 16 | Documentation & Capstone Deliverables | SRS, SDD, SPMP, STD, Research Paper, user stories with acceptance criteria | Adolfo | All members | 30 |
| | **Total** | | | | **658** |

The wording of row 2 is generalized in this public document.

**Schedule estimate.** 28 weeks, stated as "1 semester" in the source [R11 B5]. The proposal says 1.5 semesters (Annex B).

**Cost estimate: Not defined in the original plan.** No planning document prices the hours, hardware or services. See Annex C for two drafts that were not used.

**Confidence level: Not defined in the original plan.** The estimate is a single figure with no range.

**Re-estimation: Not defined in the original plan.** The sources say the milestone dates would be adjusted when scope shifts [R10] but give no method or interval for re-estimating effort.

### 5.1.2 Staffing Plan

The project is staffed by its four student members for the whole 28 weeks. No hiring, transfer or contracting is planned.

Table 5.1-2: Estimated hours by lead

| Member | Skill | Rows led in Table 5.1-1 | Hours |
| --- | --- | :---: | ---: |
| Abac | Security, QA, DevOps | 9, 10, 11 | 152 |
| Adolfo | Frontend, Scrum Master | 12, 13, 14, 15, 16 | 182 |
| Revalde | AI and RAG | 6, 7, 8 | 150 |
| Zozobrado | Backend, Product Owner | 1, 2, 3, 4, 5 | 174 |
| **Total** | | | **658** |

*The totals by lead are computed for this document from Table 5.1-1.* The source gives each row one figure that also covers its supporting members, so these totals show who leads the hours, not how many hours each person works.

**Not defined in the original plan:** hours per week, hours per phase, and the number of people needed in each phase. The source gives hours per feature only.

### 5.1.3 Resource Acquisition Plan

The plan relies on these resources:

| Resource | Planned source | Responsible |
| --- | --- | --- |
| Server hardware | Existing CIT-U on-premise servers [R11 B2]. Buying hardware is out of scope [R4 §2.2] | CIT-U IT Administration |
| Load balancing | Cloud load balancers if local hardware ones are unavailable [R11 B2] | Not defined in the original plan |
| Email service | CIT-U IT [R4 §2.4] | IT |
| Language model and embedding services | Cloud services, under a monthly ceiling set by CIT-U IT Administration [R2 §2.5] | DevOps and developers [R4 §2.4] |
| Software | Frameworks and tools in Table 6.2-1 | Developers |
| Load-testing tool | Apache JMeter, assumed installed at CIT-U [R2 §2.5] | QA |

**Not defined in the original plan:** the points in the schedule when each resource is needed, and a purchasing process. The sources describe no purchase. Transport, office space, and administrative and janitorial services are also not mentioned.

### 5.1.4 Project Staff Training Plan

**Not defined in the original plan.** The sources plan no training for the team. The feasibility study relies on skills the team already has: Python and the Django framework [R11 B2]. Training of users is in clause 8.

## 5.2 Work Plan

### 5.2.1 Work Activities

The work breakdown structure is the engineering plan's: seven phases and 27 work packages [R4 §4].

![Figure 5.2-1](diagrams/spmp/png/SPMP-3-wbs.png)
*Figure 5.2-1: Work breakdown structure*

**Order.** Phases 1 and 2 are the first priority (P0), then workflow (P1), AI (P2) and administration and KPI (P3). Work packages 3.1 and 3.3 wait for sign-off of the workflow specification, 3.4 follows 3.1, 3.2 can start early, and 5.2 waits for the KPI specification [R4 §4].

The April schedule uses eight other phases. The two sets come from different documents, and neither refers to the other.

Table 5.2-1: How the two sets of phases relate

| Engineering plan (23 May 2026) | April schedule | Effort rows (Table 5.1-1) |
| --- | --- | --- |
| Phase 0 – Foundation | P1 – Planning & Design; P8 – Documentation & Submission | 16 |
| Phase 1 – Authentication and shell | P2 – Backend Refactoring; P4 – Security & Compliance; P6 – UI/UX Redesign | 1, 2, 4, 9, 12 |
| Phase 2 – Records and disclosure | P2; P4; P6 | 3, 4, 9, 12 |
| Phase 3 – Workflow | P5 – Workflow Engine & Dashboard | 5, 14 |
| Phase 4 – AI | P3 – RAG Pipeline Development | 6, 7, 8, 13 |
| Phase 5 – Administration and KPI | P5; P4 | 9, 14 |
| Phase 6 – Release and operations | P7 – Testing & Validation; P4 | 10, 11 |
| (no phase) | Scrum ceremonies, all weeks | 15 |

*This table is the reading of the compilers, made in November 2026. No source contains it.*

**Work-package detail.** The engineering plan gives each work package a name and, for most, the requirement it serves. **Resources, duration, work products and acceptance criteria per work package: Not defined in the original plan.** Acceptance is set per requirement and per gate instead (clauses 5.3.4 and 6.4).

### 5.2.2 Schedule Allocation

![Figure 5.2-2](diagrams/spmp/png/SPMP-4-gantt.png)
*Figure 5.2-2: Planned schedule*

Table 5.2-2: Phases and weeks [R11 B5]

| Phase | Key tasks | Start week | End week | Weeks (computed) |
| --- | --- | :---: | :---: | :---: |
| P1 – Planning & Design | Requirements, SRS, SDD, wireframes | 1 | 8 | 8 |
| P2 – Backend Refactoring | Query optimization, load balancing, schema design | 5 | 12 | 8 |
| P3 – RAG Pipeline Development | Indexing module, chatbot, AI summarizer | 7 | 18 | 12 |
| P4 – Security & Compliance | Encryption, security | 9 | 20 | 12 |
| P5 – Workflow Engine & Dashboard | Approval routing, role dashboards, KPI widgets | 11 | 18 | 8 |
| P6 – UI/UX Redesign | Mobile-responsive layouts, usability iterations | 11 | 26 | 16 |
| P7 – Testing & Validation | Network traffic tests, usability tests, unit and integration tests | 5 | 28 | 24 |
| P8 – Documentation & Submission | SRS, SDD, STD, Research Paper, defense | 1 | 28 | 28 |

**Concurrent work.** The busiest weeks are 11 and 12, when seven of the eight phases overlap (counted from the chart).

Table 5.2-3: Milestones [R4 §5]

| Milestone | Target | Exit criteria |
| --- | --- | --- |
| M0 – Engineering baseline | Week 0–1 | Documents published; local stack runs; traceability started |
| M1 – Authentication complete | Week 2–4 | FR-M1-01 and FR-M6-01 satisfied; role matrix tested |
| M2 – Disclosure MVP | Week 5–8 | FR-M1-02 end to end; consent gateway stub, or full, as legal review requires |
| M3 – Workflow alpha | To be set after the workflow specification | Generic approve and decline; the API enforces stages |
| M4 – AI beta | To be set | Indexing and chatbot, with a notice when AI is unavailable |
| M5 – Acceptance testing | To be set | Test plan executed; critical risks mitigated |
| M6 – Production | To be set | HTTPS (NFR-S3); audit retention configured (NFR-S5) |

The source calls these targets placeholders, to be adjusted to the academic calendar and team capacity. Its week numbers start from the engineering baseline and are not the week numbers of the April schedule. FR labels in this table are those of the traceability matrix [R9], which numbers some requirements differently from SRS 1.0 (Annex B).

**Not defined in the original plan:** calendar dates, the start date of week 1, and a critical path. The schedule is given in weeks only.

### 5.2.3 Resource Allocation

Personnel are allocated by feature, with one lead, the supporting members and hours per row (Table 5.1-1). The resources other than people are those in clauses 5.1.3 and 6.3 and are shared by all work activities.

**Not defined in the original plan:** resources itemized for each work package of the WBS. The hours were estimated in April by feature, and the WBS was written in May without hours.

### 5.2.4 Budget Allocation

**Not defined in the original plan.** No source allocates money to any work activity. Project Planning B2 limits the main costs to hardware and developer hours and does not price them, and SRS 1.0 leaves the ceiling for cloud services to CIT-U IT Administration. The only allocation is in hours, 658 in total (Table 5.1-1).

## 5.3 Control Plan

### 5.3.1 Requirements Control Plan

- **Baseline.** SRS 1.0 is the requirements baseline. Changes to it are recorded in its Change History table.
- **Traceability.** Every feature that ships maps to an FR or NFR of the SRS [R4 §1]. The matrix [R9] is updated in the same pull request as the feature, and each pull request names its requirement [R5 §4.3].
- **Starting work.** The requirement is identified, its matrix row is checked, and it must be testable. API and permission rules are stated before the interface is polished [R5 §2].
- **Change requests.** A gap is logged as an open decision or a new SRS change request [R5 §2.2]. A decision is recorded with its date when stakeholders decide.
- **Rule for unstable requirements.** Until the workflow (Module 5) and KPI (Module 7) specifications are settled, the team builds generic review queues and status labels that come from the API, and no RDCO or KTTO specific dashboards [R4 §10].
- **Prototyping.** Wireframes are part of design (Figure 6.1-1).

Table 5.3-1: Open requirement decisions, all pending on 23 May 2026 [R4 §10]

| ID | Topic | Options |
| --- | --- | --- |
| OD-01 | Order of the full review chain | SRS: Adviser → KTTO → ITSO → IERC → RDCO, or the shorter pipeline in the code |
| OD-02 | IERC role in the interface and database | Include or defer |
| OD-03 | KTTO routing fields | Minimal approval or full routing form |
| OD-04 | RDCO KPI metrics | Kanban only or full analytics |
| OD-05 | Digital signature capture | Checkbox with audit, or external signing |
| OD-06 | Consent legal text | Legal review required |

**Not defined in the original plan:** a change control board, and a procedure for measuring the effect of a requirement change on schedule, budget and resources. The sources name stakeholder decisions and pull-request review as the control.

### 5.3.2 Schedule Control Plan

Progress is checked against the exit criteria in Table 5.2-3 and the gates in Table 5.3-2. The Scrum Master tracks sprint progress and enforces timelines [R11 B6]. Sprint reviews happen every sprint, and at each sprint or milestone end the traceability matrix is updated and the risks are reviewed (gate G3). Milestone dates are moved when scope shifts, especially for Modules 5 and 7 [R10].

**Not defined in the original plan:** a threshold of delay that triggers corrective action, and a tool for comparing planned with actual progress.

### 5.3.3 Budget Control Plan

**Not defined in the original plan.** There is no budget to control (clause 5.2.4). The one planned control is the monthly ceiling for cloud services that CIT-U IT Administration was to define before deployment [R2 §2.5]. Earned value tracking and cost reporting intervals are not mentioned.

### 5.3.4 Quality Control Plan

Table 5.3-2: Quality gates [R5 §8]

| Gate | Criteria |
| --- | --- |
| G1 – Start implementation | Requirement traced; design notes or SDD section identified |
| G2 – Merge a pull request | Review approved; manual test notes; no secrets in the change |
| G3 – Sprint or milestone done | Traceability updated; risks reviewed |
| G4 – Acceptance-test entry | P0 features *Ready for UAT* in the matrix |
| G5 – Production | The success criteria in clause 6.4 |

**Before a merge** [R5 §5.1]: the normal path is tested by hand, at least one negative case is tested (wrong role or invalid input), and changes that touch authentication cause no regression in sign-in or sessions. **Design review** uses the checklist in [R5 §3.2]: primary and alternative flows, which roles may call each endpoint, audit events, a 360-pixel-wide layout for student forms, and no secrets in the frontend. **Audits and process assessment: Not defined in the original plan**, apart from the retrospective each sprint.

### 5.3.5 Reporting Plan

Table 5.3-3: Meetings [R5 §9]

| Meeting | How often | Outcome |
| --- | --- | --- |
| Sprint planning | Every two weeks | Requirements assigned |
| Daily standup | Optional | Blockers |
| Design or specification review | As needed for Modules 5 and 7 | Open decisions updated |
| Demonstration | End of sprint | Stakeholder feedback |
| Retrospective | End of sprint | Changes to the process |

Status is reported in the traceability matrix (status of each requirement), the risk register, the changelog and pull requests. The Scrum Master coordinates feedback from RDCO and KTTO [R11 B6], and the proposal plans regular feedback loops with CIT-U research directors [R12 Part 3].

**Not defined in the original plan:** report formats, and a reporting schedule to the adviser, the college or CIT-U outside the sprint demonstrations.

### 5.3.6 Metrics Collection Plan

Table 5.3-4: Metrics [R2 §3.3, R8, R9]

| Metric | Target | Method | When |
| --- | --- | --- | --- |
| Requirement status | All P0 requirements *Verified* for release | Traceability matrix | Each pull request |
| Open risks | No Critical or High without an accepted exception | Risk register | Each milestone |
| Defects by severity | No P1 open at release | GitHub Issues | Not defined in the original plan |
| Concurrent users (NFR-P1) | 100 users, 30 minutes, average within 2 seconds, no session failures | Apache JMeter | Before production |
| Page response (NFR-P2) | Within 2 seconds, 95th percentile | Apache JMeter | Not defined in the original plan |
| Chatbot response (NFR-P3) | Within 3 seconds, 95th percentile | 20 timed queries | Not defined in the original plan |
| Indexing time (NFR-P4) | Within 30 seconds for a 10-page, 10 MB PDF | 5 timed uploads | Not defined in the original plan |
| Uptime (NFR-R1) | 99.5% each month | Uptime monitor | One full semester in production |
| Usability (NFR-U1) | SUS mean of 75 or more | Survey of at least three role groups | Within two weeks of deployment |
| Submission time (NFR-U2) | 10 minutes after a one-hour introduction | Timed test, at least 5 students | Not defined in the original plan |
| Retrieval accuracy | Not defined in the original plan | Comparison with ground-truth data [R12] | Not defined in the original plan |
| User acceptance | Not defined in the original plan | TAM survey [R12] | After deployment |

**Effort actually spent: Not defined in the original plan.** No source plans to record hours worked.

### 5.3.7 Risk Management Plan

**Identification and review.** Risks were identified in the April planning document [R11 B3] and in the engineering plan [R4 §12], and security risks in a separate register [R7]. The risk register is reviewed at each milestone [R5 §7, R7] and each sprint review [R4 §11]. New risks are added when they are discovered, and mitigations are linked to pull requests [R7].

**Two rating scales are used, and they are kept as they are.** The April document rates likelihood and impact as Low, Medium or High. The security register rates each from 1 to 5 and multiplies them: 1–6 Low, 7–12 Medium, 13–19 High, 20–25 Critical. One cannot be converted to the other without inventing values.

Table 5.3-5: Project risks, April 2026 [R11 B3]

| Risk | Description | Likelihood | Impact | Mitigation |
| --- | --- | :---: | :---: | --- |
| Model hallucination | The language model gives inaccurate summaries or identifies incorrect information | Low | High | Source-linked summaries: every claim links to a paragraph in the source for human checking |
| Performance degradation | Heavy use at submission deadlines makes the system crash or lag | High | High | Load balancing and system design; refactor the legacy Django code |
| Low user adoption | Faculty find the AI features or interface too complex and return to manual forms | Medium | Medium | Iterative UI/UX design with regular feedback; TAM and SUS evaluation after deployment and before handover |
| Legacy code vulnerabilities | Weaknesses in the legacy code could expose the system's data | High | High | Thorough refactoring; proper environment files and configuration |
| Document access leakage | Confidential papers meant for advisers or RDCO are reached by students through a direct URL or ID | Medium | High | Strict role-based access control in views and APIs, checking the user's role against the document's ownership before serving content |

The description of the legacy code risk is generalized in this public document.

Table 5.3-6: Project risks, 23 May 2026 [R4 §12]

| Risk | Impact | Mitigation |
| --- | --- | --- |
| The workflow or KPI specification changes | Rework of the interface and API | Generic workflow interface; open-decision log; API versioning |
| AI scope grows | The core IP flow is delayed | AI in Phase 4 only; a notice when it is unavailable |
| Small team, knowledge held by one person | Delivery slips | Documents, traceability, code review |
| Security misconfiguration in production | Data breach | Security risk register; checklist before deployment |
| Email infrastructure incomplete | Accounts cannot be activated | Manual verification in development; email service in production |

**Security risks.** The security register [R7] is a separate document. It covers authentication, authorization, the workflow, data, transport, audit, uploads, the API, privacy, third parties, email, operations, dependencies and sessions. Its entries are not reproduced here. Risks scored 13 or higher are to be addressed before production, and Medium risks in beta. A risk may be accepted only under a recorded condition.

**Contingency: Not defined in the original plan**, beyond two fallbacks: when the cloud AI services fail, every non-AI feature keeps working and uploads wait for later indexing [R2 §2.5], and manual account verification covers missing email in development [R4 §12].

**Communicating risks to the acquirer: Not defined in the original plan**, beyond listing known limitations and open decisions in the acceptance-test package [R8 §10].

### 5.3.8 Project Closeout Plan

Closing the project depends on the release success criteria in clause 6.4, which include a runbook with backup, restore and incident contacts [R4 §13], and on the TAM and SUS evaluation before final handover [R11 B3]. The last planned activity of the schedule is the defense (P8, weeks 1–28).

**Not defined in the original plan:** staff reassignment (the members are students, and the sources do not discuss the time after the project), a plan for archiving project materials, a post-mortem at the end of the project, and a final report with lessons learned. The sprint retrospectives and the Research Paper are the nearest planned activities.

---

# 6. Technical Process Plans

## 6.1 Process Model

IRIS follows an **iterative, incremental** life cycle [R4 §3] managed with **Scrum in two-week sprints** [R11 B5, R12 Part 3].

![Figure 6.1-1](diagrams/spmp/png/SPMP-5-process-model.png)
*Figure 6.1-1: Process model*

- **Initiation** sets the scope, milestones and risks and ends when the plan is approved by the lead.
- **Requirements, design, implementation and verification** repeat for each feature or sprint [R5 §1].
- **Within a feature** the order is: model and migration; serializer and permissions; URL, view and tests; frontend API client and types; page and components; then traceability, frontend plan and changelog [R5 §4.5].
- **Deployment** goes to staging and then production, through the checklist in [R5 §6.2].
- **Operations** monitor, patch and check audit retention, and feed new requirements.
- **Baselines and approvals:** the SRS, the SDD and each tagged release. Pull requests need review approval, and production needs gate G5.

**Project termination activities:** see clause 5.3.8. **Tailoring of an organizational process model: Not defined in the original plan;** the sources refer to no CIT-U or CCS standard process.

## 6.2 Methods, Tools, and Techniques

**Development method:** Agile Scrum; API first, with permissions before interface [R5 §3].

Table 6.2-1: Planned technologies

| Area | Planned | Source |
| --- | --- | --- |
| Backend | Python, Django (5.0 or later), Django REST Framework | [R1, R4 §7] |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS | [R1, R4 §7] |
| Relational database | PostgreSQL 16 (14 or later) | [R3, R2] |
| Vector database | Qdrant, self-hosted on-premise | [R1] |
| Retrieval pipeline | LangChain | [R2, R3] |
| PDF text extraction | OpenDataLoader; PyMuPDF as fallback; Tesseract OCR third | [R1, R2] |
| Embeddings | sentence-transformers (SRS 1.0); `text-embedding-3-small` (SDD 1.0) | See Annex B |
| Language model | GPT-4.1-mini through a stateless API | [R3] |
| Reranking | Cohere Rerank | [R2, R3] |
| Background work | Celery 5.3 and Redis 7 | [R2] |
| Web server | NGINX 1.24, Gunicorn | [R2] |
| Authentication | JSON Web Tokens (djangorestframework-simplejwt), login lockout (django-axes) | [R1, R2] |
| Encryption at rest | Disk-level encryption (LUKS) | [R2, R3] |
| Other libraries named on 26 May 2026 | pyexcel (Excel import), WhiteNoise (static files) | [R1] |
| Deployment | Docker Compose | [R2] |
| Version control and review | Git, GitHub pull requests | [R5 §10] |
| Tests | pytest-django (planned), Playwright (planned), Vitest (optional) | [R8 §2] |
| Load test | Apache JMeter 5.6 | [R2] |

**Design notation.** Use case and activity diagrams and wireframes in the SRS; class, sequence, database schema and architecture diagrams in the SDD [R2, R3].

**Standards and policies.** SRS: IEEE Std 830-1998 (listed in its template). SDD: IEEE Std 1016-2009 [R3]. Coding standards are in [R5 §4.4]: Django and REST Framework patterns with permissions on every sensitive view, TypeScript in strict mode, role names that match between backend, frontend and database, secrets only in environment variables, and AI keys on the server only. SRS 1.0 adds layered Django architecture (NFR-M1), docstrings checked in CI (NFR-M2) and modular applications (NFR-M3).

## 6.3 Infrastructure Plan

Table 6.3-1: Environments [R4 §9, R5 §6.1]

| Environment | Purpose | Debug mode | Data |
| --- | --- | :---: | --- |
| Local | Developer machines | On | Seeded or disposable database |
| Staging | Integration and acceptance testing; from `develop` or a release tag | Off | Anonymized or synthetic |
| Production | CIT-U live; from `main` and a tag | Off | Real data, with backups |

Table 6.3-2: Planned server, all services in Docker Compose [R2 §3.1.1]

| Component | Specification |
| --- | --- |
| Processor | 8 cores, x86-64, 2.5 GHz or higher |
| Memory | 16 GB DDR4 |
| Storage | 500 GB NVMe SSD |
| Backup storage | 500 GB, a separate physical drive |
| Network | 1 Gbps internal, 100 Mbps external |
| Operating system | Ubuntu Server 22.04 LTS |

**Containers:** nginx, web (Django), celery-worker, db (PostgreSQL) and redis. **Backups:** PostgreSQL daily, PDF files weekly, kept for 30 days [R2 §3.1.1]. Secrets are kept in environment files or a vault and never committed [R4 §9].

**Policies and maintenance** [R5 §7]: security updates monthly (developers), backup verification monthly (IT), audit retention check quarterly (IT and lead), and risk review at each milestone (lead).

**Not defined in the original plan:** workstations, network, office space, physical security and administrative support for the team. The sources mention only developer machines and CIT-U servers.

## 6.4 Product Acceptance Plan

**Acceptance criteria** [R4 §13]. A release is ready when:

1. all P0 requirements in the traceability matrix are *Verified*;
2. NFR-S2, S3, S4 and S5 are addressed;
3. no Critical or High item is open in the security risk register without an accepted exception;
4. role boundary tests pass (for example, a student cannot approve);
5. designated CIT-U stakeholders sign off the acceptance test;
6. the runbook covers backup, restore and incident contact.

**Entry to acceptance testing** [R5 §5.2, R8 §4]: build deployed to staging or the agreed local setup; migrations applied; seed data documented; features marked ready in the matrix; known defects logged; role matrix executed; security checklist and risk register reviewed.

**Methods:** testing and demonstration. RDCO and KTTO receive the test environment address with one account per role, the printed role matrix results, a demonstration script (register, disclose, review, publish), the known limitations and the open decisions [R8 §10]. Results are recorded per requirement as Pass, Fail or Deferred, with comments and a signatory. Analysis and inspection methods are in clause 7.2.

**Formal agreement.** The standard requires acceptance criteria signed by the developing and acquiring organizations. **Not defined in the original plan:** the sources contain a sign-off form to be filled in [R8 §10], but no signed agreement was found.

---

# 7. Supporting Process Plans

The plans below are drawn from the engineering documents of 23 May 2026. **Schedules, budgets and resource requirements for each supporting process: Not defined in the original plan**, except where a clause states them.

## 7.1 Configuration Management Plan

**Identification.** All source code and engineering documents are in one Git repository on GitHub. Releases are tagged `vX.Y.Z` under semantic versioning [R5 §6.3, R10]. Documents carry a version and date.

**Branches** [R5 §4.1]: `main` (production-ready history), `develop` (optional integration), `feature/<name>`, `fix/<name>` and `docs/<name>`.

**Control.** Every change goes through a pull request that names its requirement, summarizes the change and gives test notes, with screenshots for interface changes. A reviewer checks access control on the API, the absence of credentials, and the documents. It is merged after approval [R5 §4.3]. Commits follow `<type>(<scope>): <short description>`.

**Status accounting.** The traceability matrix, the changelog and the commit history.

**Release management** [R5 §6.3]: freeze the scope and update the changelog; tag; deploy the backend and the frontend build; smoke-test sign-in, one record read and an audit log write; then monitor errors, lockouts and disk.

**Baselining.** The SRS and SDD are baselined by version; code by tagged release.

**Not defined in the original plan:** a change control board and a procedure for notifying others of a new baseline. Pull-request review and the changelog take their place.

## 7.2 Verification and Validation Plan

**Verification** (is it built right): traceability, design review with a checklist, code review, and the test levels below. **Validation** (is it the right product): acceptance testing, the JMeter load test, comparison of AI answers with ground-truth data, and the TAM and SUS surveys [R12 Part 3].

Table 7.2-1: Test levels [R8 §2]

| Level | Tool or method | Responsible | When |
| --- | --- | --- | --- |
| Unit | pytest (backend), Vitest (optional, frontend) | Developers | Per module |
| API / integration | pytest-django, REST Framework client, Postman collection | Developers, QA | Per endpoint |
| System / manual | Browser, one account per role | QA, developers | Per sprint |
| End to end | Playwright (planned) | QA | Before acceptance testing |
| Performance | Apache JMeter | QA, operations | Before production |
| User acceptance | Stakeholder scripts | CIT-U | Milestone M5 |
| Security | Role matrix and checklist | Developers, security | Before production |

The test plan holds the role matrix and the functional and non-functional cases [R8 §5–7]. It requires three negative tests: a student approving another user's record gets 403 and an audit entry; an unauthenticated request for records gets 401; and a locked account is refused after three failures.

**Independence.** The QA role is held by a team member who also develops the security and deployment work (Table 4.3-1), so verification inside the team is not independent. Acceptance testing by CIT-U is. **An independent verification organization: Not defined in the original plan.**

## 7.3 Documentation Plan

Documentation is led by Adolfo with all members supporting [R11 B4].

Table 7.3-1: Documents

| Document | Deliverable | Template or standard | Updated when | Source |
| --- | :---: | --- | --- | --- |
| SRS | Yes | CIT-U template; IEEE Std 830-1998 | Each change recorded in its Change History | [R2, R11] |
| SDD | Yes | IEEE Std 1016-2009 | Not defined in the original plan | [R3, R11] |
| SPMP | Yes | CIT-U template; IEEE Std 1058-1998 | See clause 1.2 | [R11, R14] |
| STD | Yes | Not defined in the original plan | Not defined in the original plan | [R11] |
| Research Paper | Yes | Not defined in the original plan | Not defined in the original plan | [R11] |
| User stories with acceptance criteria | Yes | Not defined in the original plan | Not defined in the original plan | [R11] |
| Engineering plan | No | None | Milestone or scope change | [R4 §11] |
| SDLC process | No | None | Process change | [R4 §11] |
| Security overview | No | None | New control or NFR | [R4 §11] |
| Security risk register | No | None | Each sprint review | [R4 §11] |
| Test plan | No | None | Before acceptance testing | [R4 §11] |
| Traceability matrix | No | None | Per requirement, in the pull request | [R4 §11] |
| API reference (future) | No | None | New endpoints | [R4 §11] |
| Changelog | No | Keep a Changelog 1.1.0 | Each release | [R4 §11, R10] |

**Not defined in the original plan:** who reviews each document, due dates for review copies and baselines, and a distribution list. The one recorded document review is the adviser's feedback on the SRS of 23 May 2026.

## 7.4 Quality Assurance Plan

Quality assurance rests on the gates in Table 5.3-2 and is the responsibility of the QA role. The processes support each other: verification (clause 7.2) supplies the evidence for the gates, configuration management (7.1) lets nothing merge without review, reviews (7.5) check designs and code, and problem resolution (7.6) feeds defects back into the sprint. The security side adds a checklist for each pull request and one for deployment [R6 §9–10].

**Not defined in the original plan:** process audits and an assessment of conformance to the process. The sprint retrospective is the only planned process check.

## 7.5 Reviews and Audits

| Review | Schedule | Who | Method |
| --- | --- | --- | --- |
| Specification and design review | As needed, for Modules 5 and 7 in particular | Team with stakeholders | Design checklist [R5 §3.2]; decision log |
| Developer peer review | Every pull request | Another developer | Pull-request checklist [R5 §4.3, R6 §9.1] |
| Management progress review | End of sprint | Team | Review and demonstration [R5 §9, R11 B6] |
| Joint review with the acquirer | End of sprint, and acceptance testing | RDCO, KTTO and the team | Demonstration; acceptance scripts |
| Risk review | Each milestone | Lead | Risk register |
| Quality assurance audit | Not defined in the original plan | – | – |
| Acquirer-conducted audit | Not defined in the original plan | – | – |

**External agencies that approve or regulate the product: Not defined in the original plan.** The sources name the law that applies, RA 10173, and no agency. A penetration test by a third party is recommended before production and is optional [R8 §1.3].

## 7.6 Problem Resolution Plan

Problems are tracked in GitHub Issues with the labels `bug`, `security` and `regression` [R8 §9].

Table 7.6-1: Defect and incident levels

| Level | Defects [R8 §9] | Agreement | Incidents in operation [R5 §7.1] | Response |
| :---: | --- | --- | --- | --- |
| P1 | Security bypass, data loss, production down | Fix before release | Suspected data breach, authentication bypass | Contain, rotate secrets, notify IT and security |
| P2 | Major feature broken | Fix in the current sprint | Service down | Restore from backup or restart workers |
| P3 | Minor interface problem or edge case | Backlog | AI or email degraded | Communicate; core paths work |
| P4 | Cosmetic | Backlog | – | – |

These severity levels P1–P4 are separate from the priorities P0–P3 and the phases P1–P8.

**Processing.** A defect is reported as an issue, given a severity, fixed on a `fix/` branch, reviewed and verified. A security incident follows [R6 §12]: identify the scope, contain, preserve the audit logs, notify CIT-U IT or the data protection contact, and update the risk register. The pull request is the configuration-management step.

**Not defined in the original plan:** who verifies a fix, separate reporting of the effort spent on problems and rework, and the part a change control board would play.

## 7.7 Subcontractor Management Plan

**Absent, with this justification.** The sources name no subcontractor. All work is done by the four members. Cloud AI services and open-source software are products and services used, not work contracted out. The conditions on the cloud services are in clause 1.1.2.

## 7.8 Process Improvement Plan

The team holds a retrospective at the end of each sprint, and its outcome is a change to the SDLC process document [R5 §9]. A post-release review follows each release [R5 §1].

**Not defined in the original plan:** a periodic assessment of the project as a whole, root-cause analysis of recurring problems, and improvement at the level of the organization.

---

# 8. Additional Plans

**Security.** The security overview [R6] sets the controls for authentication, sessions, authorization, data protection, audit and AI, with checklists for pull requests and deployment. The planned session limit is 30 minutes of inactivity, the lockout is 15 minutes after three failed sign-ins, and audit logs are kept at least 12 months and cannot be edited from any interface.

**Privacy.** Consent is captured before IP disclosure is processed and is logged [R6 §5.3]. The legal text of the consent is an open decision (OD-06). Raw files and personal information stay on-premise. Only anonymized extracted text goes to a cloud provider, which must not keep it [R2]. The security register adds that third-party AI processing is accepted only if CIT-U approves it in writing [R7].

**Safety: Not defined in the original plan.** The sources identify no safety requirement. IRIS controls no equipment.

**Installation.** Docker Compose on one CIT-U server (Table 6.3-2), through the checklist in [R5 §6.2].

**User training.** SRS 1.0 assumes a one-hour introduction before the timed usability test (NFR-U2) and documentation for faculty, officers and staff before rollout (§2.5). **A training schedule: Not defined in the original plan.**

**Integration.** With CIT-U authentication where available (clause 1.1.2). Integration with the enterprise resource planning and student information systems is out of scope.

**Data conversion.** SRS 1.0 assumes access to the IPAMS schema for refactoring and migration. **A conversion procedure: Not defined in the original plan.**

**Transition.** IPAMS is to be replaced. **A changeover plan: Not defined in the original plan.**

**Maintenance and support.** The recurring operations activities are in clause 6.3 and incident response in clause 7.6. **Who maintains IRIS after the project: Not defined in the original plan.**

---

# 9. Plan Annexes

The effort table and the risk tables are in the body (Tables 5.1-1, 5.3-5 and 5.3-6).

## Annex A: Conformance to IEEE Std 1058-1998

The document is **structured on** IEEE Std 1058-1998, because the CIT-U template is. It does not claim certification or full conformance. The standard is superseded: ISO/IEC/IEEE 16326:2009 replaced it, and ISO/IEC/IEEE 16326:2019, the active standard, replaced that one.

**Deviations in numbering:**

1. The template puts risk management and closeout at 5.3.7 and 5.3.8. The standard has them at 5.4 and 5.5. The template's order is kept.
2. The template prints two clauses numbered 6.3. Product acceptance is numbered **6.4** here, as in the standard.
3. The template prints "8.0 Additional Plans" in the style of a subclause of 7. It is clause **8** here, as in the standard.
4. The template has no signature page, change history, preface, or lists of figures and tables. The standard requires them, and they are added.
5. The template's roles table has five member rows. The team has four members.

"Met" means the clause has content from the sources. "Partly" means some of what the standard requires is not defined in the original plan. "Not defined" means none of it is.

| Clause (this document) | Standard | Result | Note |
| --- | :---: | :---: | --- |
| Title page | 4 | Met | Date, version and issuing organization |
| Signature page | 4 | Partly | Present, unsigned |
| Change history | 4 | Met | |
| Preface, contents, lists | 4 | Met | |
| 1.1.1 Purpose, scope and objectives | 1.1.1 | Met | |
| 1.1.2 Assumptions and constraints | 1.1.2 | Met | |
| 1.1.3 Project deliverables | 1.1.3 | Partly | No delivery terms |
| 1.1.4 Schedule and budget summary | 1.1.4 | Partly | No budget |
| 1.2 Evolution of plan | 1.2 | Partly | No schedule of updates or distribution |
| 2 References | 2 | Met | |
| 3 Definitions | 3 | Met | |
| 4.1 External structure | 4.1 | Partly | No signed project agreement. The standard calls it external interfaces |
| 4.2 Internal structure | 4.2 | Partly | No project manager or configuration management owner |
| 4.3 Roles and responsibilities | 4.3 | Met | |
| 5.1.1 Estimation plan | 5.1.1 | Partly | No cost, confidence level or re-estimation |
| 5.1.2 Staffing plan | 5.1.2 | Partly | No staffing by phase |
| 5.1.3 Resource acquisition plan | 5.1.3 | Partly | No timing |
| 5.1.4 Project staff training plan | 5.1.4 | Not defined | |
| 5.2.1 Work activities | 5.2.1 | Partly | No detail per work package |
| 5.2.2 Schedule allocation | 5.2.2 | Partly | Weeks only |
| 5.2.3 Resource allocation | 5.2.3 | Partly | By feature, not by work package |
| 5.2.4 Budget allocation | 5.2.4 | Not defined | |
| 5.3.1 Requirements control plan | 5.3.1 | Partly | No change control board |
| 5.3.2 Schedule control plan | 5.3.2 | Partly | No threshold for corrective action |
| 5.3.3 Budget control plan | 5.3.3 | Not defined | |
| 5.3.4 Quality control plan | 5.3.4 | Partly | No audits |
| 5.3.5 Reporting plan | 5.3.5 | Partly | No report formats |
| 5.3.6 Metrics collection plan | 5.3.6 | Partly | Some targets and frequencies missing |
| 5.3.7 Risk management plan | 5.4 | Partly | Little contingency planning |
| 5.3.8 Project closeout plan | 5.5 | Partly | Success criteria only |
| 6.1 Process model | 6.1 | Met | |
| 6.2 Methods, tools, and techniques | 6.2 | Met | |
| 6.3 Infrastructure plan | 6.3 | Partly | No facilities |
| 6.4 Product acceptance plan | 6.4 | Partly | No signed agreement |
| 7.1 Configuration management plan | 7.1 | Partly | No change control board |
| 7.2 Verification and validation plan | 7.2 | Partly | Not independent |
| 7.3 Documentation plan | 7.3 | Partly | No reviewers or due dates |
| 7.4 Quality assurance plan | 7.4 | Partly | No audits |
| 7.5 Reviews and audits | 7.5 | Partly | Joint reviews planned; no audits |
| 7.6 Problem resolution plan | 7.6 | Partly | No separate effort reporting |
| 7.7 Subcontractor management plan | 7.7 | Absent, justified | No subcontractors |
| 7.8 Process improvement plan | 7.8 | Partly | Retrospectives only |
| 8 Additional plans | 8 | Partly | Optional in the standard |
| 9 Annexes | Plan annexes | Met | |
| 10 Index | Plan index | Met | Optional in the standard |

The standard asks that the absence of a configuration management, verification and validation, quality assurance, joint review, problem resolution or subcontractor plan be justified. All are present except the subcontractor plan, which is justified in clause 7.7.

## Annex B: Disagreements Between the Planning Documents

The value used in the body is the latest up to 26 May 2026 (Preface). It is in bold. The documents are R1 (26 May), R2 and R3 (24 May), R4 to R10 (23 May), R11 (April) and R12 (March).

| # | Topic | Values in the documents |
| :---: | --- | --- |
| 1 | Duration | R12: 1.5 semesters. R11: **1 semester, 28 weeks** |
| 2 | Sprint length | R11: **two weeks**. R5: **sprint planning every two weeks**. R4 §2.3: weekly sprints or milestone-based delivery. R4 and R5 have the same date; the value two documents support is used |
| 3 | Process model name | R12, R11: Agile Scrum. R4: iterative incremental, "agile-friendly". **Both are used; they do not exclude each other** |
| 4 | Where AI runs | R12: local. R11: all AI on-premise, and no public cloud inference for sensitive IP documents. R2, R3: **stateless cloud inference on anonymized text** |
| 5 | Language model and embeddings | R4: Anthropic and sentence-transformers. R2: sentence-transformers. R3: **GPT-4.1-mini**; `text-embedding-3-small`. R2 and R3 disagree on embeddings, so both are shown in Table 6.2-1 |
| 6 | Vector database | R12, R11: not named. R2, R3: Qdrant Cloud. R1: **Qdrant, self-hosted on-premise** |
| 7 | Review route | R12, R11 B4: Student → Adviser → KTTO → RDCO. R11 B1: Adviser → KTTO/TBI → RDCO. R4 OD-01, R2 §1.2: Student → Adviser → KTTO → ITSO → IERC → RDCO. R2 §3.2.5.1: Adviser → KTTO or TBI → RDCO, with ITSO and IERC reading but not deciding. R1: **the route depends on the record type** |
| 8 | Reviewing offices | R12: KTTO and RDCO. R11, R6, R8: KTTO, RDCO, ITSO and TBI. R2: **KTTO, ITSO, IERC and RDCO**, with TBI in §3.2.5.1 |
| 9 | Number of requirements and modules | R2: 14 functional requirements in 6 modules. R3 §1.2: "seven core modules", then lists six. R1: **28 functional requirements in 7 modules** |
| 10 | What the module numbers mean | R4, R9: M2 is indexing, M3 the chatbot, M4 the summarizer. R2: **M2 is document lifecycle, M3 indexing, M4 the AI services**. FR-M1-02 is the disclosure form in R9 and request handling in R2 |
| 11 | KPI dashboard | R11, R12: in scope. R4: module M7, priority P3. R1: **Module 7, Phase 2** |
| 12 | Django version | R2, R3: 4.x. R1: **5.0 or later** |
| 13 | Existing code | R11, R2 §2.4: **refactor the IPAMS code**. No other value up to 26 May 2026; the repository's first commit is dated 19 May 2026 and the sources do not say how it relates to that code |
| 14 | Encryption at rest | R12, R11: field-level (AES-256 in R12). R6: by the operating system or volume. R2 NFR-S1, R3: **disk or file-system level** |
| 15 | Token signing | R12: HMAC-SHA512. R2, R3: **HMAC-SHA256** |
| 16 | Where the token travels | R3: HttpOnly cookie. R2 §3.1.3: **Authorization header**. The SRS comes first |
| 17 | PostgreSQL version | R4: 14 or later. R2: **14 or later**, with a version 16 container. R3: **16** |
| 18 | Team size | R4: two to six developers. R11: **four named members** |
| 19 | Phases | R11: **eight phases, P1–P8 (schedule)**. R4: **seven phases, 0–6 (WBS)**. Table 5.2-1 relates them |
| 20 | Standups | R11: daily. R5: **optional** |
| 21 | Risk review | R4 §11: each sprint review. R5, R7: each milestone. **Both are stated** |
| 22 | Date of SRS 1.0 | Its page header says 17/04/2026; its change history starts on 20 May 2026. **Both are stated** |
| 23 | Meaning of IRIS | R2 §1.3: "Intelligent Research Indexing System (Pending Finalization)". R2 cover, R4: **Intelligent Research & IP System** |
| 24 | Meaning of ITSO | R2 §1.3: Institutional Technology Support Office. R2 §2.2: **Innovation & Technology Support Office** |
| 25 | One member's name | R13: Jasmin Lee Adolfo. R11, R12: **Lee Jasmin R. Adolfo** |

**Notes**

1. **`docs/SRS.md` and `docs/SDD.md` in the repository were not used for their body text.** `docs/SRS.md` ends its change history on 26 May 2026, but the file was first committed on 31 August 2026. Its body describes pgvector and Docling, which appear in the dated documents from 30 May 2026, while its own entry of 26 May 2026 describes Qdrant. The 31 August files also describe eight modules. Only the dated change-history entry is used.
2. **Edits after the cut-off.** On 30 May 2026 (commit `6195132e`) the engineering plan was changed to six roles with IERC in place of TBI and to new module names (document lifecycle, semantic indexing, AI services), and module specifications that use pgvector and Docling were committed. They belong to the later version of this plan.
3. **Records of document work.** A task tracker of 16–22 May 2026 and two collaboration plans for writing the SRS and SDD exist. They plan the writing of those two documents, and both collaboration plans are for a team of three, so they are not used for staffing or schedule.
4. **The proposal exists in two forms.** The PDF of March 2026 is used. A later, undated copy in a shared document lists ITSO and IERC in the approval chain.
5. **The Project Planning document has an earlier draft**, saved about an hour before the final one on 7 April 2026. Its effort total is 753 hours, with different hours in several rows. Its leads for deployment and for Scrum are the same. The final copy (658 hours) is used.

## Annex C: Cost Drafts Not Used

Two drafts saved on 8 May 2026, *IPAMS Production Architecture & Scaling Plan* and *IRIS Comprehensive System Architecture Document*, contain estimates of hardware and running costs. They are not used, and their figures are not repeated, for these reasons:

- neither shows approval by the team, the adviser or CIT-U;
- they disagree with each other by a wide margin and use different currencies;
- one describes a system with payments, subscriptions and a native mobile application, which the project excludes (clause 1.1.1);
- one prices hardware for running models locally, which SRS 1.0 rules out on cost;
- no later planning document adopts either estimate.

The budget therefore stays **Not defined in the original plan**.

## Annex D: What the Original Plan Does Not Define

| Clause | Not defined in the original plan |
| --- | --- |
| 1.1.3 | Delivery dates, places, quantities, media and packaging |
| 1.1.4, 5.1.1, 5.2.4, 5.3.3 | Budget, cost estimate and budget control |
| 1.2 | Scheduled updates of the SPMP; dissemination |
| 4.1 | A signed project agreement |
| 4.2 | A project manager; a line of authority; a configuration management owner |
| 4.3 | Roles by semester |
| 5.1.1 | Confidence level; re-estimation |
| 5.1.2 | Hours per week; hours and people per phase |
| 5.1.3 | Timing of acquisition; purchasing process; who arranges load balancing |
| 5.1.4 | Staff training |
| 5.2.1 | Resources, duration, work products and acceptance criteria per work package |
| 5.2.2 | Calendar dates; start date; critical path |
| 5.2.3 | Resources per work package |
| 5.3.1, 7.1, 7.6 | A change control board; impact of requirement changes |
| 5.3.2 | Threshold for corrective action; a tool for planned against actual |
| 5.3.4, 7.4, 7.5 | Audits and process assessment |
| 5.3.5 | Report formats; reporting outside the team |
| 5.3.6 | Some targets and frequencies; actual effort |
| 5.3.7 | Contingency plans; communicating risk to the acquirer |
| 5.3.8 | Staff reassignment; archiving; post-mortem; final report |
| 6.1 | Tailoring of an organizational process model |
| 6.3 | Workstations, network, office space, physical security, administrative support |
| 6.4 | A signed agreement on acceptance criteria |
| 7 | Schedule, budget and resources for each supporting process |
| 7.1 | Notification of new baselines |
| 7.2 | An independent verification organization |
| 7.3 | Reviewers, due dates, distribution; templates of the STD and the Research Paper |
| 7.5 | Agencies that approve or regulate the product |
| 7.6 | Who verifies a fix; separate reporting of rework effort |
| 7.8 | Periodic assessment; root-cause analysis; organizational improvement |
| 8 | Safety; training schedule; data conversion; changeover; maintenance after the project |

---

# 10. Index

Numbers are clauses; letters are annexes.

| Term | Clauses |
| --- | --- |
| Acceptance testing | 1.1.1, 3, 4.1, 5.3.4, 5.3.7, 6.4, 7.2 |
| Acquirer | 4.1, 5.3.7, 6.4, 7.5, D |
| Adviser | 4.1, B |
| Apache JMeter | 1.1.1, 1.1.2, 5.1.3, 5.3.6, 6.2, 7.2 |
| Baseline | 5.2.2, 5.3.1, 7.1 |
| Branches (Git) | 1.2, 7.1, 7.6 |
| Budget | 1.1.4, 5.3.3, A, D |
| Change control board | 5.3.1, 7.1, 7.6, A, D |
| Changelog | 2, 5.3.5, 6.1, 7.1, 7.3 |
| Chatbot | 1.1.1, 4.2, 4.3, 5.1.1, 5.2.2, 5.3.6, B |
| Closeout | 5.3.8, A |
| Cloud services | 1.1.1, 1.1.2, 4.1, 5.1.3, 7.7, B |
| Configuration management | 4.2, 7.1, 7.4, A, D |
| Consent | 1.1.1, 1.1.2, 4.3, 5.1.1, 5.2.2, 5.3.1, 8 |
| Data Privacy Act (RA 10173) | 1.1.1, 1.1.2, 2, 3, 4.3, 7.5 |
| Deliverables | 1.1.3, 1.2, 5.1.1, 7.3, A |
| Django | 1.1.2, 6.2 |
| Documentation | 4.2, 7.3 |
| Effort | 1.1.4, 5.1.1, D |
| Gantt chart (schedule) | 1.1.4, 1.2, 5.2.1, 5.2.2, A, B, D |
| Gates (G1–G5) | 3, 5.2.1, 5.3.2, 5.3.4, 6.1, 7.4 |
| Hallucination | 5.3.7 |
| IERC | 1.1.1, 1.1.2, 3, 4.1, 5.3.1, B |
| IPAMS | 1.1.1, 1.1.2, 3, 5.1.1, 8, B, C |
| ITSO | 1.1.2, 3, 4.1, 5.3.1, B |
| KPI | 1.1.1, 5.2.1, 5.3.1 |
| KTTO | 1.1.2, 4.3, 5.1.1, 5.3.1, B |
| LangChain | 6.2 |
| Load balancing | 5.1.1, 5.1.3, 5.2.2, 5.3.7, D |
| Metrics | 1.1.1, 1.1.2, 4.1, 5.3.1, 5.3.6, A |
| Milestones | 1.2, 5.2.2, 5.3.2, B |
| Open decisions | 1.2, 3, 5.3.1, 5.3.5, 5.3.7, 6.4, 8, B |
| PostgreSQL | 1.1.2, 6.2, 6.3, B |
| Product Owner | 4.2, 4.3, 5.1.2 |
| Proposal, the (R12) | 1.1.1, 2, 5.3.5, 5.3.6, 6.1, 7.2, B |
| Pull request | 5.3.1, 7.1, 7.5 |
| Qdrant | 1.1.2, 6.2, B |
| Quality assurance | 4.2, 4.3, 5.1.2, 5.1.3, 7.2, 7.4, 7.5, A |
| RDCO | 1.1.2, 4.1, 4.3, 5.1.1, 5.3.1, B |
| Requirements | 1.1.1, 2, 3, 4.1, 5.2.1, 5.2.2, 5.3.1, 5.3.5, 5.3.6, 6.1, 6.4, B |
| Retrospective | 4.3, 5.1.1, 5.3.4, 5.3.5, 5.3.8, 7.4, 7.8, A |
| Risk | 5.3.6, 5.3.7, 6.4, 7.5, A |
| Role-based access control | 1.1.1, 3, 4.3, 5.1.1, 5.3.7 |
| Roles | 1.1.1, 4.2, 4.3, 5.1.1, 5.2.2, 5.3.4, 5.3.7, 6.4, 7.2, A |
| Scrum | 4.2 |
| SDD | 5.2.2, 6.2, B |
| Security | 2, 4.2, 4.3, 5.1.1, 5.2.2, 5.3.7, 6.3, 6.4, 7.2, 7.3, 7.6, 8 |
| Sprint | 4.3, 5.1.1, 5.3.2, 5.3.4, 5.3.5, 6.1, 7.4, 7.5, B |
| SRS | 3, 4.1, 5.2.2, 5.3.1, 6.2, 7.3, 8, B |
| Staffing | 1.1.2, 5.1.2, 5.1.4, 5.3.8, 8, A, B, D |
| Subcontractors | 4.1, 7.7, A |
| Summarizer | 1.1.1, 4.3, 5.1.1, 5.2.2, 7.1, B |
| System Usability Scale (SUS) | 1.1.1, 3, 5.3.6, 5.3.7, 5.3.8, 7.2 |
| TBI | 3, B |
| Technology Acceptance Model (TAM) | 1.1.1, 3, 5.3.6, 5.3.7, 5.3.8, 7.2 |
| Traceability | 2, 5.2.2 |
| Training | 5.1.4, 8, A, D |
| Vector database | 1.1.2, 4.3, 5.1.1, 6.2, B |
| Verification and validation | 3, 5.3.7, 7.2, A |
| Work breakdown structure | 3, 5.2.1, 5.2.3, B |
