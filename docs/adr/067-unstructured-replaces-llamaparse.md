# ADR-067: Unstructured replaces LlamaParse as the only Extractor

## Status

**Accepted on merge** — 2026-11-13 (IR-981). The decisions are Jive Tyler Revalde's, from the IR-980 design session on 2026-11-13. Merging this PR records acceptance by the reviewer who approves it; the PR names them. No adviser confirmation and no CIT-U data protection officer's review is recorded (IR-123).

**Amended 2026-11-14 (IR-984):** the Extractor is Unstructured's Platform API with `strategy=hi_res`, not Transform, and the spike gate's reading-order rule is judged on real two-column pages. The spike gate passed on that basis; see the amendment at the end.

**Built (IR-988, 2026-11-16):** both gates passed (the quality gate by the owner's decision, amendment of 2026-11-15) and Unstructured is the only Extractor; LlamaParse's code, settings and admission prices are deleted, and so is LlamaExtract, which read LlamaParse's parse jobs (ADR-056 decision 15 was already withdrawn). **The corpus has not been re-read yet:** `reextract_manuscripts` plans and caps that run, and stored LlamaParse Extractions are read from their stored structure until it does.

**Supersedes [ADR-056](056-manuscript-extraction-moves-to-llamaparse.md) decisions 1, 2, 3, 8 and 9** (the vendor, its pinning, what is requested, its labels and its Figure crops) once the cutover runs. **Amends ADR-056 decision 4** (what the stored raw result is). **Replaces ADR-056 decision 14** (LlamaParse's acceptance check against Docling) with this ADR's two gates (decision 2). Decision 15 was already withdrawn. ADR-056 decisions 5–7, 10, 12 and 16 carry over unchanged, decisions 11 and 13 carry over adapted to Unstructured (decision 9), and so do its IR-851, IR-859 and IR-879/IR-883 amendments where they still apply (decision 12). ADR-056 stays `Accepted` until IR-988, then becomes `Superseded by ADR-067`.

**Amends [ADR-013](013-chunk-level-rag-pipeline.md)'s 2026-09-21 amendment**: the 700-token ceiling becomes a tested target size plus a safety ceiling (decision 14).

It does not change [ADR-015](015-voyage-embedding-and-reranking.md) (Voyage embeds and reranks), [ADR-041](041-shared-provider-admission.md) (admission), [ADR-052](052-each-paper-states-its-embargo-and-a-person-ends-it.md) (embargo) or [ADR-054](054-each-person-answers-whether-ai-may-use-their-papers.md) (consent).

## Context

[ADR-056](056-manuscript-extraction-moves-to-llamaparse.md) chose LlamaParse over Unstructured in [the vendor comparison](proposals/056-extraction-vendor-comparison.md). Unstructured lost on six points: word and line boxes, printed page numbers, the table grid, the page limit, dated version pins, and published retention terms for the shared service.

Running LlamaParse since then showed that two of those points matter less than the comparison assumed:

- **IRIS can recover most of what Unstructured lacks from the PDF itself.** A born-digital thesis carries word boxes, PDF page labels, bookmarks, fonts and often a table-of-contents page. `pypdf` and `pdfplumber` are already in `requirements/base.txt` (IR-665, IR-871), and IRIS already reads Review text with `pdfplumber` on campus (ADR-058 §1 as amended).
- **LlamaParse's heading levels needed a repair anyway.** IR-851 found 27 of 113 numbered headings at the wrong level, which is why IR-859 made section numbering set the depth. IRIS already decides heading depth itself, so a vendor's level is one signal, not the answer.

And Unstructured stays ahead where the comparison said it was: price with everything on (about $1.50 against $2.25 per 100 pages), per-element OCR agreement, ISO 27001 and Asia-Pacific regions.

**What Unstructured's Transform API does not give**, from its documentation (`docs.unstructured.io`, read for the comparison):

- no dated version pin on `/api/v2`, only a `profile`; deprecated models are replaced silently
- boxes per element, not per word or line
- no printed page number field
- heading depth only through `category_depth`/`parent_id`, whose reliability is unmeasured

The chunker also has more strategies than it needs: `structural-markdown-v1` (the default), `labeled-structure-v1` (chosen for LlamaParse papers by IR-840) and `fixed-window` (IR-110's baseline). No measurement has ever compared them, and the 700-token ceiling is still the untested number ADR-013's 2026-09-21 amendment left open.

## Decision

### The vendor

1. **Unstructured (Transform API) becomes IRIS's only Extractor.** LlamaParse is removed at the cutover (IR-988), code and secrets both. There is never a second selectable Extractor: until the cutover, a plain branch on the stored `extractor` name reads existing LlamaParse Extractions, and IR-988 deletes the branch. IR-982's vendor registry is not built.
2. **Two gates decide whether the cutover happens. No sign-off is needed; the measured rule decides.**
   - **Spike gate (IR-984):** no-go if coordinates are missing for more than 10% of text elements on the proxy papers, or if reading order fails the `two_columns` layout fixture (`apps/ai/extraction/tests/fixtures/layouts.py`).
   - **Quality gate (IR-989)**, against the stored LlamaParse reads of the six proxy papers (ADR-056's IR-851 amendment):
     - recall@10 with reranking not lower by more than 0.02
     - wrongly nested numbered headings at most LlamaParse's count plus 5
     - no paper loses all its LaTeX formulas

   **If either gate fails, LlamaParse stays**, this ADR is amended to record the numbers, and the spec (IR-980) returns to its owner.
3. **Pinning is what the API returns.** Each Extraction records every model, profile and version identifier Unstructured's response carries, plus the request options. **Transform `/api/v2` offers no dated pin**, so a re-read months later may come from a different model with no warning. Stored raw results (decision 4) are what keep earlier reads reproducible; a re-read is a new Extraction, never a correction of an old one.

### What is stored

4. **Amends ADR-056 decision 4.** The stored raw result is Unstructured's output **plus IRIS's own reading of the PDF**, taken once at extraction time and stored beside it. That reading is the **PDF evidence**: word boxes, bookmarks, page labels, fonts and table-of-contents entries. Shaping stays one pure function over stored data, so a better rule re-runs without a paid re-read and without opening the PDF again.

### What IRIS recovers locally

5. **Exact citation highlights.** A quoted Passage is found among the `pdfplumber` word boxes inside its Unstructured element's box. On a failed match, or a scanned PDF with no text layer, the highlight falls back to the element box. The fallback rate is reported by IR-989.
6. **Printed page numbers**, first source that answers wins: PDF page labels (`pypdf`), then the text of Unstructured `PageNumber` and `Footer` elements, then filling gaps from the sequence around them.
7. **Section depth cascade**, first signal that answers wins, with the deciding signal recorded on each heading:
   1. PDF bookmarks
   2. the table-of-contents page
   3. section numbering (the IR-859 rule, carried from ADR-056)
   4. font size and bold (`pdfplumber`, Unstructured's `emphasized_text_contents`)
   5. known thesis headings: "Chapter N", "Introduction", "Acknowledgments", "References" and "Appendix" are top level; any other unnumbered heading nests under the open section

   `category_depth` and `parent_id` join the cascade only if the spike finds them reliable. The paper's title stays at level 1 above its sections (the IR-859 implementer's rule).

### Element mapping

8. **Every Unstructured element type and PDF-relevant metadata field has one stated use:**

   | Unstructured | IRIS use |
   | --- | --- |
   | `Title` | heading, depth from the cascade (decision 7); demoted to text when `detection_class_prob` is low |
   | `NarrativeText`, `UncategorizedText` | text, keeping its source label |
   | `ListItem` | list item; consecutive items form one list, never split mid-item |
   | `Table` + `text_as_html` | table; rows read from the HTML; halves split across pages merged if the spike shows splitting; split by rows with the header repeated |
   | `Image` + `image_base64` | Figure, stored by IRIS (IR-987; decision 10) |
   | `FigureCaption` | text, bound to its Image (ADR-025's caption binding, carried by ADR-056) |
   | `Formula` | formula, display only and left out of embedded text; plain text if it is not LaTeX |
   | `CodeSnippet` | code, kept whole |
   | `Header`, `Footer` | page furniture, not chunked; `Footer` feeds the printed page number |
   | `PageNumber` | printed page number, not chunked |
   | `PageBreak` | confirms the page boundary `page_number` gives |
   | `Address`, `EmailAddress` | **dropped from chunks and embedded text** as personal data; kept in the stored raw result |
   | `CompositeElement` | refused: IRIS does not use Unstructured's chunking |

   | Metadata | IRIS use |
   | --- | --- |
   | `coordinates`, `coordinates.system` | element boxes, converted to page points |
   | `page_number` | the PDF page |
   | `emphasized_text_contents`, `emphasized_text_tags` | a section-depth signal (decision 7) |
   | `detection_class_prob` | demotes a low-confidence `Title` |
   | `languages` | stored per chunk; used only after a measurement shows it helps |
   | element ID | recorded on the chunk as provenance |
   | `links`, `filename`, `last_modified` | provenance |

   An element type or field not in these tables is stored in the raw result and ignored by shaping until an ADR amendment gives it a use.

### Carried over from ADR-056

9. **Carried over from ADR-056.**
   - **Unchanged:** the disclosure gate decides every call (decision 5); every attempt is admitted and charged under ADR-041 (decision 6), at Unstructured's price (IR-983); vendor copies are removed, with the uploaded file deleted on success and failure (decision 7); Figures are described for retrieval only and never shown (decision 10); ADR-025's carried-forward rules (decision 12); low-confidence pages are flagged, not dropped (decision 16).
   - **Adapted:** formulas stay display only and out of the embedded text (decision 11), but are found as Unstructured `Formula` elements rather than by LaTeX delimiters in LlamaParse's text. IRIS still builds chunks and Voyage embeds them, and Unstructured's chunking and embedders are not used (decision 13), but chunks start at the headings the cascade places (decision 7) and their length follows decision 14, not one chunk limit.
10. **Figures.** A Figure is the image Unstructured returns as `image_base64`, stored by IRIS with the Manuscript and served only through Django's permission layer, as ADR-056 decision 9 required of LlamaParse's crops.

### Chunking

11. **One production strategy.** `structural-markdown-v1` and `labeled-structure-v1` are compared on Unstructured output, using **trial chunk sets** in `eval_retrieval` and a one-paper (Paper Chat) test set (IR-1050, IR-1051, IR-1052, IR-1054). The winner stays and the loser is deleted. The result is recorded here as an amendment when it exists.
12. **`fixed-window` survives only as the evaluation baseline.** It is never the production strategy.
13. **Every chunking change ships off or behind measurement** (ADR-033 §5). Run files record the extractor, strategy, options and tokenizer.
14. **Amends ADR-013's 2026-09-21 amendment: one ceiling becomes two numbers.**
    - The **target size** is the chunk length the packer aims for. It starts at 700 tokens and is chosen by a sweep over 300, 400, 550, 700 and 1,000 on the winning strategy (IR-1054).
    - The **safety ceiling** is 2,000 tokens: no chunk may exceed it, and the chunker's property tests check that whatever the target. Changing the number needs an amendment here.

    The unit stays real `voyage-context-4` tokens (IR-287).

### Known losses

15. **Accepted and recorded:**
    - A scanned PDF has no text layer, so its highlights stay at element-level boxes.
    - A page with no number anywhere (no page label, no `PageNumber`, no footer, no sequence to fill from) has no printed page number.
    - No dated version pin (decision 3).

## Alternatives Considered

**Keep LlamaParse.** No migration, word boxes and dated pins from the vendor. Rejected if the gates pass: it costs more with everything on, and its heading levels needed IRIS's own repair regardless. It remains the outcome if either gate fails.

**Unstructured beside LlamaParse, selectable per deployment.** The first version of IR-980. Rejected: two Extractors to maintain, test and price, and a registry seam that nothing in production would vary across.

**Use Unstructured's hierarchy (`category_depth`, `parent_id`) for heading depth.** Least code. Rejected as the primary signal: its reliability on theses is unmeasured, and IR-851 showed that trusting a vendor's levels gets about a quarter of numbered headings wrong. It joins the cascade if the spike earns it a place.

**Let Unstructured chunk (`CompositeElement`) or embed.** Rejected for the reasons ADR-056 decision 13 gave LlamaParse's indexing: no `voyage-context-4`, chunk sets outside IRIS's hashing and swaps, and admission and visibility split away from Django.

**Keep every chunking strategy registered.** Rejected: three strategies, none measured against the others, means the one serving readers was chosen by default, not by evidence.

**Keep one 700-token ceiling.** Rejected: one number was doing two jobs. As a target it was never tested, and as a hard limit it split tables and lists that a larger safety ceiling would keep whole.

## Decision Rationale

Once IRIS decides heading depth and page numbers itself, a vendor's job shrinks to reading order, element types, boxes, tables, formulas and images. Unstructured does that for less, and what it does not return, IRIS can read from the PDF with libraries it already ships. The gates make the switch a measured outcome rather than a preference: if Unstructured reads worse, LlamaParse stays.

Keeping the PDF evidence beside the vendor's output preserves ADR-056's best property: shaping is pure, so every improvement re-runs for free.

## Consequences

- **Positive.**
  - Lower extraction cost with everything on.
  - One Extractor and one chunking strategy, each chosen by measurement.
  - Heading depth and page numbers come from the paper's own signals, with the deciding signal recorded, so a wrong depth can be traced.
  - Personal addresses and emails stop reaching chunks and vectors.
- **Negative.**
  - No dated pin: a re-read can change silently.
  - The PDF evidence step is new code IRIS owns (IR-1053), and the cascade is more rules than LlamaParse's single level.
  - Scanned PDFs lose line-level highlights.
  - Every paper re-extracts, re-chunks and re-embeds once at the cutover (IR-988).
- **Neutral.** The disclosure gate, admission and vendor-copy deletion protect a different vendor's call the same way.

## MVP Impact

None on the submission workflow. Ask IRIS, Paper Chat and Publish suggestions read whatever the active Extraction is; the cutover changes their input, not their behaviour.

## SaaS Impact

Extraction stays per tenant and per page. Unstructured's Asia-Pacific regions and dedicated instances give a tenant more choice of where pages are read.

## Security Impact

- **Manuscripts leave the deployment for Unstructured instead of LlamaParse**, behind the same consent and embargo gate and ADR-041 admission.
- Unstructured's VLM partitioner sends pages to a model provider (Anthropic by default, through Unstructured's own key, per [the vendor comparison](proposals/056-extraction-vendor-comparison.md) §5). Which provider, and whose key, is an open condition (below).
- `Address` and `EmailAddress` elements are kept out of chunks and embedded text, so they never reach Voyage, a prompt or a citation. They stay in the stored raw result, which is never served to readers.
- Figure images are served only through the permission layer.

## Deployment Impact

Adds outbound HTTPS to Unstructured and new required secrets, which fail closed when absent. At the cutover, removes LlamaParse's secrets and outbound access. The PDF evidence step runs in the extraction worker and needs no new service.

## Research Impact

Extraction and chunking become measured choices: two gate reports, a strategy comparison and a size sweep, each committed under `docs/evaluation/runs/` with the extractor, strategy, options and tokenizer recorded. With no dated pin, the stored raw result is the reproducibility record. Proxy-corpus numbers are never findings about CIT-U research (ADR-023).

## Open conditions

These are terms and price checks, like ADR-056's, not quality gates: the gates decide whether Unstructured reads well enough, and these decide whether IRIS may send it real Manuscripts. They block production enablement, not construction:

1. **Retention in writing.** How long Transform keeps uploaded files and results, and whether the shared service trains on them.
2. **Model provider.** Which provider reads pages and whether IRIS passes its own `provider_api_key`.
3. **Account features.** Whether a self-serve Transform account returns `image_base64`, `text_as_html` and coordinates (the comparison's section 0).
4. **Price.** Unstructured's per-page price, for IR-983.

## Amendment — 2026-11-14 (IR-984): the Platform API's `hi_res` strategy, and the spike gate on real pages

Decided by Jive Tyler Revalde on 2026-11-14, from the IR-984 spike report
(`docs/evaluation/runs/2026-11-13-unstructured-spike/report.md`). Proxy-tier
numbers (ADR-023): never a finding about CIT-U research.

**1. The Extractor is Unstructured's Platform API with `strategy=hi_res`, not
Transform.** This amends decision 1.

- **Request:** the partition endpoint (`api.unstructuredapp.io/general/v0/general`)
  with `strategy=hi_res`, `coordinates=true`, `pdf_infer_table_structure=true`,
  `include_page_breaks=true` and `extract_image_block_types=["Image","Table"]`.
- **Credentials:** the Platform API has its own account and key, separate from
  Transform's. Transform keys are refused there.
- **Why not Transform:** on 40 real two-column pages, Transform made 14
  column-order errors. `hi_res` made one, a figure caption placed before body
  text, as did LlamaParse.

**2. `hi_res`, not `auto`.** The two returned identical output on all four
papers and cost the same, so `auto` sent every page to `hi_res`. Pinning
`hi_res` keeps that guaranteed.

- **What `auto` risks:** it may send a page to `vlm`, which returns no
  coordinates, or to `fast`, which made 4 column-order errors and returns no
  `Formula` elements or table HTML.
- **What pinning `hi_res` costs:** no page is ever read by a VLM, even a page a
  VLM would read better. Scanned pages are the likely case, and decision 15
  already accepts element-level boxes for them.

**3. The spike gate's reading-order rule is judged on real two-column pages.**
This amends decision 2.

- **Why:** the `two_columns` fixture also fails LlamaParse and Docling, because
  its three-line columns read as rows. So it cannot separate vendors.
- **The measure:** column back-jumps on two-column proxy pages, where a
  right-column block is followed by a left-column block on the same page. It is
  scored against `pdfplumber`'s character positions; the scorer is in the
  report's `real_order/`.
- **What would have failed it:** more back-jumps than LlamaParse on the same
  pages.

| Extractor | Back-jumps (40 pages) | Text elements without coordinates |
|---|---|---|
| LlamaParse (running) | 1 (a caption) | — |
| Docling (previous) | 0 | — |
| Platform `hi_res` | 1 (a caption) | 0 of 772 |
| Platform `auto` | 1, identical to `hi_res` | 0 of 772 |
| Platform `fast` | 4 | 0 |
| Platform `vlm` | 0 (10 pages) | all |
| Transform `balanced` | 14 | 0 of 939 |

**4. What `hi_res` returns, against decision 8's mapping:**

- **`Formula` is a real element type, but its text is OCR, not LaTeX**
  (e.g. `N-1 |A) = >> 2(n)|n). n=0`). Decision 11 still holds: formulas stay
  display-only and out of the embedded text. But displayed formulas will be
  poorer than LlamaParse's, and the quality gate's formula rule (IR-989) is at
  risk. If it fails, that gate decides, as decision 2 says.
- **`parent_id` is returned** and joins decision 7's cascade as one signal,
  ranked below the PDF's own signals until IR-989 measures it.
- **Not returned:** `category_depth`, `emphasized_text_*` and
  `detection_class_prob`. So:
  - font and emphasis come from `pdfplumber` alone (decision 7, signal 4);
  - a low-confidence `Title` cannot be demoted by the vendor's probability.
- **`image_base64` is returned for `Image` and `Table` elements** (4 of 4
  images on paper 38), so decision 10 can be built.
- **`languages` and `links` are returned**, used as decision 8 already says.
- **No model or version identifier is returned.** Decision 3 is unchanged:
  record the request options, and rely on the stored raw result.

**5. Client behaviour (IR-985).**

- **No unbounded synchronous call.** One synchronous `hi_res` call ran past
  900 s without answering; the same paper took 43 s on retry. So the client
  uses a bounded timeout with a retry, or an on-demand job, and records which.
- **Re-record the fixtures.** The fixture recordings committed by IR-984 are
  Transform's. The client and shaping (IR-986) need a Platform `hi_res`
  recording of the four fixtures.

**6. Open conditions, restated for the Platform API:**

1. **Retention:** unchanged, now asked of the Platform service.
2. **Model provider:** does not arise for `hi_res`, which sends no page to a
   model (no `enrichment_origins` in its output). It returns if `vlm` or
   `auto` is ever adopted.
3. **Account features:** answered. A self-serve Platform account returns
   coordinates, `text_as_html` and `image_base64`.
4. **Price:** Unstructured publishes $0.015 per page for every strategy, after
   10,000 free pages (`unstructured.io/pricing`, read 2026-11-14). It is still
   to be confirmed that the separate Platform account bills at that rate
   (IR-983).

## Amendment — 2026-11-14 (IR-984): exact LaTeX for formulas, and formulas indexed

Decided by Jive Tyler Revalde on 2026-11-14, from the IR-984 spike report's
formula addendum (`docs/evaluation/runs/2026-11-13-unstructured-spike/report.md`,
`formulas/`). Proxy-tier numbers (ADR-023).

**1. Every formula is stored as exact LaTeX, transcribed from a crop.** This
amends decision 11, and item 4 of the earlier 2026-11-14 amendment.

- **Locating:** `hi_res` locates each `Formula`. It found 36 of the 36 display
  equations in the four proxy papers' arXiv sources.
- **Transcribing:** IRIS crops the box from the PDF at 300 dpi and sends the
  crop to a vision model for LaTeX.
- **Why not the text `hi_res` returns:** it is OCR, not LaTeX, and is never
  used as the formula.
- **Why not Unstructured:** its Generative OCR skips text-layer formulas (all
  36 were), and its `vlm` reader was less exact (5 of 14) and returns no boxes.

**2. The model is Claude Sonnet 5.5 for now**, reached as an Inference task
under ADR-036 (a new `transcribe_formula` task beside the reserved
`describe_figure`).

| Model | Result (36 equations) | Cost per formula |
|---|---|---|
| Sonnet 5.5 | typesets like the source on 34; no mathematical error; 2 cosmetic differences | $0.0017 |
| Haiku 5.5 | 1 structural error | $0.0001 |

Changing the model is a measurement against the same scorer (`formulas/latex_truth.py`), not an amendment.

**3. Formulas are indexed.** This reverses decision 11's "left out of embedded
text".

- **The same call returns a one-line plain-language description** with the
  LaTeX.
- **Both enter the chunk's embedded text** at the formula's place, and both
  feed the keyword index.
- **Each formula is also kept as its own record:** LaTeX, description, page,
  box, equation number, model and request. Answers can then quote it exactly
  and cite it to its box.

**4. Ships off until measured** (ADR-033 §5). Formula questions join the proxy
question set, and `eval_retrieval` compares formulas in and out of the embedded
text before the default changes.

**5. Gates.**

- Every transcription call is a paid provider attempt. It goes through the
  consent and embargo gate and ADR-041 admission like any other.
- An unavailable or refused call leaves the formula as an image crop with no
  LaTeX. The OCR text is never substituted.
- **New open condition:** the transcription provider's retention and
  no-training terms, recorded before real Manuscripts are sent.

### Implementation note (IR-1102)

Built 2026-11-14. Decided by Jive Tyler Revalde on 2026-11-14, after the first
build:

- **Readers are shown the LaTeX, not a crop.** A transcribed formula is shown
  as `$$…$$` in its chunk's content, flag on or off, and the answer model reads
  it there, so it can quote the formula exactly. Its description is not shown.
- **The flag decides only what is searchable.** `AI_FORMULA_TEXT_INDEXED`
  becomes the chunking option `index_formulas`. On, a transcribed formula's
  LaTeX and description enter the embedded text and the keyword index; off,
  neither does. The keyword index reads a new column, `keyword_text`, which
  is null (meaning `content`) except where a transcribed formula is, so no
  other chunk's keyword index changes.
- **Retention is accepted; training is not.** The task carries
  `DataPolicy.NO_TRAINING`: every OpenRouter request sends
  `provider.data_collection = "deny"`, so only endpoints that do not train on
  or sell prompts are reached. This answers the open condition below.

Also built:

- **Cropping runs in the PDF evidence sandbox** (`pdf_evidence/crops.py`), on
  Linux only, under the same limits; off Linux nothing is cropped.
- **A Formula hi_res already returns as delimited LaTeX is cropped and
  transcribed too**; until the model answers, its own LaTeX is shown.
- **At most 500 formulas per Manuscript are cropped**; past that they are logged.
- **The equation number is read from the model's `\tag{}`**, not the PDF.
- **The run-file switch is `formula_text`.** It is read at indexing, so
  `eval_retrieval` records it and refuses to move it: set it, re-chunk, then run.
- **Measured** (`docs/evaluation/runs/2026-11-14-ir1102-formulas/`): see the
  report there for transcription against `latex_truth.py` and the retrieval
  comparison.

## Amendment — 2026-11-15 (IR-1054): one strategy, with Figure passages, at 700 tokens

Resolves decisions 11, 12 and 14. Proxy tier only (ADR-023): an engineering
gate, never a finding about CIT-U research. Measured on a copy of the dev
database whose 43 papers were read with Unstructured `hi_res` (IR-1054's
`trial_read_unstructured`). Every number is reranked final-set recall, with
`AI_RERANKER_READS=fallback` and formulas indexed; run files under
`docs/evaluation/runs/2026-11-15-ir1054-*`.

**1. Labeled and structural tie; structural stays and labeled is deleted.**

| Strategy | Main set (129 questions) | One-paper slice (37) |
|---|---|---|
| `structural-markdown-v1` | 0.573 | 0.649 |
| `labeled-structure-v1` | 0.567 | 0.622 |
| `fixed-window` | 0.500 | 0.622 |

The 0.006 gap is under decision 11's 0.01 tie margin; paired, each strategy
wins two main-set questions the other misses. Jive Tyler Revalde broke the
tie for structural (2026-11-15): it relies less on the heading levels IRIS
rebuilds for Unstructured (IR-1057), and where labeled lost, its separate
Figure chunks had cut the paragraph they sat in short. The override that sent
authoritative structure (LlamaParse, then Unstructured) to labeled (IR-840)
is removed with it, so every extractor chunks with structural.

**2. Figures keep their own passages inside structural** (`AI_CHUNK_FIGURE_PASSAGES`, on).
What labeled offered and structural lacked: structural read only an element's
text, so a Figure's description was never indexed and an uncaptioned Figure
vanished. Now each captioned or described Figure leaves the text flow (the
paragraph around it stays whole) for a passage of its own that embeds caption
and description, shows only the caption and carries the Figure's box. A
Figure with neither is skipped until it is described. A transcribed formula
stays in its paragraph, shown as LaTeX and embedded with its description per
`AI_FORMULA_TEXT_INDEXED`; an untranscribed one stays as its box, never its
OCR text.

| | Main set | One-paper slice | Figure set (IR-1125, 29) |
|---|---|---|---|
| structural | 0.573 | 0.649 | 0.345 |
| structural + Figure passages | 0.562 | 0.649 | **0.759** |

One text question is the price of a large gain on Figure questions.
Structural's set hash now also covers shown and keyword text whenever a set
has Figure passages or transcribed formulas, so a change only readers see
(a new transcription) is still saved; text vectors are reused as before.

**3. `fixed-window` moves into the evaluation code** (`apps.ai.evaluation.fixed_window`),
registered for measurement only. Ingestion refuses it (`EvaluationOnlyStrategy`);
trial chunk sets and the contract suites still run it.

**4. The target size stays 700 tokens.** Structural, main set: 300 → 0.489,
400 → 0.517, 550 → 0.539, 700 → 0.573, 1,000 → 0.579. 1,000 leads by 0.006,
short of decision 14's 0.01, so the default is unchanged. Embedding the whole
corpus costs about the same at every size (~0.9M tokens).

**Caveats.** When these ran, 286 of 1,355 formulas and 163 of 474 Figures were
transcribed or described. 36 of the main set's 94 labels do not match
Unstructured's text as-is (13 only for line-end hyphens Unstructured keeps,
22 for papers or labels that miss on Docling too), which caps every strategy
near 0.62 and narrows every gap. Voyage spend for all runs was about $2.20.

**Rerun with fuller transcriptions (2026-11-15, `runs/2026-11-15-ir1054-rerun/`).**
The same arms after 1,131 of 1,355 formulas and 393 of 474 Figures were
transcribed or described (Claude Sonnet 5.5 via OpenRouter):

| Strategy | Main set | One-paper slice | Figure set |
|---|---|---|---|
| structural | 0.573 | 0.649 | 0.345 |
| **structural + Figure passages** | 0.551 | **0.649** | **0.931** |
| labeled | 0.545 | 0.622 | 0.931 |
| fixed-window (baseline) | **0.618** | 0.622 | 0.379 |

The decisions stand: structural with Figure passages matches or beats labeled
on every set, and keeps its Figure-set gain for two main-set questions. The
baseline leads the main set by 0.067 (7 questions to 1, paired, p ≈ 0.07):
its ~600-token windows cross headings, while structural never merges short
sections, and the questions it wins need that context (three are follow-ups).
That is a lead for a later, measured change to structural's merging, not a
reason to ship the baseline (decision 12).

## Amendment — 2026-11-15 (IR-1126): Unstructured's image descriptions, data path and measurement

This amendment records facts. It changes no decision: figures are still
described by IRIS's own `describe_figure` call (ADR-056 §10). Whether the
enrichment is ever turned on is Jive Tyler Revalde's decision. The evidence is
`docs/evaluation/runs/2026-11-15-ir1126-image-descriptions/` (proxy tier,
ADR-023).

**1. Where it can be requested.** The partition endpoint this ADR adopted
(`/general/v0/general`) accepts `advanced_options.enrichments.image_description`
and ignores it. The enrichment is available only through the Jobs API
(`https://platform.unstructuredapp.io/api/v1/jobs/`). That API is asynchronous
and takes the same Platform key. Using it means a second, job-based client,
which this ADR does not adopt.

**2. Data path.**
- **Provider:** with the `anthropic_image_description` node, the enrichment
  sends each Figure image to Anthropic. The model is named in the request; the
  measurement used `claude-sonnet-5`.
- **Key:** on IRIS's SaaS plan, Unstructured makes the call under its own key.
  Its AI-providers page says SaaS model costs are "already factored into the
  pricing structures", and customer keys apply only to dedicated or in-VPC
  deployments.
- **Terms:** no retention, training or zero-data-retention terms are published
  for these calls.
- **Inputs:** an on-demand job keeps its inputs as an `ephemeral` job, for an
  unstated period.

This path is weaker than `describe_figure`'s, which sends only to a
zero-retention route (`DataPolicy.ZERO_RETENTION`). **Real manuscripts must not
use the enrichment unless that gap is closed in writing**, by Unstructured
stating its terms or by a customer key under IRIS's own agreement.

**3. Measured on six proxy papers (29 Figures).**
- **Factual errors:** 14 Figures for the enrichment (9 major), against 1 for
  `describe_figure`.
- **Figure-set recall@10 with reranking:** 0.897 for the enrichment, against
  0.931.
- **Billed pages:** not shown by the Jobs API; they are read from Unstructured's
  dashboard.

**4. No code is kept.** A switch that stored the enrichment's description on
each Figure was built and then removed, because the partition endpoint never
returns one. Using the enrichment would need a Jobs-API reader first, and the
measurement in item 3 gives no reason to build one.

## Amendment — 2026-11-15 (IR-989): the quality gate passes by the owner's decision

The rule failed one check as measured. Jive Tyler Revalde, IR-980's owner, decided on 2026-11-15 that the gate passes, because the sample is too small for the gap to count. Proxy tier only (ADR-023). Report: `docs/evaluation/runs/2026-11-15-ir989-extractor-gate/report.md`.

| Rule (decision 2) | LlamaParse | Unstructured | As measured |
|---|---|---|---|
| recall@10 with reranking, lower by at most 0.02 | 0.786 | 0.643 | Fail |
| Wrongly nested numbered headings, at most LlamaParse's + 5 | 0 | 0 | Pass |
| No paper loses all its LaTeX | — | — | Pass, through IR-1102's transcriptions |

**Why it passes.**
- **The margin is below one question.** The six-paper set has 14 questions, so one question is worth 0.071 of recall, and the 0.02 margin can only be met by losing none.
- **Both lost questions share one label.** Its quote cannot match Unstructured's text, because Unstructured keeps the PDF's line-end hyphen ("ex- plicit"). With that quote trimmed past the hyphen, both extractors score 0.786.

**Effect.** Unstructured is eligible, and IR-988 (the cutover) is unblocked. This departs from decision 2's "no sign-off is needed; the measured rule decides" for this gate only. The rule itself is unchanged.

**Carried to the cutover.** Unstructured shaping keeps line-end hyphens (IR-1054 found the same defect), which also blocks some evaluation labels from matching. No Jira issue tracks that fix yet.

## Amendment — 2026-11-15 (IR-1149): formulas enter the indexed text by default

`AI_FORMULA_TEXT_INDEXED` now defaults to on: a transcribed formula's LaTeX and one-line description enter its chunk's embedded and keyword-indexed text. Jive Tyler Revalde decided this on 2026-11-15. It is an exception to ADR-033 §5, made by a person: no `eval_retrieval` run has measured it. The setting is read at chunking, so existing chunk sets change only after a re-chunk. Readers saw the LaTeX before and still do.

Figure descriptions need no change. A described Figure's description already enters its chunk's embedded text (IR-852), and none is written unless `LLM_DESCRIBE_FIGURE_MODEL` is set, because each description is a paid call.

## Amendment — 2026-11-16 (IR-1147): short sections merge with a sibling, floor 450

**Decision.** `AI_CHUNK_SIBLING_MERGE_FLOOR` defaults to **450**. A structural passage under 450 tokens merges with a neighbouring section under the same parent heading, up to the 700-token target, and carries the parent's path. The merge goes forward first, then back for a short last section. It never merges two chapters, a chapter's introduction with its first subsection, or a Figure passage; a merge passes over a Figure. The option is `ChunkingOptions.sibling_merge_floor`, where 0 is off. Jive Tyler Revalde asked for it on by default after the run below. It is read at chunking, so existing chunk sets change only after a re-chunk.

**Why.** On IR-1054's rerun the evaluation-only `fixed-window` baseline led structural on the main set, 0.618 to 0.551. In each question it won, structural's passage was a short section (80–450 tokens), because structural never merged across a heading.

**Measurement.** The run files are in `docs/evaluation/runs/2026-11-16-ir1147-sibling-merge/` (proxy tier, ADR-023; never a finding about CIT-U research). They were run on `iris_ir1054` with reranking, against `g_hybrid` (structural with Figure passages, IR-1054's choice), and are Voyage only. Search was exact (`enable_indexscan=off`). A first pass on the shared HNSW index starved `g_hybrid` and the lower floors of results: about 20 trial sets hold near-identical vectors, and `ef_search` stops at 1,000. Those files are kept in `hnsw-starved/` and are not used. Under exact search `g_hybrid` reproduces IR-1054's 0.551 / 0.649 / 0.931.

| Floor | Main set | One-paper slice | Figure set |
|---|---|---|---|
| off (`g_hybrid`) | 0.551 | 0.649 | 0.931 |
| 150 | 0.539 | 0.649 | 0.931 |
| 300 | 0.556 | 0.649 | 0.931 |
| 450 | 0.567 | 0.649 | 0.931 |
| 600 | 0.567 | 0.649 | 0.931 |

The decision rule was fixed before the run: adopt only if the main set rises by at least 0.01 and neither the slice nor the Figure set falls by more than 0.01. Floor 450 meets it, with +0.017 on the main set and the other two sets unchanged. Paired against `g_hybrid`, it won q25, q34 and q100 and lost q03, so p = 0.625 on a two-sided exact sign test: **the gain is not statistically significant**. Floor 600 gives the same wins and losses, so the smaller floor was chosen. Several floors were tried at the owner's request, so the 450 result is the best of four, which makes it more optimistic. Of the baseline's seven wins over structural in IR-1054, three are recovered (q25, q34, q100); q08, q38, q101 and q102 are not.


FR-M3-01, FR-M4: stable labels only, per the frozen-SRS rule.

## Amendment — 2026-12-22 (IR-1439): a printed caption labelled as ordinary text still belongs to its Figure

**Proposed.** Jive Tyler Revalde asked for this on 2026-12-22, while IR-293 "Figures appear in Ask IRIS answers" was designed. It extends the caption row of the element table in this ADR.

**Why.** `hi_res` labels many printed captions `NarrativeText`, so shaping left them as paragraphs and their Figures had no caption. On the 43 stored proxy reads (ADR-023, never a finding about CIT-U research), 301 of 474 Figures had none.

**Decision.** After the `FigureCaption` rule, shaping also gives an Image a text element on its page when all of these hold:

1. The text starts with a printed figure number that ends in its own mark: "Figure 5.", "Fig. 3:", "FIG. C1.", "Figure 2.A:". "Figure 5 shows..." and "Fig. 4(b) is..." have no such mark and never bind.
2. It lies directly above or below the image, within 30 points. Text inside the image's box is part of the picture.
3. It is near exactly one image that has no numbered caption yet, no other such caption claims that image, and no other panel is stacked against it. Otherwise nothing binds and the text stays a paragraph.

An Image that already has a caption keeps it.

**Result, from the stored reads, with no vendor call.** Captioned Figures rise from 173 to 235 of 474, in 29 papers. No existing caption changed. All 62 new pairs were read by eye against their image: none has the wrong Figure. In two (record 57, Figures 2 and 13) the image is only part of the Figure, because the extractor returned the rest as a separate image or not at all.

**What it costs.**

- 162 numbered captions stay as text: 120 have no image near them (mostly charts drawn as vectors, which `hi_res` returned no image for) and 42 sit beside several images, a stacked panel, or an image that already has a caption. Guessing there would show a reader the wrong panel under the author's words.
- A caption printed as "Fig. 1 Overview", with no mark after the number, binds only when the extractor labels it `FigureCaption`.
- A sentence broken by a column so that its second half starts "Fig. 4. We then" would bind if it sat against an uncaptioned image. None did.

**Papers already read.** `manage.py reshape_manuscripts` shapes the stored raw results again, updates each Figure's caption together with the structure, and queues re-chunking. It needs `--max-cost`, because the workers then pay to embed the changed passages and to rewrite those papers' AI Overviews. It has not been run: that spend, and the retrieval check, wait for approval.

## Amendment — 2026-12-22 (IR-293): when an answer shows a Figure

**Proposed.** The decisions are Jive Tyler Revalde's, from a design session on 2026-12-22. They complete ADR-056 decision 10 ("a citation that lands on a Figure shows the Figure and the author's printed caption"), which was carried over and never built. Descriptions are still never shown or cited.

1. **A Figure appears only when the answer itself points at it.** Either the answer cites the Figure's printed caption, or it names the number ("Fig. 5") in a paragraph, list item or table that cites one paper. A cited passage that only mentions a figure shows nothing: a reader asking about cost would get an accuracy chart.
2. **The match must be the only one.** A cited caption is matched on Record, page and caption text; a named number on the number printed in the caption. No match, or two, shows nothing.
3. **Django says which Figures a paper has.** `GET /records/<id>/figures/` lists the id, page and caption of the captioned Figures of the revision this reader is served, behind the same `visible_to` lookup as the image. The page matches; the AI runtime gets no new access and stores nothing new, so saved answers show Figures too. IR-293 had proposed a reference carried on the citation.
4. **Ask IRIS, Paper Chat and the AI Overview.** The Overview cites whole pages, so only the named number applies there. Earlier read-only Conversations are unchanged.
5. **A Figure sits under the block that points at it**, once per answer, at most three per answer, and opens the paper at its page. A line under the image names the signed-in reader, so a screenshot shows who took it. The paper reader's diagonal "PROPERTY OF CIT-U" mark (ADR-048) was tried on it and removed the same day, because it covered the chart.
6. **A screen reader hears the caption, the paper and the page**, never the description, not even as alternative text.
7. **A Figure that is missing, uncaptioned, refused or broken is left out.** The text and its citations stay. Copied and downloaded answers stay text.

**Why the page matches and not the runtime.** One access rule stays in one place. The runtime would need a new row policy, grant and migration to read the Figure table.

**What it costs.**

- One more request for each cited paper, and one for each Figure shown.
- Figures will be uncommon. In one dev database, 2 of 348 stored answers name one. The model is not told to point at Figures more; that would change how answers are written and needs a measured run.
- A Figure whose caption the extractor missed cannot appear: 301 of 474 on the proxy corpus (ADR-023, never a finding about CIT-U research). About 124 have a numbered caption beside them; IR-1439 is for attaching those.
- A blind reader learns what the caption says, not what the chart shows.

## Amendment — 2026-12-23 (IR-1451): a simpler Figure in an answer

**Accepted** — 2026-12-23, approved by Jive Tyler Revalde, owner, in chat. An AI assistant wrote it down. They asked for this the same day, after seeing a Figure in the AI Overview: the reader line, a three-line caption, Show more and the page were too much around one image. They then chose the same look for Ask IRIS and Paper Chat. It changes items 5 and 6 of the amendment of 2026-12-22 (IR-293).

1. **No line names the reader** under a Figure in an answer.
2. **The caption shown is its label and first sentence** ("Figure 1. Overview of the steps involved."), on at most two lines, with nothing to expand. Only the display is cut: the stored caption, and the text a Figure is matched on, stay whole.
3. **The whole caption is one step away.** The image still opens the paper at the Figure's page.
4. **A screen reader hears the same sentence**, whole even where two lines cut it, then the paper where it is named, and the page. The page it opens has a text layer, so the full caption can be read there too.

The paper reader keeps its "PROPERTY OF CIT-U" mark and its "Viewed by" line (ADR-048).

**What is gained.** A quieter answer, one look everywhere, and no email address on it.

**What it costs.**

- A screenshot of a Figure in an answer no longer says who took it.
- Panel and colour keys ("(A) top, blue: ...") are usually in the later sentences, so reading them means opening the paper.
- The sentence is found by its punctuation. An unusual abbreviation can end it early.

## Pointer — 2026-12-22 (IR-1440): figures shown to the answering model

Ask IRIS can look at a figure's image, asked of Django under the reader's own grant: [ADR-049](049-dedicated-ai-runtime-and-local-research.md) §Amendment 2026-12-22 (IR-1440), **Proposed**. Decision 10 stands: the image leaves only through Django's permission checks, and the machine description is neither shown, quoted nor given to the answering model.

## Related Tasks

- IR-980: the spec
- IR-981: this ADR
- IR-984: spike (spike gate)
- IR-989: quality gate
- IR-988: cutover and LlamaParse removal
- IR-985: Unstructured client
- IR-986: shaping
- IR-987: Figures
- IR-983: Unstructured's price in admission
- IR-1053: PDF evidence
- IR-1050: chunker consolidation part A (production strategy, target size and safety ceiling)
- IR-1051: trial chunk sets
- IR-1052: one-paper test set
- IR-1054: strategy comparison and size sweep
- IR-1055, IR-1056: section-mate expansion and section-aligned embedding windows
- IR-982: vendor registry, closed as won't do
- IR-1102: formulas as exact LaTeX, behind a flag
- IR-1126: Unstructured's image-description enrichment, measured and not adopted
- IR-1147: short sections merge with a sibling, floor 450
- IR-1439: numbered captions labelled as ordinary text, and the amendment above
- IR-293: Figures in answers, and the amendment above
- IR-1451: a simpler Figure in answers, and the amendment above
