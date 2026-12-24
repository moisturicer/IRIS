# UniLink UI: fifth design round

For the UniLink spec (IR-1452). Design only: no React page changed. Open `index.html`; it needs no server. Earlier rounds: 8ad1b696, 6a1e4901, 46779495 and 6d501ae6 (a list on the left with "You wrote" beside "They wrote").

> ⚠️ DEGRADED: single-context. One reviewer, no subagents, as the user asked. The skill's concept lottery and decision page were skipped.

## The user's direction for this round

1. Citation numbers like Ask IRIS, in place of "You wrote" and "They wrote".
2. Upload a CIT-U proposal sheet, or type.
3. One proposal page: title, authors, adviser and the full abstract.
4. Teams and papers as chips at the bottom of that page. A chip opens the other proposal.
5. A side panel with the summary, as on a research paper's page.
6. "What do you have" and "What do you need", whichever way you start.

## The design

**Every proposal is one page.** Left: the title, people, abstract and chips. Right: the summary. Yours, another team's and a published paper all use it, and so do searching, no match and stopped. Only the summary changes.

**Citations.** Each point ends in small maroon numbers, the look of `CitationText.tsx`. Hover shows the sentence. A click opens the proposal it came from with the sentence marked, while the summary stays put. "Summary" goes back. All the sentences are also listed under "5 sources".

**Upload.** The sheet fills in the title, description, keywords, proponents and adviser, and the person checks them before sending. A scan has no text, so it says to export the sheet again or type it.

**What you have and need.** The sheet doesn't ask for either, so both boxes are on every way of starting.

## Drawbacks

- **Two sentences are no longer side by side.** Checking a match takes a click for each number.
- **A long summary scrolls inside its panel** on a laptop.
- **On a phone**, another team's summary comes before its abstract, and your own comes after the chips.
- **An uploaded or typed proposal is private.** Other teams can't find it; they find only open proposals submitted in IRIS.
- **Sheets vary.** Reading depends on the sheet's own headings, so a changed template fills in less.

## What it would need

| Part | Work |
|---|---|
| Citation numbers, summary, chips, one page | Frontend only: `SubmissionPage.tsx`, `Results.tsx`, `Teams.tsx`, `PaperList.tsx`, `Quotes.tsx`, `MoreToConsider.tsx`, `SubmissionProgress.tsx`, `StoppedNotice.tsx` and their tests |
| Upload | Frontend only, if the browser reads the PDF: `pdfjs-dist` is installed and `lib/pdf.ts` already has `pageText`. The file never leaves the device. Finding the sheet's headings is new code |
| Have and need, uploaded or typed | Frontend only: joined to the description as the one `text` the API takes. Showing them apart again after a reload needs two fields |
| Proponents and adviser on an uploaded or typed proposal | **Backend:** a submission stores only a title and text |
| Have and need on a proposal in IRIS | **Backend and a decision:** ADR-081 lets only the title and abstract leave IRIS |
| Another team's adviser | **Backend, small:** `ProposalSummary` has no adviser |
| A paper's abstract; your own proposal's abstract and people | A second request to the record |
| Contact person's email in the message | **Backend** |

ADR-081 and ADR-082 are still Proposed.

## Research

Mostly read as search excerpts. Read a source in full before citing it in the thesis.

| Source | What it changed |
|---|---|
| [Reciprocal explanations, 287 people](https://arxiv.org/html/1807.01227v1): showing both sides' benefit led to more messages when contact had a cost. Online dating, not research | Both directions on each team and in the first message |
| [Google PAIR](https://pair.withgoogle.com/chapter/explainability-trust/): explain what helps the decision; confidence displays can confuse | "May fit" and "May partly fit", no percentages |
| [Kim et al., FAccT 2024](https://dl.acm.org/doi/fullHtml/10.1145/3630106.3658941): warnings reduce overreliance but don't remove it | The warning stays under every summary, with "Check first" |
| [Elicit](https://elicit.com/solutions/systematic-review) (vendor page): the source sentence behind each claim | Each point has a number that opens its sentence |
| [NN/g: waits](https://www.nngroup.com/articles/designing-for-waits-and-interruptions/) and [empty states](https://www.nngroup.com/articles/empty-state-interface-design/) | Three named steps you can leave; a next step on no match |
| [Baymard: comparison](https://baymard.com/research-articles/user-friendly-comparison-tools): side by side helps much less on phones | On phones the summary sits above the abstract, not beside it |

## Checked

- By script at 1366, 1024, 955, 768 and 375 px, 23 screens and states: no sideways scroll, no text under 4.5:1, no skipped headings, no citation number alone on a line, and buttons at least 44 px high on a phone. Citation numbers are smaller, with a larger touch area.
- Every quote in the example data is found word for word in the text it cites.
- By keyboard: open a citation, go back to the same number, and open and close the message.
- By script: upload keeps what was already typed under "need", empty forms say what's missing, and ideas from "More to consider" land in the right box.
- Not checked: reading a real sheet (the prototype loads a made-up one), a screen reader, a real phone, or anyone from CIT-U.

All content is made up; an uploaded or typed proposal always leads to the mango example. After editing `src/`, run `python prototypes/unilink-ui/build.py <path to frontend/node_modules>`.
