// Sources: SRS 1.0 (saved 24 May 2026) §1.1, §2.2, §2.5; Software Engineering Plan §2.4, §6, §13; Project Planning B1, B6.
export default {
  kind: 'tiers', format: 'portrait',
  title: 'Figure 4.1-1  External structure',
  tiers: [
    { inset: 200, after: 28, boxes: [{ id: 'citu', label: 'Cebu Institute of Technology – University (CIT-U)', sub: 'parent organization; internal university project', tone: 'plain' }] },
    { after: 40, boxes: [
      { id: 'ccs', label: 'College of Computer Studies', sub: 'academic home of the project (team code 2526-sem2-cs342-07)', tone: 'plain' },
      { id: 'rdco', label: 'RDCO', sub: 'requirements, workflow and KPI decisions; acceptance testing and sign-off', tone: 'ext' },
      { id: 'off', label: 'KTTO, ITSO, IERC', sub: 'review offices: workflow requirements; KTTO also receives the acceptance-test package', tone: 'ext' },
      { id: 'it', label: 'CIT-U IT Administration', sub: 'servers, email, hosting policy, cloud API budget ceiling, security acceptance', tone: 'ext' },
      { id: 'users', label: 'Students and Faculty Advisers', sub: 'users; a student representative is consulted in acceptance testing', tone: 'ext' },
    ] },
    { gap: 26, after: 30, boxes: [
      { id: 'adv', label: 'Mr. Chris Jordan G. Aliac', sub: 'Adviser and Thesis Instructor', tone: 'plain', span: 1 },
      { id: 'team', label: 'IRIS project team (Group 7)', sub: 'four members; see Figure 4.2-1', tone: 'core', span: 2.2 },
      { id: 'api', label: 'External service providers', sub: 'language model, embedding and reranking APIs', tone: 'muted', dash: true, span: 1 },
    ] },
  ],
  links: [
    { from: 'citu', to: 'ccs' }, { from: 'citu', to: 'rdco' }, { from: 'citu', to: 'off' }, { from: 'citu', to: 'it' }, { from: 'citu', to: 'users' },
    { from: 'ccs', to: 'adv', leave: 0.35, drop: 26 },
    { from: 'ccs', to: 'team', leave: 0.75, at: 0.03, drop: 26 },
    { from: 'rdco', to: 'team', straight: true, dash: true, arrow: true },
    { from: 'off', to: 'team', straight: true, dash: true, arrow: true },
    { from: 'it', to: 'team', straight: true, dash: true, arrow: true },
    { from: 'users', to: 'team', at: 0.97, drop: 26, dash: true, arrow: true },
    { from: 'team', to: 'api', side: true },
  ],
  legend: [{ line: 'solid', text: 'belongs to, supervises or uses' }, { line: 'dash', arrow: true, text: 'stakeholder input' }, { tone: 'ext', text: 'stakeholder' }, { tone: 'muted', text: 'service used; not a subcontractor' }],
  caption: 'Chart drawn in November 2026 from SRS 1.0 (May 2026), the Software Engineering Plan (23 May 2026) and the Project Planning document (April 2026); none of them contains an organization chart. The April plan and SRS 1.0 §3.2.5.1 also name TBI (Annex B). The adviser’s title is from the approval sheet of November 2026.',
};
