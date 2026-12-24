# UniLink UI: sixth design round

For the UniLink spec (IR-1452). Design only: no React page changed. Open `index.html`; it needs no server. Earlier rounds: 8ad1b696, 6a1e4901, 46779495, 6d501ae6 and 81fa8ce9 (a summary card on the right and small chips).

> ⚠️ DEGRADED: single-context. One reviewer, no subagents, as the user asked. The skill's concept lottery and decision page were skipped.

## The user's direction for this round

1. The right panel should be a sidebar like Paper Chat's.
2. The chips should look like Discover's. Read as Discover's result cards, not its filter pills.
3. Much less text in the sidebar.

Kept from the fifth round: one proposal page, citation numbers like Ask IRIS, upload or type, and "have" and "need" on every way of starting.

## The design

**Sidebar.** Paper Chat's frame: full height, flush to the right edge, a grey header with the AI tag and a close button, and an edge that drags. Closed, it's a round button in the corner. On a small screen it opens over the page, and following a citation tucks it into a bar at the bottom. It uses UniLink's own icon, not the Ask IRIS bubble, because it isn't a chat.

**Short lines.** Each line is a label and its citation numbers: "Labelled photos ¹ ²". The reason and "Check first" open with a click. The summary sentence, "May fit" labels, "Key" labels and sources list are gone.

**Cards.** Teams and papers use Discover's result card: Area, title, authors, two lines of the abstract and the status. Why it was found sits in the grey tag that Discover's "For you" uses.

**Progress and errors** moved from the sidebar to "Teams that may fit", where the results will appear. The line above the title says it too.

**Citations.** Hover shows the sentence. A click marks it in the proposal it came from. Escape, or "Back to", returns.

## Drawbacks

- **The caution is one click away.** "Check first" is hidden until a line is opened.
- **Which needs matter most** no longer shows.
- **Cards are taller than chips.** Three teams and two papers take about a screen and a half.
- **On a phone the sidebar starts closed**, so the reasons take one tap to reach.
- **An uploaded or typed proposal is private.** Other teams find only open proposals submitted in IRIS.
- **Sheets vary.** Reading depends on the sheet's own headings. A scan can't be read.

## What it would need

| Part | Work |
|---|---|
| Sidebar, cards, citation numbers, one page | Frontend only. Paper Chat's frame (`DOCKED_PANEL_CLASS`, `ResizeEdge`, `MINIMIZED_SHEET_CLASS`) and Discover's `ResearchCard` already exist. Changes `SubmissionPage.tsx`, `Results.tsx`, `Teams.tsx`, `PaperList.tsx`, `Quotes.tsx`, `MoreToConsider.tsx`, `SubmissionProgress.tsx`, `StoppedNotice.tsx` and their tests |
| Upload | Frontend only, if the browser reads the PDF: `pdfjs-dist` is installed and `lib/pdf.ts` already has `pageText`. The file never leaves the device. Finding the sheet's headings is new code |
| Have and need, uploaded or typed | Frontend only: joined to the description as the one `text` the API takes. Showing them apart again after a reload needs two fields |
| Proponents and adviser on an uploaded or typed proposal | **Backend:** a submission stores only a title and text |
| Have and need on a proposal in IRIS | **Backend and a decision:** ADR-081 lets only the title and abstract leave IRIS |
| Another team's adviser | **Backend, small:** `ProposalSummary` has no adviser |
| A paper's abstract, on its card and its page; your own proposal's abstract and people | A second request to the record |
| Contact person's email in the message | **Backend** |

ADR-081 and ADR-082 are still Proposed.

## Research

Mostly read as search excerpts. Read a source in full before citing it in the thesis.

| Source | What it changed |
|---|---|
| [Reciprocal explanations, 287 people](https://arxiv.org/html/1807.01227v1): showing both sides' benefit led to more messages when contact had a cost. Online dating, not research | Both directions on each team and in the first message |
| [Google PAIR](https://pair.withgoogle.com/chapter/explainability-trust/): explain what helps the decision; confidence displays can confuse | "May fit" and "May partly fit", no percentages |
| [Kim et al., FAccT 2024](https://dl.acm.org/doi/fullHtml/10.1145/3630106.3658941): warnings reduce overreliance but don't remove it | The warning stays at the foot of the sidebar; "Check first" opens with a line |
| [Elicit](https://elicit.com/solutions/systematic-review) (vendor page): the source sentence behind each claim | Each point has a number that opens its sentence |
| [NN/g: waits](https://www.nngroup.com/articles/designing-for-waits-and-interruptions/) and [empty states](https://www.nngroup.com/articles/empty-state-interface-design/) | Three named steps you can leave; a next step on no match |
| [NN/g: explaining AI](https://www.nngroup.com/articles/explainable-ai/) and [Shape of AI: citations](https://shapeof.ai/patterns/citations): people check a claim more when its source is one step away | Opening a line shows both sentences there, with their numbers |
| [NN/g: progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/) and [cognitive load](https://www.nngroup.com/articles/4-principles-reduce-cognitive-load/) | One short line each, but "Check first" and "Key" show before a line is opened |
| [NN/g: cards](https://www.nngroup.com/articles/cards-component/) | The whole card opens one page |
| Baymard: [Back button](https://baymard.com/research-articles/back-button-expectations) and [same place](https://baymard.com/research-articles/return-same-place): Back should return people to where they were | Each team and paper has its own address, and Back returns to its card |
| [GOV.UK: file upload](https://design-system.service.gov.uk/components/file-upload/) | One message for each thing that can be wrong with a PDF |
| [Baymard: comparison](https://baymard.com/research-articles/user-friendly-comparison-tools): side by side helps much less on phones | On phones the sidebar opens over the page |

**Built** in IR-1469, with these changes to the prototype: an address for each result, sentences inside each line, "Check first" and "Key" on closed lines, and separate PDF messages. Still not built: have and need beside a proposal in IRIS, another team's adviser, and sending the message from IRIS.

## Checked

- By script at 1366, 1024, 955, 768 and 375 px, 26 screens and states: no sideways scroll, no text under 4.5:1, no skipped headings, and controls at least 44 px high on a phone. Citation numbers are smaller, with a larger touch area.
- By keyboard: resize, close and reopen the sidebar, open a line, follow a citation and return to the same number.
- By script: ideas from "More to consider" land in the right box, and a search ends on the results.
- Not checked: reading a real sheet (the prototype loads a made-up one), a screen reader, a real phone, or anyone from CIT-U.

All content is made up; an uploaded or typed proposal always leads to the mango example. After editing `src/`, run `python prototypes/unilink-ui/build.py <path to frontend/node_modules>`.
