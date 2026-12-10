# ADR-063: RDCO sets each record type's requirements and Templates, Advisers share proposal Templates, and Guidelines shows them

## Status

**Accepted on merge** — 2026-11-08. The decisions are Hermoine Zozobrado's, from a design session under IR-969 on 2026-11-07 and 2026-11-08. Merging this PR records acceptance by Lee Jasmin Adolfo, the project lead, as relayed by Hermoine Zozobrado. Not built yet: IR-971 to IR-975 build it.

It **amends [ADR-051](051-system-admin-account-deletion-and-consent.md)** decision 16, the System Admin's role description and its shared `/notices` page: only RDCO publishes a Notice (decision 9). It **reverses [`institution_configuration_boundary.md`](../institution_configuration_boundary.md) C7**, which kept upload slots per record type as deployment-time configuration with no configuration screen (decision 1). It **restores labels** that migration `documents/0005` removed, under a rule that keeps that migration's point: a label never blocks submitting (decision 3).

**Amended 2026-11-13 by [ADR-066](066-ip-applications-beside-publishing.md) (IR-978; Accepted).** A slot can belong to an IP application of one kind, or to a commercialization application, instead of a record type, and Setup manages those lists too. The IP slots and the Commercialization Assessment leave the Thesis/Research and Project submissions, Intellectual Property Application Status is removed, and a Proposal keeps only Patent Search Report and Commercialization Initial Assessment (ADR-066 decisions 20–23).

**ADR-066 was superseded on 2026-11-28, so that amendment fell with it.** [ADR-068](068-tbi-is-a-specialist-office.md)'s amendment of 2026-12-01 (IR-977; Accepted) keeps the Commercialization Assessment on the submission and Optional, not Required as decision 12 says.

