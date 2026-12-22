# ADR-079: Evaluation reports two headlines, uses two graders and one graded question set

## Status

**Proposed** — 2026-12-21 ([IR-1423](https://citiris.atlassian.net/browse/IR-1423), under the spec [IR-1422](https://citiris.atlassian.net/browse/IR-1422)). Decisions by Jive Tyler I. Revalde in a design session on 2026-12-21. An AI assistant wrote them down; an AI does not accept an ADR. Accepted when its PR merges with a reviewer's approval.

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
