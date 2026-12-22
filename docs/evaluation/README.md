# Retrieval evaluation — how to label a question set and run the harness

The harness answers one question: **did a retrieval change help?** It answers it
as a number you can put in the thesis and reproduce later.

Authority for everything here is [ADR-023](../adr/023-retrieval-quality-evaluation.md)
(as amended 2026-09-28) and [ADR-033](../adr/033-hybrid-retrieval-and-passage-selection.md).
Tickets: IR-133 "G · Retrieval eval harness (recall@10)" and IR-394 "D · The
eval harness measures what the model received, with labels that survive
re-chunking".

## What it measures

Two numbers per run, never one:

| Measure | Over what | What it catches |
|---|---|---|
| **recall@10** | The ten passages retrieval returned | Whether the right passage was found at all |
| **final-set recall** | The passages actually handed to the model | Whether it survived the disclosure gate, the source cap, and (once they exist) the relevance cut-off and token budget |

Both are the fraction of *labelled* passages that were found, averaged over
questions. A micro figure — labels found over labels total — is printed beside
each, because the two diverging tells you the misses are concentrated in a few
questions.

Recall, not precision: retrieval's job is to not miss the right passage, and
reranking's job is to sort out the noise afterwards. A miss is fatal; a junk
passage at rank 7 is cheap.

### Where the passage sat (IR-1424)

Each run also records, for every label, the **1-based rank of the first of the k
passages that matches it**, or `null` (`ranks` on each question). A passage
matching two labels counts for both. From the ranks come three diagnostics, each
averaged over questions like recall, for the whole set and for both slices:

| Measure | Per question |
|---|---|
| **hit@10** | 1 when any label is in the top 10, else 0 |
| **MRR@10** | 1 ÷ the rank of the best-ranked label, or 0 |
| **nDCG@10** | Each found label gains 1 ÷ log₂(rank + 1), divided by the gain of min(labels, 10) labels at the top. Capped at 1, which only one passage holding two labels can reach past |

They are diagnostics beside the headline, never instead of it (ADR-079 §2, Proposed). The
model reads every passage it is given at once, so position matters less to it
than to a person.

A results file names its shape in `schema` (`retrieval-run-2`). A file without
it was written before ranks: `load_run_file` gives its rank measures as `null`,
never 0.

### Is a difference real? (IR-1425)

Equal averages can hide changed questions: fusion on and off both read 0.733
while two questions got better and two got worse. `eval_compare` compares two
runs question by question:

```bash
pip install -r requirements/evaluation.txt   # ranx; never base.txt or an image
python manage.py eval_compare --baseline runs/A.json --candidate runs/B.json
python manage.py eval_compare --baseline runs/R.json --baseline-run no-reranking \
    --candidate runs/R.json --candidate-run with-reranking
```

For each measure (recall@10, final-set recall, hit@10, MRR@10, nDCG@10, or
`--measures`) it reports both means, the difference, a **paired randomization
test** (ranx `fisher`, Smucker et al. 2007), a **bootstrap 95% interval of the
mean difference**, and the question ids that got better, worse or stayed the
same. A difference counts as real when p < 0.05 and the interval excludes zero
(ADR-079 §10). Both use seed 42 and 10,000 draws by default, recorded in the
file. The interval reproduces exactly; the p-value does not, because ranx draws
its permutations on numba's own random state, so each p carries its Monte Carlo
standard error (about ±0.004 at p ≈ 0.15) and reruns vary within about two.

It writes `<stamp>-compare-<a>-vs-<b>.json` and `.md` in the repository's
`docs/evaluation/runs/`, wherever it is run from. It calls
no vendor and reads no database. It refuses:

- a file written before ranks (no `schema: retrieval-run-2`), saying so;
- runs over different question sets (by SHA-256), users, k or question ids;
- a file holding several runs, until `--baseline-run` / `--candidate-run` names one;
- the same run named as both baseline and candidate.

The per-question values are IRIS's own; ranx only runs the test. A test checks
that IRIS's hit, MRR and nDCG equal ranx's to four decimals.
`--export-trec` also writes each run as TREC qrels and run files: label `i` of
question `q` is document `q#i`, an unlabelled rank `r` is `q@r`, and the score
is k − rank + 1. Where one passage matched two labels, both share a rank in the
export, and ranx then counts one of them a rank lower.

## The label format

Each expected result is **a record, a page and a short quote**:

```json
{
  "id": "q07",
  "question": "how does the sampling loop decide which examples to label?",
  "expected": [
    {
      "record": "Online Adaptive Kernel Mixing for Gaussian Process Decision Making",
      "page": 4,
      "quote": "selects the instance whose posterior variance is largest"
    }
  ]
}
```

- `record` is the **title** (what `load_corpus` names a record after) or a
  numeric id. Use the title: ids differ between databases, titles travel.
- `quote` is **verbatim** text from the passage, 4–30 words. A passage counts as
  a hit when it contains the quote, after both sides are lowercased and their
  whitespace collapsed.
- `page` is recorded and checked, but **never scored** — a chunk can span a page
  boundary. A page that disagrees is reported so you can correct the label.

**Why not a chunk id.** Re-chunking replaces every chunk id in a record
(`apps/ai/repositories.py` swaps the whole `ChunkSet`), so chunk-id labels would
be destroyed by the very comparison the harness exists to make — "did raising
`AI_CHUNK_MAX_TOKENS` help?". A quote is found in whichever chunk ends up
holding it. There is a test for exactly this:
`apps/ai/evaluation/tests/test_labels.py::test_a_label_survives_rechunking_at_any_ceiling`.

## What a question needs, and what should happen (IR-463)

Three optional fields say whether a question needs the corpus at all and what
the right outcome is. They are **two fields, not one**, because an empty
`expected` list cannot carry two meanings: a general-knowledge question also has
no expected passage, and it must be *answered*, not refused.

| Field | Values | Meaning |
|---|---|---|
| `evidence_required` | `none` / `corpus` / `corpus_multi` | Does answering need the corpus at all? |
| `expected_outcome` | `answer` / `clarify` / `decline-no-evidence` / `decline-restricted` | What the reader should get |
| `institutional` | `true` / `false` | A claim about CIT-U or the repository. Reported separately: a miss here is the dangerous direction (ADR-027 §4) |

- `evidence_required` and `expected_outcome` are declared **together or not at
  all**. A set that declares neither loads exactly as before.
- **An empty `expected: []` is deliberate only when the question declares those
  two fields.** Without them it is an *unlabelled* question: refused by default,
  and skipped (and named) by `--drop-incomplete`. A deliberately empty question
  is never skipped.
