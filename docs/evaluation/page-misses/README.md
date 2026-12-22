# Why Ask IRIS cites the wrong page (IR-1120)

**Proxy corpus only (40 arXiv papers): never a finding about CIT-U research (ADR-023). The labels are AI-checked, and the reading below was done by an AI (Claude). No person has checked either.**

## Short answer

Most page "misses" are not wrong citations. In the graded development run `fb857713` (IR-1434), 53 of 241 expected pages were not cited:

| Cause | Misses | Real product fault? |
|---|---|---|
| Another page of the same paper states the fact, and that page was cited | **38 (72%)** | No. The label is too narrow. |
| No passage of the labelled paper was cited | 7 | Yes (retrieval or ambiguous question) |
| Right paper, but the cited passage does not state it, or the answer is wrong | 5 | Yes |
| The cited passage states it, but the citation names the page **before** the words | 3 | Yes |

There is also a fault the score hides. A **passage** is a piece of a paper's text that search returns. It can start on page 4 and end on page 5, and its citation always names page 4. The labels were written from the same passages, so they say page 4 too. **26 of 180 checkable "correct" pages open a page that does not hold the labelled words**; the words are further on, usually on the next page.

So, over the 233 expected pages whose words could be found in the PDF: 180 (77.3%) match the label, but only 157 (67.4%) open a page holding the labelled words. The second figure still counts the narrow labels as misses, so it is not "how often the reader is misled" either.

The reader is not sent far astray: the viewer highlights the whole passage, so the highlight starts on the cited page and runs on to the next.

## How often this can happen

- 438 of the corpus's 2,132 passages (21%) cross a page break.
- 138 of the run's 374 citations (37%) point at such a passage. This is the exposure, not the error count: for many of them the words are on the first page.

## By family

The two weakest single-paper families are almost all narrow labels. Each has only 14 questions, so do not read much into either.

| Family | Another page states it | Wrong paper | Wrong or unsupporting passage | Page before the words |
|---|---|---|---|---|
| near-duplicate | 6 | | | |
| follow-up-after-grounded | 5 | | 1 | |
| cross-paper | 7 | 2 | | |
| mechanism | 5 | 2 | | |
| multi-passage | 5 | | 1 | |
| exact-term | 4 | 1 | | 1 |
| figure | 1 | 1 | 2 | 1 |
| table-number | 2 | | | |
| misspelled | 2 | | | |
| taglish | 1 | 1 | 1 | |
| formula | | | | 1 |

Sixteen expected pages belong to cases that ended with no answer. They are counted apart.

## Worked examples

### Another page states the fact (label too narrow)
- **g064**, "At what redshifts were the four protoclusters confirmed?" The label is page 1, the abstract. The answer gave all four values and cited page 14, which lists them.
- **g215**, "and how many were there?" The label is page 3: "The reference collection comprises 100 commercially released tracks". The citation is page 4: "a corpus of 100 reference music tracks".
- **g100**, "which paper reports a source of energy loss that had not been written about before?" The label is page 3. The citation is the abstract on page 1, which says "a previously unreported redundant charging of the output node".

35 of these 38 answers were graded correct. The other three were graded half correct for reasons unrelated to the page.

### No passage of the labelled paper (7)
- **g056**, "which model and numeric precision were instrumented…?" The answer cited HBFlex; the fact is in MeshKV, a near-identical paper that was never retrieved.
- **g415**, "What two parts make up the physical device in the organisation figure?" The HBFlex passage was retrieved, but the answer cited the Nested BSP paper and said it could not tell.
- **g165**, a cross-paper question: the answer named one paper and left two other qualifying ones out.

In four of the seven the right paper was never shown to the model. None was shown the labelled passage.

### Right paper, wrong or unsupporting passage (5)
- **g451**, "What faintest target was reachable…?" The answer took 100 mJy from a table. The labelled sentence, which was shown to the model, says 200 mJy.
- **g394**, "Does the explicit solver's per-thread loop need any matrix solves?" The answer (no) is right, but the cited passage on page 15 describes the *other* solver.
- **g497**, "which was the faintest star they observed?" (asked in Taglish). The labelled passage was never shown, and the answer named two other stars.

### The citation names the page before the words (3 misses, plus the 26 hidden)
- **g057**, "how many candidate protoclusters did the network flag?" The cited passage starts on page 2 and ends on page 3. "121 protocluster candidates" is on page 3; the citation says page 2.
- **g397**, mean binary velocities: cited page 2, the sentence is on page 3.
- **g203**, the oracle formula: cited page 5, the formula is on page 6.

