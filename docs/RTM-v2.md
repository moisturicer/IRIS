## **CEBU INSTITUTE OF TECHNOLOGY**

**UNIVERSITY**

COLLEGE OF COMPUTER STUDIES

# **Requirements Traceability Matrix**

## *for*

## I.R.I.S. – Intelligent Research & IP System

*Requirements Traceability Matrix · I.R.I.S. · For SRS v2 · Document Version: 1.0*

# Change History

| Version | Date | Reason | Feedback |
| :---: | :---: | ----- | :---: |
| 1.0 | December 10, 2026 | First issue (IR-1402): every requirement traced to its SRS, SDD, implementation and test references for SRS v2, SDD v2 and STD 2.0 as merged on `main`, which describe the system at commit `93bf89f4` (1 December 2026). Generated from those documents, so every reference and count matches them. | Pending review |

# 1. Introduction

This matrix traces each of the 65 requirements in the [Requirements Inventory](REQ-INVENTORY-v2.md) forward to where [SRS v2](SRS-v2.md) specifies it, where [SDD v2](SDD-v2.md) designs it, the code that implements it and the [STD 2.0](STD-v2.md) cases that test it. Its columns follow the course template (Traceability Matrix).

**How each column is filled.**

- **SRS Reference.** The SRS v2 section, its use cases (M1-1.1 and so on), and the figure numbers of its use-case diagrams (UC), activity diagrams (AD) and wireframes (WF).
- **SDD Reference.** The SDD v2 section and the figure numbers of its class diagrams (CD), sequence diagrams (SD), user interfaces (UI) and database schemas (DB). Non-functional requirements are designed across the system (SDD v2 Section 2), so they have no feature section.
- **Implementation Module(s)/Component(s).** The files and folders named in the requirement's component tables in SDD v2, as they are at `93bf89f4`.
- **STD Reference.** The STD 2.0 case ids for the requirement.
- **Status.** The STD 2.0 results of those cases.

Table 1: Traceability Matrix, SRS v2

