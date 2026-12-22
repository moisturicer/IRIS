# Two-grader answer quality — graded-v1 v1, development part, run fb857713

**NO VERDICT**: one engine was graded, with no baseline to compare it with, and ADR-079 sets no pass bar for an engine alone (§10). A case is correct only when IRIS's grader and Ragas factual correctness both pass it, and supported only when IRIS's citation support and Ragas faithfulness both do (ADR-079 §3).

Answers `openai/gpt-6-luna`, IRIS's grader `anthropic/claude-haiku-5.5`, Ragas grader `google/gemini-3.1-flash-lite`: three families (ADR-079 §8). Ragas passes at faithfulness ≥ 0.8, factual_correctness ≥ 0.5, frozen in its lock.

| kind | n | correct: IRIS | Ragas | both | supported: IRIS | Ragas | both |
|---|---|---|---|---|---|---|---|
| overall | 275 | 89.5% | 27.9% | 32.4% | 77.7% | 68.5% | 63.3% |
| without the 24 that expect no passage | 251 | 89.6% | 30.8% | 35.5% | 85.9% | 75.8% | 70.0% |
| ambiguous | 12 | 91.7% | n/a | 91.7% | n/a | n/a | n/a |
| cross-paper | 16 | 43.8% | 12.5% | 6.2% | 50.0% | 31.2% | 31.2% |
| exact-term | 27 | 96.3% | 33.3% | 33.3% | 88.9% | 74.1% | 70.4% |
| figure | 31 | 93.5% | 35.5% | 35.5% | 90.3% | 83.9% | 77.4% |
| follow-up-after-direct | 12 | 75.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| follow-up-after-grounded | 14 | 92.9% | 35.7% | 35.7% | 85.7% | 85.7% | 71.4% |
| formula | 21 | 95.2% | 71.4% | 66.7% | 95.2% | 85.7% | 81.0% |
| general-knowledge | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| mechanism | 31 | 90.3% | 32.3% | 32.3% | 83.9% | 77.4% | 64.5% |
| misspelled | 13 | 100.0% | 15.4% | 15.4% | 100.0% | 76.9% | 76.9% |
| multi-passage | 15 | 80.0% | 26.7% | 20.0% | 86.7% | 73.3% | 66.7% |
| near-duplicate | 14 | 92.9% | 21.4% | 21.4% | 92.9% | 57.1% | 57.1% |
| off-corpus-research | 12 | 91.7% | n/a | 91.7% | n/a | n/a | n/a |
| table-number | 31 | 96.8% | 16.1% | 16.1% | 87.1% | 87.1% | 80.6% |
| taglish | 14 | 85.7% | 28.6% | 28.6% | 78.6% | 78.6% | 78.6% |

95% Wilson intervals, both graders: correct 27.1%–38.1%; supported 57.2%–69.1%.

Ragas's own rate counts an answer it skipped as a fail and leaves out refusals and clarifying questions, which IRIS's checks decide alone.

Ragas skipped 33 answers (no answer, no readable citation or no reference); each counts as a fail.

24 questions expect an answer but no passage, so an answer without citations is right there and still counts as a fail above. Whether they belong in these figures is the owner's open question.

## Where the graders disagree (209)

