// Sources: Git and GitHub (R9), Jira (R8), ADRs, the validation form (R10), the presentation (R11). Every date is from a record. Version 2.1 (IR-1368) adds 6-9 December 2026.
export default {
  kind: 'timeline', format: 'landscape', start: '2026-03-01', end: '2026-12-31',
  title: 'Figure 5.2-2  Actual timeline, March to December 2026',
  months: [['2026-03-01', 'Mar'], ['2026-04-01', 'Apr'], ['2026-05-01', 'May'], ['2026-06-01', 'Jun'], ['2026-07-01', 'Jul'], ['2026-08-01', 'Aug'], ['2026-09-01', 'Sep'], ['2026-10-01', 'Oct'], ['2026-11-01', 'Nov'], ['2026-12-01', 'Dec']],
  rows: [
    { name: 'Proposal', at: '2026-03-24', label: 'March' },
    { name: 'Project Planning (version 1.0’s schedule)', at: '2026-04-07', label: '7 Apr' },
    { name: 'First build: first commit to tag v0.1.0', from: '2026-05-19', to: '2026-06-05', label: '19 May – 5 Jun' },
    { name: 'SRS 1.0, SDD 1.0', at: '2026-05-24', label: '24 May' },
    { name: 'Little activity (12 commits in June, 3 in August)', from: '2026-06-06', to: '2026-08-30', tone: 'muted' },
    { name: 'Second semester build, on the Jira Kanban board', from: '2026-08-31', to: '2026-12-09', label: '31 Aug – 9 Dec', bold: true },
    { name: 'ADR-001 to ADR-011; SDLC; CI', at: '2026-09-01', label: '1 Sep' },
    { name: 'Deployment epic and demonstration server', from: '2026-11-01', to: '2026-11-11', label: '1 – 11 Nov' },
    { name: 'Validation form', from: '2026-11-23', to: '2026-12-04', tone: 'ai', label: '23 Nov – 4 Dec' },
    { name: 'SRS v2, SDD v2 merged; re-fixed 10 Dec', at: '2026-11-28', label: '28 Nov' },
    { name: 'Presentation of the current version', at: '2026-12-01', label: '1 Dec' },
    { name: 'SPMP 1.0 merged; cut-off of version 2.0', at: '2026-12-05', label: '5 Dec' },
    { name: 'Work after the validation (26 pull requests)', from: '2026-12-07', to: '2026-12-09', label: '7 – 9 Dec' },
    { name: 'Commit 78c45730: SRS/SDD v3 and STD 3.0 fixed', at: '2026-12-09', label: '9 Dec' },
  ],
  legend: [{ tone: 'core', text: 'work period' }, { tone: 'ai', text: 'validation' }, { tone: 'muted', text: 'little activity' }, { tone: 'ext', text: 'dated event' }],
  caption: 'Every date is from a dated record: Git and GitHub, Jira, the ADRs, the validation form and the presentation. Version 1.0 planned 28 weeks with no calendar dates; this is what happened.',
};
