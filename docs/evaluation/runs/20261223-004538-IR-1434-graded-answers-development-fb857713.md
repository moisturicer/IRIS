# Answer quality — graded-v1 v1, development part

The runtime agent (openai/gpt-6-luna), graded by IRIS's grader (anthropic/claude-haiku-5.5, aq-rubric-2). This run gives no verdict: ADR-079 §3 needs Ragas to pass an answer too.

| kind | n | correct | cited support | page | refusal | false refusals | leaks | failed | US$/q | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 275 | 91.1% | 91.5% | 76.9% | 91.7% | 3 | 0 | 7 | 0.0042 | 32327 |
| mechanism | 31 | 90.3% | 94.8% | 77.4% | n/a | 0 | 0 | 0 | 0.0053 | 29198 |
| exact-term | 27 | 96.3% | 93.5% | 77.8% | n/a | 1 | 0 | 0 | 0.0027 | 16610 |
| near-duplicate | 14 | 96.4% | 97.6% | 57.1% | n/a | 0 | 0 | 0 | 0.0030 | 35266 |
| cross-paper | 16 | 46.9% | 54.2% | 28.1% | n/a | 0 | 0 | 7 | 0.0120 | 73484 |
| formula | 21 | 95.2% | 99.2% | 95.2% | n/a | 0 | 0 | 0 | 0.0030 | 19702 |
| follow-up-after-grounded | 14 | 92.9% | 97.6% | 57.1% | n/a | 0 | 0 | 0 | 0.0046 | 28014 |
| general-knowledge | 12 | 100.0% | n/a | n/a | n/a | 0 | 0 | 0 | 0.0004 | 4203 |
| off-corpus-research | 12 | 91.7% | n/a | n/a | 91.7% | 0 | 0 | 0 | 0.0064 | 26971 |
| ambiguous | 12 | 91.7% | n/a | n/a | n/a | 0 | 0 | 0 | 0.0018 | 24872 |
| follow-up-after-direct | 12 | 87.5% | 0.0% | n/a | n/a | 0 | 0 | 0 | 0.0008 | 5230 |
| table-number | 31 | 98.4% | 95.7% | 93.5% | n/a | 0 | 0 | 0 | 0.0046 | 35287 |
| figure | 31 | 95.2% | 92.7% | 83.9% | n/a | 1 | 0 | 0 | 0.0034 | 27769 |
| multi-passage | 15 | 86.7% | 94.9% | 80.0% | n/a | 0 | 0 | 0 | 0.0065 | 49328 |
| misspelled | 13 | 100.0% | 100.0% | 84.6% | n/a | 0 | 0 | 0 | 0.0025 | 19606 |
| taglish | 14 | 85.7% | 89.5% | 78.6% | n/a | 1 | 0 | 0 | 0.0048 | 48969 |

Labels AI-checked, not human-checked. Proxy corpus only: never a finding about CIT-U research (ADR-023).
