// Sources: Project Planning B4 and B6; SDLC Process §4.3, §8, §9; Test Plan §2.
export default {
  kind: 'tiers', format: 'portrait',
  title: 'Figure 4.2-1  Internal structure',
  tiers: [
    { label: 'Scrum roles', inset: 60, gap: 40, after: 24, boxes: [
      { id: 'po', label: 'Product Owner: H. J. J. Zozobrado', sub: 'defines and prioritizes the backlog; writes user stories; reviews and approves completed features each sprint', tone: 'core' },
      { id: 'sm', label: 'Scrum Master: L. J. R. Adolfo', sub: 'runs planning, standups, reviews and retrospectives; tracks sprint progress; coordinates RDCO and KTTO feedback', tone: 'core' },
    ] },
    { label: 'Engineering roles', after: 24, boxes: [
      { id: 'e1', label: 'A. S. B. Abac', sub: 'Security, QA, and DevOps Engineer', tone: 'plain' },
      { id: 'e2', label: 'L. J. R. Adolfo', sub: 'Frontend Engineer (also Scrum Master)', tone: 'plain' },
      { id: 'e3', label: 'J. T. I. Revalde', sub: 'AI and RAG Engineer', tone: 'plain' },
      { id: 'e4', label: 'H. J. J. Zozobrado', sub: 'Backend and Systems Engineer (also Product Owner)', tone: 'plain' },
    ] },
    { label: 'Supporting processes', after: 30, boxes: [
      { id: 's1', label: 'Configuration management', sub: 'Git and GitHub, branches and pull requests; no named owner', tone: 'muted' },
      { id: 's2', label: 'Quality assurance', sub: 'Abac (QA role); quality gates G1–G5', tone: 'muted' },
      { id: 's3', label: 'Verification and validation', sub: 'lead: Abac; support: all members', tone: 'muted' },
      { id: 's4', label: 'Documentation', sub: 'lead: Adolfo; support: all members', tone: 'muted' },
      { id: 's5', label: 'Deployment and monitoring', sub: 'lead: Abac; support: Zozobrado', tone: 'muted' },
    ] },
  ],
  caption: 'Drawn from Project Planning B4 and B6 (April 2026) and the SDLC Process (23 May 2026). The plan names no project manager and, apart from the Product Owner’s approval of features, no line of authority among the four members, so none is drawn.',
};
