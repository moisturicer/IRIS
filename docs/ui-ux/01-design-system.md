# 01 — Design System

A system exists. It is systematically bypassed. **The recommendation is adoption, not replacement.**

> **Amended 2026-09-25 (IR-356).** The project lead authorised redesigning the frontend and changing this system where that serves the product, provided this document records it. The amendments are marked **IR-356** below; they supersede the text they sit beside.

---

## IR-1371 — Dark-mode semantic palette (proposed, pending lead approval)

The token foundation for [IR-1370](https://citiris.atlassian.net/browse/IR-1370) is not a complete appearance rollout. The default root resolves light; `data-theme="dark"` on the HTML root selects warm charcoal. Preference, first-paint handling and component migration belong to later tickets. Existing stone and brand utilities retain their original values. The palette guard stays in force.

| Role (Tailwind) | Light | Dark |
|---|---|---|
| `canvas` | #FFFFFF | #181716 |
| `surface` | #FFFFFF | #201E1D |
| `overlay` | #FFFFFF | #292624 |
| `scrim` | #1C1917 | #000000 |
| `selected` | #E7E5E4 | #34302E |
| `divider` | #D6D3D1 | #383431 |
| `ink` | #1C1917 | #EEE9E4 |
| `ink-quiet` | #57534E | #B0A8A1 |
| `action` | #6B0F12 | #913A40 |
| `action-hover` | #8B1316 | #A64D53 |
| `action-press` | #5A0C0F | #87343A |
| `action-ink` | #FFFFFF | #FFFFFF |
| `action-line` | #6B0F12 | #E3A1A4 |
| `accent` | #6B0F12 | #E3A1A4 |
| `field` | #8F8884 | #938B84 |
| `focus` | #6B0F12 | #E3A1A4 |
| `disabled-ink` | #A8A29E | #827A74 |
| `disabled-surface` | #F5F5F4 | #34302E |
| `cleared` | #1E6B3F | #87C99A |
| `cleared-line` | #3F8A5A | #65A97D |
| `cleared-wash` | #EAF3EC | #243B2C |
| `review` | #8A5300 | #E8BB70 |
| `review-line` | #B07A1E | #CC9B4B |
| `review-wash` | #FBF0DA | #3C3020 |
| `attention` | #6B0F12 | #E3A1A4 |
| `hl` | #F7E08F | #F7E08F |
| `hl-now` | #F2C94C | #F2C94C |
| `hl-ink` | #1C1917 | #1C1917 |
| `pen` | #B4474B | #B4474B |
| `pen-wash` | #FBEAEA | #FBEAEA |
| `pen-now` | #F5D5D6 | #F5D5D6 |
| `pen-ink` | #1C1917 | #1C1917 |
| `paper` | #FFFFFF | #FFFFFF |
| `paper-ink` | #1C1917 | #1C1917 |

Use `action` for the primary fill, `action-ink` for its label, and `action-line` for its boundary (in dark mode the fill alone is 2.06:1 on overlay). Use `scrim` only for a dimming modal or drawer backdrop; it stays dark in both themes so it does not brighten the warm charcoal canvas. Use `accent` for maroon text, `attention` for outlined blocking status, `focus` for keyboard indicators, `field` for essential boundaries and `divider` for decoration only. Disabled roles are for actually inactive controls, not helper text. IR-1290 cleared/kept green and review/reset amber remain outlined, icon-and-word statuses. No gold, retired wash or colour-only status. Fixed paper, match yellow and review pen rose roles remain unchanged; use the explicit matching ink, not dark chrome ink, on these backgrounds. No PDF page inversion or annotation recolouring.

Independent relative-luminance checks: 53 pairs per theme meet 4.5:1 text or 3:1 non-text. Minimum ratios (text/non-text): light 5.60/3.49, dark 5.51/3.90. This is not a browser audit. Actual component usage, focus offsets, alpha compositing and annotation behaviour require later verification. No appearance preference is enabled here.

## 0 · IR-356 amendments at a glance

| Area | Rule now | Replaces |
|---|---|---|
| **Palette** | **White, black, grey (`stone`) and maroon (`brand`, `light`, `dark` and `press`) only across the whole interface, plus one yellow highlighter (`hl`) for matches and one rose pen (`pen`) for a reviewer's marks (IR-1097, D6). `brand-50`, `brand-100` and `brand-200` are retired.** No green, amber, orange, red, blue, violet, teal or sky. Errors and rejections use maroon. `brand-400…600` are bright reds, not maroon — do not use them. **IR-366 completed the rollout:** the final shared stragglers were converted and `src/test/palette.test.ts` now rejects off-palette hue utilities, `gray`/`slate`, and see-through white backgrounds across the whole frontend with no allowlist. Gold remains on the logo image only. | "Semantic colours come from Tailwind defaults — green/amber/red/blue" (§1) |
| **Status tones** | **IR-1290 amends this row: five tones, none filled.** *active* is amber text and outline (`review`, `review-line`) on white; a new *cleared* tone is green text and outline (`cleared`, `cleared-line`) on white; *attention* is a maroon outline on white with its icon, never a fill. *quiet* and *settled* are unchanged. The wording below is what it read before. Four, by meaning: **quiet** `stone-700` text on **no fill**, outlined `stone-300` (not yet with a reviewer; **IR-558** — it inherits the surface it sits on rather than adding a grey of its own, and stays told apart from the other tones by its outline and label) · **active** white, `brand` text, `stone-300` outline (with a reviewer, or recoverable; IR-1097) · **attention** solid `brand`, white text (terminal or blocking) · **settled** white with an `stone-900` outline and text (finished; IR-1097: only attention is filled). Every chip carries its label, and the states that stop a record also carry an icon: **revision requested** is *active* with a return arrow, **rejected** is *attention* with a ban sign — soft versus solid, arrow versus ban, never alike (§7). **IR-358:** defined once as `TONES` in `components/ui/statusTones.ts`; use it rather than restating the classes. **IR-366:** the palette guard now covers every frontend source file with no staged exception list. | The per-status colour families in §7–8 |
| **Type** | **Inter** for the interface and **EB Garamond** (`font-display`, weight 600) for titles and section headings on reading surfaces (Paper View, Paper Chat). Both **self-hosted** through `@fontsource` and bundled by Vite — no font CDN. Inter was declared but never loaded before this; every screen had been rendering in the OS fallback face. Display sizes above the 11–16 px body scale: `text-section` (22 px) section headings in the reading column, `text-3xl`/`text-4xl` (30/36 px) a paper's title | "`Inter` with a system fallback stack" (§1) |
| **Reading measure** | Long-form text (an abstract) at `text-lg` with `leading-7` (1.75), about 65 characters wide, left-aligned, never justified | — |
| **Actions** | Page actions are 44 px pills from `components/ui/pillStyles.ts`: **one** `PILL_PRIMARY` per row (the most important action for this viewer), the rest `PILL_SECONDARY` (no fill, `stone-300` outline, IR-558), a toggle that is on `PILL_SELECTED` | Mixed 32–36 px rounded-rect buttons |
| **Surface roles** | **IR-558.** Three backgrounds, named in `tailwind.config.js` and used by the shared components: **`canvas`** (white since IR-1132, was `stone-50`) is the one ground under every screen, replacing the cool-grey page body and the warm-grey app frame; where white on white loses an edge, a `stone-200` rule or a `stone-50` section fill carries it, never a shadow, and Paper View's paper column stays on Desk Stone (`stone-200`); **`surface`** (white) is content — a card, a panel, a field; **`overlay`** (white, opaque) is anything that floats over content — a toast, a menu, a dialog, the PDF toolbar and the view switch. Passive chips and secondary pills have no fill, so they take the surface they sit on. A screen may add a different background only for a named functional role (a selected row, a code block, a loading skeleton); "a slightly different white" is not one | The page body in `gray-50`, the app frame in `stone-100`, and see-through white (`bg-white/60`, `bg-white/90`) on cards and reading controls |
| **Reading workspace** | **IR-569.** A record page opens with one **record bar** (Back, sections as tabs in a grey box with the current one filled maroon). Ask IRIS is a 56px round maroon icon at the bottom right, gone while its panel is open. **Paper** is a full-height workspace after the alphaXiv PDF view: the bar, then the reader and Ask IRIS divided by hairlines (`stone-200`/`stone-300`), no cards, gaps or shadows between them; only the PDF pages are white. The record bar, the reader's toolbar and the panel's header are `stone-100`, the desk behind the pages `stone-200`, the section tabs are a recessed `stone-200` track (inset shadow) with a sliding maroon thumb, and the scope chip is a `brand-50` tint: tints of the palette, not new hues. Over the paper (below 1000 px of content) Ask IRIS is a drawer with one soft leftward shadow and a `stone-900/25` scrim. The layout reads the `reading` container's width, not the window's | The floating pill section switch, a floating *Ask about this paper* button, and the reader and chat as rounded cards beside each other |
| **Record Overview header and Record details** | **IR-1264** (decided by Lee Jasmin Adolfo, 2026-11-21; prototype `docs/ui-ux/prototypes/record-overview-light.html`). The title is sized by its length, read from the `overview` container (`overview-roomy`, 40 rem): up to 80 characters `text-5xl` (48 px; `text-4xl` narrower), up to 160 `text-4xl` (36 px; `text-display`), longer `text-3xl` (30 px; `text-2xl`), never cut. The byline is one row of **people pills**, one per author and one for the Adviser: a `stone-100` pill, 44 px below 640 px of the `reading` width and 36 px from there (`CONTROL_SIZE`), with a 28 px initials disc, maroon for an author and white with a `stone-300` ring for the Adviser, whose name is followed by "· Adviser". The header carries no status and no institution or year line. **Status lives in Record details**: the first line of Review & routing for a participant, a *Status* row in *About this record* for anyone outside the review while the record is not published, and nothing on a published paper. Review & routing is a summary (one line per party, outcome, the *Preserved* mark, then *See review history*, which opens Review). *About this record* shows anyone outside the review only rows that say something (no em dash, *Not declared* or *Not flagged*); its owners and reviewers see every row, decided by participation, never by role (IR-411). The owner's "Your submission" card is gone: the revision banner and document requests are what waits on them | The status chip under the title, the "Institution · Completed YYYY" line, the byline without pills, the full tracker in the rail (holders, clearance strip, seats, routing, document-request and resubmission history), the "Your submission" card, and one 48 px title size for every length |
| **Ask IRIS page** | **IR-570.** The answer column is the page's one `surface`; history is a `stone-50` section fill and sources are `canvas` with a `stone-200` rule, and the transcript, toolbar and composer add no white of their own. The page reads its own width: from **900 px** (`ASK_PANELS_INLINE_PX`, the 640 px reading minimum plus the 260 px history) history and sources sit beside the answer as before; below it they are **closed by default and open one at a time as drawers** (`ChatDrawer`): `overlay`, history from the start edge and sources from the end, one soft shadow towards the answer, a `stone-900/25` scrim, the page behind inert, focus moved in, kept in and returned to the toggle. New chat moves into the history drawer. Toggles take 44 px there. The page is `h-dvh` and the viewport declares `interactive-widget=resizes-content`, so the composer stays above a phone's keyboard; keyboard hints are hidden on coarse pointers. A streaming answer says what it is doing in **one** polite live line under its text, which also carries the screening count. **The composer** is one rounded field, `max-w-3xl` on an empty chat, holding one line that grows up to `max-h-40` over a row of round icon controls (attach, disabled until uploads exist; compare), a `stone-100` settings pill (`ModelPill`: research depth where the AI runtime has it, otherwise a read-only Auto, never a model choice, per ADR-049 §16) and Send, which is `stone-100` until there is something to send. Starter questions are a hairline list (`StarterQuestions`, also in Paper Chat). A streaming answer ends in a hard-step text caret, held still under reduced motion. Inline citation numbers are 12 px on `brand-50`, and the sources button repeats them | History squeezing the transcript into a strip at 360 px, `#FBFCFD` and white layers inside the chat, and a second status region in the candidate list |
| **Reading controls** | **IR-569.** One scale for every control in the reading surfaces (record bar, reader toolbar, Ask IRIS), in `paper-view/controls.ts`: **44 px on touch, 36 px beside a pointer**, `rounded-lg`, 13 px semibold; an icon-only control is the same size square (so `Button size="icon"` is now **44/36 px**, was 44/32). Three states: outlined at rest (`stone-300`), an Ink outline on white when on (IR-1097), and the one filled state (Send). **Page actions** (View, Save, Cite, Share) stay 44 px pills, one filled per row. Text controls name their size with the type scale (`text-small`), never `text-[13px]`. Sizes read the `reading` container, never the window (`lg:`), so the sidebar and Ask IRIS beside a paper change them too. **A concentric inner shape** (the section thumb inside its track) is one radius step smaller (`rounded-md`), the only sanctioned use. Held by `readingStandards.test.ts`, with a shrinking allowlist for the older files (the dialogs' pixel text sizes, three `rounded-md`s). | Controls at 32, 34, 36, 40 and 44 px and `rounded-md`, `rounded-lg` and `rounded-full` side by side on one screen |
| **Ask IRIS page** | **IR-570.** The answer column is the page's one `surface`; history and sources beside it are `canvas`, and the transcript, toolbar and composer add no white of their own. The page reads its own width: from **900 px** (`ASK_PANELS_INLINE_PX`, the 640 px reading minimum plus the 260 px history) history and sources sit beside the answer as before; below it they are **closed by default and open one at a time as drawers** (`ChatDrawer`): `overlay`, history from the start edge and sources from the end, one soft shadow towards the answer, a `stone-900/25` scrim, the page behind inert, focus moved in, kept in and returned to the toggle. New chat moves into the history drawer. Toggles take 44 px there. The page is `h-dvh` and the viewport declares `interactive-widget=resizes-content`, so the composer stays above a phone's keyboard; keyboard hints are hidden on coarse pointers. A streaming answer says what it is doing in **one** polite live line under its text, which also carries the screening count. **The composer** is one rounded field, `max-w-3xl` on an empty chat, holding one line that grows up to `max-h-40` over a row of round icon controls (attach, disabled until uploads exist; compare), a `stone-100` settings pill (`ModelPill`: research depth where the AI runtime has it, otherwise a read-only Auto, never a model choice, per ADR-049 §16) and Send, which is `stone-100` until there is something to send. Starter questions are a hairline list (`StarterQuestions`, also in Paper Chat). A streaming answer ends in a hard-step text caret, held still under reduced motion. Inline citation numbers are 12 px on `brand-50`, and the sources button repeats them | History squeezing the transcript into a strip at 360 px, `#FBFCFD` and white layers inside the chat, and a second status region in the candidate list |
| **Ask IRIS and AI Overview polish** | **IR-1306** (asked for by Jive Tyler I. Revalde, 2026-11-23). **Research progress:** the Folio Ribbon loader replaces the spinning ring, and the heading names the kind of step the run reported in library words (`VERBS` in `ReasoningBar.tsx`), each rising out of a soft blur (`verb-in`, 380 ms); a screen reader hears one steady heading. Paper titles a step names are set in Garamond and arrive one by one (`shelf-in`). **Answers:** one reading type for Ask IRIS and the AI Overview (`ANSWER_MARKDOWN`): 16 px Inter at 1.75, model headings 17 px ink Garamond with no rule, maroon list markers; the Overview adds only justified paragraphs. The Overview's larger lead paragraph is retired. A sub-list indented short of its parent's text is nested where the model meant it (`nestLists`). **AI Overview container:** it now sits in a `rounded-card` with a white header (maroon mark disc, Garamond heading, an *AI-generated* pill, Copy), a `stone-50` body and a footer line saying AI wrote it, reversing IR-569's "no card, no provenance label". **Conversations pane:** a quiet *Conversations* header; *New conversation* is a ghost row under the search box, above Pinned; every row and button in the pane hovers in `brand/[0.07]`; *Earlier conversations* is gone from the pane (each still opens at its own address); *Load more* is a dashed full-width *Show older conversations* row with the IRIS loader while it loads. **Starter questions:** an index of rows, each with its kind (Topics, Findings, Data, Summary) and an icon, two to a row once their own box is 34 rem (`starters-wide`), under the mark and one plain line. **Second pass (2026-11-24):** model headings in answers and the Overview are **maroon** Garamond on a ladder above the body (21 / 19 / 18 / 17 px), since 17 px Garamond read smaller than 16 px Inter; **citation marks** in chat and the Overview are small maroon superscripts with no fill (a faint maroon wash and underline on hover), as in a printed paper (third pass, 2026-11-24, replacing the white-on-`brand/70` chip); the *AI-generated* pill is removed (the footer line stays); the research block shows only the verb, chosen from the phase and tool the run reported (no step chip, no titles; the step is read to screen readers); the Ask IRIS **conversations pane is on the right**, its resize edge and arrow keys mirrored; Paper Chat's opening is centred at the composer's width and its chat history is a sheet with New chat, Today/Yesterday dates and the Here look; the **latest question is edited in place**: Enter sends the edit and the old question and answer leave the page (the conversation keeps both; this browser remembers which it set aside). **Third pass (2026-11-24):** a press on the empty space of the collapsed app sidebar or the closed conversations strip opens it (`isControl` keeps links and buttons to their own job); a click elsewhere on the paper puts a citation's maroon outline away until another citation lands; My Library rows drop the sentence under the title (*… Nothing to do yet.*, *Waiting on you: …*) and the section notes, show the Adviser by an icon instead of *Adviser:*, and the server's status labels are short: *Adviser review*, *Office review · IERC*, *RDCO decision*, *Revision requested · IERC*, *Documents requested · Adviser*, *Draft*. |
| **My Library Overview** | **IR-1321** (asked for by Hermoine Zozobrado, 2026-11-24). *Waiting on you* is the Overview's right column (22 rem, first on a phone), the one place for what an author must act on: each paper's title, the server's status line and one outlined link per open request. Its counter is a maroon outline, not a fill. With nothing waiting it says *Nothing needs your action* on white, and only once the list has loaded. The Reading shelf card is gone: *Continue reading* (with *Open saved papers*) and *Recently opened* sit under Recent submissions as two plain sections; *Your folders* leaves the Overview. Submission rows carry no per-request button: a waiting paper's row opens its Documents tab. | The full-width *Waiting on you* band with a solid maroon icon and counter; the Reading shelf card; per-request pills on rows |
| **Request changes and Submit added documents** | **IR-1322** (asked for by Hermoine Zozobrado, 2026-11-24; ADR-022 Amendment 8). **Documents tab, owner:** one bar at the top, *Changes requested by* each party once. Its Submit is *Submit new version* while a revision is open and *Submit added documents* otherwise, a solid maroon pill once there is something to send and `stone-200` with `stone-600` text, disabled and described by its reason, until then (a disabled primary is grey, never faded maroon). While anything is asked for, every slot is listed with *Upload*; an upload not yet sent reads *Added, not sent yet* (maroon-dark, `fa-file-pen`) and has a trash can, whether requested or not. **Finish review:** the verdict reads *Request changes*; choosing it opens a `stone-50` panel with *The paper itself needs changes* (ticked) and, for a reviewer who may request documents, the type's picklist and *Other document*. Asking for neither holds Submit with a one-line reason. | *Request revision*; *Revision requested by* and *Documents requested by* as two items for one party; "Each is sent as soon as you upload it"; Upload only on a requested slot; a Submit new version that opened its dialog while nothing had changed (IR-876) |
| **My Library Overview side cards** | **IR-1323** (asked for by Hermoine Zozobrado, 2026-11-24; amends the IR-1321 row). The right column (22 rem) is three fixed rectangles in one stack: *Waiting on you* (24 rem tall), *Continue reading* and *Recently opened* (16 rem each). Each card's heading, and *Continue reading*'s *Open saved papers*, stay put while its list scrolls inside it (`overflow-y-auto overscroll-contain scrollbar-thin`), so no list is cut to a count: every waiting paper, every paper marked Reading, and up to 20 recently opened. An empty card keeps its size and says what will appear there. The left column is Recent submissions alone. On a phone the three cards come first, then the records. | *Continue reading* and *Recently opened* under Recent submissions in the left column; lists cut to 3–4 with *Show all*; *Recently opened* hidden when empty |
| **My Library tabs** | **IR-1324** (asked for by Hermoine Zozobrado, 2026-11-24; the layout was agreed in chat first). **Tab names are Title Case** (My Submissions, Saved Papers, Saved Calls, Download Requests) at the owner's direction, an exception to the sentence-case label rule. **The current tab is a filled maroon pill** with white text (the owner's choice B); the others are plain text that greys on hover. The underline and the rule under the tabs are gone. **Toolbars sit on the page, not in a box**: one full-width search field (`LibrarySearch`), filled stone-100 with no outline until it has focus, on My Submissions, Saved Papers and Saved Calls, and filters as underlined words on a ruled line (`UnderlineFilters`), every option always shown, no counts. **My Submissions** shows each group under a plain heading, with no fold or chevron, and an empty filter says what would be there. **Saved Papers**: the Folder picker is gone. Folders are grey folder tiles (a drawn two-tone stone folder) giving each name and its paper count, with no History tile: History opens from *Manage history* under the Overview's *Recently opened*, or, for a reader with no Overview, from *Manage reading history* beside the folders' subtitle (ADR-044 amendment 2026-11-24). **+ Folder** names a new folder in a dialog and is greyed at the account's limit; each tile has a "⋯" menu with *Rename* (a dialog) and *Delete folder*. Closing a dialog by Cancel, ×, Escape or a click outside just closes it, with no warning. The no-folders state is a dashed tile. A folder opens with *All saved papers* to go back, and no longer carries Rename or Delete; the reading filters sit under a *Papers* heading. **Overview**: *Continue reading* is removed, *Waiting on you* (28 rem) and *Recently opened* (20 rem, the ten newest) are drawn alike: stone border, white, black heading, a rule under the heading, and ruled rows (only *Waiting on you*'s count stays maroon), and each waiting paper has one small text link, *Submit documents*. | Tabs in sentence case; search and filters inside a bordered box; filters shown only when they held a record; folded groups with chevrons; folders in a dropdown; *Continue reading* card; one pill per request |
| **Overview side cards, one height** | **IR-1325** (asked for by Hermoine Zozobrado, 2026-11-24; amends the IR-1324 row). *Waiting on you* and *Recently opened* are both 24 rem (`SIDE_CARD_HEIGHT`), so the right column reads as two equal cards. Each list still scrolls inside its card. A faint `stone-200` rule under My Library's tabs separates them from the page, matching the cards' heading rules. Folder tiles are narrower, one more to a row from `sm` (2/4/5/6 columns). With no folders, Saved Papers shows the same framed empty state as *No saved papers yet*: *No folders yet*, with a *New folder* button. | *Waiting on you* 28 rem and *Recently opened* 20 rem; no rule under the tabs; folder tiles 2/3/5 columns; a dashed one-line "No folders yet" tile |
| **Side-card rule** | **IR-1328** (asked for by Hermoine Zozobrado, 2026-11-24; amends the IR-1325 row). The `stone-200` rule under a side card's heading belongs to the card, not its list, so an empty, loading or failed card keeps it. An empty card's sentence sits under the rule as plain text; *Waiting on you* has no circle-check. | The rule was the list's top border and went away with the list; *Waiting on you*'s empty text had a circle-check |
| **History pop-up** | **IR-1331** (asked for by Hermoine Zozobrado, 2026-11-24; option C; ADR-044 amendment 2026-11-24 b). *Manage history* (Overview) and *Manage reading history* (Saved Papers, readers with no Overview) open `HistoryDialog`, a `md` `Modal`, over the page; the tab does not change. Rows are compact like a browser's history: a tick box, the title in `text-small` semibold, wrapping rather than cut (the Full Text Rule), as a link that opens the paper and closes the pop-up, and the day opened, in `text-label`; a paper the reader can no longer read is an italic stone row with no link. The pinned footer holds *Select all* (indeterminate when some are ticked, with the count) and *Clear history* (outline, disabled until a row is ticked), which opens a `ConfirmDialog` naming how many. No Pause control; a paused history shows a note with *Turn history back on*. | A History view inside the Saved Papers tab, which moved the tab highlight, with the full paper table, a Keep reading history switch and a Clear history that cleared everything at once |
| **Small row actions** | **IR-1325** (asked for by Hermoine Zozobrado, 2026-11-24). A document row's *Download*, *Upload* and *Remove* keep their words but are drawn as a 28 px pill (`SMALL_ACTION_PILL`, `text-xs`) inside a target that stays 44 px on touch and 36 px beside a pointer (`SMALL_ACTION_TARGET`), so they look small without becoming harder to hit (IR-1092). The *Open* buttons are gone: a version's title in the row's versions list (*Version 1*) opens it, and an attachment's name opens it, both underlined maroon on hover. | `PILL_SECONDARY` at full size (44/36 px, `text-sm`), and a separate *Open* button on each version and attachment |
| **Reading controls** | **IR-569.** One scale for every control in the reading surfaces (record bar, reader toolbar, Ask IRIS), in `paper-view/controls.ts`: **44 px on touch, 36 px beside a pointer**, `rounded-control`, 13 px semibold; an icon-only control is the same size square (so `Button size="icon"` is now **44/36 px**, was 44/32). Three states: outlined at rest (`stone-300`), an Ink outline on white when on (IR-1097), and the one filled state (Send). **Page actions** (View, Save, Cite, Share) stay 44 px pills, one filled per row. Text controls name their size with the type scale (`text-small`), never `text-[13px]`. Sizes read the `reading` container, never the window (`lg:`), so the sidebar and Ask IRIS beside a paper change them too. Held by `readingStandards.test.ts` (no Tailwind radius size in the reading surfaces) and, app-wide, by `radius.test.ts`. | Controls at 32, 34, 36, 40 and 44 px and three different corners side by side on one screen |
| **Palette guard** | **IR-366 closes IR-358/IR-558's staged rollout.** `src/test/palette.test.ts` scans every `.ts`, `.tsx` and `.css` file under `src/` (excluding only its own deliberate fixtures) and rejects off-palette hue utilities, `gray`/`slate` colour utilities, and see-through white backgrounds, and (IR-1097) the retired tints `brand-50`/`100`/`200`, maroon at 5 or 10 percent, gold, cream and the loose hexes `#fbe4e4`, `#fcfcfb`, `#5a0c0f`, `#fdf2f2` in shipped source (test files are exempt: they name them as fixtures). **There is no exception allowlist to grow back.** | "`gray`/`slate` are greys and pass" |
| **Font-size guard** | **IR-1037.** `src/test/fontSize.test.ts` scans every non-test `.ts` and `.tsx` file under `src/` and rejects an arbitrary font size: `text-[` followed by a number and `px` or `rem`, written instead of a type role. The sizes already in the code are recorded **per file** in `src/test/fontSizeAllowance.ts` (268 uses when it landed: 236 at 12 px or more, 32 below it, kept in a group of their own). A file may use fewer than its allowance, never more, and the test then fails until the number is lowered, so the list only shrinks; a file not listed may use none. Once the sub-12 group is empty nothing under 12 px can come back. A failure names the file, the class and the nearest role. **14 px has no role of its own:** IR-1038 maps it to `text-body` (§1 Type, below). `readingStandards.test.ts` holds an older, name-only version of the rule for six dialogs; remove them from both when they are migrated (IR-1042) | Choosing a size by number, and a new screen quietly adding one |
| **`Button`** | `size="icon"` (44 px below `lg`, 36 px above, as of IR-569; `aria-label` required by the type) and the `aria-pressed:` state on `ghost` — **added by IR-352**, listed here because this section is the one place to find the current system | "5 variants × 3 sizes" (§3) |
| **Header search** | Not shown on Paper View (a reading surface). It is inert on every screen — it has no handler — which is a separate fix | — |

