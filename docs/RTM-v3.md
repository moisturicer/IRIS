## **CEBU INSTITUTE OF TECHNOLOGY**

**UNIVERSITY**

COLLEGE OF COMPUTER STUDIES

# **Requirements Traceability Matrix**

## *for*

## I.R.I.S. – Intelligent Research & IP System

*Requirements Traceability Matrix · I.R.I.S. · For SRS v3 · Document Version: 1.2*

# Change History

| Version | Date | Reason | Feedback |
| :---: | :---: | ----- | :---: |
| 1.0 | December 10, 2026 | First issue (IR-1402): every requirement traced to its SRS, SDD, implementation and test references for SRS v3, SDD v3 and STD 3.0 as merged on `main`, which describe the system at commit `78c45730` (9 December 2026). Generated from those documents, so every reference and count matches them. | Pending review |
| 1.1 | December 11, 2026 | Regenerated (IR-1402) for SRS v3, SDD v3 and STD 3.0 as re-pinned to `f48edb0c` (11 December 2026, IR-1416): the review route of ADR-078 (IR-1413) and the work of IR-1398 to IR-1412. | Pending review |
| 1.2 | December 13, 2026 | Regenerated (IR-1402) after STD 3.0 recorded its manual run on the pin (L-13: 244 of 247 cases pass, 3 not executed) and SRS v3 and SDD v3 took the matrix statuses of 13 December 2026 (IR-1420): the load test, the final user evaluation and 31 features now VERIFIED. | Pending review |

# 1. Introduction

This matrix traces each of the 71 requirements in the [Requirements Inventory](REQ-INVENTORY-v3.md) forward to where [SRS v3](SRS-v3.md) specifies it, where [SDD v3](SDD-v3.md) designs it, the code that implements it and the [STD 3.0](STD-v3.md) cases that test it. Its columns follow the course template (Traceability Matrix).

**How each column is filled.**

- **SRS Reference.** The SRS v3 section, its use cases (M1-1.1 and so on), and the figure numbers of its use-case diagrams (UC), activity diagrams (AD) and wireframes (WF).
- **SDD Reference.** The SDD v3 section and the figure numbers of its class diagrams (CD), sequence diagrams (SD), user interfaces (UI) and database schemas (DB). Non-functional requirements are designed across the system (SDD v3 Section 2), so they have no feature section.
- **Implementation Module(s)/Component(s).** The files and folders named in the requirement's component tables in SDD v3, as they are at `f48edb0c`.
- **STD Reference.** The STD 3.0 case ids for the requirement.
- **Status.** The STD 3.0 results of those cases.

Table 1: Traceability Matrix, SRS v3

