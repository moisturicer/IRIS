// Sources: SDLC §1, §2, §5, §7, §11 (R5); Definition of Done §1–4 (R6).
const P = (act, actSub, art, gate, gateSub) => ({ act: { label: act, sub: actSub }, art: { label: 'Work products', sub: art }, gate: { label: gate, sub: gateSub } });
export default {
  kind: 'process', format: 'landscape',
  title: 'Figure 6.1-1  Process model, as carried out: pull-based Kanban',
  repeat: { span: [1, 4], label: 'Each Jira item, pulled one at a time', back: 'next item' },
  feedback: 'defects and new decisions return as issues',
  phases: [
    P('1. Decide', 'requirement or design settled in an ADR where needed', 'ADR, Jira issue', 'Ready', 'objective, scope, acceptance criteria, dependencies'),
    P('2. To Do', 'waits unassigned on the board', 'issue with acceptance criteria', 'Pulled', 'a member assigns themselves'),
    P('3. In Progress', 'branch IR-XXX, build, tests', 'commits, tests, traceability file', 'Enter review', 'criteria self-checked; pull request; CI'),
    P('4. In Review', 'another member verifies', 'review, CI results', 'Review', 'independent check; human approval'),
    P('5. Done', 'merged to main', 'merged change, evidence', 'Done', 'Definition of Done met'),
    P('6. Deploy', 'deploy script to the server', 'running service', 'Deploy checks', 'CI green; health checks'),
    P('7. Monitor', 'watch, patch, maintain', 'issues, incident notes', 'Maintain', 'a defect becomes an item'),
  ],
  legend: [{ tone: 'core', text: 'stage' }, { tone: 'plain', text: 'work products' }, { tone: 'ext', text: 'gate' }],
  caption: 'From the SDLC (first committed 1 September 2026), sections 1, 5, 7 and 11, and the Definition of Done. No sprints, no planning ceremony: items are pulled from one board. Version 1.0 planned Scrum in two-week sprints.',
};
