// Source: Jira epics and owners, read 5 Dec 2026. The grouping into areas is this document's.
export default {
  kind: 'wbs', format: 'landscape',
  title: 'Figure 5.2-1  Work breakdown, as carried out (Jira epics)',
  root: 'IRIS – Intelligent Research & IP System',
  phases: [
    { label: 'Platform and security', items: [['IR-52', 'S2 Epic A: Platform Stability and Security (Adolfo)'], ['IR-687', 'QA & Security (Abac)']] },
    { label: 'Workflow and backend', items: [['IR-53', 'S2 Epic B: Workflow and Thesis Contribution (Adolfo)'], ['IR-671', 'Backend (Zozobrado)']] },
    { label: 'AI', items: [['IR-146', 'S2 Epic F: RAG / AI Pipeline (Revalde)']] },
    { label: 'Frontend', items: [['IR-518', 'Frontend (Adolfo)'], ['IR-920', 'Frontend UI/UX Redesign (Adolfo)']] },
    { label: 'Delivery', items: [['IR-54', 'S2 Epic C: Engineering Practice and Delivery (Adolfo)'], ['IR-629', 'Core application completion (Adolfo)'], ['IR-805', 'Deployment (Zozobrado)']] },
    { label: 'Validation and documents', items: [['IR-55', 'S2 Epic D: MVP Validation and Research Evaluation (Zozobrado)'], ['IR-1066', 'SWE2 Documentation Deliverables (Revalde)']] },
    { label: 'Commercialization', items: [['IR-808', 'Commercialization and Sustainability (Zozobrado)']] },
  ],
  caption: 'Jira epics and their owners on 5 December 2026; the grouping into seven areas is this document’s. Left out: IR-807, a placeholder named “Unassigned”, and IR-1345, one feature filed as an epic.',
};