**Amended 2026-11-14 (IR-972), see [Amendment](#amendment--2026-11-14-ir-972-setup-has-two-sections-and-only-rdco-reads-the-notices-history).** Setup has two sections, not three: each record type's description sits inside that type's Requirements & Templates tab. Only RDCO reads the Notice's past versions.

**Amended 2026-12-06 (IR-1366; Accepted, 2026-12-06, Ashlee Sean), see [Amendment](#amendment--2026-12-06-ir-1366-advisers-set-their-own-required-documents).** An Adviser keeps their own list of required documents, each with its own Template and purpose, shown on their advisees' papers beside RDCO's list. **Not built; superseded for FR-2.9 by IR-1381's request templates, Ashlee Sean, 2026-12-10.** A reviewer attaches a Template to one document request instead ([ADR-022](022-explicit-document-requests.md) Amendment 11); SRS v3 FR-2.9 now specifies that.

**Amended 2026-12-08 (IR-1380; Proposed), see [Amendment](#amendment--2026-12-08-ir-1380-rdco-adds-renames-and-retires-record-types).** RDCO adds, renames, retires and restores record types of its own. Proposal, Thesis / Research and Project stay fixed, and every type RDCO adds follows the Thesis / Research rules.

It leaves [ADR-018](018-conditional-parallel-office-routing.md) and [ADR-022](022-explicit-document-requests.md) standing, since offices still ask for what they need through document requests. It does not bring back IR-118's request presets, which stay deferred.

## Context

People preparing a Proposal, Thesis / Research or Project have no place in IRIS to see what documents each type asks for, or to download the forms and formats they should follow. RDCO, which owns those forms, has no screen to say so, and Advisers can't share their own proposal formats.

IRIS already holds the list. Each record type has named upload slots (`documents.UploadSlot`), 41 in all, seeded by `documents/0003` from the institution's workflow documentation. They are identical to IPAMS's `Upload` list, the system IRIS replaces. Migration `0005` (IR-118) made every slot optional, because the seeded Required flags described a completed file rather than a submission. The flags couldn't all be satisfied: a paper doesn't need a Patent Draft, Utility Model, Industrial Design, Trademark and Copyright at once. Some items are KTTO's own outputs. And ADR-018 makes documents something an office asks for at the stage it needs them. IPAMS never enforced its list either: "(optional)" was only part of two names.

RDCO's requirements sheet, reviewed in the session, marks some documents Required and some Optional for each type.

## Decision

### Requirements

1. **A Requirement is the existing upload slot, and RDCO edits it in IRIS.** No second list is built. A slot gains a description, an order within its record type and at most one current Template. RDCO adds, edits, reorders and removes requirements per record type. Whatever RDCO sets shows at once wherever slots show (decision 6). This replaces C7's deployment-time configuration for slots only; offices, deciders and record types stay as C1–C4 describe them.
2. **Requirements are per record type only:** Proposal, Thesis / Research and Project, the same for every college. Per-college lists are not built. New record types are not configurable here (IR-976, post-MVP), because each type carries workflow rules: who reviews it first, who decides it (ADR-047) and whether it needs a Proposal.
3. **Each requirement is labelled Required or Optional, and the label never blocks submitting.** A Record with an empty Required slot is accepted, as today. The label tells people what RDCO expects; an office that needs a missing document asks for it through a document request (ADR-022). Enforcing the label would bring back `0005`'s problem, a student stopped by a document they can't produce yet, and would reverse ADR-018.
4. **The Manuscript is a fixed first requirement of every record type.** It is the paper itself (`Record.manuscript`), not a slot. It is always shown first and labelled Required, and that is already the one thing submitting requires. RDCO can edit its description and Template, but not remove it or make it Optional.
5. **Removing a requirement never loses a file.** A requirement that any Record has uploaded to is hidden: it leaves Setup's list, Guidelines, Publish and new document requests, and the files stay on their papers under its name. A requirement nobody has used is deleted.

### Where requirements and Templates show

6. **Compact slots, in Publish and in Paper View.** Each requirement shows as one compact row: name, label, a Template link and a small Upload button. This replaces today's large per-slot cards with their own drop zones (`DocumentCard` in `FilesSection`). Publish, which asks only for the manuscript today, lists the record type's requirements this way. A document request shows the requested slot's Template. Publish links to Guidelines and points out the chosen Adviser's Templates.
7. **Guidelines** (`/guidelines`) is a page every signed-in person reaches from the main sidebar, Publish and Help. It has one section per record type: its description, then its requirements with their labels, descriptions and Template downloads. The Proposal section also lists Advisers' Templates, with a search by Adviser. Guidelines only shows and downloads; it changes nothing.

### Templates

8. **A Template is a file people download and follow.**
   - **Accepted types:** PDF, `.doc`, `.docx`, `.odt`, `.xls`, `.xlsx`, `.ods`, `.png`, `.jpg` and `.jpeg`, up to 50 MB.
   - **Refused:** everything else, including slides, plain text, `.csv`, archives, video, programs, scripts and web pages.
   - **Delivery:** a Template is always served as a download, never opened inside IRIS.
   - **Versions:** only the newest Template of a requirement, or of an Adviser's entry, is offered. A replacement is audited, and the old file is not offered again.

   **Advisers' Templates.** An Adviser has a **My Templates** page for Proposal Templates, each with a title, a short description and a file, in any number and in the Adviser's order. RDCO cannot remove an Adviser's Template. An Adviser's Templates stop showing everywhere while the Adviser is suspended, after their account is deleted, or once they no longer hold the Adviser role. They are separate from RDCO's requirements and never change them.

### Setup and the Notice

9. **RDCO's Setup page** (`/rdco/setup`), for every RDCO account, has three sections:
   - **Requirements & Templates**, per record type.
   - **A description for each record type**, shown at the top of its Guidelines section. For example, a Thesis / Research needs a Proposal first, and a Project covers projects and other outputs.
   - **The Notice.** **Only RDCO publishes a Notice version.** This amends ADR-051 decision 16, which let RDCO or the System Admin publish. The System Admin no longer publishes, but it sees every publication in the Audit Log: who published, when, and which version. ADR-051 decision 17 stands: a published version never changes. ADR-051's shared `/notices` page becomes Setup's Notice section.

   Setup is not "Settings": `/settings` stays each person's own page.
10. **Descriptions are plain text.** Line breaks are kept and web links become clickable. There is no formatting, the same rule ADR-051 decision 17 applies to the Notice.
11. **Every change is audited:** adding, editing, reordering or removing a requirement, replacing or removing a Template, editing a record type's description, every My Templates change, and publishing a Notice. Downloads are not logged.

### Starting data

12. **The list starts as IRIS's current 41 slots, which match IPAMS.**
    - **Labels:** taken from RDCO's sheet where a document appears there, and Optional otherwise. Required means Thesis Revision Form; Patent Search Report for Proposal and Project; and Intellectual Property Application Status, Commercialization Assessment, Community Extension, Publication / Conference Presentation / Both, and Release Form for Thesis / Research and Project.
    - **Descriptions:** start from the sheet's notes, naming an office rather than a person. For example, "Coordinated with the TBI" replaces a staff member's name.
    - **Templates:** none at first. The sheet's "sample from IE" for the Thesis Revision Form becomes a Template when RDCO uploads one.

    RDCO corrects all of these from Setup.

## Alternatives Considered

- **A separate Guidelines list, not connected to submissions.** Simple, and editing it could break nothing. Rejected: the same documents would be described in two places that drift apart, and a Template would never reach the person at the moment they upload or are asked for that document. IR-118 also warns against a second requirements system.
- **Enforce Required at submission.** It would make the label mean something. Rejected: `0005`'s reasons still hold. A list RDCO hasn't yet corrected would block students on documents that don't exist yet, and ADR-018 already gives offices the act of asking.
- **Per-college requirement lists** (the older `docs/document_requirements_architecture.md` proposal). They would fit a Fine Arts thesis and a Computer Studies thesis differently. Rejected for now: no office has asked for it, and it needs a rule for which list applies. A later ADR can add it.
- **Copy IPAMS's labels** (everything without "(optional)" Required). Rejected: IPAMS had no labels, only two names containing "(optional)". Read as Required, that list marks all four IP types and Patent Draft Required on every Thesis.
- **A combined "Configuration" area, or RDCO's setup inside `/settings`.** Rejected: `/settings` is personal, and each RDCO page already does one job.

## Decision Rationale

One list, the slot, is what people upload into, what offices request and what Guidelines describes, so a description or Template written once reaches all three. Labels that inform but never block restore the information RDCO's sheet carries without repeating `0005`'s mistake. Making requirements RDCO's data rather than deployment configuration fits who owns them: the people who change the forms are RDCO, not a developer.

## Consequences

- C7 in the configuration boundary is no longer deployment configuration. Requirement changes need no release, and no review either, beyond the audit trail.
- A wrong Required label misleads until RDCO corrects it, but it cannot stop anyone.
- The four separate IP-type slots and the old-list items stay until RDCO removes them. Removing one with files only hides it (decision 5).
- The System Admin loses an act ADR-051 gave it. IR-799 changes to match, and IR-972 tracks it.
- Advisers' Templates are visible to every signed-in person, so an Adviser shouldn't put anything private in one.
- **Not decided here, each a follow-up story under IR-671:**
  - configurable record types (IR-976, post-MVP);
  - a TBI (Technology Business Incubator) office (IR-977). IPAMS put TBI in KTTO's step, but IRIS will make it its own specialist office;
  - a KTTO-owned IP application flow, For Application → Reviewed → Filed → Approved / Disapproved (IR-978). *Superseded 2026-11-28 (IR-1355): there is no separate application; ITSO sets each IP document's status in the main paper flow (IR-1356), and the slots stay on the submission.* IPAMS had only a status dropdown on every document;
  - a TBI-owned commercialization review with recommendations (IR-979).

## MVP Impact

Built under IR-969, not labelled MVP-required.

## SaaS Impact

Another institution sets its own requirements and Templates from Setup, with no deployment change, which narrows what C7 asked an instance to configure.

## Security Impact

- **No new attack surface for the browser:** Templates are only ever downloaded, with no inline rendering. Scripts, programs, web pages and archives are refused.
- **No malware scan yet:** uploads aren't scanned until IR-666, so a Template carries the same risk any uploaded document does today. It's limited to the people RDCO and Advisers already are.
- **Access:** Setup is RDCO-only, My Templates is the Adviser's own, and Guidelines is signed-in only. Every route is declared in the access matrix.

## Deployment Impact

One migration adds the slot description, order and Template, and the record type description. One data migration sets decision 12's labels and descriptions. Both are reversible.

## Research Impact

None on the clearance-aware resubmission comparison: labels never block, so submission and review behave as before.

## Related Requirements

FR-M2-01 (stable label only).

## Related Tasks

IR-969 (spec), IR-970 to IR-975 (build), IR-118 (request presets, still deferred), IR-799 (Notice publishing), IR-976 to IR-979 (follow-ups).

## Amendment — 2026-11-14 (IR-972): Setup has two sections, and only RDCO reads the Notice's history

The decisions are Hermoine Zozobrado's, made on 2026-11-14 while building IR-971 and IR-972.

**What this changes.** Decision 9 said Setup has three sections: Requirements & Templates, a description for each record type, and the Notice. Setup has **two**:

- **Requirements & Templates.** One tab per record type. Each tab holds that type's description, shown at the top of its Guidelines section as decision 9 says, and then its requirements.
- **The Notice.**

A switch at the top of the page chooses the section, and the address keeps it (`?section=notice`). The description belongs beside the requirements it describes: both are about the same record type, so RDCO edits them in one place.

**What this adds.** Decision 9 said the System Admin no longer publishes, and sees every publication in the Audit Log. It did not say whether the System Admin still reads past versions. **It does not.** Only RDCO reads the Notice's history, on Setup. The Audit Log records who published, when, and which version, but not the text. The current version stays readable by everyone. The System Admin's view of ADR-051's shared `/notices` page is removed. An old `/notices` link takes RDCO to Setup's Notice section and the System Admin to the Audit Log, filtered to Notice publications.

**What stands.** Everything else in decision 9 is unchanged: only RDCO publishes, every publication is audited, and a published version never changes (ADR-051 decision 17).

## Amendment — 2026-11-19 (IR-974): the System Admin has no Guidelines link

The decision is Hermoine Zozobrado's, made on 2026-11-19 while building IR-974.

**What this changes.** Decision 7 said Guidelines is a page every signed-in person reaches from the main sidebar. **The System Admin's sidebar has no Guidelines link.** Its sidebar is its administration (Users, Audit Log, Account Deletions, Reported comments, Retention), and it neither publishes nor reviews. Every other role has Guidelines as its last Main link, after Calls & Conferences.

**What stands.** Guidelines stays open to anyone signed in, the System Admin included, by link or address: only the sidebar link is left out, as it already is for Ask IRIS and Calls & Conferences. Help and Publish link to it as decision 7 says.

## Amendment — 2026-12-06 (IR-1366): Advisers set their own required documents

**Status: Accepted, 2026-12-06, Ashlee Sean** (as drafted). **Not built; superseded for FR-2.9 by IR-1381's request templates, Ashlee Sean, 2026-12-10.** Drafted by an AI agent (Claude Code) under IR-1366, so that SRS v3 (FR-2.9) and SDD v3 can specify it; Ashlee Sean accepted it in that session. Where it differs from decisions 1, 6, 7 and 8 above, it wins.

**Where it comes from.** At the MVP's presentation on 1 December 2026, the SE2 professor, who acts for RDCO and is also an Adviser, advised orally that **Advisers should be able to require their own documents, each with its own template and purpose, separate from RDCO's list**. For example, an Adviser could ask students doing software-engineering research for an SRS and an SDD. The team chose to specify it in v3 (Ashlee Sean, 2026-12-06, as part of the MVP validation's scope; SRS v3 Section 2.6).

**What exists today.** RDCO alone sets each record type's requirements (decision 1). An Adviser's **My Templates** are Proposal Templates that are only shared: no paper points at one, and they never change RDCO's list (decision 8). During a review, any reviewer, the Adviser included, can ask an individual paper for documents (ADR-022). Nothing lets an Adviser keep a standing list that every advisee's paper shows.

### Decisions

A1. **An Adviser's requirement is an upload slot, as RDCO's are (decision 1).** It is the same `UploadSlot`, with a new nullable owner, `adviser`, and with `record` empty. RDCO's requirements have no `adviser`. So an Adviser's requirement is uploaded into, requested and shown with no second mechanism: uploads, held uploads, document requests (ADR-022), the scan (ADR-074) and the Documents tab treat it like any other slot.

A2. **Per record type, chosen by the Adviser.** An Adviser adds a requirement to one or more of Proposal, Thesis / Research and Project. Each requirement has a name, a purpose (its description, plain text as in decision 10), a Required or Optional label, at most one current Template (decision 8's file rules) and a place in the Adviser's list. There are no per-college or per-area lists, as decision 2 already says for RDCO.

A3. **It shows on the papers the Adviser advises, and only there.** A paper shows its record type's RDCO requirements first, then its named Adviser's requirements for that type, under the Adviser's name. It shows them in Publish once the Adviser is chosen, in the Documents tab and in Paper View. Whatever the Adviser changes shows at once on every such paper, submitted or not, as RDCO's changes do.

A4. **The label never blocks submitting (decision 3 stands).** An empty Required slot of the Adviser's does not stop a submission. The Adviser enforces it the way they already can: by not sending the paper on, by *Request changes*, or by a document request for that slot.

A5. **The Adviser owns the list.** Only that Adviser adds, edits, reorders or removes their requirements. RDCO does not edit them, as with My Templates (decision 8). Removing a requirement any paper has a file in hides it, and the files stay (decision 5).

A6. **When the Adviser changes or leaves.** If a paper's Adviser is replaced, the old Adviser's requirements leave that paper and the new Adviser's appear; a file already uploaded stays on the paper under its slot's name (decision 5). The Adviser's requirements stop showing everywhere while they are suspended, after their account is deleted, or once they no longer hold the Adviser role, as their Templates do (decision 8).

A7. **Where the Adviser manages it.** **My Templates** becomes **My Requirements & Templates**, with two sections: the Adviser's requirements, per record type, and their shared Proposal Templates, which are unchanged. Guidelines (decision 7) gains each Adviser's requirements beside their Templates, with the same search by Adviser.

A8. **Audited** like decision 11: adding, editing, reordering or removing an Adviser's requirement, and replacing or removing its Template.

### Alternatives considered

- **Leave it to document requests (ADR-022).** It needs no change. Rejected: a request is per paper and only once a review is open, so the student learns what the Adviser wants after submitting, which is what the professor asked to avoid.
- **A separate Adviser list that is not an upload slot.** It would leave RDCO's model untouched. Rejected: the files would need a second place to live, and decision 1's reason (one list people upload into, offices request and Guidelines describes) applies to an Adviser's list too.
- **Let an Adviser's Required label block submitting.** It would make "require" literal. Rejected: decision 3's reason holds. A student would be stopped by a document they cannot produce yet, and the Adviser already reviews first (ADR-032).
- **Let RDCO approve each Adviser's list.** RDCO would keep control of everything a paper asks for. Rejected at acceptance: it adds a queue for RDCO, and the Adviser is already the first reviewer of these papers.
- **Let an Adviser target a requirement at some advisees only** (for example by Area). It would fit an Adviser whose advisees do different kinds of research. Rejected at acceptance: a requirement applies per record type to every paper that Adviser advises, as A2 says.

### Consequences

- `UploadSlot` gains `adviser` (nullable). One migration, reversible. When the Adviser's account is deleted, their requirements are hidden as in decision 5: a slot never loses its files, and never loses its owner and turns into one of RDCO's requirements.
- `slots_for_record` adds the named Adviser's listed slots for the paper's type, while that Adviser shows (`open_profiles`).
- Setup (RDCO) is unchanged and does not list Advisers' requirements.
- The access matrix gains the Adviser's requirement routes, each the Adviser's own.
- Research impact: none on clearance-aware resubmission. Labels still never block, and an Adviser's slots are requested and uploaded like any other.

**Settled at acceptance (Ashlee Sean, 2026-12-06):** RDCO does **not** approve an Adviser's list, and there is **no** targeting by Area or any other subset: a requirement applies per record type to all of that Adviser's papers.

**Related:** specified as SRS v3 FR-2.9 and SDD v3 Section 3.2.9 in their text of 6 December 2026 (IR-1366). On 2026-12-10 Ashlee Sean decided that FR-2.9 becomes what IR-1381 built, a Template on one document request (ADR-022 Amendment 11), and that this amendment is not built.

## Amendment — 2026-12-08 (IR-1380): RDCO adds, renames and retires record types

**Status: Proposed** — decided by Hermoine Zozobrado on 2026-12-08, from the MVP validation (Mr. Ralph Laviste, as RDCO). Transcribed by an agent. It is accepted when IR-1380's PR merges with a reviewer's approval. It extends decision 1 (Setup manages each record type's requirements) to the record types themselves.

**The problem.** RDCO asked to set up record types itself. Setup let it manage each type's documents and templates, but only for the three types the seed created; a new kind of paper needed a developer.

**The decision.**
1. **RDCO adds a record type** on Setup with a name, unique whatever the case, and then gives it a description, documents and templates as for any type.
2. **The three defaults are fixed.** Proposal, Thesis / Research and Project can't be renamed or retired, because the review steps find them by name (`RecordTypeName`). Their descriptions, documents and templates can still be changed.
3. **Every type RDCO adds follows the Thesis / Research rules.** The Adviser sends it to RDCO, offices review it, and RDCO publishes it or keeps it unlisted. In code, the rules that named Thesis / Research and Project (`ROUTABLE_TYPES`, `DECIDABLE_TYPES`, `CONTINUATION_TYPES`) now read "any type but a Proposal" (`lifecycle.follows_research_rules`).
4. **RDCO renames its own types, and retires and restores them.** A retired type (`RecordType.retired_at`, `records/0047`) is offered by neither Publish nor Import Records, and Guidelines stops showing it. A paper can't be moved to it, but papers already filed under it keep it and still appear under it in Discover's type filter. Retiring is never deleting: a type papers point to is never removed.
5. **A Proposal continues as any type but a Proposal**, RDCO's own included, and never a retired one. This replaces IR-417's Thesis / Research or Project.
6. **Every change is audited** (decision 11): `RECORD_TYPE_ADDED`, `RECORD_TYPE_RENAMED`, `RECORD_TYPE_RETIRED` and `RECORD_TYPE_RESTORED` (`audit/0035`).

**Rejected alternatives.**
- **RDCO chooses whether a new type works like a Proposal or a Thesis.** More flexible, but it moves the workflow's rules into a setting; the owner chose the Thesis rules for every added type.
- **Delete a type no paper uses.** Retiring covers it and is undone by Restore; a deleted type can't come back.
- **Let RDCO rename the defaults.** The review steps would stop recognising them.

