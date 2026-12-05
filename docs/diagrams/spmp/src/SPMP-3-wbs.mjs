// Source: Software Engineering Plan 1.0 (23 May 2026) §4. The statuses in that table are left out on purpose.
export default {
  kind: 'wbs', format: 'landscape',
  title: 'Figure 5.2-1  Work breakdown structure',
  root: 'IRIS – Intelligent Research & IP System',
  phases: [
    { label: 'Phase 0', sub: 'Foundation', items: [['0.1', 'Repository structure, README, environment templates'], ['0.2', 'Engineering documents'], ['0.3', 'Local run: database, backend, frontend'], ['0.4', 'Traceability matrix seeded']] },
    { label: 'Phase 1', sub: 'Authentication and shell (priority P0)', items: [['1.1', 'Login, lockout, session screens'], ['1.2', 'Register, email verification'], ['1.3', 'JWT API and lockout'], ['1.4', 'App shell, role-based routes'], ['1.5', 'Seed roles, colleges, courses'], ['1.6', 'Role request administration']] },
    { label: 'Phase 2', sub: 'Records and disclosure (priority P0)', items: [['2.1', 'IP disclosure form (mobile)'], ['2.2', 'My records, published records, detail'], ['2.3', 'Document upload per record'], ['2.4', 'Data privacy consent gateway']] },
    { label: 'Phase 3', sub: 'Workflow (priority P1, gated by the workflow specification)', items: [['3.1', 'Pipeline state machine (backend)'], ['3.2', 'Generic reviewer queues'], ['3.3', 'KTTO and RDCO specialized screens'], ['3.4', 'Notifications on transition']] },
    { label: 'Phase 4', sub: 'AI (priority P2)', items: [['4.1', 'PDF indexing pipeline'], ['4.2', 'Chatbot screens'], ['4.3', 'Summarizer']] },
    { label: 'Phase 5', sub: 'Administration and KPI (priority P3, gated by the KPI specification)', items: [['5.1', 'User administration, audit screens'], ['5.2', 'RDCO KPI and Kanban dashboard']] },
    { label: 'Phase 6', sub: 'Release and operations', items: [['6.1', 'Production configuration (HTTPS, secrets)'], ['6.2', 'Load test at 100 users'], ['6.3', 'Acceptance-test package and sign-off'], ['6.4', 'Runbook and backup restore drill']] },
  ],
  caption: 'Redrawn from the Software Engineering Plan, version 1.0 (23 May 2026), section 4: 7 phases, 27 work packages. P0 to P3 are that plan’s priorities. Its status column, a snapshot of 23 May, is left out.',
};