- A contradiction is refused: `evidence_required: none` or
  `decline-no-evidence` with expected passages, or `corpus` + `answer` with none.
- A question with no expected passage has nothing to recall, so it never
  enters either recall average; the run reports how many there are
  (`without_passages`). The model-facing command is IR-464's. **This harness
  still calls no model.**
- **An unanswerable question is retrieved for and scored by correct refusal
  (IR-454).** That is a `corpus` or `corpus_multi` question whose
  `expected_outcome` is `decline-no-evidence`. It goes through the same
  retriever and selection as the answerable ones, and **correct refusal** is the
  share of them whose final set (what the model would be given) is empty. It is
  reported beside recall, never averaged into it, and is `n/a` for a set with
  none. Any answerable question whose final set is empty is a **false refusal**
  and is named by id: that is the floor-set-too-high failure a reader never
  sees. General-knowledge and `decline-restricted` questions are not run.
  `proxy_starter.json` holds ten unanswerable questions (kind
  `off-corpus-research`); their empty `expected` list is deliberate.
  **Until a relevance cut-off is built (IR-396), retrieval returns the nearest
  passages for every question, so correct refusal reads 0 when every paper is
  cleared.** (A disclosure gate refusing papers also empties final sets, and
  then shows up as false refusals too.) A real run retrieves for these
  questions as well, so it embeds and reranks ten more questions per
  configuration than before.
  That is the gap the measure exists to show, not a defect in it.
- `--dry-run` validates every field (an invalid value is refused at load), calls
  no vendor and costs nothing.

### `kind`

Every question in `proxy_starter.json` carries a `kind`, and the loader now
reads it so a report can be grouped by it:

| `kind` | What it probes |
|---|---|
| `mechanism` | A paraphrased question about how something works (the default) |
| `exact-term` | A specific term or number |
| `near-duplicate` | Telling two near-identical papers apart |
| `cross-paper` | An answer spread over several papers |
| `general-knowledge` | Answerable without the corpus (`none` / `answer`) |
| `off-corpus-research` | Research the corpus does not hold (`corpus` / `decline-no-evidence`) |
| `ambiguous` | Too vague to answer (`none` / `clarify`) |
| `follow-up-after-direct` | A follow-up to an answer that used no retrieval |
| `follow-up-after-grounded` | A follow-up to a cited answer; reuses its parent's passage |

### `resolved_question` (IR-464)

The two follow-up kinds mean nothing on their own: "and how does that paper
define it?" has no subject until the preceding turn fills it in. `resolved_question`
carries **what a resolver would have rewritten the question into** — optional, a
non-empty string, and validated at load.

It exists because the evidence detector runs on the raw text **and** on the
Resolved text and combines the two by OR (ADR-035 §5): a rewrite must never be
able to weaken an evidence requirement. Both directions show up in the proxy
set, which is the point of labelling them:

| Question | Raw lane | Resolved lane |
|---|---|---|
| `q61` "what exactly did they say about that?" | misses — no repository vocabulary at all | catches it, on "authors" |
| `q62` "and how does that paper define it?" | catches it, on "paper" | misses — the rewrite names the title instead |

Neither lane alone is right, and the OR of them is. **The two `ambiguous`
questions deliberately carry no Resolved form**: a question too vague to answer
is too vague to resolve, which is why its `expected_outcome` is `clarify`.

A set that supplies no `resolved_question` at all still measures the raw lane;
the Resolved lane simply reports that no question carries one.

### `scope_record` (IR-1052)

Names the one Record a question is asked inside, the way Paper Chat asks it, by title or id. Every label must name the same Record. `eval_retrieval` retrieves only inside it, and each run file reports a `slices` block giving `corpus` and `record_scoped` recall, each with its own denominator. The in-paper set is [`proxy_record_scoped.json`](proxy_record_scoped.json). The baseline is in [`2026-11-14-IR-1052-in-paper-retrieval.md`](2026-11-14-IR-1052-in-paper-retrieval.md).

### Runs before and after IR-1426 are not paired

IR-1426 (2026-12-21) renamed the paper in q40, q41, q44, q45, q48 and q51 to the Record's full title. The September and early October runs matched the short titles. Once the Records carried full titles, those six labels matched no Record and scored 0 whatever retrieval did (IR-1052 report §4). **Do not compare a `proxy_starter.json` run made before this change with one made after it:** on a full-title corpus, recall can rise by up to 0.067 (6 of 89 scored questions) from the labels alone. A run file that records the set's SHA-256 shows which version it measured; the current one is in [`proxy_audit.json`](fixed-workflow-pilot/proxy_audit.json).

## How to label — the procedure

Extend [`proxy_starter.json`](proxy_starter.json). It already holds labelled
questions (each tagged with a `kind`: `mechanism`, `exact-term`, `near-duplicate`
or `cross-paper`); add new ones after the last id. A question whose paper has no
vectors yet cannot be measured, so check `backfill_embeddings --dry-run` first.

For each question:

1. Open the paper. Find a passage that makes a **specific** claim.
2. Write the question **a researcher would ask to find that claim** — in their
   words, not the paper's.
3. Copy 4–30 words verbatim out of the passage, and note the page.
4. Run the dry run. It costs nothing and calls no vendor:

```bash
cd backend
python manage.py eval_retrieval --questions ../docs/evaluation/proxy_starter.json \
    --dry-run --drop-incomplete
```

It tells you, per label, whether the record resolves and whether the quote
actually appears in a chunk of it. A quote that Docling extracted differently,
or one that straddles a chunk boundary, is caught here rather than scoring zero
in a paid run. `manage.py inspect_chunks <record_id>` shows you the chunk text
to copy from.

### Two traps that invalidate the numbers

- **Never write the question after seeing what retrieval returned.** That is
  writing the exam from the answer key, and it pushes recall toward 1.0 for no
  reason. Write questions from the PDF only.
- **Do not reuse the paper's own phrasing in the question.** Lexical overlap
  measures keyword matching, not semantic retrieval. Paraphrase on purpose:
  "how do they pick which examples to label", not "how does uncertainty
  sampling work".

Aim for 20–25 questions to start. ADR-023's target is fifty, and that target is
for the **real CIT-U corpus** (IR-278), not this one.

## Running it

```bash
cd backend
# Both configurations, which is the comparison IR-133 asks for:
python manage.py eval_retrieval --questions ../docs/evaluation/proxy_starter.json \
    --user staff@cit.edu

# One configuration, a different k, no results file:
python manage.py eval_retrieval --questions ... --user staff@cit.edu \
    --reranking on -k 20 --no-write
```

One of ADR-033 §5's switches, against the same baseline:

