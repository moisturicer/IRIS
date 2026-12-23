# ADR-081: UniLink may send an open Proposal's title and abstract to the AI

## Status

**Proposed** — 2026-12-23. Not accepted, and awaiting a named approver. Direction by Jive Tyler I. Revalde in chat on 2026-12-23: AI should connect Proposals with Proposals, and published papers are only for work a Proposal could continue. An AI assistant drafted this record, and its limits are recommendations. Tracked in IR-1453 ("UniLink B1"), under the UniLink spec IR-1452.

**No real Proposal is sent until this is Accepted.**

**It would amend:**

- **[ADR-052](052-each-paper-states-its-embargo-and-a-person-ends-it.md)**, the 2026-11-21 amendment (only a published paper reaches the AI): one exception, for one feature.
- **[ADR-029](029-proposal-similarity-and-collaboration.md)**: when matching runs, and what a matched team sees.
- **[ADR-032](032-adviser-first-review-and-office-reviewer-pools.md) §8**: the Discoverable setting's text.

## Context

**UniLink** is a planned feature. It works out what a Proposal needs but doesn't have, and connects it with a Proposal that offers it. For example, a flood-forecast team plans to check its forecasts "against observed water levels" and names no source for them. A civil engineering team's Proposal says it will record hourly river levels. Neither team knows about the other.

Two accepted decisions disagree about whether AI may do this:

- **ADR-029 says yes.** AI compares Proposals that are in review and **Discoverable**, a setting the owner turns on to be found, and tells both teams.
- **ADR-052's 2026-11-21 amendment says no.** A paper reaches the AI only while it is published. The amendment doesn't mention ADR-029's matching.

Observed on `main` at `29e7c9cb`, 2026-12-23:

- **No Proposal can ever pass the check.** `apps/ai/policy/disclosure.py` refuses anything unpublished, and a Proposal is never published (ADR-032 §2).
- **Matching and the Discoverable setting are not built.** Their Jira issues, IR-311 and IR-421, are both To Do.
- **"Related published research" is affected too.** That panel on a Proposal (ADR-029 §2, IR-312) needs a vector of the Proposal. None can be made, so on a real Proposal it always says it wasn't checked.

By the time a Proposal is accepted it is no longer open for collaboration (ADR-032 §8), so waiting for a later status doesn't help.

## Decision

1. **One exception, for UniLink only.** UniLink may send the title and abstract of an open Proposal to the AI. Every other AI feature keeps ADR-052's rule. Ask IRIS, Paper Chat, the AI Overview, paper briefs and the third-party PDF reader still refuse anything unpublished.

2. **A Proposal is open to UniLink only while all of these hold.** A missing or unknown answer refuses.

   | Condition | Who decides it |
   |---|---|
   | It is a Proposal in review, and not deleted | The review workflow |
   | It is Discoverable | Its owner |
   | Its embargo is released | Its Adviser, or RDCO |
   | If it is marked as IP, the mark is released | ITSO |
   | Its stored AI answer is Yes (ADR-054) | Its Contact person |

3. **Only the title and abstract leave IRIS.** The manuscript, versions, files, reviews and comments never do. Neither do the owners', Adviser's or Contact person's names and emails, unless someone typed them into the abstract.

4. **UniLink uses them for two things:** to match open Proposals with each other, and to find published papers the Proposal could build on. They are never used to train a model or to evaluate UniLink. The evaluation uses public award summaries.

5. **A matched team sees only what the other team wrote.** The match may quote the other Proposal's title and abstract, which every IRIS user can read on its Discover card. A need that the AI inferred, or an offer it only guessed at, is shown to that Proposal's own owners and to nobody else. So Team B never reads "Team A is missing water-level data".

6. **ADR-029's notice rules stand.** A new Proposal gets at most three matches, a pair is told once, and only the Contact person's email is shared. Quotes appear on the match page and not in the notice, because a notice stays after a Proposal closes.

7. **Matching runs when the last condition is met.** ADR-029 starts it when a Proposal becomes Discoverable. Every paper starts embargoed, so the last step will usually be the Adviser's release.

8. **The conditions are checked again before every send and every time a match is shown.** Published papers are checked once, at indexing (ADR-049, IR-996). That isn't enough here, because a Proposal is open only for as long as its review lasts.

9. **When any condition stops holding, UniLink forgets the Proposal.** It leaves every match on the next page load, and IRIS deletes the offers, needs and vectors it stored. A notice already sent stays (ADR-029, 2026-10-31). Text already sent to an AI company can't be recalled.

10. **The companies must be ones that don't train on the text.** This record sets the rule for UniLink itself: each language model is hosted in the US or EU and is not trained on what it is sent, and Voyage's training opt-out is on. It can't lean on an earlier rule, because ADR-036's hosting and training amendment (2026-10-10) was never accepted and IRIS's code stopped checking such terms on 2026-11-09 (IR-996). So a named person confirms the terms before the first real Proposal is sent, and records it.

