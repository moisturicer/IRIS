# ADR-032: Adviser-first review, office reviewer pools, record versions and lineage, and one capability-driven Paper View

## Status

**Accepted** — 2026-09-26, by **Lee Jasmin Adolfo** (project lead), after [PR #133](https://github.com/moisturicer/IRIS/pull/133) merged. Tracked on [IR-373](https://citiris.atlassian.net/browse/IR-373).

**Superseded in part, 2026-12-10, by [ADR-078](078-adviser-routes-to-offices-rdco-reviews-last.md) §6 (IR-1413, Accepted 2026-12-11):** an office no longer records a finding. It clears, or requests changes and keeps the record until it clears.

[ADR-051](051-system-admin-account-deletion-and-consent.md), Accepted 2026-11-01, makes "system administrator" the System Admin role, and also lets RDCO replace an Adviser, add an owner to a paper in review and withdraw one. **Partly built (corrected 2026-11-07, IR-968):** the System Admin role by IR-781, and RDCO's acts that clear what blocks an account deletion by IR-797. RDCO's controls on any paper are IR-798, in progress.

[ADR-047](047-rdco-routes-and-decides-at-any-time.md), Accepted and amended 2026-11-01 and built by IR-767, partly supersedes §3, §4, §5 and §12: only RDCO publishes a Thesis/Research or Project, the Adviser sends to RDCO, which picks the offices, there is no hand-back, and RDCO may decide at any time. The Adviser's Accept & publish goes.

**The five design defaults are confirmed as part of acceptance.** They were marked as defaults in the Proposed draft; they are now decisions:

1. the record's Adviser must not be one of its owners (§1);
2. RDCO keeps *accept, keep unlisted* (§3);
3. the Proposal *complete* act is retired (§2);
4. one continuation per Proposal (§6);
5. the author takes part in the review discussion (§7).

**Amended 2026-09-26 (same day, project lead, IR-374 design session): §8 and §10.**

- **§8:** a Discoverable Proposal is listed only while `in_review`. Acceptance ends its listing and its collaboration matching.
- **§8:** the "Looking for" `collaboration_note` is dropped.
- **§10:** Ask IRIS is not part of Review mode.

Details are in the *Amendment* notes under §8 and §10. The original text is kept for the record.

**Amended 2026-10-06 (project lead, IR-411): §10 gains two capabilities**, `continue_draft` and `attach_file`. See the *Amendment* note under §10.

**Amended 2026-10-08 (project lead, IR-269): §4 and §10.**

- **§4** settles how an office's result is formed when it is routed more than once: the latest completed review round wins.
- **§4** settles that an office cannot finish while its own document request is open.
- **§10** settles when RDCO reads "Not required", and who sees the names of an office's reviewers.
- **§10 (IR-479, same day)** settles who reads review content at all: reviewer names and review comments are read by participants only.

See the *Amendment* notes under §4 and §10.

**Amended 2026-10-08 (project lead, IR-416): §5 and §13.** The manuscript was never a `RecordUpload`, so a version names the stored manuscript file directly. The server locks the manuscript once a record is submitted. Earlier versions are participants-only. The backfill records only what can be known. See the *Amendment* notes under §5 and §13.

**Amended 2026-10-08 (project lead, IR-272): §5.** Who may ask for a revision, one open request per party, what an open request blocks, and why *Changes requested* is derived rather than stored. See the *Amendment* note under §5.

**Amended 2026-10-08 (project lead, IR-268): §9.** What each My Reviews tab is made of. Current work splits by model until IR-260, and Done is history assembled from seats plus the old pipeline's unseated Reviews. It also settles how a Done row's outcome is derived, that the waiting badge is record-level, and the coordinator's office view. See the *Amendment* note under §9.

**Amended 2026-10-09 (project lead, IR-271): §2 and §10.** The Proposal decision on IR-270's act, *complete* retired for every Proposal, `approved` read as *Accepted*, and the `decide_proposal` → `accept_proposal` rename. See the *Amendment* notes under §2 and §10.

**Amended 2026-10-09 (project lead, IR-270): §3, §10 and §11.** What a Decision is and what it closes, how the closures name it, the `decision` capabilities and the `final_decide` → `keep_unlisted` rename, the direct status write until IR-260, and the 409 for a stale dialog. See the *Amendment* notes under §3, §10 and §11.

**Amended 2026-10-11 (project lead, IR-507): §5 and §10.** Only an owner edits a record's details or submits it. An owner edits only a draft or a record awaiting their revision, and once submitted the Adviser, the type, the IP flags and the routing hints stay fixed. Correcting a published record is deferred. See the *Amendment* note under §10.

**Amended 2026-10-11 (project lead, IR-508): §10.** Only an owner deletes a record. A delete does one of three acts by status, each its own capability key, and a record already awaiting a delete decision is not deleted again. See the *Amendment* note under §10.

**Amended 2026-10-11 (project lead, IR-517): §10.** Who is told when an owner deletes a record: open-seat holders on a withdrawal, the other owners on every delete, and RDCO on a delete request. No office pool is told. A withdrawal also withdraws open document requests. See the *Amendment* note under §10.

**Amended 2026-10-30 (project lead, IR-419): §7, §10, §12 and Security Impact.** The review discussion is read under `may_read_review` and written by participants only. §12's "404 on the review timeline" is the discussion endpoint's 404 plus `null` in the tracker. See the *Amendment* note under §10.

**Amended 2026-10-31 (project lead, IR-689, spec IR-420): §7 and §8.** Accepted by Lee Jasmin Adolfo on 2026-10-31, as relayed by Hermoine Zozobrado. Comments exist on published papers only, never on Discoverable Proposals. Only a comment's writer edits or deletes it; RDCO or a system administrator may remove any comment with a reason; readers report comments to RDCO. Decided by Hermoine Zozobrado in a design session on 2026-10-31 and transcribed by an agent. See the *Amendment* notes under §7 and §8; the original text is kept.

**Amended 2026-10-31 (project lead, IR-311): §8's Discoverable consent text** gains a clause covering the Contact person's email that ADR-029's amendment of the same date adds to the match notification. Accepted by Lee Jasmin Adolfo on 2026-10-31, as relayed by Hermoine Zozobrado. Decided by Hermoine Zozobrado, transcribed by an agent. See the note under §8.

**Amendment proposed 2026-12-23 by [ADR-081](081-unilink-reads-open-proposals.md). Not accepted.** §8's Discoverable text would say that outside AI companies read the title and abstract once the Proposal is released, and that a matched team sees quotes from them.

**Amended 2026-11-04 (Hermoine Zozobrado, design session; Accepted): §5, §7, §10 and §11.** §7 gains review threads: comments anchored to a passage, *Must fix* and *Suggestion*, Resolve and Mark addressed, suggested wording, the response to reviewers, draft comments sent with a finished review, *Comment only* as a recorded verdict, Viewed marks, saved replies and @mentions. IRIS never edits the manuscript. §10 gives participants **Overview · Review** and moves Files into Review. There is still no Ask IRIS in Review: IR-372 stands, as corrected the same day. §5 points at [ADR-058](058-each-version-keeps-its-text-and-its-files.md), where a Version keeps its text and its documents. §11 is corrected to match ADR-047. See the *Amendment, 2026-11-04* notes under each section. Transcribed by an agent.

**Corrected 2026-11-06 (Hermoine Zozobrado, IR-874): §7's review threads.** Only the parties that asked hold a Version with their open *Must fix* threads, every Decision closes open threads with its comment as the reason, and the Adviser's *Accept* of a Proposal is blocked like *Accept & send to RDCO*. See the *Correction, 2026-11-06* note under §7.

**Amended 2026-11-18 (Hermoine Zozobrado, IR-1204 design session): §7's review threads.** A reviewer may open a thread on a supporting document, one uploaded version in one of the record's slots, as a whole and never a passage. It is a thread in every other respect, read by whoever reads the review. Its answers block the next Version and go in the response to reviewers, and its *Must fix* blocks its own party's approval. A newer upload labels it "from an earlier upload", and an upload with a thread is kept. See the *Amendment, 2026-11-18* note under §7.

**Clarified 2026-11-14 (project lead, IR-1072; Accepted): §9's word "Accepted".** It names an act, not only a record state. A record is *Accepted* only when it is a Proposal; an Adviser's or RDCO's *accept* of a Thesis/Research or Project reads "Accepted" on that reviewer's own Done row, and the record itself reads by where it rests. No behaviour changes. See the *Clarification, 2026-11-14* note under §9.

**Amended 2026-11-18 (Hermoine Zozobrado, IR-1220; security review by Ashlee Sean): §10 and Security Impact.** An office's supplementary file (`attach_file`) is PDF, Word (`.docx`), PNG or JPG, by its name and its first bytes, where it was any type. See the *Amendment, 2026-11-18* note under §10.

**Amended 2026-11-18 (Hermoine Zozobrado, IR-1226; accepted 2026-11-18 with PR #895's merge; security review approved verbally by Ashlee Sean, relayed by Hermoine Zozobrado): §7, §10, Security Impact, and ADR-022.** Acting on a paper's review takes a seat on it that was not withdrawn: posting, editing, resolving, and asking for or deciding documents. Belonging to the office is no longer enough. A reviewer taken off a paper keeps no act. A removed Adviser also stops reading the review, even once the paper is published, while removed office staff keep reading it. Their unsent drafts are discarded, their requests stay open, and each removal first warns what the person leaves unresolved. See the *Amendment, 2026-11-18 (IR-1226)* note under §10.

**Corrected 2026-11-04: the IR-767 paragraph below.** Its last sentence, "Proposals and the Adviser's direct publication path remain", is wrong about the second half. The Adviser has no publication path. `OUTCOMES_FOR` gives the Adviser `REJECT` only on a Thesis/Research or Project (`apps/reviews/decisions.py:115-118`), as ADR-047's amendment decided. Proposals remain.

**The new tickets in §14 are deliberately not created yet.** The project lead asked for them to wait for the frontend redesign specification, so the ticket architecture can be reconciled with it and no frontend work is specified twice or in conflict. The re-planned IR-255 subtasks carry the same hold on their frontend parts.

**Lee Jasmin Adolfo** (project lead) reopened the submission workflow on 2026-09-26 and settled it as a business decision. Every rule in §1–§9 comes from that session. Where the design had to fill a gap, the section says so and names the default it chose, so a reviewer can overturn that default without reopening the rest.

**Supersedes, in part:**

- **[ADR-021](021-reviewer-directed-routing.md).** The intake party (§1–§2), the Proposal authority rule "Adviser or RDCO decides and completes" (§3), the rule that RDCO is a mandatory gate for Thesis/Research and Project (§3, §10), and party-only assignment are all replaced. ADR-021's assignment/routing/resubmission machinery (§4, §6, §8, §11, §12, §14) is **kept** and builds on what is already in `main`.
- **[ADR-029](029-proposal-similarity-and-collaboration.md) §3–§4.** Its unbuilt "Collaboration opt-in" becomes the **Discoverable** visibility setting (§8). That setting permits Discover to list a Proposal's title and abstract, which is the larger disclosure ADR-029 §4 said would need its own consent. §8 is where that consent is asked for.
- **[ADR-018](018-conditional-parallel-office-routing.md).** Its requested-office booleans, which ADR-021 had already reduced to "a suggestion to triage", no longer have a triage step to feed. From here on they are the Adviser's hint (§3).

**Unchanged:** [ADR-002](002-workflow-transition-table.md) as amended by 021 · [ADR-003](003-clearance-aware-resubmission.md) · [ADR-004](004-restart-all-comparison-mode.md) · [ADR-022](022-explicit-document-requests.md), except that "intake" disappears from its list of requesting parties · [ADR-009](009-authorization-model.md), which gains predicates in §10.

### What is already built, and what this invalidates

These IR-255 slices are merged and **stay**:

- IR-256: tables and vocabulary
- IR-257: shadow dual-write
- IR-258: tracker
- IR-259: frontend reads the workflow
- IR-262 and IR-263: document requests
- IR-265, IR-266, IR-267 and IR-264: prefactors

`RecordAssignment`, `RoutingEvent`, `ResubmissionRequest` and `DocumentRequest` are the foundation this ADR builds on.

The **unbuilt** subtasks were written against ADR-021 and need re-planning before anyone picks them up:

- IR-261 (route)
- IR-268 (queues)
- IR-269 (clear / finding / hand-back)
- IR-270 (RDCO decides)
- IR-271 (Proposal decision)
- IR-272 (request resubmission)
- IR-273 (resubmit and reset)
- IR-260 (cutover)
- IR-274 (delete the old pipeline)

§14 maps each one.

**Partially superseded for implementation, 2026-11-01 (IR-767): [ADR-047](047-rdco-routes-and-decides-at-any-time.md).** For Thesis/Research and Project, the Adviser sends only to RDCO; offices request specialist offices or several named officers; RDCO holds the record from the send and may decide while office reviews or Revision requests remain open. There is no automatic hand-back. The historical text below is retained; ADR-047 owns these changed rules. Proposals and the Adviser's direct publication path remain.

## Context

ADR-021 put every Thesis/Research and Project through an **Intake & Triage** step run by RDCO staff, and made RDCO the mandatory decider for both types. Two things were wrong with that as a description of CIT-U.

**The Adviser is the person who actually knows the work.** Triage by RDCO staff meant someone who had not read the paper decided which specialist offices should read it. The Adviser has read it, and is the one who can tell "this has a patentable mechanism" from "this is an ordinary capstone".

**Most records never need an office.** An ordinary thesis with no IP, ethics or commercialisation concern would have gone through intake and RDCO anyway. That meant two extra hand-offs, and RDCO staff time, spent confirming there was nothing to look at.

The session also surfaced four needs that ADR-021 never modelled:

1. **Offices are staffed by several people.** `RecordAssignment` is per *party*, so "ITSO has it" could not say *which* ITSO member is responsible, and two ITSO members could not both be asked.
2. **Revisions need to be browsable as versions.** `RecordUpload.version` numbers files per slot. Nothing ties "the manuscript as it stood when IERC asked for changes" to IERC's review.
3. **An accepted Proposal becomes a Thesis or Project**, and that relationship has nowhere to live.
4. **Proposals are a collaboration surface.** Students want to find each other by proposal, which ADR-021 §13 had removed from Discover entirely.

## Decision

### 1. Every record enters with its Adviser. There is no intake party.

```
Party = adviser | itso | ierc | ktto | rdco
```

`intake` is **retired**. Nothing new is assigned to it, routed to it, or asked for changes by it. The stored rows that hold it are history, and IR-260's migration handles them (§13). `ENTRY_PARTY` becomes `adviser` for every record type.

**The record's Adviser must not be one of its owners.** Nobody reviews their own submission. A faculty member who submits their own Thesis or Project names a different faculty member as its Adviser. *Confirmed at acceptance. It was not stated in the session; it exists because, without it, "faculty upload" plus "Adviser may publish" (§3) lets a person publish their own work unreviewed.*

### 2. Proposal

| Adviser action | Result |
|---|---|
| **Request revision** (shown as *Request changes* since IR-1322; [ADR-022](022-explicit-document-requests.md) Amendment 8) | `ResubmissionRequest` opened. The owner uploads a new **version** of the *same* record (§5). |
| **Reject** | `rejected`, shown as **Archived**. Terminal. To try again, the student submits a new Proposal. |
| **Accept** | `approved`, shown as **Accepted**. The owner may now **continue it as a Thesis or a Project** (§6). |

- **The Adviser alone decides a Proposal.** RDCO has no Proposal role, and specialist offices are not routed on Proposals.
- **The "complete" act is retired.** Before, `approved → completed` meant "research finished". That meaning now lives in the child record (§6), so `approved` is a Proposal's resting state. Existing `completed` Proposals keep their value, and nothing new writes it.

**Amendment, 2026-10-09 (project lead, IR-271): building the Proposal decision.** Settled in a design grilling; every recommendation was accepted (Jira comment 10589).

- **The Adviser's *Accept* and *Reject* are Decisions on IR-270's act**, `POST /records/<id>/decide/`. `accept` (→ `approved`) is offered on a Proposal only; `reject` is the same act on every record (`rejected`, *Archived*). A Proposal is never published or kept unlisted, and a Thesis or Project is never merely accepted: each is refused with a 400 saying so. RDCO and the offices hold no Proposal decision, whatever seat they might hold.
- **Everything IR-270 settled applies unchanged**: the Adviser's seat and assignment close, their own document requests are withdrawn with `closed_by_decision`, the staleness token and 409, a reason required to reject, and a refusal while any revision request is open (the IR-272 hand-off).
- **Complete is retired for every Proposal**, legacy ones included, as this section says, rather than only for the new model as the ticket first read. `/complete/` answers 400; its permission and queryset layers still answer first (403 for a role that could never complete, 404 for an Adviser who does not advise the record). The route goes with the old pipeline in IR-274. The *Approved Proposals* page, whose only act was *Complete* and whose list had been empty since IR-153, is deleted with its route and navigation entry. IR-267's carried criterion, "Intake cannot complete", is dropped: intake (§1) and complete are both retired.
- **`approved` reads *Accepted*** wherever a reader sees it: the server's `workflow_state_label`, the frontend's status label and My Workspace's stepper, legacy records included. A `completed` Proposal still reads *Completed*. `CONTEXT.md` records *Accepted*.
- **The owners are told**, and nobody else: a Proposal decision cuts off no other reviewer.
- *The accept dialog promises nothing about continuing the Proposal as a Thesis or Project.* That is §6, built by IR-417.

### 3. Thesis / Research and Project

The Adviser makes two decisions in one review.

**Academic:** request revision · reject (`rejected`, Archived, terminal) · accept.

**On accept, whether specialist review is needed:**

| Choice | Result |
|---|---|
| **Accept & publish** | No specialist review. `published`, and the record appears in Discover. **RDCO is never involved.** |
| **Accept & route** | The Adviser picks one or more of ITSO / IERC / KTTO and gives a reason. They may also nominate a reviewer for each office (§4). The Adviser's assignment completes. The record stays `in_review`. |

The ADR-018 office booleans on the submission form are shown to the Adviser as the author's hint ("the author flagged possible IP"). They route nothing by themselves.

**RDCO enters only on the specialist path.** When the last active specialist assignment completes (ITSO, IERC or KTTO, however many rounds of routing it took), IRIS opens an RDCO assignment in RDCO's pool. This is ADR-021 §10's hand-back, now fired only when an office was involved. **Nobody routes to RDCO by hand**, which is what "until all reviewers agree, it can only then go to RDCO" means mechanically.

**RDCO's actions:**

- request revision
- reject (Archived)
- **accept & publish**
- **accept, keep unlisted** (`completed`)
- route to an office for further review

*"Keep unlisted" is kept from ADR-021 and was not raised in the session. It is kept because the specialist path exists largely for IP concerns, and a record ITSO flagged as patentable may need to be accepted without being published before a filing. Confirmed at acceptance.*

**Specialist offices never reject and never publish.** This is unchanged from ADR-021 §7.

**Amendment, 2026-10-09 (project lead, IR-270): the Decision.** Settled in a design grilling; the project lead accepted every recommendation (Jira comment 10586). It also touches §10 and §11.

- **A Decision ends a record's review**: the Adviser's *accept & publish* or *reject* while holding their own open seat, or RDCO's *accept & publish*, *keep unlisted* or *reject* on the specialist path. RDCO alone keeps a record unlisted. *Accept & route* is **not** a Decision: it is an acceptance that closes nothing, and shares only the rule that it is refused while a revision request is open. `CONTEXT.md` records the term.
- **One act**, `POST /records/<id>/decide/` with `outcome ∈ publish | keep_unlisted | reject`, in `apps/reviews/decisions.py`. IR-271 extends it for Proposals.
- **What each outcome writes.** The decider's own `Review` against the latest version: `approved` for both accepts, `rejected` for a reject. A reject needs a reason, shown to the owner as written; both accepts take an optional comment. No outcome is stored anywhere else: My Reviews tells *published* from *accepted* by the record's status and "this is its latest approval" (§9 Amendment).
- **What it closes** (ADR-021 §12, kept):
    - the decider's seat is `done` and their assignment `completed`; any other unfinished seat on that assignment (a second RDCO reviewer) is withdrawn;
    - every other active assignment, with its unfinished seats, is `withdrawn`. That includes an office RDCO routed to that is still reviewing. Refusing would let RDCO's own routing block RDCO;
    - every open `DocumentRequest` is `withdrawn`, the decider's own included. A Decision ends the record, so nothing is left waiting on the document. This differs on purpose from Clear, which waits on its office's own request (§4 Amendment);
    - a withdrawn review round leaves the office's `RecordClearance` as it was: a clearance records completed rounds only (§4 Amendment).
- **Why, recorded.** `RecordAssignment.closed_by_decision`, `ReviewerSeat.closed_by_decision` and `DocumentRequest.closed_by_decision` (nullable FKs to the decider's `Review`; `reviews/0012`, `reviews/0013` and `documents/0011`) are "the decision as the reason" ADR-021 §12 and ADR-022 §3 ask for. The seat's link was added after code review, so the tracker can tell a seat the Decision withdrew from one a coordinator withdrew earlier. A request its own party withdrew still records no reason (ADR-022 §4).
    - *Rejected:* a free-text reason on `DocumentRequest` only. It duplicates the `Review`, and seats and assignments would still have none.
    - *Rejected:* matching closures to the decision by timestamp. Nothing here is tagged from timestamps (§5 Amendment).
- **The tracker keeps the history.** A party row closed by a Decision carries `withdrawn_by_decision` ("RDCO published the record"), an outcome every reader sees. The seats the Decision withdrew are listed, to readers of the review only (`may_read_review`). A seat a coordinator withdrew stays hidden, as before, even on an assignment a Decision later closed. The RDCO row reads *Not required* on a record an Adviser published, as it did while the record was `in_review`.
- **How readers see the outcome.** `workflow_state_label` reads **Archived** for a rejected record, and **Unlisted** for a Thesis/Research or Project at `completed`. A Proposal at `completed` keeps its old name: there `completed` was the retired *complete* act.
- **Nothing opens work behind a Decision.** `decide()` locks the record and every active assignment. A claim or *Add reviewer* locks its assignment, and routing, a revision request and now a document request lock the record. A document request whose party's turn a Decision closed meanwhile is refused (403), never left open on a decided record.
- **Keep unlisted is terminal for now.** Publishing an unlisted record later would be its own act, and its own ticket, when RDCO first needs it. The dialog says so.
- **Notifications.** The owners hear once; a reject carries its reason, and a withdrawn document request is mentioned there. Each reviewer whose open seat the Decision withdrew hears that their review is closed. Nobody else is told.
- **Not audited** in IR-270: no `AuditEvent` type is a workflow event. IR-483 tracks the gap.

### 4. Office ≠ reviewer: assignments have seats

A party's `RecordAssignment` says **"this office has the record"**. A new row, the **seat**, says **"this person is reviewing it for that office"**.

```
NEW  ReviewerSeat   assignment (FK RecordAssignment), reviewer (FK User),
                    state ∈ assigned | in_review | done | withdrawn,
                    source ∈ entry | claimed | assigned | nominated | added,
                    assigned_by, assigned_at, opened_at, done_at
                    at most one non-withdrawn seat per (assignment, reviewer)
```

**How a seat is created, by party:**

| Party | How a seat is created |
|---|---|
| **Adviser** | Automatically for `record.adviser` when the record is submitted (`source=entry`). |
| **ITSO / IERC / KTTO / RDCO** | A routed record lands in the office's **pool**, as an active assignment with no seat. Then one of: a member of that office **claims** it; an **office coordinator** **assigns** a member; or the router had **nominated** a member when routing. |

**Who counts as an office member, and who is a coordinator.** A member is a user whose role staffs that party, as today. A coordinator is a member with `User.is_office_coordinator = true`, granted by a system administrator. Coordinators may assign, reassign and withdraw seats **within their own office only**.

**Adding a reviewer.** A seat holder may **add a reviewer** from their *own* office (`source=added`). That is a different act from **routing to another office**, and the UI keeps them as two separate actions. There is never one ambiguous "Reroute" button.

**When an office's assignment completes:** it has at least one seat, every non-withdrawn seat is `done`, and that office has no open `ResubmissionRequest`. The office's `RecordClearance` then carries its finding. Each seat's verdict stays its own `Review` row.

**Opening a review** moves a seat from `assigned` to `in_review` and stamps `opened_at`. This is the GitHub-style "start review" moment the queue tabs (§9) and the timeline (§7) show. It also gives IR-144 a real start time for time-on-task.

**Routing graph.** `route()` is unchanged from ADR-021 §6 except for its targets:

| From | May route to |
|---|---|
| `adviser` (on accept) | `itso`, `ierc`, `ktto` |
| `itso` / `ierc` / `ktto` | the other two offices |
| `rdco` | `itso`, `ierc`, `ktto` |

Nothing routes to `adviser` or `rdco`. Routing to an office that already has an active assignment opens nothing new. With a nomination, it adds a seat. **An existing `cleared` clearance is never reset by routing** (ADR-021 §6, kept).

**Amendment, 2026-10-08 (project lead, IR-269): an office's result, and when it may finish.** Settled in a design grilling.

- **A review round** is one office's assignment, from routing until it completes. An office routed the same record again starts a new round.
- **The latest completed round wins, in both directions.** While a new round runs, the earlier `cleared` or `not_cleared` stands, and routing never resets it. When the round completes, its outcome replaces the clearance: `not_cleared` if any seat in *that* round recorded a finding, `cleared` otherwise.
    - *Rejected:* making a first clearance permanent. A finding from a second look would then never reach RDCO.
    - *Rejected:* refusing to route to an office that already finished. That contradicts the routing graph above.
- **The clearance row records the office's outcome only.** Each seat's verdict, and its reason, is that seat's own `Review`.
- **An office cannot finish while its own `DocumentRequest` is open.** Both Clear and Record finding are refused until that office withdraws the request or it is settled. A record must never read "awaiting document" after the office that asked has finished. This narrows the completion rule above; it adds no state.
- **Clear and Record finding need an opened seat.** A seat still `assigned` is refused, so `opened_at` is always set for time-on-task.
- **The hand-back (§3) fires whenever the last specialist office completes.** That includes completion by a coordinator withdrawing the last unfinished seat. If RDCO already holds the record, nothing new opens. An office whose seats were *all* withdrawn has not completed: it returns to its pool.

### 5. Versions

```
NEW  RecordVersion   record, number (1, 2, 3…), manuscript (FK RecordUpload),
                     created_by, created_at,
                     cause ∈ submission | revision
                     unique (record, number)
EXT  Review          + version (FK RecordVersion, nullable for rows written before this)
```

- **v1 is written when the record is first submitted.** Each resubmission writes the next version and resolves every open `ResubmissionRequest` (ADR-021 §11).
- **A version is a snapshot of what was under review, not a file slot.** `RecordUpload.version` keeps numbering files. `RecordVersion` points at the manuscript upload that was current at that moment.
- **What "changed" means.** ADR-021 §11 counts a metadata-only revision as a change. Such a revision writes a version whose `manuscript` is the same upload as the version before it. The version is still recorded, because a reviewer asked for it.
- **Clearance-aware resubmission is unchanged**, and this is the thesis contribution:
  - Only the parties that requested the revision have their clearance reset (under `CLEARANCE_AWARE`), and only their seats return to `in_review`.
  - Every other party's `cleared` clearance and `done` seat survive.
  - If RDCO requests a revision, only RDCO re-reviews. An Adviser-stage revision returns to the Adviser alone.
- The Paper View's **version picker** opens that version's manuscript. The review timeline marks which version each review and comment was made against.

**Amendment, 2026-10-08 (project lead, IR-416): what a version points at, who sees it, and what writes one.** Settled in a design grilling.

- **The manuscript is not a `RecordUpload`.** It is `Record.abstract_file`, one file field replaced in place, with no history. The `manuscript (FK RecordUpload)` above, and "`RecordUpload.version` keeps numbering files" as a description of the manuscript, assumed otherwise. **`RecordVersion.manuscript` is a file field naming the stored manuscript file** current when the version was written. It is **nullable**, because the server has never refused a submission with no manuscript, and this ticket adds no such rule.
    - Each upload is stored under a fresh random name, so a later upload never touches a file an earlier version names. **No code may delete a manuscript file that a version still names**, and a test pins that.
    - *Rejected:* copying the file into version-owned storage. That doubles storage for no gain the shared name lacks.
    - *Rejected:* moving the manuscript into `RecordUpload` under a slot. It would rewrite the manuscript extraction, chunking, `/manuscript/`, `load_corpus` and the serializers for a field nobody needs moved.
- **The server locks the manuscript once a record is submitted.** A request that replaces `abstract_file` is refused (400, naming the status) unless the record is a `draft`, or a legacy `declined` until IR-274. IR-273 adds `awaiting_resubmission`. Staff are not exempt. Correcting a published paper's file would be a deliberate act of its own, not an edit. Other detail fields are the `edit_details` capability's concern, not this rule's.
- **One function writes every version**, called by:
    - the legacy `POST /records/<id>/submit/` (v1, `submission`);
    - `routing.enter_at_adviser()` (v1, `submission`);
    - the legacy `resubmit_record()` (the next version, `revision`);
    - IR-273's resubmission.

  So every record submitted from today on has an accurate history. IR-274 deletes the legacy call sites with the rest of the old pipeline.
- **A review records the latest version when it is written**, wherever it is written:
    - the legacy services;
    - Clear and Record finding (IR-269);
    - accept & route (IR-261).
- **Earlier versions are review material** and follow IR-479's rule, `may_read_review`. A participant gets the version list in the record payload, the picker, and `GET /records/<id>/versions/<n>/manuscript/`. Anyone else gets no list and a 404, and reads the current manuscript as before. Serving a version is audited as a `DOWNLOAD` carrying the version number.
- **The picker renders only when a record has two or more versions.** There is nothing to choose between with one.
- **Opening an earlier version** sets `?version=N` and shows "You are viewing vN of M · Back to current". Citation highlights are off while an earlier version is open, because their coordinates are the current manuscript's (ADR-031). Paper Chat says it answers about the current version. Earlier versions are not indexed.
- **The timeline** shows each version as its own entry ("v2 submitted"), and tags each review with `Review.version`. Nothing else is tagged from timestamps. A comment's version is IR-419's (`ReviewComment.version`).
- **Settled, built in IR-273:** a non-owner's "current" manuscript is the latest version's, and an owner sees their unsubmitted upload, labelled as such. Until then, the gap exists only while a legacy record is `declined`, when no reviewer is acting.

**Amendment, 2026-10-08 (project lead, IR-272): asking for a revision.** Settled in a design grilling.

- **Who asks.** A holder of an **opened** seat (`in_review`), as that seat's party, on a record on the new model. An unopened seat is refused with "Open the review first", as Clear and Record finding are (§4 *Amendment*). The reason is required and shown to the owner as plain text.
- **One open request per party, not per person.** A second reviewer from an office that already asked is refused and pointed at the existing request. Their point belongs in the review discussion (§7). This is ADR-022's "party, not person".
- **What an open request blocks.**
    - While **any** request is open, every *decision* is refused: accept & route today; accept & publish, keep unlisted, reject and the Proposal decisions when IR-270 and IR-271 build them, through the same predicate.
    - While an office's **own** request is open, every seat of that office is refused both Clear and Record finding. This mirrors the §4 *Amendment*'s document-request rule, and narrows the completion rule, which already waits on it.
    - **Other offices may still clear and record findings.** Their outcome then survives the new version, which is exactly what clearance-aware resubmission preserves.
    - Routing and document requests still work.
    - *Rejected:* refusing every Clear while any request is open, as the ticket first read. It splits `office_review` in two and refuses an outcome ADR-003 would preserve anyway.
- **"Changes requested" is derived, not stored.** A party with an open request is shown as *Changes requested*, and `RecordClearance` is left alone. Writing `declined` to it would overwrite an earlier completed review round's outcome while the office has not completed, and the Adviser and RDCO have no clearance row at all. IR-273's resubmission resets the requesting parties' clearances.
- **The version a request was made against** is its `Review`'s version. That `Review` is required and cannot be deleted from under the request, so no column is added.
- **Withdrawal.** Any seat holder of the requesting party may withdraw its open request. No reason is asked for. The owners are told, and the tracker keeps the request as `withdrawn`.
- **Notifications** go to every owner, and to nobody else. Reviewers see the *Waiting on author* badge (§9).

**Amendment, 2026-10-08 (IR-273): answering with a new version.** Built to the card and to the IR-416 hand-off above. The points the card left open were decided in the implementation and are **pending the project lead's review** on the IR-273 pull request.

- **The act.** `POST /records/<id>/new-version/`, by an **owner** only. A reviewer who can see the record gets a 403; anyone else gets a 404. It needs a record on the new model with at least one open request. It writes v(n+1) through the one writer, resolves **every** open request as `resubmitted`, and records `resubmission_count` and `last_resubmitted_at`, so `preserved` is derived exactly as on the legacy path.
- **What resets.** Under `CLEARANCE_AWARE`, only the requesting parties' clearance rows go back to pending. Under `RESTART_ALL`, every row does.
    - Seats are the same under both policies, which is the card's "the two policies differ only in which clearances reset". Every `done` seat on a requesting party's active assignment returns to `in_review`, so an office whose second reviewer asked re-reviews the new version in full. Nobody else's seat changes. *Superseded 2026-10-29 for `RESTART_ALL` by the IR-632 amendment below: every office whose clearance resets is reopened too. `CLEARANCE_AWARE` is unchanged.*
    - *Consequence, for review:* under `RESTART_ALL`, an office that had already completed keeps its completed assignment, and its pending clearance is re-cleared only if it is routed again. If the comparison arm should instead reopen those offices, that is a change to this rule. *That change is the IR-632 amendment below.*
- **What counts as a change** since the **newest** open request:
    - a manuscript other than the latest version's;
    - a supporting document an owner uploaded (`RecordUpload`);
    - a detail that actually changed. That is the new `Record.details_edited_at` (`records/0016`), stamped only when a PATCH changes a value, so saving identical details answers nothing.

  Otherwise the act is refused, naming who asked and what would count.
- **The manuscript lock** also opens while `awaiting_resubmission` (new model, a request open), **for an owner only**. Staff stay locked. The frontend offers the upload under a new capability key, `replace_manuscript`, added to §10's list.
- **Only an owner's edit counts as a change.** A staff member's details edit does not stamp `details_edited_at`: the revision is the owner's to make. *Superseded 2026-10-11 by the IR-507 amendment under §10: a staff member cannot edit a record's details at all, so every edit, and every stamp, is an owner's.*
- **Withdrawing the last open request puts the submitted manuscript back.** If the owner has uploaded a revised manuscript but not submitted it, and the last open request is withdrawn, no version can carry that upload. The stored manuscript is reset to the latest version's file. The upload's file stays in storage. Nothing is re-extracted, since the upload never was (next point).
- **What Ask IRIS answers from (settled with the project lead, 2026-10-08).** An owner's revised manuscript on the new model is **not extracted on upload**. It is extracted when its version is submitted, by `submit_new_version`. A metadata-only version re-extracts nothing. So the active chunk set, which is what Ask IRIS, Paper Chat and the degraded full-text path read, is always the **latest submitted version's manuscript**, the same file reviewers are served.
    - The fix is in the extraction *trigger* (`versions.manuscript_awaits_submission`, called where an upload queues extraction). `apps/ai/` is unchanged. The AI pipeline now relies on this invariant without owning it.
    - The owner's reader says that Ask IRIS answers about the submitted version until they submit. Indexing the revision separately for the owner was *rejected*: a second chunk set and owner-scoped retrieval are AI-pipeline work for little gain.
    - The legacy `declined` path keeps extracting on upload. No reviewer is acting on a declined record, and IR-274 deletes the path.
    - *Accepted:* for the extraction latency after a submission, Paper Chat may still quote the previous version. That is the same window every upload has.
- **Which manuscript is current.** Between the owner's upload and their new version, `/manuscript/` serves everyone but an owner the latest version's file. An owner reads their own upload, and record detail's `manuscript_unsubmitted` labels it. The owner's version picker then offers the latest submitted version too, as `?version=N`.
- **Notifications** go to the open seat holders of the requesting parties, in-app, and to nobody else. *Under `RESTART_ALL`, also to the reopened offices' seat holders: IR-632 amendment below.*

**Amendment, 2026-10-29 (IR-632): under `RESTART_ALL`, every office whose clearance resets reviews the new version.** Settled in a design grilling with a team member, every recommendation accepted. **Pending the adviser's review.** Found by the 28 Oct audit: as built above, `RESTART_ALL` reset an office's clearance row but left its reviewer `done`, so nobody reviewed the new version for it. The two arms then differed only in a label, which is the arithmetic identity [ADR-004](004-restart-all-comparison-mode.md) rejects: *"the point of the experiment is that participants actually perform the repeated reviews."*

`CLEARANCE_AWARE`, the production default, does not change. Under `RESTART_ALL`:

- **Who reopens.** Every party whose clearance the version resets, which under `RESTART_ALL` is every clearance office with a row. The Adviser and RDCO have no clearance row, so they reopen only when they are the requesting party, exactly as under `CLEARANCE_AWARE`.
    - *Rejected:* reopening the Adviser and RDCO as well. ADR-004 defines the control as resetting every *clearance*, and making the control stricter than that would inflate the effect being measured.
- **How.** The reopened office's **same seats** go back: `done` → `in_review`, and its assignment back to active. This is the mechanism the requesting party already gets, so the same reviewer reviews the new version.
    - *Rejected:* a fresh assignment that anyone in the pool can pick up. That adds a pick-up step `CLEARANCE_AWARE` never has, which would be a second difference between the arms.
- **When.** Reopened offices review **in parallel** with the requesting party. ADR-004's "route to the first clearance stage for the record type" predates this ADR's parallel office pools, and is superseded by them. Replaying stages would make the control slower for a routing reason, not a re-review reason.
- **Only finished work reopens.** A seat still `in_review` or not yet opened is left alone. That office has nothing to redo, and it behaves the same in both arms.
- **Notifications.** The reopened offices' seat holders get the same new-version notification as the requesting party's, so no facilitator prompt is needed in one arm only.
- **The record.** `rereview_parties` in the resubmission audit event names the reopened offices as well as the requesting ones, so the analysis export sees who reviewed again. Nothing that is preserved under `CLEARANCE_AWARE` changes.

The "two policies differ only in which clearances reset" rule above becomes **the two policies differ only in which offices reset and review again**. `test_the_policies_differ_only_in_which_clearances_reset` pinned the old rule, and is rewritten on purpose to pin this one.

**Amendment, 2026-11-04 (Hermoine Zozobrado, design session; Accepted): a Version keeps its text and its documents.** [ADR-058](058-each-version-keeps-its-text-and-its-files.md) owns this. In short:

- Each manuscript-changing Version keeps its own extraction for the Record's life, and only the latest submitted one is chunked for AI.
- Each Version names the file that was current in every upload slot. A document uploaded between Versions joins the current one.
- No file a Version names can be deleted.

"`RecordUpload.version` keeps numbering files" above still holds. A Version now also points at the uploads.

### 6. Lineage: an accepted Proposal continues as a new record

```
EXT  Record  + derived_from (FK Record, nullable, unique)
```

- **Continue as Thesis / Continue as Project** is available to an owner of an `approved` Proposal. It creates a new `draft` record of the chosen type with `derived_from` set to the Proposal. It pre-fills title, abstract, keywords, classification, owners and Adviser, all editable. The owner then uploads the full manuscript and submits it, and the new record enters with its Adviser (§1) as any other record does.
- **The Proposal is never mutated.** Its versions, reviews and discussion stay on it.
- **The two records point at each other.** The Thesis shows *"Developed from Proposal #123 — View proposal"*. The Proposal shows *"Continued as Thesis #456"*.
- **One continuation per Proposal.** That is what `unique` enforces. *Confirmed at acceptance. A Proposal that genuinely splits into two outputs would need the constraint lifted, and nothing else would change.*
  - *Amendment, 2026-12-08 (IR-1389), decided by Hermoine Zozobrado on 2026-12-08.* **One *live* continuation.** `record_one_continuation` now holds only among records that are not deleted, so deleting a continuation that was never submitted lets the Proposal be continued again. Before, the deleted draft held the Proposal's one continuation for good, and the Continue buttons never came back. **While the continuation is an unsubmitted draft, the Proposal offers no Continue buttons:** the owner who started it sees *Resume your … draft*, which opens it in Publish, and the other owners, who cannot open someone else's draft (ADR-009 decision 6), see *"<name> started a … draft from this proposal"*. Once it is submitted, *"Continued as …"* shows as before. Record detail and `/records/mine/` carry this as `continuation_draft`.
- **Direct submission still exists.** A Thesis or Project can be submitted with no Proposal behind it. It then has no origin, and nothing else differs.

### 7. Two discussions, never mixed

| | Review discussion | Public discussion |
|---|---|---|
| **Model** | `ReviewComment` (record, author, body, version, reply_to, created_at, edited_at) | `PublicComment` (record, author, body, reply_to, created_at, hidden_by, hidden_at) |
| **Who reads and writes** | The record's owners, plus every user who has ever held a seat on it. *Reads widened to `may_read_review` by the IR-419 amendment under §10; writes unchanged.* | Any signed-in user |
| **On which records** | Every submitted record | `published` records and Discoverable Proposals (§8) only |
| **Shown as** | One **timeline** interleaving comments, versions, seat openings, reviews and findings, routing, document requests, and resubmission requests and their resolution. The shape of a GitHub pull request. | A flat thread under the paper |

- **The author takes part in the review discussion.** It is their pull request. *Confirmed at acceptance. If an office later needs notes the author must not see, that is a third, reviewer-only channel, not a visibility flag on this one.*
- **The timeline is derived** from the rows that already exist plus `ReviewComment`, the same way the tracker is (ADR-021 §14). Nothing is duplicated into an event table.
- **Public comments are moderated by hiding, not by deleting.** Owners and system administrators can hide a comment.

**Amendment, proposed 2026-10-30, accepted 2026-10-31 (IR-679): the Conversation tab.** Accepted by **Lee Jasmin Adolfo** (project lead), who instructed "resolve conflicted prs and merge" after the implementation and proposal were prepared for review. The acceptance is also recorded on [PR #363](https://github.com/moisturicer/IRIS/pull/363).

The review discussion remains one record-level timeline, with the same readers, writers and version tags. In Review mode it becomes the **Conversation** tab of the review pane. The timeline is followed by the server-authored **Readiness** panel and the record comment box. Changes and Threads are later phases and their tabs are absent until implemented. This adds no anchored threads, pending review submissions or new discussion channel. The author's existing surfaces remain unchanged. The regions and Readiness contract are specified in the amendment under §10.

**Amendment, 2026-10-31 (project lead, IR-689; spec IR-420): the public thread is "Comments", and who may remove a comment changes.** Accepted by Lee Jasmin Adolfo on 2026-10-31, as relayed by Hermoine Zozobrado. It replaces the public-discussion column above where they differ; the review discussion is unchanged.

- **Name.** The interface calls the public thread **Comments** ("Comments (n)"). `CONTEXT.md` defines Comment, Comment report and Review discussion.
- **Where.** Published papers only. Discoverable Proposals never get comments (see the §8 amendment). A paper that stops being public takes its comments with it; nothing is deleted.
- **Thread.** Flat and oldest first. A reply carries `reply_to` and is shown in time order with an "In reply to" link, never nested. Plain text up to 2,000 characters, links not clickable, rate-limited. The writer's name, the date, and an **Author** badge when the writer owns the paper; no other role is shown.
- **Edit and delete: the writer only.** An edit sets an edit time and shows "edited"; earlier wording is not kept. Deleting shows **"[deleted]"**. The paper's owners **cannot** hide or delete others' comments, which replaces "Owners … can hide a comment" above.
- **Removal: RDCO or a system administrator,** on any comment, always with a reason. It shows **"[removed]"**, and the writer gets an in-app notice with the reason. This replaces hiding by system administrators.
- **What a deleted or removed comment leaves.** With replies, its marker stays in place with no name and no text; without replies, it disappears. Neither can be undone. The text is kept and never shown to anyone, so a report about it can still be checked. The model therefore gains an edit time and the kind of deletion, in place of `hidden_by` and `hidden_at`.
- **Reports.** Any reader may report someone else's comment once, with a reason (spam, harassment, off-topic, or other with a note); the report keeps a copy of the text as it was. Reports go to RDCO alone, through a Reported comments queue where RDCO removes with a reason or dismisses; RDCO is notified on a comment's first report. The reporter sees a brief "Comment reported" and nothing more. **The writer never learns of a report**, only of a removal.
- **Notifications,** in-app only: the paper's owners on each new comment, a writer when someone replies, a writer when their comment is removed, RDCO on a first report.
- Removals and dismissals are audited. Ask IRIS never reads comments.

**Build notes, 2026-11-10 (Hermoine Zozobrado, IR-690 design session; Accepted).** Transcribed by an agent.

1. **A deleted comment that is part of a conversation keeps its marker.** It has a reply, deleted or not, or it is itself a reply. Only a standalone comment with no replies disappears. This replaces "without replies, it disappears" above for a reply: Ana comments, Ben replies, both delete, and both show "[deleted]".
2. **The paper's owners hear of each new top-level comment, not of replies.** A reply tells only the writer of the comment it answers. Nobody is told about their own comment.
3. **Nothing offers reporting until reports exist** (IR-691). Until then, `can_report` is false on every comment.
4. **Posting has its own request budget**, 10 a minute and 200 a day per person, set by `API_THROTTLE_COMMENT_BURST` and `API_THROTTLE_COMMENT`. Reading, editing and deleting spend nothing.

**Choices made while building IR-690, confirmed 2026-11-10 by Hermoine Zozobrado (Accepted).** An agent proposed them while building, outside the design session, and she confirmed each one as written. Transcribed by an agent.

- *Who sees what.* A paper that is not published answers the same 404 as a missing paper, to its owners too. A reply may answer a reply; the thread stays flat.
- *A deleted account.* Its comments stay, shown as "Former user", like a Call's poster. Its personal-data export lists the comments it wrote: a deleted or removed one without its text, since no response carries that text.

**Build decisions for reports and removal, 2026-11-15 (Hermoine Zozobrado; Accepted; IR-691, IR-693).** Asked before building and answered; transcribed by an agent. The first replaces "Reports go to RDCO alone" in the amendment above, which the tickets already contradicted.

1. **RDCO and the System Admin share the Reported comments queue**, one page at `/moderation/comments`, each reaching it from their own sidebar section. Only RDCO is notified of a comment's first report; the notice settles when its reports are handled (ADR-069).
2. **Either removes any comment from the paper too.** A comment's menu offers *Remove* (reason required) to RDCO and the System Admin on every comment still standing, reported or not, besides *Remove* in the queue.
3. **A writer's own delete closes its open reports**: nothing is left to judge. **An edit changes nothing**: the report keeps the text as reported and the queue shows both wordings.
4. **Reporting spends the posting budget** (`public_comment_burst`, `public_comment`), and **the sidebar counts the queue** beside *Reported comments*, as it does RDCO's other queues (IR-1138).

Found in code review the same day and settled by the agent within the amendment's words, open for the owner to change: "first report" is read as the first *open* report, so a comment reported again after its reports were dismissed is announced again, being back in the queue; the notice has no sender, because a notice shows its sender to everyone it reaches and a report never names its reader; and the queue, its count and both acts cover only comments on a paper the moderator may read that is public now, by "a paper that stops being public takes its comments with it".

**Amendment, 2026-11-04 (Hermoine Zozobrado, design session; Accepted): review threads.** This replaces the IR-679 note's "Changes and Threads are later phases" and the review-workspace roadmap's Phases 3–5 (`../review_workspace_roadmap.md`). The review discussion keeps its readers and writers (`may_read_review` reads, participants write, IR-419). What follows is how a discussion becomes a review.

**IRIS never edits the manuscript.** "Like Google Docs" means comments on a passage, suggested wording, replies and resolving. A revision is always a new PDF the author makes elsewhere, submitted as a Version. *Rejected: editing in the browser.* It would turn the manuscript from a PDF into stored text, against extraction (ADR-056), chunking (ADR-013) and citation anchors (ADR-031), and it would need a document model nobody has budgeted.

**Threads.**

- **A thread** is a comment and its replies. It is either **anchored** to a passage of one Version or **general** (the whole record, as every `ReviewComment` is today).
- **An anchor** records the Version, the page, the quoted text, the text around it and its regions in ADR-031's page-fraction format, so the passage can be found again in a later Version. Selecting text in the reader or in the Changes tab offers *Comment* (key **C**).
- **A thread belongs to its writer's party, not the person**, as a document request does (ADR-022). If its writer's Seat is withdrawn or they leave, it stays the party's, and the party's current Seat holders own it.
- **Existing `ReviewComment` rows become general threads** with severity *Suggestion*, so no history blocks anything. Nothing is rewritten.

**Severity: *Must fix* or *Suggestion*.**

- Every thread a reviewer opens has one, chosen in the composer. It defaults to *Must fix* in a review finished with *Request revision*, and to *Suggestion* otherwise. The author's own threads and replies carry none.
- Its party may change it. Each change is recorded in the timeline with the person and the time.

**Draft comments and finishing a review.**

- **A reviewer's threads start as drafts**, seen only by their writer (*"Only you see these until you finish"*). **Finish review** sends them together with a summary and a verdict. Each person gets **one notification per finished review**, not one per comment.
- **Replies post immediately** and are never held.
- **The verdicts** are *Comment only* plus the acts the viewer's capabilities already offer: *Request revision*, *Accept & send to RDCO* (Adviser), *Clear* and *Record a finding* (offices), and RDCO's Decision. Each is still checked by the service that owns it (`revisions`, `routing`, `office_review`, `decisions`). Finishing a review grants no new authority.
- **Comment only is a recorded review round.** It writes a timeline and audit entry (*"The Adviser reviewed v3: 3 comments, no decision"*), changes no Clearance, keeps the Seat open and reads as no outcome everywhere a `Review` status is read.

**Resolving.**

- **Anyone who may write in the discussion may resolve or reopen a thread**, except that **an owner can't resolve a thread a reviewer opened**.
- **An owner answers a reviewer's thread instead:** *Addressed*, saying where, *Declined* with a required reason, or a reply. *Addressed* doesn't resolve it. A reviewer checks the change and resolves it.
- Resolving and reopening are recorded in the timeline and audited. A resolved thread stays visible under the Resolved filter.

**What an open *Must fix* blocks.**

- **The owner's next Version.** *Submit vN* is refused until every open *Must fix* thread from the Revision requests it answers has an *Addressed* or *Declined* answer.
- **Its own party's approval.** While its party has an open *Must fix* thread, a Seat holder can't take *Accept & send to RDCO* (Adviser) or *Clear* (an office). They must resolve each one, or change it to *Suggestion*, which is recorded. *Request revision*, *Record a finding* and *Reject* aren't blocked, because none of them approves.
    - *Amended 2026-11-19 (IR-1226):* *Record a finding* is held like *Clear*, by the office's own open *Must fix* threads and by a *Must fix* draft sent with it. A finding ends the seat as *Clear* does (§10 Amendment 2026-11-19), so no reviewer finishes their part with a *Must fix* of their own left open. While the seat is open they can still resolve the thread, change it to *Suggestion*, or edit it. *Request revision* and *Reject* stay unblocked.
- **RDCO's Decision is not blocked, and it answers for open threads** (ADR-047 §5). When *Must fix* threads are open, the Decision dialog lists them and requires one reason. Deciding closes them as *"Closed by RDCO's Decision"*, with the reason, linked to the Decision the same way `closed_by_decision` links Seats and requests.
- **A *Suggestion* never blocks anything.**
- **The open threads are listed in three places:** the Threads tab's count (*"2 must fix · 5 suggestions"*), the Readiness panel (a new `open_thread` item, `blocker` exactly where one of the blocks above applies, `info` otherwise), and the Finish and Decision dialogs.

**Outdated threads.** When a Version is submitted, IRIS looks for each open anchored thread's passage in the new Version's text (ADR-058):

- **Found and unchanged:** the anchor moves to it.
- **Found and changed:** the thread is **Outdated**, shown against its original Version, with the new passage beside it.
- **Not found:** Outdated, *passage removed*.

Moving an anchor never resolves a thread, and a removed passage still needs resolving.

**Suggested wording.** A reviewer's thread may carry replacement text. The owner accepts or declines it, and declining needs a reason. **Accepting is a promise**, because IRIS can't apply it to the PDF. When the next Version arrives, the comparison checks whether the text appears and shows *found on p. N* or *not found* (ADR-058 §3). That is a hint. The reviewer still resolves the thread.

**The response to reviewers.** Submitting a Version asks the owner to answer each open thread from the Revision requests it answers. IRIS assembles the answers into a letter attached to that Version (*"Addressed in …" / "Declined: …"*), and every reopened reviewer is shown it first.

**Conveniences.**

- **Viewed:** a reviewer may mark a section of a comparison viewed. A later Version that changes the section clears the mark. It is stored per person and per Version, seen by nobody else, and decides nothing.
- **Saved replies:** a reviewer keeps their own reusable texts and inserts one into a comment. It is private to them and inserts text only.
- **@mentions:** a comment may mention a person **only if `may_read_review` admits them for the record**. Anyone else is refused, so a mention never grants access. The person mentioned gets one notification. A mention in a draft is sent when the review is finished.

**Who reads it.** Threads, drafts (their writer only), answers, the response letter, Viewed marks and mentions are review content under `may_read_review`. They never reach Discover, Ask IRIS or public Comments.

**When it goes live.** It is built and live **before** ADR-004's evaluation runs, so both arms run with it. *Rejected: an on/off setting to hold it back.* Nothing is being evaluated yet, so a setting would add a second behaviour to test and nothing more. If evaluation data collection had begun first, its runs would have to be repeated on the new system.

**Correction, 2026-11-06 (Hermoine Zozobrado, IR-874 design session): which threads hold a Version, and every Decision closes threads.** Transcribed by an agent. Where this note and the amendment above differ, this note wins; the amendment's text is kept.

- **"From the Revision requests it answers" means "of the parties that asked".** *Submit vN* is refused until every open *Must fix* thread **owned by a party with an open Revision request** has an *Addressed* or *Declined* answer. No thread is linked to a request: a *Must fix* the party wrote in an earlier *Comment only* round counts too, and another party's open *Must fix* never holds the Version, which keeps clearance-aware resubmission (ADR-003) intact.
- **Every Decision closes the open threads, not RDCO's alone.** The Adviser's *Reject*, and its *Accept* or *Reject* of a Proposal, close them the same way, linked by `closed_by_decision`, so no thread stays open on a record whose review has ended.
- **The reason is the Decision's own comment.** It is required for every outcome while a *Must fix* thread is open (*Reject* already required it), and each thread closes with it. There is no second reason field.
- **The Adviser accepting a Proposal is an approval,** so the Adviser's own open *Must fix* blocks it, as it blocks *Accept & send to RDCO*. *Reject* stays unblocked.
- **An approval that would send one of its own *Must fix* drafts is refused** by *Finish review*: the thread would block that approval as soon as it was sent.
- **A verdict's own notification is the one notification, and it counts the comments.** *Finish review* adds no notice to a verdict; the verdict's notice ends "The review came with 3 comments." *Comment only*, which has no service of its own, sends a new one to the owners and the other open Seat holders. So does an office reviewer's *Clear* or finding that doesn't complete the office: a single reviewer's verdict is still not announced (§4), so that notice says only that comments were sent.

**Note, 2026-11-06 (Hermoine Zozobrado, IR-875 design session): how the screen offers threads.** Transcribed by an agent. It settles four things the amendment above left to the interface; where it differs from the prototype, it wins.

- **One way to finish.** Where `finish_review` is granted, the reviewer's footer offers a single *Finish review…* in place of the separate verdict buttons (*Accept & send to RDCO*, *Clear*, *Record a finding*, *Request Revision*, the Decisions, *Reject*). Those endpoints never send drafts, so a reviewer who used one would leave their comments hidden. Its dialog lists *Comment only* and each granted verdict; a held one is disabled and says why, in the server's words. *Accept & send to RDCO* goes on to the existing routing dialog, which finishes the review with the chosen offices. *Request documents* and *Withdraw revision request* stay in the footer, since they are not verdicts. Where `finish_review` is not granted, the bar is unchanged. *Rejected: keeping each verdict button and rewiring it through `finish-review/`.* That leaves two places to finish a review, and the ticket's dialog would not list every verdict with its reason.
- **Owners get the Threads tab too.** The author's Review pane has *Conversation* and *Threads*, with the same thread list and the paper's pins. An owner's controls come from each thread's `can_*` flags, as everyone's do. This widens the 2026-11-04 §10 amendment's "the author's existing view is unchanged", because threads are new review content the owner must answer. *Rejected: answering inline in the timeline.* It would draw threads a second way, with no filters.
- **The keyboard reaches a passage through find.** A text layer can't be selected without a pointer, unless the browser has caret browsing. So when nothing is selected, *Comment* (and **C**) anchors to find's current match. A general thread can always be written from the Threads tab.
- **Narrow, Review starts on the paper.** Below 900px the review pane is still a drawer over the paper, but it starts closed, so the threads' pins are in view. It opens from *Open review pane*, a pin, *Comment* or a Readiness link. Added after hand testing on #595: an open drawer hid every pin until the reviewer pressed *Back to paper*.
- **The composer preselects *Suggestion*.** This is a deviation from "defaults to *Must fix* in a review finished with *Request revision*" above. The composer comes before the verdict is known, and the backend's default is *Suggestion*. The reviewer chooses *Must fix* there, or changes a draft's severity before finishing. *Rejected:* leaving severity unset until *Finish review* sets it by verdict. That is a client-only state, and it costs a call per draft.

**Amendment, 2026-11-21 (IR-1254; decided by Hermoine Zozobrado, accepted when its pull request merges): *Request documents* is the Documents tab's.** Transcribed by an agent. It changes one clause of the note above: of the two acts that "stay in the footer, since they are not verdicts", only *Withdraw revision request* stays. *Request documents* leaves the footer and its *More review actions* menu, and is offered only on the Review pane's Documents tab. That tab is where a reviewer lands, and it already holds the requests that act makes (*Documents you requested*: Accept, Reject, Withdraw), so everything about a paper's documents is in one place. The Documents tab offers it to exactly the viewers the footer did: those the server names a party for (`can_request_document`). *Rejected: keeping both.* The two opened the same dialog, on the same screen, for every reviewer who opened Review. *Rejected: keeping only the footer's.* On the tab about documents, the act would sit behind ⋯.

**Amendment, 2026-11-24 (IR-1322; decided by Hermoine Zozobrado, accepted when its pull request merges): *Request changes*.** Transcribed by an agent. The *Request revision* verdict is shown as *Request changes*, and may ask for documents in the same act, or for documents alone. Its value, capability and service are unchanged. [ADR-022](022-explicit-document-requests.md) Amendment 8 holds the decision and its reasons.

**Amendment, 2026-11-24 (IR-1325; decided by Hermoine Zozobrado; Proposed until its pull request merges after review): document requests go with *Finish review*.** Transcribed by an agent. A reviewer asks for documents only in the Documents tab. Each request waits as their draft and goes out with their *Finish review*, alongside their draft comments. *Request changes* and *Comment only* send the drafts. Every other verdict is refused while any wait. *Request changes* no longer carries documents and always asks for a new version. [ADR-022](022-explicit-document-requests.md) Amendment 9 holds the decision and its reasons.

**Build notes, 2026-11-09 (Hermoine Zozobrado, IR-876 design session; Accepted): Outdated threads, suggested wording and the response to reviewers.** Transcribed by an agent. They settle what the amendment above left open.

1. **The original anchor never moves.** "The anchor moves to it" is stored as a place per later Version (`ThreadPlace`): found, changed or removed, with that Version's page, regions and text. The thread's own anchor stays the passage it was written on, so an Outdated thread can still show its original Version. *Rejected: overwriting the anchor.* It loses where the comment was made, and an Outdated thread needs the original anyway.
2. **A thread follows its newest passage, and Outdated stays.** Each Version is searched for the text the thread had in the Version before it: the quote while it has only been found, the edited passage once it has changed. The first *changed* or *removed* place makes it Outdated from that Version until someone resolves it, so it never flips back. A removed passage is followed no further. *Rejected:* searching only threads that were found (a reviewer couldn't see where an Outdated comment sits now), and searching the original quote every time (a thread could flip between Outdated and found).
3. **Changed or removed comes from the comparison.** Found is the comparison's `appears_in`. Otherwise, a passage the comparison pairs as *changed* gives the new text, and anything else is *removed*. The two readings are the comparison's own pair (ADR-058 §3 as amended), so one reader reads both and a thread never disagrees with the Changes tab.
4. **When.** A Version's text is read in the background, so placing runs after each reading and after each submission (a metadata-only Version shares its reading, so nothing is read for it). It does nothing until both readings exist and writes each place once. Until then a thread shows as it did.
5. **Suggested wording is fixed once sent.** A reviewer adds it to an anchored thread and may change it while the thread is a draft. After that, a change is a reply, so the owner always answers the wording they read. *Rejected: editable until answered.* The owner might accept wording other than what they read.
6. **Accepting the wording is the *Addressed* answer.** Its note defaults to *"Accepted the suggested wording."* Declining it is *Declined*, with its reason. So the Version's block and the letter read one answer per thread. *Rejected: a separate accept-or-decline.* It means two answers per thread to explain and to check. The *found on p. N* hint is computed for every thread that carries wording, and shown once it is accepted.
7. **The letter is frozen at submission and read whole.** It is assembled from the open, sent threads of the parties with an open Revision request (§7's 2026-11-06 correction), *Must fix* first. A thread with no answer reads *No answer given*. It is attached to the new Version (`ResponseLetter`) and never changes afterwards. Everyone the review admits reads all of it, their own party's part first. *Rejected:* leaving unanswered *Suggestion* threads out (a reviewer couldn't tell which were ignored), and showing each reviewer only their own party's part (two views of one letter, and the Adviser and RDCO need all of it).

**Build notes, 2026-11-10 (Hermoine Zozobrado, IR-877 design session; Accepted): the Conveniences.** Transcribed by an agent. They settle what *Conveniences* above left open.

1. **A Viewed mark follows its text, not its Version.** A section reads Viewed in any comparison of this paper where its text is exactly what the person marked: the same `text_hash` (ADR-058 §3 as amended, point 7), whichever Version or reading it is in. So an unchanged section stays Viewed into later Versions, and one a later Version changes reads not viewed, which is what "clears the mark" means. Nothing is deleted to clear it. *Rejected: matching only within the same Version.* A v3→v4 comparison would start with nothing viewed, clearing unchanged sections too, which is more than this section asks.
2. **Anyone who reads the review may use Viewed marks, and anyone signed in keeps saved replies.** This widens "a reviewer" above. Both are private and decide nothing, and an owner comparing their own Versions or answering many threads gains from them as a reviewer does. A saved reply belongs to no record. *Rejected: reviewers only.* It is a role check to get wrong for no protection.
3. **A mention is a person picked beside the text, and an edit can add one.** The composer sends the people mentioned as a list beside the body. Someone newly added in an edit of a sent comment is notified once, and nobody is notified twice about one comment. Removing a name sends nothing and unsends nothing. Editing a draft notifies nobody until *Finish review*. *Rejected: mentions fixed at posting.* A wrong name could not be corrected.
4. **A finished review sends one mention notice per person.** Someone mentioned in several of its drafts gets one notice that counts them (*"Ana mentioned you in 3 comments on v3 of …"*), beside the verdict's own notice. A mention in a reply or an owner's thread, which post at once, is one notice for that comment. *Rejected:* one notice per comment (noisy, against "one notification per finished review"), and folding it into the verdict's notice (two message shapes, and an owner could miss being named).

**Choices made while building IR-877, confirmed 2026-11-10 by Hermoine Zozobrado (Accepted).** An agent proposed them while building, outside the design session, and she confirmed each one as written. Transcribed by an agent.

- *Saved replies.* A title of at most 60 characters, unique to its owner ignoring case, so the menu never shows two the same; at most 50 per person, a ceiling because each is stored and listed in full. Offered where a comment or reply is written or edited, not in an *Addressed* or *Declined* note, which is an answer.
- *Viewed marks.* A section with no text of its own (a chapter heading before its first subsection) has the hash of nothing, which every such section shares, so it is matched by its `key` as well; otherwise ticking one would tick them all. A section is marked on its later Version's side, or on the earlier side when the later Version removed it, and the server refuses any other side. Unticking removes every mark of that text on the paper, since any of them would keep it ticked. Ticking folds the section's changes away and adds *Viewed* to its row in *Changed sections*; it decides nothing else.
- *@mentions.* The picker offers the record's owners, anyone who ever held a seat, and the members of each party holding it now, each one `may_read_review` admits and with an active account, but never the writer. It is offered only to a writer; a pool member who reads the review but may not write in it is refused (403). A comment mentions at most 20 people. A refused name refuses the whole comment, in the same words whether or not that person exists. Mentioning yourself tells nobody. A draft's mentions are checked again at *Finish review*, and someone who has lost access by then is not told. An edit checks only the names it adds, so someone the comment already mentions who has since lost access never stops its author editing it. Changing only whom a comment mentions does not mark it edited. A mention counts as told when its notice is queued; a notice that fails to send is logged, not retried, as with every review notice. The person mentioned may export where they were mentioned (the paper and when they were told), never a draft's mention, and the mention is deleted with their account.

**Amendment, 2026-11-16 (IR-1194; Accepted by Lee Jasmin Adolfo, project lead, on behalf of the team): Conversation comments are discussion, and a reviewer posts a thread now or saves it as a draft.** Decided in a design session with an agent and transcribed by it. Where this amendment and the 2026-11-04 amendment above differ, this one wins; the earlier text is kept.

*Why.* Every top-level comment had become a thread, wherever it was typed. A reviewer holding an open Seat who commented in Conversation got an unsent draft, seen only by them and only in Threads, until a *Finish review* that RDCO could reach only through a decision button. Comments were lost that way, and a reviewer could not make a review item public without deciding.

1. **Two kinds of review comment** (`ReviewComment.kind`). A **discussion** is a Conversation comment: it posts at once, is never a draft, carries no severity, passage or suggested wording, is never resolved or answered, and never blocks or counts toward anything in this section. A **thread** is a review item and keeps everything the 2026-11-04 amendment gives it. A reply takes its parent's kind. Both stay review content under `may_read_review`, with the same writers. *Rejected: one kind, explained better.* The surprise was built into the model; a notice would not remove it.
2. **Existing rows.** A top-level comment becomes discussion when it has no passage, is not *Must fix*, was sent by no review round, has no answer and no recorded event, and is not a draft. Everything else stays a thread. This returns the pre-IR-874 comments that "become general threads" above, and the owners' plain comments, to Conversation, and leaves whatever someone acted on as a review item where it is.
3. **Who opens a thread.** A reviewer, on a passage or for the whole record (*New comment* in Threads; a *Must fix* need not have a passage). An owner, on a passage only; their general remarks are discussion. The server refuses an owner's general thread and a discussion with thread fields.
4. **A seated reviewer chooses, per thread: Post or Save as draft.** This replaces "A reviewer's threads start as drafts" above. *Post* sends the thread at once: it belongs to no review round, *Finish review* never sends it again, and the authors are told in-app ("RDCO posted a Must fix on p. 1"), which is the one exception to "one notification per finished review". *Save as draft* holds it for the next *Finish review*, as before. A writer may post one of their drafts on its own, with the same effect. *Rejected: no drafts at all.* It would lose the review round that *Comment only*, the response to reviewers and the thesis's resubmission model are built on.
5. **Sending the drafts is in reach.** While a reviewer has drafts, the footer offers **Send N comments**, which opens *Finish review* on *Comment only*, so sending them never requires choosing a verdict first.
6. **Conversation and Threads are two places, not two views.** Conversation shows discussion in full, with its replies; one line per finished review that sent threads ("Rita Cruz reviewed v2: 2 threads, 1 Must fix"); and one line per thread sent outside a review ("Sam Student commented on p. 18"), each linking to Threads. Thread bodies and their replies live only in Threads. *Rejected: showing each thread in both.* The same review said twice, in two shapes.
7. **The same controls in both.** A ⋯ menu with *Edit* on one's own comments and replies, mentions, saved replies and one level of replies, in Conversation and Threads alike.

**Amendment, 2026-11-18 (Hermoine Zozobrado, IR-1204 design session): a review thread on a supporting document.** Decided by Hermoine Zozobrado on 2026-11-17 and 2026-11-18, and transcribed by an agent. Where it differs from IR-1204's description, this amendment wins, and the ticket is updated to match.

*Why.* A reviewer reading the Documents tab (IR-1203) could say what is wrong with a document only in Conversation or in a manuscript thread, for example "the consent form isn't signed". It was neither a review item nor tied to the document, so it blocked nothing and was easy to miss.

*The rule:* a supporting document is reviewed the way the manuscript is. Its threads are threads in every respect except the two that need a passage of text.

1. **A thread may name a document upload.** That is one uploaded version of a document in one of the record's slots (`RecordUpload`, ADR-022), for example *Consent form, v1*.
    - It names the **whole document**, never a passage, so it works on a scan that has no text.
    - A thread names a manuscript passage, a document upload or neither, never two of them.
    - *Rejected: an office's own attachment* (`attach_file`, §10). The author cannot replace it, so a *Must fix* on it could never be fixed. An office raises it in Conversation.
2. **Everything else is a thread's.**
    - It has its severity, *Must fix* or *Suggestion*.
    - It is posted at once or saved as a draft for *Finish review* (IR-1194).
    - It belongs to its writer's party.
    - It has replies, mentions, saved replies and edits.
    - It is resolved and reopened.
    - The owner answers it with *Addressed*, saying how, or *Declined*, with a required reason. A reviewer checks the answer and resolves it.
3. **A reviewer opens it, and the author answers it.** Who may open one is the same as for a general thread (IR-1194 point 3). An owner does not open a document thread. An owner's question about a document is discussion, in Conversation.
4. **Who reads it is who reads the review** (`may_read_review`, IR-479), as for every thread.
    - Someone who reads the review but may not open the document still reads the thread. An example is an earlier Adviser, since documents are read by the current Adviser only (ADR-022 §Amendment 6).
    - *Corrected 2026-11-18 (IR-1226, under §10):* an earlier Adviser read the review only once the paper was published, since `visible_to` refuses them the record in review, and under IR-1226 they do not read it at all. The reader who may not open a document is now someone who reads the review as office staff, for example a removed office reviewer.
    - *Rejected: also requiring the document rule* (`may_read_record_documents`), as IR-1204's description first asked. Review content would then have two reading rules to keep in step, and a thread would vanish from a reviewer who lost document access mid-review.
5. **A newer upload does not move the thread.** When the author uploads a new version of that document, earlier threads stay on the upload they name and read **"from an earlier upload"**. Nothing is carried over to the new upload. There is no Outdated search (2026-11-04), because a document has no passage to look for.
6. **It blocks what a manuscript thread blocks** (§7's 2026-11-04 amendment as corrected on 2026-11-06).
    - **The owner's next Version.** *Submit vN* is refused until every open *Must fix* document thread owned by a party with an open Revision request has an *Addressed* or *Declined* answer, as manuscript threads are. A document is fixed by uploading a new version, but the answer is still what the reviewer reads with the Version.
    - **Its own party's approval.** *Accept & send to RDCO* or *Clear* is refused while the party has an open *Must fix* document thread.
    - **Counts.** It is counted wherever open threads are counted: the Threads tab, the Readiness panel's `open_thread` item, and the *Finish review* and Decision dialogs.
    - **A *Suggestion* blocks nothing.**
7. **The response to reviewers includes it.**
    - The answers to document threads go in the letter attached to the Version (2026-11-09 build note 7), each labelled with its document and upload, for example *"Consent form, v1"*.
    - This reverses IR-1204's description, which left document threads out of the letter.
    - *Rejected: answers shown only on the thread.* The author gives them to submit the Version, so a letter without them would not be the whole response.
8. **A Decision closes it**, as it closes every open thread, with the Decision's comment as its reason (2026-11-06).
9. **Opening it shows its document** in the review reader (IR-1203). The reader shows PDFs; PNG and JPG wait on IR-1203's image half.
10. **An upload with a thread is kept.** Nobody may delete it, staff included, so no thread loses the document it names. This joins the review history that already keeps an upload (`records.versions.deletion_refused_reason`: one a Version was submitted with, or one that answered a document request; ADR-058 §2, IR-872, IR-1201). Only a superuser in Django admin can remove it, as with those. *A default chosen in transcription, not discussed in the session:* the alternative, deleting the threads with the upload, would erase review content. This point can be overturned without reopening the rest.

**Amendment, 2026-11-28 (IR-1343; decided by Lee Jasmin Adolfo in a design session with an agent; Proposed until it is accepted and its pull request merges): a writer may retract a sent comment.** Transcribed by an agent. It changes what the review discussion does with a sent comment its writer no longer wants read. Where it differs from the "A sent comment stays in the discussion" refusal in `apps/reviews/comments.py`, this amendment wins once accepted. Until then the code is unchanged.

*Why.* A sent review comment could only be edited. Edit fixes wording. It does not fix a comment posted on the wrong paper or in the wrong place, or one its writer regrets or that exposes something it should not. An edit can empty the text, but the comment still stands, and its replies still answer it. Public Comments already let their writer delete (§7 amendment 2026-10-31). The review discussion had no equivalent.

1. **What may be retracted: discussion and replies, never a thread.** A Conversation comment (`kind = discussion`) and any reply may be retracted, including a reply inside a reviewer's thread. A top-level thread may not, whatever its severity, and neither may anything that hangs off it: its severity, its *Addressed* or *Declined* answer, its suggested wording, its resolution, or its closing by a Decision. Threads are what the review counts and blocks on (2026-11-04, 2026-11-06), and what the response to reviewers is built from (2026-11-09 build note 7). A reviewer who wants to withdraw a point already has *Suggestion* or *Resolve*, both recorded. *Rejected: threads too.* An author's answer would point at nothing, and the record would no longer show what the review asked for.
2. **Retracting leaves a placeholder.** The comment stays where it was in Conversation or in its thread and reads *"Comment removed by its writer"*, with the writer's name, their label (IR-1192: *Author* or their party) and the times it was posted and retracted. Its body, its mentions and its edit time are withheld from every reader in every response: the API, the tracker and the timeline. Replies under it stay and are unchanged. This differs on purpose from a deleted public Comment, which shows no name. A review has a small, known set of readers who already saw who wrote it, and a nameless gap in a review would read as tampering. *Rejected: erasing the row.* Replies would lose their parent, and the review would lose the record that something was said.
3. **One-way.** A retracted comment cannot be restored or edited. Its writer may write a new one. *Rejected: undo.* It means keeping the body restorable, plus an act and a control to explain, for a case a new comment already covers.
4. **Who and when: its writer, while they read the review.** Only the author retracts, at any time `may_read_review` admits them for the record: while the record is in review, after its review has ended, and after their Seat is done or withdrawn. That is wider than edit, which needs `may_discuss_review` (§10 amendment 2026-11-19), because the writer most likely to regret a comment may no longer write there. A writer who no longer reads the review cannot retract, since they cannot see the comment. *Rejected: only until someone replies.* A reply usually means the comment was read, and those are the cases that most need this.
5. **Mentions.** A retracted comment stops listing the people it mentioned. A notice already sent stays and opens to the placeholder. Notices never carry a comment's text (`apps/notifications/services.py`), so nothing about it remains in anyone's notifications. Retracting sends no notice.
6. **The text is kept and never shown.** As with a removed public Comment, the body stays on the row so a dispute can still be checked, and no response carries it. Retracting writes an audit event naming the comment and its record, never its text, as every review audit event does (`docs/evaluation/AUDIT_EXPORT.md`). The writer's personal-data export lists a retracted comment without its text, as it does a deleted public Comment.
7. **Only the writer retracts.** Removing someone else's review comment, by an office coordinator or the System Admin, as RDCO and the System Admin remove public Comments, is not part of this amendment. It is a separate decision.

### 8. Discover: research, and Discoverable Proposals

**Research** lists `published` Thesis/Research and Project records. It is unchanged, and `PUBLICLY_VISIBLE_STATUSES = (PUBLISHED,)` stays.

**Proposals** is a separate section of the same page:

```
EXT  Record  + proposal_visibility ∈ private | discoverable   (default private)
             + collaboration_note (text — "Looking for: an ML collaborator")
```

- **The owner sets it** at submission or at any time after. It is meaningful for Proposals only.
- **A Discoverable Proposal is listed** while it is `in_review` or `approved`. It is never listed as a draft or once rejected.
- **What a stranger sees is a summary, not a read:** title, abstract, classification, authors' names, the collaboration note, and an unmistakable **"Proposal · In development — not institutionally approved research"** label.
- **The manuscript, versions, reviews and review discussion stay private.** For a stranger, `GET /records/<id>/`, the manuscript and the tracker all still 404. Public discussion (§7) is open on the summary.
- **Ask IRIS never retrieves or cites a Discoverable Proposal for a non-participant.** Retrieval reads `visible_to()`, which this ADR does not widen.

**This is a second read path, on purpose.** The CLAUDE.md rule is "visibility is one predicate used everywhere, so a citation can never point at an unreadable record". `visible_to()` stays that single predicate for **reading a record**. `Record.objects.discoverable_proposals()` grants something narrower, a **summary card**, and only through `ProposalSummarySerializer`, which has no file, version or review fields. The rule's purpose still holds, because nothing that cites or opens a record reads the summary path. Tests pin both halves (§12).

**Amendment, 2026-09-26 (project lead):**

1. **A Discoverable Proposal is listed only while `in_review`.** An Adviser's acceptance (`approved`) takes it off Discover and out of collaboration matching, because an accepted proposal is no longer open for collaboration. This replaces "while it is `in_review` or `approved`" above.
2. **No `collaboration_note`.** The "Looking for" field is dropped from the model, Publish, Edit details and the summary. The summary is title, abstract, classification, authors' names and the *Proposal · In development* label.
3. **Closing collaboration early** is done by switching the Proposal back to Private. There is no separate toggle.
4. **The Discoverable control's own text is the consent:** *"Other IRIS users can see your title, abstract and names, and IRIS's AI will compare your proposal with other open proposals to suggest collaborators."* It covers both visibility and AI matching, and remains subject to IR-250's disclosure policy. The matching rules are amended in ADR-029.

*Amended 2026-10-31 (IR-311; Accepted by Lee Jasmin Adolfo on 2026-10-31, as relayed by Hermoine Zozobrado):* item 4's text gains a final clause, *"…to suggest collaborators, and IRIS will share your proposal's contact person's email with the owners of a similar open proposal."* It covers the Contact person's email that ADR-029's amendment of the same date adds to the match notification. Nothing has been consented to under the old wording, because the setting is not built yet (IR-421).

**ADR-029's consent is this setting.** Marking a Proposal Discoverable is the explicit, separate consent ADR-029 §3 required. It is never inferred from `dpa_accepted`. It also covers ADR-029's collaboration matching, so there is one opt-in, not two.

**Amendment, 2026-10-31 (project lead, IR-689; spec IR-420): no comments on Proposals.** Accepted by Lee Jasmin Adolfo on 2026-10-31, as relayed by Hermoine Zozobrado. "Public discussion (§7) is open on the summary" above is withdrawn: a Discoverable Proposal's summary never carries Comments, now or later. Comments exist on published papers only (§7 amendment).

### 9. Review queues: **To review · In review · Done**

"My Reviews" replaces "Awaiting me / Cleared / Sent back". It lists **your own seats only**. Nobody sees another reviewer's queue, with one exception: coordinators see their own office's.

| Tab | Contains |
|---|---|
| **To review** | Your seats in `assigned`, not yet opened. **For office members, also your office's unclaimed records**, each marked *Unassigned* with **Claim review**. Coordinators additionally get **Assign reviewer** on them. |
| **In review** | Your seats in `in_review`. A record waiting on its author carries a *Waiting on author* or *Waiting on document* badge (derived from open `ResubmissionRequest` or `DocumentRequest` rows) and stays in this tab. |
| **Done** | Your seats in `done`, as your decision history. |

**Why these are not outcome tabs.** Rejected, Cleared and Archived are outcomes, not work, so they are filters on Done. They are not tabs.

**Amendment, 2026-10-08 (project lead, IR-268): what each tab is made of.** Settled in a design grilling.

- **Current work and history are sourced differently.**
    - **To review** and **In review** are current work, so they split by model.
        - A record on the new model (`in_review`) comes from seats and pools.
        - Every other record comes from the old pipeline's own queue, unchanged, until IR-260. Its pending work is in To review. In review holds none of it, because the old pipeline has no "opened" state.
    - **Done** is history, and it is never split by model or by `pipeline_status`. A new-model record that gets published stops being `in_review`, so a split by status would misfile it. Done is the union of two sets:
        1. Every `done` seat of yours, on any record.
        2. Every `Review` of yours with no seat behind it that My Reviews already shows. That means no `done` seat of yours on its assignment, and no open one on a new-model record. This is the old pipeline's history from before IR-415, which the seat backfill (`0010`) did not seat.
    - Rule 2 excludes on purpose a revision request's `Review` whose seat is still `in_review`. Otherwise the same work would show as both current and done.
    - *Refined in the implementation:* rule 2 was first worded as "no seat of yours behind it". An old-pipeline record that was declined when the backfill ran has its decider seated `in_review`, and In review never shows an old-pipeline seat. Under that wording, that decline would have disappeared from both tabs. So rule 2 excludes only the seats My Reviews shows.
- **Rows.**
    - **One row per seat, and one per unclaimed assignment**, so an office routed the same record twice shows two Done rows, one per Review round.
    - Every row leads to Paper View's Review section (`/records/<id>?section=review`). My Reviews never links to the old decision form; the Review section reaches it for an old-pipeline decision.
    - *Open review* stays in Paper View, so the time-on-task start (IR-144) is one act in one place.
    - A row shows the party and holder ("ITSO · Unassigned", "ITSO · You"), who routed it and why, from the latest routing event into that party, or "Submitted by" for an Adviser's entry seat, and how long it has waited. The peer-clearance strip is not on rows; Paper View's tracker shows it.
- **A Done row's outcome is the holder's own verdict `Review`** on that seat's assignment.
    - An office's `approved` is *cleared*; a `negative_finding` is *finding*.
    - An Adviser's or RDCO's `approved` is *accepted*, or *published* when that decision published the record.
    - `rejected` is *rejected*.
    - The old pipeline's `declined` is *revision requested*: shown, and listed under *All*, with no filter of its own, since the new model never closes a seat that way.
    - A seat done with no verdict of its holder's, because a colleague's verdict completed the office, has no outcome. It reads "Completed by your office" and is listed under *All* only. *All* is the default filter.
- **Waiting on author / document is record-level.** Any party's open revision request sets *author*, and any open document request sets *document*. *Author* wins when both are open, matching `workflow_state`. The badge replaces the row's action, and the title still opens the record, so a reviewer who may still act is never locked out.
- **The coordinator's office view**, `?office=<party>`, works inside every tab: every seat of that office in that state, each with its holder, plus the pool in To review. Anyone but a coordinator of that office is refused with **403**. In that view an old-pipeline row reads "<Office> · Old pipeline" and offers no *Assign*, because it has no seat a coordinator could fill until IR-260.
- **Assign has its own picklist**, `GET /assignments/<id>/assign/`, refused exactly as the act is. The *Add reviewer* list serves only seat holders, and the two acts have different rules.
- **Counts and paging.**
    - The response carries the rows and all three tab counts. The counts honour `office` and ignore `outcome`, so changing the filter never changes them.
    - The query count is flat in the number of rows.
    - Done is paged newest first, with *Show more*. To review and In review are not paged.
- **The URL holds the view.** `?tab=` defaults to `to_review`, `?outcome=` to All, and `?office=` to Mine. The old `?status=pending|approved|declined` maps once to `to_review` / `done` / `done` and is then replaced.
- **After *Claim* or *Assign*** the page refetches and announces where the row went. In Mine view an *Assign* to someone else removes the row; in the office view it stays, with the new holder. A failed act is reported on its row and announces nothing. There is no polling.

**Clarification, 2026-11-14 (project lead, IR-1072; Accepted by Lee Jasmin Adolfo): "Accepted" is an act on a Done row and a state only for a Proposal.** The UI/UX audit (finding WF-05) saw every Thesis on an Adviser's Done tab read **Accepted** and took it for a vocabulary fault, because `PRODUCT.md` fixed *Accepted* as "a Proposal its Adviser accepted". Reading the code settled that there are two vocabularies, and only one of them is wrong:

- **A record's state follows `PRODUCT.md`.** `record_state_label` (`apps/reviews/tracker.py`) reads *Accepted* only for a Proposal at `approved`. A Thesis/Research or Project resting at `completed` reads *Unlisted*, and a published one *Published*.
- **A Done row's outcome is the reviewer's own act.** `_outcome` (`apps/reviews/my_reviews.py`) calls an Adviser's or RDCO's `approved` *accepted*, as the 2026-10-08 amendment above already says, and ADR-047 says the Adviser "accepts" a Thesis or Project and sends it on. That is the reviewer's verb, and it stays for every record type.
- **`PRODUCT.md` is corrected, not the code.** Per the source-of-truth order, the ADR wins. `PRODUCT.md`'s fixed vocabulary now says *Accepted* is a record's **state** only for a Proposal, and an Adviser's or RDCO's **act** of accepting any record reads the same word on their own Done row.
- **What this costs.** The same word does two jobs, and a Thesis row can read *Accepted* while the record waits at an office. The Adviser who did the accepting is the reader of that row, so the audit rated it Low.
- **The later upgrade, if readers still stumble:** label the outcome by what happened (an Adviser's act on a Thesis or Project reads *Routed*, RDCO's reads *Unlisted*, only a Proposal reads *Accepted*). That adds values to `ReviewOutcome`, so the API, the Done filters, `_outcome` and `_outcome_q` all change. It is not done here.

### 10. One Paper View, driven by capabilities

There is **one** Paper View. There is no per-role page.

The record detail payload carries a **`capabilities`** list, computed by `core.permissions` for the requesting user. Examples: `create_version`, `continue_as`, `set_visibility`, `open_review`, `request_revision`, `request_document`, `route`, `add_reviewer`, `claim`, `assign_reviewer`, `record_finding`, `decide_proposal`, `accept_publish`, `accept_route`, `final_decide`, `comment_review`, `comment_public`, `cite`.

- **The frontend renders what the list contains and never compares role names.** Every action endpoint re-checks the same predicate, so the list is a rendering hint and **the server stays authoritative**.
- **New predicates in `core.permissions`:**
  - `holds_seat(user, record, party)`
  - `is_office_member(user, party)`
  - `is_office_coordinator(user, party)`
  - `is_record_participant(user, record)`, meaning an owner or anyone who has ever held a seat. It gates the review discussion and the timeline. *Since the IR-419 amendment below it gates writing in the discussion; reading follows `may_read_review` (IR-479).*

**What each mode of the Paper View shows:**

| Mode | Who sees it | What it shows |
|---|---|---|
| **Reading** | Anyone who can read the record | Paper, abstract, Cite, Save, public discussion, lineage links |
| **Author** | Owners | Reading, plus the version picker, **New version** (when a revision is requested), the Action Required panel (ADR-022), **Continue as…** (on an accepted Proposal), visibility, and the review timeline read/reply |
| **Review** | Seat holders, after **Open review** | The paper beside the review timeline (*amended 2026-09-26: no Ask IRIS here; it stays on the Paper tab, IR-372*), the party status strip (Adviser ✓ · ITSO ● · IERC ● · KTTO — · RDCO ○), and an action bar built from `capabilities` |
| **Summary** | Strangers on a Discoverable Proposal | The §8 summary and public discussion. No PDF. |

**Amendment, proposed 2026-10-30, accepted 2026-10-31 (IR-679): Review workspace, Phase 1.** **Accepted by Lee Jasmin Adolfo** (project lead), as recorded under §7 and on PR #363. This supersedes the Review row's two-region layout and the standalone party status strip in Review mode. It changes presentation and adds a read-only projection; existing workflow rules and action permissions remain authoritative.

**Three regions.** Left: the whole Manuscript through the existing Paper reader. Middle: a review pane with Conversation (§7), ending in Readiness and the record comment box; its footer always shows the viewer's verdict in words and the single filled primary action currently offered by the server. Right: a details sidebar, visible whichever review tab is selected. Its first section, **Reviewers**, groups people and their states by party, showing an unclaimed Pool as an office rather than a person. **Request review** reuses routing and **Add a colleague** reuses the separate add-reviewer act. Targets and controls come only from `routing` and capabilities, never a client role table.

The remaining sidebar sections are Researchers, Adviser, Classification (type, area, PSCED, college, program), Flagged by the authors, Keywords, Version and date, Due dates, Documents, and Participants, in that order. People open profile cards containing only fields the viewer may already read. Missing participant/profile fields are projected by the server, not reconstructed by the client. Review-only facts, including participants and due dates, are withheld when `may_read_review` refuses the viewer. Read mode, Ask IRIS's entry point and the author's existing view are unchanged.

**Geometry.** A CSS grid uses the workspace's container width, not the viewport: `minmax(0, 1fr) var(--mid-w, 30%) var(--side-w, 20%)`. Defaults are 30% review pane and 20% sidebar, with the paper taking the remainder. Clamp the pane to 320px–half the workspace; clamp the sidebar to 220–420px and no wider than pane minus 40px; then cap the pane so the paper keeps at least 480px. Below 1200px the sidebar folds into a **Details** tab; below 900px the pane is a drawer over the paper with **Back to paper**, and drag edges are hidden. Each edge is a focusable `role="separator"` with current value, arrow keys move it 24px, and double click resets that column. Widths persist under one browser-storage key; failed reads or writes fall back safely. Maroon, stone, white and ink; Garamond headings; hairlines between regions; statuses use icons plus words; controls are 36px for pointers and 44px for touch. The [prototype](../ui-ux/prototypes/review-workspace.html) is a visual reference, including later phases that Phase 1 does not ship.

**Readiness contract.** Record detail adds `readiness` alongside the existing decision, revision, clearance, routing and office-review projections. A pure reviews-app builder consumes those same computed facts, seats, deadlines and open document requests without re-deriving their rules, and is cached once per record/request through the serializer's existing cache. No migration is required.

```text
readiness: null | {
  verdict: "ready" | "blocked" | "waiting_on_you" | "none",
  headline: string,
  items: [{
    kind: string,
    severity: "blocker" | "info",
    label: string,
    party: string | null,
    actor_name: string | null,
    since: iso8601 | null,
    paused: boolean | null,
    action: null | { kind: string, target: string | null }
  }]
}
```

- **`ready` exactly when a Decision would be accepted:** the decision block offers outcomes and has no blocker, for a valid submission against the same record state. It is not a promise against a later concurrent change; action endpoints still re-check everything.
- **Every non-null `decision.blocked` reason has at least one blocker item**, including the requirement to open a review first. The builder must not drop a reason merely because it is not a Revision request. Other refused acts, such as an office finishing with its own document request open, likewise retain their existing refusal facts.
- **`readiness: null` means not disclosed**, and is returned whenever `may_read_review` refuses the viewer. It is distinct from an empty items list. Reviewers' states, timeline and other review-only material follow the same privacy predicate.
- Headlines and item labels are non-empty, server-authored English. The browser renders them and dispatches offered actions; it computes neither verdicts, blocker severity nor status-to-English sentences.
- Phase 1 item kinds include `revision_request`, `party_reviewing`, `pool_unclaimed`, `document_request` and `due_date`; additional decision refusal facts must also be represented. Items name the party, actor and since when where available. `paused` applies only to due dates and is null otherwise. Due dates are information, never blockers.
- Open Revision requests reflect existing Decision blockers. Offices still reviewing and unclaimed Pools are information unless current decision facts already block; any closure warning reads `decision.closes`. A document request blocks only its requesting party's finish act where the existing service refuses it; it is information to other parties. No configured Turnaround means no due-date item.
- Actions identify an allowed control and its target: withdraw a request, open Documents, show a party, claim a Pool, route, or open the review where required. Withdraw is offered only to a seat holder of the requesting party; claim only where allowed. Controls reveal no new authority and reuse existing endpoints. Links to a folded sidebar activate Details and focus their destination.

**Verification.** Record-detail endpoint tests use real workflow services to check verdict/Decision parity, coverage of blockers, server text and privacy. Page tests render payload fixtures and exercise the controls, single primary action, container breakpoints, keyboard clamps, reset and unavailable storage. The visual layout is checked against the prototype. This supporting UX changes no workflow contribution. Under ADR-004 it must be present in both comparison arms or absent from both.

**Separate work.** ADR-047 is not a dependency: this UI follows today's server flags without implementing its routing graph, hand-back removal or Revision override. Version diffs, anchored threads, resolution, suggested wording and notification subscriptions remain later phases. Acceptance of this amendment did not accept ADR-047, which was accepted separately on 2026-11-01. *Those later phases are decided by the §7 amendment of 2026-11-04 and ADR-058.*

**Amendment, 2026-11-04 (Hermoine Zozobrado, design session; Accepted): Review is the participant's workspace, and the Paper and Files tabs go.** Today a participant's header shows **Overview · Paper · Review · Files** (`frontend/src/features/records/capabilities.ts:18`, `sectionsFor` at `:84-97`). Paper and Review both show the manuscript, and Files is a third place for the same Record's documents.

- **Participants** (whoever `sectionsFor` offers Review today) see **Overview · Review**. *Amended 2026-11-27 (IR-1339): on a published paper, only where the address opens its review; anywhere else they see what a reader sees. See the amendment of that date at the end of this section.*
- **Everyone else** sees **Overview** and the **reader**, which is today's Paper section with Ask IRIS and in-paper find. Review and Files were never theirs, and that is unchanged. A Discover reader of a published paper loses nothing.
- **No Ask IRIS anywhere in Review** (corrected the same day, before anything was built, during IR-879). The 2026-09-26 amendment above stands ("Ask IRIS is not part of Review mode", IR-372). A participant who wants Ask IRIS opens it on Overview or at `/ai`, for example in a new tab, and a citation brings them back to Review at its page. *Rejected, as first written that day: Ask IRIS in Review's reader.* It would crowd a three-region workspace already holding the paper, the review pane and the sidebar. Review's reader keeps in-paper find.
- **Files move into Review as the sidebar's *Documents* section.** It lists the shown Version's manuscript and each slot's current document with its state (requested, uploaded), plus the office files. *All documents* opens a drawer with everything the Files section does today: slot history, uploading, downloading, removing, *Download all*, and answering a document request. A document request also appears in Readiness with *Upload it*.
- **Nothing about who may do what changes.** Every act keeps its endpoint and its check (`authorize_record_documents`, `can_remove`, ADR-022 §Amendment 4, the IR-474/476 rules above). Only where it is shown moves.
- **Old addresses keep working.** For a participant, `?section=paper` and `?section=files` open Review, and `?section=files` also opens the Documents drawer. For anyone else, `?section=review` and `?section=files` fall back to the default section, as an unavailable section does today (`PaperViewPage.tsx:432-436`).
- **The prototype** (`../ui-ux/prototypes/review-workspace.html`) still draws the four-item track. This amendment, not the prototype, is the authority.

**Amendment, 2026-10-06 (project lead, IR-411): two more capabilities.** The list above is examples, not a closed set; these two are named so the capabilities payload (IR-418) sends them and the frontend never derives them itself once it does:

- **`continue_draft`**: an owner reopens their own `draft` in Publish. Granted to an owner of a draft only.
- **`attach_file`**: an office files a supplementary file of its own on a record it takes part in, and may remove one. It complements ADR-022's document requests: a request asks the owner for a document, an attachment is the office's own. Until IR-418 the frontend adapter derives it from the office role (the server's `IsStaff`), as it does `tag_ip`.

**Amendment, 2026-10-06 (project lead, IR-474 and IR-476): what "of its own" and "takes part" mean for `attach_file`.** Settled in a design grilling and built in IR-474 (attach) and IR-476 (remove):

- **Taking part** is an active assignment the user can staff (`tracker.requestable_parties`). A completed assignment grants nothing.
- **A file belongs to an office, not a person.** `RecordFile.party` records the office that filed it, the same "party, not person" rule as a document request. RDCO always files as `rdco`, never `intake`.
- **Removing a file** takes both: the file's party is one the user can staff, and the user's office is taking part right now. Another office's file, or a file on a record the office no longer takes part in, is refused.
- **Owners do not remove office attachments.** An office's file is part of its review record.
- **The escape hatch is Django admin, superuser only.** It removes the stored file and writes an audit event. There is no API override, for RDCO or anyone. A row with no party (one backfilled from an uploader who was gone or not an office) can be removed only there.
- **The screen follows the server.** Each file carries a server-computed `can_remove`, and Paper View offers Remove only where it is true.
- **Refusals follow ADR-022 §Amendment 4:** 404 for a file that does not exist or is on a record the caller cannot see, 403 for one they can see but may not remove.
- **Out of scope:** KTTO filing on a published record (for example a patent receipt). If needed, it becomes its own capability.

**Amendment, 2026-11-18 (Hermoine Zozobrado, IR-1220; security review by Ashlee Sean): an office's file is PDF, Word (.docx), PNG or JPG.** Decided by Hermoine Zozobrado on 2026-11-17, while planning IR-1203's reader. `attach_file` took a file of any type, the one upload in IRIS that did. Only a PDF had the PDF safety check, so an SVG, which can carry script, or an executable was stored as uploaded. Every other upload already keeps to a type: the manuscript and slot documents are PDF, and a profile photo is an image.

- **The types are PDF, Word (`.docx`), PNG and JPG (`.jpg`, `.jpeg`), for every file IRIS stores.** Anything else is refused with a 400, *"Only PDF, Word, PNG or JPG files are accepted."*, and nothing is stored. The one other type IRIS takes is RDCO's import spreadsheet (`.xls`, `.xlsx`), which is read and never stored.
- **Word is `.docx` only** (Hermoine Zozobrado, 2026-11-18, after the code review). A Word 97-2003 `.doc` begins with the same OLE2 header as an Excel `.xls`, a PowerPoint `.ppt` and a Windows installer (`.msi`), so its first bytes cannot show it is a document, and it can carry macros. An office re-saves a `.doc` as `.docx`, which Word has saved by default since 2007.
    - *Rejected:* reading a `.doc`'s OLE2 directory for its `WordDocument` stream. It needs a new dependency or a hand-written parser, for a format offices rarely produce now.
- **The name and the first bytes must agree** (`documents.validators.supplementary_file_problem`). A PDF's header must be in its first kilobyte; PNG and JPG must open with their signatures. A `.docx` must be a zip that holds `word/document.xml` and no `word/vbaProject.bin`, so a plain ZIP or a document carrying macros under a `.docx` name is refused. Only the zip's directory is read; nothing is decompressed. A renamed file, such as a PNG called `.pdf` or an SVG called `.png`, is refused.
- **A PDF then has the PDF safety check** every PDF upload has (`pdf_upload_problem`). A type check is not a malware scan: scanning every upload is IR-666's, separate from this.
- **ZIP is not an upload type.** The *Download all* ZIP is built by IRIS from stored files and is unaffected.
- **Stored files are not touched.** The rule applies when a file is uploaded. The dev database held only PDFs when this was decided.
- **The attach control offers only these types**, and refuses another before sending it. The server's check is the one that counts.
- **Why these four:** they are what an office files, such as a memo, a signed form or a scan, and PNG and JPG are what IR-1203's reader can show. A type an office needs that is not here is a further amendment, not an exception.

**The party status strip** follows ADR-021 §14, with two changes. The Intake row is gone. The RDCO row reads **"Not required"** on a record no office was routed to, instead of "awaiting".

**Amendment, 2026-10-08 (project lead, IR-269): the strip, settled in a design grilling.**

- **"Not required" applies whenever no specialist office has ever held the record.** That includes a Thesis still with its Adviser, because nothing waits on RDCO there. The row reads "Waiting" from the moment an office is routed to.
- **Per-seat detail is shown to participants only** (`is_record_participant`: the owners, and anyone who has ever held a seat). Who is reviewing is review-discussion information (§7). Anyone else who can see the record sees the strip without names. *Widened by the IR-479 amendment below to `may_read_review`, which also admits a member of an office holding the record now.*
- **An office reviewing again** shows its earlier outcome beside the new round, as in *"Cleared (earlier review) · reviewing again"* (§4 *Amendment*).
- **Clear and Record finding share one capability, `office_review`,** and `add_reviewer` stays its own. The key was renamed from `record_finding` so that it does not grant a "Clear" it does not name.

**Amendment, 2026-10-08 (project lead, IR-479): who reads review content.** Settled in a design grilling, after IR-269 found the gap.

- **Reviewer names and review comments are internal workflow data.** Reading the record is not enough to read them: every office member reads every record, and every signed-in user reads a published one.
- **One predicate decides it, `may_read_review(user, record)`.** It is true for:
    - an owner;
    - anyone who has ever held a seat on the record (`is_record_participant`);
    - a member of an office whose assignment on the record is **active now**, its pool included. A reviewer needs the history before claiming, and on the legacy pipeline one decides straight from the pool.
- **What it gates:**
    - on record detail: `reviews`, and each clearance's comment and signer;
    - on the tracker: `reviews`, the per-seat detail, each resubmission request's reason and who asked for it and who closed it, who routed the record and why, and who opened each current assignment.
- **What everyone else gets:** each gated field is `null`, meaning not disclosed. Every outcome stays visible: where the record went, each party's state and result, and `workflow_state`.
- **No role reads it everywhere, RDCO included.** An audit goes through Django admin, superuser only, the escape hatch the 2026-10-06 amendment above already uses.
- **Document requests keep their own rule** (ADR-022 §Amendment 5, `may_read_requests`). That rule admits every member of any office that *ever* took part. The two differ on purpose:
    - an office's request to the author is its office's ongoing business;
    - one reviewer's candid comment is not the business of every colleague who later joins.
    
    Aligning them would reopen ADR-022, so it was not done here.

**Amendment, 2026-10-09 (project lead, IR-270): the Decision's capabilities.** Record detail carries a `decision` block, `{party, outcomes, blocked, closes, token, author_hints}`: the outcomes the viewer may take, why not yet (an unopened seat, an open revision request), what deciding would close (each assignment with its current holders, and the open document requests), the staleness token (§11 Amendment), and, for the Adviser, the author's ADR-018 hints. The frontend grants one capability per outcome: `accept_publish`, `keep_unlisted` and `reject`. **`final_decide` is renamed `keep_unlisted`**, the act it grants, as `record_finding` became `office_review` (above). `decide` stays the link to the current decision form for legacy records until IR-274.

**Amendment, 2026-10-09 (project lead, IR-271).** A Proposal's *Accept* is its own capability, **`accept_proposal`**, and its *Reject* is `reject`, as on every record. This replaces the single `decide_proposal` key, so each button names the act it grants.

*Deviation from the grilled order, accepted by the project lead on 2026-10-09:* the RDCO bar was first settled as *Accept & publish · Keep unlisted · Route · Request Revision · Request documents · Reject*. The bar is one ordered list for every viewer, and IR-269 settled an office reviewer's order with *Route to office* after *Request documents*. So RDCO gets *Accept & publish · Keep unlisted · Request Revision · Request documents · Route to office · Reject*. The primary and the last button are as settled; moving *Route* for RDCO alone would need per-viewer ordering.
    - *Rejected:* moving *Route* up the shared list. It would reorder every office's bar against ui-ux/16 and IR-261's settled office primary.
    - *Rejected:* ranking actions per party. It adds a concept to the bar for a one-place shift of a secondary button.

**Amendment, 2026-10-11 (project lead, IR-507): who edits a record's details and submits it, when, and what stays fixed.** Settled in a design grilling after IR-418's capabilities table found the record update and `submit/` wider than any offer: both were `IsOwnerOrStaff`, so any office edited any record it could see and could submit a student's draft, recording the staff member as the one who gave the student's Data Privacy Act consent (IR-226). An owner could also edit in every state.

- **Only an owner edits details (`edit_details`).** No office edits a record that is not theirs, and neither does the Adviser. Every owner may, not only the primary one. This rewrites §5's IR-273 line on a staff member's edit (below).
- **An owner edits only a `draft`, or a record awaiting their revision**, exactly where `edit_details` is offered. In review with no revision asked for, or once decided, the edit is refused with a 400 and a `detail` naming the status. The refusal comes before the body is validated, so "not now" is said before anything about the fields.
    - *Why 400 and not 403 (settled in a second grilling the same day):* it is the repository's convention. **403 means "not you":** the caller can see the record but may not perform the act (ADR-022 §Amendment 4). **400 means "you, but not now":** `submit/` on a non-draft, the manuscript lock, `new-version/` with no request open, and an unopened seat's "Open the review first" all answer it. **409 stays reserved** for the stale decision token (§11).
    - *Rejected:* 403, which would tell an owner they lack authority over their own record. *Rejected:* 409, which would make this the only state refusal that is not a 400.
- **Only an owner submits (`continue_draft`)**, any owner. So `dpa_accepted_by` is always an owner.
- **What stays fixed once a record leaves `draft`**: `adviser`, `record_type`, `is_ip`, `for_commercialization`, `community_extension`, `requested_itso`, `requested_ierc`, `requested_ktto` and `requires_ethics_review` (`versions.SUBMISSION_FIXED_FIELDS`). A revision answers a reviewer, so only the paper's own details stay open.
    - **The Adviser**, because its seat stays with the Adviser the record entered with while routing reads `record.adviser`. Changed mid-review, neither Adviser could accept and route.
    - **The type**, because it picks the decision path (§2).
    - **The IP flags**, because once submitted they are the offices' through `tags/` (`tag_ip`), and `is_ip` feeds ADR-015's disclosure gate. An owner's save must not undo an office's tag.
    - **The hints**, because they were for the router (§3), who has already read them. An author who realises mid-revision that the work involves human participants says so in the review discussion.
- **A fixed field sent unchanged is accepted; a change is one 400 naming every refused field.** A form that re-sends every field still saves. Edit details shows the fixed fields read-only once submitted, and does not send them.
- **Refusals follow ADR-022 §Amendment 4:** a 403 for a record the caller can see, a 404 for one they cannot.
- **Correcting a published record's details is deferred, not built.** Before publication, a reviewer asks for a revision. After it, nothing in IRIS corrects details: `Record` is not in Django admin, and adding it would bypass every rule here.
    - *Rejected:* a narrow staff correction right (for example RDCO, published records, a fixed field list). It is a new capability with its own allowlist and audit event, and a decision about how the institution runs, not part of narrowing an accidental authority.
- **Out of scope:** `destroy` has the same `IsOwnerOrStaff` gate. Who may delete is its own decision, on [IR-508](https://citiris.atlassian.net/browse/IR-508). *Settled by the IR-508 amendment below.*

**Amendment, 2026-10-11 (project lead, IR-508): who deletes a record, and what a delete does.** Settled in a design grilling. `DELETE /records/<id>/` was `IsOwnerOrStaff`, so any office could soft-delete a student's draft outright, or file a delete request on accepted work with the office member recorded as the requester. No screen offered it; the API did.

- **Only an owner deletes**, any owner, not only the primary one (`IsRecordOwner`). No office and not the Adviser. Refusals follow ADR-022 §Amendment 4: a 403 for a record the caller can see, a 404 for one they cannot. `IsOwnerOrStaff` had no other user and is deleted.
    - *Deferred, not built:* an institutional takedown, for example RDCO removing a published record for plagiarism. It would be its own act with its own reason, notice and audit. RDCO filing a delete request and then approving it would be one person deciding their own request. *Keep unlisted* already lets RDCO hide a record it decides on.
- **What a delete does, by status** (ADR-021 §13's `DELETE_REVIEW_STATUSES` is unchanged):

    | Status | What the owner's delete does | Capability |
    |---|---|---|
    | `draft`, `rejected` | soft-deleted now | `delete_record` |
    | `in_review` | soft-deleted now, and its open assignments, seats and revision requests are withdrawn (IR-274) | `withdraw_submission` |
    | `published`, `approved`, `completed` | a delete request for RDCO to decide; the record waits in `pending_delete` | `request_deletion` |
    | `pending_delete` | **refused with a 400**: a delete decision is already pending | none |

    The last row closes a bypass. A soft delete is legal from every status, so a second delete removed the record outright and left its request pending against a deleted record. A 400 rather than a 403, as in the IR-507 amendment above, because the owner is the right person at the wrong moment.
- **One endpoint, three capability keys.** Each names its act, as `accept_proposal` and `keep_unlisted` do (IR-270, IR-271): the act that is gone now, the act that ends other people's work, and the act someone else decides. A button can then name its consequence without deriving it from state. The keys are offered to owners only, exactly where the endpoint does that act. IR-418's table probes each in the statuses it names. No screen renders them yet; the buttons are a frontend follow-up.
- **Out of scope:** withdrawing a record from review notifies no reviewer and leaves its open document requests open. That is IR-274's behaviour, and it goes to [IR-517](https://citiris.atlassian.net/browse/IR-517). *Settled by the IR-517 amendment below.*

**Amendment, 2026-10-11 (project lead, IR-517): who is told when an owner deletes a record.** Settled in a design grilling. None of the three delete acts told anyone, and a withdrawal left open document requests against a record nobody can reach. The rule follows the Decision's precedent (IR-270): the people whose work ends are told, and no office pool is.

| Act | Who is told | Channel | Link |
|---|---|---|---|
| `withdraw_submission` | each holder of an **open seat** (the Adviser, office reviewers, RDCO): their review is closed, plus *"your office's document request is withdrawn"* (*"your"* for the Adviser) when their party had one | in-app | none |
| `withdraw_submission` | every **other owner**: the record is deleted and can't be restored | in-app and email | none |
| `delete_record` | every other owner | in-app and email | none |
| `request_deletion` | every other owner, and **RDCO** (the role, plus email to its active members, as `notify_routed` announces pool work) | in-app and email | the record |

- **No office pool is told.** Nobody there had started, so no work ends. The Decision does the same.
- **The owner who acted is not told.** The other owners are, by email too, because one owner's delete removes the record for every co-author and nothing undoes it.
  - *Amended by [ADR-009](009-authorization-model.md) decision 6, 2026-11-19 (IR-1227):* deleting a **draft** tells nobody. A draft is its creator's alone, so a co-owner it names never saw it, and the notice would name it. `delete_record` on a rejected record still tells the other owners.
- **A deleted record is a 404 for everyone**, so withdrawal and delete notices carry no record link. A delete request leaves the record readable while RDCO decides, so its notices link it.
- **A withdrawal also withdraws the record's open document requests**, with `closed_at` and no `closed_by_decision`, since there is no Decision to name (`reviews.withdrawal`). They used to be left open.
- Notices go after commit and never raise into the request, as every notice does.

**Amendment, 2026-10-30 (project lead, IR-419): who reads and writes the review discussion.** Settled in a design grilling, after IR-419's implementation found that §7's table and Security Impact still named `is_record_participant`, while the IR-479 amendment above had made `may_read_review` the one predicate for review content before `ReviewComment` existed.

- **Reading follows `may_read_review`**: an owner, anyone who has ever held a seat, or a member of an office whose assignment on the record is active now, its pool included. The discussion is review content, and IR-479's reason applies to it most of all: a reviewer needs the history before claiming. Review content stays under one predicate.
- **Writing stays with participants** (`is_record_participant`): the owners and anyone who has ever held a seat. A pool member who reads is refused with a 403 until they claim, so everyone who posts holds a part in the review.
- **Access follows current business.** A pool member who read the discussion but never claimed stops reading it once their office's assignment is no longer active: the endpoint refuses with a 404 and the tracker sends `null`. This is intended. As IR-479 put it, a candid comment is not the business of every colleague who later joins. A coordinator who wants them to keep reading seats them.
- **What §12's "404 on the review timeline" means.** The timeline is drawn from the tracker, which answers every reader of the record with 200 and gives `review_comments: null`, like its other review fields, to anyone `may_read_review` refuses. The 404 is the discussion endpoint's (`GET /records/<id>/review-comments/`). That 404 is word for word a missing record's, so a caller who sees the record learns nothing of its discussion (IR-153).
- **Not settled here:** a hint explaining to a reader who may not write why there is no composer. It would need its own server-side reason, because the frontend never compares roles (§10).

**Amendment, 2026-11-18 (Hermoine Zozobrado, IR-1226; accepted 2026-11-18 with PR #895's merge; security review approved verbally by Ashlee Sean, relayed by Hermoine Zozobrado): acting on a review takes a seat, and a removed Adviser stops reading it.** Decided by Hermoine Zozobrado on 2026-11-18, after IR-1204's code review, and transcribed by an agent. It narrows IR-411's look-back, the IR-479, IR-419, IR-474 and IR-476 amendments above, and ADR-022 §3 and §5 (its Amendment 7). Where they differ, this one wins, and their text is kept.

*Why.* A seat ends `withdrawn` when its holder is taken off the paper, which happens in four ways:
- RDCO replaces the Adviser (`rdco_acts.replace_adviser`);
- a coordinator reassigns the seat to another member (`seats.reassign`, IR-623);
- a coordinator withdraws the seat and gives it to nobody (`seats.withdraw`);
- a Decision closes the seat while it is still open (IR-270).

`is_record_participant` counts anyone who has *ever* held a seat, a withdrawn one included, so until now someone taken off a paper kept almost everything:
- **They read the whole review.** A replaced Adviser is refused the record in review (`visible_to`). Once it is published every signed-in user reads it, and the replaced Adviser then reads its review too: Conversation, the threads, the response to reviewers and the timeline. They cannot open its documents (ADR-022 §Amendment 6 follows the current Adviser), so a document thread (IR-1204) shows them a link that fails.
- **They acted.** They posted in Conversation, edited their own comments, and resolved and reopened threads. As members of an office whose review is running, office staff also asked the author for documents, accepted or rejected uploads, withdrew requests and attached the office's files. Any member of that office may do those, seated or not.

1. **Acting on a review takes a seat.** Every act on a paper's review needs the actor to own the record, or to hold a seat on it that is not withdrawn: assigned, in review or done. That covers:
    - posting a thread, a reply or a Conversation comment, and editing one's own comment;
    - resolving or reopening a thread, and changing its severity;
    - asking for a revision, which already needed an open seat;
    - creating a document request, accepting or rejecting an upload against it, and withdrawing it (ADR-022 §3 and §5), from a seat on the requesting party;
    - attaching or removing an office file (IR-474, IR-476), from a seat on the file's party.

    - *Corrected 2026-11-19 (IR-1226, as built):* the seat that counts is the person's **latest on each party**, so an earlier `done` seat grants nothing once a later one on that party was withdrawn. An Adviser seat counts only while its holder is the record's current Adviser (point 2). Creating a request or attaching an office file also needs the seat on that party's *active* assignment (`tracker.requestable_parties`). `core.permissions.acting_parties` and `may_act_on_review` hold the rule.

    Belonging to the office no longer grants these acts. An unseated colleague, or a coordinator, who wants to act on the paper is seated first, by claiming it or being assigned. What the party made still belongs to the party (point 6): whoever holds its seat acts on it, and `requested_by` still decides nothing.
    - **Unchanged, because they manage the review rather than take part in it:** claiming from the pool, a coordinator's assign, reassign and withdraw, RDCO's replacing the Adviser, adding an owner and routing, a Decision (already taken from the decider's seat), and the owner's answers and uploads.
2. **Reading.**
    - **A removed Adviser reads nothing of the review**, during review or after publication. An Adviser seat that ended withdrawn makes its holder no participant, even if they finished an earlier Adviser seat on the record. They read a published paper like any signed-in user.
        - *Corrected 2026-11-19 (IR-1226, as built):* the test is whether they are the record's current Adviser (`record.adviser`), not which state their seats ended in. An Adviser seat, in any state, makes its holder a participant only while they are `record.adviser`. One rule covers a replaced Adviser and one with an earlier finished Adviser seat, and an Adviser RDCO puts back reads again. A Decision never withdraws an Adviser seat other than the decider's own, so only *Replace Adviser* removes one. Office seats still count in any state.
    - **Removed office staff keep reading, read-only.** IR-411's look-back stays for them: they are office staff, and reading is not acting. The same holds for the intake seats that migration `reviews/0014` withdrew when the intake party was retired.
    - **The pool rule is unchanged.** A member of an office whose assignment is active reads its review (IR-479's third ground), and a pool member still claims from it.
    - **Nothing they sent is removed or hidden.** Their comments, threads, replies, review rounds, requests, seat and audit events stay on the paper, under their name, for everyone who reads the review. Their open threads are resolved by whoever holds a seat, or answered by the author.
3. **Writing in Conversation** (IR-419) moves from `is_record_participant` to point 1's seat. Reading it stays `may_read_review`.
4. **A warning before every removal.** Each of the four removals first shows what the person leaves unresolved, and goes ahead once confirmed. It warns and never blocks. It lists:
    - their unsent draft threads, which will be discarded (point 5);
    - the open threads they posted, which stay open for the author and whoever holds the seat;
    - the open document requests and the revision request they made, which stay open (point 6);
    - for an Adviser, that they will no longer read this review; for office staff, that they will no longer act on it.

    The server states these counts with each act's offer, per person, as it states what a Decision closes (`decision.closes`), so the screen does not count. The warning appears in RDCO's *Replace Adviser*, in a coordinator's *Reassign* and *Withdraw*, and in the Decision dialog beside each review in progress it closes.
5. **Their unsent drafts are discarded**, in the same transaction as the removal. A draft is visible only to its writer (2026-11-04), and without a seat they could never send it. A draft document thread goes with it, and its upload stays.
    - A Decision's decider sends their own drafts with *Finish review* (IR-874). Only the other reviewers' drafts are discarded.
6. **Their requests stay open**, both document requests and revision requests. Requests belong to the party, not the person (ADR-022 §3, ADR-021 §11), so whoever holds the party's seat carries them on, and may withdraw a document request they do not need. This holds for an Adviser too, though the Adviser party is one person.
    - *Rejected: withdrawing their unfulfilled document requests.* The next reviewer usually needs the same document. An open request also pauses the party's clock (`sync_document_pause`), so withdrawing it would restart the new reviewer's clock with the author's missing file gone from the list.
    - *Rejected: withdrawing their revision request.* It would cancel the party's verdict that the paper needs changes, and withdrawing the last open one restores the submitted manuscript over a revision the author has already uploaded (IR-1047).
7. **The frontend needs no rule of its own.** It reads `is_participant`, the per-comment `can_*` answers, `can_request_document`, `can_manage` and the `attach_file` capability from the server, so a removed reviewer is offered nothing to do, and a removed Adviser no Review section.

This corrects §7's 2026-11-18 amendment, point 4, which named an earlier Adviser as a reader of the review.

#### Amendment, 2026-11-19 (IR-1226): a finished seat discusses, and acts on nothing

Decided by Hermoine Zozobrado while building IR-1226, and awaiting review on its PR. It reverses point 1's "assigned, in review or done": **a `done` seat no longer acts.** *Finish review* ends a reviewer's part, so ending it should mean what it says. Otherwise a reviewer could clear a paper and still add a *Must fix*, which blocks nothing, because their approval is already given and no revision request is open.

1. **Three levels of taking part**, each the latest seat per party (point 1 as corrected):
    - **Act** (an owner, or an **open** seat: assigned or in review; `acting_parties`, `may_act_on_review`). An actor starts a thread on a passage, on no passage, or on a document. They edit, resolve or reopen a thread, change its severity, post or drop a draft, ask for a revision or for documents, decide or withdraw a document request, and attach or remove an office file.
    - **Discuss** (an owner, or an open **or done** seat; `discussing_parties`, `may_discuss_review`). Someone who discusses writes in Conversation, replies in a thread, and edits those comments. A finished reviewer can still answer the author's questions, and their reply posts at once, never as a draft.
    - **Read** (`is_record_participant`, point 2, unchanged). A withdrawn office seat reads only.
2. **Severity follows the seat.** A thread's severity changes only while the person's seat is open: an author changes their own draft's, and a seat holder a sent thread's (§7). A `done` seat changes neither.
3. **Capabilities.** `comment_review` now means *discuss*. A new `start_thread` means *start a thread on a passage* (owners and open seats). `open_general_thread` (no passage, or a document) stays a reviewer's and now also needs an open seat. The reader offers *select a passage and press C* only with `start_thread`, so a finished reviewer is offered *Reply* and Conversation, and nothing that starts a thread.
4. **A finding waits on its own Must fix** (§7 as amended 2026-11-19), the same as *Clear*. `office_review.finding_blocked` states why.
5. **Corrections to points 4 and 5, as built:**
    - Every count and every discard is **for the party the person is taken off**. A draft, a thread and a request belong to the party they were written as. So the warning's "will be discarded" count is exactly what is removed, even for someone who also reviews the paper for another party, whose drafts there stay.
    - *Replace Adviser* discards the previous Adviser's Adviser drafts whatever state their seat ended in, because they no longer read the review (point 2).
    - The Decision dialog's line beside each review it closes names the drafts that will be discarded. It leaves out that reviewer's open threads and requests, which the dialog already lists for the whole paper.
6. **Not here:** an unsubmitted draft record is visible to its owners only. That is IR-1228, with its own amendment.

**Amendment, 2026-11-25 (IR-1336; decided by Hermoine Zozobrado; accepted 2026-11-27 by Lee Jasmin Adolfo, after PR #1021 merged, as relayed by Hermoine Zozobrado): a review is started from a cover over the Review tab, by *Start review*.** Transcribed by an agent. The act §4 and §9 call *Open review* keeps its meaning: it records when this reviewer started (`opened_at`, the time-on-task start of IR-144), and it stays in Paper View alone. Only where it is offered, and its name, change.

- **On the Review tab, a review not yet started is covered.** While the viewer holds a seat that is `assigned` and not yet opened, a translucent grey layer covers the whole review pane (and a tab opened beside it). A **Start review** button sits in the layer's middle. On a narrow window the pane is a drawer, and the layer covers the opened drawer, with *Back to paper* under the button.
- **Nothing under the cover can be reached** until the review starts, by pointer, keyboard or screen reader. The paper reader beside it stays usable, so the paper can be read first.
- ***Start review* is the act's only button.** The Overview's *Open review* and the pane footer's *Open review* are removed, and the Overview stays readable with no review action. A Readiness link for this act reads *Start review*.
- **Recording the start must succeed.** IR-1206 opened the review even when the recording failed. Behind the cover a failed start leaves the review unusable, so the cover stays, says the review could not be started, and offers *Start review* again.
- **Once recorded, the cover is gone for good**, because the seat is no longer unopened. *Claim* is unchanged: an office review nobody holds is claimed first, and then the cover appears.

**Amendment, 2026-11-27 (IR-1341; decided by Hermoine Zozobrado; Accepted 2026-11-27 by Lee Jasmin Adolfo with PR #1028's merge, as relayed by Hermoine Zozobrado): the reader's Comment waits for the review to start.** Transcribed by an agent. The paper reader beside the IR-1336 cover stays readable, but until the viewer's own review is started, and claimed first where it is an office review nobody holds, its **Comment** is shown greyed out with *"Start your review to comment"*. The C shortcut and *Comment on this document* do nothing until then. Reading, finding and highlighting are unchanged. This is a screen rule; what the server allows is unchanged.

**Amendment, 2026-11-27 (IR-1340; decided by Hermoine Zozobrado; Accepted 2026-11-27 by Lee Jasmin Adolfo with PR #1025's merge, as relayed by Hermoine Zozobrado): every reviewer finishes with one *Finish review…*, and *Add a colleague* sits under the viewer's own office.** Transcribed by an agent.

- **RDCO's footer has one *Finish review…*,** as every other office and the Adviser have. *Accept & publish…*, *Keep unlisted…*, *Request changes…* and *Reject…* are no longer footer buttons or menu items; RDCO chooses them in the *Finish review* dialog, which opens with no verdict chosen beyond its usual default. What each verdict does, and when the server holds it, is unchanged.
- **An embargo that holds publishing is still said in the footer,** under *Finish review…*, with *Release embargo…* for a viewer allowed to release it. *Finish review…* itself is not held, because the other verdicts need no release.
- ***Add a colleague* leaves the footer's menu.** In Details → Reviewers it is a **+ Add a colleague** link under the viewer's own office, the party of their open office seat, and only where `add_reviewer` is granted. It opens the same add-reviewer dialog (§4), and stays separate from *Request review* (ADR-047).

**Amendment, 2026-11-27 (IR-1339; decided by Hermoine Zozobrado in a design session; Accepted 2026-11-27 with PR #1023's merge): a published paper reads like anyone's, unless its review is asked for.** Transcribed by an agent. Under the IR-879 amendment above, a participant gets **Overview · Review** on a published paper wherever they open it, Discover included. There is no Paper tab, so an author can't read their own published paper as its readers do. Because Review keeps text selection for review comments (IR-1326), they also can't save highlights or notes on it, or ask IRIS about a passage.

- **Opened from anywhere else** (Discover, search, a citation, a notification, reading history, Saved, any `/records/<id>` link), a participant sees a published paper as a reader does: **Overview · Paper**, with no Review tab, no Versions picker and no review rows in Record details.
- **Opened for its review**, the page shows **Overview · Paper · Review**. My Library's My Research rows open it on Review. My Reviews opens it at Overview, as IR-1135 decided, with Review beside it. The office console opens it on Review. An address asks for the review with `?review=open`, `?section=review`, `?section=files` or `?documents=open`, so older links keep working. Moving between tabs keeps `?review=open`, so the Review tab stays.
- **Before publication nothing changes.** Participants keep **Overview · Review**, since there is no reader's view of an unpublished paper.
- **Who may do what does not change.** No endpoint or capability changes. The server still sends the review and the versions to whoever may read them. The address only decides what the page shows. Actions the server offers an owner (Edit details, the embargo and contact person cards) stay where they are.
- *Rejected that day: keeping the Review tab on every address (option A).* It keeps the history one tab away from any link. But from Discover the author's page would still not be the page its readers see, and the owner asked for exactly that.
- *Cost accepted:* a participant who is sent a plain link has no way to the review from that page and goes to My Library or My Reviews for it.

### 11. Lifecycle

`pipeline_status` stores:

| Value | Meaning |
|---|---|
| `draft` | not yet submitted |
| `in_review` | in the workflow |
| `approved` | an accepted Proposal (resting state) |
| `published` | in Discover |
| `completed` | a Thesis/Project accepted by RDCO and kept unlisted |
| `rejected` | Archived |
| `pending_delete` | awaiting a delete decision |

`workflow_state` (derived, from ADR-021 §4, with intake removed) is the first rule that matches:

1. `awaiting_resubmission`
2. `awaiting_document`
3. `submitted`: the Adviser's seat is not yet opened
4. `final_review`: RDCO holds the record
5. `in_review`

A decision still closes the record's other open work (ADR-021 §12). A decision is still refused while any resubmission request is open.

**Correction, 2026-11-04.** "A decision is still refused while any resubmission request is open" no longer holds for RDCO. Its Decision withdraws open Revision requests (ADR-047 §5, `apps/reviews/decisions.py:238-239`). It still holds for the Adviser's rejection and for a Proposal's decisions. **`completed` (Unlisted) is no longer terminal:** RDCO may publish it later (ADR-047 §10, 2026-11-04).

**Amendment, 2026-10-09 (project lead, IR-270): how a Decision moves the status, and a stale dialog.**

- **The status is written by `decisions.decide()` directly**, as `routing.enter_at_adviser()` writes `in_review`: `published`, `completed` or `rejected`. The legacy transition table has no edge out of `in_review`, and `lifecycle.apply()` would run `shadow.sync()`, which closes assignments as *completed* where a Decision withdraws them. These are the only two `pipeline_status` writes outside `apply()`; IR-260's cutover folds them in.
- **A Decision is never taken on a record that moved since the dialog read it.** Record detail's `decision.token` is a digest of the latest version, the active assignments, the open seats and the open document requests. `decide/` requires it, and a record whose token no longer matches is refused with **409** and the fresh `decision` block, so the dialog shows what deciding would close now and keeps the typed text. The decider decides again deliberately.
    - *Rejected:* re-checking the rules at submit time only. A Decision would then withdraw whatever appeared meanwhile, unseen, which is what "never submits into a changed state" (IR-143) forbids.

### 12. Tests that pin the decisions

Each rule above has a test at the REST seam Lee confirmed for IR-255:

- A Thesis that the Adviser accepts and publishes is `published` with **no** RDCO assignment ever created.
- A Thesis routed to ITSO + IERC gets an RDCO assignment only after **both** complete, and never after only one.
- An office assignment with two seats does not complete until both are `done`.
- A member of another office cannot claim.
- A non-coordinator cannot assign.
- Clearance-aware: IERC requests a revision after ITSO cleared. The new version resets IERC only, and ITSO's clearance and seat survive. Under `RESTART_ALL`, both reset.
- Continuing a Proposal creates a linked `draft`, leaves the Proposal byte-identical, and refuses a second continuation.
- A stranger gets the summary of a Discoverable Proposal, a 404 on `/records/<id>/` and on its manuscript, and **no** Ask IRIS citation of it.
- A non-participant gets a 404 on the review timeline. A participant who is not an owner sees it. *Per the IR-419 amendment under §10: a caller `may_read_review` refuses gets a 404 from the discussion endpoint and `review_comments: null` from the tracker.*
- An owner who is also named as Adviser is refused at submission.
- `capabilities` for each role × state matches the action endpoints' own refusals. This is one table-driven test, so the rendering hint cannot drift from the authority.

### 13. Migration

The migration is additive first, following ADR-021 §7's expand/contract plan.

- **New tables:** `ReviewerSeat`, `RecordVersion`, `ReviewComment`, `PublicComment`.
- **New fields:** `Record.derived_from`, `proposal_visibility`, `User.is_office_coordinator`, `Review.version`. (`collaboration_note` was dropped by the 2026-09-26 amendment to §8.)

**The backfill:**

- **Seats.** One seat per existing active assignment. It goes to `record.adviser` for Adviser assignments, and to the most recent reviewer of that party where one exists. Otherwise it is left seatless, which puts it in the pool.
- **Versions.** v1 per submitted record, from its current manuscript upload. Older uploads become earlier versions only where their dates bracket a recorded resubmission. Nothing is invented.

**Amendment, 2026-10-08 (project lead, IR-416): the version backfill.** No older manuscript is recorded anywhere (§5 *Amendment*), so the "older uploads" clause can never apply. The backfill is, per non-draft record:

- **never resubmitted** (`resubmission_count = 0`): one **v1**, `submission`, naming the current manuscript;
- **resubmitted k times**: one version numbered **k + 1**, `revision`, dated `last_resubmitted_at`, naming the current manuscript. No v1…vk rows are made up, so that history starts at v(k + 1), and the next resubmission writes v(k + 2).

The rules that apply to both:

- Records made by import, seed or `load_corpus` get a version with no `created_by`.
- A record with no manuscript gets a version with none.
- **Every existing `Review.version` stays null**, as IR-257 left `Review.assignment`. Dating a review against a reconstructed version would invent the link.
- **In-flight records at `intake`.** Where the record has an Adviser, an Adviser assignment is opened and the intake assignment is withdrawn with reason "ADR-032: intake retired". Records **without** an Adviser are listed by a management command for a person to assign. They are never guessed.

## Alternatives Considered

**Keep Intake & Triage and add the Adviser in front of it.** Rejected. Two gatekeepers would both have to decide which offices are needed, and the one who has read the paper would be overruled by the one who has not.

**RDCO decides every Thesis/Project, even with no specialist review.** Offered to the project lead and not chosen. It keeps a single institutional gate on Discover, at the cost of an RDCO hand-off on every ordinary thesis.

**Route to a named person only, with no office pool.** Offered and not chosen. An Adviser rarely knows who at ITSO should look, and a pool with claim/assign matches how offices already share work. Nomination keeps the named-person path for the Adviser who does know.

**Add a reviewer FK to `RecordAssignment`, with one row per person.** Rejected. "The office has it but nobody has claimed it" becomes a row with a null reviewer that competes with the per-(record, party) uniqueness, and "ITSO's clearance" would be spread over several rows. Seats keep the office-level fact and the person-level fact apart, as ADR-021 kept assignment apart from clearance.

**Mutate a Proposal into a Thesis.** Rejected. It destroys the Proposal's own review history, and "the Proposal was accepted" stops being a fact that can be shown.

**Copy the Proposal's history into the Thesis.** Rejected. It duplicates facts and would drift. A link is enough.

**Make a Discoverable Proposal fully readable.** Offered and not chosen. The idea is not yet protected, and the manuscript is where the IP is. A summary is enough to start a collaboration.

**Role-keyed pages** (`AdviserPaperView`, `ITSOReviewView`…). Rejected in the session. With six roles and several states the pages would drift, and a role name says less than "can this user do X to this record now".

**Show the review discussion to reviewers only.** Not taken as the default (§7). The author has to answer the review, and one shared thread is what a pull request is.

## Decision Rationale

The session's central correction: **the person who has read the paper decides whether anyone else needs to.** The Adviser becomes entry point, academic reviewer and router. Specialist review happens because a reader saw a reason, not because a record type prescribes it, and RDCO's scarce time goes only to records that actually raised an institutional question.

Everything else follows from taking that seriously at CIT-U's real staffing. An office is several people, so seats. A revision is something you want to look back at, so versions. A proposal grows into a thesis, so lineage. Once the actions available depend on seat, party, state and ownership together, a role name cannot drive the UI, so capabilities.

What is kept matters as much. Assignment, routing, resubmission requests and clearance-aware reset are already built, and they carry ADR-003's contribution. This ADR changes who enters, who decides and who sits in a seat. It does not change how a revision preserves peer clearances.

## Consequences

**Positive:**

- An ordinary thesis goes Adviser → Discover with one reviewer and no hand-off.
- Offices are only asked when there is a reason, and a named person is responsible for every open seat.
- Revisions are browsable, and every review says which version it judged.
- Proposal → Thesis history survives without copying.
- The collaboration feature gets a real, consented surface.
- One Paper View, one permission source.

**Negative:**

- **Adviser authority grows.** An Adviser can now publish a Thesis to the institutional catalogue alone. The only checks are the rule that the Adviser is not an owner (§1), and the record's full history.
- **New models and a second read path.** Four new models, five new fields, and a summary read path that must be kept narrow deliberately.
- **Re-planning.** IR-255's unbuilt subtasks need re-planning (§14), and the IR-259 tracker work needs its Intake row removed.
- **A record can still bounce between offices indefinitely**, as ADR-021 recorded.

**Risk.** Adviser-only publication makes a stale or absent Adviser a blocker for the whole record. There is no triage fallback. A coordinator-level "reassign Adviser" is not in this ADR, and the first time an Adviser leaves mid-review is the trigger to add it.

## MVP Impact

The following are **workflow, and thesis-critical**:

- adviser-first entry
- seats, pool, claim and assign
- versions
- lineage
- the capability-driven Review mode
- the review timeline

These are **supporting, and cut first under the CLAUDE.md Scope rule**:

- public discussion
- Discoverable Proposals and the Proposals section of Discover

**Rough effort:** ~12–15 dev-days on top of what IR-255 has already delivered. That is partly offset by work it deletes: the intake queue, intake triage UI, and the Proposal complete act.

## SaaS Impact

Neutral to positive. The routing graph and the entry party remain configuration (ADR-002). An institution that does want triage could configure an entry party other than `adviser`. That is not built, and CIT-U-only scope means it is not planned.

## Security Impact

**New authority:**

- An Adviser may publish.
- Office members may claim.
- Coordinators may assign.

Each authority is a named predicate in `core.permissions`, checked at the endpoint, and never inferred from the `capabilities` list.

**New surfaces:**

- **The summary read path for Discoverable Proposals.** Its serializer is allow-listed, and a test fails if a file, version or review field appears on it.
- **Public comments.** Stored text, rendered escaped, and hideable.

**Review discussion** is record data gated by `is_record_participant`. It refuses with a 404, per IR-153. *Amended 2026-10-30 (IR-419, under §10): read under `may_read_review`, written under `is_record_participant`. The refusal is the same 404 as a missing record.*

**Acting on a review takes a seat that was not withdrawn**, and a removed Adviser reads none of the review, published or not. *Amended 2026-11-18 (IR-1226, under §10): until then a withdrawn seat still counted toward `is_record_participant`, so someone taken off a paper kept acting on it, and a replaced Adviser read the whole review once the paper was published. Document requests and office files were open to any member of an office whose review was running.*

**Office attachments** are PDF, Word (`.docx`), PNG or JPG, checked by name and by their first bytes. *Amended 2026-11-18 (IR-1220, under §10): they took any type until then, so an SVG or an executable could be stored.*

**No change** to `visible_to()` or to Ask IRIS retrieval.

## Deployment Impact

Migrations only (§13). Test them against a copy of the seeded database. Back up `postgres_data` before applying them to the pilot.

## Research Impact

**ADR-003's contribution is unchanged, and easier to show.** A Thesis routed to ITSO and IERC, where IERC requests a revision, demonstrates the preserved clearance directly. The versions and timeline now make it visible to a panel without reading the database.

**For ADR-004 / ADR-011:**

- Adviser-only records have no parallel clearance to preserve, so the controlled comparison must be run on specialist-path records.
- Route length now varies by reviewer choice. ADR-021 already recorded that variance, and it is sharper here.
- `ReviewerSeat.opened_at` gives the time-on-task measurement a real start point.

**The CMMN positioning question** (ADR-021 §Research considerations) is still open, and is sharper now that routing is chosen by readers.

## Related Requirements

FR-M5-01 · FR-M5-03 · FR-M4 · NFR-R3 · NFR-S4. These are stable labels only.

## Related Tasks

- **This ADR:** IR-373.
- **Built foundation:** IR-255 (parent), IR-256, IR-257, IR-258, IR-259, IR-262, IR-263.

### 14. How the unbuilt IR-255 subtasks change

| Ticket | Was (ADR-021) | Becomes |
|---|---|---|
| IR-261 | route, with intake as initial router | **Every record type enters at the Adviser.** Route from Adviser-accept, office to office, and RDCO to office. Targets land in pools. Adds nominate. |
| IR-268 | queues per party incl. Intake & Triage | **My Reviews** over seats: To review · In review · Done. Office pool with claim/assign. |
| IR-269 | clear / finding, hand-back | Holds. Office completion = all seats done. Hand-back opens RDCO only on the specialist path. |
| IR-270 | RDCO decides every Thesis/Project | RDCO decides specialist-path records only. Adds *accept & publish* for the Adviser on the non-specialist path. |
| IR-271 | Adviser **or RDCO** decides and **completes** a Proposal | Adviser alone: revise / reject / accept. **Complete retired.** Continuation moves to a new ticket. |
| IR-272 | request resubmission | Holds. The request records the version it was made against. |
| IR-273 | resubmit and reset | Resubmit **writes a `RecordVersion`**. Only the requesting seats reopen. |
| IR-260 | cutover incl. `rdco_intake` → `intake` rename | Cutover retires intake instead of renaming it (§13). New submissions enter at the Adviser, and an owner named as Adviser is refused. |
| IR-274 | delete the old pipeline | Holds, and also deletes the intake queue and UI. |

**Re-planned 2026-09-26.** Each ticket above has been rewritten in Jira to this column, relabelled `not-ready` until the tickets it now depends on exist, and has its frontend acceptance criteria held for the frontend redesign specification.

**Amendment, 2026-11-12 (IR-1047; decided in a design grilling with Lee Jasmin Adolfo, proposed, awaiting the project lead's review): an owner discards a revised manuscript that no version carries yet.** §5's Amendment let an owner upload a revised manuscript while a revision is asked for, and kept it from every reader but the owner until the new version is submitted. Until now the only ways back to the submitted file were to upload another, or for the last open request to be withdrawn (`restore_submitted_manuscript`).

- **One owner act, `POST /records/<id>/discard-revised-manuscript/`**, runs the same restore: the record's manuscript is the latest version's again and the dropped upload's pending extraction is deleted. It answers with the record detail. A caller who is not an owner is a 403 (404 for a record they cannot see); no open revision request, or nothing unsent, is a 400 that says which.
- **Offered by a capability, `discard_revised_manuscript`**, to an owner while a revision is asked for and `manuscript_unsubmitted` is true, so a screen never decides who may discard.
- **Only the manuscript.** Edited details and uploaded documents are saved as they are made and are not staged; documents already have a per-version remove in Files. The discarded file stays in storage, as every manuscript file does.
- **Recorded, not announced.** One `REVISION_DRAFT_DISCARDED` audit event (`version`, `discarded_revision`). Nobody is notified: reviewers never read the upload and their chunks were never replaced.

**New tickets, to be created after the frontend redesign specification is reconciled:**

- seats, pool and coordinator
- record versions and the version picker
- Proposal continuation and lineage
- capabilities payload (IR-418; Paper View modes belong to F5 / IR-411)
- review timeline and `ReviewComment`
- public discussion
- Discoverable Proposals and the Discover Proposals section

The UI specification is [`docs/ui-ux/16-paper-view-and-review.md`](../ui-ux/16-paper-view-and-review.md).
