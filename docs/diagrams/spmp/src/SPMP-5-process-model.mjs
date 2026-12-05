// Source: SDLC Process 1.0 (23 May 2026) §1, §8, §9; Software Engineering Plan §3; Project Planning B5.
const P = (act, actSub, art, gate, gateSub) => ({ act: { label: act, sub: actSub }, art: { label: 'Work products', sub: art }, gate: { label: gate, sub: gateSub } });
export default {
  kind: 'process', format: 'landscape',
  title: 'Figure 6.1-1  Process model: iterative and incremental, in two-week Scrum sprints',
  repeat: { span: [1, 4], label: 'Phases 2–5 repeat per feature or sprint', back: 'next feature or sprint' },
  feedback: 'operations feed new requirements',
  phases: [
    P('1. Initiation & planning', 'scope, milestones, risks', 'engineering plan, risk register', 'Gate', 'plan approved by lead'),
    P('2. Requirements', 'SRS review, traceability, open decisions', 'traceability matrix, open-decision log', 'Gate', 'requirement accepted or deferred'),
    P('3. Design', 'SDD and API contracts, wireframes', 'SDD sections, API draft, interface plan', 'Gate, then G1', 'design review; requirement traced'),
    P('4. Implementation', 'backend API, then frontend, then tests', 'code, migrations, pull request', 'Gate, then G2', 'checks pass; review approved; no secrets'),
    P('5. Verification', 'test execution, security checks', 'test results, updated risks', 'Gate, then G3, G4', 'test exit criteria; milestone done; acceptance entry'),
    P('6. Deployment', 'staging, then production', 'release notes, changelog', 'Gate, then G5', 'deploy checklist; release success criteria'),
    P('7. Operations', 'monitor, patch, audit retention', 'logs, incidents', 'Gate', 'post-release review'),
  ],
  legend: [{ tone: 'core', text: 'phase and activities' }, { tone: 'plain', text: 'work products' }, { tone: 'ext', text: 'gate' }],
  caption: 'Drawn from the SDLC Process, version 1.0 (23 May 2026), sections 1 and 8, and the Software Engineering Plan, section 3. The two-week sprint is from Project Planning B5. Placing gates G1–G5 under the phases is this document’s reading; the source lists them in a separate table.',
};