| Requirement ID | SRS Reference (Use Cases, Activity Diagrams, Wireframes) | SDD Reference (Class Diagrams, Sequence Diagrams, User Interfaces, Databases) | Implementation Module(s)/Component(s) | STD Reference (Test Case IDs) | Status |
| :---: | --- | --- | --- | --- | :---: |
| **FR-1.1** | §3.2.1.1; M1-1.1, M1-1.2; UC Fig. 1; AD Fig. 2, 3; WF Fig. 4 | §3.1.1; CD Fig. 4; SD Fig. 5; UI Fig. 3; DB Fig. 6 | `frontend/src/features/auth/SignupPage.tsx`<br>`frontend/src/features/auth/`<br>`frontend/src/api/`<br>`backend/apps/accounts/views.py`<br>`backend/apps/accounts/serializers.py`<br>`backend/apps/accounts/models.py`<br>`backend/apps/accounts/recovery/`<br>`backend/apps/accounts/tasks.py` | STD-1.1-01, 02, 03, 04, 05 | 4 of 5 passed; 1 not executed |
| **FR-1.2** | §3.2.1.2; M1-2.1, M1-2.2, M1-2.3, M1-2.4; UC Fig. 5; AD Fig. 6, 7; WF Fig. 8, 9 | §3.1.2; CD Fig. 9; SD Fig. 10, 11; UI Fig. 7, 8 | `frontend/src/features/auth/LoginPage.tsx`<br>`frontend/src/api/client.ts`<br>`frontend/src/lib/`<br>`backend/apps/accounts/views.py`<br>`backend/apps/accounts/refresh_cookie.py`<br>`backend/apps/accounts/sessions.py`<br>`backend/apps/accounts/models.py` | STD-1.2-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-1.3** | §3.2.1.3; M1-3.1; UC Fig. 10; AD Fig. 11; WF Fig. 13 | §3.1.3; CD Fig. 13; SD Fig. 14, 15; UI Fig. 12; DB Fig. 16 | `frontend/src/features/auth/LoginPage.tsx`<br>`backend/core/throttling.py`<br>`backend/apps/accounts/lockout.py` | STD-1.3-01, 02, 03 | Passed (3 of 3) |
| **FR-1.4** | §3.2.1.4; M1-4.1; UC Fig. 14; AD Fig. 15; WF Fig. 16 | §3.1.4; SD Fig. 18; UI Fig. 17 | `frontend/src/features/auth/`<br>`backend/apps/accounts/recovery/service.py`<br>`backend/apps/accounts/recovery/tasks.py`<br>`backend/apps/accounts/models.py` | STD-1.4-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-1.5** | §3.2.1.5; M1-5.1; UC Fig. 17; AD Fig. 18; WF Fig. 19 | §3.1.5; CD Fig. 20; SD Fig. 21; UI Fig. 19; DB Fig. 22 | `frontend/src/features/accounts/RoleRequestsPage.tsx`<br>`frontend/src/features/accounts/UserListPage.tsx`<br>`backend/core/permissions.py`<br>`backend/apps/accounts/views.py`<br>`backend/apps/accounts/models.py` | STD-1.5-01, 02, 03 | Passed (3 of 3) |
| **FR-1.6** | §3.2.1.6; M1-6.1; UC Fig. 20; AD Fig. 21; WF Fig. 22 | §3.1.6; SD Fig. 24; UI Fig. 23 | `frontend/src/features/accounts/UserListPage.tsx`<br>`frontend/src/features/admin/SessionsPage.tsx`<br>`backend/apps/accounts/views.py` | STD-1.6-01, 02 | Passed (2 of 2) |
| **FR-1.7** | §3.2.1.7; M1-7.1; UC Fig. 23; AD Fig. 24; WF Fig. 25 | §3.1.7; CD Fig. 26; SD Fig. 27; UI Fig. 25 | `frontend/src/features/settings/`<br>`frontend/src/features/admin/`<br>`backend/apps/accounts/personal_data/export.py`<br>`backend/apps/accounts/deletion/`<br>`backend/apps/audit/tasks.py` | STD-1.7-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-2.1** | §3.2.2.1; M2-1.1; UC Fig. 26; AD Fig. 27; WF Fig. 28, 29 | §3.2.1; CD Fig. 30; SD Fig. 31; UI Fig. 28, 29; DB Fig. 32 | `frontend/src/features/publish/PublishDialog.tsx`<br>`frontend/src/api/`<br>`backend/apps/records/views.py`<br>`backend/apps/records/versions.py`<br>`backend/apps/records/duplicates.py`<br>`backend/apps/records/models.py` | STD-2.1-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-2.2** | §3.2.2.2; M2-2.1; UC Fig. 30; AD Fig. 31; WF Fig. 32, 33, 34 | §3.2.2; CD Fig. 36; SD Fig. 37; UI Fig. 33, 34, 35; DB Fig. 38 | `frontend/src/features/setup/SetupPage.tsx`<br>`frontend/src/features/guidelines/GuidelinesPage.tsx`<br>`backend/apps/documents/setup.py`<br>`backend/apps/documents/setup_views.py`<br>`backend/apps/documents/models.py` | STD-2.2-01, 02, 03 | Passed (3 of 3) |
| **FR-2.3** | §3.2.2.3; M2-3.1; UC Fig. 35; AD Fig. 36; WF Fig. 37 | §3.2.3; CD Fig. 39; SD Fig. 40 | `frontend/src/features/publish/`<br>`backend/apps/documents/validators.py`<br>`backend/apps/documents/scanning.py`<br>`backend/apps/documents/models.py` | STD-2.3-01, 02, 03 | Passed (3 of 3) |
| **FR-2.4** | §3.2.2.4; M2-4.1; UC Fig. 38; AD Fig. 39; WF Fig. 40 | §3.2.4; CD Fig. 42; SD Fig. 43; UI Fig. 41 | `frontend/src/features/records/paper-view/`<br>`backend/apps/records/versions.py`<br>`backend/apps/records/review_text/`<br>`backend/apps/reviews/version_comparison.py`<br>`backend/apps/records/models.py` | STD-2.4-01, 02, 03 | Passed (3 of 3) |
| **FR-2.5** | §3.2.2.5; M2-5.1; UC Fig. 41; AD Fig. 42; WF Fig. 43, 44 | §3.2.5; CD Fig. 46; SD Fig. 47; UI Fig. 44, 45; DB Fig. 48 | `frontend/src/features/records/paper-view/`<br>`frontend/src/features/library/DownloadRequestsView.tsx`<br>`frontend/src/features/admin/DownloadRequestsPage.tsx`<br>`backend/apps/records/views.py`<br>`backend/apps/records/download_service.py`<br>`backend/apps/records/watermark.py`<br>`backend/apps/records/models.py` | STD-2.5-01, 02, 03, 04 | 3 of 4 passed; 1 not executed |
| **FR-2.6** | §3.2.2.6; M2-6.1; UC Fig. 45; AD Fig. 46; WF Fig. 47 | §3.2.6; CD Fig. 50; SD Fig. 51; UI Fig. 49 | `frontend/src/features/admin/DeleteRequestsPage.tsx`<br>`backend/apps/records/views.py`<br>`backend/apps/records/models.py` | STD-2.6-01, 02, 03 | Passed (3 of 3) |
| **FR-2.7** | §3.2.2.7; M2-7.1; UC Fig. 48; AD Fig. 49; WF Fig. 51 | §3.2.7; SD Fig. 53, 54, 55; UI Fig. 52 | `frontend/src/features/records/ImportRecordsPage.tsx`<br>`backend/apps/records/views.py`<br>`backend/apps/records/services.py` | STD-2.7-01, 02, 03, 04 | 3 of 4 passed; 1 not executed |
| **FR-2.8** | §3.2.2.8; M2-8.1; UC Fig. 52; AD Fig. 53; WF Fig. 55, 56 | §3.2.8; CD Fig. 58; SD Fig. 59, 60; UI Fig. 56, 57 | `frontend/src/features/discover/DiscoverPage.tsx`<br>`frontend/src/features/records/paper-view/`<br>`backend/apps/records/views.py`<br>`backend/apps/records/filters.py`<br>`backend/apps/records/` | STD-2.8-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-3.1** | §3.2.3.1; M3-1.1; UC Fig. 58; AD Fig. 59; WF Fig. 60, 61, 62 | §3.3.1; CD Fig. 65; SD Fig. 66; UI Fig. 62, 63, 64; DB Fig. 67 | `frontend/src/features/review/MyReviewsPage.tsx`<br>`frontend/src/features/records/paper-view/`<br>`frontend/src/features/records/paper-view/useViewLocation.ts`<br>`frontend/src/features/records/paper-view/threads/FinishReviewDialog.tsx`<br>`backend/apps/reviews/routing.py`<br>`backend/apps/reviews/decisions.py`<br>`backend/apps/reviews/finish_review.py`<br>`backend/apps/reviews/models.py` | STD-3.1-01, 02, 03, 04, 05 | 4 of 5 passed; 1 not executed |
| **FR-3.2** | §3.2.3.2; M3-2.1, M3-2.2; UC Fig. 63; AD Fig. 64; WF Fig. 65, 66, 67 | §3.3.2; SD Fig. 71; UI Fig. 68, 69, 70 | `frontend/src/features/records/paper-view/`<br>`backend/apps/reviews/routing.py`<br>`backend/apps/reviews/decisions.py`<br>`backend/apps/records/` | STD-3.2-01, 02, 03, 04, 05, 06, 07, 08, 09, 10 | 8 of 10 passed; 2 not executed |
| **FR-3.3** | §3.2.3.3; M3-3.1; UC Fig. 68; AD Fig. 69; WF Fig. 70 | §3.3.3; SD Fig. 73; UI Fig. 72 | `frontend/src/features/review/OfficeConsolePage.tsx`<br>`frontend/src/features/`<br>`backend/apps/reviews/seats.py`<br>`backend/apps/reviews/`<br>`backend/apps/reviews/models.py` | STD-3.3-01, 02, 03, 04, 05, 06, 07, 08 | 7 of 8 passed; 1 not executed |
| **FR-3.4** | §3.2.3.4; M3-4.1; UC Fig. 71; AD Fig. 72; WF Fig. 74, 75, 76 | §3.3.4; SD Fig. 76, 77; UI Fig. 74, 75 | `frontend/src/features/records/paper-view/`<br>`backend/apps/reviews/finish_review.py`<br>`backend/apps/reviews/revisions.py`<br>`backend/apps/documents/requests.py`<br>`backend/apps/reviews/new_version.py`<br>`backend/apps/records/lifecycle.py`<br>`backend/apps/reviews/clearance_state.py` | STD-3.4-01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23 | 18 of 23 passed; 5 not executed |
| **FR-3.5** | §3.2.3.5; M3-5.1; UC Fig. 77; AD Fig. 78; WF Fig. 79, 80, 81 | §3.3.5; CD Fig. 81; SD Fig. 82; UI Fig. 78, 79, 80; DB Fig. 83 | `frontend/src/features/document-requests/`<br>`frontend/src/features/records/paper-view/`<br>`backend/apps/documents/requests.py`<br>`backend/apps/records/views.py`<br>`backend/apps/documents/models.py`<br>`backend/apps/documents/` | STD-3.5-01, 02, 03, 05, 06, 07, 08, 09 | 7 of 8 passed; 1 not executed |
| **FR-3.6** | §3.2.3.6; M3-6.1; UC Fig. 82; AD Fig. 83; WF Fig. 84 | §3.3.6; CD Fig. 84; SD Fig. 85; DB Fig. 86 | `frontend/src/features/records/paper-view/`<br>`frontend/src/features/admin/ReportedCommentsPage.tsx`<br>`backend/apps/reviews/`<br>`backend/apps/records/views.py`<br>`backend/apps/reviews/models.py` | STD-3.6-01, 02, 03, 04, 05, 06 | 5 of 6 passed; 1 not executed |
| **FR-3.7** | §3.2.3.7; M3-7.1; UC Fig. 85; AD Fig. 86; WF Fig. 87 | §3.3.7; CD Fig. 88; SD Fig. 89; UI Fig. 87; DB Fig. 90 | `frontend/src/features/review/ExtendDueDateDialog.tsx`<br>`frontend/src/features/review/ReviewAnalyticsPage.tsx`<br>`backend/apps/reviews/deadlines.py`<br>`backend/apps/reviews/reminders.py`<br>`backend/apps/reviews/tasks.py`<br>`backend/apps/reviews/analytics.py` | STD-3.7-01, 02, 03, 04, 05, 06 | 5 of 6 passed; 1 not executed |
| **FR-3.8** | §3.2.3.8; M3-8.1; UC Fig. 88; AD Fig. 89; WF Fig. 90, 91 | §3.3.8; CD Fig. 92; SD Fig. 93; UI Fig. 91; DB Fig. 94 | `frontend/src/features/records/paper-view/`<br>`backend/apps/records/views.py`<br>`backend/apps/records/` | STD-3.8-01, 02, 03 | 2 of 3 passed; 1 not executed |
| **FR-4.1** | §3.2.4.1; M4-1.1; UC Fig. 92; AD Fig. 93; WF Fig. 94 | §3.4.1; CD Fig. 96; SD Fig. 97; UI Fig. 95; DB Fig. 98 | `frontend/src/features/notifications/NotificationsPage.tsx`<br>`frontend/src/store/notifications.store.ts`<br>`backend/apps/notifications/services.py`<br>`backend/apps/notifications/settling.py`<br>`backend/apps/notifications/models.py` | STD-4.1-01, 02, 03 | Passed (3 of 3) |
| **FR-4.2** | §3.2.4.2; M4-2.1; UC Fig. 95; AD Fig. 96 | §3.4.2; SD Fig. 99, 100 | `frontend/src/lib/live.ts`<br>`frontend/src/hooks/`<br>`backend/apps/live/` | STD-4.2-01, 02, 03, 04, 05 | 4 of 5 passed; 1 not executed |
| **FR-5.1** | §3.2.5.1; M5-1.1; UC Fig. 97; AD Fig. 98 | §3.5.1; CD Fig. 101; SD Fig. 102; DB Fig. 103 | `frontend/src/features/`<br>`backend/apps/documents/tasks.py`<br>`backend/apps/ai/extraction/unstructured_client.py`<br>`backend/apps/ai/extraction/shaping_unstructured.py`<br>`backend/apps/documents/models.py` | STD-5.1-01, 02, 03, 04 | 3 of 4 passed; 1 not executed |
| **FR-5.2** | §3.2.5.2; M5-2.1; UC Fig. 99; AD Fig. 100 | §3.5.2; CD Fig. 104; SD Fig. 105; DB Fig. 106 | `backend/apps/ai/tasks.py`<br>`backend/apps/ai/chunking/`<br>`backend/apps/ai/models/` | STD-5.2-01, 02, 03 | Passed (3 of 3) |
| **FR-5.3** | §3.2.5.3; M5-3.1; UC Fig. 101; AD Fig. 102; WF Fig. 103 | §3.5.3; SD Fig. 107 | `frontend/src/features/records/paper-view/EmbargoCard.tsx`<br>`backend/apps/ai/policy/disclosure.py`<br>`backend/apps/records/`<br>`backend/apps/ai/grants/` | STD-5.3-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-5.4** | §3.2.5.4; M5-4.1; UC Fig. 104; AD Fig. 105; WF Fig. 106 | §3.5.4; CD Fig. 109; SD Fig. 110, 111; UI Fig. 108; DB Fig. 112 | `frontend/src/features/ai/`<br>`frontend/src/api/runtimeReader.ts`<br>`backend/apps/ai/views/grants.py`<br>`ai/api`<br>`ai/runs`<br>`ai/agent`<br>`ai/research`<br>`ai/runs/migrations/` | STD-5.4-01, 02, 03, 04, 05, 06 | 5 of 6 passed; 1 not executed |
| **FR-5.5** | §3.2.5.5; M5-5.1; UC Fig. 107; AD Fig. 108; WF Fig. 109 | §3.5.5; SD Fig. 113 | `frontend/src/features/records/paper-view/`<br>`backend/apps/ai/grants/` | STD-5.5-01, 02, 03 | 2 of 3 passed; 1 not executed |
| **FR-5.6** | §3.2.5.6; M5-6.1; UC Fig. 110; AD Fig. 111; WF Fig. 112 | §3.5.6; CD Fig. 114; SD Fig. 115; DB Fig. 116 | `frontend/src/features/records/paper-view/PaperAiOverview.tsx`<br>`backend/apps/ai/overview/service.py`<br>`backend/apps/ai/tasks.py`<br>`backend/apps/ai/models/` | STD-5.6-01, 02, 03 | 2 of 3 passed; 1 not executed |
| **FR-5.7** | §3.2.5.7; M5-7.1; UC Fig. 113; AD Fig. 114; WF Fig. 115 | §3.5.7; SD Fig. 117 | `frontend/src/features/`<br>`backend/apps/ai/views/chatbot.py`<br>`ai/status/` | STD-5.7-01, 02 | Passed (2 of 2) |
| **FR-5.8** | §3.2.5.8; M5-8.1; UC Fig. 116; AD Fig. 117 | §3.5.8; SD Fig. 118 | `backend/apps/ai/views/embedding.py`<br>`backend/apps/ai/models/` | STD-5.8-01, 02, 04 | 1 of 3 passed; 2 not executed |
| **FR-6.1** | §3.2.6.1; M6-1.1; UC Fig. 118; AD Fig. 119; WF Fig. 120, 121, 122 | §3.6.1; CD Fig. 122; SD Fig. 123; UI Fig. 119, 120, 121; DB Fig. 124 | `frontend/src/features/library/`<br>`backend/apps/library/views.py`<br>`backend/apps/library/models.py` | STD-6.1-01, 02 | Passed (2 of 2) |
| **FR-6.2** | §3.2.6.2; M6-2.1; UC Fig. 123; AD Fig. 124; WF Fig. 125 | §3.6.2 | `frontend/src/features/library/MyLibraryPage.tsx`<br>`backend/apps/library/folders.py`<br>`backend/apps/library/models.py` | STD-6.2-01, 02 | Passed (2 of 2) |
| **FR-6.3** | §3.2.6.3; M6-3.1; UC Fig. 126; AD Fig. 127 | §3.6.3 | `frontend/src/features/records/paper-view/`<br>`backend/apps/library/`<br>`backend/apps/library/models.py` | STD-6.3-01, 02, 03 | Passed (3 of 3) |
| **FR-6.4** | §3.2.6.4; M6-4.1; UC Fig. 128; AD Fig. 129; WF Fig. 130, 131 | §3.6.4; CD Fig. 127; SD Fig. 128; UI Fig. 125, 126; DB Fig. 129 | `frontend/src/features/opportunities/`<br>`frontend/src/features/opportunities/CallRequestsPage.tsx`<br>`backend/apps/opportunities/views.py`<br>`backend/apps/opportunities/models.py` | STD-6.4-01, 02, 03, 04 | 3 of 4 passed; 1 not executed |
| **FR-6.5** | §3.2.6.5; M6-5.1; UC Fig. 132; AD Fig. 133; WF Fig. 134 | §3.6.5; CD Fig. 130; SD Fig. 131; DB Fig. 132 | `frontend/src/features/discover/DiscoverPage.tsx`<br>`backend/apps/records/discovery.py`<br>`backend/apps/records/models.py` | STD-6.5-01, 02, 03 | Passed (3 of 3) |
| **FR-7.1** | §3.2.7.1; M7-1.1; UC Fig. 135; AD Fig. 136; WF Fig. 137 | §3.7.1; CD Fig. 134; SD Fig. 135; UI Fig. 133; DB Fig. 136 | `frontend/src/features/audit/AuditLogPage.tsx`<br>`backend/apps/audit/workflow.py`<br>`backend/apps/audit/views.py`<br>`backend/apps/audit/models.py` | STD-7.1-01, 02, 03, 04, 05 | Passed (5 of 5) |
| **FR-7.2** | §3.2.7.2; M7-2.1; UC Fig. 138; AD Fig. 139; WF Fig. 140, 141, 142 | §3.7.2; SD Fig. 139; UI Fig. 137, 138 | `frontend/src/features/admin/`<br>`frontend/src/features/accounts`<br>`backend/apps/accounts/views.py`<br>`backend/apps/records/views_dashboard.py` | STD-7.2-01, 02, 03, 04 | Passed (4 of 4) |
| **FR-7.3** | §3.2.7.3; M7-3.1; UC Fig. 143; AD Fig. 144; WF Fig. 145 | §3.7.3; SD Fig. 141; UI Fig. 140 | `frontend/src/features/settings/SettingsPage.tsx`<br>`frontend/src/components/tour/`<br>`frontend/src/features/onboarding/`<br>`backend/apps/accounts/views.py`<br>`backend/apps/accounts/` | STD-7.3-01, 02, 03, 04 | Passed (4 of 4) |
| **NFR-P1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-P2** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-P3** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-P4** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-P5** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-P5-01, 02 | 1 of 2 passed; 1 not executed |
| **NFR-S1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-S2** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S2-01, 02, 03 | 2 of 3 passed; 1 not executed |
| **NFR-S3** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S3-01 | Passed (1 of 1) |
| **NFR-S4** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S4-01, 02, 03 | Passed (3 of 3) |
| **NFR-S5** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S5-01 | Passed (1 of 1) |
| **NFR-S6** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S6-01 | Passed (1 of 1) |
| **NFR-S7** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-S7-01, 02 | Passed (2 of 2) |
| **NFR-S8** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-R1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-R2** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-R2-01, 02 | 1 of 2 passed; 1 not executed |
| **NFR-R3** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-R3-01, 02 | Passed (2 of 2) |
| **NFR-R4** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-U1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-U2** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-U3** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-U3-01, 02 | 1 of 2 passed; 1 not executed |
| **NFR-A1** | §3.3 | SDD Section 2 (system-wide) | — | STD-NFR-A1-01, 02, 03, 04 | 3 of 4 passed; 1 not executed |
| **NFR-M1** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-M2** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |
| **NFR-M3** | §3.3 | SDD Section 2 (system-wide) | — | — | No test case |