## What is ruled out

- **Printed page numbers against PDF page index.** Every page in this comparison is a PDF page index. Where the words were not on the cited page they were later in the same passage, not offset by the paper's own numbering.
- **The grader.** The page score is an exact `(paper, page)` match; no model judges it.

## The Unstructured cutover (IR-988)

The corpus read here is still the Docling read. **Neither of the two main causes goes away at the cutover**, from reading the code (not measured on a re-read):

- A passage still takes the page of its first element (`chunking/strategies/structural.py`), and elements keep the PDF page index. Printed page numbers are stored separately and are not used for citations.
- Narrow labels do not depend on the extractor.

Re-chunking would move passage boundaries, so which misses occur could change.

## The older run the card names (`c1e945a3`)

Jira IR-1120 asks for every correct-answer, wrong-page case in IR-956's run. It has 14 such expected pages (agent arm, 13 answers):

| Cause | Count | Family |
|---|---|---|
| Another page states the fact | 12 | F01 2, F02 2, F03 2, F07 1, F08 3, F11 2 |
| The citation names the page before the words | 2 | F01 1, F08 1 |

The two are F01-05 and F08-04, the same "121 protocluster candidates" sentence as g057. Those labels hold no quote, so its hidden wrong pages cannot be counted.

## Recommendation, in order

| # | Fix | Benefit | Cost |
|---|---|---|---|
| 1 | **Correct the measure.** A graded-v2 that accepts every page stating the fact, and labels the page the words are on ([list](labels-to-review.md)). | The page score means what it says. Free. | A new locked version and someone to check about 70 labels. Scores will not compare with v1. |
| 2 | **Show the page range** ("pp. 4–5") on a citation whose passage crosses pages. | The reader knows to look on. Frontend only, free, no re-indexing. | Does not pin the page. |
| 3 | **Cut passages at page breaks.** | The page is exact. | Re-chunk, paid re-embedding of the changed passages (ask first), and retrieval must be measured again. A sentence on a break is split. |

Do 1 first: graded-v1 labels the first page, so a fix that names the later page would *score worse*.

Considered and not recommended:

- **Open the page holding most of the passage.** On 76 labelled sentences in crossing passages, the first page holds the words 46 times and the largest page 56 times. Still wrong one time in four.
- **Choose the page by matching the answer's sentence to each half.** No re-embedding, but it needs the break position stored per passage and is an unmeasured guess.
- **A prompt change to cite "the right passage".** Only 5 misses are of that kind, each different.

## Follow-up ticket, drafted and not created

One cause holds more than a fifth of the misses. It needs a person's approval.

**graded-v2: accept every page that states the fact.** Done when: each row of [labels-to-review.md](labels-to-review.md) is checked against the PDF by a person; accepted rows are in a new locked set version with `also` pages or a corrected page; graded-v1 and its lock are unchanged; the report states that v1 and v2 page scores do not compare.

## Method and how to repeat it

The classifier is [`page_misses.py`](../../../backend/apps/ai/evaluation/page_misses.py). It gives each miss a mechanical cause and reads files only. The judgement "another page states it" comes from reading each case and is recorded, one line per case, in [verdicts-fb857713.json](verdicts-fb857713.json). The classifier's mechanical `other_passage` cannot tell a narrow label from a wrong citation by itself.

Export the passages and what the model was shown (read-only, against the database the run used):

```sql
-- chunks.json
select json_agg(json_build_object('id',c.id,'record_id',c.record_id,'page',c.source_page,'content',c.content,'bboxes',c.bboxes))
  from ai_documentchunk c join ai_chunkset s on s.id=c.chunk_set_id
 where s.is_active and c.deleted_at is null;
-- shown.json
select json_agg(json_build_object('run',run_id,'chunk',chunk_id)) from iris_ai.research_handle where left(handle,1)='P';
```

Put each manuscript in a folder as `<record_id>.pdf`, then from `backend/`:

```powershell
python apps/ai/evaluation/page_misses.py --run ../docs/evaluation/runs/20261223-004538-IR-1434-graded-answers-development-fb857713.json --set ../docs/evaluation/graded/graded-v1.json --chunks chunks.json --shown shown.json --pdfs pdfs --verdicts ../docs/evaluation/page-misses/verdicts-fb857713.json
```

Passage text and the chunk sets are not committed, so a corpus that has been re-chunked gives different mechanical counts.
