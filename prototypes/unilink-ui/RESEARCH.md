# UniLink UI: fourth design round

For the UniLink spec (IR-1452). Design only: no React page changed. Open `index.html`; it needs no server. Earlier rounds: plain layouts (8ad1b696), coloured sheets joined by ribbons (6a1e4901), and four tabs with numbered marks (46779495), which was still confusing.

> ⚠️ DEGRADED: single-context. One reviewer, no subagents, as the user asked. The skill's concept lottery and decision page were skipped.

## Why the last round was confusing

- Four tabs had four different layouts, so each one had to be learned.
- A finding was on the left and its evidence on the right, joined only by a small number.
- Circles, bars, numbers and underlines each meant something, and nothing said what.

## What GradeChum does, and what this takes from it

Read from its public help centre's screenshots. The app itself needs a sign-in, so it wasn't opened.

| GradeChum | Here | Not copied |
|---|---|---|
| Every page has the same frame: back link, name, one main action, white cards on a pale page | Same on all UniLink screens | Its green, mascot and card shadows |
| Results: pick a student on the left, see their work on the right | Pick a team, a paper or your plan on the left, see it on the right | Tabs above tabs ("Per Student" / "Per Item") |
| One item holds the question, both answers and the score | One card holds what they may have, how well it fits, why, and both quotes | Scores: UniLink says "May fit", never a number |
| "Step 1, Step 2, Step 3" when making an activity | The same three steps to start a search | |
| A status in words on each activity | Finished, Searching, Stopped | Its many status colours |

## One pattern everywhere

| Screen | Left | Right |
|---|---|---|
| Start | Your searches | Three steps |
| Searching | Where the search is | What your plan needs, as soon as it's read |
| Results | Teams, Papers, Your plan | The one you picked |
| No match, Stopped | The same list, with what's available | What happened and what to do next |
| Proposal page | Abstract and papers, in the same cards | Find a team, Who can find it |

Every finding is the same card: a name, a short reason, then "You wrote" beside "They wrote". On a phone the list comes first; picking a row opens it, with "All results" to go back.

## Drawbacks

- **You see one team at a time.** The list's short lines ("May have 3 of your 4 needs") are the only comparison.
- **The start form is longer.** Three questions replace one box. They are joined into the one text the API takes. Going back to edit splits that text by simple words such as "we have" and "we need", so a sentence can land under the wrong question.
- **Short answers may match worse.** "Labelled photos" has less to quote than "We need labelled photos of sick leaves". The examples in the boxes show full sentences.
- **Quotes sit apart from the rest of the abstract.** "Read their abstract" opens it.

No new colour. Page tint, card border and corners, picked-row fill and full-width text follow `DESIGN.md`.

## What it would touch

| Screen | React files |
|---|---|
| Results | `Results.tsx`, `Teams.tsx`, `Quotes.tsx`, `MoreToConsider.tsx`, `PaperList.tsx`, `SubmissionPage.tsx`; new: the list on the left, the finding card, the message panel, a helper that merges repeated pairs |
| Start | `UniLinkPage.tsx`, `IdeaForm.tsx`, `OwnProposals.tsx`, `SubmissionList.tsx` |
| Searching, no match, stopped | `SubmissionProgress.tsx`, `StoppedNotice.tsx`, `words.ts` |
| Proposal page | `BuildOn.tsx`, `RelatedPublishedResearch.tsx`, `DiscoverableCard.tsx`, `RecordDetailsRail.tsx` |
| Shared | The tests of each file above |

"What you sent" for a proposal needs a second request for its abstract, because the API returns no text for it. **Needs backend work:** the contact person's email in the message panel.

## Research

Mostly read as search excerpts. Read a source in full before citing it in the thesis.

| Source | What it changed |
|---|---|
| [Reciprocal explanations, 287 people](https://arxiv.org/html/1807.01227v1): showing both sides' benefit led to more messages when contact had a cost. Online dating, not research | Both directions on each team and in the first message |
| [Google PAIR](https://pair.withgoogle.com/chapter/explainability-trust/): explain what helps the decision; confidence displays can confuse | "May fit" and "May partly fit", no percentages |
| [Kim et al., FAccT 2024](https://dl.acm.org/doi/fullHtml/10.1145/3630106.3658941): warnings reduce overreliance but don't remove it | The warning stays, beside the quotes and "Check first" |
| [Elicit](https://elicit.com/solutions/systematic-review) (vendor page): the source sentence behind each claim | Both quotes sit in the card they support |
| [NN/g: waits](https://www.nngroup.com/articles/designing-for-waits-and-interruptions/) and [empty states](https://www.nngroup.com/articles/empty-state-interface-design/) | Three named steps you can leave; a next step on no match |
| [Baymard: comparison](https://baymard.com/research-articles/user-friendly-comparison-tools): side by side helps much less on phones | Quotes stack on phones |

## Checked

- By script at 1366, 1024, 955, 768 and 375 px, 18 screens and states: no sideways scroll, no text under 4.5:1, no skipped headings, and buttons and rows at least 44 px high on a phone.
- By keyboard on a desktop size: picking from the list, the message panel, Escape and focus return. On a phone size, by script: opening a row moves focus to its title, and "All results" returns to that row.
- Not checked: a screen reader, a real phone, or anyone from CIT-U.

All content is made up; the start page's idea always leads to the mango example. After editing `src/`, run `python prototypes/unilink-ui/build.py <path to frontend/node_modules>`.
