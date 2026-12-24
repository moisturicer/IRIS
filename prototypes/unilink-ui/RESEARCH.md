# UniLink UI: second design round

For the UniLink spec (IR-1452). Design only: no React page changed. Open `index.html`; it needs no server. The first round (three plain list, grid and annotation layouts) was rejected as plain and confusing. It is in commit 8ad1b696.

> ⚠️ DEGRADED: single-context. One reviewer, no subagents, as the user asked. The skill's concept lottery and decision page were skipped.

## What was wrong

- **Today's page:** the first team starts 983 px down on desktop and 1,205 px on a phone; the same pair of quotes is shown twice; what a team may give and want sit far apart; nothing says how to contact them; the proposal page lists a paper and also says nothing "has been compared yet".
- **The first round:** it fixed those, but as grey text in one long page. You had to read everything to see what matched what.

## The idea: their words meet your words

| Choice | Example | Why |
|---|---|---|
| Your text and theirs side by side, matched sentences joined by a ribbon | "We need labelled photos of sick leaves." is joined to "each photo is labelled by a plant doctor" | The evidence is the picture, so you don't have to read a report to see the match |
| Two colours with one meaning each | Maroon is you, blue is them. A blue ribbon means they give, a maroon one means you give | You can tell who gains before reading |
| One thing at a time | Tabs: Teams, What you need, Papers, More ideas. One team shows at a time | The mango result was 3,363 px long on desktop; its Teams tab is now about 1,440 px |
| The same picture on every screen | While searching, the right sheet is still blank. With no match, the ribbons end loose beside "No team fits yet" | Each state explains itself |
| Start page asks for three things | "What you want to do", "What you have", "What you need" each tick when your text says it | Matching needs both what you have and what you need |
| Loose ideas can be ticked | Tick "Who will look after it once the project ends?", then "Search again with these" | People sift them, and the sifting does something |

## Drawbacks

- **Blue is a new colour.** `DESIGN.md` allows maroon, stone, white and black, with green and amber for clearance. The project lead must approve it, and it must be added to `docs/ui-ux/01-design-system.md` and the palette test.
- **Ribbons are the hardest part to build.** They are measured from the page, so they need redrawing on resize. Phones don't use them; each match becomes two stacked quotes.
- **Other tabs are out of sight.** Counts on the tabs say what is there.
- **A quote must be found in its text.** If a quote isn't a whole sentence of the abstract, the page has to locate it by position.

## What it would touch

| Screen | React files |
|---|---|
| Results | `Results.tsx`, `Teams.tsx`, `Quotes.tsx`, `MoreToConsider.tsx`, `PaperList.tsx`, `SubmissionPage.tsx`; new: the joined sheets, the tabs, the message panel, a helper that merges repeated pairs |
| Start | `UniLinkPage.tsx`, `IdeaForm.tsx`, `OwnProposals.tsx`, `SubmissionList.tsx` |
| Searching, no match, stopped | `SubmissionProgress.tsx`, `StoppedNotice.tsx`, `words.ts` |
| Proposal page | `BuildOn.tsx`, `RelatedPublishedResearch.tsx`, `DiscoverableCard.tsx`, `RecordDetailsRail.tsx` |
| Shared | `tailwind.config.js`, `palette.test.ts`, and the tests of each file above |

A search made from a proposal needs a second request for its abstract, because the API returns no text for it. **Needs backend work:** the contact person's email in the message panel.

## Research

Mostly read as search excerpts. Read a source in full before citing it in the thesis.

| Source | What it changed |
|---|---|
| [Reciprocal explanations, 287 people](https://arxiv.org/html/1807.01227v1): showing both sides' benefit led to more messages when contact had a cost. Online dating, not research | Both directions in one picture and in the first message |
| [Google PAIR](https://pair.withgoogle.com/chapter/explainability-trust/): explain what helps the decision; confidence displays can confuse | "May fit" and "May partly fit", no percentages |
| [Kim et al., FAccT 2024](https://dl.acm.org/doi/fullHtml/10.1145/3630106.3658941): warnings reduce overreliance but don't remove it | The warning stays, beside the quotes and "Check first" |
| [Elicit](https://elicit.com/solutions/systematic-review) (vendor page): the source sentence behind each claim | Matched sentences are highlighted in their own text |
| [NN/g: waits](https://www.nngroup.com/articles/designing-for-waits-and-interruptions/) and [empty states](https://www.nngroup.com/articles/empty-state-interface-design/) | Three named steps you can leave; a next step on no match |
| [Baymard: comparison](https://baymard.com/research-articles/user-friendly-comparison-tools): side by side helps much less on phones | Stacked quotes on phones |

## Checked

- By script at 1280, 1024, 955, 768 and 375 px, 13 screens and tabs: no sideways scroll, no text under 4.5:1 (checked in the resting state; unselected links fade while one is picked), no skipped headings, no button under 44 px on a phone.
- By keyboard: tabs with arrow keys, picking a ribbon, the message panel, Escape and focus return.
- Not checked: a screen reader, a real phone, or anyone from CIT-U.

All content is made up; the start page's text always leads to the mango example. After editing `src/`, run `python prototypes/unilink-ui/build.py <path to frontend/node_modules>`.
