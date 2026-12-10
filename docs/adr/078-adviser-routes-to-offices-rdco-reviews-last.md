# ADR-078: The Adviser sends to the offices or straight to RDCO, and RDCO reviews last

## Status

**Accepted** — 2026-12-11, approved by Ashlee Sean Abac (relayed and recorded by Hermoine Zozobrado) when [PR #1106](https://github.com/moisturicer/IRIS/pull/1106) merged, completing the change [PR #1105](https://github.com/moisturicer/IRIS/pull/1105) began. Proposed 2026-12-10 ([IR-1413](https://citiris.atlassian.net/browse/IR-1413)). Decisions by Hermoine Zozobrado in a design session on 2026-12-10, and §6 revised by her the same night: an office's review is not finished until it clears, so offices no longer record findings.

**Supersedes, in part, [ADR-047](047-rdco-routes-and-decides-at-any-time.md):**

- §1: *Accept & send to RDCO* as the Adviser's only way to accept, and the Adviser's *suggested* offices
- §2: the `adviser` row of the routing graph ("`rdco` only"), and "Only the Adviser's send reaches RDCO"
- §4: "There is no hand-back", for a Record the Adviser sent to the offices
- §5: "it decides at any time", including RDCO deciding while an office reviews and over an office's open Revision request
- [ADR-032](032-adviser-first-review-and-office-reviewer-pools.md) §3-§4 and its IR-269 amendment, in part: an office's *Record a finding*

**Amends:**

- [ADR-043](043-review-turnaround-reminders-and-escalation.md) §1 (as amended by ADR-047): RDCO's clock starts when RDCO's turn opens: at the Adviser's send when it goes straight to RDCO, or when the last office clears.

**Unchanged:**

- ADR-047 §3 (a request names an office or officers in it), §6 (capabilities, with `send_to_rdco` kept as the wire name), §9 and §10
- RDCO may still request an office at its own turn, and offices may still request one another (ADR-047 §2's other rows)
- Only RDCO publishes or keeps a paper unlisted; the Adviser's only Decision on a Thesis/Research or Project is reject
- Proposals: the Adviser alone decides them (ADR-032 §2)
- Clearance-aware resubmission (ADR-032 §5): only the office that asked reviews again; other clearances are kept

## Context

ADR-047 made RDCO the router: the Adviser could only send a paper to RDCO, suggesting offices, and RDCO chose which offices to ask and could decide at any time, even while offices were still reviewing.

That is not how CIT-U moves a paper. The Adviser knows which offices a paper needs (a patentable method, human participants, commercial potential), and RDCO signs off last, once those offices are done. Under ADR-047 every paper waited in RDCO's queue before any office saw it, and RDCO could publish a paper an office was still reviewing.

## Decision

1. **The Adviser sends to the offices, or straight to RDCO, never both.** *Accept & send* (was *Accept & send to RDCO*) lets the Adviser pick one or more of ITSO, IERC and KTTO, each as a pool or named officers, or RDCO alone. Nothing is chosen for the Adviser: both paths start unselected. Naming RDCO with an office is refused: "Send it to the offices that need to review it, or straight to RDCO, not both. RDCO gets it once the offices have cleared it." The Adviser's *suggested offices* are no longer offered; the field stays accepted, and records that carry suggestions still show them to RDCO.
2. **RDCO's turn opens by itself once every office has cleared** (`routing.hand_back`). When an office completes with a clearance, IRIS opens RDCO's assignment, in its pool, if no clearing office is still active, every office that reviewed has cleared, no Revision request is open and RDCO does not already hold the paper. The routing event's reason reads "Every office it was sent to has cleared it." No hand-back happens for a paper sent straight to RDCO; RDCO already holds it.
3. **RDCO decides only once every office has cleared.** An RDCO Decision, any outcome including reject, is refused while a clearing office is active or has not cleared, with the reason in words (`routing.rdco_wait_reason`): "IERC is still reviewing it. RDCO decides once every office has cleared it." Readiness shows each such office as a blocker for RDCO. A Decision still closes RDCO's own open work (a colleague's seat, RDCO's own document request, RDCO's own Revision request).
4. **RDCO may still ask offices at its turn**, as ADR-047 §2 allows; once it does, it waits for them too.
5. **Office-to-office requests stay.**
6. **An office finishes only by clearing; it no longer records findings.** An office's review is not finished until it clears. When something must change first, the office *requests changes* (a Revision request, with its reason): it keeps the record, can withdraw the request, and reviews the owners' next version, while the other offices keep their clearances. Its questions go through threads (Must fix among them), the Conversation and document requests, as before. *Record a finding* is gone from Finish review, and the separate *Clear* and *Record finding* dialogs are removed, so *Finish review* (Comment only, Clear, Request changes) is the one way an office finishes. `office-review/` and `finish-review/` refuse `finding` with "Offices no longer record findings. To get something changed, request changes: your review stays open until you clear it." Findings recorded before this stay in each record's history and still read as `not_cleared`; an office's outcome is each reviewer's latest review, so an earlier finding does not outlive a later clearance.
7. **Papers already with RDCO carry on** under the rules they started with: nothing is migrated. A paper RDCO already holds while offices review stays with RDCO, and RDCO waits for those offices before deciding (step 3).
8. **Proposals are unchanged.**

## Alternatives considered

- *Keep ADR-047: the Adviser suggests, RDCO routes.* Every paper waits in RDCO's queue before any office sees it, and RDCO can decide while an office reviews. Rejected: it is not how CIT-U works.
- *Let the Adviser send to offices and RDCO together.* RDCO would hold a paper it may not decide yet, and the queue would fill with papers it can't act on. Rejected.
- *Pre-tick the offices the author flagged.* Faster for the Adviser, but a flag is a hint, not the Adviser's judgement. Rejected: nothing is chosen for the Adviser.
- *A finding goes to RDCO, which decides (ADR-047).* RDCO would have to reject or overrule an office. Rejected: the owners can usually fix what an office found.
- *A finding goes back to the owners as the office's revision request, and the office's review is finished.* Built first in IR-1413, then rejected the same day: the office could not take its finding back, so a mistaken finding left the record waiting on the owners with no one able to move it.
- *Keep Record a finding beside Request changes.* It would record the office's concern as Not cleared while the owners revise. Rejected: two acts that both send the record back confuse offices, and the concern is already in the request's reason and threads.
- *RDCO may still reject early.* Rejected: one rule ("RDCO decides last") is easier to explain than an exception.

## Consequences

**Gains:**
- Offices start sooner: they get the paper from the Adviser, not after RDCO routes it.
- RDCO's queue holds only papers it can decide.
- RDCO can't publish a paper an office hasn't cleared.
- An office's concern reaches the owners, who can fix it, instead of stopping at RDCO; and the office can take a request back.
- An office has one way to finish (Finish review), with two outcomes: Clear or Request changes.

**Costs:**
- An office that never finishes now holds RDCO's Decision; the turnaround reminders and escalation (ADR-043) are what move it.
- RDCO can no longer overrule an office's open Revision request; the owners must answer it, or the office must withdraw it.
- An office's concern now costs the owners a revision round even where RDCO might have accepted the paper anyway.
- While the owners revise, the office's clearance reads Pending, not Not cleared: the record no longer says a problem was found, only that changes were asked for. The reason is kept in the request, the threads and the audit log.
- A paper RDCO already held under ADR-047 with an office's old finding on it cannot be decided until that office clears; RDCO routes it to that office again to get there.

## Research Impact

Clearance-aware resubmission, the thesis contribution, is unchanged and is now the only way an office's concern is resolved: only the office that asked reviews again.

## Related

- [ADR-047](047-rdco-routes-and-decides-at-any-time.md), superseded in part
- [ADR-043](043-review-turnaround-reminders-and-escalation.md), amended
- [ADR-032](032-adviser-first-review-and-office-reviewer-pools.md) §5, resubmission
- Code: `apps/reviews/routing.py` (`accept_and_route`, `rdco_wait_reason`, `hand_back`), `office_review.py` (`record_office_review`, `office_completed`), `finish_review.py`, `decisions.py` (`_blocked_reason`), `readiness.py`; `frontend/src/features/records/paper-view/RouteDialog.tsx`, `threads/threadModel.ts`
