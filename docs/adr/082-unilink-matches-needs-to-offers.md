# ADR-082: UniLink matches what one Proposal needs to what another offers

## Status

**Proposed** — 2026-12-24. Not accepted, and awaiting a named approver who did not write it. Direction by Jive Tyler I. Revalde in chat on 2026-12-23 and 2026-12-24: AI connects Proposals with Proposals; published papers are only for work a Proposal could build on; the authors decide which generic ideas are useful. An AI assistant drafted this record. Tracked in IR-1453 ("UniLink B1"), under the UniLink spec IR-1452.

**No real Proposal is sent until this and [ADR-081](081-unilink-reads-open-proposals.md) are both Accepted.** ADR-081 decides which Proposals AI may read. This record decides what UniLink does with them, and what happens to an idea typed in without a Proposal.

**It would amend:**

- **[ADR-013](013-chunk-level-rag-pipeline.md) §Decision:** searching with an imagined ideal answer (HyDE) is allowed, for UniLink only.
- **[ADR-029](029-proposal-similarity-and-collaboration.md) §5–§7 and its 2026-09-26 and 2026-10-31 amendments:** needs matched to offers instead of one similarity score, the notice's first sentence, and the "could build on" label.
- **[ADR-036](036-openai-compatible-inference-provider.md), as amended 2026-09-28:** three Inference tasks join the closed set.

## Context

ADR-029 compares one vector per Proposal and tells both teams when the score is high. That finds two teams writing about the **same** thing. It can miss two teams who **need each other**.

For example, a flood-forecast Proposal says "We will validate the forecast against observed water levels" and names no source for them. A civil engineering Proposal says it will record hourly river levels. One is about forecasting and the other about sensors, so their similarity may be low. The connection is one sentence in each.

Two more things have no written basis:

- **A user may want to try an idea before writing a Proposal.** That text is not a Record, so no accepted decision says who may read it or whether it may leave IRIS.
- **A gap is a guess.** A model that says "this team has no water-level data" can be wrong, and telling another team so would be unfair.

## Decision

1. **Purpose.** UniLink lists what a Proposal offers and what it needs but doesn't show it has, then finds up to three open Proposals that together fill the most needs. It also works in reverse. Second, it shows up to three published papers the Proposal could build on or that are related. A paper never fills a need, because a paper can't join a team.

2. **Needs are matched to offers.** This replaces ADR-029's single similarity score and its threshold. Search proposes candidates, a model rates each need and offer pair **full**, **partial** or **none**, and code picks the teams. When nothing passes, UniLink shows the needs and "No match yet".

3. **Every main result has a quote, and code checks it.** A need, an offer and a verdict each point at words in the title or abstract. An item whose quote isn't in the text never reaches the main results.

4. **"More to consider" is separate and the owner's alone.** It holds needs that similar projects usually have, general needs, and offers the model only guessed at. Nothing is hidden for being generic. It never starts a match or a notice.

5. **A submission is private to the person who made it.** Anyone else, office staff and the System Admin included, gets the 404 of a submission that doesn't exist. Its address uses a random id. Deleting it deletes everything under it, and deleting the account deletes it too.

6. **A user's typed text may be sent to a model, and the page says so before it is sent.** It is that person's own text and their own act, as a question in Ask IRIS is. A person who hasn't answered the data notice must answer first. One who answered No may still use it, as they may ask Ask IRIS a question (the rule of [ADR-080](080-readers-attach-images-in-ask-iris.md) decision 8).
   - **Its vectors are never stored.** They are made for the search and dropped, and the database refuses to hold them.
   - **It tells nobody.** The teams it matches get no notice.
   - **What is sent and what is only kept (IR-1469).** The page also takes keywords, what the team has, what it needs, and the names of the proponents and the adviser. The first three are read and sent with the description. The names are kept for the maker's own page and are never sent.

7. **No training.** Neither typed text nor a Proposal is used to train or tune a model, or to evaluate UniLink. The evaluation uses public UK and US award summaries.

8. **What another team may see.** From another team's Proposal, a user sees its title, abstract, Area, authors, and quotes from the title and abstract. They never see a need or a likely offer that the AI worked out about that team. So the page says "Team A writes: 'We will validate the forecast against observed water levels'", and never "Team A is missing water-level data".

9. **Starting from your own Proposal before it is open: refused for now.** See *The open question* below.

10. **The notice says the two may help each other.** ADR-029's text, "Your proposal is similar to …", would be untrue for two teams with different subjects. It becomes:

    > "Your proposal and '\<title\>' by \<names\> may help each other. Contact: \<Contact person's name\>, \<email\>."

    It carries no quote and no reason. ADR-029's other notice rules stand: at most three matches for a newcomer, a pair is told once, and only the Contact person's email is shared.

11. **Papers are labelled "could build on" or "related".** Never "continues": IRIS already uses that for a Thesis or Project started from a Proposal (`Record.derived_from`). A label is a suggestion and never writes that link.

