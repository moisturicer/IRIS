# Retrieval comparison: no-reranking vs with-reranking

- Baseline: `docs/evaluation/runs/20261222-101511-proxy-starter.json` (no-reranking)
- Candidate: `docs/evaluation/runs/20261222-101511-proxy-starter.json` (with-reranking)
- 89 questions, k=10, retrieved as ierc@cit.edu, question set SHA-256 `7255404a6559`
- Paired randomization test (ranx fisher), 10000 permutations; bootstrap 95% CI, 10000 resamples; seed 42. p is a Monte Carlo estimate with its standard error; reruns vary within about two of them
- Significant means p < 0.05 and the 95% interval excludes zero (ADR-079 §10).

| measure | baseline | candidate | Δ | 95% CI | p | significant | wins | losses | ties |
|---|---|---|---|---|---|---|---|---|---|
| recall@10 | 0.522 | 0.668 | +0.146 | +0.067 to +0.230 | 0.0008 ± 0.0003 | yes | 16 | 2 | 71 |
| final_set_recall | 0.427 | 0.624 | +0.197 | +0.112 to +0.286 | < 0.0001 | yes | 21 | 2 | 66 |
| hit@10 | 0.539 | 0.685 | +0.146 | +0.067 to +0.236 | 0.0028 ± 0.0005 | yes | 15 | 2 | 72 |
| mrr@10 | 0.287 | 0.459 | +0.172 | +0.092 to +0.255 | 0.0004 ± 0.0002 | yes | 39 | 10 | 40 |
| ndcg@10 | 0.338 | 0.506 | +0.168 | +0.098 to +0.240 | < 0.0001 | yes | 40 | 10 | 39 |

## Changed questions

- **recall@10**: better q01, q03, q08, q17, q23, q25, q26, q34, q41, q51, q52, q77, q100, q101, q107, q113; worse q28, q35
- **final_set_recall**: better q01, q13, q15, q17, q23, q26, q27, q31, q32, q34, q41, q45, q51, q52, q77, q100, q101, q105, q107, q109, q113; worse q28, q35
- **hit@10**: better q01, q03, q08, q17, q23, q25, q26, q41, q51, q52, q77, q100, q101, q107, q113; worse q28, q35
- **mrr@10**: better q01, q02, q03, q04, q08, q11, q12, q13, q14, q15, q17, q22, q23, q25, q26, q27, q30, q31, q32, q41, q42, q43, q44, q45, q49, q51, q52, q77, q100, q101, q103, q104, q105, q106, q107, q108, q109, q112, q113; worse q06, q07, q09, q28, q33, q35, q36, q37, q50, q110
- **ndcg@10**: better q01, q02, q03, q04, q08, q11, q12, q13, q14, q15, q17, q22, q23, q25, q26, q27, q30, q31, q32, q34, q41, q42, q43, q44, q45, q49, q51, q52, q77, q100, q101, q103, q104, q105, q106, q107, q108, q109, q112, q113; worse q06, q07, q09, q28, q33, q35, q36, q37, q50, q110
