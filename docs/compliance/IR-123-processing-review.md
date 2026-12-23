# IR-123: disclosure notice and external AI processing review

Prepared 2026-10-30 against task baseline `9f52887`. **Pending CIT-U DPO / legal
review.** This is an engineering inventory for review, not institutional approval
or a claim that existing consent covers the processing below.

Updated 2026-10-31: [Planned processing](#planned-processing-designed-not-yet-built)
adds features designed on 2026-10-30 and 2026-10-31 that will process personal
data once built.

## Finding and correction

`frontend/src/lib/dpaTerms.ts` said that data was not shared outside CIT-U.
External embedding, reranking and generation paths now exist. The notice now
describes those paths and manuscript extraction, and exposes the pending review
status. Its checkbox explicitly mentions external AI processing. The clipboard
export is generated from the displayed sections so the two cannot drift.

Consumers are `DpaConsentInline` (submission), `DpaConsentModal` (read and copy),
and `SettingsPage`. Signup's separate interim data notice and university policy
documents remain tracked in IR-214; this change does not replace them.
Settings labels this as the current disclosure notice and explicitly says that
the historical account consent record does not prove acceptance of this revision.

## Processing inventory from code

| Processing | Data and destination | Repository evidence |
| --- | --- | --- |
| Manuscript extraction | PDF bytes and filename go to the configured Docling-serve instance. The documented deployment runs this within the deployment, not at an external AI vendor. | `backend/apps/ai/extraction/docling_client.py`; ADR-016 |
| Embedding | Manuscript text and search queries go to Voyage AI's contextualized-embeddings endpoint. Manuscripts are split into passages for indexing. | `backend/apps/ai/providers/voyage.py`; ADR-015 |
| Reranking | Query text and candidate passages go to Voyage AI to order results. | `backend/apps/ai/providers/voyage.py` |
| Answers and research assistance | Questions, relevant conversation context and selected manuscript content go to the configured language-model endpoints. These may include intermediary providers and model hosts. This is not a guarantee of de-identification: text may contain personal or confidential information. | `backend/apps/ai/providers/openai_compatible.py`; `backend/apps/ai/inference/profiles.py`; `backend/apps/ai/research/`; ADR-036, ADR-038 |
| AI Overview | The configured summary model receives a page-organized prompt assembled from the active manuscript's chunks, potentially the whole paper. | `backend/apps/ai/overview/service.py::_generate`; `backend/apps/ai/overview/pages.py::build_page_prompt` |
| Disclosure checks | Record eligibility is evaluated by the disclosure policy before permitted vendor processing. This policy is an engineering control; it does not establish that the notice has been institutionally approved. | `backend/apps/ai/policy/`; `backend/apps/ai/research/context.py`; `backend/apps/ai/overview/service.py` |
| View counting (IR-369) | Within IRIS only. Each account's first opening of a published paper it doesn't own, with its time, is stored only to count that account once and to rank Trending. No screen or API returns it; it is deleted with the account and with the paper, and the paper's count stays. Every opening also writes an `ACCESS` audit event naming the account, at most one per account, paper and rolling 24 hours, read by the System Admin in the audit log. The published data notice doesn't describe either yet: a revision is the System Admin's to publish, after the DPO review above. | `backend/apps/records/views_count.py`; `RecordView` in `backend/apps/records/models.py`; `backend/apps/accounts/deletion/registry.py` |
| Sign-in audit (IR-659) | Within IRIS only. Every refused sign-in writes a `FAILED_LOGIN` audit event with the email typed and the reason, and no IP address (decided 2026-11-16: audit rows are never erased, so a stored address could never expire); it names the account only when the password was right (unverified, or locked by RDCO). Registering writes `ACCOUNT_REGISTERED` naming the new account and the role it asked for. Read by the System Admin in the audit log; audit rows are kept when an account is deleted (`KEEP`) and no retention period erases them. Stored to detect guessing and lockouts (ASVS 7.2.1). | `backend/apps/accounts/sign_in_audit.py`; `backend/apps/accounts/lockout.py`; `backend/apps/accounts/views.py` |

This inventory establishes implemented capabilities, not the production providers
or actual historical transmissions. Deployment credentials and real research
data were not read. Provider retention, training settings, processing countries,
subprocessors and contractual protections have not been verified by this task.
ADR-015 removed its old governance-signoff implementation precondition; this
change does not silently reinstate it as a new runtime rule. IR-123's outstanding
DPO review of the notice remains a separate requirement.

## Institutional decisions and evidence still required

- [ ] CIT-U's DPO / legal reviewer approves or revises the complete notice,
  including purpose, recipients, lawful basis and rights wording. Record the
  reviewer, role, date and exact approved revision on IR-123.
- [ ] The deployment owner supplies the actual provider and model-host list,
  including intermediary services, processing countries, retention and training
  settings, and applicable agreements. Review every configured fallback too.
- [ ] CIT-U decides whether the current RDCO contact process is the accepted
  pilot mechanism for withdrawal, and supplies an actionable contact route.
- [ ] Agree the revised notice's effective date and re-collection procedure for
  existing authors, including records already indexed under the older wording.
  IR-123 expressly requires consent to be re-collected when embedding/parsing is
  implemented. Editing a notice does not perform that step.
- [ ] Decide how affected records are handled before renewed consent and how
  refusal/withdrawal affects indexes, AI outputs and provider-held data. Confirm
  deletion/retention wording against current soft deletion and backup behavior.
- [ ] Record completed re-collection evidence and a deployment decision before
  claiming the full issue is resolved or collecting real pilot consent.

## Planned processing (designed, not yet built)

These features are specified in Jira but have no code yet, except where a row
says so. They add personal-data processing that the notice above does not
describe. The notice is **not** changed now, because it describes what IRIS does
today. Each feature updates `dpaTerms.ts` and this inventory when it ships, and
the DPO review should cover them.

| Feature | Personal data, and who sees it | Jira |
| --- | --- | --- |
| Public profiles and people search | For every approved account: name, affiliation (college, department, course) and a role label, shown to every signed-in user and searchable by name, interests, college, department and role. Optional, entered by the person: a photo (JPEG or PNG, up to 2 MB), a bio (up to 500 characters), up to 10 research interests, and a self-declared ORCID iD. Derived: the published papers the person owns or advised, and the accounts that shared a published paper with them. The email address is never shown. A suspended account's profile is hidden. | IR-694 |
| Account suspension | RDCO's reason for suspending an account, emailed to the person and kept in the audit event; a second email when the suspension is lifted. | Same spec |
| Comments on published papers | The comment, the writer's name and an Author badge, shown to every signed-in user. A deleted or removed comment's text is kept and shown to no one. A report keeps a copy of the reported text, the reporter and the reason, visible to RDCO only. A removal reason is sent to the writer. | IR-420 |
| Download requests | The reader's note on each request, RDCO's decline and revocation notes, the grant's dates, and an audit event per download naming the downloader. Once IR-676 lands, each downloaded copy carries the downloader's name and email in its footer and metadata. A request flow already exists without notes or grants. | IR-672, IR-676 |
| Collaboration matching | When two Discoverable Proposals are similar, every owner of each is notified with the other's title, owners' names, and its Contact person's name and email. Only the owners of the matched Proposal see that email; it stays in their notification after either Proposal closes. The AI compares title and abstract only; no email is sent to a vendor. Consent is the Discoverable setting's text. Decided in ADR-029's 2026-10-31 amendment, accepted by the project lead. **Proposed 2026-12-24, not accepted ([ADR-081](../adr/081-unilink-reads-open-proposals.md), [ADR-082](../adr/082-unilink-matches-needs-to-offers.md)):** for UniLink, the title and abstract of a released, Discoverable Proposal still in review would go to outside language model companies as well as Voyage, and be quoted to the owners of a matching Proposal. IRIS would store what the AI lists as its offers and needs, seen by its own owners only, and delete them when the Proposal closes. An idea a user types in would also be sent, stays readable by that user only, and is never stored as vectors. Nothing is sent today. | IR-311, IR-421, IR-1452, IR-1453 |
| Calls & Conferences changes | Each Call shows its poster's name to every signed-in user, as it does today. New: RDCO's reason for rejecting or removing an Adviser's Call, sent to that Adviser and kept in the audit event; audit events naming who posted, edited, deleted, confirmed, rejected or removed a Call, with a copy of a deleted Call; and which Calls each account saved, visible only to that reader and never audited. Decided in ADR-050, to be built after the MVP. | IR-758 |
| Account deletion | A request to delete an account, with its decision and any rejection reason, seen by the person and the System Admin. On confirmation: name, email, profile and private data are removed, and the person shows as "Former user" in comments and review history. **Kept:** their name as an Author or as Adviser on a published paper, and audit events naming them, which can't be edited. Decided in ADR-051, not built yet. | IR-779 |
| Personal data download | A file of the person's own data, including Ask IRIS conversations, delivered only to them. Each download writes an audit event. Decided in ADR-051, not built yet. | IR-786 |
| Consent versions and withdrawal | Which notice version each person accepted and when, kept as a history. RDCO or the System Admin publishes each new version by pasting it, naming who published it. Every published version stays stored and can't be edited. Any owner can withdraw consent on a paper, and the other owners are told who withdrew. Withdrawal removes the paper's stored passages, vectors and AI Overview from IRIS, though text already sent to vendors can't be recalled. Decided in ADR-051, not built yet. | IR-789, IR-791, IR-792 |
| Unverified signups | The name, email, affiliation and role request of someone who registered and never verified. No office sees them, and they're deleted after 30 days (`UNVERIFIED_REGISTRATION_DAYS`) or when the address registers again, unless a record or review links to them. The verification email carries the registrant's name to whatever address was typed, which may be a stranger's. Decided in ADR-051, built in IR-705. | IR-705 |
| Contact person on every paper | Any owner can name any co-owner, who is told in-app. The Contact person receives the paper's review emails, and on a Discoverable Proposal their email is shared under the row above. Decided in ADR-051, not built yet. | IR-801 |
| Audit Log access | The System Admin alone will read the Audit Log, which names who did what across IRIS. RDCO reads it until IR-781 lands. Decided in ADR-051, not built yet. | IR-781 |

Decisions these features add:

- [ ] The DPO confirms the lawful basis and notice wording for showing every
  account's name, affiliation and role to all signed-in users, and for making
  them searchable.
- [ ] Decide whether a profile photo needs separate consent, and how it is
  removed on request or when the account is deleted.
- [ ] Set retention for deleted and removed comment text, comment reports,
  per-account view records, download notes and download audit events. None is
  set yet. Under ADR-051 the System Admin enters each approved period, and a
  blank period erases nothing. Audit events can't be erased, so their period
  needs a different answer. **Built (IR-794):** one daily job erases each type
  past the period in its system setting, in whole days, and writes an audit
  event with counts only. Download notes are the only type registered so far, so
  the DPO's answer is needed for that one now and for the others as they ship.
  A declined or revoked request's RDCO note is also copied into the reader's
  notification text, which the job doesn't erase: notification retention needs
  its own answer.
- [ ] Confirm that an account deletion may keep a person's name on published
  papers and in audit events, and that a deleted person's notice says so
  (ADR-051).
- [ ] Confirm the withdrawal rule: one owner's withdrawal stops AI use of the
  whole paper, and existing vendor copies can't be recalled (ADR-051).
- [ ] Decide how papers submitted under an older notice are treated when the
  submission notice changes (ADR-051).
- [ ] Decide who approves a notice before it is published. Under ADR-051 RDCO or
  the System Admin can publish one alone, and IRIS doesn't check for approval.
- [ ] Confirm that a co-owner may be named Contact person without accepting first,
  given that their email can then reach other proposers (ADR-051, IR-311).
- [ ] Confirm that a verification email may name the registrant when the address
  turns out to be a stranger's (ADR-051, IR-705).
- [ ] Confirm that printing a downloader's name and email in each copy (IR-676)
  is acceptable.
- [ ] Confirm that the Discoverable consent text covers sharing a Proposal's
  Contact person's email with matched proposers, and that the email may stay
  in a notification after either Proposal closes (IR-311).
- [ ] Update `dpaTerms.ts` and this inventory as each feature ships. As above,
  editing the notice does not re-collect consent.

No new consent version, forced re-consent flow, backend transmission gate,
withdrawal workflow or data migration is implemented here. Existing
`dpa_accepted_at` / `dpa_accepted_by` stamps are untouched and are not evidence of
acceptance of this revised notice. Those controls need the institutional
decisions above; this PR must not be presented as completing IR-123.

## Verification

`frontend/src/components/compliance/DpaConsent.test.tsx` exercises the expanded
submission notice and the modal's real Copy content action. It checks external
processing disclosure, pending review status, unchecked consent, and that every
displayed modal heading and paragraph is included in the clipboard output.
The original notice fails both regression cases. Final suite, typecheck,
lint/build and review evidence are recorded on the PR and Jira issue.
`frontend/src/features/settings/SettingsPage.test.tsx` also verifies that an
existing account's consent is not presented as acceptance of the revised notice.