| Requirement ID | SRS Reference (Use Cases, Activity Diagrams, Wireframes) | SDD Reference (Class Diagrams, Sequence Diagrams, User Interfaces, Databases) | Implementation Module(s)/Component(s) | STD Reference (Test Case IDs) | Status |
| :---: | --- | --- | --- | --- | :---: |
| **FR-1.1** | §3.2.1.1; M1-1.1, M1-1.2; UC Fig. 1; AD Fig. 2, 3; WF Fig. 4 | §3.1.1; CD Fig. 4; SD Fig. 5; UI Fig. 3; DB Fig. 6 | `frontend/src/features/auth/SignupPage.tsx`<br>`frontend/src/components/ui/Modal.tsx`<br>`frontend/src/features/auth/`<br>`frontend/src/api/`<br>`backend/apps/accounts/views.py`<br>`backend/apps/accounts/serializers.py`<br>`backend/apps/accounts/models.py`<br>`backend/apps/accounts/recovery/`<br>`backend/apps/accounts/tasks.py` | STD-1.1-01, 02, 03, 04, 05, 06 | Passed (6 of 6) |
| **FR-1.2** | §3.2.1.2; M1-2.1, M1-2.2, M1-2.3, M1-2.4; UC Fig. 5; AD Fig. 6, 7; WF Fig. 8, 9 | §3.1.2; CD Fig. 9; SD Fig. 10, 11; UI Fig. 7, 8 | `frontend/src/features/auth/LoginPage.tsx`<br>`frontend/src/api/client.ts`<br>`frontend/src/lib/`<br>`backend/apps/accounts/views.py`<br>`backend/apps/accounts/refresh_cookie.py`<br>`backend/apps/accounts/sessions.py`<br>`backend/apps/accounts/models.py` | STD-1.2-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-1.3** | §3.2.1.3; M1-3.1; UC Fig. 10; AD Fig. 11; WF Fig. 13 | §3.1.3; CD Fig. 13; SD Fig. 14, 15; UI Fig. 12; DB Fig. 16 | `frontend/src/features/auth/LoginPage.tsx`<br>`backend/core/throttling.py`<br>`backend/apps/accounts/lockout.py` | STD-1.3-01, 02, 03 | Passed (3 of 3) |
| **FR-1.4** | §3.2.1.4; M1-4.1; UC Fig. 14; AD Fig. 15; WF Fig. 16 | §3.1.4; SD Fig. 18; UI Fig. 17 | `frontend/src/features/auth/`<br>`backend/apps/accounts/recovery/service.py`<br>`backend/apps/accounts/recovery/tasks.py`<br>`backend/apps/accounts/models.py` | STD-1.4-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-1.5** | §3.2.1.5; M1-5.1; UC Fig. 17; AD Fig. 18; WF Fig. 19 | §3.1.5; CD Fig. 20; SD Fig. 21; UI Fig. 19; DB Fig. 22 | `frontend/src/features/accounts/RoleRequestsPage.tsx`<br>`frontend/src/features/accounts/UserListPage.tsx`<br>`backend/core/permissions.py`<br>`backend/apps/accounts/views.py`<br>`backend/apps/accounts/models.py` | STD-1.5-01, 02, 03 | Passed (3 of 3) |
| **FR-1.6** | §3.2.1.6; M1-6.1; UC Fig. 20; AD Fig. 21; WF Fig. 22 | §3.1.6; SD Fig. 24; UI Fig. 23 | `frontend/src/features/accounts/UserListPage.tsx`<br>`frontend/src/features/admin/SessionsPage.tsx`<br>`backend/apps/accounts/views.py` | STD-1.6-01, 02 | Passed (2 of 2) |
| **FR-1.7** | §3.2.1.7; M1-7.1; UC Fig. 23; AD Fig. 24; WF Fig. 25 | §3.1.7; CD Fig. 26; SD Fig. 27; UI Fig. 25 | `frontend/src/features/settings/`<br>`frontend/src/features/admin/`<br>`backend/apps/accounts/personal_data/export.py`<br>`backend/apps/accounts/deletion/`<br>`backend/apps/audit/tasks.py` | STD-1.7-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-2.1** | §3.2.2.1; M2-1.1; UC Fig. 26; AD Fig. 27; WF Fig. 28, 29 | §3.2.1; CD Fig. 30; SD Fig. 31; UI Fig. 28, 29; DB Fig. 32 | `frontend/src/features/publish/PublishDialog.tsx`<br>`frontend/src/api/`<br>`frontend/src/features/records/metadata/OwnerPicker.tsx`<br>`frontend/src/features/publish/DocumentsStep.tsx`<br>`backend/apps/records/views.py`<br>`backend/apps/records/versions.py`<br>`backend/apps/records/duplicates.py`<br>`backend/apps/records/models.py` | STD-2.1-01, 02, 03, 04, 05, 06 | Passed (6 of 6) |
| **FR-2.2** | §3.2.2.2; M2-2.1; UC Fig. 30; AD Fig. 31; WF Fig. 32, 33, 34 | §3.2.2; CD Fig. 36; SD Fig. 37; UI Fig. 33, 34, 35; DB Fig. 38 | `frontend/src/features/setup/SetupPage.tsx`<br>`frontend/src/features/guidelines/GuidelinesPage.tsx`<br>`backend/apps/documents/setup.py`<br>`backend/apps/documents/setup_views.py`<br>`backend/apps/documents/models.py` | STD-2.2-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-2.3** | §3.2.2.3; M2-3.1; UC Fig. 35; AD Fig. 36; WF Fig. 37 | §3.2.3; CD Fig. 39; SD Fig. 40 | `frontend/src/features/publish/`<br>`backend/apps/documents/validators.py`<br>`backend/apps/documents/scanning.py`<br>`backend/apps/documents/models.py` | STD-2.3-01, 02, 03 | Passed (3 of 3) |
| **FR-2.4** | §3.2.2.4; M2-4.1; UC Fig. 38; AD Fig. 39; WF Fig. 40 | §3.2.4; CD Fig. 42; SD Fig. 43; UI Fig. 41 | `frontend/src/features/records/paper-view/`<br>`backend/apps/records/versions.py`<br>`backend/apps/records/review_text/`<br>`backend/apps/reviews/version_comparison.py`<br>`backend/apps/records/models.py` | STD-2.4-01, 02, 03 | Passed (3 of 3) |
| **FR-2.5** | §3.2.2.5; M2-5.1; UC Fig. 41; AD Fig. 42; WF Fig. 43, 44 | §3.2.5; CD Fig. 46; SD Fig. 47; UI Fig. 44, 45; DB Fig. 48 | `frontend/src/features/records/paper-view/`<br>`frontend/src/features/library/DownloadRequestsView.tsx`<br>`frontend/src/features/admin/DownloadRequestsPage.tsx`<br>`backend/apps/records/views.py`<br>`backend/apps/records/download_service.py`<br>`backend/apps/records/watermark.py`<br>`backend/apps/records/models.py` | STD-2.5-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-2.6** | §3.2.2.6; M2-6.1; UC Fig. 45; AD Fig. 46; WF Fig. 47 | §3.2.6; CD Fig. 50; SD Fig. 51; UI Fig. 49 | `frontend/src/features/admin/DeleteRequestsPage.tsx`<br>`backend/apps/records/views.py`<br>`backend/apps/records/models.py` | STD-2.6-01, 02, 03 | Passed (3 of 3) |
| **FR-2.7** | §3.2.2.7; M2-7.1; UC Fig. 48; AD Fig. 49; WF Fig. 51 | §3.2.7; SD Fig. 53, 54, 55; UI Fig. 52 | `frontend/src/features/records/ImportRecordsPage.tsx`<br>`backend/apps/records/views.py`<br>`backend/apps/records/services.py` | STD-2.7-01, 02, 03, 04, 05 | 4 of 5 passed; 1 not executed |
| **FR-2.8** | §3.2.2.8; M2-8.1; UC Fig. 52; AD Fig. 53; WF Fig. 55, 56 | §3.2.8; CD Fig. 58; SD Fig. 59, 60; UI Fig. 56, 57 | `frontend/src/features/discover/DiscoverPage.tsx`<br>`frontend/src/features/records/paper-view/`<br>`backend/apps/records/views.py`<br>`backend/apps/records/filters.py`<br>`backend/apps/records/` | STD-2.8-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-2.9** | §3.2.2.9; M2-9.1; UC Fig. 57; AD Fig. 58; WF Fig. 59 | §3.2.9; SD Fig. 62; UI Fig. 61 | `frontend/src/features/document-requests/RequestDocumentDialog.tsx`<br>`frontend/src/features/document-requests/RequestedTemplate.tsx`<br>`backend/apps/documents/models.py`<br>`backend/apps/documents/request_templates.py`<br>`backend/apps/documents/requests.py`<br>`backend/apps/documents/views.py` | STD-2.9-01, 02, 03 | Passed (3 of 3) |
| **FR-2.10** | §3.2.2.10; M2-10.1; UC Fig. 60; AD Fig. 61; WF Fig. 62 | §3.2.10; SD Fig. 64; UI Fig. 63 | `frontend/src/features/setup/SetupPage.tsx`<br>`frontend/src/features/`<br>`backend/apps/records/models.py`<br>`backend/apps/documents/setup.py`<br>`backend/apps/records/lifecycle.py`<br>`backend/apps/documents/setup_views.py` | STD-2.10-01, 02 | Passed (2 of 2) |
| **FR-2.11** | §3.2.2.11; M2-11.1; UC Fig. 63; AD Fig. 64; WF Fig. 65 | §3.2.11; SD Fig. 66; UI Fig. 65 | `frontend/src/features/setup/AreasSection.tsx`<br>`frontend/src/lib/areas.ts`<br>`backend/apps/records/models.py`<br>`backend/apps/documents/setup.py`<br>`backend/apps/documents/setup_views.py`<br>`backend/apps/records/serializers.py`<br>`backend/apps/opportunities/serializers.py` | STD-2.11-01, 02, 03 | Passed (3 of 3) |
| **FR-2.12** | §3.2.2.12; M2-12.1; UC Fig. 66; AD Fig. 67; WF Fig. 68, 69 | §3.2.12; CD Fig. 69; SD Fig. 70; UI Fig. 67, 68; DB Fig. 71 | `frontend/src/features/records/paper-view/AlsoPublishedIn.tsx`<br>`frontend/src/features/admin/PublicationEntriesPage.tsx`<br>`backend/apps/records/models.py`<br>`backend/apps/records/external_publications.py`<br>`backend/apps/records/views.py` | STD-2.12-01, 02, 03 | Passed (3 of 3) |
| **FR-3.1** | §3.2.3.1; M3-1.1; UC Fig. 71; AD Fig. 72; WF Fig. 73, 74, 75 | §3.3.1; CD Fig. 76; SD Fig. 77; UI Fig. 73, 74, 75; DB Fig. 78 | `frontend/src/features/review/MyReviewsPage.tsx`<br>`frontend/src/features/records/paper-view/`<br>`frontend/src/features/records/paper-view/useViewLocation.ts`<br>`frontend/src/features/records/paper-view/threads/FinishReviewDialog.tsx`<br>`frontend/src/features/records/paper-view/RouteDialog.tsx`<br>`backend/apps/reviews/routing.py`<br>`backend/apps/reviews/decisions.py`<br>`backend/apps/records/continuation.py`<br>`frontend/src/features/records/ContinueProposal.tsx`<br>`backend/apps/reviews/finish_review.py`<br>`backend/apps/reviews/models.py` | STD-3.1-01, 02, 03, 04, 05, 06, 07 | Passed (7 of 7) |
| **FR-3.2** | §3.2.3.2; M3-2.1, M3-2.2; UC Fig. 76; AD Fig. 77; WF Fig. 78, 79, 80 | §3.3.2; SD Fig. 82; UI Fig. 79, 80, 81 | `frontend/src/features/records/paper-view/`<br>`backend/apps/reviews/routing.py`<br>`backend/apps/reviews/decisions.py`<br>`backend/apps/reviews/readiness.py`<br>`backend/apps/records/` | STD-3.2-01, 02, 03, 04, 11, 12, 06, 07, 08, 13, 10 | Passed (11 of 11) |
| **FR-3.3** | §3.2.3.3; M3-3.1; UC Fig. 81; AD Fig. 82; WF Fig. 83 | §3.3.3; SD Fig. 84; UI Fig. 83 | `frontend/src/features/review/OfficeConsolePage.tsx`<br>`frontend/src/features/`<br>`backend/apps/reviews/seats.py`<br>`backend/apps/reviews/`<br>`backend/apps/reviews/models.py` | STD-3.3-01, 02, 03, 04, 05, 06, 07, 08, 09 | Passed (9 of 9) |
| **FR-3.4** | §3.2.3.4; M3-4.1; UC Fig. 84; AD Fig. 85; WF Fig. 87, 88, 89 | §3.3.4; SD Fig. 87, 88; UI Fig. 85, 86 | `frontend/src/features/records/paper-view/`<br>`backend/apps/reviews/finish_review.py`<br>`backend/apps/reviews/revisions.py`<br>`backend/apps/documents/requests.py`<br>`backend/apps/reviews/new_version.py`<br>`backend/apps/records/lifecycle.py`<br>`backend/apps/reviews/clearance_state.py` | STD-3.4-01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24 | Passed (24 of 24) |
| **FR-3.5** | §3.2.3.5; M3-5.1; UC Fig. 90; AD Fig. 91; WF Fig. 92, 93, 94 | §3.3.5; CD Fig. 92; SD Fig. 93; UI Fig. 89, 90, 91; DB Fig. 94 | `frontend/src/features/document-requests/`<br>`frontend/src/features/records/paper-view/`<br>`backend/apps/documents/requests.py`<br>`backend/apps/records/views.py`<br>`backend/apps/documents/models.py`<br>`backend/apps/documents/` | STD-3.5-01, 02, 03, 05, 06, 07, 08, 09, 10 | Passed (9 of 9) |
| **FR-3.6** | §3.2.3.6; M3-6.1; UC Fig. 95; AD Fig. 96; WF Fig. 97 | §3.3.6; CD Fig. 95; SD Fig. 96; DB Fig. 97 | `frontend/src/features/records/paper-view/`<br>`frontend/src/features/admin/ReportedCommentsPage.tsx`<br>`backend/apps/reviews/`<br>`backend/apps/records/views.py`<br>`backend/apps/reviews/models.py` | STD-3.6-01, 02, 03, 04, 05, 06 | Passed (6 of 6) |
| **FR-3.7** | §3.2.3.7; M3-7.1; UC Fig. 98; AD Fig. 99; WF Fig. 100 | §3.3.7; CD Fig. 99; SD Fig. 100; UI Fig. 98; DB Fig. 101 | `frontend/src/features/review/ExtendDueDateDialog.tsx`<br>`frontend/src/features/review/ReviewAnalyticsPage.tsx`<br>`backend/apps/reviews/deadlines.py`<br>`backend/apps/reviews/reminders.py`<br>`backend/apps/reviews/tasks.py`<br>`backend/apps/reviews/analytics.py` | STD-3.7-01, 02, 03, 04, 05, 06 | Passed (6 of 6) |
| **FR-3.8** | §3.2.3.8; M3-8.1; UC Fig. 101; AD Fig. 102; WF Fig. 103, 104 | §3.3.8; CD Fig. 103; SD Fig. 104; UI Fig. 102; DB Fig. 105 | `frontend/src/features/records/paper-view/IpDocuments.tsx`<br>`frontend/src/features/records/paper-view/`<br>`frontend/src/features/records/paper-view/DecisionDialog.tsx`<br>`frontend/src/features/discover/`<br>`backend/apps/documents/models.py`<br>`backend/apps/documents/ip_documents.py`<br>`backend/apps/records/models.py`<br>`backend/apps/records/`<br>`backend/apps/reviews/decisions.py` | STD-3.8-01, 02, 03, 04, 05, 06 | Passed (6 of 6) |
| **FR-4.1** | §3.2.4.1; M4-1.1; UC Fig. 105; AD Fig. 106; WF Fig. 107 | §3.4.1; CD Fig. 107; SD Fig. 108; UI Fig. 106; DB Fig. 109 | `frontend/src/features/notifications/NotificationsPage.tsx`<br>`frontend/src/store/notifications.store.ts`<br>`backend/apps/notifications/services.py`<br>`backend/apps/notifications/settling.py`<br>`backend/apps/notifications/models.py` | STD-4.1-01, 02, 03 | Passed (3 of 3) |
| **FR-4.2** | §3.2.4.2; M4-2.1; UC Fig. 108; AD Fig. 109 | §3.4.2; SD Fig. 110, 111 | `frontend/src/lib/live.ts`<br>`frontend/src/hooks/`<br>`backend/apps/live/` | STD-4.2-01, 02, 03, 04, 05 | Passed (5 of 5) |
| **FR-5.1** | §3.2.5.1; M5-1.1; UC Fig. 110; AD Fig. 111 | §3.5.1; CD Fig. 112; SD Fig. 113; DB Fig. 114 | `frontend/src/features/`<br>`backend/apps/documents/tasks.py`<br>`backend/apps/ai/extraction/unstructured_client.py`<br>`backend/apps/ai/extraction/shaping_unstructured.py`<br>`backend/apps/documents/models.py` | STD-5.1-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-5.2** | §3.2.5.2; M5-2.1; UC Fig. 112; AD Fig. 113 | §3.5.2; CD Fig. 115; SD Fig. 116; DB Fig. 117 | `backend/apps/ai/tasks.py`<br>`backend/apps/ai/chunking/`<br>`backend/apps/ai/models/` | STD-5.2-01, 02, 03 | Passed (3 of 3) |
| **FR-5.3** | §3.2.5.3; M5-3.1; UC Fig. 114; AD Fig. 115; WF Fig. 116 | §3.5.3; SD Fig. 118 | `frontend/src/features/records/paper-view/EmbargoCard.tsx`<br>`backend/apps/ai/policy/disclosure.py`<br>`backend/apps/records/`<br>`backend/apps/ai/grants/` | STD-5.3-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-5.4** | §3.2.5.4; M5-4.1; UC Fig. 117; AD Fig. 118; WF Fig. 119 | §3.5.4; CD Fig. 120; SD Fig. 121, 122; UI Fig. 119; DB Fig. 123 | `frontend/src/features/ai/`<br>`frontend/src/api/runtimeReader.ts`<br>`frontend/src/features/ai/components/RuntimeReader.tsx`<br>`backend/apps/ai/views/grants.py`<br>`ai/api`<br>`ai/runs`<br>`ai/agent`<br>`ai/research`<br>`ai/runs/migrations/` | STD-5.4-01, 02, 03, 04, 05, 06, 07 | Passed (7 of 7) |
| **FR-5.5** | §3.2.5.5; M5-5.1; UC Fig. 120; AD Fig. 121; WF Fig. 122 | §3.5.5; SD Fig. 124 | `frontend/src/features/records/paper-view/`<br>`backend/apps/ai/grants/` | STD-5.5-01, 02, 03 | Passed (3 of 3) |
| **FR-5.6** | §3.2.5.6; M5-6.1; UC Fig. 123; AD Fig. 124; WF Fig. 125 | §3.5.6; CD Fig. 125; SD Fig. 126; DB Fig. 127 | `frontend/src/features/records/paper-view/PaperAiOverview.tsx`<br>`backend/apps/ai/overview/service.py`<br>`backend/apps/ai/tasks.py`<br>`backend/apps/ai/models/` | STD-5.6-01, 02, 03 | Passed (3 of 3) |
| **FR-5.7** | §3.2.5.7; M5-7.1; UC Fig. 126; AD Fig. 127; WF Fig. 128 | §3.5.7; SD Fig. 128 | `frontend/src/features/`<br>`backend/apps/ai/views/chatbot.py`<br>`ai/status/` | STD-5.7-01, 02 | Passed (2 of 2) |
| **FR-5.8** | §3.2.5.8; M5-8.1; UC Fig. 129; AD Fig. 130 | §3.5.8; SD Fig. 129 | `backend/apps/ai/views/embedding.py`<br>`backend/apps/ai/models/` | STD-5.8-01, 02, 04 | Passed (3 of 3) |
| **FR-6.1** | §3.2.6.1; M6-1.1; UC Fig. 131; AD Fig. 132; WF Fig. 133, 134, 135 | §3.6.1; CD Fig. 133; SD Fig. 134; UI Fig. 130, 131, 132; DB Fig. 135 | `frontend/src/features/library/`<br>`backend/apps/library/views.py`<br>`backend/apps/library/models.py` | STD-6.1-01, 02 | Passed (2 of 2) |
| **FR-6.2** | §3.2.6.2; M6-2.1; UC Fig. 136; AD Fig. 137; WF Fig. 138 | §3.6.2 | `frontend/src/features/library/MyLibraryPage.tsx`<br>`backend/apps/library/folders.py`<br>`backend/apps/library/models.py` | STD-6.2-01, 02 | Passed (2 of 2) |
| **FR-6.3** | §3.2.6.3; M6-3.1; UC Fig. 139; AD Fig. 140 | §3.6.3 | `frontend/src/features/records/paper-view/`<br>`backend/apps/library/`<br>`backend/apps/library/models.py` | STD-6.3-01, 02, 03 | Passed (3 of 3) |
| **FR-6.4** | §3.2.6.4; M6-4.1; UC Fig. 141; AD Fig. 142; WF Fig. 143, 144 | §3.6.4; CD Fig. 138; SD Fig. 139; UI Fig. 136, 137; DB Fig. 140 | `frontend/src/features/opportunities/`<br>`frontend/src/features/opportunities/CallRequestsPage.tsx`<br>`backend/apps/opportunities/views.py`<br>`backend/apps/opportunities/models.py` | STD-6.4-01, 02, 03, 04, 05 | Passed (5 of 5) |
| **FR-6.5** | §3.2.6.5; M6-5.1; UC Fig. 145; AD Fig. 146; WF Fig. 147 | §3.6.5; CD Fig. 141; SD Fig. 142; DB Fig. 143 | `frontend/src/features/discover/DiscoverPage.tsx`<br>`backend/apps/records/discovery.py`<br>`backend/apps/records/models.py` | STD-6.5-01, 02, 03 | Passed (3 of 3) |
| **FR-7.1** | §3.2.7.1; M7-1.1; UC Fig. 148; AD Fig. 149; WF Fig. 150 | §3.7.1; CD Fig. 145; SD Fig. 146; UI Fig. 144; DB Fig. 147 | `frontend/src/features/audit/AuditLogPage.tsx`<br>`backend/apps/audit/workflow.py`<br>`backend/apps/audit/views.py`<br>`backend/apps/audit/models.py` | STD-7.1-01, 02, 03, 04, 05 | Passed (5 of 5) |
| **FR-7.2** | §3.2.7.2; M7-2.1; UC Fig. 151; AD Fig. 152; WF Fig. 153, 154, 155 | §3.7.2; SD Fig. 150; UI Fig. 148, 149 | `frontend/src/features/admin/`<br>`frontend/src/features/accounts`<br>`backend/apps/accounts/views.py`<br>`backend/apps/records/views_dashboard.py` | STD-7.2-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-7.3** | §3.2.7.3; M7-3.1; UC Fig. 156; AD Fig. 157, 158; WF Fig. 159 | §3.7.3; SD Fig. 152; UI Fig. 151 | `frontend/src/features/settings/SettingsPage.tsx`<br>`frontend/src/components/tour/`<br>`frontend/src/features/onboarding/`<br>`frontend/src/features/review/reviewerTours.ts`<br>`frontend/src/features/admin/staffTours.ts`<br>`frontend/src/features/records/paper-view/tour/tourSteps.ts`<br>`backend/apps/accounts/views.py`<br>`backend/apps/accounts/` | STD-7.3-01, 02, 03, 04, 05, 06, 07, 08 | Passed (8 of 8) |
| **FR-7.4** | §3.2.7.4; M7-4.1; UC Fig. 160; AD Fig. 161; WF Fig. 162, 163 | §3.7.4; SD Fig. 155; UI Fig. 153, 154 | `frontend/public/theme-v1.js`<br>`frontend/src/index.css`<br>`frontend/src/store/ui.store.ts`<br>`frontend/src/components/`<br>`frontend/src/features/` | STD-7.4-01, 02, 03 | Passed (3 of 3) |
| **FR-7.5** | §3.2.7.5; M7-5.1; UC Fig. 164; AD Fig. 165; WF Fig. 166 | §3.7.5; SD Fig. 157; UI Fig. 156 | `frontend/src/features/admin/ResearchPerformancePage.tsx`<br>`frontend/src/api/performance.ts`<br>`backend/apps/records/performance.py`<br>`backend/apps/records/views.py` | STD-7.5-01, 02 | Passed (2 of 2) |
| **NFR-P1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-P2** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-P3** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-P4** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-P5** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-P5-01, 02 | Passed (2 of 2) |
| **NFR-S1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-S2** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S2-01, 02, 03 | Passed (3 of 3) |
| **NFR-S3** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S3-01 | Passed (1 of 1) |
| **NFR-S4** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S4-01, 02, 03 | Passed (3 of 3) |
| **NFR-S5** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S5-01 | Passed (1 of 1) |
| **NFR-S6** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S6-01 | Passed (1 of 1) |
| **NFR-S7** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S7-01, 02 | Passed (2 of 2) |
| **NFR-S8** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-R1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-R2** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-R2-01, 02 | Passed (2 of 2) |
| **NFR-R3** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-R3-01, 02 | Passed (2 of 2) |
| **NFR-R4** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-U1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-U2** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-U3** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-U3-01, 02 | 1 of 2 passed; 1 not executed |
| **NFR-A1** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-A1-01, 02, 03, 04 | 3 of 4 passed; 1 not executed |
| **NFR-M1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-M2** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-M3** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |

STD 3.0 cases STD-RW-01, 02, 03 (Passed (3 of 3)) test the review-workspace rules that SRS v3 lists in Module 3 without an FR id, so they have no row above.

# 2. Gaps

Every requirement that the matrix cannot trace all the way, as the documents stand.

Table 2: Requirements without a full trace

| Requirement | Missing |
| :---: | --- |
| NFR-P1 | no STD 3.0 case (STD 3.0 §2.2: A load test with 100 simulated users for 15 minutes was run on 11 December 2026 (Performance Testing Report; IR-95). The targets are those of SRS v3, confirmed on 11 December 2026. NFR-P1 was met for a read-only mix of five requests: 22,012 requests, none failed, average 0.95 s. NFR-P2 was not met: the 95th percentile was 3.26 s against 2 s. The test did not cover the journeys that write or Ask IRIS, and no STD case covers these two requirements, so they are outside the case counts.) |
| NFR-P2 | no STD 3.0 case (STD 3.0 §2.2: A load test with 100 simulated users for 15 minutes was run on 11 December 2026 (Performance Testing Report; IR-95). The targets are those of SRS v3, confirmed on 11 December 2026. NFR-P1 was met for a read-only mix of five requests: 22,012 requests, none failed, average 0.95 s. NFR-P2 was not met: the 95th percentile was 3.26 s against 2 s. The test did not cover the journeys that write or Ask IRIS, and no STD case covers these two requirements, so they are outside the case counts.) |
| NFR-P3 | no STD 3.0 case (STD 3.0 §2.2: Needs paid answers (IR-903). Not tested.) |
| NFR-P4 | no STD 3.0 case (STD 3.0 §2.2: Needs paid calls to Unstructured and Voyage. Not tested.) |
| NFR-S1 | no STD 3.0 case (STD 3.0 §2.2: A property of the AWS volume. The server is switched off to save cost, and nothing here inspects it.) |
| NFR-S8 | no STD 3.0 case (STD 3.0 §2.2: SRS v3 validates it by review against ADR-053, not by test.) |
| NFR-R1 | no STD 3.0 case (STD 3.0 §2.2: The server runs by schedule and is off, so there is nothing to monitor.) |
| NFR-R4 | no STD 3.0 case (STD 3.0 §2.2: No backup is configured and no restore has been rehearsed (IR-167).) |
| NFR-U1 | no STD 3.0 case (STD 3.0 §2.2: Not measured. The MVP Validation Form (A.2) is a Likert form of the team's own, not the System Usability Scale, and it timed no submission.), measured since, in the final user evaluation of 11 December 2026 (SRS v3 Section 2.6), which is not an STD case |
| NFR-U2 | no STD 3.0 case (STD 3.0 §2.2: Not measured. The MVP Validation Form (A.2) is a Likert form of the team's own, not the System Usability Scale, and it timed no submission.), measured since, in the final user evaluation of 11 December 2026 (SRS v3 Section 2.6), which is not an STD case |
| NFR-M1 | no STD 3.0 case (STD 3.0 §2.2: SRS v3 validates them by code and architecture review.) |
| NFR-M2 | no STD 3.0 case (STD 3.0 §2.2: SRS v3 validates them by code and architecture review.) |
| NFR-M3 | no STD 3.0 case (STD 3.0 §2.2: SRS v3 validates them by code and architecture review.) |

