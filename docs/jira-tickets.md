# Jira tickets

The 1,335 tickets of the team's Jira project `IR`, as they stood on 25 December 2026. The project itself needs a Jira account, so this page is for readers without one.

This is a copy, not a live view: Jira is where tickets change. Requirements and decisions are in [`adr/`](adr/README.md), never here.

Left out: 6 open tickets about security work that isn't finished, and 4 created by mistake.

| Status | Tickets |
| --- | ---: |
| [In Progress](#in-progress) | 20 |
| [In Review](#in-review) | 26 |
| [To Do](#to-do) | 155 |
| [Deferred Until Validation](#deferred-until-validation) | 9 |
| [Done](#done) | 1,085 |
| [Closed](#closed) | 38 |
| [Duplicate](#duplicate) | 2 |

## In Progress

| Ticket | Type | Title |
| --- | --- | --- |
| IR-1460 | Task | Clean up the codebase: remove noise comments, unused code and unused files, with no change in behaviour |
| IR-1434 | Subtask | Run the evaluation on the new question set: collect answers and commit the held-out search comparison and two-grader report |
| IR-1414 | Task | Re-run STD 3.0's manual cases as scripted runs at the v3 pin (78c45730) |
| IR-1354 | Task | One style for every sub-tab and filter row, taken from My Library |
| IR-1292 | Story | Labels: Submit for review for students, labelled Discover icons, reviewer emails, record actions under the byline, quieter selection and focus |
| IR-1259 | Subtask | Guidelines redesign: one comparison table of documents by record type |
| IR-1140 | Task | Show the Paper tab on Overview for reviewers; hide it only while Review is active |
| IR-1026 | Bug | Center the loading icon in the available page area |
| IR-1022 | Task | Section D diagrams redrawn for the printed report: one size, compact layouts, right-angle connectors |
| IR-977 | Story | Spec: TBI (Technology Business Incubator) becomes a specialist office with its own staff |
| IR-920 | Epic | S2 Epic: Frontend UI/UX Redesign |
| IR-900 | Story | Frontend security and privacy hygiene |
| IR-894 | Story | Frontend browser e2e and journey tests, run automatically |
| IR-887 | Task | Refine Discover page color hierarchy |
| IR-870 | Story | Review workspace: anchored threads, Version text and files, comparison, and publishing an Unlisted paper |
| IR-753 | Subtask | Review and freeze long-context evaluation cases before collection |
| IR-671 | Epic | S2 Epic: Backend |
| IR-518 | Epic | S2 Epic: Frontend |
| IR-146 | Epic | S2 Epic F: RAG / AI Pipeline |
| IR-123 | Bug | RA 10173 consent notice needs DPO review, and existing consent needs re-collecting |

## In Review

| Ticket | Type | Title |
| --- | --- | --- |
| IR-1467 | Subtask | Remove or merge unused docs, and remove the unused conversations API call |
| IR-1466 | Subtask | Clean up the AI runtime service, end-to-end tests and scripts |
| IR-1465 | Subtask | Clean up the frontend, part 2: the other screens, shared components, hooks and libraries |
| IR-1464 | Subtask | Clean up the frontend, part 1: records, publish, review and Ask IRIS screens |
| IR-1463 | Subtask | Clean up the backend outside the AI app: records, reviews, documents, accounts and core |
| IR-1462 | Subtask | Clean up the backend AI app, part 2: evaluation, evidence, extraction, chunking and commands |
| IR-1461 | Subtask | Clean up the backend AI app, part 1: answers, retrieval, providers and resilience |
| IR-1459 | Subtask | UniLink F2 · Frontend: Discoverable switch, Proposals tab in Discover, and papers to build on |
| IR-1458 | Subtask | UniLink F1 · Frontend: submit an idea or proposal and read its gaps, matches and "More to consider" |
| IR-1457 | Subtask | UniLink A3 · AI: test data, scoring command and rating guide on UK and US award summaries |
| IR-1456 | Subtask | UniLink A2 · AI: match proposals in both directions, pick the top three, and find papers to build on |
| IR-1455 | Subtask | UniLink A1 · AI: read a proposal, check its quotes and find what it is missing |
| IR-1454 | Subtask | UniLink B2 · Backend: submission and results API, notices to both teams, and removal |
| IR-1453 | Subtask | UniLink B1 · Backend: the rule for what AI may read, the data model and the Discoverable setting |
| IR-1378 | Subtask | Validate dark-mode accessibility and regression coverage |
| IR-1367 | Task | Write STD v3 (Software Test Document for SRS v3, at the v3 pin) |
| IR-1358 | Task | Write STD version 2.0 (Software Test Document, SRS v2 at 93bf89f4) |
| IR-1357 | Task | Write SPMP version 1.0 (the original project plan) |
| IR-1353 | Task | One page margin and width for every page except Ask IRIS |
| IR-1275 | Task | Write SRS v2 and SDD v2 (MVP scope) |
| IR-1046 | Task | Owner uploads the revised manuscript directly from the Revision requested card |
| IR-1045 | Task | Let a reviewer discard an unsent Request Revision draft |
| IR-1014 | Task | First-boot script for an IRIS server: Docker, swap, the code and the DuckDNS address |
| IR-1013 | Task | CloudFormation stack for the IRIS demo server: instance, firewall, fixed IP and access |
| IR-888 | Task | Expand the paper Overview abstract reading column |
| IR-154 | Subtask | C · Production configuration, secrets and CORS |

## To Do

| Ticket | Type | Title |
| --- | --- | --- |
| IR-1452 | Story | Spec: UniLink — AI finds what a proposal is missing and connects it with proposals that have it |
| IR-1445 | Task | Remove deleted accounts' Ask IRIS conversations every day, without a person running the command |
| IR-1443 | Bug | Source snippets show table rows with \| between cells |
| IR-1395 | Bug | The admin Sessions page has no route, so no one can open it |
| IR-1359 | Task | SRS v2 / SDD v2 and the code at 2d8d4e4a disagree in six places (found writing STD v1.0) |
| IR-1348 | Task | 3 · Frontend: Useful / Not useful on the paper page and vote counts on Discover cards |
| IR-1347 | Task | 2 · Backend: RecordVote model, vote API and counts on records |
| IR-1345 | Epic | Votes on published papers: Useful / Not useful |
| IR-1343 | Story | Let a writer retract their own sent Conversation comment or reply |
| IR-1295 | Story | Remove the internal "(ADR-047)" from the stored hand-back reason shown on review cards |
| IR-1293 | Story | Sidebar: My Submissions is its own item for authors; My Library keeps saved papers |
| IR-1251 | Task | Tests: two IR-974 tests fail intermittently under load (Guidelines scroll, My Templates add) |
| IR-1239 | Subtask | 7 · When the server can't grant research, Ask IRIS says it isn't set up, once |
| IR-1232 | Task | A reader can rename and pin their Ask IRIS conversations |
| IR-1231 | Task | setup\_env.py gives a local stack working reader-grant settings, so Ask IRIS answers after setup |
| IR-1230 | Task | The runtime edge grant tells "Ask IRIS isn't set up" apart from "you may not read this" |
| IR-1185 | Story | Wording the server sends reads as plain words: readiness, AI Overview, remarks, Accepted vs Approved |
| IR-1183 | Story | Phone: the Review tab starts with the paper, and My Library's tabs all fit |
| IR-1179 | Story | "Open review" names one act only: starting a review |
| IR-1176 | Subtask | B · CLAUDE.md claims about the AI gateway and runtime are checked against the code |
| IR-1175 | Subtask | A · ADR files have unique numbers |
| IR-1174 | Subtask | A · A person checks whether each cited passage supports the sentence that cites it |
| IR-1171 | Subtask | N · Vectors of retired chunk sets, deleted passages and retired embedding spaces leave the index |
| IR-1170 | Subtask | M · The AI runtime's Voyage calls reuse one HTTP connection |
| IR-1169 | Story | Spec: Documentation and the ADR index match the AI runtime |
| IR-1165 | Subtask | B · A number is supported only by the passages its own sentence cites |
| IR-1164 | Subtask | B · The page shows the finished answer when the run ends, without a one-second poll |
| IR-1163 | Subtask | A · Cited sources are rechecked in one read before an answer is committed |
| IR-1157 | Subtask | C · Planning and focus calls do not spend the research budget |
| IR-1155 | Story | Spec: Less waiting at the end of an answer — one source recheck, and no one-second poll |
| IR-1153 | Story | Words split at a line end are whole again in the text the agent searches and quotes |
| IR-1151 | Story | Spec: Sound answer checks and a research budget spent on research |
| IR-1148 | Bug | The Core journeys stack can't start or sign in: no gateway secret in make-env, and @cit.edu logins since IR-1067 |
| IR-1129 | Story | Optional: the reader is served a pre-built "CIT-U" copy of each manuscript version |
| IR-1124 | Subtask | L · Find the smallest search result that keeps answers right — five, eight or ten passages |
| IR-1123 | Subtask | K · A search across the repository returns passages from several papers, not ten from one |
| IR-1122 | Subtask | J · A search result says how strong its matches are, so the agent stops searching a corpus that does not hold the answer |
| IR-1121 | Story | Do meaning search and reranking change the answers? Compare keyword-only, hybrid and reranked on correctness, cost and time |
| IR-1119 | Story | Long conversations are measured: the compaction-then-exact-detail family (F09) runs on the agent |
| IR-1118 | Story | How long a reader waits for the first visible word, and how often the checks change a draft — measure, then decide what to show |
| IR-1117 | Story | Measure whether search turns need as much model reasoning as the answer turn |
| IR-1116 | Story | A run's repeated prompt is billed at the cached rate — measure the cached share, keep the prefix stable, then decide the default |
| IR-1115 | Story | The model client stays open across a run's calls instead of reconnecting for each one |
| IR-1114 | Story | The first search runs before the first model call, so an evidence question needs one model call fewer |
| IR-1113 | Story | Every run records where its time and money went — queue, each model call, each tool call, Voyage, checks |
| IR-1111 | Subtask | I · Paper-first sees more than the abstract |
| IR-1110 | Subtask | H · A repeated question is embedded once across runs |
| IR-1109 | Subtask | G · A Voyage outage costs one timeout, not one per search |
| IR-1108 | Subtask | F · The JSON-casting vector read is removed |
| IR-1107 | Subtask | D · Passage and Record vectors are stored typed when a paper is indexed |
| IR-1106 | Subtask | C · The agent's search becomes its own module, with no behaviour change |
| IR-1105 | Subtask | B · Measure the agent's search time at 40, 1,000 and 5,000 papers |
| IR-1104 | Subtask | A · ADR-049 amendment: typed vectors, the in-database nearest-Passage read, scan mode and the shared query cache |
| IR-1103 | Story | Spec: Indexed evidence search — the agent's search reads typed, indexed vectors under the same read policy |
| IR-1070 | Subtask | 3 · seed\_demo has TBI staff, who share KTTO's commercialization papers |
| IR-1069 | Subtask | 2 · The interface has the TBI role, and shows the shared step as "KTTO / TBI" (frontend) |
| IR-1068 | Subtask | 1 · A TBI role shares KTTO's commercialization step: one pool and one clearance, shown as "KTTO / TBI" (backend) |
| IR-1066 | Epic | SWE2 Documentation Deliverables |
| IR-1036 | Task | "Your devices" screen: a person lists and signs out their own sessions (blocked by IR-124) |
| IR-1035 | Task | Split the oversized page components and the single 1,500-line records type file |
| IR-1034 | Task | Move the remaining hand-written forms onto react-hook-form and Zod with shared validation rules |
| IR-1033 | Task | Keep notification state in step with the server: refetch on focus, and recover when a mark-read fails |
| IR-1032 | Task | Decide the server-state approach for screen reads (amend ADR-061) |
| IR-1031 | Task | One role and capability source: remove the colliding role hooks, local staff helpers and dead role-era screens |
| IR-1030 | Task | Move the hand-rolled queue and console tables onto the shared DataTable |
| IR-1029 | Task | Forced-state browser tests for the screens that have none, and the confirmed state gaps found on the way |
| IR-1027 | Task | Regression suite for token refresh through the real API client: simultaneous 401s, rotation, logout, reload, expiry, revoked session |
| IR-1010 | Subtask | Decide · How a Version's text stored as "no text" by a reader bug is read again once deployed |
| IR-992 | Task | Review text reader: backlog of safe misreads for the next rules version (RULES\_VERSION 3) |
| IR-991 | Story | Calibrate fusion weights in the agent's search toward the vector read that measures better |
| IR-990 | Story | Measure keyword, paper-first and flat search separately and fused in the agent's search |
| IR-976 | Story | Spec: RDCO adds a record type, with its workflow rules and requirements |
| IR-951 | Task | seed\_demo gives its in-review papers a manuscript, so review can be tested without hand-built records |
| IR-943 | Subtask | Record observed load timings for the key screens, with no pass/fail verdict |
| IR-942 | Subtask | Smoke check of the built frontend image behind nginx |
| IR-941 | Subtask | Contract check, slice 3: the remaining read endpoints the screens depend on |
| IR-940 | Subtask | Contract check, slice 2: the non-streaming AI endpoints the UI calls |
| IR-936 | Subtask | Plan and migrate the frontend to react-router-dom 7 |
| IR-919 | Subtask | Bundle composition report: why the entry chunk is about 1 MB |
| IR-903 | Subtask | Browser test: Ask IRIS question, citation, follow-up and reload |
| IR-901 | Story | Frontend build, performance and delivery |
| IR-899 | Story | API integration, typed contracts and session handling |
| IR-896 | Story | Frontend accessibility acceptance (WCAG 2.1 AA) |
| IR-883 | Task | Remove the LlamaExtract Publish suggestions (no AI auto-fill) |
| IR-808 | Epic | S2 Epic: Commercialization and Sustainability |
| IR-807 | Epic | Unassigned |
| IR-806 | Story | Deploy IRIS to a temporary server and seed the validation environment |
| IR-805 | Epic | S2 Epic: Deployment |
| IR-802 | Subtask | D · Uploaded files stay on the server, and the S3 leftovers go |
| IR-755 | Subtask | Collect human-reviewed quality and approved capacity evidence |
| IR-742 | Subtask | Rehearse one-writer cutover and version-compatible rollback |
| IR-698 | Subtask | 4 · Suspending an account needs a reason, and the person is emailed when it is suspended and lifted |
| IR-694 | Story | Spec: Public profiles and people search |
| IR-687 | Epic | S2 Epic: QA & Security |
| IR-506 | Subtask | Delete list\_unassigned\_intake once every deployment is past reviews/0016 |
| IR-494 | Subtask | I · Production rollout of selective evidence routing |
| IR-492 | Subtask | H · Reader-visible pilot of selective evidence routing |
| IR-491 | Subtask | G · Ungrounded answer path, behind a flag that is off |
| IR-490 | Subtask | F · Evidence policy chain in shadow |
| IR-488 | Subtask | D · Held-out evidence-routing comparison and decider choice |
| IR-441 | Task | E · Search reads indexed vectors under the read policy (was: replace the fixed hnsw.ef\_search depth with pgvector iterative scan) |
| IR-438 | Subtask | Fusion substitutes candidates instead of widening them — decide and measure the union |
| IR-421 | Subtask | 26 · Discoverable Proposals |
| IR-402 | Subtask | L · Measure each technique, set the defaults, and switch on only what earned it |
| IR-396 | Subtask | F · A question the corpus cannot answer gets "nothing relevant" instead of a confident guess |
| IR-389 | Subtask | F · Describe a Figure with a vision model, reversing ADR-025's no-description decision |
| IR-330 | Task | Capture LLM token usage per Turn, for cost visibility and rate-limit proximity |
| IR-311 | Subtask | D · Open Discoverable proposals: collaboration notifications and owner match list |
| IR-309 | Subtask | B · The Adviser sees overlapping Proposals |
| IR-306 | Subtask | E · A dated landscape snapshot for written work |
| IR-305 | Subtask | D · Ask a landscape question in Ask IRIS |
| IR-304 | Subtask | C · What is being submitted, and what is being read |
| IR-303 | Subtask | B · Areas that have gone quiet |
| IR-302 | Subtask | A · A Research landscape you can look at |
| IR-292 | Subtask | D · Render a Figure by cropping the source PDF |
| IR-291 | Subtask | C · Formulas stay whole and keep their context |
| IR-286 | Task | Upgrade: classify Figures by type during extraction |
| IR-214 | Bug | Signup asks users to consent to a Terms of Service and a Privacy Policy that do not exist |
| IR-189 | Subtask | D · Get adviser confirmation on the Docling-serve amendment |
| IR-188 | Subtask | C · Fix the dead links and incorporate P0-10 findings |
| IR-187 | Subtask | B · Write the SRS amendments and update the SDD service table |
| IR-186 | Subtask | A · List every descope needing an SRS/SDD amendment |
| IR-185 | Subtask | D · Write up the baseline with sources and declared gaps |
| IR-184 | Subtask | C · Document current re-review behavior after a decline |
| IR-183 | Subtask | B · Gather turnaround and resubmission data |
| IR-182 | Subtask | A · Map the current manual process with RDCO |
| IR-181 | Subtask | C · Produce the prioritized gap list |
| IR-180 | Subtask | B · Record and categorize findings |
| IR-179 | Subtask | A · Run validation sessions per respondent type |
| IR-178 | Subtask | C · Pilot-test the questionnaire and guides, then revise |
| IR-177 | Subtask | B · Draft interview guides per respondent type |
| IR-176 | Subtask | A · Build the stakeholder questionnaire in MS Forms |
| IR-175 | Subtask | D · Schedule the Week 1-2 validation sessions |
| IR-174 | Subtask | C · Get written pilot commitment with named participants and dates |
| IR-173 | Subtask | B · Recruit participants across all 4 respondent categories |
| IR-172 | Subtask | A · Approach RDCO and office reviewers for participation |
| IR-168 | Subtask | C · Health checks and error reporting |
| IR-167 | Subtask | B · Backups and a rehearsed restore |
| IR-151 | Story | Production hardening |
| IR-104 | Story | C-06 Pitch deck and commercial defence preparation |
| IR-103 | Story | C-05 Market and competitor analysis |
| IR-102 | Story | C-04 Lean Canvas and Business Model Canvas |
| IR-101 | Story | C-03 Willingness-to-pay and pricing validation |
| IR-100 | Story | C-02 Customer discovery and problem validation |
| IR-99 | Story | C-01 Customer onboarding, usage monitoring and payment evidence |
| IR-96 | Story | Usability evidence with participants (NFR-U1, NFR-U2) and screen-reader pass |
| IR-95 | Story | P2-06 NFR evidence — performance and reliability |
| IR-80 | Story | P1-12 Final evaluation execution |
| IR-79 | Story | P1-11 Scenario-based evaluation design |
| IR-68 | Story | P0-12 Week 3 SRS and SDD refactor |
| IR-67 | Story | P0-11 Collect the manual-process baseline |
| IR-66 | Story | P0-10 Conduct initial stakeholder validation and record feedback |
| IR-65 | Story | P0-08 Design the MVP validation instrument |
| IR-64 | Story | P0-09 Recruit stakeholders and secure written pilot commitment |
| IR-55 | Epic | S2 Epic D: MVP Validation and Research Evaluation |

## Deferred Until Validation

| Ticket | Type | Title |
| --- | --- | --- |
| IR-1294 | Story | Session expiry: one line above the sign-in form, and signing in returns you where you were |
| IR-1159 | Subtask | A · A reader rates an answer up or down |
| IR-582 | Subtask | 5 · Semantic candidates in For you (deferred until a real indexed corpus) |
| IR-401 | Subtask | K · A reader can say an answer was bad — and it changes no ranking |
| IR-307 | Story | Proposal similarity — collaboration matching and novelty checks (ADR-029) |
| IR-301 | Story | Research landscape — corpus-level questions in Ask IRIS (ADR-027) |
| IR-288 | Story | Figures and formulas in Ask IRIS answers (ADR-025) |
| IR-278 | Task | Acquire a real CIT-U corpus for RAG evaluation |
| IR-118 | Story | Request templates — deferred from MVP pending office validation |

## Done

| Ticket | Type | Title |
| --- | --- | --- |
| IR-1451 | Task | Simplify how a Figure looks in an answer |
| IR-1450 | Task | Ask IRIS and Paper Chat draw a chart from a table of values a paper states |
| IR-1449 | Task | IRIS checks a table's values against the passages its rows cite, and stores them for a chart |
| IR-1448 | Task | Ask IRIS writes a cited table instead of a chart typed with text characters |
| IR-1447 | Task | Reserve long Ask IRIS prompts at the model's long-prompt price |
| IR-1446 | Bug | Ask IRIS discards a finished answer when its repair does not fit the model's window |
| IR-1444 | Task | Let a reader attach their own images to a question in Ask IRIS and Paper Chat |
| IR-1442 | Task | Remove the unused live-candidates and streaming answer views |
| IR-1441 | Task | Ask IRIS shows an exact breakdown as an interactive chart under the answer |
| IR-1440 | Task | Let the answering model look at a paper's Figure when a question needs it |
| IR-1439 | Task | Attach printed captions the extractor labelled as ordinary text to their Figures |
| IR-1438 | Task | Ask IRIS writes formulas as LaTeX |
| IR-1437 | Bug | Formulas and code in AI answers lose their square brackets |
| IR-1436 | Task | Bump parse5 to 8.1.1 or later to clear GHSA-wp8c-jm64-5g84 in the Security gate |
| IR-1435 | Subtask | CI job installs requirements/evaluation.txt and runs the Ragas tests that otherwise skip |
| IR-1433 | Subtask | Retrieval harness for the AI runtime: measure the search readers actually use |
| IR-1432 | Subtask | Two-grader answer-quality verdict: an answer passes only when IRIS's grader and Ragas both pass it |
| IR-1431 | Subtask | Pooling: grade unlabelled top-10 passages after each comparison, and report the distractor share |
| IR-1430 | Subtask | New graded question set: 200+ questions with graded passages, reference answers and a held-out part |
| IR-1429 | Subtask | Grader agreement and headline check: Ragas against IRIS's grader, and final-set recall against answer correctness |
| IR-1428 | Subtask | eval\_ragas: score a stored answer-quality run with Ragas, offline and locked |
| IR-1427 | Subtask | Ragas spike: measure calls, tokens and structured-output compatibility on stored answers |
| IR-1426 | Subtask | Fix the six proxy\_starter labels that name papers by outdated short titles, and re-audit the set |
| IR-1425 | Subtask | ranx comparisons: export runs as TREC qrels and run files, and eval\_compare reports paired tests and confidence intervals |
| IR-1424 | Subtask | eval\_retrieval records each label's rank and reports hit@10, MRR@10 and nDCG@10 |
| IR-1423 | Subtask | ADR-079: two evaluation headlines, two required graders (IRIS and Ragas) and one graded question set |
| IR-1422 | Story | Spec: comprehensive, accurate RAG evaluation with ranx and Ragas (ADR-079) |
| IR-1421 | Task | Correct STD 3.0 to the latest recorded results and add the final user evaluation |
| IR-1420 | Task | Correct the final documents to the latest recorded results |
| IR-1419 | Bug | Appearance choice in the account menu does nothing on a normal click |
| IR-1418 | Task | Add a Redis service to the backend CI job so the dispatch test runs |
| IR-1417 | Bug | Sign-up Continue ignores a click until the registration policy has loaded; the core journey fails on f48edb0c |
| IR-1416 | Task | SRS, SDD and STD v3: re-pin to main after IR-1413 and confirm L-12's build |
| IR-1415 | Task | README: describe the review flow as ADR-078 changed it |
| IR-1413 | Task | The Adviser routes a Thesis or Project to the offices or straight to RDCO; RDCO reviews last |
| IR-1412 | Task | Add "Also published in" while publishing; those entries go public with the paper, and the Overview shows them under the abstract |
| IR-1411 | Task | Record ClamAV's memory during a signature update, measured on the demo host |
| IR-1410 | Task | Rewrite the README: correct, complete setup and an accurate overview |
| IR-1409 | Bug | Fix white Review panel in dark mode |
| IR-1408 | Bug | Use profile photos in the sidebar and published-paper comments |
| IR-1407 | Task | Calls & Conferences: one search bar and one Filters button; each call its own spaced card |
| IR-1406 | Bug | Fix keyboard scrolling in the privacy notice and validate signup email on step 1 |
| IR-1405 | Story | Publish asks and summarizes fields by record type |
| IR-1404 | Task | Polish appearance selector with Light, Dark and System visual preview tiles |
| IR-1403 | Story | A calmer Documents tab: grouped, one line per document, each request shown once |
| IR-1402 | Task | Write the requirements inventory and traceability matrix for SRS v2 and SRS v3 |
| IR-1401 | Story | The owner's next steps in one card above Record details; a paper in review shows only review information |
| IR-1400 | Task | Polish submitted proposal continuation link as a filled maroon navigation button |
| IR-1399 | Task | Make "Request documents" in review a maroon button with a + |
| IR-1398 | Bug | Continued Proposal draft delete dialog has no confirm action |
| IR-1397 | Story | RDCO adds, renames, retires and restores Areas in Setup |
| IR-1396 | Subtask | Review workspace tour: once per account, in Help, with each role's action steps |
| IR-1394 | Subtask | RDCO Setup and System Admin tours (Users, Retention, Audit Log) |
| IR-1393 | Subtask | Reviewer tours: My Reviews and the Office Console |
| IR-1392 | Subtask | Tours for any role: usePageTour, Help's list per role, backend keys |
| IR-1391 | Bug | Ask IRIS scrolls to the start of the latest answer |
| IR-1390 | Bug | Only RDCO can import records and download the import template |
| IR-1389 | Bug | Continue buttons disappear from an approved Proposal after closing Publish |
| IR-1388 | Story | Research performance dashboard for System Admin |
| IR-1387 | Story | "Also published in" for papers published elsewhere |
| IR-1386 | Story | Add co-owners by searching their name |
| IR-1385 | Story | Guided tours for advisers, office staff, RDCO and System Admin |
| IR-1384 | Bug | Finishing a tour started from the Guided tours list returns to the list |
| IR-1383 | Story | Show document descriptions in the Publish window |
| IR-1382 | Story | Clear next steps after revisions are requested |
| IR-1381 | Story | A template on a document request |
| IR-1380 | Story | RDCO adds, edits and retires record types |
| IR-1379 | Bug | Ask IRIS shows an unchecked or previous answer while a new answer is written |
| IR-1377 | Subtask | Apply dark mode to authentication and role-based workspaces |
| IR-1376 | Subtask | Apply dark mode to Ask IRIS and Paper Chat |
| IR-1375 | Subtask | Apply dark mode to research discovery and reading surfaces |
| IR-1374 | Subtask | Migrate shared UI components to semantic theme tokens |
| IR-1373 | Subtask | Implement appearance controls and theme-aware application shell |
| IR-1372 | Subtask | Implement theme resolution and preference persistence |
| IR-1371 | Subtask | Define dark-mode design tokens and semantic colors |
| IR-1370 | Story | Spec: System-wide dark mode — appearance preference, semantic theme tokens, and consistent reading surfaces |
| IR-1369 | Bug | Core journeys: two scripts out of date at 93bf89f4 (removed document Accept; Discover tour card) |
| IR-1368 | Task | Write the final SPMP: the plan as carried out, with the MVP validation results |
| IR-1366 | Task | Write SRS v3 and SDD v3 (system as built after 2d8d4e4a, with MVP validation feedback) |
| IR-1365 | Task | Pop-ups' close X shows even when the icon font doesn't load |
| IR-1364 | Task | Sign-up pop-ups: one X closes them, without a red outline when they open |
| IR-1362 | Bug | Core journeys: keep the stack log when startup fails, and recheck ClamAV's memory limit during an update (GitHub issue #1043) |
| IR-1361 | Bug | CI Security gate blocks every PR on cross-spawn GHSA-ghv9-86vm-4v8m: move to the fixed release |
| IR-1360 | Task | Say what IRIS stands for: "Intelligent Research and IP System" under the logo and in the entry footer |
| IR-1356 | Story | A paper's IP is in application, and ITSO moves each IP document through For Application, Reviewed, Filed, Approved or Disapproved |
| IR-1355 | Task | Correct the office roles: ITSO reviews IP, KTTO and TBI review commercialization (amend ADR-068 and the routing hints) |
| IR-1352 | Task | Tighten sign-in and register spacing and remove Help from register |
| IR-1351 | Task | Discover, Audit log, analytics, user lists and people pages refetch when you return to the tab |
| IR-1350 | Task | Reported comments and account deletion requests update live, and the Reported comments count stops going stale |
| IR-1349 | Task | Student tours: a "Don't show tours again" tickbox on the tour card, switchable in Settings › Help |
| IR-1346 | Task | 1 · ADR for votes on published papers, the Vote glossary entry and the ADR-062 amendment |
| IR-1344 | Task | Guided tour highlight: show its maroon outline and use a smaller corner |
| IR-1342 | Task | Guided tours for newly registered students: each page once, and Publish, replayed from Settings |
| IR-1341 | Task | Comment in the paper reader is greyed out until the reviewer's review is started |
| IR-1340 | Task | RDCO's review footer finishes with one Finish review…, and Add a colleague moves under the reviewer's own office in Details → Reviewers |
| IR-1339 | Story | A published paper opened from Discover looks the same to its author and reviewers as to any reader; its review opens from My Library or My Reviews |
| IR-1338 | Story | Requested documents count as supplied once sent: no Accept or Reject, and a New badge until a reviewer opens them |
| IR-1337 | Story | Sidebar: My Reviews and My Templates move under a heading for the user's role |
| IR-1336 | Story | Review tab: an unstarted review is covered in grey with Start review in the middle, which replaces Open review |
| IR-1335 | Bug | My Library shifts sideways when switching tabs, as the scrollbar comes and goes |
| IR-1334 | Task | Fix the scheduled core-journeys run failing on main (GitHub issue #972) |
| IR-1333 | Task | Record four accepted ADR amendments (ADR-022, ADR-044, ADR-064, ADR-065) |
| IR-1332 | Story | Documents tab: Remove is a maroon trash-can icon, like a draft's in My Library |
| IR-1331 | Task | Reading history opens in a pop-up: compact rows, select papers to clear, confirm, no Pause |
| IR-1330 | Story | Documents tab: a document's newest version is downloaded from its row in the versions list only |
| IR-1329 | Story | My Library's tabs use the sidebar's corner radius, not full pills |
| IR-1328 | Task | My Library Overview: keep the line under the side-card headings when the cards are empty |
| IR-1327 | Story | The sign-in error and Account locked pop-ups close with an X, not a Close button |
| IR-1326 | Task | Notes and highlights on published papers only, and none in Review |
| IR-1325 | Task | My Library layout tweaks; document requests go with Finish review; Upload only on what was asked |
| IR-1324 | Task | My Library tabs: open toolbars, folder tiles, Saved calls search, Title Case tabs |
| IR-1323 | Task | My Library Overview: reading cards under Waiting on you, fixed-size and scrollable |
| IR-1322 | Task | Request changes: one reviewer request for revisions and documents, sent by the owner in one submit |
| IR-1321 | Task | My Library Overview: Waiting on you takes the Reading shelf's place |
| IR-1320 | Task | Deploys update the AI schema (iris\_ai) before the AI services start |
| IR-1319 | Bug | My Library is slow to load for an Adviser: /records/mine/ takes \~0.5 s even when empty |
| IR-1318 | Task | Upload what reviewers ask for, and submit the new version, in the Documents tab |
| IR-1317 | Bug | An owner can delete a wrong supporting document, including its first upload, and from the Publish form |
| IR-1316 | Task | Ask IRIS knows what "recent" means, from the upload, completion and publication dates of published papers |
| IR-1315 | Task | RDCO Setup: Add a requirement at the top, in a popup form that discards everything on close |
| IR-1314 | Bug | Empty pages flash a placeholder of content they don't have (Calls & Conferences, My Library) |
| IR-1313 | Bug | Filter boxes keep one width: size each to its longest option so the row doesn't shift |
| IR-1312 | Bug | Publish: ask before leaving by Back, reload or tab close, and save before "Keep as draft" closes |
| IR-1311 | Story | My Library: one library rail instead of tabs, chips and a folder dropdown, with row actions in ⋯ menus |
| IR-1310 | Task | Show the number of records waiting on you on the My Library sidebar item |
| IR-1309 | Task | Make the Review workspace tour explain how a review is done, step by step |
| IR-1308 | Task | Make each notification row a link instead of an Open button |
| IR-1307 | Bug | Account menu: truncate a long email instead of wrapping it |
| IR-1306 | Task | Ask IRIS and AI Overview UI polish: activity indicator, answer Markdown, history sidebar, starter prompts |
| IR-1305 | Task | Show Cite only on published papers |
| IR-1304 | Task | Move Edit profile from Profile into a Settings tab |
| IR-1303 | Task | Sign-in and sign-up errors don't move the form |
| IR-1302 | Task | Request download: the same pill spacing on the reader and in My Library |
| IR-1301 | Task | Publish: show the close questions as popup modals, not an inline box |
| IR-1300 | Task | Ask IRIS answers fully under research-14, measured against research-13 |
| IR-1299 | Task | Workflow analytics: handbook layout and ruled tables |
| IR-1298 | Task | Setup: handbook layout for record types, requirements and Notice |
| IR-1297 | Task | Guidelines: show one record type at a time |
| IR-1296 | Task | Pin Ask IRIS to openai/gpt-6-luna without the :floor suffix |
| IR-1291 | Story | Office console shows each review as a stacked card on a phone |
| IR-1290 | Story | Status colours: green for cleared and kept, amber for in review and reset, maroon outline for attention |
| IR-1289 | Task | A requester sees their role and call requests decided live |
| IR-1288 | Task | Move Notifications from the sidebar header bell to a sidebar menu item |
| IR-1287 | Task | The paper page's review, routing and documents panels update live |
| IR-1286 | Bug | One transient model failure ends a whole Ask IRIS answer, and nothing logs why |
| IR-1285 | Bug | Ask IRIS fails on every question after migrate: ai/0049 reads added\_by\_id the verifier role was never granted |
| IR-1284 | Task | Review comments update live for everyone reading the review |
| IR-1283 | Bug | Edit profile: a photo change enables Save and is saved only by Save |
| IR-1282 | Task | Withdraw and delete a paper in review from My Library, by a trash can like a draft's |
| IR-1281 | Task | Remove Help from the sign-in page's header |
| IR-1280 | Bug | Ask IRIS and Paper Chat answers lose their markdown when delivered after failed repairs: paragraphs merge into one block |
| IR-1279 | Task | Bring back the trash can on My Library's draft rows, under Updated |
| IR-1278 | Story | Ask IRIS reads a paper's recorded details (authors, Adviser, years, type, Area, keywords, abstract) with paper\_details under research-13 |
| IR-1277 | Bug | Record types come back in a random order, so Publish can show Project first |
| IR-1276 | Task | Widen the sidebar to 256 px so no item wraps to two lines |
| IR-1274 | Bug | Profile paper cards never show the first-page thumbnail |
| IR-1273 | Story | Paper View: a Record revoked after Submit new version or Open review lands on not-found |
| IR-1272 | Task | Mark the UI/UX audit roadmap complete and record the decisions that superseded it |
| IR-1271 | Subtask | 5 · Paper View: Overview, Paper and Review are section components and the page only composes them |
| IR-1270 | Subtask | 4 · Paper View: one hook controls the Ask IRIS and Notes side panel |
| IR-1269 | Subtask | 3 · Paper View: one place owns the view URL and citation landing |
| IR-1268 | Subtask | 2 · Paper View: one hook loads the Record, retries and refreshes it |
| IR-1267 | Subtask | 1 · Paper View: move the IP tagger and loading skeletons into their own modules |
| IR-1266 | Story | Split Paper View into a thin page over focused hooks and section components, with no change in behaviour |
| IR-1265 | Task | Entry pages: sign in and register fit a short laptop screen at 100% zoom |
| IR-1264 | Task | Record Overview: lighter owner view, people pills, status in Record details, title sized by length |
| IR-1263 | Bug | Sign in and sign-up: the lede sentence under the headline runs the full width of the screen |
| IR-1262 | Bug | Sign-up is slow to open: "Still working… Loading sign-up…" after Create an account |
| IR-1261 | Task | My Library rows open their record when clicked; Delete draft moves into the row's ⋯ menu |
| IR-1260 | Story | Sidebar: a visible panel button collapses and expands the sidebar |
| IR-1258 | Bug | Continue draft in My Library opens the Publish form over Discover instead of staying in My Library |
| IR-1257 | Task | Ask IRIS: the conversation search box has a fill at rest, not only on hover |
| IR-1256 | Task | Deleting a draft asks in a pop-up, and My Library's drafts get a red trash-can button |
| IR-1255 | Task | Pages start with their title: remove the "Discover / …" breadcrumb above every page |
| IR-1254 | Task | Request documents lives only on the Documents tab, not in the review footer's ⋯ menu |
| IR-1253 | Task | Ask IRIS: conversation rows stay one line with "…" and a ⋯ menu for Pin, Rename and Delete |
| IR-1252 | Task | Only a published paper reaches the AI: every AI path, Ask IRIS included, is gated on publication and the disclosure gate |
| IR-1250 | Task | Local dev: one command to run the production build against the local stack |
| IR-1249 | Task | Performance: fetch Discover's reference lists once per session instead of on every visit |
| IR-1248 | Task | Performance: load each screen's code on demand instead of in the main bundle |
| IR-1247 | Task | Performance: keep pdf.js out of the main bundle by lazy-loading the reader in Publish's preview |
| IR-1246 | Task | Settings on a phone: show every section, so the open one (Help) is never scrolled out of view |
| IR-1245 | Task | Settings: open Help as a Settings section instead of leaving for a separate page |
| IR-1244 | Task | Paper View: remove the Documents box and its Manage documents link from the Overview rail |
| IR-1243 | Task | My Reviews: show Overdue only as a filter, apart from the sort chips |
| IR-1242 | Bug | After a sign-out, the next sign-in lands on its home page, never on the page the previous account left open |
| IR-1241 | Bug | Discover thumbnails download each whole paper and record a download for every row |
| IR-1240 | Subtask | 8 · Ask IRIS works on the Vite dev server, not only through nginx |
| IR-1238 | Subtask | 6 · A conversation list that fails to load offers Try again, and every error shows once |
| IR-1237 | Subtask | 5 · Clicking a citation opens a Sources panel at the cited passage |
| IR-1236 | Subtask | 4 · While IRIS researches, the page shows what the run reports it is doing, with Stop |
| IR-1234 | Subtask | 2 · One New conversation control on screen at a time, and Ask IRIS says "conversation" everywhere |
| IR-1233 | Subtask | 1 · The conversations pane opens and closes in place, with one toggle and a collapsed strip |
| IR-1229 | Story | Spec: Ask IRIS page redesign — conversations open and close in place, one New conversation, honest states, sources beside the answer |
| IR-1227 | Subtask | A draft opens in the Publish form and is its submitter's alone |
| IR-1226 | Task | Acting on a review takes a seat; a removed Adviser stops reading it |
| IR-1225 | Bug | The two-line text-selection smoke test fails on CI but not locally |
| IR-1223 | Task | Accept GHSA-fc5q-39xc-vjpf (picomatch ReDoS) in the security gate until a fixed release exists |
| IR-1222 | Story | Stay signed in across tabs and browser restarts: the refresh token moves to a secure cookie, with "Keep me signed in" for 30 days |
| IR-1221 | Story | Long text is justified, starting with the paper Overview's abstract |
| IR-1220 | Subtask | 7 · Supplementary files accept only PDF, Word, PNG and JPG |
| IR-1219 | Story | Make every screen's text fill its box, reflow on resize, and never be cut off or hidden |
| IR-1218 | Task | Write the "text fills its box and is never cut off" rule into DESIGN.md and CODING\_STANDARDS.md |
| IR-1217 | Story | Help leaves the sidebar and opens from Settings |
| IR-1216 | Story | Workflow analytics moves out of My Reviews into the RDCO section, for RDCO only |
| IR-1215 | Story | A signed-in person who opens the login page goes straight to their home page |
| IR-1214 | Bug | The version menu beside the review page's title shows even when the paper has only version 1 |
| IR-1213 | Story | Spec: pages update live when papers, reviews and requests change, with no manual refresh |
| IR-1212 | Story | The Conversation tab's first entry says only "Submitted on \<date\>", without the abstract |
| IR-1211 | Story | My Reviews' list button says "Examine review", so it isn't confused with the review page's own "Open review" |
| IR-1210 | Bug | My Reviews' "Overdue only" filter stays highlighted when switching tabs, unlike the other filters |
| IR-1209 | Bug | Selecting text in the paper reader jumps to other text with the slightest cursor move |
| IR-1208 | Story | An Adviser's My Reviews shows a count of reviews waiting, like RDCO's queues do |
| IR-1207 | Bug | After sign-in, a saved address the new account can't open lands on "this page is not for you" instead of its home page |
| IR-1206 | Subtask | 6 · The author's Review uses the reviewers' frame: title beside Back, no header, and Readiness becomes the first tab |
| IR-1205 | Bug | Watermark letters are drawn at different heights |
| IR-1204 | Subtask | 5 · Reviewers comment on a whole document |
| IR-1203 | Subtask | 5 · A Documents tab for authors and reviewers, and documents open in the reader |
| IR-1202 | Subtask | 3 · Details keeps only who and what, and Version history lists each Version's documents |
| IR-1201 | Subtask | 2 · Each rejection's reason is saved on the upload it rejected |
| IR-1200 | Subtask | 1 · Advisers read and download the documents of the papers they advise |
| IR-1199 | Story | Spec: a Documents tab on the review page opens every submitted document in the reader, and Details keeps only who and what |
| IR-1198 | Story | Watermark reads "PROPERTY OF CIT-U / DO NOT DISTRIBUTE" on downloaded copies and in the reader |
| IR-1197 | Task | Sign-in: the session-ended and password-changed notices open as a dialog in front of the page |
| IR-1196 | Subtask | C · research-11: paper text is delimited, titles leave the reader's role, and the agent is told it is data |
| IR-1195 | Story | Show a change in the paper: highlight it, centre it, focus it |
| IR-1194 | Story | Conversation comments are plain discussion; threads are review items a reviewer posts now or saves as a draft |
| IR-1193 | Task | Restyle the review Details tab to the sidebar mockup |
| IR-1192 | Story | Review thread replies show who wrote them as the Conversation tab does: avatar, name, party label, date, and a reply count |
| IR-1191 | Story | Review thread shows the authors' answer in its history, in date order, not in a separate box |
| IR-1190 | Story | Discover toolbar is one row, with Publish, on desktop and phone |
| IR-1189 | Story | My feeds leaves Discover |
| IR-1188 | Story | Discover: one filter panel holds filters and Areas |
| IR-1187 | Story | Discover: one sort dropdown replaces the For you / Latest / Trending tabs |
| IR-1186 | Story | Users: "Last active" shows real sign-ins, or the column goes |
| IR-1184 | Story | A keyboard user can skip the sidebar to the page's content |
| IR-1181 | Story | My Reviews shows no zero-count chips and no sort chips over an empty list |
| IR-1180 | Task | Sentence case and naming leftovers: RDCO pages, Workflow analytics, Ask IRIS placeholder, Trending |
| IR-1178 | Bug | Record details panel cuts off its values when it scrolls |
| IR-1177 | Bug | Docker dev frontend (:5173) cannot log in: Vite proxy targets localhost inside the container |
| IR-1173 | Subtask | B · Decide: delimited sources, a data-not-instructions rule and the ADR amendment |
| IR-1172 | Subtask | A · Check how paper text and answer links reach the agent and the reader |
| IR-1168 | Subtask | C · A follow-up sees which Turn it is answering and what that Turn cited |
| IR-1167 | Subtask | E · A reader downloads a Conversation as Markdown |
| IR-1166 | Subtask | B · One coherent instruction text replaces the nine appended versions |
| IR-1162 | Subtask | D · A reader asks a question again, or edits it and resends |
| IR-1161 | Subtask | C · A reader searches their past Conversations |
| IR-1160 | Subtask | B · A reader renames a Conversation |
| IR-1158 | Subtask | A · Every text sent to the model is defined in one module, with no change to any existing version |
| IR-1156 | Subtask | A · Titles are checked as titles and quotations as quotations |
| IR-1154 | Story | Spec: Reader controls in Ask IRIS — rate an answer, rename, search, ask again and export |
| IR-1152 | Story | Spec: One clear set of agent instructions, and follow-ups that see their sources |
| IR-1150 | Subtask | Measure the per-paper share (RUNS\_PAPER\_SHARE) for the runtime's search |
| IR-1149 | Subtask | Formula LaTeX and descriptions indexed by default (AI\_FORMULA\_TEXT\_INDEXED on) |
| IR-1147 | Subtask | Measure structural merging short sections across headings |
| IR-1145 | Task | ADR-070 (proposed): whether to run more than one backend container behind nginx |
| IR-1144 | Task | Record Overview: align the page left with Record details pinned right |
| IR-1143 | Bug | Find-in-paper match highlight hides the matched word in the PDF reader |
| IR-1142 | Task | Record overview byline looks like the prototype: plain author names, Adviser beside them, program line |
| IR-1141 | Story | Discover list rows show the paper's real first page in the thumbnail, not a drawn template |
| IR-1139 | Story | Review actions follow the prototype for every role: footer menu, Finish your review, Threads toolbar, Changes tab, and RDCO's Accept & publish shown while embargoed |
| IR-1138 | Story | RDCO tools follow the prototype: queue counts in the sidebar, and the Import, Users, Role/Download/Delete request and Notices pages |
| IR-1137 | Story | Notifications look like the prototype: bell popover, All / Unread page grouped by day, and Notifications in the account menu |
| IR-1136 | Story | Office console is reachable by every coordinator and looks like the prototype: one table, assign, reassign, extend |
| IR-1135 | Story | My Reviews looks like the prototype: counted tabs, sort and outcome chips, Mine / All of office, links to the console |
| IR-1134 | Story | Help page looks like the prototype |
| IR-1133 | Story | Profile pages look like the prototype: "how others see you" note, one header, Papers and Advised lists |
| IR-1132 | Story | Every page sits on white, as Discover does: Library, Calls & Conferences, Ask IRIS, My Reviews and the rest |
| IR-1131 | Story | Review workspace looks like the prototype: pull-request timeline, header, tab counts, footer, threads and Details |
| IR-1128 | Story | The paper reader draws "CIT-U" and the reader's name over every page it shows |
| IR-1127 | Bug | The downloaded copy's "CIT-U" mark is hidden on papers that paint a white page background |
| IR-1126 | Subtask | Describe figures with Unstructured's image-description enrichment instead of a separate model call |
| IR-1125 | Subtask | Measure what the reranker should read for figures with no caption |
| IR-1120 | Story | A citation names the page its words are on — classify the 40% of page misses before fixing anything |
| IR-1112 | Story | Text inside a paper cannot instruct the agent — check the exposure, then decide |
| IR-1102 | Subtask | Formulas as exact LaTeX: crop each hi\_res Formula and transcribe it with a vision model, behind a flag |
| IR-1101 | Subtask | Unstructured hi\_res: realistic column and table fixtures, and join tables split across pages |
| IR-1100 | Story | Admin queues: read past the first 20 rows (Download Requests, Account Deletion Requests) |
| IR-1099 | Story | Delete Requests: Decline with a note, shown to the requester and on Decided rows |
| IR-1098 | Task | UI polish batch from the audit: paper toolbar, microcopy, empty states, icons, phone brand, Help order |
| IR-1097 | Story | One look per kind of highlight: here, selected, reference, match, pen and status |
| IR-1096 | Story | Publish and My Library's research tabs only for users who can author |
| IR-1095 | Story | Discover: the whole result card opens the paper, and question-like searches suggest Ask IRIS |
| IR-1094 | Story | Review workspace fits the viewport and lays out by its own width |
| IR-1093 | Story | Sign-in fields: no misleading placeholders, a Show toggle, and the headline as the h1 |
| IR-1092 | Story | Phone record bar and 44 px touch targets |
| IR-1091 | Story | Workflow analytics: the method in a disclosure and numbers aligned for comparison |
| IR-1090 | Story | Ask IRIS presentation: reading width, clean sources and starter questions |
| IR-1089 | Story | Record overview: one byline, one date line and a fixed heading ladder |
| IR-1088 | Story | One button component, with a legible disabled state |
| IR-1087 | Story | Sentence case everywhere and no uppercase eyebrow labels |
| IR-1086 | Story | Tablet: the sidebar becomes a labelled icon rail below 1024 px |
| IR-1085 | Story | Navigation: review pages nested under My Reviews, Help in the sidebar footer, addressable Settings tabs |
| IR-1084 | Story | My Library says what each paper waits on and offers Continue draft |
| IR-1083 | Story | Clearance strip on My Reviews, the office console and My Library |
| IR-1082 | Story | Discover toolbar and result rows: one action, one height, labelled filters, list rows |
| IR-1081 | Story | Reproduce, then fix, a page reload that lands on sign-in |
| IR-1080 | Story | Phone Discover: search first, then one row of controls |
| IR-1079 | Story | Notes and Ask IRIS corner buttons never cover reading text |
| IR-1078 | Story | Errors say who failed and offer Try again; slow loads say they are still working |
| IR-1077 | Story | Users: row actions in a menu, Lock behind a confirm that names the person |
| IR-1076 | Story | Delete Requests: Pending lists only pending requests |
| IR-1075 | Story | Notifications show when their review task has closed |
| IR-1074 | Story | Form fields, placeholders and stone-surface metadata meet contrast |
| IR-1073 | Story | Every page has its own browser tab title |
| IR-1072 | Task | Decide the UI/UX audit's open design questions (D1–D6) |
| IR-1071 | Task | Docs: UI/UX audit of live IRIS, HTML redesign prototype and its spec |
| IR-1067 | Bug | Seed demo accounts use real CIT-U office mailboxes |
| IR-1057 | Subtask | Unstructured shaping (part B): section depth cascade, printed page numbers and exact citation boxes from PDF evidence |
| IR-1056 | Subtask | Section-aligned embedding windows for long papers |
| IR-1055 | Subtask | Section-mate expansion: give the model a hit's unretrieved neighbours from the same section |
| IR-1054 | Subtask | One chunking strategy by measurement: compare on Unstructured output, delete the loser, sweep the target size |
| IR-1053 | Subtask | PDF evidence: read word boxes, bookmarks, page labels, fonts and contents entries from the uploaded PDF at extraction |
| IR-1052 | Subtask | One-paper test set: measure retrieval inside a single paper (Paper Chat) |
| IR-1051 | Subtask | Trial chunk sets: eval\_retrieval measures a chunker or extractor variant without replacing the live chunks |
| IR-1050 | Subtask | Chunker consolidation (part A): the production strategy under the contract tests, and a target size with a safety ceiling |
| IR-1049 | Bug | Submit new version saves the version but the page reports "could not be submitted" |
| IR-1048 | Bug | Manuscript upload refusal shows "Please try again" instead of the server's reason |
| IR-1047 | Task | Owner can discard an uploaded revised manuscript before submitting the new version |
| IR-1044 | Task | Show revision workflow errors and confirmations as dismissible toasts instead of inline text |
| IR-1043 | Story | Component rules: three corner radii, fixed dialog sizes, one skeleton, and no ad-hoc shadows |
| IR-1042 | Story | Paper View and review dialogs use the type roles, with no text below 12 px |
| IR-1041 | Story | The Ask IRIS hub and chat components use the type roles, with no text below 12 px |
| IR-1040 | Story | Discover, My Library, notifications and shared record cards use the type roles, with no text below 12 px |
| IR-1039 | Story | Administration, Settings and sign-in screens use the type roles, with no text below 12 px |
| IR-1038 | Story | The shared UI primitives take their text size from the type roles, not from hardcoded pixels |
| IR-1037 | Story | A guard fails the build on new arbitrary font sizes (text-\[Npx\]), with a shrinking allowlist |
| IR-1028 | Task | Replace browser confirm() and alert() on admin actions with ConfirmDialog and toast feedback |
| IR-1025 | Task | Explain why an author or adviser chip on the paper view is not a link |
| IR-1024 | Story | Comments on a published paper read as Facebook-style threads: replies grouped under their parent, bubbles, inline reply and edit |
| IR-1023 | Story | An owner can delete a draft from My submissions |
| IR-1021 | Task | Section D diagrams drawn from the current code: use cases, ERDs, architecture and components, in one style |
| IR-1020 | Task | README gives the deployed URL, current tech stack, project structure and environment-variable names |
| IR-1019 | Bug | Embargo reminders and retention cleanup run 8 hours early: their beat hours assume Celery runs on UTC |
| IR-1018 | Task | scripts/deploy.sh: update the server with one command (pull, check, rebuild, wait for health) |
| IR-1017 | Task | Rotate the logs of every production service, so they can't fill the server's disk |
| IR-1016 | Task | Read the IRIS server's logs without SSH, through Session Manager |
| IR-1015 | Task | Cost and uptime guards on the IRIS demo server: budget alert, auto-recover and scheduled stop/start |
| IR-1012 | Subtask | Pool the AI runtime's database connections and size it for production load |
| IR-1011 | Bug | Profile photo upload request uses JSON content type |
| IR-1009 | Subtask | Fix · A thread says why it isn't followed into a later Version |
| IR-1008 | Subtask | Fix · A thread's quote matches the Version's text whatever its spaces at line breaks |
| IR-1007 | Subtask | Burst-test the runtime agent with many readers at once |
| IR-1006 | Subtask | Let a production campaign be explicitly unlimited, so the institution's spending is not capped by IRIS |
| IR-1005 | Subtask | Fix · The review-text reader loads its text encodings before the sandbox closes |
| IR-1004 | Subtask | Close the runtime agent's gap on F12 (two readers with different access) |
| IR-1003 | Subtask | Run a tool group's read-only research calls concurrently, folding results in call order |
| IR-1002 | Subtask | Record the AI runtime's limits for approval, with the per-run budget fitted to 200K compaction |
| IR-999 | Task | Soft rate limits: a per-minute burst plus a daily backstop, so a refusal lasts seconds, not a day |
| IR-998 | Task | Unify author and adviser profile chips on record view |
| IR-997 | Subtask | J · Add a guided tour to the Review workspace |
| IR-996 | Subtask | Remove runtime send guards, source screening and the no-training rule |
| IR-995 | Subtask | Stop guardrail crashes and name mismatches from failing runtime agent answers |
| IR-994 | Subtask | Let the runtime agent answer follow-ups, exact counts and listings |
| IR-993 | Bug | main: two audit 0022 migrations conflict after #625 and #626, so every backend CI run fails |
| IR-989 | Subtask | Quality gate: Unstructured against stored LlamaParse reads on the six proxy papers |
| IR-988 | Subtask | Corpus cutover to Unstructured and LlamaParse removal |
| IR-987 | Subtask | Figures for Unstructured reads: stored crops through the existing figure path |
| IR-986 | Subtask | Unstructured shaping (part A): map every element and its coordinates into a NormalizedDocument |
| IR-985 | Subtask | Unstructured client: a StructuredExtractor over the Transform API |
| IR-984 | Subtask | Unstructured spike: record Transform responses and measure what the API returns (go/no-go) |
| IR-983 | Subtask | Unstructured's extraction price replaces LlamaParse's in provider admission |
| IR-981 | Subtask | ADR: Unstructured replaces LlamaParse as the only Extractor (supersedes ADR-056's vendor choice) |
| IR-980 | Story | Spec: Unstructured replaces LlamaParse as IRIS's only Extractor, with one evidence-based chunking strategy |
| IR-975 | Subtask | 6 · My Templates: Advisers share proposal Templates |
| IR-974 | Subtask | 5 · Guidelines: each record type's description, requirements and Templates |
| IR-973 | Subtask | 4 · Compact requirement rows in Publish, with their Templates |
| IR-972 | Subtask | 3 · The Notice moves to Setup, and only RDCO publishes it |
| IR-971 | Subtask | 2 · Setup: RDCO manages each record type's requirements, Templates and description |
| IR-970 | Subtask | 1 · ADR and glossary: requirements and Templates, and the Notice becomes RDCO's alone |
| IR-969 | Story | Spec: RDCO sets each record type's requirements and Templates, Advisers share proposal Templates, and Guidelines shows them |
| IR-968 | Task | Correct ADR status notes that call built work "not built yet" |
| IR-957 | Subtask | Switch Ask IRIS to the runtime agent and retire Django's answer path |
| IR-956 | Subtask | Evaluate answer quality with a comprehensive question set on paid runs |
| IR-955 | Story | Spec: Measure answer quality on paid runs, then switch Ask IRIS to the runtime agent |
| IR-953 | Subtask | Cut repeated cost and wait in the agent's research loop |
| IR-952 | Bug | Flaky per-reader overlap check: AI run started\_at/finished\_at use transaction start time |
| IR-950 | Bug | Main fails to migrate: three audit migration leaves after #547, #550 and #551 |
| IR-949 | Subtask | 9 · Your own Profile shows Research, Advised and Collaborators |
| IR-948 | Subtask | 8 · Your own Profile uses the shared Profile design (header, About, Research interests) |
| IR-947 | Subtask | Discover filters by a year range (from–to), not only a single year |
| IR-946 | Subtask | ADR: personal discovery (For you recipe, saved signals, feedback, feed snapshots) |
| IR-945 | Task | Record the 2026-11-06 frontend triage and the order the remaining tickets run in |
| IR-939 | Subtask | Announce loading on Paper View and the review panels' skeletons |
| IR-938 | Subtask | Axe on the dialogs and states the smoke tier does not reach yet |
| IR-937 | Task | Remove the deprecated activation-link routes once old verification emails have expired |
| IR-935 | Subtask | Remove the unused Tiptap dependencies from the frontend |
| IR-934 | Bug | Discover: Filters button name, manuscript-cover placeholder contrast, and a 360px reflow check that measured mid-transition |
| IR-933 | Task | Separate Profile and Settings into their own pages, and retire "View my profile" |
| IR-932 | Subtask | Enforce the 80% frontend coverage floor in CI (lines, statements, functions) |
| IR-931 | Subtask | Review-dialog drafts are not keyed by user, so the next person signed in on the same tab sees them |
| IR-930 | Subtask | remark-gfm email autolink is quadratic on long a+a+a+ text in AI answers |
| IR-928 | Task | Verification emails carry their token in the URL path: move it to a fragment, as reset links do |
| IR-927 | Task | Add a CODING\_STANDARDS.md for the review agent's judgement calls, and note Jira's whole-issue echo in the tracker doc |
| IR-926 | Bug | Free-text fields have no length limit: an abstract of 2,000,000 characters is accepted |
| IR-925 | Bug | Production serves DRF's browsable API: any endpoint renders as an HTML form page |
| IR-924 | Bug | nginx serves text/html with no charset on the app, its 404s and the refused admin page |
| IR-923 | Bug | Malformed input gives a 500 on public endpoints: course and department filters, and login with non-text fields |
| IR-922 | Subtask | Frontend dev loop: run affected tests before pushing, pin snapshot line endings, fix the PR template baseline |
| IR-921 | Bug | Paper View scrolls sideways at 360px: the version picker, routing table and governance rows are wider than a phone |
| IR-918 | Subtask | CI check that the built frontend bundle holds no secrets or personal data |
| IR-917 | Subtask | Hostile-content render tests: AI markdown, KaTeX passages and citation links |
| IR-916 | Subtask | Tests for the untested auth, session and API modules |
| IR-915 | Subtask | Frontend-to-backend contract check, so a response-shape change fails a test |
| IR-914 | Subtask | Request timeout, cancellation and retry policy in the API client |
| IR-913 | Subtask | Audit log filter options come from the API, so a new backend event type cannot fail the Frontend job |
| IR-912 | Subtask | Document frontend test conventions and the flaky-test policy; report coverage in CI |
| IR-911 | Subtask | Decide the form and schema approach, then remove the unused libraries |
| IR-910 | Subtask | Viewport matrix: every routed screen at 360, 768, 1280 and 1745 px |
| IR-909 | Subtask | Automated keyboard-only and zoom checks on the core journeys |
| IR-908 | Subtask | Axe in a real browser on every route and dialog |
| IR-907 | Subtask | Forced-state browser tests: delay, empty, 4xx and 5xx, aborted stream, access revoked |
| IR-906 | Subtask | States matrix for Discover, Paper View, My Library, Ask IRIS and Review, with gaps implemented |
| IR-905 | Subtask | CI: scheduled full-stack core-journeys run on main, with a report |
| IR-904 | Subtask | CI: smoke tier on PRs that touch frontend/, with the network mocked |
| IR-902 | Subtask | Browser tests: Discover search and filter, open a paper at a page anchor |
| IR-898 | Story | Forms and client-side validation that mirror the server |
| IR-897 | Story | Responsive layout and viewport regression (360, 768, 1280, 1745 px) |
| IR-895 | Story | UI state consistency: loading, empty, error, interrupted and revoked access |
| IR-893 | Story | Frontend unit and component testing |
| IR-892 | Bug | nginx refuses to start when ai-gateway isn't running, so every Core journeys run fails before a journey runs |
| IR-891 | Task | Update the Core journeys to ADR-047 routing: the Adviser sends to RDCO, and RDCO routes to the offices |
| IR-890 | Story | Redesign the Ask IRIS icon as a speech bubble with the serif I |
| IR-889 | Subtask | Approve and enforce development paid research in the AI runtime |
| IR-886 | Subtask | Find permitted Passages by meaning and metadata through the agent's search |
| IR-885 | Subtask | Ask IRIS researches at deep depth by default |
| IR-884 | Subtask | Put ADR-049 and the AI runtime spec on main, and settle IR-714's open questions |
| IR-882 | Story | Embargoed by default: remove Publish's embargo question; only the Adviser or RDCO set a date or release |
| IR-881 | Task | Refine the paper Overview reading layout |
| IR-880 | Subtask | Keep a long investigation reading after its reader grant's lifetime |
| IR-879 | Subtask | I · Participants see Overview · Review; Files move into Review's Documents (ADR-032 §10) |
| IR-878 | Subtask | H · RDCO publishes an Unlisted paper later; an embargo stops publishing until it is released |
| IR-877 | Subtask | G · Viewed marks, saved replies and @mentions |
| IR-876 | Subtask | F · Outdated threads, suggested wording and the response to reviewers |
| IR-875 | Subtask | E · Review threads, frontend: comment on a selection, Threads tab, Finish review dialog |
| IR-874 | Subtask | D · Review threads, backend: anchors, Must fix / Suggestion, drafts, Finish review, resolving and blocking |
| IR-873 | Subtask | C · Version comparison and the Changes tab (ADR-058 §3) |
| IR-872 | Subtask | B · Each Version names the documents it was submitted with (ADR-058 §2) |
| IR-871 | Subtask | A · Each Version keeps its review text, read on campus without AI (ADR-058 §1, as amended) |
| IR-869 | Subtask | L · Under RESTART\_ALL, every reopened office gets a fresh due date |
| IR-868 | Task | Record the review-workspace decisions in the ADRs and correct stale workflow ADRs |
| IR-866 | Subtask | Security docs describe the System Admin role (after IR-781) |
| IR-865 | Subtask | Turn the sign-in lockout off during development, and back on before launch |
| IR-864 | Subtask | Threat model covers PDFs sent to LlamaParse (ADR-053) |
| IR-863 | Subtask | Ask IRIS opens runtime runs behind a per-deployment switch |
| IR-862 | Subtask | Workers run the pinned AGENT executor when a run's profile names it |
| IR-861 | Subtask | A named person records the development-pilot limits |
| IR-860 | Subtask | Answer AGENT turns through the configured chat-completions provider with declared capacity |
| IR-859 | Subtask | Repair LlamaParse heading levels from section numbering, and demote caption headings |
| IR-858 | Subtask | Place approved legal links in the entry footer |
| IR-857 | Subtask | Remove middle initial from registration and validate names end to end |
| IR-856 | Subtask | Connect sign-in and registration tabs and simplify entry navigation |
| IR-855 | Story | Spec: Refine sign-in and registration cards and validate names |
| IR-854 | Task | Speed up full backend suites with safe local parallelism and duration-balanced CI shards |
| IR-853 | Task | Make the backend test suite ignore backend/.env AI settings so local runs match CI |
| IR-852 | Subtask | Describe Figures for retrieval only, never shown to readers |
| IR-851 | Subtask | Acceptance check: LlamaParse on the 40-paper proxy corpus |
| IR-850 | Subtask | Gate and admit every extraction that leaves campus |
| IR-849 | Subtask | Record LlamaParse output for the synthetic PDFs |
| IR-848 | Story | Manuscript extraction moves to LlamaParse (ADR-056) |
| IR-847 | Task | TLS: production serves HTTPS only, with strong protocols and ciphers |
| IR-846 | Subtask | Source Publish suggestions from LlamaExtract behind IR-833's suggestions contract |
| IR-845 | Subtask | Figures from LlamaParse: store the images and serve them only to permitted readers |
| IR-844 | Task | CI runs the AI gateway's own tests in ai/tests |
| IR-843 | Subtask | Retire Docling-serve and the Docling-era heuristics after the LlamaParse cutover |
| IR-842 | Subtask | Cut the corpus over to LlamaParse: re-extract, re-chunk and re-embed changed chunks |
| IR-841 | Subtask | LlamaParse Extractor: request, job, raw storage and provenance, proven on the synthetic PDFs |
| IR-840 | Subtask | Shape documents from LlamaParse's labels and build chunks from its structure |
| IR-839 | Subtask | Run extraction as a job and stop retrying failures that cannot succeed |
| IR-838 | Subtask | Deepen the extraction module: adapter selection, provenance and a contract suite |
| IR-837 | Task | ADR-056: Manuscript extraction moves to LlamaParse |
| IR-836 | Subtask | 21 · ADR-054: each person answers once whether AI may use their papers |
| IR-835 | Task | Refuse concurrent backend test runs and offer a fast local selection |
| IR-834 | Subtask | Show an authenticated PDF preview beside Publish Details on every screen size |
| IR-833 | Subtask | Autofill source-backed metadata without overwriting the author's edits |
| IR-832 | Subtask | Block accessible exact-file duplicates and warn about likely Manuscript matches |
| IR-831 | Subtask | Validate PDFs within resource limits and bind work to the accepted Manuscript |
| IR-830 | Story | Spec: Publish PDF safety, duplicate detection, autofill and preview |
| IR-829 | Story | A person runs the ASVS checks the checklist marks "Needs manual check" |
| IR-828 | Story | Development backend, frontend and Docling listen on localhost only |
| IR-827 | Story | Record evidence of the AI vendors' no-training settings before real records are sent |
| IR-826 | Story | The AI gateway stops receiving DATABASE\_URL, or ADR-014's precondition is amended |
| IR-825 | Story | Production containers can reach only the outside hosts they need |
| IR-824 | Story | Inventory the sensitive data IRIS holds, and how each kind is handled |
| IR-823 | Story | Enforce the Content-Security-Policy, which is still report-only |
| IR-822 | Story | Font Awesome loads without an integrity check: bundle it or pin it |
| IR-821 | Story | API responses aren't cached by browsers, and responses don't reveal server versions |
| IR-820 | Story | Changing a password while signed in emails the same notice a reset sends |
| IR-819 | Story | Passwords meet ASVS Level 1: 12 to 128 characters, a breached-password check and a strength meter |
| IR-818 | Subtask | 8 · RDCO is warned about an embargo when deciding a paper, and can still publish |
| IR-817 | Subtask | 7 · Paper View shows a paper's embargo and offers Extend, Release and KTTO's release |
| IR-816 | Subtask | 6 · Publish asks about an embargo first, and saves the answer before the file |
| IR-815 | Subtask | 5 · Test data answers the embargo question, and the development bypass is deleted |
| IR-814 | Subtask | 4 · IRIS reminds owners and the Adviser when an embargo's date arrives, and the date changes nothing |
| IR-813 | Subtask | 3 · KTTO releases IP-marked papers, and no office can clear the IP mark to get around that |
| IR-812 | Subtask | 2 · Owners and the Adviser set or extend an embargo, and only the Adviser or RDCO release it |
| IR-811 | Subtask | 1 · Every paper stores its embargo answer, and the disclosure check reads it |
| IR-810 | Task | Reduce backend CI wait with isolated parallel test shards |
| IR-804 | Subtask | The wrong-email advice at registration becomes true |
| IR-803 | Subtask | The Contact person dropdown on Paper View |
| IR-801 | Story | Owners choose a paper's Contact person from one dropdown, on every paper |
| IR-800 | Subtask | 20 · The Notices page, and registration, sign-in and Settings show the server's current notice |
| IR-799 | Subtask | 19 · RDCO and the System Admin publish a new notice version by pasting it |
| IR-798 | Subtask | 18 · RDCO's controls on a paper: replace the Adviser, add an owner, withdraw |
| IR-797 | Subtask | 17 · RDCO can clear what blocks an account deletion: replace a paper's Adviser, add an owner, withdraw a paper |
| IR-796 | Task | Notifications page: the whole notification opens its record, grouped by day with an Unread filter |
| IR-795 | Subtask | 16 · The System Admin's Retention page |
| IR-794 | Subtask | 15 · A scheduled job erases old personal data by the retention periods the System Admin sets |
| IR-793 | Subtask | 14 · Settings shows a person's AI answer and lets them change it |
| IR-792 | Subtask | 13 · AI says the owner did not consent when asked about a No paper |
| IR-791 | Subtask | 12 · A paper keeps its Contact person's AI answer, and the disclosure check reads it |
| IR-790 | Subtask | 11 · The consent screen at sign-up and sign-in |
| IR-789 | Subtask | 10 · A person answers the notice: the data-privacy agreement and AI consent, per version |
| IR-788 | Subtask | 9 · The System Admin's Account Deletion Requests page |
| IR-787 | Subtask | 8 · Settings offers "Delete my account" and "Download my data" |
| IR-786 | Subtask | 7 · A person downloads a copy of their own data |
| IR-785 | Subtask | 6 · A person requests account deletion, and the System Admin confirms it once nobody is waiting on them |
| IR-784 | Subtask | 5 · RDCO is notified of a role request once the person has verified their email |
| IR-783 | Subtask | 4 · RDCO's pages move to /rdco/, and the System Admin gets its own section at /admin/ |
| IR-782 | Subtask | 3 · Django's admin site moves to /django-admin/, so nginx stops taking IRIS's /admin/ pages |
| IR-781 | Subtask | 2 · System Admin is a role of its own, and it alone reads the Audit Log and system settings |
| IR-780 | Subtask | 1 · ADR-051: System Admin is its own role, and people can delete their accounts |
| IR-779 | Story | Spec: System Admin role, account deletion, personal data and consent, and data retention |
| IR-778 | Subtask | The account menu's accessible name begins with the name and role it shows |
| IR-777 | Subtask | The notification bell's accessible name contains the count it shows |
| IR-776 | Task | Redesign My Library into Overview, My submissions and Saved papers tabs |
| IR-775 | Task | Remove the unused Budget and Collaboration models and the KPI dashboard leftovers |
| IR-774 | Subtask | Scrolling regions keyboard users cannot reach: Workflow analytics tables at 360, office Review pane at 200% |
| IR-772 | Subtask | Download requests scrolls sideways at 360 px: the Refresh button overflows by 68 px |
| IR-771 | Subtask | Ask IRIS secondary text in stone-400 fails AA contrast (2.3–2.5:1) |
| IR-770 | Subtask | stone-500 on stone-100 text fails AA contrast (4.39:1) in Paper View and My Reviews |
| IR-769 | Task | Remove CIT-U-specific wording across the app, using the institution config |
| IR-768 | Task | Present IRIS as the platform on the sign-in and registration screens, with CIT-U as the pilot institution |
| IR-767 | Story | Implement ADR-047: the Adviser sends to RDCO, only RDCO publishes, and RDCO decides at any time |
| IR-766 | Subtask | 9 · Saved Calls appear in My Library and under the board's Saved filter |
| IR-765 | Subtask | 8 · RDCO's Call Requests page, and an Adviser sees where their Call stands |
| IR-764 | Subtask | 7 · The board and posting form show types, Areas, Featured and the two tags |
| IR-763 | Subtask | 5 · Posting, editing, deleting, confirming, rejecting and removing a Call are audited |
| IR-762 | Subtask | 4 · An Adviser's Call waits for RDCO to confirm it, and only RDCO features a Call |
| IR-761 | Subtask | 3 · Every Call reports its papers and event states, and leaves the board when it is over |
| IR-760 | Subtask | 2 · A Call carries a type, event dates, location, fee and Areas, and the old fields are gone |
| IR-759 | Subtask | 1 · ADR-050: Calls & Conferences lists calls for papers, and RDCO confirms an Adviser's |
| IR-758 | Story | Spec: Calls & Conferences lists calls for papers, and RDCO confirms an Adviser's |
| IR-757 | Task | Only RDCO and Advisers post Calls & Conferences; KTTO no longer posts or moderates |
| IR-756 | Subtask | 1b · Reading history follows the reader's account, privately |
| IR-754 | Subtask | Compact a Conversation from the reader screen |
| IR-752 | Subtask | Build a new Embedding Space while current search stays usable |
| IR-751 | Subtask | Publish a fully indexed current Manuscript for research |
| IR-750 | Subtask | Resolve selected Records and answer exact metadata counts |
| IR-749 | Subtask | Heavy screens load on demand, and the bundle size is recorded before and after |
| IR-748 | Subtask | User List and Audit Log tables are readable by screen readers |
| IR-747 | Task | Delete the unrouted Document Reviews placeholder and the now-unused Coming Soon page |
| IR-746 | Bug | Notifications from a previous account never appear after sign-out |
| IR-745 | Task | Help, Not found and recoverable error screens |
| IR-744 | Story | Adopt the Folio Ribbon identity: mark, lockups, favicon, loader, search and Ask IRIS icons |
| IR-743 | Subtask | 7 · Download requests UI, part 2: Cancel, RDCO's note, and My Library's "Download requests" view |
| IR-741 | Subtask | Produce an honest release-evidence report with explicit missing gates |
| IR-740 | Subtask | Collect and rescore the new runtime through IR-605 |
| IR-739 | Subtask | Promote or roll back a verified Embedding Space safely |
| IR-738 | Subtask | Extract a Manuscript revision without activating stale research |
| IR-737 | Subtask | Track a committed Manuscript change as recoverable research work |
| IR-736 | Subtask | Continue research across repeated compactions and incompatible native state |
| IR-735 | Subtask | Recover original details after compaction and respect deletion |
| IR-734 | Subtask | Continue a long Conversation through automatic compaction |
| IR-733 | Subtask | Answer from full Manuscripts with honest reading coverage |
| IR-732 | Subtask | Fit the complete outgoing request within verified model capacity |
| IR-731 | Subtask | Keep supported findings when a research tool fails |
| IR-730 | Subtask | Follow research progress and control depth from the reader screen |
| IR-729 | Subtask | Correct an invalid draft once before delivering the answer |
| IR-728 | Subtask | Investigate and answer using one bounded model Conversation |
| IR-727 | Subtask | Answer a direct question through the pinned AGENT provider contract |
| IR-726 | Subtask | Stop and reconnect to the same investigation across worker races |
| IR-725 | Subtask | Admit and account for every outgoing provider attempt |
| IR-724 | Subtask | Resume a worker-interrupted investigation without restarting its allowance |
| IR-723 | Subtask | Keep queued research running after the browser disconnects |
| IR-722 | Subtask | Submit and reopen one AI-owned research run |
| IR-721 | Subtask | Remove revoked evidence from reopened Conversations and review exports |
| IR-720 | Subtask | Prevent withheld or revoked evidence from reaching a provider |
| IR-719 | Subtask | Find and read permitted Passages through local research tools |
| IR-718 | Subtask | Read the same permitted research in Django and the AI runtime |
| IR-717 | Subtask | Open a research session with a verified reader identity |
| IR-715 | Story | Spec: Large-context Manuscript reading and recoverable Conversation compaction |
| IR-714 | Story | Spec: Single-model Conversation research with local tools and validated answers |
| IR-713 | Story | Spec: Durable AskRun execution, recovery and shared spending |
| IR-712 | Story | Spec: Authorized Evidence and database-enforced research access |
| IR-711 | Subtask | 6 · Retire the split frame and record the redesign |
| IR-710 | Subtask | 5 · Verification, pending and declined move into the frame |
| IR-709 | Subtask | 4 · The confirmation closes the folder |
| IR-708 | Subtask | 3 · Step 3 shows a summary, and server errors return you to the right step |
| IR-707 | Subtask | 2 · Register in three steps |
| IR-706 | Subtask | 1 · Sign in opens in the Dossier frame |
| IR-705 | Task | Only verified accounts reach RDCO, and abandoned signups are deleted |
| IR-704 | Story | Spec: entry screens follow-on — Editorial Research Gateway and guided registration |
| IR-703 | Subtask | Controller answers from what it gathered: fit the answer prompt, cite abstracts, offer only working tools |
| IR-702 | Subtask | Review and lock conversation labels; inject the A09 tool outage during replay |
| IR-701 | Subtask | 7 · Discover shows a People row and a Papers / People switch |
| IR-700 | Subtask | 6 · The profile page, and the names that link to it |
| IR-699 | Subtask | 5 · Settings lets people edit their profile fields, with a circular photo crop |
| IR-697 | Subtask | 3 · Discover's search finds people as well as papers |
| IR-696 | Subtask | 2 · Any signed-in user opens a person's public profile: their papers, advised papers and collaborators |
| IR-695 | Subtask | 1 · People add a photo, bio and research interests to their account |
| IR-693 | Subtask | 5 · RDCO's Reported comments page: review reports, remove with a reason, or dismiss |
| IR-692 | Subtask | 4 · A published paper's Overview shows Comments: read, write, reply, edit, delete and report |
| IR-691 | Subtask | 3 · Readers report comments, and RDCO or a system administrator removes them with a reason |
| IR-690 | Subtask | 2 · Readers write, reply to, edit and delete comments on published papers |
| IR-689 | Subtask | 1 · ADR-032 amendment: comments on published papers only, deleted by their writer or removed by RDCO |
| IR-688 | Subtask | 6 · A download request carries notes, a reader can cancel it, and RDCO can revoke a grant |
| IR-686 | Subtask | Sidebar paper details: researchers, Adviser, classification, version, due dates, documents, participants and profile cards |
| IR-685 | Subtask | Sidebar Reviewers: parties, Seats and Pools, with Request review and Add a colleague |
| IR-684 | Subtask | Readiness: outstanding document requests and the viewer's due date |
| IR-683 | Subtask | Readiness: parties still reviewing and unclaimed Pools |
| IR-682 | Subtask | Readiness: server-authored verdict and Revision request blockers in the Conversation tab |
| IR-681 | Subtask | Three-column review workspace with resizable review pane and details sidebar |
| IR-680 | Subtask | Prefactor: move Review mode out of PaperViewPage into its own workspace component |
| IR-679 | Subtask | Amend ADR-032 §7 and screen spec 16 §4 for the review workspace and Readiness |
| IR-678 | Story | Review workspace P1: Readiness panel and three-column review layout |
| IR-677 | Subtask | 5 · The Record page lets a reader request a download, see where the request stands, and download once allowed |
| IR-676 | Story | Every downloaded manuscript carries a footer naming the downloader, a diagonal "CIT-U" background and matching PDF metadata |
| IR-675 | Subtask | 3 · An approved request is a time-limited download grant, used while signed in, with no emailed link |
| IR-674 | Subtask | 2 · Only RDCO approves or declines a download request |
| IR-673 | Subtask | 1 · ADR-048: downloading a manuscript needs an approved request, and downloaded copies are watermarked once IR-676 lands |
| IR-672 | Story | Spec: Download requests — downloading a manuscript needs RDCO approval, and every downloaded copy is watermarked |
| IR-670 | Subtask | 4 · SECURITY.md describes the system as it is, and points at the specs that close its open risks |
| IR-669 | Subtask | 3 · Dev Postgres and Redis listen on localhost only, and Redis requires a password |
| IR-668 | Subtask | 2 · Production /django-admin/ is closed except to allowlisted networks |
| IR-667 | Subtask | 1 · System settings are readable and writable only by administrators, and every change is audited |
| IR-666 | Subtask | 3 · Uploads are scanned for malware before anyone can open them |
| IR-665 | Subtask | 2 · An upload is accepted only if its content is a PDF |
| IR-663 | Subtask | 2 · Responses carry Content-Security-Policy, Referrer-Policy, nosniff and frame-ancestors |
| IR-662 | Subtask | 1 · Django trusts the proxy's scheme, so production HTTPS does not redirect-loop |
| IR-661 | Subtask | 6 · Sign-in and registration have their own rate limits |
| IR-660 | Subtask | 5 · Registration accepts only the institution's email domain |
| IR-659 | Subtask | 4 · Sign-in refusals, lockouts, registration and activation are audited |
| IR-657 | Subtask | 2 · An administrator revoking a session ends it immediately, access token included |
| IR-656 | Subtask | 1 · Login lockout counts the real client address behind nginx |
| IR-655 | Story | Spec: Admin and configuration — a closed Django admin, private dev services and a current SECURITY.md |
| IR-654 | Story | Spec: Files and downloads — uploads are scanned for malware |
| IR-653 | Story | Spec: Browser security headers — responses carry the standard headers |
| IR-652 | Story | Spec: Sign-in and accounts — audited sign-in events, an institution-only registration domain, and rate limits of their own |
| IR-651 | Task | Restore local background processing after stale Django images omit pyexcel |
| IR-650 | Bug | Recover AI Overview claims stuck in generating |
| IR-649 | Story | Saved Calls follow the reader's account |
| IR-648 | Subtask | 3 · Changing a password ends your other sessions |
| IR-647 | Subtask | 4 · API passwords meet the configured policy |
| IR-646 | Subtask | 2 · Locking an account ends its sessions |
| IR-645 | Subtask | 1 · Sign-out responses say why the session ended |
| IR-644 | Task | Locking an account or changing a password ends existing sessions, and API passwords meet the configured policy |
| IR-643 | Story | Resend account verification email |
| IR-642 | Story | Recover a forgotten password through email |
| IR-641 | Task | Define the account recovery contract |
| IR-640 | Subtask | Check My Reviews long titles and due-date text at 360 and 768 px in a browser |
| IR-639 | Bug | Make the import template impossible to import by accident |
| IR-638 | Bug | Report invalid cell values as import row errors |
| IR-637 | Bug | Import each spreadsheet row all-or-nothing |
| IR-636 | Bug | Review analytics manual route drops its declared office-only permission |
| IR-635 | Bug | Review PIN generation reveals hidden Record existence and title |
| IR-634 | Task | Ask IRIS streams: send the idle header and handle a 401 like every other request |
| IR-633 | Subtask | 1b · Audit gate: close the silent-pass paths found in IR-613's review |
| IR-632 | Story | Restart-all reopens every completed clearance office, so the comparison arm actually repeats review work |
| IR-631 | Story | Verify core application journeys on one integrated build |
| IR-630 | Story | Complete normal-settings manuscript upload to grounded answer and page citation (DEV-03) |
| IR-629 | Epic | Core application completion — October 2026 development priorities |
| IR-628 | Bug | nginx rejects any upload over 1 MB before it reaches Django's 50 MB PDF limit |
| IR-627 | Bug | Upload and file routes addressed by their own id answer 403 for a hidden Record and 404 for a missing id (existence oracle) |
| IR-626 | Subtask | 9 · Workflow analytics: time-in-stage, open and overdue seats, and throughput — own office for staff, every office for RDCO |
| IR-625 | Subtask | 8 · The submitter sees where their record is, what is waiting on them, and its history across versions |
| IR-624 | Subtask | 7 · Paper View Review timeline shows who is reviewing, which clearances were kept or reset, whose turn it is, and due dates |
| IR-623 | Subtask | 6 · Coordinator console: assign and reassign seats, extend due dates, and see the pool's workload |
| IR-622 | Subtask | 5 · My Reviews sorts and filters by due date, and shows overdue plainly |
| IR-621 | Subtask | 4 · An overdue seat notifies its pool coordinator, and nothing is decided automatically |
| IR-620 | Subtask | 3 · A scheduled job sends reminders before and on an assignment's due date |
| IR-619 | Subtask | 2 · Every party's assignment carries a due date from its turnaround, and an office coordinator can extend it |
| IR-618 | Subtask | 1 · ADR: review turnaround, reminders and escalation |
| IR-617 | Subtask | 5 · Threat model ADR and an OWASP ASVS Level 1 checklist where every item points at evidence |
| IR-616 | Subtask | 4 · Authorization matrix covers every app — reviews, ai, accounts, notifications, audit — with no route left pending |
| IR-615 | Subtask | 3 · Authorization matrix harness: every URLconf route must be declared, proven on records and documents |
| IR-614 | Subtask | 2 · SAST: bandit and semgrep run in CI under the same high/critical gate |
| IR-613 | Subtask | 1 · Dependency audits fail CI on high/critical findings, with a reviewed allowlist |
| IR-612 | Story | Spec: Review deadlines with reminders and escalation, workflow analytics, and workflow screens that show it |
| IR-611 | Story | Spec: Systematic security testing — an endpoint authorization matrix, blocking scanners and a threat model |
| IR-610 | Bug | Publish dialog says only "The upload failed." when the server is down or returns an unreadable error |
| IR-609 | Subtask | Run comparable campaigns and publish the evaluation report |
| IR-608 | Subtask | Exercise access, recovery, and browser scenarios |
| IR-607 | Subtask | Review conversations and score supported task completion |
| IR-606 | Subtask | Replay Ask IRIS conversations and save run evidence |
| IR-605 | Story | Build repeatable, human-reviewed Ask IRIS controller evaluation |
| IR-604 | Subtask | H · Each paper gets a one-sentence hook, generated with the Overview |
| IR-603 | Subtask | Build the tool run's Presentation from committed conversation state |
| IR-602 | Bug | PaperViewPage "pins nothing … as after a reload" flakes: it reads the Ask IRIS panel before the entry effect opens it |
| IR-601 | Bug | PaperAiOverview's polling test flakes: it advances the clock once, sometimes before the poll timer exists |
| IR-600 | Bug | main is red: IR-347's governed "open"/"missing" collide with IR-549's unrelated uses of the same words |
| IR-598 | Subtask | Evaluate conversational task success and prepare a controlled Ask IRIS pilot |
| IR-597 | Subtask | Verify controller budgets, cancellation, revocation and durable recovery |
| IR-596 | Subtask | Replace routing and tool traces with clean answers and collapsed reasoning summaries |
| IR-595 | Subtask | Separate public reasoning summaries and activity from private provider traces |
| IR-594 | Subtask | Compose natural grounded answers with typed validation and one bounded repair |
| IR-593 | Subtask | Replace exclusive answer lanes with a bounded conversational controller |
| IR-592 | Subtask | Persist paper selections and versioned conversational context |
| IR-591 | Subtask | Generalize resolution, search, reading, aggregation and evidence extraction |
| IR-590 | Subtask | Introduce typed evidence-only tool contracts and scoped handles |
| IR-589 | Subtask | Define the general-tools conversation contract and regression baseline |
| IR-588 | Story | Spec: Conversational Ask IRIS with general research tools and clean reasoning summaries |
| IR-587 | Bug | GET /users/advisers/ shows every signed-in user each Adviser's full account record |
| IR-586 | Subtask | The entry panel's shelf comes alive a little — volumes shelve in, and a spine lifts under the pointer |
| IR-585 | Subtask | Move the remaining hand-rolled selects onto the Select primitive and mark required fields one way |
| IR-584 | Subtask | 13 · Paper Chat can continue a recent Conversation or start a new one |
| IR-583 | Subtask | 6 · Highlights stay tied to the Manuscript version they came from |
| IR-581 | Subtask | 7 · Ask about a verified text selection |
| IR-580 | Subtask | 5 · Private notes in the reading workspace, with autosave I can trust |
| IR-579 | Subtask | 3 · Bring old browser saves into the account, then retire browser-only storage |
| IR-578 | Subtask | 10 · Back to the answer after following a citation, even after refresh |
| IR-577 | Subtask | 6 · Save a private custom feed from Discover's filters |
| IR-576 | Subtask | 3 · "Not interested" with Undo, and a reset for my interests |
| IR-575 | Subtask | 2 · My saved research shapes For you |
| IR-574 | Subtask | 8 · Pick the Records to compare instead of typing their titles |
| IR-573 | Subtask | 4 · Resume reading where I left off, in the right Manuscript version |
| IR-572 | Subtask | 2 · Folders live in the reader's account |
| IR-571 | Subtask | 8 · Paper Chat runs on the shared Conversation client, and its old lifecycle is deleted |
| IR-570 | Subtask | 3 · Ask IRIS on a phone: a full-width answer, with history and sources in drawers |
| IR-569 | Subtask | 2 · Paper view: compact shared reading header and a layout that follows the available width |
| IR-568 | Subtask | 4 · Related works says why it is empty, without revealing hidden Records |
| IR-567 | Subtask | 1 · For you from the Areas I choose, with a reason on every item |
| IR-566 | Subtask | 1 · Saved Records and reading status follow the reader's account |
| IR-565 | Subtask | 12 · Long Manuscripts open at the useful page first |
| IR-564 | Subtask | 11 · The AI Overview says when it was made, from what, and why it is unavailable |
| IR-563 | Subtask | 9 · Truthful research origin, and "Authors not recorded" instead of invented authors |
| IR-562 | Subtask | 7 · Ask IRIS keeps each answer and its sources with the Conversation that asked |
| IR-561 | Subtask | 6 · Opening Paper Chat reuses its default Conversation, and a double send makes one Turn |
| IR-560 | Subtask | 5 · Discover keeps its query, results and facets across Back, reload and Load more |
| IR-559 | Subtask | 4 · A question typed in Discover arrives in Ask IRIS as an editable draft |
| IR-558 | Subtask | 1 · One canvas, one content white: shared surface roles and quiet chips |
| IR-557 | Story | Spec: IRIS explainable personal discovery and private custom feeds |
| IR-556 | Subtask | Read each Record fully into a cited paper brief, on first use |
| IR-555 | Subtask | 7 · The account-locked dialog tells the truth — which lock it is, and when (or whether) it lifts |
| IR-554 | Bug | Discover's search debounce wipes the Publish dialog from the URL when Publish is clicked within 300ms |
| IR-553 | Story | Spec: IRIS private research library, notes and explicit AI context |
| IR-552 | Story | Spec: IRIS research workspace continuity and refined reading UI |
| IR-551 | Story | Deliver dependable fixed research workflows for Ask IRIS |
| IR-550 | Subtask | Evaluate the first workflow pilot with honest quality, capacity and cost results |
| IR-549 | Subtask | Compare two or more Records from a full reading of each |
| IR-548 | Subtask | Open, cancel and retry research from owned conversation URLs |
| IR-547 | Subtask | Return topic-match counts with safe reusable screening |
| IR-546 | Subtask | Show early candidates and screen a bounded list of Records |
| IR-545 | Subtask | Complete queued answers under deployment-wide capacity and spend controls |
| IR-544 | Subtask | Resume a durable queued question through the existing progress stream |
| IR-543 | Subtask | Return authorized metadata counts with explicit coverage |
| IR-542 | Subtask | Define the fixed-workflow pilot contract and labeled baseline |
| IR-541 | Subtask | Flaky: PaperAiOverview "explains that generation is pending and polls until the overview is ready" can't find the Methodology heading in CI |
| IR-540 | Subtask | 6 · Register gets informed consent and an honest finish — data notice, next steps, in-place confirmation |
| IR-539 | Subtask | 5 · Every register control has a name — Select primitive, Input adoption, role radio group |
| IR-538 | Subtask | 4 · Email verification announces its result, inside the shared frame |
| IR-537 | Subtask | 3 · A declined applicant is told so — role\_request on /users/me/ and the pending screen in the shared frame |
| IR-536 | Subtask | 2 · Sign in says what actually failed |
| IR-535 | Subtask | 1 · The entry frame and brand panel say what IRIS is, plainly |
| IR-534 | Subtask | F1b · Redirect table, Discover home for everyone, and the My Library needs-action dot (B2) — split from IR-413 |
| IR-533 | Story | Spec: the entry screens are redesigned as one honest, accessible flow — sign in, register, verify, await approval |
| IR-532 | Story | Give impeccable its context: PRODUCT.md and DESIGN.md derived from the IRIS tokens |
| IR-531 | Bug | Discover: the search debounce can erase publish=new and close the Publish dialog |
| IR-530 | Story | Calls & Conferences: a deadline timeline, and posting from the board |
| IR-529 | Subtask | J2 · The audit log shows workflow events readably, filters every type, and exports CSV |
| IR-528 | Task | Reset stale demo workflow data and run migrations once |
| IR-526 | Subtask | B · An AI Overview with nothing indexed takes one line, not a card |
| IR-525 | Subtask | A · Paper View rail states status once, without retired rows or a contradictory empty history |
| IR-524 | Subtask | 4 · Amend the redesign spec and IR-413, and record zoom and viewport evidence |
| IR-523 | Subtask | 3 · Remove the top bar and its search; bell moves to the sidebar; sticky offsets recomputed |
| IR-522 | Subtask | 2 · Every app page uses PageContainer and the shared PageHeader |
| IR-521 | Subtask | 1 · Shared PageContainer (standard \~1440px / full), applied first to Paper View Overview |
| IR-519 | Story | Pages use the screen's width, and the app has no top bar |
| IR-517 | Bug | Deleting or withdrawing a record tells no one, and leaves its document requests open |
| IR-516 | Bug | Dialog focus trap stops Tab at a closed "More details": fields inside it count as tabbable |
| IR-515 | Subtask | Routing wired to Ask IRIS: listing and comparison lanes, visible and overridable decision |
| IR-514 | Subtask | Jev router, LLM backup and injection screen on the reader's question |
| IR-513 | Subtask | Research lane full context, aggregate context and the outer plan/replan loop |
| IR-512 | Subtask | Research lane single-loop planner: ask\_agent, citations, answer validator, run audit |
| IR-511 | Subtask | Research lane prefactors: message-list tool calling and explicit model timeouts |
| IR-510 | Subtask | Research lane paper-level tools: find\_records, read\_record\_sections, count\_records, corpus\_facets |
| IR-509 | Subtask | Research lane tool foundation: set-scoped search, run context, evidence handles, search\_passages |
| IR-508 | Bug | Record delete lets office staff delete or request deletion of records that are not theirs |
| IR-507 | Bug | Record update and submit/ let office staff edit and submit records that are not theirs |
| IR-504 | Story | Research lane 6/6 · Production rollout: long-run serving, progress events and the research setting |
| IR-503 | Story | Research lane 5/6 · Jev router and injection screen, with LLM backup |
| IR-502 | Story | Research lane 4/6 · Bounded planner, answer validation and run audit |
| IR-501 | Story | Research lane 3/6 · Screening and topic counts with completeness labels |
| IR-500 | Story | Research lane 2/6 · Tool layer: run context, evidence handles and the five corpus tools |
| IR-499 | Story | Research lane 1/6 · ADR: Ask IRIS gains a bounded research lane |
| IR-497 | Story | Proposal: a bounded research agent for Ask IRIS (architecture review 13) |
| IR-496 | Bug | Retire the unused write routes on the delete-request queue: record DELETE becomes the only way to raise one |
| IR-495 | Task | Build a reproducible Docling extraction resource benchmark |
| IR-493 | Task | Docling resource limits and GPU/CPU variants |
| IR-489 | Subtask | E · Owner-selected answer models, ordered fallbacks and data controls |
| IR-487 | Subtask | B · Amend ADR-034, ADR-035 and ADR-036 for Jev-first evidence routing |
| IR-486 | Subtask | C · Chained-decision evaluation tooling for eval\_evidence |
| IR-485 | Task | A · Owner decisions for evidence routing |
| IR-483 | Task | Audit workflow decisions: no AuditEvent type records a publish, reject or keep-unlisted |
| IR-482 | Task | Jev Noul mode for eval\_evidence (OpenRouter Decisions API) |
| IR-481 | Task | Route-label mode for eval\_evidence (Groq) |
| IR-480 | Story | Compare two Evidence-decision modes offline (route label, Jev) |
| IR-479 | Subtask | Reviewer names and review comments are read by participants only |
| IR-478 | Subtask | Coordinator management: grant on the Users page, and demo coordinators |
| IR-477 | Subtask | Reader: a cited passage lands clear of the Review section's sticky action bar below lg |
| IR-476 | Bug | DELETE /documents/files/\<id\>/ lets any office user delete any supplementary file on any record |
| IR-474 | Bug | POST /documents/files/upload/ has no object-level check: any office user can attach a file to any record |
| IR-473 | Task | Remove the document-access PIN ceremony: its endpoints, model and audit types unlock nothing |
| IR-472 | Subtask | F5b · Record detail carries the adviser's name, and Paper View's byline shows it |
| IR-471 | Subtask | F5a · The Action-required banner's compact upload button gains progress and Retry |
| IR-470 | Bug | Flaky: IndexRecallTests.test\_it\_reports\_perfect\_recall\_on\_a\_small\_table got recall 0.82 in CI |
| IR-469 | Bug | Flaky: ScanDepthTests.test\_a\_limit\_above\_forty\_is\_reached returns 40 rows in CI |
| IR-467 | Subtask | K · The pilot reports what it found |
| IR-466 | Subtask | J · Reader-invisible shadow decisions on real traffic |
| IR-465 | Subtask | I · The provider can carry a tool-calling decision, exercised offline |
| IR-464 | Subtask | H · A question's evidence requirement is detected and recorded |
| IR-463 | Subtask | G · Labelled questions carry an evidence requirement, and the loader reads it |
| IR-462 | Subtask | F · Spike: native tool calls versus a structured route protocol on the configured model |
| IR-461 | Subtask | E · ADR-035: Ask IRIS decides whether it needs evidence |
| IR-460 | Subtask | D · Empty and withheld results are indistinguishable at the response boundary |
| IR-459 | Subtask | C · Retrieval reports why it returned nothing |
| IR-458 | Subtask | B · Every answer state renders explicitly, and an unknown state fails safe |
| IR-457 | Subtask | A · Give the duplicate ADR-021 and ADR-023 files unique numbers |
| IR-456 | Story | Spec: The evidence decision — Phase 0 and a reader-invisible shadow pilot |
| IR-454 | Subtask | The eval harness can measure a refusal — unanswerable questions and a correct-refusal measure |
| IR-453 | Task | Ask IRIS refuses general-knowledge questions it could simply answer |
| IR-452 | Story | Name the type scale and raise it — the app reads a size too small, and Discover titles carry no weight |
| IR-451 | Subtask | B · Answer readability — heading hierarchy, table legibility, and a wider fluid chat column |
| IR-450 | Subtask | A · Answers render their Markdown — typography for Ask IRIS chat and AI Overview, one shared style |
| IR-449 | Subtask | F · The verbatim history window is a token budget, not a Turn count |
| IR-448 | Subtask | E · Failed and refused Turns leave the model's history and memory recall — split from IR-398 |
| IR-447 | Subtask | D · A Turn's answer is embedded and recalled, not only its question |
| IR-446 | Subtask | C · Memory recall applies a distance cut-off instead of always returning its top 4 Turns |
| IR-445 | Subtask | B · Resolution runs on every follow-up — delete the back-reference word list |
| IR-444 | Subtask | A · Amend ADR-026 §7 and §8 and note the input\_type choice in ADR-015 — the answer is embedded too, and resolution is no longer gated on a word list |
| IR-443 | Story | Spec: Conversational memory correctness — resolution gating, recall relevance, answer-side recall, refused Turns |
| IR-442 | Bug | Ask IRIS answered "not in the sources" for a paper named in the question — nothing detects when vector search misses the right paper |
| IR-440 | Bug | Retrieval never looks past 40 candidates — pgvector's hnsw.ef\_search default caps every filtered vector query, so the reranker's recall\_limit of 100 is never reached |
| IR-439 | Bug | A paid eval run lost its results file when the console could not encode the comparison table |
| IR-437 | Subtask | G · Record the decisions: the whole-document disclosure note, the glossary and traceability |
| IR-436 | Subtask | F · Visibility and disclosure are applied explicitly, not inherited |
| IR-435 | Subtask | E · Generation leaves the request and is queued |
| IR-434 | Subtask | D · An overview citation names a page |
| IR-433 | Subtask | C · The comprehensive skeleton replaces the two-paragraph prose question |
| IR-432 | Subtask | B · A paper too large to summarise says so |
| IR-431 | Subtask | A · The overview is assembled from the whole paper, in its own module |
| IR-430 | Subtask | E · Record the decisions: ADR-025 amendment, the Formula term, traceability and the rubric |
| IR-429 | Subtask | D · Mathematics renders, and an image never does |
| IR-428 | Subtask | C · Image syntax never survives into a stored answer |
| IR-427 | Subtask | B · Formulas are delimited where the element kind is still known |
| IR-426 | Subtask | A · The answer prompt gains a Markdown, LaTeX and no-image contract |
| IR-425 | Story | Spec: The AI Overview is comprehensive and grounded in the whole paper |
| IR-424 | Story | Spec: Answer presentation — Markdown structure, delimited formulas, and no invented images |
| IR-423 | Bug | A paper longer than voyage-context-4's 32k-token window cannot be indexed — the whole document is sent as one example |
| IR-422 | Bug | A long paper title crashes record creation — abstract\_file's max\_length (100) is too small for real titles |
| IR-420 | Story | Spec: Comments on published papers |
| IR-419 | Subtask | 24 · Review comments |
| IR-418 | Subtask | 23 · Capabilities payload |
| IR-417 | Subtask | 22 · Proposal continuation and lineage |
| IR-416 | Subtask | 21 · Record versions |
| IR-415 | Subtask | 20 · Seats, pool and coordinator |
| IR-414 | Subtask | F12 · Responsive and accessibility verification, and NFR evidence |
| IR-413 | Subtask | F1 · Navigation and information architecture (includes B2 needs\_action\_mine; consumes IR-415's review\_access) |
| IR-412 | Subtask | F6 · Review section v1 — timeline and action-bar shell |
| IR-411 | Subtask | F5 · Paper View sections and the capabilities adapter |
| IR-410 | Subtask | F4 · My Library absorbs My Workspace |
| IR-409 | Subtask | F3b · Prefill in Publish |
| IR-408 | Subtask | F3 · Publish dialog (manual metadata; manuscript-only) |
| IR-407 | Subtask | F2 · Discover redesign (Research tab) |
| IR-406 | Subtask | B1 · Metadata suggestions endpoint (manuscript Docling structure, no LLM) |
| IR-405 | Subtask | F0 · Shared primitives and the design language |
| IR-404 | Task | Chore: docs/adr/ has duplicate numbers — two ADR-021s and two ADR-023s |
| IR-403 | Task | Chore: resolve the duplicate ADR numbers (two ADR-021s, two ADR-023s) |
| IR-397 | Subtask | G · Passages are chosen, not truncated — per-paper cap, joined neighbours, token budget |
| IR-395 | Subtask | E · An exact term finds its papers — keyword and vector search fused behind a switch |
| IR-394 | Subtask | D · The eval harness measures what the model received, with labels that survive re-chunking |
| IR-393 | Subtask | C · Chunks carry a stored keyword index the database maintains |
| IR-392 | Subtask | B · Amend ADR-026 for Retry, question planning and feedback privacy, and ADR-027 for Listing questions |
| IR-391 | Subtask | A · New ADR for hybrid retrieval and passage selection, amending ADR-008 and ADR-023 |
| IR-388 | Subtask | M · Contract: delete the single-provider accessor and update traceability |
| IR-387 | Subtask | L · A structured completion record for every model call |
| IR-386 | Subtask | K · One circuit breaker per Inference task |
| IR-385 | Subtask | J · Same-vendor model fallback, and cross-vendor failover removed |
| IR-384 | Subtask | I · OpenRouter dialect: its own request shape, data policy, and native fallback field |
| IR-383 | Subtask | E · resolve runs as its own Inference task, on a model that exists |
| IR-382 | Subtask | H · Groq dialect: vendor request shape behind the adapter, with citation-marker normalisation |
| IR-381 | Subtask | G · Reasoning shows live in a collapsed panel, for the answer task only |
| IR-380 | Subtask | F · summary runs as its own Inference task |
| IR-379 | Subtask | D · Startup refuses an unknown Inference task, or a configured task with no key |
| IR-378 | Subtask | C · Profile and the closed Inference task set, with answer wired through it |
| IR-377 | Subtask | B · A stream carrying only Reasoning is an unavailable answer, not a blank Turn |
| IR-376 | Subtask | A · Amend ADR-021 and ADR-008 for per-task vendors and same-vendor fallback |
| IR-375 | Story | Spec: Inference tasks and Profiles — per-task model choice, visible Reasoning, same-vendor fallback |
| IR-374 | Story | Frontend redesign for the settled workflow: Discover + Publish, My Library, one capability-driven Paper View |
| IR-373 | Story | ADR-032: Adviser-first review, office reviewer pools, record versions and lineage, one capability-driven Paper View |
| IR-372 | Subtask | G · The Paper tab shows only the paper and Ask IRIS docked right, full width — no rail, no floating chat |
| IR-371 | Task | API rate limits come from configuration, with a higher development value, so a normal dev day does not lock the account out |
| IR-370 | Task | The unread-notifications count is fetched once per page, not once per component |
| IR-369 | Task | A paper's views count each account once, and Trending ranks papers by views gained in the last 30 days |
| IR-368 | Task | A rate-limited request tells the reader how long to wait, instead of "Something went wrong" |
| IR-367 | Task | Docling OCR is always on, even for PDFs that already carry a text layer — make it configurable so bulk ingestion on CPU finishes |
| IR-366 | Subtask | 9 · Close the palette guard: the whole frontend is white, black, grey and maroon |
| IR-365 | Subtask | 8 · The Ask IRIS hub and chat page use only white, black, grey and maroon |
| IR-364 | Subtask | 7 · Settings & Profile and the auth bootstrap screen use only white, black, grey and maroon |
| IR-363 | Subtask | 6 · The admin screens use only white, black, grey and maroon |
| IR-360 | Subtask | 3 · The submission wizard uses only white, black, grey and maroon |
| IR-359 | Subtask | 2 · Shared components and the app shell use only white, black, grey and maroon |
| IR-358 | Subtask | 1 · Shared status tones and a palette guard that stops off-palette colours coming back |
| IR-357 | Story | Roll out the white, black, grey and maroon palette across the frontend |
| IR-356 | Subtask | F · Paper View and Paper Chat get an editorial, university-style visual redesign |
| IR-355 | Subtask | E · Following a cross-paper citation keeps the originating Paper Chat conversation |
| IR-354 | Subtask | D · A citation lands on the highlighted passage, clear of the header and the chat, in every dock mode |
| IR-353 | Subtask | C · Find in this paper: search the open PDF's text and jump to each match |
| IR-352 | Subtask | B · The Paper tab is a contained PDF viewer that fits its pane, with docked chat beside it |
| IR-351 | Subtask | A · Paper Chat and the reader chrome stay available while the paper scrolls |
| IR-350 | Story | Paper reading workspace: Paper Chat stays beside the paper, find in this paper, citations land on the passage |
| IR-349 | Subtask | 09c · Document-request data is internal workflow data: restrict the list endpoint and the tracker's document\_requests\[\] |
| IR-348 | Bug | seed\_demo can crash with MultipleObjectsReturned when a record has a same-named ad-hoc upload slot |
| IR-347 | Task | Post-IR-262 maintenance: govern the document-request enums and correct the upload view's required-fields message |
| IR-346 | Subtask | 09b · An owner's normal upload to a requested slot fulfils the open document request |
| IR-345 | Subtask | 07 · Paper View's awaiting-resubmission rule lives in one place |
| IR-344 | Subtask | 09 · Find the workspace office line by accessible role and name |
| IR-343 | Subtask | 08 · Remove frontend casts and null guards the API contract does not need |
| IR-342 | Subtask | 06 · Screens use the server's wording for "in review", not a client label |
| IR-341 | Subtask | 05 · Make the workflow badge colour map exhaustive and type-checked |
| IR-340 | Subtask | 04 · Remove the stale ktto\_review entry from the status badge |
| IR-339 | Subtask | 03 · Architecture doc §6 states the soft-delete closure state the code uses |
| IR-338 | Subtask | 02 · Source-scan tests read only the project's own code, never local environments |
| IR-337 | Subtask | 01 · Give the duplicate ADR-021 and ADR-023 files unique numbers |
| IR-336 | Story | Post-IR-259 maintenance: ADR numbering, source-scan exclusions, §6 wording, and workflow-display cleanup |
| IR-335 | Subtask | B · Frontend: PDF.js reader with citation highlighting, centred Paper View, markdown overview |
| IR-334 | Subtask | A · Backend: manuscript endpoint, citation regions on the wire, real streaming, cached overview |
| IR-333 | Story | Paper reader: a citation opens the PDF at the highlighted passage |
| IR-332 | Story | Ask IRIS response-style selector (concise / balanced / thorough), and the Markdown that renders it |
| IR-331 | Task | Redesign Ask IRIS chat page UI (centered layout, no functional change) |
| IR-329 | Subtask | F · Frontend: streaming render, inline citation chips, and a live progress status line |
| IR-328 | Subtask | E · partial Turn state: interrupted streams persist safely |
| IR-327 | Subtask | D · Reasoning channel streams separately, never touching stored answer or citation parsing |
| IR-326 | Subtask | C · New streaming endpoint: live text deltas, progress events, post-stream citation resolution |
| IR-325 | Subtask | B · LLMProvider gains stream(), with a non-streaming default and a real streaming adapter |
| IR-324 | Subtask | A · ADR-030: Ask IRIS chat bypasses the gateway; record the streaming decision |
| IR-323 | Story | Event-shaped Ask IRIS answer path: streaming, reasoning-token foundation, inline citation chips |
| IR-321 | Task | Wire the resilience decorators around LLMProvider, and add a model fallback list |
| IR-320 | Task | Classify vendor failures by kind, not just by exception type |
| IR-319 | Task | Remove the dead OpenAI dependency and setting from the backend |
| IR-318 | Bug | Docker Compose never runs migrate — a container can boot and serve against an unmigrated schema |
| IR-317 | Story | Development-only disclosure bypass, so RAG work can continue while IR-250 is decided |
| IR-316 | Bug | Download requests accept any record id, bypassing the visibility predicate (existence oracle for private Proposals) |
| IR-315 | Bug | Excel bulk import fails in production: pyexcel is not installed, and CI skips the tests that would show it |
| IR-314 | Task | Heading depth is lost for Roman-numeral and lettered sections, flattening every context path |
| IR-313 | Task | Bulk-load a corpus of PDFs from a directory |
| IR-312 | Subtask | E · A proposer is told when their idea was already done here |
| IR-310 | Subtask | C · A proposer can say they are open to collaboration |
| IR-308 | Subtask | A · Related records found by meaning, not by keywords |
| IR-300 | Story | Notification failures are logged, and mark-read only touches your own notifications |
| IR-299 | Subtask | E · Stored citations are pointers, re-resolved on every read |
| IR-298 | Subtask | D · Paper Chat runs on Conversations, with a control to widen |
| IR-297 | Subtask | C · Nothing is forgotten — memory by retrieval over past Turns |
| IR-296 | Subtask | B · Follow-up questions are understood |
| IR-295 | Subtask | A · A Conversation that persists, private to its owner |
| IR-294 | Story | Conversations in Ask IRIS — persisted history and follow-up questions (ADR-019, ADR-026) |
| IR-293 | Subtask | E · Figures appear in Ask IRIS answers |
| IR-290 | Subtask | B · Formulas recovered as LaTeX |
| IR-289 | Subtask | A · Figures survive extraction and ride on their caption's chunk |
| IR-287 | Task | Upgrade: count real tokens, keeping today's chunk size |
| IR-285 | Subtask | G · Delete the superseded record-level retrieval stack |
| IR-284 | Subtask | F · Passages on the wire |
| IR-283 | Subtask | E · Composition root — Ask IRIS answers from the chunk corpus |
| IR-282 | Subtask | D · Resumable backfill, spend ceiling and Embedding Space promotion |
| IR-281 | Subtask | C · Contextualized chunk embedding through the provider port |
| IR-280 | Subtask | B · One Embedding Space at 1024 dimensions |
| IR-279 | Subtask | A · Degradation crosses the retrieval seam as data |
| IR-277 | Story | Ask IRIS on chunk-level retrieval (ADR-013 Phase 3) |
| IR-276 | Task | Restructure the traceability matrix so rows stop conflicting on every merge |
| IR-275 | Task | Add a cell-level merge resolver for the traceability matrix |
| IR-274 | Subtask | 19 · Contract: remove the fixed office pipeline and the intake party |
| IR-273 | Subtask | 17 · The owner submits a new version; only the requesting parties' clearances and seats reset |
| IR-272 | Subtask | 16 · A reviewer requests revision of a Record, against the version they reviewed |
| IR-271 | Subtask | 15 · The Adviser alone decides a Proposal: request revision, reject (Archived) or accept |
| IR-270 | Subtask | 14 · The Adviser accepts & publishes or rejects a Thesis/Project; RDCO decides specialist-path records |
| IR-269 | Subtask | 13 · An office reviewer clears or records a finding; an office completes when all its seats are done; RDCO opens only on the specialist path |
| IR-268 | Subtask | 12 · My Reviews — To review · In review · Done, over reviewer seats and office pools |
| IR-267 | Subtask | 03 · The assigned Adviser can complete an approved Proposal |
| IR-266 | Subtask | 02 · A Thesis/Research Record can request and receive ITSO review |
| IR-265 | Subtask | 01 · Intake and specialist offices can no longer terminally reject a Record |
| IR-264 | Subtask | 04 · Proposals leave Discover and Ask IRIS |
| IR-263 | Subtask | 10 · The requesting reviewer accepts or rejects uploads, or withdraws the request |
| IR-262 | Subtask | 09 · A reviewer requests a document and the owner uploads it |
| IR-261 | Subtask | 11 · Every record enters at its Adviser; the Adviser accepts & routes, and offices route onward, into office pools |
| IR-260 | Subtask | 18 · Cutover: every new submission enters at its Adviser, intake is retired, and in-flight Records migrate |
| IR-259 | Subtask | 08 · Workspace, badges and review permissions read workflow ownership from the API |
| IR-258 | Subtask | 07 · Review & Routing Tracker on every Record's paper view |
| IR-257 | Subtask | 06 · Shadow assignments for every Record (dual-write and backfill) |
| IR-256 | Subtask | 05 · Expand: workflow tables and vocabulary beside the current pipeline |
| IR-255 | Story | Implement adviser-first review, office reviewer pools and document requests (ADR-032 on ADR-021/022 machinery) |
| IR-254 | Story | Revise the MVP workflow: reviewer-directed routing and explicit document requests |
| IR-253 | Task | GroundedAnswerService is not on the request path — /api/v1/ai/ask/ still uses the ungated rag\_pipeline |
| IR-252 | Bug | Ask IRIS reports generative mode while serving extractive answers, and blames a key that is set |
| IR-251 | Bug | Backend CI gate fails on unused imports, and the suite takes 4.5 hours |
| IR-250 | Story | Spec: Each paper states its embargo, and a person ends it |
| IR-249 | Bug | Docling-serve gives up at 120s while IRIS waits 900s, so concurrent or slow uploads fail |
| IR-248 | Bug | An unnumbered false heading captures the numbered sections that follow it |
| IR-247 | Bug | A repeating page footer leaks into 27% of chunks because normalization trusts Docling's label |
| IR-246 | Bug | The Table of Contents is chunked into the RAG corpus |
| IR-245 | Bug | Figure and table captions are dropped — the traversal never descends into picture or table children |
| IR-244 | Bug | Section exclusion never fires on a numbered heading, so bibliographies are in the RAG corpus |
| IR-243 | Bug | AI\_CHUNK\_MAX\_TOKENS counts whitespace words, not real tokens — ceiling reads \~44% smaller than it is |
| IR-242 | Bug | Context path is flat (depth 1) — Docling heading levels don't reflect thesis subsection nesting |
| IR-241 | Bug | Merge a heading-only section into its neighbour, not only within-section |
| IR-240 | Bug | extract\_manuscript\_text is unrouted, so it runs on a worker with no Docling access |
| IR-239 | Bug | Key the chunking decision on document type, not on which extraction task ran |
| IR-238 | Bug | hydrateAuth is the one refresh path that bypasses the refreshOnce gate, so a reload can sign you out |
| IR-233 | Bug | Resubmitting a declined record lands straight back in declined — the clearance-aware resubmission path does not visibly run |
| IR-213 | Subtask | D · The email-verification screen joins the shared layout and announces its result |
| IR-212 | Subtask | C · The signup form adopts the accessible primitives, and its nine controls get names |
| IR-211 | Subtask | B · The entry screens have exactly one top-level heading at every breakpoint |
| IR-210 | Subtask | A · The frontend gets a test seam — one runner, one render, axe in CI |
| IR-209 | Story | Spec: the signup and email-verification screens become accessible, and the frontend gets a test seam |
| IR-208 | Bug | The entry screens are not usable on a phone — the brand panel fills the viewport above the form |
| IR-207 | Subtask | 4 · Gold-on-text becomes impossible to reintroduce |
| IR-206 | Subtask | 3 · The entry screens share one brand panel, with the invented statistics gone |
| IR-205 | Subtask | 2 · The remaining entry-screen actions adopt the button primitive |
| IR-204 | Subtask | 1 · The login form adopts the accessible primitives |
| IR-203 | Bug | The entry screens fail WCAG AA on their primary button and advertise invented statistics |
| IR-202 | Bug | test\_chunker\_core\[fixed-window\] flakes on a Hypothesis FailedHealthCheck |
| IR-201 | Bug | Login sends four of six roles to /review/pending, a route IR-143 deleted — 404 straight after sign-in |
| IR-200 | Bug | Recreating the backend container breaks login until nginx restarts (nginx caches the backend IP) |
| IR-199 | Bug | The celery routing test's broker check can no longer fail, because conftest forces the broker it checks |
| IR-198 | Bug | The backend image cannot be built on main — collectstatic hits IR-154's required() DB vars |
| IR-197 | Subtask | A2 · Workflow characterisation suite — the pre-IR-136 behavioural baseline |
| IR-196 | Bug | Celery routing test never runs on memory:// — app.conf broker override is silently ignored |
| IR-195 | Bug | Scope RAG chunking to the manuscript only; stop chunking supplementary uploads and start chunking the required paper |
| IR-194 | Subtask | Hypothesis property tests flake on HealthCheck.too\_slow under load |
| IR-170 | Subtask | Users could edit their own email and self-grant verification/role/staff/consent |
| IR-166 | Subtask | A · Session expiry and audit log immutability |
| IR-165 | Subtask | C · Remove the is\_staff bypass and add the authorization regression suite |
| IR-164 | Subtask | B · Fix Celery queue routing — the AI-app stub-shadowing this card was written against is already resolved |
| IR-163 | Subtask | A · CI pipeline, backend test harness and scanning |
| IR-161 | Subtask | D · Submission wizard — type first, route preview, explicit submit |
| IR-160 | Subtask | C · One permission map — nav and routes from a single source, per the role→screen matrix |
| IR-159 | Subtask | B · Consolidate token storage and fix the refresh path |
| IR-158 | Subtask | A · Design-system and accessibility primitive fixes |
| IR-153 | Subtask | B · Object-level authorization on records and documents |
| IR-152 | Subtask | A · Remove the unauthenticated /media/ route |
| IR-150 | Story | Backend and CI hardening |
| IR-147 | Story | Security gate before the app is public |
| IR-145 | Subtask | K · Workflow and reviewer routing evidence |
| IR-144 | Subtask | J · Audit workflow events and instrument time-on-task |
| IR-143 | Subtask | I · Merge the review queues and make the decision screen self-sufficient |
| IR-142 | Subtask | H · Record detail — decline banner, worded preservation, full block order |
| IR-141 | Subtask | G · ClearanceTrack, ClearanceStatus and PreservationNotice — the remaining states and semantics |
| IR-140 | Subtask | F · Workflow transition tests across both resubmission policies |
| IR-139 | Subtask | E · Serialize clearance state — route\[\], resubmission{}, server-derived preserved |
| IR-138 | Subtask | D · Transaction boundaries on workflow transitions |
| IR-137 | Subtask | C · Configurable restart-all resubmission policy |
| IR-136 | Subtask | B · Declarative transition table |
| IR-135 | Subtask | A · core/enums.py — one TextChoices per concept |
| IR-134 | Story | Declarative workflow engine and clearance-aware resubmission (ADR-002/ADR-003) |
| IR-133 | Subtask | G · Retrieval eval harness (recall@10) |
| IR-132 | Subtask | F · Vendor resilience and Redis rate limiting/caching |
| IR-131 | Subtask | E · Grounded answers with citations |
| IR-130 | Subtask | D · Reranking wired into retrieval |
| IR-129 | Subtask | C · Two-stage retrieval (the Retriever seam) |
| IR-128 | Subtask | B · Voyage adapters: embedding and reranker (gateway) |
| IR-127 | Subtask | A · DisclosurePolicy module |
| IR-126 | Bug | accounts/0003 seeds College/Department/Course with explicit ids, leaving the Postgres sequence at 1 |
| IR-122 | Bug | SECURITY: any user could change their own email via PATCH /users/me/ (fixed in PR #24) |
| IR-121 | Story | Calls and Conferences — an opportunities board (new apps/opportunities) |
| IR-120 | Story | Dead permission\_classes kwargs silently weakened 6 endpoints — swept, fixed, tested |
| IR-119 | Story | RDCO office-amend UI at intake (ADR-016 fast-follow) — confirm/override requested ITSO/IERC/KTTO |
| IR-117 | Story | Reader-side surfaces — Discover and My Library (built ahead of scope, needs a disposition) |
| IR-116 | Subtask | H · End-to-end ingestion on a real thesis |
| IR-115 | Subtask | G · Atomic swap, incremental re-chunk, idempotency and lifecycle |
| IR-114 | Subtask | F · Chunk persistence and the repository contract |
| IR-113 | Subtask | E · Normalizer and citation regions |
| IR-112 | Subtask | D · Context-path decorator |
| IR-111 | Subtask | C · Structural splitting cascade |
| IR-110 | Subtask | B · Chunker core — value objects, port, registry, content hash |
| IR-109 | Subtask | A · EmbeddingSpace as data, and the embedding port reshape |
| IR-108 | Story | RAG query path — Voyage embedding, two-stage retrieval, reranking, grounded answers (ADR-013 Phase 3) |
| IR-107 | Story | Docling-serve structured extraction — replace the prototype extractor chain |
| IR-106 | Story | Resolve the AI gateway architecture contradiction |
| IR-105 | Story | Establish Jira and Git traceability convention |
| IR-98 | Story | P2-10 Complete the test and security documentation |
| IR-97 | Story | P2-09 Requirements traceability matrix |
| IR-94 | Story | P2-08 Define institutional configuration boundaries |
| IR-89 | Story | RAG chunk-level pipeline — chunker and persistence (ADR-013 Phases 1-2) |
| IR-62 | Story | P0-06 Remove apps/storage |
| IR-51 | Task | Architecture Grill-Me & MVP Decision Review |
| IR-50 | Task | Architecture Refactoring Validation & Task Breakdown |

## Closed

| Ticket | Type | Title |
| --- | --- | --- |
| IR-1235 | Subtask | 3 · Ask IRIS uses the design system's type roles and one outline icon set |
| IR-1228 | Task | An unsubmitted draft is its submitter's alone: nobody else can open it |
| IR-1182 | Bug | Phone Discover shows four rows of controls again, with Filters cut off |
| IR-1130 | Story | Discover's paper covers load a small first-page image instead of the whole manuscript |
| IR-1065 | Subtask | 8 · RDCO's publish warning, and IP applications in KTTO's My Reviews |
| IR-1064 | Subtask | 7 · Paper View shows the IP applications panel, the request form and KTTO's step actions |
| IR-1063 | Subtask | 6 · Remove UploadReview and UploadStatus |
| IR-1062 | Subtask | 5 · Each application kind has its own document slots on Setup, and the submission loses its IP slots |
| IR-1061 | Subtask | 4 · RDCO is warned before publishing a paper with an unfiled IP application |
| IR-1060 | Subtask | 3 · Starting an IP application sets the IP mark, and "Patent: filed / granted" replaces the IP type label |
| IR-1059 | Subtask | 2 · KTTO works IP applications from its pool and My Reviews |
| IR-1058 | Subtask | 1 · A paper's IP applications move through their steps, with inventors and the office filed with |
| IR-1000 | Task | Add section navigation to the paper Overview |
| IR-979 | Story | Spec: TBI reviews a paper for commercialization and records its recommendations |
| IR-978 | Story | Spec: KTTO tracks a paper's IP application through For Application, Reviewed, Filed and Approved or Disapproved |
| IR-867 | Task | Implement Publish sharing restrictions decision and context layout |
| IR-809 | Story | seed\_demo fills every built screen: download and delete requests, saved papers, review comments, Calls & Conferences |
| IR-773 | Subtask | Import records textarea has no accessible name |
| IR-716 | Story | Spec: Versioned research publication, upgrades and IR-605 cutover evidence |
| IR-664 | Subtask | \[Superseded by IR-675\] 1 · A download link works once, travels outside the URL query, and every redemption is audited |
| IR-658 | Subtask | \[Duplicate of IR-642\] 3 · Forgot password: self-service reset by email |
| IR-599 | Subtask | Add optional public research with separate provenance and egress controls |
| IR-527 | Subtask | C · The floating "Ask about this paper" button covers no content |
| IR-520 | Story | Paper View Overview declutter: status shown once, no leftover rows, no empty AI card, nothing covering the rail |
| IR-505 | Story | Research lane · Deferred: evaluate the research lane (question set, metrics, shadow mode) |
| IR-484 | Story | Spec: Jev-first evidence routing and the ungrounded answer path |
| IR-455 | Subtask | Reconcile PR #135 documentation with created tickets and approved MVP scope |
| IR-390 | Story | Spec: Hybrid retrieval, passage selection and measured RAG quality — fusion, relevance cut-off, Retry, Listing questions, reader feedback |
| IR-361 | Subtask | 4 · The clearance status strip (and PeerClearanceStrip, if kept) use only white, black, grey and maroon |
| IR-322 | Task | Measure real Ask IRIS prompt size before building context-shedding |
| IR-171 | Story | Governing docs still name feat/rag-service as the baseline branch |
| IR-169 | Story | FR-M2-06/07 descope may be aimed at the wrong requirement — resolve before the SRS refactor |
| IR-149 | Story | Frontend foundation and pilot surface |
| IR-125 | Story | Notification preferences — needs a model and designed semantics, not a toggle panel |
| IR-124 | Story | Self-service session management ("your devices") — needs a per-user endpoint and an SRS note |
| IR-54 | Epic | S2 Epic C: Engineering Practice and Delivery |
| IR-53 | Epic | S2 Epic B: Workflow and Thesis Contribution |
| IR-52 | Epic | S2 Epic A: Platform Stability and Security |

## Duplicate

| Ticket | Type | Title |
| --- | --- | --- |
| IR-1224 | Bug | CI Security gate blocks every PR on picomatch GHSA-fc5q-39xc-vjpf, which has no fixed release |
| IR-362 | Subtask | 5 · Calls & Conferences and Notifications use only white, black, grey and maroon |
