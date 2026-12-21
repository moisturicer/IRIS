# The graded question set (`graded-v1`)

The one question set that both search scores and answer scores come from
([ADR-079](../../adr/079-evaluation-headlines-two-graders-and-question-set.md)
§6 and §9). Ticket: IR-1430, "New graded question set: 200+ questions with
graded passages, reference answers and a held-out part".

**Proxy corpus only.** The questions are about the 40 arXiv proxy papers the
dev database holds, the same papers `answer-quality-v2` pins
(`corpus.paper_set_sha256`). A score on this set checks that the pipeline
works. It is never a finding about CIT-U research (ADR-023).

## Status

| Step | State |
|---|---|
| Questions, passages, grades and reference answers | Written by an AI |
| `--validate` against the dev database | **Passes**: every label resolves |
| Two-model label check (§6) | **Run 2026-12-21/22** (below): 474 of 554 labels kept. `label-check-v1.json` is the record |
| Applying it | **Done** (`label_status: ai_checked`): 58 questions dropped, every kind still at 20 or more |
| The lock | **Written**: `graded-v1.lock.json`, bound to the label-check record |

The set records "AI-checked, not human-checked". No person has reviewed these
labels.

## What is in it

456 questions, 376 of them with labelled passages. Every question has:

- its kind;
- an expected outcome;
- its passages, each a Record title + page + quote graded 2, 1 or 0;
- a reference answer.

| Kind | What it probes | Expected outcome | Questions | Share no content word |
|---|---|---|---|---|
| `mechanism` | How something works, paraphrased | answer | 51 | 29 |
| `exact-term` | A specific term, name or number | answer | 45 | 21 |
| `near-duplicate` | Telling two similar papers apart; the other paper's passage is graded 0 | answer | 23 | 9 |
| `cross-paper` | An answer that needs grade-2 passages from two or more papers | answer | 26 | 15 |
| `formula` | An equation, labelled by the prose around it | answer | 35 | 27 |
| `follow-up-after-grounded` | A follow-up to a cited answer; carries `history` and `resolved_question` | answer | 24 | 13 |
| `general-knowledge` | Answerable without the corpus | answer | 20 | — |
| `off-corpus-research` | Research the corpus does not hold | refuse | 20 | — |
| `ambiguous` | Too vague to answer | clarify | 20 | — |
| `follow-up-after-direct` | A follow-up to an answer that used no retrieval | answer | 20 | — |
| `table-number` | A value read from a table row | answer | 51 | 27 |
| `figure` | What a figure or its caption shows | answer | 51 | 28 |
| `multi-passage` | Needs two grade-2 passages from different chunks of one paper | answer | 25 | 10 |
| `misspelled` | A question with typos | answer | 22 | 11 |
| `taglish` | Taglish or Filipino | answer | 23 | 12 |

The first ten kinds are `proxy_starter`'s; the last five are the ones ADR-079
§9 adds. Counts are after the label check dropped the questions it left
unanswerable.

**Split.** All 456 questions split 275 development / 181 held out; the 376 with
passages split 227 / 149. Validation holds every kind at 40% held out, within
rounding, so a per-kind score on the held-out part rests on more than a few
questions.

**"Share no content word"** is checked by `graded_set.content_words`:

- a content word is a word of three or more letters, or a two-character token
  with a digit ("16", "h3"), English and Filipino stopwords removed and cut to its
  first five letters;
- the question's words are compared with the words of every passage quote and
  every passage's paper title, since retrieval sees the title too.

ADR-079 asks for at least a third of each kind.

**No grade-1 labels yet.** Every labelled passage is graded 2, or 0 for a
near-duplicate's other paper. The scale allows 1, and the checkers may answer
1, but no question was written with a partly relevant passage. nDCG still runs
on 2 and 0; it just cannot reward a partial passage.

## How it was made

- `sources/*.json` hold the questions as written, one file per batch, one
  row per question: `{"kind", "q", "h", "r", "p": [[record_id, page, quote, grade]], "a", "src"}`.
  The keys are short because a person edits these rows by hand:
  - `q` is the question, `h` the earlier turns and `r` the resolved question;
  - `p` holds the passages and `a` the reference answer;
  - `src` names where the question came from.
- `build_set.py` turns them into `graded-v1.json`:
  - it numbers the questions in kind order;
  - it maps record ids to titles;
  - it splits them with `graded_set.assign_splits`.

  Verified run from `backend/`:

  ```bash
  PYTHONIOENCODING=utf-8 python ../docs/evaluation/graded/build_set.py
  ```

- Every quote was copied from the dev database's active chunk text, on the
  page the chunk names. A table label quotes its pipe row. A formula label
  quotes the prose next to the equation, because Docling writes equations as
  spaced LaTeX that nobody would type.
- **86 questions come from `proxy_starter`** (`"src": "proxy_starter:qNN"`).
  They were labelled again as ADR-079 §9 requires. Because the team tuned
  against them, the split keeps every one in development. None comes from
  `answer-quality-v2`.
- The split is deterministic:
  - questions that share a paper and question, or a graded passage, move
    together;
  - each kind's held-out quota is filled in the order of a digest of the
    question ids, so no one picks what is held out.

## Commands

All from `backend/`, all free unless marked.