```bash
# What is switchable, and which of the six are built:
python manage.py eval_retrieval --list-techniques

# Baseline first, then the candidate. Same commit, same set, same --user.
python manage.py eval_retrieval --questions ../docs/evaluation/proxy_starter.json     --user iris-student@cit.edu
python manage.py eval_retrieval --questions ../docs/evaluation/proxy_starter.json     --user iris-student@cit.edu     --technique keyword_retrieval=on --technique fusion=on
```

Every run records all six switches at the values it used, so two results files
are comparable. Asking for a switch whose setting does not exist yet is refused
rather than recorded as measured. Hybrid retrieval is two settings for one
technique, which is why the pair above moves together and why the command warns
that two switches moved — see ADR-023's IR-394 divergence note.

`--user` is required and is part of what is measured: retrieval filters by
`Record.objects.visible_to(user)`, so a run reports what *that* user can
retrieve. An anonymous user can read nothing and would score zero on a working
stack. `manage.py seed_demo` creates `<role>@iris.test` logins.

Every run writes `docs/evaluation/runs/<timestamp>-<set>.json` holding its
configuration, both measures, per-question outcomes and provenance (git commit,
embedding space, the embedder and reranker actually used, and the question
set's SHA-256 as well as its path — a set is re-labelled while it is human work
in progress, so the path alone would reproduce the wrong run). That file is how
a figure in the thesis gets traced back to the run that produced it.

The command usually runs in the backend container, which has no git, so pass
the commit from the host or the results file records `unknown`:

```bash
docker compose exec -e IRIS_GIT_COMMIT="$(git describe --always --dirty)" backend     python manage.py eval_retrieval --questions ... --user iris-student@cit.edu
```

`--dirty` marks a run made from a modified tree, so it cannot pass for the
commit it started from. Run from the host with no variable set, the command asks
git itself.

## The technique switches

ADR-033 §5 puts six techniques behind six settings, each defaulting to today's
behaviour, and a default moves only on a run of this harness. The harness
therefore owns the configuration surface, and **every run records all six** at
the values it used — a results file that omits a switch cannot be compared with
a later one that moved it.

```bash
# What the switches are, and which of them exist in this deployment yet:
python manage.py eval_retrieval --list-techniques

# Move one for a run (once its ticket has landed it):
python manage.py eval_retrieval --questions ... --user iris-student@cit.edu     --technique fusion=on
```

| Technique | Setting | Lands with |
|---|---|---|
| `fusion` | `AI_RETRIEVAL_FUSION_ENABLED` | IR-395 |
| `keyword_retrieval` | `AI_KEYWORD_RETRIEVAL_ENABLED` | IR-395 |
| `relevance_cut_off` | `AI_RELEVANCE_MIN_SCORE` | IR-396 |
| `per_paper_cap` | `AI_MAX_PASSAGES_PER_RECORD` | IR-397 |
| `neighbour_joining` | `AI_JOIN_ADJACENT_PASSAGES` | IR-397 |
| `token_budget` | `AI_PASSAGE_TOKEN_BUDGET` | IR-397 |

**None of those settings exists yet.** A technique counts as built when its
setting is really present in `django.conf.settings`, never because the registry
in `apps/ai/evaluation/techniques.py` names it — so asking for one meanwhile is
**refused**, with the ticket that lands it. That refusal is the point of the
registry: a run measuring the baseline, under a results file claiming to have
measured fusion, is worse than no run at all. When a ticket names its setting
differently, one line in that file changes.

Moving two switches in one run is allowed and warned about loudly, because
"one change at a time" is a rule about runs that code cannot enforce — fusion
without keyword retrieval is one technique in two settings. That reading of
ADR-023 is written down as a divergence note in
[ADR-023](../adr/023-retrieval-quality-evaluation.md) and **awaits a human
decision**; the discipline holds by convention meanwhile.

A moved switch is spelled the same way in the results file as on the command
line (`fusion=on`, not `fusion=True`), so a configuration can be copied
straight out of a run file back into a command.

### Rules that come from the ADR, not from taste

- **Manual only, never CI.** A run embeds every question and reranks every
  candidate set. On a push trigger, the evaluation budget becomes a function of
  commit frequency.
- **One change at a time against a fixed baseline.** No combination matrix: with
  six switches that is a large grid of paid runs whose interactions a 20-paper
  corpus cannot resolve, and the output would be an unattributable "the stack
  got better".
- **Proxy numbers decide switches, never findings.** A number from
  `docs/corpus/` is an engineering gate. It is not evidence about CIT-U research
  and does not become so by having been acted on.
- **Read the delta against the question count.** With 20 questions, one question
  is 0.05 of the score. The comparison table prints that threshold; a delta
  below it moved nothing.

### Figure labels (IR-1125)

A Figure printed with no caption has no quote to match, so a label can name it by page and box instead: `{"record": "<title>", "page": 3, "region": {"left": 0.1, "top": 0.2, "right": 0.5, "bottom": 0.6}}`, in fractions of the page. It hits a passage whose box on that page overlaps it at IoU 0.5 or more, so a text chunk enclosing the figure does not count. A quote is optional beside a region and is still validated when given. Mark each figure question's `kind` as `figure-captioned` or `figure-uncaptioned`, so the report gives the two apart.

## What the reranker reads (IR-1125)

`reranker_reads` (`AI_RERANKER_READS`, default `fallback` since IR-1125's run; see the ADR-033 amendment) decides the text the reranker scores: `today` (shown text, blank passages dropped), `embedded` (arm A), `described` (arm B: shown text plus a Figure's description, labelled as AI-written) or `fallback` (arm C: embedded text only where shown text is blank). Readers see the shown text whichever it is.

`manage.py eval_reranker_input --help` lists its options: a text set, a figure set, the trial chunk set the figure papers live in, and a user.

Recall runs once per question and every arm reranks those same candidates; a rerank whose inputs repeat one already sent for that question is served from memory, so an arm identical to today costs nothing. The dry run checks labels and prints the token estimate. A paid run needs `--labels-reviewed-by NAME` and `--cost-per-million`, and refuses past `--max-cost-usd` (default 2). The decision rule is written into every run file. It has not been run against a database yet.

## Measuring the runtime's search (IR-1433)

ADR-079 §12 makes the AI runtime's search the target, because `eval_retrieval` drives the Django stack, which no reader uses since IR-957. `eval_runtime_retrieval` measures the search the agent's `search` tool runs: `ResearchTools.hybrid_search`, with the agent's default limit (10) and no filters. The owner chose this entry point on 2026-12-22, over a scripted full agent run.

