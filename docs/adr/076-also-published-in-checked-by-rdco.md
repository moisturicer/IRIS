# ADR-076: A paper lists where else it was published, and RDCO checks each entry before it is public

## Status

**Proposed** — 2026-12-08 ([IR-1387](https://citiris.atlassian.net/browse/IR-1387)). Decisions by Hermoine Zozobrado in the MVP-feedback design session of 2026-12-08. Accepted when the IR-1387 PR merges with a reviewer's approval.

## Context

Faculty asked, in the MVP validation, for a Thesis / Research paper to say it **also appeared somewhere else**: a journal, conference proceedings, or a repository such as the ACM Digital Library. Readers then find the published version, and the college can count external publication.

**What already exists, and why it isn't reused:**

| Thing | Where | Why not |
|---|---|---|
| `Publication` | `apps/records/models.py`, from IPAMS | one per paper (a one-to-one), ISBN/ISSN/ISI fields; nothing writes or reads it |
| `Conference` | same | a conference *presentation* (title, date, venue), not a publication; unused |
| `PublicationLevel`, `ConferenceLevel` | lookup tables | empty, with no admin screen to fill them |

Both old models stay as they are. Their rows, if any, are still in the personal-data export.

A paper can appear in more than one place, and owners know where. But an entry shown on a CIT-U paper page reads as CIT-U's claim, so **someone at RDCO checks it first**. RDCO already checks owners' later changes to published papers (download and delete requests sit in the same section).

## Decision

1. **`ExternalPublication`**, many per paper: kind (journal, conference proceedings, repository / index), where (≤300 characters), year (1900 to next year), DOI and link (**at least one**), and an optional level (local, national, international). The level is a fixed list, not the empty lookup tables.
2. **Every paper but a Proposal** can have entries: Thesis / Research, Project and any type RDCO adds ([ADR-063](063-rdco-sets-requirements-and-templates.md) as amended 2026-12-08). A Proposal is never public, so it has nothing to list. A deleted paper's entries can't be changed.
3. **Any owner adds an entry at any time**, including after IRIS published the paper. A new entry is **Waiting for RDCO**; only the owners and RDCO see it.
4. **RDCO approves or declines.** Approving makes the entry public. **Declining needs a reason**, which the owners see on the paper and are told in-app.
5. **An owner's change to an approved entry waits** (stored as `proposed`), and **the approved version stays public** until RDCO approves the change. Declining the change keeps the approved version and shows the owners the reason. An owner's change to a waiting or declined entry replaces it and sends it back to waiting.
6. **An owner removes an entry at once**: removing can't put anything wrong online.
7. **RDCO edits or removes any entry**, and its edit stands at once.
8. **Who sees what:** anyone who can read the paper sees approved entries (no state, reason or proposed change); the owners and RDCO see every entry with where it stands.
9. **Where it shows:** an *Also published in* card in the paper's Record details, with the DOI linked through `https://doi.org/` and the link opened as given. RDCO's queue is a **Publication entries** page in its section, beside Download and Delete requests.
10. **No audit row.** These are not review acts, and the entry keeps who decided and when (`decided_by`, `decided_at`). The owners' personal-data export lists their papers' entries with their state.

**Endpoints:** `GET/POST /records/<id>/external-publications/` (read as the paper is; an owner adds), `GET /records/publication-entries/` (RDCO), `PATCH/DELETE /records/publication-entries/<id>/` (an owner or RDCO), `POST …/<id>/approve/` and `…/<id>/decline/` (RDCO). Record detail offers `add_publication_entry` to owners and `manage_publication_entries` to RDCO.

## Consequences

**Gains:**
- A paper points readers at its journal or ACM version, with a DOI they can follow.
- Nothing unchecked reaches the public page, and a correction never takes the approved version down while it waits.
- Owners can keep entries up to date for years after IRIS published the paper.

**Costs:**
- RDCO has one more queue to watch.
- No check that a DOI resolves: RDCO reads it. A later ticket could look DOIs up.
- The level is a fixed list of three; a different scheme would need a migration.
- The old `Publication` and `Conference` models stay, unused, beside the new one.
