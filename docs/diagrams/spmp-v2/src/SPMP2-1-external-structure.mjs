// Sources: ADR-063, ADR-068, ADR-010 amendment, ADR-015, ADR-049, ADR-067; validation form (R10); presentation 1 Dec 2026 (R11).
export default {
  kind: 'tiers', format: 'portrait',
  title: 'Figure 4.1-1  External structure, as carried out',
  tiers: [
    { inset: 200, after: 28, boxes: [{ id: 'citu', label: 'Cebu Institute of Technology – University (CIT-U)', sub: 'parent organization', tone: 'plain' }] },
    { after: 40, boxes: [
      { id: 'ccs', label: 'College of Computer Studies', sub: 'academic home (team code 2526-sem2-cs342-07)', tone: 'plain' },
      { id: 'rdco', label: 'RDCO', sub: 'the SE2 professor acts as RDCO; oral feedback at the presentation, 1 Dec 2026', tone: 'ext' },
      { id: 'off', label: 'KTTO, ITSO, IERC, TBI', sub: 'review offices; TBI a specialist office for commercialization (ADR-068)', tone: 'ext' },
      { id: 'users', label: 'Validation respondents', sub: '31: students, advisers and office staff, 23 Nov – 4 Dec 2026', tone: 'ext' },
    ] },
    { gap: 26, after: 30, boxes: [
      { id: 'adv', label: 'Mr. Chris Jordan G. Aliac', sub: 'Adviser and Thesis Instructor', tone: 'plain', span: 1 },
      { id: 'team', label: 'IRIS project team (Group 7)', sub: 'four members; see Figure 4.2-1', tone: 'core', span: 2.4 },
      { id: 'svc', label: 'Paid services', sub: 'AWS EC2 (server), OpenRouter (language models), Voyage (embedding), Unstructured (extraction)', tone: 'muted', dash: true, span: 1.2 },
    ] },
  ],
  links: [
    { from: 'citu', to: 'ccs' }, { from: 'citu', to: 'rdco' }, { from: 'citu', to: 'off' }, { from: 'citu', to: 'users' },
    { from: 'ccs', to: 'adv', leave: 0.35, drop: 26 },
    { from: 'ccs', to: 'team', leave: 0.75, at: 0.05, drop: 26 },
    { from: 'rdco', to: 'team', straight: true, dash: true, arrow: true },
    { from: 'off', to: 'team', straight: true, dash: true, arrow: true },
    { from: 'users', to: 'team', at: 0.95, drop: 26, dash: true, arrow: true },
    { from: 'team', to: 'svc', side: true },
  ],
  legend: [{ line: 'solid', text: 'belongs to, supervises or uses' }, { line: 'dash', arrow: true, text: 'feedback' }, { tone: 'ext', text: 'stakeholder' }, { tone: 'muted', text: 'service bought; not a subcontractor' }],
  caption: 'As of 5 December 2026. CIT-U IT Administration, a stakeholder in version 1.0, hosts nothing: the server is rented. The adviser’s title is from the approval sheet of November 2026.',
};