STD 2.0 cases STD-RW-01, 02, 03 (Passed (3 of 3)) test the review-workspace rules that SRS v2 lists in Module 3 without an FR id, so they have no row above.

# 2. Gaps

Every requirement that the matrix cannot trace all the way, as the documents stand.

Table 2: Requirements without a full trace

| Requirement | Missing |
| :---: | --- |
| NFR-P1 | no STD 2.0 case (STD 2.0 §2.2: No load test has been run, and no target is agreed for a test stack (IR-95).) |
| NFR-P2 | no STD 2.0 case (STD 2.0 §2.2: No load test has been run, and no target is agreed for a test stack (IR-95).) |
| NFR-P3 | no STD 2.0 case (STD 2.0 §2.2: Needs paid answers (IR-903).) |
| NFR-P4 | no STD 2.0 case (STD 2.0 §2.2: Needs paid calls to Unstructured and Voyage.) |
| NFR-S1 | no STD 2.0 case (STD 2.0 §2.2: A property of the AWS volume. The server is switched off to save cost, and nothing here inspects it.) |
| NFR-S8 | no STD 2.0 case (STD 2.0 §2.2: SRS v2 validates it by review against ADR-053, not by test.) |
| NFR-R1 | no STD 2.0 case (STD 2.0 §2.2: The server runs by schedule and is off, so there is nothing to monitor.) |
| NFR-R4 | no STD 2.0 case (STD 2.0 §2.2: No backup is configured and no restore has been rehearsed (IR-167).) |
| NFR-U1 | no STD 2.0 case (STD 2.0 §2.2: Not measured. No System Usability Scale was given and no submission was timed. The MVP Validation Form, reported in version 3.0, is a Likert form of the team's own and measures neither.) |
| NFR-U2 | no STD 2.0 case (STD 2.0 §2.2: Not measured. No System Usability Scale was given and no submission was timed. The MVP Validation Form, reported in version 3.0, is a Likert form of the team's own and measures neither.) |
| NFR-M1 | no STD 2.0 case (STD 2.0 §2.2: SRS v2 validates them by code and architecture review.) |
| NFR-M2 | no STD 2.0 case (STD 2.0 §2.2: SRS v2 validates them by code and architecture review.) |
| NFR-M3 | no STD 2.0 case (STD 2.0 §2.2: SRS v2 validates them by code and architecture review.) |

