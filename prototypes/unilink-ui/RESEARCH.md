# UniLink UI: third design round

For the UniLink spec (IR-1452). Design only: no React page changed. Open `index.html`; it needs no server. The first round (plain layouts, commit 8ad1b696) was rejected as plain and confusing. The second (coloured sheets joined by ribbons, commit 6a1e4901) wasn't professional enough.

> ⚠️ DEGRADED: single-context. One reviewer, no subagents, as the user asked. The skill's concept lottery and decision page were skipped.

## What was wrong

- **Today's page:** the first team starts 983 px down on desktop and 1,205 px on a phone; the same pair of quotes is shown twice; what a team may give and want sit far apart; nothing says how to contact them; the proposal page lists a paper and also says nothing "has been compared yet".
- **The second round:** big maroon and blue blocks and ribbons drew more attention than the words, needed a new brand colour, and were hard to build.

## What alphaXiv does, and what this takes from it

Looked at its Explore, paper and Researchers pages.

| alphaXiv | Here | Not copied |
|---|---|---|
| White page, thin borders, colour only on what matters | Same restraint; maroon marks the main button, the numbers and coverage | Its pink selected menu item; IRIS keeps its own grey one |
| Small page marks such as [p22] beside a claim | Numbered marks tie each finding to a sentence in both texts | It points to a page. Here one number lights up two texts at once |
| A paper beside a side panel | Findings beside the two texts they came from | Its icon toolbars and floating buttons |
| Pill switch between views | Teams, Needs, Papers, Ideas, each with a count | |
| Authors as chips | Team members as chips with initials | Photos, follow buttons, likes and views |
| One search box at the top | One box for the idea, with buttons that add "What you have" and so on | Its feed |

Type and colours stay IRIS's: EB Garamond titles, Inter text, maroon and stone. Number marks and the black outline on the open team follow roles `DESIGN.md` already has. **One thing to approve:** the match you pick turns Highlight Yellow (#f7e08f), which `DESIGN.md` keeps for words a search or Find matched.

## The rounds

1. **New look and layout.** Findings on the left, both texts on the right. Faults found: repeated buttons, a heavy outline, numbers wrapping onto their own line, two needs merged under one heading.
2. **Refine.** One heading per need, numbers kept with their sentence, one main button per page, "3 of your 4 needs" on each team, a shorter needs list.
3. **Polish.** The AI notice stays in one place on each tab, match 1 opens lit so the numbers explain themselves, sidebar widths match IRIS's, pale yellow replaced by a thin underline, phone and heading fixes.

## Drawbacks

- **Matching takes one more look.** Ribbons drew the link; a number asks you to find it in the text. Clicking a number lights both sentences.
- **A quote must be found in its text.** If a quote isn't a whole sentence of the abstract, the page has to locate it by position.
- **Phones lose the side panel.** Quotes sit under each finding, and "Compare texts" opens the full texts. The three-team result is about 3,080 px long there.
- **Other tabs are out of sight.** Their counts say what is there.

## What it would touch

| Screen | React files |
|---|---|
| Results | `Results.tsx`, `Teams.tsx`, `Quotes.tsx`, `MoreToConsider.tsx`, `PaperList.tsx`, `SubmissionPage.tsx`; new: the comparison panel, the tabs, the message panel, a helper that merges repeated pairs |
| Start | `UniLinkPage.tsx`, `IdeaForm.tsx`, `OwnProposals.tsx`, `SubmissionList.tsx` |
| Searching, no match, stopped | `SubmissionProgress.tsx`, `StoppedNotice.tsx`, `words.ts` |
| Proposal page | `BuildOn.tsx`, `RelatedPublishedResearch.tsx`, `DiscoverableCard.tsx`, `RecordDetailsRail.tsx` |
| Shared | The tests of each file above |

A search made from a proposal needs a second request for its abstract, because the API returns no text for it. **Needs backend work:** the contact person's email in the message panel.

## Research

Mostly read as search excerpts. Read a source in full before citing it in the thesis.

| Source | What it changed |
|---|---|
| [Reciprocal explanations, 287 people](https://arxiv.org/html/1807.01227v1): showing both sides' benefit led to more messages when contact had a cost. Online dating, not research | Both directions on each team and in the first message |
| [Google PAIR](https://pair.withgoogle.com/chapter/explainability-trust/): explain what helps the decision; confidence displays can confuse | "May fit" and "May partly fit", no percentages |
| [Kim et al., FAccT 2024](https://dl.acm.org/doi/fullHtml/10.1145/3630106.3658941): warnings reduce overreliance but don't remove it | The warning stays, beside the quotes and "Check first" |
| [Elicit](https://elicit.com/solutions/systematic-review) (vendor page): the source sentence behind each claim | Matched sentences are highlighted in their own text |
| [NN/g: waits](https://www.nngroup.com/articles/designing-for-waits-and-interruptions/) and [empty states](https://www.nngroup.com/articles/empty-state-interface-design/) | Three named steps you can leave; a next step on no match |
| [Baymard: comparison](https://baymard.com/research-articles/user-friendly-comparison-tools): side by side helps much less on phones | No side panel on phones |

## Checked

- By script at 1366, 1280, 1024, 955, 768 and 375 px, 14 screens and tabs: no sideways scroll, no text under 4.5:1, no skipped headings. On a phone, buttons are at least 44 px high; the small number marks are drawn 22 px high with a 40 px touch area.
- By keyboard: tabs with arrow keys, lighting a match, the message panel, Escape and focus return.
- Not checked: a screen reader, a real phone, or anyone from CIT-U.

All content is made up; the start page's text always leads to the mango example. After editing `src/`, run `python prototypes/unilink-ui/build.py <path to frontend/node_modules>`.
