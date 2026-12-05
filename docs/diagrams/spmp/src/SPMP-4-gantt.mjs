// Source: Project Planning B5 (April 2026). Spans were read cell by cell from the fills in the PDF's drawing layer.
export default {
  kind: 'gantt', format: 'landscape', weeks: 28, step: 2,
  title: 'Figure 5.2-2  Planned schedule: 28 weeks, two-week sprints',
  phases: [
    { name: 'P1 – Planning & Design', tasks: 'Requirements, SRS, SDD, wireframes', span: [1, 8] },
    { name: 'P2 – Backend Refactoring', tasks: 'Query optimization, load balancing, schema design', span: [5, 12] },
    { name: 'P3 – RAG Pipeline Development', tasks: 'Indexing module, chatbot, AI summarizer', span: [7, 18] },
    { name: 'P4 – Security & Compliance', tasks: 'Encryption, security', span: [9, 20] },
    { name: 'P5 – Workflow Engine & Dashboard', tasks: 'Approval routing, role dashboards, KPI widgets', span: [11, 18] },
    { name: 'P6 – UI/UX Redesign', tasks: 'Mobile-responsive layouts, usability iterations', span: [11, 26] },
    { name: 'P7 – Testing & Validation', tasks: 'Network traffic tests, usability tests, unit and integration tests', span: [5, 28] },
    { name: 'P8 – Documentation & Submission', tasks: 'SRS, SDD, STD, Research Paper, defense', span: [1, 28] },
  ],
  caption: 'Redrawn from Project Planning B5 (April 2026). Weeks only: the original plan gives no calendar start date, so no week is matched to a date.',
};