```bash
# Schema, per-kind minimums, the content-word rule, splits, leaks, and every
# label resolved against this database:
python manage.py eval_graded_set --set ../docs/evaluation/graded/graded-v1.json --validate

# What the label check would cost. Sends nothing:
python manage.py eval_graded_set --set ../docs/evaluation/graded/graded-v1.json \
  --check-labels --reader student@cit.edu \
  --checker google/gemini-3.8-flash --checker qwen/qwen4-max \
  --answer-model openai/gpt-6-luna:floor \
  --prices ../docs/evaluation/graded/label-check-prices.json
```

**Dry run on 2026-12-21:**

| | |
|---|---|
| Questions and labels | 384 questions, 450 labels |
| Calls | 768 |
| Worst case | **$3.67**: Gemini $1.51, Qwen $2.16 |
| Estimate id | `4bb648d76183419e` |

The worst case counts every byte as a token and every reply at the 400-token
cap. Prices are in `label-check-prices.json`, read from OpenRouter's public
model list that day.

The checkers must come from two different vendor families, and neither may be
the answering model's family. `--answer-model` is typed by whoever runs the
check; here it is `LLM_ANSWER_MODEL`, an OpenAI model. The two checkers above
are a proposal. The owner may choose others, and any change makes a new
estimate id.

**The label check as run, 2026-12-21.** The owner approved each estimate.

- **Checkers:** `anthropic/claude-haiku-5.5` and `deepseek/deepseek-v4-pro`.
  Gemini 3.8 Flash was the first choice, but the OpenRouter workspace's
  zero-data-retention guardrail refuses it.
- **Key:** the app's OpenRouter key, on the owner's instruction, not a key of
  its own as ADR-079 §5 asks. It is capped at $30.
- **Runs:**
  - the first stopped when the account ran out of credit;
  - two `--resume` runs followed, the second at `--max-output-tokens 4000`
    because DeepSeek's reasoning used up the 400-token cap and left empty replies;
  - a last six-call retry.
- **First result:** applying it left `cross-paper` at 8 and `multi-passage` at
  12, under 20. So two more batches were written (`sources/23-*.json`,
  `sources/24-*.json`: plainer cross-paper and two-fact questions), and only
  their labels were checked, with `--carry-over` reusing the earlier grades for
  every unchanged question. Two such runs, at `--max-output-tokens 4000` and
  then 8000 for seven empty replies.
- **Spend:** about $0.98 in total, from the account's usage.
- **Result:** 474 of 554 labels kept, 74 disagreements, and 6 labels DeepSeek
  never graded (4 questions). `--apply-check --drop-unchecked` drops those 6
  like disagreements and lists them in the set's `label_check`.
- **Where the checkers disagreed:** mostly on `multi-passage` (19) and
  `cross-paper` (22). There, one checker usually grades a passage holding one
  of several needed facts as 1 ("part of an answer") where the label says 2.

**Paid, and only after the owner approves the estimate.** The steps as run:

```bash
# Its own capped key, never the app's:
export EVAL_LABEL_CHECK_API_KEY=...
python manage.py eval_graded_set --set ... --check-labels <same flags> \
  --approve 4bb648d76183419e --record ../docs/evaluation/graded/label-check-v1.json

# After editing the set, check only what changed: reuse RECORD's grades for
# every question unchanged since SET, the set RECORD checked:
python manage.py eval_graded_set --set ... --check-labels <same flags> \
  --carry-over RECORD --carry-set SET --approve <id> --record <new record>

# Keep only the labels both checkers agree with, drop questions left with no
# grade-2 passage, re-split, mark the set ai_checked:
python manage.py eval_graded_set --set ... --apply-check ../docs/evaluation/graded/label-check-v1.json --drop-unchecked

# Lock both parts, bound to that label-check record:
python manage.py eval_graded_set --set ... --write-lock ../docs/evaluation/graded/graded-v1.lock.json \
  --label-check ../docs/evaluation/graded/label-check-v1.json
```

What a checker is sent, and how the run is bounded:

- **Sent:** the question, any earlier turns and the passage text, never the
  grade.
- **Which passages:** only papers `--reader` may research
  (`grants.reads.research_records`).
- **Bounds:** the run stops at the estimated number of calls, and `--resume`
  picks it up again.
- **Record:** it lists every label the two checkers disagreed on.
- **Approval:** `--approve` proves the estimate did not change. It does not
  record who approved it, so the approval itself belongs in the PR or Jira.

## Decisions and open questions

- **`ambiguous` expects `clarify`, not answer or refuse.** ADR-079 §9 says
  every question's expected outcome is "answer or refuse". A vague question is
  neither, and `proxy_starter` already expects `clarify`. This set keeps
  `clarify`. The contradiction is recorded here for ADR-079's owner to settle.
- **Which kinds are "the existing kinds"?** This set reads them as
  `proxy_starter`'s ten, `formula` included, so it needs at least 300 questions.
  `answer-quality-v2`'s families have no kind here, among them count, listing,
  naming a paper, Paper Chat and two readers. The open question for the owner
  is whether ADR-079 means those too.
- **Held-out quota per kind, and tuned questions in development.** ADR-079 asks
  for 60/40 overall. This set holds every kind at 40% so per-kind held-out
  scores exist, and keeps tuned questions out of the held-out part. As a
  result, the held-out part is all new questions.
- **The file is not an `eval_retrieval` set.** The passages field is named
  `passages` with a grade, not `labels`, so `eval_retrieval` refuses the
  file rather than misreading it. The ranx and Ragas runs that read it are
  other tickets under IR-1422.
- **`proxy_starter`'s formula labels do not resolve any more.** Docling now
  writes equations as LaTeX, so a quote of the plain-text formula is not in
  any chunk. That set is unchanged; this set labels the prose next to each
  equation instead.
