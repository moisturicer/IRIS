# UniLink UI: critique, directions and research

For the UniLink spec (IR-1452). This is a design round: no React page changed. Open `index.html` first.

> ⚠️ DEGRADED: single-context. The critique was done by one reviewer with no subagents, as the user asked, and was not scored.

## What is wrong today

Seen in the running app at 1280 and 375 px, unless marked "code only".

| Problem | Example |
|---|---|
| The answer comes late | The first team starts 983 px down on desktop and 1,205 px on a phone, after every question |
| The same quotes appear twice | "We have a mobile app for farmers." / "We also need farms where the app can be tested." is shown two times under "They may also want what you have", because two offers point at the same pair |
| One team is split up | What a team may have and what it may want sit in different sections: on a phone, 1,205 px and 3,395 px down |
| No next step | A title opens an abstract. Nothing says how to reach the team, or whether it was told |
| What you have is never listed | The API returns `offers`, but the page doesn't show them |
| The proposal page contradicts itself | "Papers to build on" lists a paper while "Related published research" says it "has not been compared yet" |
| Using your own proposal is hard to find | It sits below the idea form, with a second copy of the same notice |
| No match is a dead end (code only) | It says nothing was found and offers nothing to do |

Worth keeping: quotes from both sides, plain wording, results kept after a failure, and the note that it is safe to leave.

## Three results pages

| | A. Teams first (recommended) | B. Needs and teams grid | C. Your text, with notes |
|---|---|---|---|
| Idea | Which teams, what each may have for you and you for them; quotes under each team | Your needs down, teams across; pick a cell to read both quotes | Your sentences on the left, what each led to on the right |
| Benefits | Answer first, one place per team, works with one team or three, smallest build | Easiest to compare teams; shows what nobody has | Your quotes never repeat; clear where each finding came from |
| Drawbacks | Questions move below the teams; still a long page | Desktop shows one quote pair at a time, which bends the "every match shows both quotes" rule; sparse with one team; needs a second phone layout | One team is spread over several places; proposals need a second request for the abstract; most work |
| React files | `Results.tsx`, `Teams.tsx`, `Quotes.tsx`, `SubmissionPage.tsx`, small edits to `MoreToConsider.tsx` and `PaperList.tsx`, one helper that merges repeated pairs | `Results.tsx`, `Teams.tsx`, a new grid component | `Results.tsx`, `Teams.tsx`, `SubmissionPage.tsx`, `useSubmission.ts`, a new annotated text component |

Each also needs its tests changed. A is not shorter than today: the mango example is about 3,760 px on desktop and 5,170 px on a phone, against 3,363 and 4,735 px for the live result. The two hold different content, so this is only a rough comparison. What A changes is that the summary names every team before the detail starts.

## The other screens

| Screen | Change | React files |
|---|---|---|
| Start | One choice, "Write an idea" or "Use my proposal"; one notice | `UniLinkPage.tsx`, `IdeaForm.tsx`, `OwnProposals.tsx`, `SubmissionList.tsx` |
| Progress | Named steps; says you can leave | `SubmissionProgress.tsx` |
| No match, stopped, refused | Says what happened and gives a next step | `Teams.tsx`, `StoppedNotice.tsx`, `words.ts` |
| Proposal page | One "Published research close to this proposal" section, so the two can't disagree; a "Find partners" entry | `BuildOn.tsx`, `RelatedPublishedResearch.tsx`, `DiscoverableCard.tsx`, `RecordDetailsRail.tsx` |

## Needs backend work

Hidden until "Show parts that need backend work" is pressed.

- The Contact person's name and email on the results page. Today they are only in the notice sent when two open proposals match.
- A notice when a search ends.

"Write to them" needs none: the browser builds a message to copy from data it already has. IRIS doesn't send it.

## Research

Most of these were read as search excerpts, not in full. Read the source before citing one in the thesis.

| Source | What it says | What it changed |
|---|---|---|
| [Reciprocal explanations study, 287 participants](https://arxiv.org/html/1807.01227v1) | When contacting someone has a cost, explaining the benefit to both sides led to more messages (53% against 36% of viewed recommendations). It studied online dating, not research, and the gain did not hold when contact was cheap | Both directions sit together under each team and in the first message |
| [Google PAIR: explainability and trust](https://pair.withgoogle.com/chapter/explainability-trust/) | Explain what helps the decision; confidence displays can confuse | "May fit" and "May fit in part", never a percentage |
| [Microsoft HAX guideline 2](https://www.microsoft.com/en-us/haxtoolkit/guideline/make-clear-how-well-the-system-can-do-what-it-can-do/) | Say how well the system works | One line: it can be wrong, and it read only titles and abstracts |
| [Kim et al., FAccT 2024](https://dl.acm.org/doi/fullHtml/10.1145/3630106.3658941) | Uncertainty wording reduces overreliance but doesn't remove it | The warning stays, and so do both quotes and "Check first" |
| [Elicit](https://elicit.com/solutions/systematic-review) (vendor page) | Shows the source sentence behind each claim | Quotes sit next to the claim |
| [Profiles RNS](https://kpresearcherprofiles.org/Profiles/about/default.aspx?tab=overview) | A research networking tool that explains why a person matched | A reason for each match |
| [Borromeo et al., 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4376239/) | Researchers wanted to keep track of possible collaborators | Not built: saving a team is a later idea and needs backend work |
| [NN/g: waits](https://www.nngroup.com/articles/designing-for-waits-and-interruptions/) | Show the steps left and let people leave | The progress page |
| [NN/g: empty states](https://www.nngroup.com/articles/empty-state-interface-design/) | Give the status and a direct next step | "Edit your text" and "Browse open proposals" on no match |
| [NN/g: accordions](https://www.nngroup.com/articles/accordions-on-desktop/) | Useful on small screens; poor when people need several sections at once | Quotes open on desktop; on a phone only the first per team |
| [NN/g: in-page links](https://www.nngroup.com/articles/in-page-links-content-navigation/) | They help on long pages | The row of links under the summary |
| [Baymard: comparison tools](https://baymard.com/research-articles/user-friendly-comparison-tools) | Comparison tables help on desktop, much less on phones | The main reason B isn't recommended |

## What was checked

- Every page and state at 1280, 768 and 375 px by script: no sideways scroll, no text under 4.5:1 contrast, no skipped headings, no broken in-page links, no main button under 44 px on a phone.
- By keyboard: tab order and visible focus on A, opening and closing quotes, "Write to them", grid cells on B, and the choice on the start page.
- Not checked: a screen reader, a real phone, or anyone from CIT-U using it. The refused and no-match pages of the live app were read from the code, to avoid adding submissions to the shared preview.

All names, proposals and AI answers in the prototypes are made up. To rebuild after editing `src/`: `python prototypes/unilink-ui/build.py <path to frontend/node_modules>`.