11. **The Discoverable setting says so.** Its text becomes:

    > "Other IRIS users can see your title, abstract and names. Once your Adviser or RDCO releases this proposal, IRIS sends its title and abstract to outside AI companies, to find teams you could help or who could help you, and published papers you could build on. Owners of a matching open proposal see quotes from your title and abstract, and your contact person's name and email."

**What stays the same.** Discover may list a Discoverable Proposal before its embargo is released, as ADR-032 decided: IRIS users can see it, and the AI can't. ADR-029's duplicate view for Advisers covers private and accepted Proposals, and AI still can't read those. A Thesis or Project that continues a Proposal starts with its own embargo.

**What this doesn't decide.** How UniLink matches, which models it uses, and what happens to an idea someone types in without a Proposal. [ADR-082](082-unilink-matches-needs-to-offers.md) proposes those.

## Alternatives Considered

**Discoverable is enough, with no release.** Gain: more matches, sooner, and no wait for the Adviser. Cost: a student could send out an idea that should have been protected first, and it can't be recalled. It also undoes the 2026-11-04 decision that nothing goes out until a person releases it. Not recommended, but **this is the choice the approver should look at hardest**, because it decides how many matches the feature finds.

**Let every AI feature read released papers in review.** Gain: one rule for all features. Cost: Ask IRIS would answer from work that isn't public, which the 2026-11-21 amendment set out to stop. Rejected.

**Send the full Proposal.** Gain: UniLink would find offers and needs that only the plan mentions. Cost: other users can't read the full Proposal, so it couldn't be quoted to them, and that is where an unprotected idea is described in detail. Rejected for now.

**Match without an outside company.** Gain: nothing leaves IRIS. Cost: IRIS runs no model of its own (ADR-008), and keyword search misses the main case, two teams using different words for the same thing. Rejected.

**A separate switch for AI matching.** Gain: a team could be listed in Discover without AI. Cost: a second question for every proposer. ADR-032 already chose one switch, and a Contact person who answered No to AI is already kept out. Rejected.

**Leave the rule alone.** Gain: no new disclosure. Cost: ADR-029's matching can never run, and UniLink can be shown only on public test data.

## Decision Rationale

The 2026-11-21 amendment protects one idea: Ask IRIS should see what users can see. A Discoverable Proposal's title and abstract already meet that test, because its owner chose to show them to every IRIS user. What is new is that they leave the university. So the owner's switch alone isn't enough, and the person best placed to spot a patentable idea, the Adviser, still releases it first.

## Consequences

**Positive:**

- ADR-029's matching can be built, and teams can find each other while they can still change their plans.
- "Related published research" starts working on open Proposals.
- Ask IRIS and every other AI feature stay exactly as strict as they are.

**Negative:**

- **Unpublished work leaves IRIS.** Today no paper in review is sent to an AI company.
- **Few matches at first.** Three people may have to act before a Proposal is read: the owner, the Adviser or RDCO, and ITSO if it is marked as IP. ITSO isn't sent Proposals, so someone has to ask it.
- **Offers named only in the full Proposal are missed.**
- **There are now two rules for what AI may read.** A mistake in the second could let a Proposal out, so it is a separate function with its own tests.
- **A quote can be copied while a match is open,** as the Discover card can be today.

## MVP Impact

Not required for the review workflow. It is required before UniLink can be used on real CIT-U Proposals. Building and testing UniLink don't wait for it, because the test Proposals are public award summaries.

## SaaS Impact

The rule is the same for every institution. A Proposal is matched only inside its own institution's IRIS (ADR-029).

## Security Impact

- `may_disclose` doesn't change. The exception is a second named rule that only UniLink calls, and it refuses by default.
- **Tests to write:** each condition missing in turn; a condition that changes in the middle of a run; Ask IRIS, Paper Chat, the AI Overview and paper briefs still refusing an open Proposal; no name or email in anything sent, for an abstract that contains none; and no inferred need in another team's response.
- An abstract is text to analyse, never an instruction to the model.
- Every route joins the access matrix (`apps/tests/access/`).

## Deployment Impact

- UniLink ships switched off. It is turned on for real Proposals only after this record is Accepted and decision 10's check is recorded.
- The data notice must describe this processing before real use. Version 1 covers manuscript text, search and answers, and doesn't mention matching Proposals. A new notice version asks everyone to answer again (ADR-054).
- `docs/compliance/IR-123-processing-review.md` needs its "Collaboration matching" row updated when this is Accepted. No data protection officer's review is recorded.

## Research Impact

None on the evaluation, which uses public UK and US award summaries. The special-problem paper can describe use on real Proposals only if this is Accepted.

**Two questions for the approver to raise, not answered here:** whether sending an abstract to an AI company affects a later patent claim (for ITSO), and whether CIT-U's data protection officer agrees to it.

## Related Requirements

No `FR-` id.

## Related Tasks

IR-1452 (UniLink spec) · IR-1453 (this record, the rule and the data model) · IR-311 (notices to both teams) · IR-421 (the Discoverable setting) · IR-312 ("Related published research") · IR-1252 (only a published paper reaches the AI) · IR-882 (embargoed by default) · IR-123 (the data protection officer's review)
