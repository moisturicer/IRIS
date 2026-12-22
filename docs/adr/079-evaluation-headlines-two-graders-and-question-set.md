# ADR-079: Evaluation reports two headlines, uses two graders and one graded question set

## Status

**Proposed** — 2026-12-21 ([IR-1423](https://citiris.atlassian.net/browse/IR-1423), under the spec [IR-1422](https://citiris.atlassian.net/browse/IR-1422)). Decisions by Jive Tyler I. Revalde in a design session on 2026-12-21. An AI assistant wrote them down; an AI does not accept an ADR. Accepted when its PR merges with a reviewer's approval.

**Amendment approved — 2026-12-23 (IR-1434):** IRIS's grader alone decides whether an answer passes, and Ragas is dropped. It replaces §3 and §4 and changes §5, §8 and §13; where the text below differs, the amendment stands. The rest of this ADR is still Proposed. See [the amendment](#amendment--2026-12-23-ir-1434-iriss-grader-decides-alone-and-ragas-is-dropped).

**Supersedes, in part, [ADR-023](023-retrieval-quality-evaluation.md):**

- §Decision, "The metric is recall@10 over a labelled question set", and §Amendment IR-391, "Recall@10 stays the retrieval figure": the retrieval headline becomes final-set recall (§1).
- §Amendment IR-391, labels as yes/no matches: a label carries a relevance grade (§6).

**Amends:**

- [ADR-049](049-dedicated-ai-runtime-and-local-research.md) §Amendment IR-955/IR-956, §24–§25, **for runs after this ADR is accepted**: a second, independent grader must also pass an answer (§3), and the bar is judged on the held-out part with paired tests (§10). Earlier verdicts, IR-955's included, are not reopened.
- [ADR-041](041-shared-provider-admission.md): offline evaluation tools that read only the proxy corpus may run outside provider admission, under the limits in §5.

**Unchanged:**

- ADR-023's two tiers. A proxy-corpus number is never a finding about CIT-U research.
- ADR-023's label shape: a Record, a page and a quote, never a chunk id.
- ADR-023 §IR-454's correct-refusal and false-refusal measures.
- ADR-049's zero-access-leak rule, and the grader seeing only what the reader could read.

## Context

Retrieval evaluation reports recall@10 and final-set recall (ADR-023). Answer evaluation reports correctness and citation support from one pinned model grader (ADR-049, IR-956). Measured on `main` at `60619832`:

| Gap | Evidence |
|---|---|
| **Position is not recorded** | A run stores how many labels were hit, not where. No rank-aware measure can be computed for any run |
| **Comparisons carry no test** | Fusion on and off both read recall@10 0.733 on the corpus questions, hiding 2 gains and 2 losses. Reranking's +0.164 is real (paired permutation p ≈ 0.001, bootstrap 95% CI 0.075–0.26), but no report says so |
| **The answer grader is unchecked** | The agent's 82.4% correct rests on one model's grading, which nothing compares against |
| **The question sets are thin** | `proxy_starter` has 129 questions; 89 carry a label and 84 of those carry exactly one. Most kinds have 10 questions, so one question moves a kind's score by 10 points |
| **Some labels are stale** | Six labels (q40, q41, q44, q45, q48, q51) name papers by outdated short titles and score 0 whatever retrieval does |
| **Search and answer use different questions** | 129 retrieval questions and 108 answer cases, so a wrong answer cannot be traced to a search miss |
| **The measured stack serves no reader** | `eval_retrieval` drives the Django stack, which no reader uses since IR-957 |

Which retrieval number to lead with was checked against the literature. Trappolini et al. (EACL 2026) found that nDCG, MRR and MAP predict a RAG system's answer accuracy poorly. Those measures assume a person reading top-down, while a model reads every passage it is given at once. In their experiments, simply removing the position discount predicted answer accuracy almost as well as their best measure. Irrelevant passages handed to the model also lowered accuracy.

## Decision

1. **Two headlines.**
   - **Final-set recall** for retrieval: of the passages a question needs, the share among those actually given to the model.
   - **Answer correctness** for answers.

   Every run file already records final-set recall, so history is kept.
2. **Diagnostics beside the headlines, never instead of them:**
   - nDCG@10, MRR@10, hit@10 and recall@10, computed from each label's recorded rank;
   - the **distractor share**: irrelevant passages among those given to the model, known from pooling (§7);
   - correct and false refusals, as ADR-023 §IR-454 defines them.
3. **Two graders must both pass an answer.** IRIS's own grader and Ragas grade each case independently, and a case passes only when both pass it. Ragas's faithfulness pairs with IRIS's citation support, and its factual correctness pairs with IRIS's correctness. Disagreements are listed by case.
4. **Ragas pass marks are frozen before any held-out run.** Ragas returns a score from 0 to 1. Each pass mark is chosen on the development part, written into a Ragas lock file along with the Ragas version, metric names, grader model and prompt digest, and never changed after held-out results are seen. A different lock refuses to score.
5. **Ragas runs outside provider admission, with its own limits.** It reads only stored answer-quality runs on the proxy corpus, so no CIT-U research leaves IRIS. Cost is limited three ways:
   - its own vendor API key, carrying a spending limit the vendor enforces;
   - the command stops itself at the call count the approved estimate allowed;
   - a dry run prints cases, expected calls and worst-case cost, and nothing paid runs until the owner approves that estimate.

   The same rule covers AI label checking (§6) and pooling (§7).
6. **Relevance is graded, and labels are checked by AI.**
   - Grades: 2 directly answers, 1 partly helps, 0 not relevant. Existing yes/no labels count as 2.
   - An AI may write and check labels; no person is required.
   - Two models from different families check each label, and a label is kept only when both agree. Disagreements are listed.
   - Every report states "labels AI-checked, not human-checked".
7. **Pooling finds labels nobody wrote.** After each comparison run, every passage in any compared configuration's top 10 that has no label is graded under §6's two-model rule. The new grades join the answer key.
8. **Independent models.** The answering model, IRIS's grader and the Ragas grader each come from a different model family. The label checkers in §6 also differ from the answering model.
9. **One new graded question set.**
   - **Shape.** Every question carries its graded passages, a reference answer and its expected outcome (answer, refuse, or clarify when the question is too vague to answer; clarify added 2026-12-22 by Jive Tyler I. Revalde, IR-1434, because graded-v1 kept `proxy_starter`'s ambiguous kind). Search and answer scores therefore come from the same questions.
   - **Size.** At least 200 questions with labelled passages, and at least 20 per kind.
   - **Kinds.** The existing kinds, plus tables and numbers, figures, questions needing several passages, misspelled questions, and Taglish or Filipino questions.
   - **Writing rules.** An AI writes questions from the papers. At least a third of each kind share no content word with their passage, so keyword search is not flattered. A question taken from `proxy_starter` or `answer-quality-v2` is labelled again under §6.
   - **Split.** 60% development, used freely while tuning. 40% held out, run only to decide something. Each part is locked by a SHA-256 digest.
   - **Old sets.** `proxy_starter` and `answer-quality-v2` stay frozen as they are. Their scores are never compared head to head with the new set's.
   - **Corpus.** Proxy only. The format admits real CIT-U papers once ADR-023's second tier is possible.
10. **A change is better only when the test says so.** On the held-out part, a change counts as an improvement only when both of these hold, with every per-question win and loss listed:
    - the paired permutation (randomization) test gives p < 0.05;
    - the bootstrap 95% confidence interval of the mean difference excludes zero.

    Headline proportions carry a Wilson interval.
11. **The headline choice is checked on IRIS's papers.** Every run that scores search and answers together reports how closely final-set recall tracks answer correctness, question by question (Spearman), with the same figure for nDCG@10. If nDCG@10 tracks correctness better on IRIS's papers, §1 is revisited.
12. **The runtime agent's search is the target.** A retrieval harness for the runtime is built. Until it exists, `eval_retrieval` on the Django stack is used only to develop and check the scoring code, and decides nothing about the runtime.
13. **Evaluation libraries stay out of production.** ranx and Ragas are installed only from an optional `backend/requirements/evaluation.txt`, never `base.txt`, `production.txt` or a Docker image. Tests that need them skip when they are absent. Rank measures are computed in IRIS's own code, and ranx checks them in tests and runs the significance tests.

## Alternatives Considered

**nDCG@10 as the retrieval headline.** It rewards putting the right passage near the top and is the standard in BEIR and MTEB. Rejected as the headline: IRIS gives the model a fixed set of passages, and the evidence above says order within that set barely changes the answer. Kept as a diagnostic, and §11 re-tests the choice on IRIS's own papers.

**Keep recall@10 as the headline.** It gives continuity with every earlier report. Rejected: positions 9 and 10 never reach the model, so it credits passages that cannot help. Final-set recall gives the same continuity, since every run already records it.

**Ragas as a second opinion only.** Cheaper, and consistent with ADR-023's caution about model graders. Rejected by the owner: a second grader that cannot change the verdict leaves one model's bias carrying it alone.

**Ragas replaces IRIS's grader.** One recognised tool. Rejected: IRIS's grader already checks claims against the exact passage each one cites, which Ragas does not.

**Route Ragas through provider admission.** That would need an adapter Ragas accepts as its vendor client, which forwards every call, retries included, through the admission ledger. Rejected: the data risk admission guards against does not arise on the proxy corpus, and a vendor-enforced key limit plus a call count cap the cost without the adapter. The cost of this choice is that Ragas spend is missing from IRIS's campaign report.

**A named person confirms every label, with a double-labelled sample.** The strongest answer key. Rejected by the owner for its cost in people's time. §6's two-model agreement and the stated caveat are the mitigation. UMBRELA (Upadhyay et al. 2024) found that model relevance labels rank search systems nearly as human TREC labels do.

**Fixed Ragas pass marks written into this ADR.** Simple, but any number chosen now would be a guess. Rejected for §4.

**Keep extending `proxy_starter`.** It needs no new format. Rejected: it carries no reference answers or grades, and changing a frozen set breaks comparison with its own history.

## Decision Rationale

Each part closes one gap in the table above:

- Final-set recall measures what the model actually receives.
- Two graders stop one model's bias from deciding a verdict alone.
- Grades and pooling make the answer key fuller and finer.
- One shared set ties search misses to wrong answers.
- The held-out part and paired tests separate real gains from luck.

§11 keeps the headline choice honest. It came from general benchmarks, so it is re-tested on IRIS's own papers instead of assumed.

## Consequences

**Gains:**
- The headline number is the one that decides whether the model could answer.
- Every comparison says whether its difference is real, and which questions changed.
- No single model grader decides an answer-quality verdict.
- Per-kind scores rest on at least 20 questions, not 10.

**Costs:**
- The answer key, both graders and the answering system are all models. Two-model agreement and independent families reduce the circularity but do not remove it, and every report says so.
- Ragas spend is not in IRIS's campaign report. It shows on the vendor's dashboard for its own key.
- Two graders cost more per run than one, and the stricter rule will lower pass rates against earlier runs. Earlier runs are not comparable.
- Building the new set, pooling and the runtime harness is real work, tracked as separate tickets.
- Final-set recall depends on the selection settings (cut-off, per-paper cap, budget). A change to those moves the headline even when search itself did not change. The diagnostics separate the two.

## MVP Impact

None for readers. Evaluation commands and documents only.

## SaaS Impact

None. The question format can take a customer's own corpus, under ADR-023's tier rule.

## Security Impact

- Ragas and the label checkers send proxy-corpus text to a vendor. They refuse any run file whose data policy is not proxy-corpus, and send only passages the case's reader could read.
- The Ragas key is a separate secret with a vendor-side limit, kept out of the repository like every other key.
- No production image gains a dependency.

## Deployment Impact

None. Nothing here runs in a deployed stack.

## Research Impact

RAG is thesis-critical (ADR-013 §Research Impact, amended). This ADR changes what the thesis reports for it: two headlines, paired tests, a held-out part and an AI-checked answer key, all on the proxy tier. The thesis must state that labels are AI-checked and that proxy numbers are pipeline validation, not findings about CIT-U research.

## Related Requirements

ADR-023, ADR-033 §5, ADR-041, ADR-049 §24–§26.

## Related Tasks

IR-1422 (spec), IR-1423 (this ADR), IR-1424 (rank capture), IR-1425 (ranx comparisons), IR-1426 (stale labels), IR-1427 (Ragas spike), IR-1428 (`eval_ragas`), IR-1429 (grader agreement). IR-1430 (new graded question set), IR-1431 (pooling and distractor share), IR-1432 (two-grader verdict), IR-1433 (runtime retrieval harness).

## References

- G. Trappolini et al., "Redefining Retrieval Evaluation in the Era of LLMs", EACL 2026. https://aclanthology.org/2026.eacl-long.391/
- S. Upadhyay et al., "UMBRELA: UMbrela is the (Open-Source Reproduction of the) Bing RELevance Assessor", 2024. https://arxiv.org/abs/2406.06519
- L. Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", NeurIPS 2023. https://arxiv.org/abs/2306.05685
- M. Smucker, J. Allan and B. Carterette, "A Comparison of Statistical Significance Tests for Information Retrieval Evaluation", CIKM 2007.
- ranx: https://amenra.github.io/ranx/ · Ragas: https://docs.ragas.io/

## Amendment — 2026-12-23 (IR-1434): IRIS's grader decides alone, and Ragas is dropped

**Status: Approved by Jive Tyler I. Revalde, owner, in chat on 2026-12-23** ("i approve adr decision"). Drafted by an AI agent for IR-1434, in the direction they chose the same day, after the first real Ragas run: "iris grader alone, drop ragas. Draft the ADR-079 change to drop Ragas no need for human check". This approves the amendment only; the rest of ADR-079 is still Proposed.

### Context

§3 made Ragas a second grader that could fail an answer, so that one model's bias would not decide a verdict alone. Ragas had not been tried on graded-v1 when that was decided. It has now scored the development part: run `fb857713`, 218 answers, Ragas 0.4.4 with `google/gemini-3.1-flash-lite`, no grading failure, $0.69.

Pass marks here are the lock's provisional ones: faithfulness 0.8, factual correctness 0.5.

| On the same 218 answers | Both pass | Only IRIS passes | Only Ragas passes | Both fail |
|---|---|---|---|---|
| Correct | 67 | 136 | 3 | 12 |
| Supported by its citations | 159 | 36 | 13 | 10 |

**Correctness does not work on this set.**

- Ragas gave exactly 0 to 86 of the 203 answers IRIS's grader passed. Some are plainly right: g319 gives the reference's own figures, 0.395 mIoU and 1.403 views, and scored 0.
- No pass mark repairs it. Agreement with IRIS's grader is at most 57.8% at any mark above 0.
- The likely cause is that the references are short fragments (median 14 words), which Ragas judges without the question.
- Four other measures were tried on 32 answers: the 15 IRIS's grader failed and 17 it passed. None is a sound second marker. The best Ragas-based one failed 4 of the 17. Gemini under IRIS's own rubric failed none of the 17, but passed two answers that contradict the reference (g175, a flipped sign; g466, 2.3 for 4.3). IRIS's grader caught both.

**Support mostly raises false alarms.** An AI agent read 13 of the 36 answers that only Ragas failed on support, against the passages they cite: 12 drawn at random, plus g085, which another session had flagged as a possible real catch. All 13 were supported. For g085, the cited passage states the 267 keV figure.

**How far this evidence goes.** The samples are small, and the 32 answers were picked to include many that Ragas scored 0, so none of these counts is a rate for the whole set. An AI did the reading, not a person. The 13 answers that only Ragas passed on support were not read. This shows Ragas is a poor second marker on graded-v1. It does not show that IRIS's grader is right.

### Decision

1. **§3 is replaced.** IRIS's grader alone decides whether an answer is correct and whether its citations support it. No second grader is required.
2. **§4 is withdrawn.** There are no Ragas pass marks to freeze. IRIS's grader stays pinned by the answer lock: grader model, rubric version and digest, and question-set digests.
3. **§5 no longer covers Ragas.** Its rule and limits stay for AI label checking (§6) and pooling (§7). IRIS's grader keeps running through provider admission.
4. **§8 needs two model families, not three.** The answering model and IRIS's grader must come from different families. The label checkers must still differ from the answering model.
5. **§9 is unchanged.** The question set, its three expected outcomes, its split and its digests stay. §6's rule that two models must agree on each label also stays: it concerns the answer key, not grading.
6. **§10 is unchanged, and applies to IRIS's grader's results alone.** The held-out part still decides, with the paired permutation test, the bootstrap interval, and every win and loss listed.
7. **§11 stays.** It uses IRIS's grader's correctness. The comparison between graders is no longer required.
8. **§13 stays for ranx.** Ragas leaves `evaluation.txt`.
9. **No human check is required.** The owner decided this. It is not a condition of any verdict.
10. **Every report states the limitation** in these words or equivalent: "One AI grader, not checked against human marking. Labels and reference answers AI-checked, not human-checked."

The amendment to [ADR-049](049-dedicated-ai-runtime-and-local-research.md) §24–§25 loses its second-grader condition and keeps the held-out part and paired tests. Earlier verdicts are still not reopened.

### Limitation

An answer-quality verdict rests on one AI model, `anthropic/claude-haiku-5.5`, whose marking has never been compared with a person's. If it is lenient or biased in some way, nothing here would show it. The reference answers it marks against were also written and checked by AI. The thesis must say so beside any answer-quality number.

The paired tests in §10 do not remove this. They show whether a difference between two runs is more than luck, not whether the grader is right.

### Alternatives Considered

**Keep both graders as §3 says.** Rejected by the owner. The combined correct figure on the development part would be 32.4% where IRIS's grader alone says 89.5%, and the gap mostly measures Ragas's fault. A real improvement could be hidden by it.

**Keep Ragas for citation support only.** This was the drafting agent's recommendation: it keeps a second opinion where Ragas works better. Rejected by the owner. All 13 support failures read were false alarms.

**Change the correctness measure.** Four were tried, above. The best still failed 4 of 17 answers IRIS's grader passed.

**Have a person mark a sample of about 30 answers.** It is the only option here that would test IRIS's grader itself. Rejected by the owner. It could be done later without changing this ADR.

### Consequences

**Gains:** right answers stop failing because of a faulty measure; held-out scoring is cheaper and simpler; no evaluation answer goes to a third vendor.

**Costs:** the protection §3 was written for is gone, and the limitation above takes its place. The figures match what IRIS's grader reported before, so no new evidence of its accuracy is gained.

**Done with the approval, in IR-1434's PR:** the unmerged additions that served a second grader are removed (`eval_graded_answers --two-grader`, `eval_ragas --rejudge`, their tests, and `graded-v1.ragas-development.lock.json`). The stored Ragas report carries that lock's contents.

**Still to do, under its own ticket:**

- **Code.** Remove `eval_ragas`, `ragas_eval.py`, `ragas_calls.py`, their tests and `ragas_vendor.py`; the Ragas half of `eval_grader_agreement`; and `eval_answer_quality --two-grader`. `two_graders.py` also holds §10's comparison, which `eval_answer_quality` uses, and constants the headline check uses, so that part is reworked for one grader, not deleted. The §11 check must run without a Ragas file.
- **Reports.** `eval_graded_answers` and `eval_answer_quality` say today that a verdict needs Ragas. Both must state the limitation instead.
- **Dependency.** Remove the `ragas` pin. Keep `ranx`.
- **CI.** The job "Ragas tests (evaluation.txt)" also runs the ranx tests, so it is renamed and trimmed, not deleted. If it is a required check on `main`, that setting changes with it.
- **Settings.** Remove `RAGAS_BASE_URL`, `RAGAS_API_KEY` and `RAGAS_MODEL`. The owner can delete the Ragas key, and can turn off Google Safety Retention on OpenRouter, which was allowed only for this.
- **Documents.** Update what `docs/evaluation/` and `CLAUDE.md` say about the older Ragas commands.
- **IR-1434.** Its held-out "two-grader report" becomes a one-grader answer-quality report, and its three-families criterion becomes two.
- **IR-1429.** Its grader-agreement scope ends with the development report already stored. Its §11 headline check remains, and has not been run on graded-v1.

**Kept as the record of why Ragas was rejected**, in `docs/evaluation/runs/`: `20261223-032043-ragas-fb857713`, `20261223-032125-two-grader-development-fb857713`, `20261223-032203-agreement-fb857713` and `20261223-IR-1434-correctness-check-fb857713.json`. The IR-1427 spike findings stay too.

**MVP, SaaS and deployment impact:** none. **Security impact:** one vendor and one secret fewer. **Research impact:** the thesis reports one AI grader and states the limitation above.