Each question is one AI-runtime run. It is admitted under a reader grant for `--user`, and the worker's own code claims and executes it, so the search reads under the runtime login and that reader's grant exactly as it does for a reader. A `scope_record` question gets a Paper Chat grant for that paper. Once it has searched, the run ends `unavailable`, so no Turn is written, and its Conversation is deleted the way a reader deletes one. The run row stays, ended and with its question cleared, and the run counts against that reader's caps while it runs, so use an evaluation account and not a real reader's.

```bash
# Labels and the query-embedding cost. Builds no runtime, calls no vendor:
python manage.py eval_runtime_retrieval --questions ../docs/evaluation/proxy_record_scoped.json --dry-run
# A real run. Needs the runtime's RUNS_* settings, and the `ai` package importable from this checkout:
python manage.py eval_runtime_retrieval --questions ... --user iris-student@cit.edu --approved-by "A. Name"
```

- **Same measures, same file.** Scoring is `eval_retrieval`'s, and so are the run file (`schema: retrieval-run-2`, `*-runtime-<set>.json`) and `load_run_file`. The distractor share is not reported yet: it does not exist in `eval_retrieval` until IR-1431.
- **Per question:** `ranked` (the readable rows before selection, with rank, chunk id, record and page), `final` (what the tool hands the agent, each passage's rank, and whether it is a section mate), `ranks` and `signals` (keyword, semantic and rerank, each `ok`, `off`, `provider_gated` or the failure). A question whose signal failed is counted as `degraded`.
- **Runtime settings** sit in `config.runtime`: entry point, limits, the selection policy, the query-vector cache, the embedding and rerank models, and the runtime protocol and schema. Django's ADR-033 techniques are left out because they do not apply.
- **A paid run needs `--approved-by`.** When a Voyage key and the AGENT profile configure embedding or reranking, the command refuses until it is given a name, which goes into the run file. A keyword-only runtime needs none.
- **Region labels are refused:** runtime passages carry no regions.
- **What it does not measure:** the harness searches with the question as written, but the agent searches with a query the model writes. Its final set is what the tool returns: the agent may still leave out a result that does not fit its context (IR-732), and section mates can take the final set past 10. A keyword-only runtime reports `semantic: provider_gated`, which is a configuration, not `degraded`. Check `retrieval_modes` before reading the numbers as hybrid search.
- Verified 2026-12-22 with `--dry-run` on the dev database: `proxy_record_scoped`, 37/37 labels resolve, 414 query tokens. No real run yet.

## Measuring a chunking variant (IR-1051)

`--variant` measures a different chunker setup without touching the live
chunks. It builds a **trial chunk set** per record beside the active one, from
the stored extraction (nothing is re-read from a vendor). Readers, Ask IRIS,
the AI Overview and similarity never read a trial set: a database constraint
keeps it inactive, and only this command retrieves from it.

```bash
# What it would cost, then stop. No writes, no vendor call:
python manage.py eval_retrieval --questions ../docs/evaluation/proxy_starter.json --variant trail_off=::trail=off --dry-run

# The heading-trail test: on (the live set), off, and shuffled as a placebo:
python manage.py eval_retrieval --questions ../docs/evaluation/proxy_starter.json --user iris-student@cit.edu
python manage.py eval_retrieval --questions ../docs/evaluation/proxy_starter.json --user iris-student@cit.edu --variant trail_off=::trail=off
python manage.py eval_retrieval --questions ../docs/evaluation/proxy_starter.json --user iris-student@cit.edu --variant trail_shuffled=::trail=shuffled

# A target-size candidate:
python manage.py eval_retrieval --questions ... --user iris-student@cit.edu --variant t400=:structural:target_tokens=400

# Done:
python manage.py cleanup_trial_chunk_sets --all
```

A variant is `NAME=<extractor>:<strategy>:<options>`. A blank extractor or
strategy means "what production uses"; a named strategy applies to every paper,
including those production would chunk with `labeled-structure-v1`. Options are
comma-separated: `max_tokens`, `target_tokens`, `min_tokens`,
`context_path_max_tokens`, `merge_short_siblings`, `exclude_sections`
(`|`-separated) and `trail=on|off|shuffled`. A paper whose stored extraction is
from a different extractor is skipped and named; comparing extractors needs both
extractions stored, which IRIS does not do yet.

**Cost.** A trial chunk reuses any vector the same paper already has for the
same text, so a variant identical to the live set embeds nothing. Only new text
is sent, it goes through the same disclosure gate as indexing, and
`AI_EMBEDDING_TOKEN_CEILING` (or `--token-ceiling`) refuses a variant over it
before anything is written. A reused vector was computed with the live set's
neighbours as context, which is the same limit an incremental re-chunk has.

**Read the numbers with the trial sets present.** Trial vectors share the HNSW
index with the live ones and take part of its scan, so run the baseline while
the same trial sets are stored, and clean up afterwards. Every run file records
`provenance.chunking`: the variant, its extractor, strategy and options per
chunk set, and the tokenizer id. Runs without `--variant` record it too.

## Pointing the harness at the real eval set

Nothing in the code knows about `proxy_starter.json`. When the real
fifty-question set exists:

1. Put it at `docs/evaluation/citu_fifty.json`, same format, with
   `"tier": "corpus"` and `"corpus"` naming the real corpus.
2. Pass `--questions ../docs/evaluation/citu_fifty.json`. That is the whole
   change.
3. Results from it are **tier 2 — thesis evidence** (ADR-023). Keep them in
   `runs/` alongside the proxy runs; the `tier` field in each results file is
   what distinguishes them, so never copy a proxy number into a tier-2 table.

## Measuring the evidence detector (IR-464)

A **separate instrument and a separate command**, and the distinction is load
bearing (ADR-035 §10): this one supplies every accuracy number about the
evidence decision, and IR-466's production shadowing supplies operational
figures only and carries no ground truth, because nobody labelled real reader
questions. Reading an accuracy number off the shadow pilot is a category error.

```bash
cd backend
python manage.py eval_evidence --questions ../docs/evaluation/proxy_starter.json
```

By default it **costs nothing**: no model call, no vendor call, no database
read, and no `--user`, because nothing here is filtered by visibility. It
creates no `Conversation`, no `Turn` and no shadow row, and the results file
carries a `model` key that is explicitly `null`.

### `--model-decision` (IR-465)

```bash
python manage.py eval_evidence --questions ../docs/evaluation/proxy_starter.json --model-decision
```

Puts each annotated question to the `answer` model as **one tool-offering call**
(the no-parameter `search_corpus` tool, ADR-035 §2) and fills the `model`
section beside the detector's. **It calls the vendor and spends credits**, so it
is manual and never CI; it refuses when no model is configured rather than
scoring a column of fallbacks. It still creates no `Conversation`, `Turn` or
shadow row, and the tool call is read as a route signal and never executed.

The section reports, apart from the detector's numbers: the model alone (over-
and missed searches), the model alone over the calls where it actually ruled
(fallbacks excluded, like the spike's "parsed accuracy"), the **union**
(ADR-035 §3 — a question is a union miss only when neither half asked for
evidence), detector/model agreement in all four cells, every reason code with a
count, anomalies, latency and token totals. Every fallback — empty completion,
several calls, text beside a call, an unknown tool, a malformed argument
payload, a timeout, a rate limit, any other vendor failure — routes to evidence
with its own code. A model-supplied argument is never read; its presence is an
`arguments_supplied` anomaly. A hypothetical direct answer is **measured for
length and discarded**: the file and the console carry a count and a character
total, never the text.

Read it with the spike's caveats: 44-ish synthetic questions and one labeller
make a single question worth several points, and decisions flip between runs, so
one run is not a measurement.

What it reports, per lane (`raw`, `resolved`, `combined`):

- **Over-fires and misses per reason code.** An over-fire is a rule firing on a
  question annotated `evidence_required: none`; it costs one retrieval.
- **`silent on required` per rule, which is not a detector miss.**
  `sourcing_demand` not firing on a question about a paper is the rule working.
  Only the combined lane can miss, and that column says which rule would have
  caught it.
- **Coverage** — how many questions in the set carry an annotation at all, and
  how many carry a Resolved form.
- **Institutional questions separately**, because a miss there is the dangerous
  direction (ADR-027 §4, dormant rather than satisfied per ADR-035 §9).
- **Categories with fewer than `--min-examples` labelled questions as
  INCONCLUSIVE.** With two questions in a category, one question is fifty
  points, and the figure is not a measurement.

Provenance in every results file: the git commit, the question-set path and
SHA-256, `AI_EVIDENCE_DECISION`, and a **digest of the complete active rule
set** — all five rules including the generic English terms, so changing one word
changes the digest. Written to `runs/<stamp>-evidence-<set>.json`.

**Nothing consumes a verdict.** The detector is not wired into the answer path:
production routing is out of ADR-035's scope (§11), and ADR-035 is Proposed, not
accepted.

### What the current proxy set can and cannot say

Run 2026-10-06 over `proxy_starter.json`: **10 of 62 questions carry an evidence
annotation.** Raw 9/10, Resolved 3/4, combined 10/10 — and **every category is
inconclusive**, because each holds two questions. The combined figure is a
demonstration that the OR rule works on ten questions, not a measurement of the
detector. Labelling more questions in each category is what turns it into one.

## Scoring the decision chain (IR-486)

```bash
cd backend
python manage.py eval_evidence --questions ../docs/evaluation/proxy_starter.json --chain   --from-run jev=../docs/evaluation/runs/<jev-run>.json --from-run label=<label-run>.json   --from-run tool=<tool-run>.json --search-cutoff 0.5 --direct-cutoff 0.2
python manage.py eval_evidence --questions <set.json> --chain --live jev,label --repeats 3   --ablate-resolved --search-cutoff 0.5 --direct-cutoff 0.2      # spends credits
```

Scores the chain IR-484 proposes (rules, detector, Jev, an LLM label confirming
every direct candidate, the LLM alone when Jev fails) beside the single-decider
arms, on the same questions. Stored replay calls no model and no vendor.

- **Replicates.** Each `--from-run` file, or each `--repeats` pass, is one
  replicate. Misses are reported **stable** (every pooled replicate) or **flaky**.
- **Bands.** `--search-cutoff` and `--direct-cutoff` are required and the tool
  picks neither. Between them is *uncertain* and searches; equal cutoffs leave
  no uncertain band. The report also draws the single-cutoff curve.
- **Pooling.** A replicate over 5% fallbacks is reported alone, left out of every
  pooled figure. The forced-Jev-failure arm is a simulation: its fallback rate
  is not the vendor's.
- **Ablations.** The detector on the raw question versus raw and Resolved is
  always recorded. `--ablate-resolved` (live only) also withholds the Resolved
  question from the deciders. `--resolver-label` names the resolver behind a
  set's Resolved questions, so two sets resolved by different models compare by
  label; the tool does not run a resolver itself.
- **File.** `runs/<stamp>-chain-<set>.json`, instrument `curated-chain`. The name
  deliberately has no `-evidence-`, so `report_evidence_pilot` does not read it.

## Reporting the pilot (IR-467)

```bash
cd backend
python manage.py report_evidence_pilot                      # exploratory, all curated runs in docs/evaluation/runs
python manage.py report_evidence_pilot --plan ../docs/evaluation/evidence_pilot_plan.json --stage confirmatory
```

Writes `runs/<stamp>-evidence-pilot-<stage>.json` and `.md`. Calls no model and
no vendor; reads `eval_evidence` result files and the shadow rows; reads no
question text and no Turn id. Two sections, never blended:

- **Curated (ground truth).** Per-lane over-fires and misses, per-rule for the
  raw and Resolved lanes separately, categories (under `min_examples` is
  INCONCLUSIVE and its accuracy is withheld), and, only if the run used
  `--model-decision`, route accuracy, failure rate, union and detector/model
  agreement. Each file is listed on its own; runs are never pooled.
- **Shadow (no ground truth, no accuracy).** Eligible, completed and a missing
  total broken into skipped, failed, unfinished and the two no-row tallies;
  reclaimed, fenced and mismatched as overlays (not subtracted); decision-call
  and created-to-finished latency; breaker and capacity skips; provider
  failures. Eligible = rows + `record_failed` + `turn_deleted` tallies;
  `enqueue_failed` is shown, not added. With `--since`/`--until` the tallies
  (which carry no timestamp) are left out and the report says so.

A field a run file did not record prints as `not recorded`. An unreachable
database prints as **unavailable**, which is not the same as zero traffic. The
body holds no wall-clock time, so the same inputs give the same bytes.

**The sample plan** (`--plan`, JSON) is written by a person; nothing is
defaulted. `{"stages": {"exploratory": {...}, "confirmatory": {...}}}`.
Required: exploratory `declared_at`, `purpose`; confirmatory `declared_at`,
`sample_rate`, `target_decisions`, `coverage_floor`,
`min_examples_per_category`. `--stage confirmatory` refuses unless the
confirmatory plan is complete, and excludes (and counts) shadow rows created
before its `declared_at`, so a confirmatory figure cannot come from data seen
before the plan. The 200 decisions that circulated during design is an
exploratory planning estimate with no statistical basis and is not used.

## Clearing the proxy corpus (IR-815, IR-882)

Every paper starts embargoed and the disclosure gate refuses it until it is
released (ADR-052 as amended 2026-11-04), and a loaded test paper has no Adviser
to release it. These steps release test papers only: a CIT-U paper is released by
its Adviser or RDCO. Both commands refuse
with `DEBUG` off, and `--force` doesn't change that. `load_corpus` also refuses
`--clear-for-ai` with `--origin institutional`, and `mark_corpus_cleared` leaves
such a paper embargoed and names it. Neither can recognise a real paper whose origin
was never declared, so don't point them at one.

**A database that already holds the proxy papers**, once:

```bash
python manage.py migrate
python manage.py mark_corpus_cleared --dry-run   # how many; with none, it says whose papers are waiting
python manage.py mark_corpus_cleared             # --owner-email if loaded under another account
python manage.py backfill_embeddings --dry-run   # what any missing vectors would cost
python manage.py backfill_embeddings             # only if that shows some; spends Voyage credits
```

Marking sends nothing to anyone, never releases a draft, and never overrides a
date someone set. A paper that
already has both vectors needs no backfill, and the dry run counts nothing for it.
An AI Overview someone opened before marking stays `unavailable` until it's
retried.

**Loading papers fresh**, releasing them as they load:

```bash
python manage.py load_corpus <dir> --origin imported_reference --clear-for-ai --dry-run
python manage.py load_corpus <dir> --origin imported_reference --clear-for-ai
# Once the workers have extracted and chunked them:
python manage.py backfill_embeddings --dry-run
python manage.py backfill_embeddings
```

After chunking, the worker embeds each paper's chunks, which **spends Voyage
credits**, and queues its AI Overview, which **spends model credits** if
`LLM_SUMMARY_MODEL` is set. Retrieval still can't find the paper until the backfill
adds its title-and-abstract vector, because that's what its first stage ranks. A
paper the load finds already there is skipped, so mark those with the first set of
steps.

**`seed_demo`** releases its own papers, except the two it keeps embargoed. On a
database seeded earlier, run it again.

Run files from before this have `"disclosure_bypass": true` in their provenance:
they measured the same papers with the gate stepped around, through IR-317's
bypass, now deleted. Later files don't have the key.

## The graded question set (IR-1430)

ADR-079's single question set, with graded passages, reference answers and a
held-out part, is described in [`graded/README.md`](graded/README.md).
`proxy_starter.json` and `answer-quality-v2` are unchanged by it.

## Pooling and the distractor share (IR-1431)

A configuration that finds a correct passage nobody labelled is marked down for
it. Pooling fixes that after a comparison (ADR-079 §7, Proposed):

1. Run every configuration on the graded set. A Django run now records its top-k
   and final passages by chunk id (`ranked` and `final` on each question), as the
   runtime harness already did. A run file written before this has none, and
   pooling refuses it.
2. `eval_pooling` collects every passage in any compared configuration's top 10
   that no label of its question covers. A label of any grade covers a passage,
   so a passage graded 0 is not asked again. Questions that carry no passages
   (general knowledge, off-corpus, ambiguous, follow-up after a direct answer)
   are not pooled.
3. Two models of different families grade each passage 0, 1 or 2 (§6, the same
   rule as the label check). **Agreed grades** join the set as a **new version**;
   a **disagreement** keeps the passage unlabelled and is listed. A grade of 0 is
   kept, since it is what makes a distractor known.
4. A pooled passage gets a quote cut from its chunk that names it and none of the
   text overlapping the neighbouring chunks, and carries `"pooled": true`. A
   chunk with no such quote is left out and counted.
5. **No question changes part.** The new version keeps every question's
   `development` or `held_out` as it was. A pooled passage that would sit in both
   parts is withheld, so held-out membership never depends on what pooling found.

```bash
# Free dry run: passages to grade, calls and worst-case cost. Sends nothing.
python manage.py eval_pooling --set ../docs/evaluation/graded/graded-v1.json \
  --run RUN_A.json --run RUN_B.json --reader student@cit.edu \
  --checker google/gemini-3.8-flash --checker qwen/qwen4-max \
  --answer-model openai/gpt-6-luna:floor \
  --prices ../docs/evaluation/graded/label-check-prices.json
# Paid: the owner approves the estimate id first; needs EVAL_LABEL_CHECK_API_KEY,
# a key with its own vendor-side limit. It stops at the approved call count.
python manage.py eval_pooling ...same... --approve ESTIMATE_ID --record POOL.json
# Free: write the new set version, then validate it and write its lock.
python manage.py eval_pooling --set graded-v1.json --apply-pool POOL.json --out graded-v1.2.json
```

`--resume POOL.json` grades only the calls not yet made. Only passages of papers
`--reader` can read are sent.

### The distractor share

The **distractor share** is the grade-0 part of the final set: irrelevant passages
among those given to the model. It is a diagnostic beside final-set recall (§2).

```bash
python manage.py eval_pooling --set graded-v1.2.json --run RUN_A.json --reader student@cit.edu --distractor
```

It prints one line per configuration. The share is grade-0 passages over graded
passages given, counted over all passages (micro); a passage no label covers or
that a run cannot name (a section's added passage has no rank) is counted apart and
left out of the denominator. Labels are AI-checked, not human-checked, and every
line says so. `eval_retrieval` itself does not load graded sets yet, so the share
is reported by this command, not inside a run file.

**Not run on a vendor.** Tests use scripted graders; no pooling has been paid for.

## Ragas, the second answer grader: sizing (IR-1427)

ADR-079 §3 makes Ragas a second grader that must also pass an answer. Before
`eval_ragas` (IR-1428) spends anything, IR-1427 measured Ragas offline on the
stored IR-956 run. Findings: [spikes/ir1427-ragas-findings.md](spikes/ir1427-ragas-findings.md).

- **6 model calls per case**: 2 for faithfulness, 4 for factual correctness.
  About 5,900 input and 680 output tokens per case.
- **Expected cost**: $0.12 to $1.39 per 100 cases, depending on the grader model.
- **The call cap counts requests, not logical calls**, so SDK retries and
  instructor's reasks count too. `apps/ai/evaluation/ragas_calls.py` holds the
  meter, the cap and the worst-case cost formula.
- **Factual correctness needs real reference answers.** `answer-quality-v2`
  holds only a title and a quoted fragment per question.

Ragas installs only from `backend/requirements/evaluation.txt` (ADR-079 §13),
never in an image. Its tests skip without it, so the CI job `Ragas tests
(evaluation.txt)` installs it and fails if any of them is skipped (IR-1435):

```
pip install -r requirements/evaluation.txt
```

## Ragas scoring: `eval_ragas` (IR-1428)

`manage.py eval_ragas` scores a stored answer-quality run with Ragas. It
collects no answers and reads no database. ADR-079 §3 makes Ragas a second
required grader; this command reports Ragas's half, and IR-1432 combines the two.

1. **Freeze a lock** (ADR-079 §4). The pass marks are chosen on the
   development part and frozen with the Ragas version, metric settings, grader
   model (`RAGAS_MODEL`) and a digest of Ragas's prompts:

   ```
   python manage.py eval_ragas --write-lock L.json --pass-mark faithfulness=0.8 --pass-mark factual_correctness=0.5
   ```

   `--diagnostic context_recall` adds a diagnostic that decides nothing.
   Rewriting an existing lock with other values is refused.
2. **Dry run.** Prints the cases, each skip and its reason, expected calls and
   tokens (from IR-1427's measurements) and the worst-case cost. Sends nothing:

   ```
   python manage.py eval_ragas --from-run RUN.json --set S.json --lock L.json --dry-run --usd-per-m-in 0.13 --usd-per-m-out 0.59
   ```
3. **Paid run**, only once the owner approves the estimate (ADR-079 §5):
   replace `--dry-run` with `--call-cap N`, keeping the same prices. The cap must
   lie between the estimate's expected calls and its worst-case requests. It
   counts every vendor request, retries included, and the run stops there. The
   report records the cap and the estimate.

What it checks before sending anything:

- the run's `data_policy` is `proxy-corpus` or `proxy-corpus-vendor-no-training`, exactly;
- `--set` is the set the run was collected on (by digest);
- the lock matches the installed Ragas, `RAGAS_MODEL` and Ragas's prompts;
- the Ragas grader shares a vendor family with neither the answering model nor
  IRIS's grader (§8);
- `RAGAS_API_KEY` is set and is not `LLM_API_KEY`'s value.

It scores faithfulness and factual correctness (f1) on the last question of each
answered case. Contexts are only the cited passages the case's reader could read.
Refusals, counts, listings, failed rows and cases with no readable citation are
skipped and named. A case passes Ragas when every metric meets its frozen mark; a
metric that fails or returns no score is not a pass, and those cases stay in
every pass rate's denominator; the report lists them. It writes
`runs/<stamp>-ragas-<run id>.json` and `.md`, per family and overall.

On `answer-quality-v2`, factual correctness compares answers with a title and a
quoted fragment, not a reference answer, so it measures little there (IR-1427).
Verified 2026-12-22: the dry run on the IR-956 run `a18a1698` reports 70 cases,
38 skipped, 420 calls expected and $1.51 worst case at DeepSeek's listed price.
No paid run has been made.

## Grader agreement and the headline check: `eval_grader_agreement` (IR-1429)

`manage.py eval_grader_agreement` answers two questions from stored run files.
It reads no database and calls no vendor, so it costs nothing.

1. **Do the two graders agree?** (ADR-079 §3) For each case both graders
   scored, it pairs IRIS's citation support with Ragas faithfulness, and IRIS's
   correctness with Ragas factual correctness. Per pair it reports Spearman ρ
   with a bootstrap 95% CI, Cohen's κ at the pass marks, the agreement rate per
   family, and every disagreement by case and family. Cases one grader left
   unscored are named with the reason, never counted.
2. **Is final-set recall the right retrieval headline?** (ADR-079 §11) Given a
   retrieval run with ranks (IR-1424), it pairs each question's answer
   correctness with its final-set recall and with its nDCG@10, and reports both
   Spearman correlations, their difference, and a bootstrap CI for each. It
   does this twice: with IRIS's correctness and with Ragas's (Ragas's covers
   only the cases it scored, so the two are not compared). The verdict, judged
   on IRIS's correctness, follows §10's rule that a difference counts only when
   its CI excludes zero: **holds** (final-set recall measurably closer),
   **does not hold** (nDCG@10 measurably closer, so §1 is revisited),
   **stands but is not confirmed** (the CI includes zero), or **cannot be
   judged** (a correlation is undefined).

```
python manage.py eval_grader_agreement --from-run RUN.json --ragas RAGAS.json \
    --part development \
    --retrieval RETRIEVAL.json [--retrieval-config with-reranking]
```

- `RUN.json` is an answer-quality run; `RAGAS.json` is `eval_ragas`'s report
  on that exact file (checked by run id and file digest). The run must be
  proxy-corpus and the Ragas lock intact.
- Pass marks are the frozen ones: Ragas's from its lock, IRIS's from IR-1432's
  two-grader verdict (`two_graders.IRIS_PASS`: grade "correct", and every claim
  supported). As there, an answer with no claims to check counts as unsupported,
  and an answer IRIS's grader never graded is left out and named.
- The retrieval run must rank to 10 and be on the answer run's set (by set name);
  questions are paired by id. It is a separate run, so its final set is not the
  one the answering model saw, and its nDCG uses binary gain. The report says both.
- `--part development|held_out` is required and printed in the report's title.
- Without `--retrieval` it reports agreement only and says the check did not run.
- Bootstrap: `--resamples` (2000) and `--seed` (0), both recorded.

It writes `runs/<stamp>-agreement-<run id>.json` and `.md`. Every report states
that labels are AI-checked, not human-checked, that proxy results are never
findings about CIT-U research, and that earlier verdicts (IR-955's) are not
reopened.

**No real report yet.** It needs an answer-quality run on `graded-v1`, its
Ragas run and a runtime retrieval run on the same questions. Collecting those
is IR-1434, which this command reuses rather than paying twice. Tested on
hand-built run files only.

## Answers on the graded set: `eval_graded_answers` (IR-1434)

`eval_answer_quality` is built for IR-956's twelve families, two readers and a
stored Django arm, so it cannot read graded-v1. `eval_graded_answers` turns one
part of graded-v1 into answer cases instead: each kind is a family, one reader
asks every case, a follow-up asks its history first, and only grade-2 passages
count as expected citations. The run file it will write has the shape
`eval_ragas` and `eval_grader_agreement` already read.

IRIS's grader uses **aq-rubric-2**: aq-rubric-1 plus the `clarify` outcome. An
answer to an ambiguous question is correct when it asks what the reader means,
and it has no support figure, like a refusal. Ragas skips those cases.

```
# write one part as the answer set eval_ragas --set reads
python manage.py eval_graded_answers --set ../docs/evaluation/graded/graded-v1.json \
    --graded-lock ../docs/evaluation/graded/graded-v1.lock.json --part development \
    --write-answer-set <dev.answers.json>
# price a part; sends nothing
python manage.py eval_graded_answers --set ... --graded-lock ... --part development --dry-run \
    --costs-from ../docs/evaluation/runs/20261117-012511-IR-956-answer-quality-a18a1698.json \
    --grader-usd-per-m-in 0.1 --grader-usd-per-m-out 0.5 --run-ceiling-usd 0.35
```

`graded-v1.answers.lock.json` freezes both parts, aq-rubric-2 and the grader
`anthropic/claude-haiku-5.5`. The answering model is `openai/gpt-6-luna` and the
Ragas grader is to be a Google Gemini model, so the three families differ (ADR-079 §8).

Dry run, 2026-12-22 (answers priced from run a18a1698's 127 costed turns, grader
at $0.1/$0.5 per M tokens, run ceiling $0.35):

| Part | Cases | Turns | Answers expected | Answers high | Grading | Admission ceiling |
|---|---|---|---|---|---|---|
| development | 275 (251 answer, 12 clarify, 12 refuse) | 301 | $0.85 | $5.83 | $0.39 | $297.85 |
| held_out | 181 (165 answer, 8 clarify, 8 refuse) | 199 | $0.57 | $3.85 | $0.25 | $196.35 |

"High" prices every turn at the dearest past case's cost per turn. Grading
assumes 4,000 input and 2,000 output tokens a call; nothing caps the input. The ceiling is admission's
own bound, every turn and grading attempt (one retry each) at the run ceiling,
not a forecast. It was first printed without the retry ($201.60 and $133.00).
Ragas is priced after collection by `eval_ragas --dry-run`.

The paid path collects one part with the runtime agent as one reader, every
turn and grading call through enforced admission, and writes
`runs/<stamp>-IR-1434-graded-answers-<part>-<id>.json` with its Markdown report
(per kind, no verdict: ADR-079 §3 needs Ragas too). `--rescore RUN` grades what
a run left ungraded and keeps the run's data policy. A run saves each case to a
`.checkpoint.json` as it lands; `--run --resume CHECKPOINT` continues it under the
same run id, collecting again only the cases that never reached the runtime (an
engine failure is kept). `--preflight` makes every check, including one reader
request through the runtime that must come back 404, and sends nothing to a model. Both refuse an answering model and IRIS grader from one
vendor family (ADR-079 §8), and a reader who can read papers beyond the corpus.

```
python manage.py eval_graded_answers --set ... --graded-lock ... --part development \
    --lock ../docs/evaluation/graded/graded-v1.answers.lock.json \
    --grader-model anthropic/claude-haiku-5.5 --reader <EMAIL> \
    --runtime-gateway <URL> --runtime-model openai/gpt-6-luna --preflight   # then --run
```

The development part ran on 2026-12-23 (run `fb857713`). Its first estimate was too
high for grading: a grading call used 1,902 input and 481 output tokens on average,
not 4,000 and 2,000. Repriced from that run, nothing sent:

| Held-out part (181 cases, 199 turns) | Expected | High |
|---|---|---|
| Answers, at IRIS's ledger price | $0.81 | $6.97 |
| Grading | $0.08 | |

OpenRouter billed the development run about $0.72 in all, while IRIS's ledger charged
its answers $1.15 and its grading $0.12, so the bill should land below this table
(about $0.48 in proportion to turns).

### The second grader on graded-v1

`graded/graded-v1.ragas-development.lock.json` freezes Ragas 0.4.4 and the grader
`google/gemini-3.1-flash-lite` (OpenRouter, $0.25 / $1.50 per M tokens, read
2026-12-23). Its pass marks (faithfulness 0.8, factual correctness 0.5) are
**provisional**: ADR-079 §4 has them chosen on the development scores. Flash Lite
models reason minimally by default, so reasoning does not use up the lock's
2,048-token reply limit. Newer `gemini-3.5-flash-lite` costs more and its Vertex
endpoint does not take the low temperature Ragas sends.

1. Write the part's answer set (`--write-answer-set`), then price and run
   `eval_ragas --from-run RUN --set <dev.answers.json> --lock <the lock>`. Dry run on
   `fb857713`: 218 cases, 57 skipped (12 refusals, 12 clarifying questions, 7 with no
   answer, 26 with no citation), 1,308 calls, $0.52 expected, $10.97 worst case. The
   run on 2026-12-23 billed $0.66.
2. Choose the pass marks from those scores, write them to a **new** lock file, and
   apply them for free: `eval_ragas --rejudge RAGAS.json --lock NEW.json`. Only the
   marks may differ, and held-out scores are never rejudged.
3. Combine both graders, for free:

   ```
   python manage.py eval_graded_answers --set ... --graded-lock ... --part development \
       --lock ../docs/evaluation/graded/graded-v1.answers.lock.json \
       --grader-model anthropic/claude-haiku-5.5 --two-grader RUN.json --ragas RAGAS.json
   ```

It writes `runs/<stamp>-two-grader-<part>-<id>.json` and `.md`: each grader's rate and
the combined one per kind, and every disagreement by case. It gives **no verdict**: one
engine was graded, and ADR-079 §10 judges a change against a baseline.

24 development and 16 held-out questions (`general-knowledge`, `follow-up-after-direct`)
expect an answer but no passage. Ragas skips an answer with no citation, so today each
counts as a fail. The report shows the figures with and without them; which one leads is
the owner's decision.

**Do not read Ragas factual correctness as accuracy here (2026-12-23).** On `fb857713`
it passes 32% of the cases IRIS's grader passes 93% of, and scores plainly right
answers 0. The likely cause is that this set's reference answers are short fragments,
judged without their question. No pass mark repairs it, so change the measure before
paying for held-out Ragas scores. Details: `docs/testing/traceability/IR-1434.md`.

## What blocks a real number today

- **The corpus has no Voyage vectors.** Every vector observed so far came from
  the deterministic fake. Indexing is `manage.py backfill_embeddings` (measured
  on the dev database: 26 records, 1,236 chunks, ~381,073 tokens; a proxy number that decides
  engineering and is never cited as a finding about CIT-U research, per ADR-023).
- **The disclosure gate refuses a paper nobody has released** (ADR-052), so
  until they're marked the final set is empty and final-set recall is 0. See
  [Clearing the proxy corpus](#clearing-the-proxy-corpus-ir-815). The command
  warns when it sees this.
- **Passage selection does not exist yet** (IR-397), so final-set recall today
  differs from recall@10 only by the gate and the source cap. The number is
  reported anyway: the seam it measures is `apps/ai/answers/selection.py`, and
  IR-396/IR-397 land inside it.