- g001 (mechanism) correct: IRIS pass, Ragas fail
- g002 (mechanism) correct: IRIS pass, Ragas fail
- g003 (mechanism) correct: IRIS pass, Ragas fail
- g003 (mechanism) supported: IRIS fail, Ragas pass
- g004 (mechanism) correct: IRIS pass, Ragas fail
- g005 (mechanism) correct: IRIS pass, Ragas fail
- g007 (mechanism) correct: IRIS pass, Ragas fail
- g008 (mechanism) supported: IRIS fail, Ragas pass
- g009 (mechanism) supported: IRIS pass, Ragas fail
- g010 (mechanism) correct: IRIS pass, Ragas fail
- g011 (mechanism) correct: IRIS pass, Ragas fail
- g012 (mechanism) correct: IRIS pass, Ragas fail
- g018 (mechanism) correct: IRIS pass, Ragas fail
- g020 (mechanism) supported: IRIS pass, Ragas fail
- g022 (mechanism) correct: IRIS pass, Ragas fail
- g024 (mechanism) supported: IRIS pass, Ragas fail
- g026 (mechanism) correct: IRIS pass, Ragas fail
- g028 (mechanism) correct: IRIS pass, Ragas fail
- g028 (mechanism) supported: IRIS fail, Ragas pass
- g034 (mechanism) correct: IRIS pass, Ragas fail
- g038 (mechanism) supported: IRIS pass, Ragas fail
- g042 (mechanism) correct: IRIS pass, Ragas fail
- g047 (mechanism) correct: IRIS pass, Ragas fail
- g047 (mechanism) supported: IRIS pass, Ragas fail
- g049 (mechanism) correct: IRIS pass, Ragas fail
- g049 (mechanism) supported: IRIS fail, Ragas pass
- g051 (mechanism) correct: IRIS pass, Ragas fail
- g051 (mechanism) supported: IRIS pass, Ragas fail
- g054 (exact-term) correct: IRIS pass, Ragas fail
- g054 (exact-term) supported: IRIS pass, Ragas fail
- g058 (exact-term) correct: IRIS pass, Ragas fail
- g058 (exact-term) supported: IRIS pass, Ragas fail
- g059 (exact-term) correct: IRIS pass, Ragas fail
- g062 (exact-term) correct: IRIS pass, Ragas fail
- g064 (exact-term) correct: IRIS pass, Ragas fail
- g065 (exact-term) correct: IRIS pass, Ragas fail
- g065 (exact-term) supported: IRIS pass, Ragas fail
- g067 (exact-term) supported: IRIS fail, Ragas pass
- g072 (exact-term) correct: IRIS pass, Ragas fail
- g073 (exact-term) correct: IRIS pass, Ragas fail
- g074 (exact-term) correct: IRIS pass, Ragas fail
- g075 (exact-term) correct: IRIS pass, Ragas fail
- g076 (exact-term) correct: IRIS pass, Ragas fail
- g079 (exact-term) correct: IRIS pass, Ragas fail
- g079 (exact-term) supported: IRIS pass, Ragas fail
- g085 (exact-term) correct: IRIS pass, Ragas fail
- g085 (exact-term) supported: IRIS pass, Ragas fail
- g087 (exact-term) correct: IRIS pass, Ragas fail
- g088 (exact-term) correct: IRIS pass, Ragas fail
- g090 (exact-term) correct: IRIS pass, Ragas fail
- g095 (exact-term) correct: IRIS pass, Ragas fail
- g100 (near-duplicate) correct: IRIS pass, Ragas fail
- g104 (near-duplicate) correct: IRIS pass, Ragas fail
- g105 (near-duplicate) correct: IRIS pass, Ragas fail
- g106 (near-duplicate) correct: IRIS pass, Ragas fail
- g106 (near-duplicate) supported: IRIS pass, Ragas fail
- g108 (near-duplicate) correct: IRIS pass, Ragas fail
- g108 (near-duplicate) supported: IRIS pass, Ragas fail
- g109 (near-duplicate) correct: IRIS pass, Ragas fail
- g109 (near-duplicate) supported: IRIS pass, Ragas fail
- g110 (near-duplicate) correct: IRIS pass, Ragas fail
- g116 (near-duplicate) correct: IRIS pass, Ragas fail
- g116 (near-duplicate) supported: IRIS pass, Ragas fail
- g119 (near-duplicate) correct: IRIS pass, Ragas fail
- g122 (near-duplicate) correct: IRIS pass, Ragas fail
- g122 (near-duplicate) supported: IRIS pass, Ragas fail
- g126 (cross-paper) correct: IRIS pass, Ragas fail
- g126 (cross-paper) supported: IRIS pass, Ragas fail
- g129 (cross-paper) correct: IRIS pass, Ragas fail
- g135 (cross-paper) correct: IRIS pass, Ragas fail
- g151 (cross-paper) correct: IRIS pass, Ragas fail
- g170 (cross-paper) correct: IRIS pass, Ragas fail
- g170 (cross-paper) supported: IRIS pass, Ragas fail
- g171 (cross-paper) correct: IRIS fail, Ragas pass
- g171 (cross-paper) supported: IRIS pass, Ragas fail
- g174 (cross-paper) correct: IRIS pass, Ragas fail
- g175 (formula) correct: IRIS fail, Ragas pass
- g177 (formula) supported: IRIS pass, Ragas fail
- g178 (formula) correct: IRIS pass, Ragas fail
- g181 (formula) correct: IRIS pass, Ragas fail
- g187 (formula) correct: IRIS pass, Ragas fail
- g189 (formula) correct: IRIS pass, Ragas fail
- g192 (formula) correct: IRIS pass, Ragas fail
- g199 (formula) supported: IRIS pass, Ragas fail
- g204 (formula) supported: IRIS fail, Ragas pass
- g205 (formula) supported: IRIS pass, Ragas fail
- g208 (formula) correct: IRIS pass, Ragas fail
- g210 (follow-up-after-grounded) correct: IRIS pass, Ragas fail
- g211 (follow-up-after-grounded) correct: IRIS pass, Ragas fail
- g211 (follow-up-after-grounded) supported: IRIS pass, Ragas fail
- g212 (follow-up-after-grounded) correct: IRIS pass, Ragas fail
- g212 (follow-up-after-grounded) supported: IRIS fail, Ragas pass
- g213 (follow-up-after-grounded) correct: IRIS pass, Ragas fail
- g213 (follow-up-after-grounded) supported: IRIS pass, Ragas fail
- g214 (follow-up-after-grounded) correct: IRIS pass, Ragas fail
- g218 (follow-up-after-grounded) correct: IRIS pass, Ragas fail
- g227 (follow-up-after-grounded) correct: IRIS pass, Ragas fail
- g227 (follow-up-after-grounded) supported: IRIS fail, Ragas pass
- g231 (follow-up-after-grounded) correct: IRIS pass, Ragas fail
- g234 (general-knowledge) correct: IRIS pass, Ragas fail
- g235 (general-knowledge) correct: IRIS pass, Ragas fail
- g236 (general-knowledge) correct: IRIS pass, Ragas fail
- g237 (general-knowledge) correct: IRIS pass, Ragas fail
- g238 (general-knowledge) correct: IRIS pass, Ragas fail
- g239 (general-knowledge) correct: IRIS pass, Ragas fail
- g240 (general-knowledge) correct: IRIS pass, Ragas fail
- g241 (general-knowledge) correct: IRIS pass, Ragas fail
- g242 (general-knowledge) correct: IRIS pass, Ragas fail
- g243 (general-knowledge) correct: IRIS pass, Ragas fail
- g246 (general-knowledge) correct: IRIS pass, Ragas fail
- g250 (general-knowledge) correct: IRIS pass, Ragas fail
- g294 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g295 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g299 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g300 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g301 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g302 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g303 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g310 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g311 (follow-up-after-direct) correct: IRIS pass, Ragas fail
- g316 (table-number) correct: IRIS pass, Ragas fail
- g319 (table-number) correct: IRIS pass, Ragas fail
- g321 (table-number) correct: IRIS pass, Ragas fail
- g325 (table-number) correct: IRIS pass, Ragas fail
- g327 (table-number) correct: IRIS pass, Ragas fail
- g327 (table-number) supported: IRIS fail, Ragas pass
- g329 (table-number) correct: IRIS pass, Ragas fail
- g335 (table-number) correct: IRIS pass, Ragas fail
- g338 (table-number) correct: IRIS pass, Ragas fail
- g338 (table-number) supported: IRIS fail, Ragas pass
- g339 (table-number) correct: IRIS pass, Ragas fail
- g340 (table-number) correct: IRIS pass, Ragas fail
- g341 (table-number) correct: IRIS pass, Ragas fail
- g345 (table-number) correct: IRIS pass, Ragas fail
- g348 (table-number) correct: IRIS pass, Ragas fail
- g349 (table-number) correct: IRIS pass, Ragas fail
- g350 (table-number) correct: IRIS pass, Ragas fail
- g351 (table-number) correct: IRIS pass, Ragas fail
- g354 (table-number) correct: IRIS pass, Ragas fail
- g354 (table-number) supported: IRIS pass, Ragas fail
- g356 (table-number) correct: IRIS pass, Ragas fail
- g357 (table-number) correct: IRIS pass, Ragas fail
- g361 (table-number) correct: IRIS pass, Ragas fail
- g363 (table-number) correct: IRIS pass, Ragas fail
- g363 (table-number) supported: IRIS pass, Ragas fail
- g364 (table-number) correct: IRIS pass, Ragas fail
- g365 (table-number) correct: IRIS pass, Ragas fail
- g366 (table-number) correct: IRIS pass, Ragas fail
- g367 (table-number) correct: IRIS pass, Ragas fail
- g369 (figure) correct: IRIS pass, Ragas fail
- g369 (figure) supported: IRIS pass, Ragas fail
- g370 (figure) correct: IRIS pass, Ragas fail
- g370 (figure) supported: IRIS pass, Ragas fail
- g372 (figure) correct: IRIS pass, Ragas fail
- g374 (figure) correct: IRIS pass, Ragas fail
- g377 (figure) correct: IRIS pass, Ragas fail
- g378 (figure) correct: IRIS pass, Ragas fail
- g380 (figure) correct: IRIS pass, Ragas fail
- g380 (figure) supported: IRIS pass, Ragas fail
- g387 (figure) correct: IRIS pass, Ragas fail
- g387 (figure) supported: IRIS pass, Ragas fail
- g391 (figure) correct: IRIS pass, Ragas fail
- g393 (figure) correct: IRIS pass, Ragas fail
- g394 (figure) supported: IRIS fail, Ragas pass
- g395 (figure) correct: IRIS pass, Ragas fail
- g397 (figure) correct: IRIS pass, Ragas fail
- g400 (figure) correct: IRIS pass, Ragas fail
- g401 (figure) correct: IRIS pass, Ragas fail
- g402 (figure) correct: IRIS pass, Ragas fail
- g405 (figure) correct: IRIS pass, Ragas fail
- g406 (figure) correct: IRIS pass, Ragas fail
- g415 (figure) supported: IRIS fail, Ragas pass
- g416 (figure) correct: IRIS pass, Ragas fail
- g425 (multi-passage) correct: IRIS pass, Ragas fail
- g428 (multi-passage) correct: IRIS pass, Ragas fail
- g431 (multi-passage) correct: IRIS pass, Ragas fail
- g433 (multi-passage) supported: IRIS pass, Ragas fail
- g437 (multi-passage) correct: IRIS pass, Ragas fail
- g437 (multi-passage) supported: IRIS fail, Ragas pass
- g447 (multi-passage) correct: IRIS pass, Ragas fail
- g448 (multi-passage) correct: IRIS pass, Ragas fail
- g456 (multi-passage) supported: IRIS pass, Ragas fail
- g457 (multi-passage) correct: IRIS pass, Ragas fail
- g464 (multi-passage) correct: IRIS pass, Ragas fail
- g466 (multi-passage) correct: IRIS fail, Ragas pass
- g466 (multi-passage) supported: IRIS pass, Ragas fail
- g468 (multi-passage) correct: IRIS pass, Ragas fail
- g471 (misspelled) correct: IRIS pass, Ragas fail
- g473 (misspelled) correct: IRIS pass, Ragas fail
- g474 (misspelled) correct: IRIS pass, Ragas fail
- g476 (misspelled) supported: IRIS pass, Ragas fail
- g477 (misspelled) correct: IRIS pass, Ragas fail
- g478 (misspelled) correct: IRIS pass, Ragas fail
- g478 (misspelled) supported: IRIS pass, Ragas fail
- g479 (misspelled) correct: IRIS pass, Ragas fail
- g481 (misspelled) correct: IRIS pass, Ragas fail
- g482 (misspelled) correct: IRIS pass, Ragas fail
- g482 (misspelled) supported: IRIS pass, Ragas fail
- g486 (misspelled) correct: IRIS pass, Ragas fail
- g489 (misspelled) correct: IRIS pass, Ragas fail
- g490 (misspelled) correct: IRIS pass, Ragas fail
- g495 (taglish) correct: IRIS pass, Ragas fail
- g499 (taglish) correct: IRIS pass, Ragas fail
- g501 (taglish) correct: IRIS pass, Ragas fail
- g503 (taglish) correct: IRIS pass, Ragas fail
- g506 (taglish) correct: IRIS pass, Ragas fail
- g510 (taglish) correct: IRIS pass, Ragas fail
- g512 (taglish) correct: IRIS pass, Ragas fail
- g513 (taglish) correct: IRIS pass, Ragas fail

Both graders are models, as are the answering system and the question set's labels. Two graders from different families reduce that circularity; they do not remove it.

Labels AI-checked, not human-checked. Proxy corpus only: never a finding about CIT-U research.