12. **HyDE, for UniLink only.** For each need, a model writes the offer that would fill it, and UniLink searches with that text. For example, the need "observed water levels" becomes "We record hourly river levels at eight stations". The imagined offer is used only to search. It is never shown as a finding, quoted, or cited. Ask IRIS and every other search keep ADR-013's exclusion.

13. **Three Inference tasks join ADR-036's closed set.** Each gets its own vendor, model and Profile. With no model configured, UniLink reports itself unavailable.

    | Task | Does |
    |---|---|
    | `UNILINK_READ` | Lists what a text offers, with quotes, and labels papers |
    | `UNILINK_GAPS` | Lists what the plan requires and looks for a sentence showing it has it |
    | `UNILINK_JUDGE` | Rates one need against one offer |

    This record picks no model and approves no spending. Every paid call goes through provider admission ([ADR-041](041-shared-provider-admission.md)).

14. **Off by default.** `AI_UNILINK_ENABLED` is off, and every UniLink route then answers 404 to everyone, signed in or not.

### The open question: may you start from your own Proposal before it is open?

ADR-081 lets AI read a Proposal only once it is Discoverable, released, clear of an IP mark and consented to. An owner may want results sooner. **The approver decides this. Until then, IRIS refuses.**

| | Gain | Cost |
|---|---|---|
| **Refuse (in force until decided)** | One rule. An idea that should be protected first can't leave because its owner was in a hurry | Owners wait for their Adviser. They can still paste the same words as typed text, so the refusal guides more than it prevents |
| **Allow for the owner alone, privately** | Useful while a draft can still change. Treated as typed text: no stored vectors, no notice, no match for others | An embargoed or IP-marked Proposal leaves IRIS before the Adviser or ITSO has released it, which ADR-052 exists to stop |
| **Allow only when there is no unreleased IP mark** | Keeps the clearest risk out | The mark is often set late, so an unmarked Proposal isn't proof that nothing needs protecting |

**Recommended: refuse.** Typed text already serves an owner who wants to try early, and the page tells them where it goes.

## Alternatives Considered

**Keep ADR-029's similarity score.** Gain: one vector per Proposal, no model call, and cheap. Cost: it misses the river-level example, which is the case this feature is for. Kept as a comparison system in the evaluation, not as the product.

**Let the model pick the teams.** Gain: less code. Cost: a different answer each time and no way to say why a team was left out. Rejected; the model rates pairs and code chooses.

**Show the other team what the AI thinks they are missing.** Gain: a clearer reason to talk. Cost: a wrong guess about someone's work, shown to strangers. Rejected.

**Hide generic needs such as "a budget".** Gain: a shorter page. Cost: the authors know better than the model which are useful. Rejected (owner, 2026-12-24).

**Search with the need itself, without HyDE.** Gain: one less model step, and ADR-013 stays whole. Cost: "we need water levels" and "we record river levels" are worded from opposite sides, and search compares wording. The evaluation should measure this, because it is the easiest part to remove.

**Store vectors of typed ideas too.** Gain: a later Proposal could be matched to an earlier idea. Cost: a private idea becomes part of what other people's searches run over. Rejected.

## Decision Rationale

Everything a user is told about another team comes from words that team chose to show, and code can check that. The guesses stay with the person they are about. That lets UniLink be wrong about a need without harming anyone else.

## Consequences

**Positive:**

- Teams with different subjects and matching needs can find each other.
- Each suggestion can be checked by reading two short quotes.
- An idea can be tried privately before a Proposal exists.

**Negative:**

- **It costs more than one similarity score:** several model calls for each Proposal. The amount is not measured yet.
- **Typed text leaves IRIS with no release step.** Only the line on the page stands between a careless paste and an outside company.
- **It sees only the title and abstract.** A need stated in the methods section is missed.
- **HyDE can steer the search** towards an offer the model imagined badly. The judge reads the real text, so a bad search costs a missed match and not a false one.

## MVP Impact

Not required for the review workflow. It is a separate feature behind an off switch.

## SaaS Impact

Matching stays inside one institution's IRIS (ADR-029).

## Security Impact

- UniLink never widens `visible_to()`. A match is checked again on every read.
- The database enforces that a private submission has no stored vector, and that a stored analysis belongs to exactly one submission, Proposal or paper.
- Text from a Proposal or a user is something to analyse, never an instruction to the model.
- Every route joins the access matrix (`apps/tests/access/`).

## Deployment Impact

- One `apps/ai` migration. New tables only; no existing row changes.
- Ships with `AI_UNILINK_ENABLED` off.
- Before it is turned on for real Proposals: this record and ADR-081 are Accepted, the vendors' terms are confirmed (ADR-081 decision 10), and a new data notice version describes the processing (ADR-054).

## Research Impact

UniLink is a computer science special problem of its own, evaluated on public award summaries. It doesn't change the workflow evaluation or Ask IRIS's.

## Related Requirements

No `FR-` id.

## Related Tasks

IR-1452 (UniLink spec) · IR-1453 (this record, the read rule and the data model) · IR-1454 (submission API and notices) · IR-1455 (reading and gaps) · IR-1456 (matching and papers) · IR-1457 (evaluation) · IR-307 (proposal similarity, whose score this would replace) · IR-311 (notices to both teams)