### IR-405 amendments: the design language for the whole redesign

The IR-374 redesign extends the IR-356 direction from Paper View to every screen it rebuilds (`docs/frontend_redesign_spec.md` §4.12). IR-405 (F0) put the tokens and shared components in place. Each later ticket adopts them as it rebuilds its screen.

| Area | Rule now | Replaces |
|---|---|---|
| **Type roles** | Seven named sizes in `tailwind.config.js`, picked for what the text *is*: `text-display` 28/34 (page and record titles), `text-section` 22/28 (a section heading in the reading column, the top of the fixed 22 / 17 ladder; the AI Overview's own headings are 17 px, `text-lg`, IR-1089), `text-title` 20/28 (dialog titles, card titles), `text-heading` 16/24 (section headings), `text-body` 15/24, `text-small` 13/20 (secondary lines, metadata), `text-label` 12/16 (labels). `display` and `title` are set in `font-display` (EB Garamond 600); everything else in Inter. **Labels are sentence case**: no uppercase-and-tracking labels below 12 px. The size ladder `3xs`–`lg` (11–17 px, IR-452) stays for existing code; new and rebuilt screens use the roles. `src/test/typeScale.test.ts` pins every role's size and leading | The scattered 10–11 px uppercase labels, and choosing a size by number |
| **Spacing** | Tailwind's 4 px base, plus named steps: `section-sm` 16, `section` 24, `section-lg` 32 for the gaps between a page's sections; `card` 20 and `card-compact` 16 for card padding (`p-card-compact md:p-card`) | "Spacing is Tailwind default" (§1) |
| **Surfaces** | A white canvas (IR-1132). Cards are white with a 1 px `stone-200` border and **no resting shadow**. With no shadow to lift it, a card shows hover and keyboard focus by darkening its border to `stone-400`. That is an IR-405 addition; §4.12 does not specify a hover state. Shadow is kept for things that float: dialogs, menus, the mobile sheet | `shadow-card` on resting cards |
| **Action hierarchy** | One maroon primary pill per region (`pillStyles`), outline pills for the rest, text buttons for tertiary actions. Danger is `brand-dark` with its glyph (IR-359) | — |
| **Focus** | A visible 2 px maroon ring with an offset on every interactive element: `FOCUS_RING` in `components/ui/interaction.ts` | Browser default outlines |
| **Motion** | 150–200 ms, opacity and transform only for anything that moves or appears, and none under `prefers-reduced-motion` (`motion-reduce:transition-none`). A progress bar grows by `scaleX`, not by animating its width. **One deliberate addition to spec §4.12**, whose rule reads "opacity/transform only": hover and focus **colour** changes keep a short transition (`COLOUR_TRANSITION` in `components/ui/interaction.ts`), as every existing pill and link already does. A colour fade moves nothing and causes no reflow, and dropping it would make the rebuilt screens snap where the rest of the app fades. Recorded here under the lead's licence to amend the design system (§0 note), not silently | Spec §4.12 "150–200 ms opacity/transform only" |
| **Dialogs that are tasks** (IR-408) | `Modal` takes three optional props, all off by default: `sheet` (full screen below `md`, a centred dialog from `md` up; spec §4.13, which says `md` where §4.4 says `sm`; §4.13 is followed), `footer` (actions pinned under the scrolling body, so a step's Continue never scrolls away on a phone) and `displayTitle` (the title in `font-display text-title`, as a content title). Publish uses all three. A dialog that asks a question keeps the plain form | `Modal`'s single centred layout at every width |
| **Shared components** | `ResearchCard` (new: one card for a record, `list`/`grid`, with slots; **IR-410 added `compact`**, which keeps a list card's title at `text-title` and its padding compact for a working list, and lets the status row wrap so several chips never overflow a phone), `EmptyState` (action slot, `error` tone, `framed`; Discover's private copy deleted), `UploadDropzone` (replaces `FileUploadZone`: checks before upload when asked to, progress, retry, Enter/Space), `PageHeader` (restyled to the type roles). Details in [14](14-component-inventory.md) §4–5 | §4's "No change for MVP" for these |

### IR-535 amendment: the entry frame

| Area | Rule now | Replaces |
|---|---|---|
| **Entry brand panel** — *superseded by IR-704 (Dossier frame, below); deleted in IR-711* | The sign-in, register, verify and pending screens share `AuthLayout`, whose desktop panel (`AuthBrandPanel`) is a **shelf of bound work**: a `stone-100` ground, a plain statement in `font-display`, one sentence per screen saying what that screen is for, and a row of volumes in `brand`, `brand-dark`, `brand-light` and white whose spines carry only the record types IRIS holds. Chosen by the project lead from an `impeccable` round (2026-10-12). No quotation, figure or claim of prestige. Gold is the two bands at each spine's head and nothing else. **One deliberate exception to the type roles:** the statement is set at `text-4xl` (`2xl:text-5xl`) in `font-display` 600, the size a paper's title takes, rather than at `display` (28px), because it is the one line the screen exists to say. The shelf fades in once (200ms opacity, none under reduced motion) | The cream panel with the design-brief quotation and "a prestigious archive" (signup) and the tagline panel (login) |
| **Shelf entrance** (IR-586) — *superseded by IR-704; deleted in IR-711 with the `shelfRise` plugin* | The volumes on the entry panel's shelf rise 1.5rem and fade in, one after another, 35 ms apart, each over 420 ms (`cubic-bezier(0.22, 1, 0.36, 1)`), so the shelf is full within about a second of load. A spine lifts 6 px under the pointer over 200 ms; it is decoration and opens nothing. Both are opacity and transform only, and neither runs under `prefers-reduced-motion`. **A recorded exception to the Motion row's 150–200 ms:** this runs once, on decoration nobody waits on, and `fade-in-up` already runs 300 ms elsewhere. The stagger is generated by the `shelfRise` plugin in `tailwind.config.js`, because the entry frame takes no inline style. The entrance fills `backwards`, never `both`, so a landed volume's `transform` is free for the hover lift. It replays only if the panel is laid out afresh, as when a window is resized across `lg` | The whole shelf fading in at once over 200 ms (`motion-safe:animate-fade-in`) |
| **`text-spine`** — *superseded by IR-704; deleted in IR-711, as nothing else used it* | A utility in `index.css` that sets `writing-mode: vertical-rl` turned to read bottom to top, for spine titles. Tailwind has no writing-mode utility | — |
| **Register finish** (IR-540) | Consent is given against an inline **data notice** opened by "Read the data notice" (a disclosure, 44px tall, as sign-in's "Forgot password?" is), never against a link. Register is never disabled: a submit without consent marks the box invalid with its own error, because a disabled button says nothing about why (and `opacity-50` was 3.09:1). "What happens next" (verify, then RDCO decides) sits above Register in `text-small stone-600`. Success replaces the form with "Check your email" inside the folder, its three tabs completed plain labels (IR-709): the address in `stone-900` semibold, the two remaining steps under a "What happens next" label, that sign in works once verified and shows the request waiting, the wrong-address sentence in `text-small stone-600`, and Go to sign in as a full-width maroon link. Failures are `AuthAlert`s inside the form — a non-field refusal, an unreachable server, options that did not load (with Try again); no toast | Two `#` links to documents that do not exist, a disabled Register, a success toast with a redirect, and "Failed to load form options. Please refresh." |
| **Pending screen** (IR-537) | Rebuilt in the entry frame. Its title is `font-display text-display` 600, as the type roles say; the older sign-in and register titles (Inter 700, 28px) follow under IR-539. ~~The panel gains a fifth variant, **`declined`**~~ (*superseded by IR-704: the panel was deleted in IR-711; the declined screen now has no lede, so nothing on it can promise the account will open*). "Registered as" is one square catalogue card on `surface` with a 2px gold head rule — square because a thick rule on rounded corners tapers; gold as a border only. No turnaround time anywhere: nothing on the server backs one | The standalone grey card with the amber hourglass, the inline logo lockup and "typically within 1–2 business days" |
| **Register screen** (IR-539) | Built from the shared primitives: `Input` and the new `Select` at `lg`, the password show/hide toggles in `Input`'s trailing slot (44×44, named "Show password" / "Show confirmed password"), and Register on `Button` `full` in maroon (12.3:1 at rest, 9.5:1 on hover). The role choice is a radio group named "I am registering as", drawn as two tiles: the chosen one white with an Ink outline (IR-1097). A required field carries `aria-required` and shows nothing; the one marker the app uses is "(optional)" (see **Marking fields**, IR-585). Password feedback is words, "At least 12 characters" (8 before IR-819) and "Passwords match", with a check glyph as decoration. Both entry titles, sign in and register, now use `font-display text-display` 600, as the pending screen does | Nine controls with no accessible name, `bg-[#F3F3F3]` fields with a green "valid" border, two role buttons that announced no state, "Password looks good." in green alone, and Register white on gold (2.76:1) |
| **Marking fields** (IR-585) | The app marks the **optional** field, never the required one. "(optional)" sits inside the `<label>`, so it is part of the accessible name ("Link (optional)"), in `text-small text-stone-600`. A required field shows nothing and carries `aria-required`; a field that is neither (sign-in, a search box) shows nothing. Every marker comes from `FieldLabel`, through `optional` on `Input` or `Select`, never a hand-typed string. A form with no optional field has no visible marker. Other forms adopt the rule when next touched | "(required)" beside the label that screen readers skip, a maroon `*` on two of five required fields, and "(optional)" typed into labels by hand. Paper View's Route, Reassign and Extend-due-date dialogs and the Decision and Office review dialogs still type their own and move when next touched |
| **Entry tokens guard** | `components/auth/entryTokens.test.ts` fails on a hex value, an arbitrary-value class, an inline style, gold as text or fill, or cream in an entry-frame file. IR-537 to IR-540 add their screens to it | — |

### IR-704 amendment: the Dossier frame

Supersedes the IR-535 **Entry brand panel**, the IR-586 **Shelf entrance** and the **`text-spine`** rows above. The rest of the IR-535 table (register finish, pending screen apart from its panel variant, register screen, the tokens guard) still holds, now inside this frame. Approved by the project lead from an `impeccable` shape round and two preview reviews (2026-10-31). Built in IR-706 to IR-710; IR-711 deleted the split frame.

| Area | Rule now | Replaces |
|---|---|---|
| **Entry frame** | Every entry screen (sign in, register, email verification, pending and declined) uses `components/auth/EntryFrame.tsx`, top to bottom: a white **masthead** with a `stone-200` hairline under it, a **lede** on sign in and register only, the **folder**, and a **footer** on the `canvas`. The page is `canvas` (white); the folder's sheet is the one white surface | `AuthLayout`: a 50/50 split with the brand panel on the left and the form on white on the right |
| **Masthead** | The page's one `<h1>`, visible at every width: the IRIS mark and wordmark (Folio Ribbon since IR-744: the outlined wordmark, 14 px tall on a phone and 16 px from `sm`, maroon), a `stone-200` divider, and the institution's logo, whose alt text names the institution; both come from `config/institution.ts` (IR-768). Both logos keep their natural proportions and are only set smaller on a phone. On sign in and register it carries a Help link, at least 44×44 px and shown at every width, opening account help in place (IR-769). The account-switch link appears only inside each sheet. Verification, pending and declined carry no masthead link | An `sr-only` h1, which IR-211 adopted because the brand panel and the phone brand mark each vanished at the other width |
| **Lede** | A headline in `font-display` 600 at `text-4xl`, `sm:text-5xl`, `lg:text-6xl`, `stone-900` with its last words in maroon ("Your research has *a place.*", "Begin with your *research identity.*"), and one plain sentence in `text-body` (`md:text-lg`) `stone-700` saying what the screen is for. Left-aligned below `md`, centred from `md`. **On a phone the sentence follows the folder**, so the email field stays in the first screenful at 360×640; the reading order changes for plain text only. **Carries IR-535's recorded exception to the type roles:** the headline is larger than `display` because it is the one line the screen exists to say | The brand panel's statement and per-screen sentence |
| **Folder** | Index tabs sitting on the top edge of a white sheet (`rounded-card`, `stone-200` border, `shadow-card-md`, `px-5 py-8`, `sm:px-11 sm:py-10`), with a second `stone-100` sheet offset 0.5rem down and right behind it. `max-w-xl`, or `max-w-5xl` for register's two-column step 3. The tab joined to the sheet is white with a 2 px maroon top edge and maroon `text-small` semibold; this maroon edge on a rounded tab is a **recorded `impeccable` exception** (`border-accent-on-rounded`, scoped to `EntryFrame.tsx` in both `.impeccable/config.json` files). Sign in, verification and the pending screen show one tab that only labels the sheet (`EntryTab`), never a link or a tab role | — |
| **Register stepper** (IR-707) | Register's tabs are `EntrySteps`, a `nav` named "Registration steps". **Completed:** a `stone-900` check, a solid `stone-300` outline on `stone-100`, and a link back to the step. **Current:** joined to the sheet as above, `aria-current="step"`, a maroon number disc. **Not started:** a dashed `stone-400` outline and a dashed number, `aria-disabled`, no `href`, out of the Tab order. State is told by shape and outline as well as colour, and every tab's accessible name is its name plus its state ("Affiliation, not started"). On the confirmation the three tabs are completed plain labels (IR-709). **Narrow phones (IR-711):** below 390 px (the `narrow` screen) the tabs other than the current one show only their mark, a check or a number, with the name kept for screen readers, because three named tabs overran the screen at 320 and 360 px. Each such tab is still 50×46 px | — |
| **Footer** | A `stone-200` hairline, then "© 2026 IRIS · Intelligent Research and IP System" in `text-small stone-600`, plus Data privacy and Terms links with visible focus rings and 44 px minimum targets (IR-769). Both open dialogs without clearing form entries: Data privacy shows the existing interim account notice; Terms identifies institutional review as pending. Escape closes the dialog and returns focus. The pilot-institution footer is removed; the institution remains in the masthead. Approved policies remain with IR-214 | — |
| **Entry motion** | The folder settles once on load (`sheet-settle`: 0.5rem rise and fade, 280 ms, `cubic-bezier(0.22, 1, 0.36, 1)`), and register's step panel cross-fades on a step change (`step-fade`, 150 ms, opacity). Both only through `motion-safe:`; `entryTokens.test.ts` fails on an `animate-` utility on an entry screen that is not. **A recorded exception to the Motion row's 150–200 ms**, carried over from the shelf entrance it replaces: the settle runs once, on load, and nobody waits on it | The shelf entrance |


### IR-856 amendment: connected entry labels and visitor navigation

This amendment refines the Masthead, Folder, Register stepper and Footer rows above for the entry screens. The masthead keeps the single visible `<h1>` with proportional IRIS and institution marks. Its only right-side action on sign in and registration is Help, shown at every width, opening the existing account-help dialog. Sign in keeps one Create an account link below its form; registration keeps its return link below its form.

The sheet's tab row starts at the sheet's far-left border. The label overlaps the sheet's top border by one pixel on an opaque white surface, and a concave return curves its right edge into the sheet's top border. The sheet leaves its upper-left corner square beneath the label; the exposed upper-right and lower corners remain rounded. The Sign in label is a plain span. Registration's current step is likewise noninteractive, with `aria-current="step"` on its semantic list item; completed steps retain their return links and unfinished steps retain their outlined, disabled markers. The narrow-phone short names and completed/current/not-started cues remain.

The footer puts the existing privacy/terms links at left and copyright at the far right from `sm` upward, stacking in that order on phones. IR-858 owns the follow-up for approved legal destinations; this change retains IR-769's interim dialogs.

### IR-744 amendment: the Folio Ribbon identity

IRIS's mark is now **Folio Ribbon**: a serif I standing in the gutter of an open folio, whose two leaves twist round it like a ribbon marker. The I is never drawn — it is the white space left between four maroon pieces. The shapes are traced from the approved concept artwork; the asset set, its build script and its README are in `docs/brand/folio-ribbon/final/`, and the app draws the same path data from `frontend/src/components/brand/brandPaths.ts`, which that build script writes. This replaces part of the visual identity the pinned redesign brief kept fixed (PRODUCT.md, Brand Commitments); the palette, type scale and webfonts are unchanged.

| Element | Now | Replaces |
|---|---|---|
| **Mark and wordmark** | `IrisMark` and `IrisWordmark` (`components/brand/IrisBrand.tsx`), filled with `currentColor`: Binding Maroon on white, white only on Binding Maroon. A mark that is the only thing naming IRIS takes `title="IRIS"`; beside the word it is hidden from assistive tech, and the word is kept as `sr-only` text | `assets/images/iris_logo.png` (deleted) and the typed "IRIS" in the sidebar and the masthead |
| **Favicon and app icons** | `public/favicon.svg`, `favicon.ico` (16/32/48), `apple-touch-icon.png` (white mark on maroon), and `icon-192.png` / `icon-512.png` through `site.webmanifest`; `theme-color` is Binding Maroon | A `favicon.svg` link with no file behind it |
| **Loader** | `IrisLoader`: the concept board's storyboard on a 2 s loop — one leaf, its partner, then the ribbons unspool from the spine, leaving the I standing in the white space between them. `Spinner` `md`/`lg` render it (now 28 and 40 px, from 24 and 32, so the four pieces stay legible); `sm` stays a ring because it sits inside a button beside a verb ("Deleting…"). A `label` makes it `role="status"`: the page loaders that announced nothing (DataTable, AuthBootstrap, Delete requests, Download requests, Sessions) now pass one; callers with their own status text (ProtectedRoute, EmailVerifyPage, the Publish dialog) do not | The spinning ring at every size |
| **Search** | `SearchGlyph`: a lens cut like the folio's ribbons, in the search fields of Discover, Users, My research, Saved, Calls & Conferences and Find in this paper (field and button). Empty-state magnifiers stay Font Awesome | The stroked lens with amber rules (`RepositorySearchIcon`) and `fa-search` / `fa-magnifying-glass` in fields |
| **Ask IRIS** | `AskIrisGlyph`: a speech bubble with the mark's serif I cut out of it (hand-drawn, one colour, so the I shows what is behind it). `AskIrisEmblem`, `AskIrisMark` and `SynthesisIcon` keep their names and props and draw it; `SynthesisIcon spinning` sets the I in type (top serif, stem, bottom serif; 1.8 s) | The orbit-and-star emblem, the bulb-shaped line mark, the circling arrows and (IR-744's first Ask IRIS icon) the brackets round three lines |
| **Motion** | CSS in `index.css` (`.iris-loading`, `.iris-answering`), transform and opacity only, `cubic-bezier(.16,1,.3,1)`. **A recorded exception to the Motion row:** these are loops (2 s and 1.8 s) that run only while something is loading, and under `prefers-reduced-motion` they keep a slow opacity fade instead of stopping, so a waiting reader still sees that work is under way. Nothing moves under reduced motion | — |

Gold is no longer on the logo: Folio Ribbon is maroon only.

### IR-933 amendment: Profile and Settings are two pages

The single Settings & Profile page is split. **Profile** is who you are to other signed-in people; **Settings** is your account. Approved from a clickable prototype (2026-11-06). Another person's profile page is IR-700.

| Element | Now | Replaces |
|---|---|---|
| **Account menu** | Profile (`/profile`), Settings (`/settings`), Help, Sign out. Paths come from `SCREEN_ACCESS` (`profile`, `settings`) through `pathFor`, never typed into a page | One "Settings & Profile" item |
| **Own-view note** | On your own Profile only: a `role="note"` strip, `rounded-card`, `stone-200` border, `stone-100` fill, `text-small stone-700`, saying this is how other signed-in people see you and that it is changed in Settings. It holds no control: editing is Settings' Profile section (IR-1304). It is a note, not a card around reading content. Someone else's profile (IR-700) carries no such strip | The "View my profile" link inside the About you panel |
| **Initials avatar** | `rounded-full`, `brand` fill, the initials in `font-display` white (IR-1097), `aria-hidden`. 112 px on Profile, 80 px in Settings' Profile section. A photo replaces it (`object-cover`, `ring-1 ring-stone-200`) with the person's name as its alt text; photos are fetched with auth (`useAuthedImage`) | Initials sized and styled separately in the photo field |
| **Profile sections** | About and Research interests under one `stone-200` hairline each, headings in `font-display` `text-title`, no cards. **A field left empty is left out**, with no placeholder; the account email is never printed. There is no ORCID iD and no middle-initial field (IR-700 design review, 2026-11-07) | A "Profile — shown on records you author" panel |
| **Another person's Profile** (IR-700) | `/people/:id`, the same typeset entry as your own, with a second column: **Collaborators** sit beside the sections in a `16rem` rail behind one vertical `stone-200` hairline once the page's own `profile` container is 48rem wide, and under them behind the same hairline laid flat below it (a container query, never a window breakpoint). The avatar is 80 px on a phone and 112 px from `sm`, with the name beside it. Papers are `ResearchCard`s (`compact`, level-3 titles) with only their own views in the footer, ten at a time with Show more; the rail's rows are a 40 px avatar, a name link with a stretched hit area and "N shared papers", twelve at a time. **No count in any heading, no total, no email.** Sections with nothing in them are left out and a person with no papers shows one line. After Show more, focus lands on the first new row; a failed list keeps its place with its own message and Try again. A hidden person is the standard not-found screen | Metrics, a followers count or a citations chart |
| **Edit profile** (Settings' Profile section, IR-1304) | Sections on hairlines (Photo and name, About you) inside the Settings panel, then a footer rule with Discard changes (secondary) and Save (the one filled action), both disabled until something changes. Save sends the name, the profile fields and any chosen photo, and stays on the section, saying "Profile saved." in a `role="status"` line with a link to the Profile. Discard changes puts back everything saved | A Save inside each of two panels |
| **Settings** | Account & security (with the read-only sign-in email), Data privacy & consent, Role & access. A secondary "Your profile" pill sits in the header | A Profile tab first |

### Handbook amendment: Guidelines, Setup and Workflow analytics (2026-11-23)

Setup and Workflow analytics are one handbook layout (`frontend/src/components/layout/Handbook.tsx`) instead of a stack of cards. Guidelines started on it too, and readers found every type stacked with a scrolling rail overwhelming, so it now shows **one record type at a time** (row below). Built in IR-1297 (Guidelines), IR-1298 (Setup) and IR-1299 (Workflow analytics).

| Element | Now | Replaces |
|---|---|---|
| **Handbook layout** | The page is a container named `handbook` (`handbook-wide` variant, 52rem of its own width). A 13rem **Contents rail** sits beside one column from there and stays in view (`sticky`); below it the rail is a wrapping row of outlined pills (44 px on touch). The item you are reading or editing takes **Here** (`HERE`: Desk Stone fill, Ink text); Workflow analytics marks it as you scroll (`useSectionInView`), Setup marks the chosen record type | A row of filled maroon type tabs (Setup), nothing (Analytics) |
| **Guidelines** | One record type at a time, chosen from a segmented control at the top (`SELECTED_SEGMENT`; a tablist, arrow keys move, and the choice is the address's `#type`, so Publish's links still land on it). The panel answers one question in reading order: **What you submit** (the Manuscript alone, in a Bar Stone block), **Have these ready** (the Required documents), then **Only if they apply** (the Optional ones, folded behind "Show N optional documents"). The group says Required or Optional once, so rows carry no badge and no number. Each row is the name in `text-heading`, its description, and a download only where a Template exists. Advisers' Templates close the Proposal panel | Every record type stacked at once, with a Jump to row, then a scrolling rail; badges and numbers on each row |
| **Setup requirement rows** | One per requirement, divided by `stone-200` hairlines, with its place in RDCO's order as a quiet number in the margin (`text-small` `stone-500`, `aria-hidden`), the name in `text-heading` with its Required/Optional badge, then the description justified. Edit, Move up/down (icon buttons named "Move up …") and Remove sit at the end of the name line, and the Template is a boxed attachment, or one quiet "No Template" line with Upload | Cards (`rounded-card` `border` `p-5`) per record type, and a `stone-50` box per Template |
| **Section headings** | Record types, Description, Requirements & Templates, the Notice's Publish and Version history, and each analytics table: `font-display` (`text-section` or `text-title`), Ink. Sections are divided by one hairline, never boxed | `text-heading` Inter headings inside cards |
| **Setup's two sections** | A segmented control: Desk Stone track, the chosen section a white raised segment (`SELECTED_SEGMENT`) | An underlined tab row with a maroon underline |
| **Notice** | The live version is a Bar Stone strip ("Live now", version, published); the publish form and version history follow on hairlines | A two-column grid of cards |
| **Workflow analytics** | The Office/From/To fields sit in one `stone-100` bar with the "Updating…" status at its end. Tables: `stone-50` header row on a `stone-300` rule, `stone-200` row rules, office names semibold, **a zero steps back to Faint Ink** and Open and Overdue counts above zero are semibold Ink. Time in stage draws a thin bar beside each duration, against the longest 90th percentile in the table (`aria-hidden`, from `sm`); the figure always says it. The method notes are a two-column list behind a hairline | Plain tables, and a `stone-50` box for the method and the "figures start" line |

### IR-1353 amendment: one page margin and width (2026-11-28)

Asked for by **Ashlee Sean** (2026-11-28): every role and every page has the same left and right margin and the same width, except Ask IRIS, so switching pages does not move the content sideways. Her answers to the three open questions: the PDF reader and the review workspace stay full-width like Ask IRIS, the record Overview keeps its 1600 px cap, and Workflow analytics takes the frame.

| Element | Now | Replaces |
|---|---|---|
| **The frame** | One gutter, `PAGE_GUTTER` (`p-4 sm:p-7`: 16 px on a phone, 28 px from 640 px), outside one centred cap, `PAGE_WIDTH.standard` (1440 px), both defined in `PageContainer.tsx` and drawn by `AppShell` | Padding on `AppShell`'s `main`, a per-route `width` handle, and two pages with their own copies |
| **Admin tables** (Users, Role requests, Download requests, Delete requests, Audit log, Account deletions) and **Workflow analytics** | In the frame; each table already scrolls sideways inside its own box (`overflow-x-auto`, `DataTable`) | `width: "full"` (IR-521): edge to edge, so at 1920 px their content started 28 px from the sidebar (x = 284) while My Library's started 104.5 px in (x = 360.5); measured on the local stack, 2026-11-28 |
| **Discover** | In the frame like any page | Full-bleed, with `px-4 sm:px-7` inside its own 1440 px cap, so its content was 1384 px wide and 28 px further in than other pages on a wide window |
| **Record Overview** | `PAGE_GUTTER` under the record bar, around its `wide-left` (1600 px) grid | `sm:pl-14 sm:pr-8 pt-8` inside the cap: a 56 px left gutter |
| **`RouteHandle.width`, `PageWidth` "full"** | Removed | IR-521's per-route choice |

Measured, not asserted: `e2e/smoke/one-page-frame.spec.ts` checks every signed-in screen at 375, 768, 1280, 1920 and 2560 px against the frame.

### IR-1072 amendment: the UI/UX audit's design decisions (D1, D4, D5, D6)

Decided on 2026-11-14 by **Lee Jasmin Adolfo** (project lead and frontend owner), from the audit in [`frontend_ui_audit_spec.md`](../frontend_ui_audit_spec.md) §7.1 and the prototype it points to. **Decided, not built:** the tickets named below build each one, and `DESIGN.md` carries the same text under "Decided changes". D2 and D3 are server decisions and live in [ADR-069](../adr/069-notifications-know-when-their-task-closed.md) and [ADR-032](../adr/032-adviser-first-review-and-office-reviewer-pools.md) §9.

| Decision | Now | Replaces | Built by |
|---|---|---|---|
| **D1 Field outline and control type** | The outline of every input, select, textarea and checkbox is `#8f8884` (3.49:1 on white, 3.34:1 on `stone-50`, WCAG 1.4.11); Rule Stone `#d6d3d1` stays on decorative chips and cards. A **14/20 `control`** type step for form fields and page buttons; the reader toolbar's 13 px reading controls are unchanged. Placeholders and helper text use Quiet Ink `#57534e` | Fields outlined `stone-300`, which is Rule Stone (about 1.5:1), with placeholders in `stone-500`, Faint Ink (`Input.tsx`, `Select.tsx`) | IR-1074 (built: `border-field`, `text-control`, `placeholder:text-stone-600`) |
| **D4 Discover layout** | The **1 / 2 / 3 column toggle stays** (Jive's preference): one cycling icon button, hidden below `xl`, at the toolbar's one control height. A **96 px outline thumbnail** replaces the abstract-preview panel in 1 column only; the 2 and 3 column cards are text only | The audit's "one list layout" recommendation | IR-1082 |
| **D5 Navigation** | **Office console and Analytics nest under My Reviews**, only for the roles that already have them (`SCREEN_ACCESS`). Their current URLs keep working | Both as top-level sidebar entries | IR-1085 |
| **D6 Highlight roles** | One look per kind of highlight, as in the table below, with the prototype's values. Yellow is reserved for matches and rose for a reviewer's marks. **Maroon Wash is retired from the interface** and is no longer the "on" tint | Maroon Wash as the one tint for about fifteen jobs, so a search match (1.10:1 on white) looked like a selection | IR-1097 (also IR-1082 for the match highlight) |

| Role | Look | Token (prototype) |
|---|---|---|
| Action | Maroon fill, white text, one per row | `--maroon` |
| Here | Desk Stone fill, Ink text, maroon icon, no side stripe | `--here` = `--desk` |
| Selected | White raised segment, or an Ink outline; never maroon | `--ink`, `--page` |
| Reference | Maroon text on white with a Rule Stone hairline; maroon fill on hover | `--maroon` |
| Match | Highlight Yellow `#f7e08f`, the current match `#f2c94c`; Ink text on it 14:1 | `--hl`, `--hl-now` |
| Pen | Rose fill `#fbeaea`, 2 px underline `#b4474b` (5.3:1 on white), a numbered pin; the open thread's passage `#f5d5d6` | `--pen-wash`, `--pen`, `--pen-now` |
| Highlight (the reader's own, IR-583) | Binding Maroon at 15% opacity, multiplied into the page; no edge, underline or pin, so it never reads as a reviewer's Pen. Its swatch names it in the selection menu and in Notes. Restyled from a stone wash with an Ink underline at Jive's request (IR-581, 2026-11-19) | `--reader-highlight`, `.reader-highlight`, `.highlight-swatch` |
| Status | White chip, tone in text and outline; none is filled (IR-1290; see §0 Status tones) | — |

Also added: `--maroon-press` `#5a0c0f` for a pressed filled button, and `--field` `#8f8884`. Gold and stray hexes are removed. The **Four Inks Rule** now reads: white, black, stone and maroon, plus one yellow highlighter for matches and one rose pen for a reviewer's marks. Where the prototype (`iris-uiux-audit/prototype/styles.css`) and the audit's prose differ, the prototype's values are the decision.

`palette.test.ts` guards Tailwind hue classes (IR-358). IR-1097 added the retired-tint and stray-hex guards in the same change as the tokens: D6 retires Maroon Wash, and the hue rule alone could not stop `brand-50` coming back. The new tokens (`hl`, `pen`) were already outside its hue list. **IR-1290** adds `cleared` and `review` the same way: they are not Tailwind hue names, so `text-cleared` passes while `text-green-700` and `text-amber-700` still fail, and gold, cream, `brand-50/100/200` and the loose hexes stay forbidden.

**IR-1290, status colours (reverses part of the Four Inks Rule).** Two status hues join white, black, stone and maroon, for status only: **cleared** green (`#1E6B3F` text, 6.5:1 on white; `#3F8A5A` outline and glyph, 4.2:1; `#EAF3EC` wash) and **review** amber (`#8A5300` text, 6.3:1; `#B07A1E` outline and glyph, 3.7:1; `#FBF0DA` wash). Amber is only an outline, a glyph and a word on white, never a flat fill behind text, so it is not the match yellow. **Attention becomes a maroon outline on white with its icon, never filled**, which leaves solid maroon to the one primary action: on a review card an overdue chip and "Claim review" no longer share a look. The clearance strip reads `kept` and `cleared` green, `reviewing` amber, `unclaimed` stone, `revision` and `not_cleared` maroon, with the server's words (IR-1083). Every status keeps an icon plus a word. Text is at least 4.5:1 and outlines and glyphs at least 3:1 (WCAG 2.1 AA), checked by hand because axe cannot check contrast under jsdom. Gold is not added.

## 1 · Tokens as defined

`frontend/tailwind.config.js`:

### Colour

| Token | Value | Contrast on white | Verdict |
|---|---|---|---|
| `brand.DEFAULT` | `#6B0F12` | 12.3:1 | ✅ AAA — primary |
| `brand.light` | `#8B1316` | 9.8:1 | ✅ hover |
| `brand.dark` | `#4A0A0C` | 15.1:1 | ✅ |
| `brand.50…900` | full ramp | — | ❌ `50`–`200` retired from source (IR-1097); the guard enforces it |
| `gold.DEFAULT` | `#C59334` | **≈2.8:1** | ❌ **removed (IR-1097)** |
| `gold.dark` | `#A87B2A` | ≈3.9:1 | ❌ removed (IR-1097) |
| `cream` | `#F5F0E8` | — | ✅ background |

~~Semantic colours come from Tailwind defaults — green/amber/red/blue for status.~~ **Superseded by IR-356 (§0): the interface uses white, black, grey and maroon only, and status is carried by four tones plus a label.**

### Type

`Inter` with a system fallback stack — **IR-356: now actually loaded (self-hosted), with `EB Garamond` as `font-display` for reading-surface titles and headings (§0).** Scale defined as `2xs` 11px · `xs` 12px · `sm` 13px · `base` 14px · `md` 15px · `lg` 16px.

**13px base is small** but internally consistent and appropriate for a dense institutional tool. Keep it. Do not go below 11px anywhere.

> **Corrected (IR-405).** The ladder above is stale. IR-452 raised it one step: `3xs` 11 · `2xs` 12 · `xs` 13 · `sm` 14 · `base` 15 · `md` 16 · `lg` 17 px. IR-405 added the type roles beside it (§0): `display` 28/34 · `section` 22/28 (IR-1089: the reading column's section heading, above the 17 px `lg` inside it, including every heading in the AI Overview) · `title` 20/28 · `heading` 16/24 · `body` 15/24 · `small` 13/20 · `label` 12/16.

> **14 px maps to `text-body` (IR-1038, decided 2026-11-12).** The scale has no 14 px role, and the shared primitives used 14 px for inputs, selects, table cells, dialog text and buttons. Every 14 px rounds **up** to `text-body` (15/24); no role is added. The other sizes map by name: 12 px to `text-label`, 13 px to `text-small`, 15 px to `text-body`, 16 px to `text-heading`. Cost, measured on the real components at 360 and 1280 px (no horizontal scroll, no clipped button label at either): inputs, selects and table rows are 3 px taller, a table row that wraps on a phone is up to 9 px taller, and a button label is 3 to 7 px wider. `Button` `md` and `lg` now share a text size and differ only in padding. **Resolved by IR-1074:** the 14/20 `control` step (D1) now replaces `text-body` in `Input`, `Select`, `fieldClasses` and `Button` (`md`, `lg`, `page`).

### Radius, shadow, spacing

**Three corner radii (IR-1043, decided 2026-11-12), named for what the shape is,** plus one single-purpose token for the tours' highlight (IR-1344). `tailwind.config.js` *replaces* Tailwind's `borderRadius` scale with six keys, so `rounded`, `rounded-lg` and the rest generate no CSS at all, and `src/test/radius.test.ts` fails the build naming any that come back.

| Token | Size | For |
|---|---|---|
| `rounded-control` | 12 px (`0.75rem`) | Inputs, selects, buttons that are not pills, chips, rows, table cells and small marks: anything a hand or eye lands on inside a card |
| `rounded-card` | 16 px (`1rem`) | Cards and panels: any bordered block with its own padding (a notice, a preview, a saved-feed strip, a match warning), and a floating popover. A menu or list row inside one is `control` |
| `rounded-dialog` | 20 px (`1.25rem`) | `Modal` and its sheet, a bottom sheet, `AccountLockedModal`, `RequestDocumentDialog` |
| `rounded-spotlight` | 6 px (`0.375rem`) | **Only** the guided tours' highlight around a step's target (`GuidedTour`, IR-1344, 2026-11-28). A white cut-out on the dark overlay read far rounder at 12 px than a row does. Not for controls, cards or anything else |
| `rounded-full` | pill | Pills, avatars and badges, and the three lines of `AssistantMessageSkeleton`. **Never a card or a button that is not a pill** |
| `rounded-none` | square | Where a shape must meet its neighbour: a text highlight laid over a PDF's own text boxes (`ReaderHighlights`, `CitationOverlay`, `readerAnnotations`), search-match marks, a deleted-text mark, the Stop square, one corner of a chat bubble |

A corner takes the same names: `rounded-t-card`, `md:rounded-dialog`, `before:rounded-bl-card`. The values sit closest to what the code used (controls near the old `rounded-lg`, cards near `rounded-xl`/`rounded-2xl`, dialogs near `rounded-xl`); the three are one step apart so a reviewer can say a card has the control's radius. **Cost:** a small chip that was 2 to 8 px is now 12 px (on a short line that reads as a pill), cards that were `rounded-2xl` (20 px) are 16 px, and a dialog that was 16 px is 20 px. There is **no concentric inner radius**: the section thumb inside its track is `rounded-control` like the track (the old one-step-smaller `rounded-md` is retired).

**Shadow is kept for what floats** (`frontend_redesign_spec` §4.12): two named shadows, `shadow-card` and `shadow-card-md`, plus Tailwind's `shadow-lg`/`shadow-xl` on a toast or a dialog. **No arbitrary `shadow-[..]`**, guarded by the same test. Ask IRIS's drawers and the paper workspace panel use `shadow-card-md` (they had a hand-made 12 px-offset side shadow); the section switch's recessed inset track is now a flat `stone-200` track with the maroon thumb (the inset shadow was the one non-floating shadow left).

Spacing is Tailwind default. **IR-405: plus the named steps `section-sm`/`section`/`section-lg` (16/24/32) and `card`/`card-compact` (20/16), and resting cards take no shadow (§0).**

### Dialog sizes

`Modal`'s `size` is a name, not a width class, and an unknown one fails type-checking (`ModalSize` in `components/ui/Modal.tsx`; widths are `maxWidth` tokens in `tailwind.config.js`):

| `size` | Width | For |
|---|---|---|
| `sm` | 24 rem | A question: confirm, delete, a photo crop |
| `md` (default) | 32 rem | A short form: report, request access, unlist, embargo |
| `lg` | 45 rem (720 px) | A task with room for two columns: cite, edit details, the opportunity form, Publish, all documents |
| `xl` | 1180 px | **Publish's two-pane step only.** A fourth width beyond the three the ticket suggested, because that step has two panes at 1180 px and cannot fit `lg` |

A `sheet` is full screen below `md`, so its width starts at `md` (`md:max-w-dialog-*`). Before IR-1043 a dialog took any class (`max-w-sm`, `max-w-md`, `max-w-2xl`, `max-w-3xl`, `max-w-[720px]`, `max-w-[1180px]`, `md:max-w-2xl`) and the default was `max-w-lg`; the old `max-w-md` (28 rem) dialogs are now `md` (32 rem), and `max-w-2xl`/`max-w-3xl` (42 and 48 rem) are now `lg` (45 rem).

### Loading placeholders

One shape, `SkeletonBlock` (`components/ui/Skeleton.tsx`): a `stone-100` (`tone="soft"`) or `stone-200` (`tone="strong"`) block that pulses and holds still under reduced motion, with `shape` `control` (default), `card` or `pill`. A screen shows it one of two ways. **Five screens are rebuilt on it** (below); the other hand-drawn pulse boxes (`PaperAiOverview`, `ReadingHeader`, `RelatedWorks`, `RelatedPublishedResearch`, `ReviewTimeline`, `ReviewRoutingTracker`, `RequestDocumentDialog`, and the pulse cards in `LibraryOverview`, `MyResearchList`, `SavedView` and `DownloadRequestsView`) move when next touched, and a new screen draws none:

- **`Skeleton`**: rows of text lines in a `role="status"` region, for a surface with no shape of its own.
- **`LoadingRegion`** (`components/ui/LoadingRegion.tsx`) wrapping `SkeletonBlock`s drawn in the screen's own layout, so nothing shifts when the content arrives. It announces its `label` once and says it is still working after 2 s; given an `onRetry` it offers Try again after 10 s (IR-1078; Discover passes one, Calls, Profile and Paper View do not). Used by Discover, My Library, Calls and Conferences, a Person profile and Paper View. Both `Skeleton` and `LoadingRegion` draw their shapes only once a load has taken 400 ms (`SHOW_PLACEHOLDER_AFTER_MS`), announcing the label from the start, so a fast or empty answer never flashes a shape it won't have (IR-1314).

`AssistantMessageSkeleton` keeps its own wrapper (an `aria-busy` row with the "Searching the research repository…" line, which is its announcement) and draws its three lines with `SkeletonBlock`.

---

## 2 · Drift — measured

The system is defined and then routed around.

| Token | Token usage | Arbitrary usage | Bypass |
|---|---|---|---|
| Brand colour | `bg-brand` etc. **61** | `[#6B0F12]` **134** | **69%** |
| Font size | `text-sm` **7** | `text-[13px]` **182** | **96%** |
| Card shadow | `shadow-card` ~0 | `border border-gray-200` | ~100% |

Even the primitives bypass their own system — `Button` hardcodes `bg-[#6B0F12]`, `Spinner` hardcodes `text-[#6B0F12]`, `Input` hardcodes `border-[#6B0F12]`.

**Why it matters beyond tidiness.** Per-institution branding is a stated post-MVP SaaS capability ([11](11-saas-admin.md)). With 134 hardcoded hex values, rebranding means a find-and-replace across the codebase rather than changing one config. The token indirection is the feature; bypassing it removes it.

### Recommendation

**Do not retrofit all 134.** That is a day of churn with no user-visible change, against a ~3 dev-day frontend budget.

**Do adopt tokens in any component you touch** (`FE-01`, `W-07`, the a11y fixes), and fix the five primitives — Button, Input, Spinner, Badge, Card — because every other component inherits from them. That is under an hour and captures most of the value.

**Add a lint rule** to prevent new arbitrary brand values, once ESLint runs (`FE-04`):

```
no-restricted-syntax on /\[#6B0F12\]/ → "use bg-brand / text-brand"
```

---

## 3 · Primitive layer

`frontend/src/components/ui/`

| Component | State | Change |
|---|---|---|
| `Button` | 5 variants × 5 sizes (`full` from IR-204, `icon` from IR-352), `loading`, forwardRef | ~~Add `aria-label` requirement when children are icon-only~~ **Done for `size="icon"` (IR-352): the type requires it** ([12](12-accessibility.md)) · use tokens |
| `Input` | label, error, hint, leading, trailing, `md`/`lg` sizes, derived `id`, `required` (`aria-required` only, not the native attribute, so an empty field is not `:invalid` before anyone types) and `optional` ("(optional)" inside the label, IR-585); the two cannot be set together | ~~Wire `aria-invalid` and `aria-describedby`~~ **Done (IR-158)** |
| `Select` | **New (IR-539).** A native `<select>` with `Input`'s contract: label, hint, error, derived `id`, `aria-invalid`, `aria-describedby`, `required`/`optional` as on `Input`, and the same `md`/`lg` steps plus `sm` (the 36 px toolbar step, matching the library toolbar's other controls; **below the 44 px target of `12-accessibility.md` §4**, an inherited gap the toolbar has still to close) and `inline` (label beside the control), both IR-585, with a drawn chevron. Native rather than a custom listbox, so the keyboard, the phone picker and `<optgroup>` behave as each platform expects. **A filter select keeps one width (IR-1313):** a native select with no width is as wide as its longest *current* option, so it moves when its list loads or changes. A filter is given a width from `sm` up that holds the longest label of its fixed list in full (the Full Text Rule: no ellipsis), and fills its row below `sm`. A filter of names people type (an Area, a reader's folder) is 18 rem (`sm:w-72`); a longer name is clipped closed, read in full in the open list, and the box carries `title` with the chosen name. `inline` lets the control take the rest of its row, so the caller sizes the row. `e2e/smoke/filter-widths.spec.ts` measures every filter | Adopt wherever a select is hand-rolled with `fieldClasses`. **Adopted (IR-585)** in the user list, audit log, document request, library toolbar, call form, metadata form and assign-reviewer dialog. Not yet: Paper View's Add reviewer, Route and Version pickers and `ReassignDialog`, which move when next touched. `AdviserCombobox` is a combobox and stays |
| `Card` + `CardHeader` | Border, not shadow | Adopt `shadow-card`; keep the border option |
| `Badge` | 6 variants, 11px, rounded-full | Keep |
| `Tooltip` | **New (IR-1086).** A label beside a control whose text is hidden, shown on hover and keyboard focus (not on a mouse press), dismissed by Escape, leave or blur (WCAG 1.4.13). Drawn in a portal, so a scrolling parent cannot clip it. Not an `aria-describedby`: the control keeps its own accessible name. Use it instead of a native `title`, which touch and keyboard users never see | — |
| `Modal` | `role="dialog"`, `aria-modal`, `aria-labelledby`, Escape, labelled close | **Add focus trap + focus restore** — the only substantive gap |
| `Spinner` | 3 sizes, brand colour | Keep; wrap in the new `LoadingState` |
| `Toast` | Exists | Verify `role="status"` / `aria-live` |

**The primitives are good.** Four small corrections cover most of the accessibility work in this document set, because everything else composes from them.

---

## 4 · Shared components

`frontend/src/components/shared/`

| Component | State | Change |
|---|---|---|
| `DataTable` | Wraps `@tanstack/react-table`, server pagination, empty and loading rows | **Add `scope="col"`, `aria-label` on the icon-only pager, `overflow-x-auto` container.** Sorting is a `TODO` at line 3 |
| `StatusBadge` | Maps 13 statuses → colour + label | **Remove the stale `ktto_review` key** (not in `PIPELINE_STATUS`). Keep otherwise |
| `EmptyState` | Icon + title + message | ~~**`text-gray-400` fails contrast** → `gray-500`; add `aria-hidden` to the icon~~ **Done (IR-405):** `stone-600` message, `aria-hidden` icon, heading title, `action` slot, `error` tone |
| `RoleBadge`, `ConfirmDialog` | Fine | No change for MVP |
| `UploadDropzone` | **IR-405**, replaces `FileUploadZone` | With `validate`, checks type and size before upload; shows progress; retries a failed upload; opens with Enter or Space |
| `ResearchCard` | **IR-405**, new | One card for a record in a list or grid ([14](14-component-inventory.md) §4) |
| `ComingSoonPage` | Placeholder | Used by `/storage`, which is removed (`SC-01`) |

### Two components to add

**`LoadingState`** — the string `p-8 text-center text-gray-400 text-[13px]` is duplicated across **10 files** while `Spinner` exists and is used in 5. One component with `role="status"` fixes duplication, contrast and screen-reader announcement together. **~30 minutes.**

**`ClearanceTrack`** — the interface to the thesis contribution. Full specification in §[08](08-workflow-resubmission.md). **The only genuinely new component the MVP needs.**

---

## 5 · Icons

Font Awesome 6 via CDN, `<i className="fas fa-…" />`, 95 usages. A dialog's close X is drawn inline instead (`CloseIcon`, IR-1365), so it shows when the font does not load.

**Two defects:**

1. **Loaded twice.** `index.html` links **6.5.1 at line 9 and 6.5.2 at line 17** — two full stylesheets, one wasted download. Delete one.
2. **~72 of 95 icons lack `aria-hidden="true"`**, so screen readers announce meaningless font glyphs.

**Recommendation.** Keep Font Awesome — replacing it is churn. Fix both defects (~1 hour), and add `aria-hidden` at the primitive level so composed components inherit it.

**Post-MVP:** a CDN dependency is a runtime dependency on a third party. For an on-premise institutional deployment behind a firewall it should be self-hosted. Not MVP; note it in the deployment runbook.

---

## 6 · Layout

`AppShell` composes Sidebar + Breadcrumbs + main; there has been no Header since IR-519. Its responsive states are in [13](13-responsive.md) §2.

**The sidebar (IR-413, 2026-10-12).** Redesigned with impeccable's *Quiet white* direction, inside these tokens:

- **Brand:** the Folio Ribbon mark, the outlined **IRIS** wordmark (16 px tall, `text-brand`; IR-744) and the collapse button, nothing else. The tagline *Intelligent Research and IP System*, what IRIS stands for (IR-1360; *Research-to-IP Platform* before), is on its own line under the wordmark at `text-3xs` (11 px) `stone-500`, with `-mr-3` so it stays on one line. It was 9 px and wrapped onto three lines beside the bell, below this file's 11 px floor.
- **Notifications** is a row in the main list, after My Library (2026-11-23), with the unread count as its badge; it opens the Notifications page. It replaced the bell in the brand row, which crowded the logo, the wordmark and the collapse button. Below `md` the bell stays in the phone bar and in Ask IRIS's toolbar, where the drawer is hidden. The account menu no longer repeats it (IR-1137 had added it there while the bell was the only entry).
- **Nav:** one unlabelled main list, plus RDCO's labelled *Administration* group (`text-3xs`, uppercase, `tracking-wider`, `stone-500`). Rows are `text-sm`, `rounded-control`, `px-3 py-2`, with a `w-5` icon.
  - **Active** is *here* (IR-1097): a `stone-200` fill, `stone-900` text, semibold, with the icon in brand. The 4 px maroon left bar is gone.
  - **Hover** is neutral, `bg-stone-100`, so it is never mistaken for the active row.
  - Every row carries `FOCUS_RING`.
- **The account menu** in the user block holds Profile, Settings, Help and Sign out (`AccountMenu.tsx`). Profile and Settings are separate pages (IR-933): Profile is what other signed-in people see, with an own-view note and no edit control; Settings is the account and holds Edit profile as its first section (IR-1304). It is a disclosure: a button that shows and hides a list of plain links and buttons, not an ARIA `menu`. It opens upward, or to the right of the rail, and uses `shadow-card-md`.
- **Collapse / Expand** is its own sidebar button (IR-1260), named "Collapse sidebar" or "Expand sidebar", with `aria-expanded` and `aria-controls="app-sidebar"`. Its icon is a window with the left pane filled and a chevron for the way the sidebar will move (drawn in `Sidebar.tsx`; Font Awesome's free set has no sidebar icon). It is a ghost control, `stone-600`, `h-9 w-9` (`touch:` 44 px), with a `bg-stone-100` hover. On the full sidebar it sits after the wordmark. On the rail there is no separate button: the IRIS mark is the expand button, drawn as the logo at rest and swapped for the sidebar icon (with a `bg-stone-100` square) on hover and keyboard focus, so it shows what it does before it is pressed. The swap is an opacity crossfade, instant under reduced motion. Its tooltip names the action and the key, **`[`**, which does the same from 768 px up, except while typing in a field, inside a dialog, or with a modifier held. From 1024 px it saves the reader's choice. From 768 to 1023 px the sidebar is the icon rail and the button opens the full sidebar over the page without saving anything (IR-1086); Escape, the button, `[` or the backdrop closes it and focus returns to the button. The phone keeps Open menu and Close menu and has no sidebar button.
- **The IRIS mark** (IR-1260). On the full sidebar and in the phone drawer it is the logo, a link to where signing in lands (`landingPathFor`, IR-534), named "IRIS home". On the rail it is the "Expand sidebar" button above (it was a toggle with no hint before; the hover swap is the hint). Not "IRIS, go to Discover": a name holding a page action's words would be a second match for "Go to Discover" on the error and not-found screens.
- **Widths:** `w-64` (256 px, IR-1276) and `w-rail` (76 px, a spacing token) instead of `230px` / `60px`. The content's margin is `md:ml-rail`, and `lg:ml-64` from 1024 px unless the reader chose the rail.
- **Rail controls** each have a `Tooltip` on hover and keyboard focus (IR-1086). A tooltip can carry a `shortcut`, drawn after the label as a key cap, and a press on its control closes it until the pointer leaves (IR-1260), so a control that moves or renames itself is not left with a stale tip.
- **One new token:** `transition-shell` (`transitionProperty.shell`: transform, width, margin) in `tailwind.config.js`. The drawer slides, the rail narrows and the content margin follows. Two separate `transition-*` classes on one element silently override each other, because `cn` does not merge Tailwind classes.
- **The app background is the `canvas` role** (white since IR-1132, IR-558), previously `stone-100` and before that `gray-100`; the sidebar and mobile bar are `surface`. The drawer backdrop is `stone-900/40`, previously `black/40`, following the palette rule at the top of this file.

**One page frame (IR-1353).** Every page in the shell, for every role, is the same frame: `PAGE_GUTTER` (`p-4 sm:p-7`, 16 px then 28 px) outside `PAGE_WIDTH.standard` (centred, `max-w-page`, 1440 px), both in `PageContainer.tsx`. Discover is no longer full-bleed and no route names a width. Only Ask IRIS and a record (`/records/:id`) lay out their own page: the record's PDF reader and review workspace fill the window, and its Overview takes `PAGE_GUTTER` under the record bar with the 1600 px `wide-left` cap. Before this, Discover was special-cased full-bleed and drew its own padding inside the cap.

---

## 7 · Status colour semantics

> **IR-356:** the colour families below are superseded by the four tones in §0. The rule that matters survives unchanged: never colour alone. "Revision requested" (`awaiting_resubmission`, legacy `declined`) is a **soft maroon chip with a return arrow**; "Rejected" is a **solid maroon chip with a ban sign**. Tone, icon and label all differ.

`StatusBadge` maps pipeline statuses to Tailwind colour families. The mapping is reasonable; the **contrast is not verified**. All are `-100` background with `-700` text, which typically passes AA, but `amber-100/amber-700` and `yellow-100/yellow-700` should be checked ([12](12-accessibility.md)).

**A semantic problem worth fixing:** `declined` (amber) and `rejected` (red) are visually adjacent but semantically opposite — one is recoverable, one is terminal. Given that resubmission is the thesis contribution, the difference must be unmissable.

**Recommendation:** keep the colours, but never rely on colour alone. `declined` reads **"Revision requested"** with a return-arrow icon; `rejected` reads **"Rejected"** with a stop icon. Colour plus label plus shape — WCAG 1.4.1 requires colour not be the sole carrier of meaning, and here the distinction is load-bearing for the research.

---

## 8 · Proposed additions for the Clearance Track

> **IR-356:** the *Visual* column is superseded by §0's palette — map cleared/preserved to **settled**, pending/not_started to **quiet**, in_review to **active**, declined/rejected to **attention**. Icons and labels stand as proposed.

New semantic tokens, colour-independent, defined once and reused across every clearance surface:

| State | Meaning | Visual | Icon | Label |
|---|---|---|---|---|
| `cleared` | Office approved | `green-100 / green-800` | check | "Cleared" |
| `pending` | Awaiting this office | `gray-100 / gray-700` | clock | "Awaiting review" |
| `in_review` | Office has opened it | `blue-100 / blue-800` | eye | "In review" |
| `declined` | This office sent it back | `amber-100 / amber-800` | return arrow | "Revision requested" |
| `rejected` | Terminal | `red-100 / red-800` | stop | "Rejected" |
| `preserved` | Cleared and **carried through** a resubmission | `green-100 / green-800` + border | check + shield | "Cleared — preserved" |
| `not_started` | Not yet engaged | `gray-50 / gray-500` dashed | dot | "Not yet required" |

**`preserved` is the contribution made visible.** It must be visually distinct from plain `cleared` — same colour family, added border and shield glyph — and accompanied by explicit text, because that distinction is precisely what the evaluation asks participants to perceive (`M17` in [`docs/mvp-validation/05-gqm.md`](../mvp-validation/05-gqm.md)).

---

## 9 · Effort

| Change | Effort | Priority |
|---|---|---|
| Delete the duplicate Font Awesome link | 5 min | Now |
| `aria-hidden` on decorative icons (primitive level) | 30 min | Now |
| `text-gray-400` → `gray-500` for text | 30 min | Now |
| `LoadingState` component, replacing 10 duplicates | 30 min | Now |
| Fix the five primitives to use tokens | 45 min | Now |
| `Modal` focus trap + restore | 45 min | Now |
| `Input` `aria-invalid` / `aria-describedby` | 20 min | Now |
| `DataTable` scope, pager labels, scroll container | 30 min | Now |
| Remove stale `ktto_review` key | 5 min | Now |
| **Subtotal** | **~4 hours** | |
| **`ClearanceTrack` component** | **~1 day** | **`W-07`** |
| Lint rule against arbitrary brand values | 15 min | With `FE-04` |
| Retrofit all 134 hardcoded values | ~1 day | **Post-MVP** |

**~1.5 dev-days for everything except the retrofit** — which is within the frontend budget and delivers the contribution's interface plus the accessibility corrections.
