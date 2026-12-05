// Sources: Jira epics and their owners, read 5 Dec 2026 (R8); ADR deciders; SDLC §11; Ashlee Sean Abac's account, 1 Dec 2026.
export default {
  kind: 'tiers', format: 'portrait',
  title: 'Figure 4.2-1  Internal structure, as carried out',
  tiers: [
    { label: 'Members and the epics they own in Jira', after: 24, boxes: [
      { id: 'z', label: 'H. J. J. Zozobrado', sub: 'Backend; Deployment (lead); MVP Validation; Commercialization. Project owner in ADR-074', tone: 'core' },
      { id: 'r', label: 'J. T. I. Revalde', sub: 'RAG / AI Pipeline; SWE2 Documentation. AI runtime owner (ADR-049); most issues reported', tone: 'core' },
      { id: 'l', label: 'L. J. R. Adolfo', sub: 'Frontend; Frontend UI/UX Redesign. Set up the first epics and the Jira and Git convention', tone: 'core' },
      { id: 'a', label: 'A. S. B. Abac', sub: 'QA & Security; network security and load balancing; supported deployment', tone: 'core' },
    ] },
    { label: 'Supporting processes', after: 30, boxes: [
      { id: 's1', label: 'Configuration management', sub: 'everyone, through branches and pull requests', tone: 'muted' },
      { id: 's2', label: 'Review and approval', sub: 'a member other than the author approves', tone: 'muted' },
      { id: 's3', label: 'Verification', sub: 'CI on every change; Abac for QA and security', tone: 'muted' },
      { id: 's4', label: 'Documentation', sub: 'thesis documents: Revalde’s epic; ADRs: each decider', tone: 'muted' },
      { id: 's5', label: 'Deployment', sub: 'lead: Zozobrado; support: Abac', tone: 'muted' },
    ] },
  ],
  caption: 'From Jira epic owners and ADR deciders, as of 5 December 2026. Work was pulled from one board, so anyone could take any item (SDLC §11). No sprints were run after 1 September 2026, so no one held the Scrum Master role formally. Abac’s support of deployment is her account of 1 December 2026.',
};
