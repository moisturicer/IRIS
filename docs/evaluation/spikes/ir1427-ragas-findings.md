# IR-1427 finding: Ragas calls, tokens and structured output on stored answers

Spike for `eval_ragas` (IR-1428) under ADR-079 §4, §5 and §8. **No paid call was made.** Every model call went to an offline vendor that answers Ragas's prompts with valid replies sized like a real grader's (`backend/apps/ai/evaluation/tests/ragas_vendor.py`).

Input: the stored IR-956 run `a18a1698` (2026-11-17, `answer-quality-v2`, agent engine, `proxy-corpus-vendor-no-training`). Versions: Ragas 0.4.4, instructor 1.18.0, openai 3.7.0.

Raw figures: `ir1427_measurements.json`. Re-derive them from `backend/` with `requirements/evaluation.txt` installed:

```
python ../scripts/spikes/ir1427_ragas_spike.py ../docs/evaluation/runs/20261117-012511-IR-956-answer-quality-a18a1698.json ../docs/evaluation/answer-quality/answer-quality-v2.json ../docs/evaluation/spikes/ir1427_measurements.json
```

## Verdict

**Go.** Ragas's two metrics run on stored answers through any OpenAI-compatible key, every call can be counted and capped, and 100 cases cost cents. The call cap works. Pick a grader model before IR-1428.

**One blocker for factual correctness:** `answer-quality-v2` has no reference answers. Its `reference` field is a paper title plus a quoted fragment (about 21 words). Factual correctness compares the answer's claims with the reference's claims, so against a fragment it measures little. Faithfulness is unaffected. Factual correctness becomes meaningful on IR-1430's set, which carries a reference answer per question (ADR-079 §9).

## What one case costs

**Calls.** 6 model calls per case when no reply is refused:

| Metric | Calls | What each call does |
|---|---|---|
| Faithfulness | 2 | split the answer into statements; check each against the cited passages |
| Factual correctness (f1) | 4 | split the answer into claims; check them against the reference; split the reference; check those against the answer |

This held in all four structured-output modes and for all 71 cases.

**Tokens per case** (mean, JSON mode, vendored Qwen2 tokenizer, so an estimate of the grader's own count):

| Metric | Input | Output |
|---|---|---|
| Faithfulness | 2,540 | 277 |
| Factual correctness | 3,342 | 404 |
| **Both** | **5,882** | **681** |

The largest single prompt was 4,037 tokens: the faithfulness check, which carries the full cited passages.

**Which cases are scored.** 71 of the agent's 108 cases. The 37 skipped:

- 13 expect a refusal and 8 expect a count (IR-1428 skips both);
- 9 have no answer to grade;
- 7 cite nothing the reader could read.

11 of the 71 are multi-turn. Ragas sees only the last question.

## Cost per 100 cases

Prices are OpenRouter's public listing, read 2026-12-21, in USD per million tokens. Every candidate is from a third family (§8 below).

| Candidate grader | In / out | Expected | Worst case, recommended settings | Worst case, library defaults |
|---|---|---|---|---|
| `deepseek/deepseek-v4.1-flash` | 0.13 / 0.59 | $0.12 | $1.20 | $8.19 |
| `qwen/qwen3.8-flash` | 0.15 / 0.47 | $0.12 | $1.12 | $7.89 |
| `google/gemini-3.5-flash-lite` | 0.30 / 2.50 | $0.35 | $4.16 | $27.29 |
| `mistralai/mistral-large-4-0` | 0.70 / 2.10 | $0.55 | $5.11 | $36.15 |
| `google/gemini-4-hydrogen` | 1.50 / 7.50 | $1.39 | $14.65 | $99.59 |

- **Expected** uses the measured mean tokens of each of the six calls.
- **Worst case** assumes every call is the case set's largest prompt for that step plus 1,024 tokens, every reply fills Ragas's 1,024-token output limit, and every attempt is refused until the last.
- **Recommended settings**: one reask and two vendor retries, with failed HTTP responses (429, 5xx) not billed.
- **Library defaults**: three reasks and two vendor retries, every send billed.

The worst case is ten times the expected cost because it assumes every reply hits the output limit. The vendor key's own limit and the call cap stop a run long before that.

## Retries

Measured by scripting the offline vendor's failures (`retries` in the JSON):

| Failure | Who retries | Requests sent |
|---|---|---|
| Reply breaks the schema | instructor asks again, sending its refused reply plus a 61-token error | library default: 4 attempts; `reasks=1`: 2 |
| HTTP 429 or 5xx | the OpenAI SDK only (default 2 retries); instructor does not | 3 |
| HTTP 402, key out of credit | nobody | 1, then the meter refuses every further call |
| Call cap reached | nobody | exactly the cap |

The two retry layers multiply. One logical call can send up to `(reasks + 1) × (sdk_retries + 1)` requests: 12 with the library defaults, 6 with the recommended settings. Ragas's newer metrics add no retry of their own.

**The call cap counts requests, not logical calls.** `CallMeter` sits under the SDK, so it sees every retry and reask. `test_the_cap_stops_a_run_and_nothing_past_it_is_sent` proves the cap; `test_a_vendor_retry_counts_against_the_cap` and `test_a_reply_that_breaks_the_schema_is_asked_again_and_counted` prove retries count.

**Sizing the cap.** 100 cases need 600 requests when nothing is retried, and up to 3,600 at the recommended settings. A cap a little above 600 stops a run that starts retrying heavily, rather than paying for the worst case. The owner picks the number with the approved estimate (ADR-079 §5).

## Structured output

instructor round-trips all four modes over the chat-completions wire (`StructuredOutputTests`):

| Mode | On the wire | Input tokens per case |
|---|---|---|
| `json` (Ragas's default) | `response_format: json_object` | 5,882 |
| `json_schema` | `response_format: json_schema` | 5,513 |
| `tools` | a tool and `tool_choice` | 5,377 |
| `md_json` | nothing; JSON in a code block | 5,942 |

All five candidates list `response_format`, `structured_outputs`, `tools` and `temperature` on OpenRouter.

**Not verified:** whether the chosen model honours the schema on a live call. That needs one paid call.

**Recommendation:** use `json_schema`. It is 6% cheaper than `json` and lets the vendor enforce the schema, so fewer replies are refused. Also send OpenRouter `provider.require_parameters: true`, so it routes only to providers that honour the schema. The offline vendor showed that `extra_body` reaches the wire through Ragas.

## Key, credit limit and independence

- **Own key.** `rc.grader()` builds its own `OpenAI` client from the key and base URL it is given. Ragas does not read `LLM_API_KEY` or any IRIS setting. IR-1428 should read the grader's key from its own `RAGAS_*` settings.
- **Credit limit.** OpenRouter lets each key carry its own spending limit, the practice already recorded in `fixed-workflow-pilot/development-limits.md`. Past the limit OpenRouter answers HTTP 402. Measured offline: a 402 is sent once and never retried, and the run stops with `KeyLimitReached`. **Not verified against a live key.**
- **Independence (§8).** `family_problems()` compares vendor prefixes. Every candidate above differs from the answering model (`openai/gpt-6-luna`) and IRIS's grader (`anthropic/claude-haiku-5.5`). A vendor prefix is only a proxy for a model family; the owner confirms the pick.

## Telemetry

Ragas 0.4.4 posts a usage event to `t.explodinggradients.com` on every model call unless `RAGAS_DO_NOT_TRACK=true`. The event carries the provider, the model name and call counts, not case text. `rc.grader()` switches it off; `test_building_a_grader_turns_ragas_usage_telemetry_off` checks that. Any other path into Ragas must do the same.

## Caveats

- **Simulated replies.** The offline vendor splits text at sentence ends and gives every statement a one-sentence reason. A real grader may split more finely, which adds output tokens. The 1,024-token limit bounds each reply either way.
- **Tokenizer.** Tokens were counted with IRIS's vendored Qwen2 BPE, not the grader's tokenizer. Expect differences of a few tens of percent between vendors.
- **Proxy corpus only.** These figures size a run. They say nothing about answer quality or CIT-U research (ADR-023).

## Decisions for the owner

1. **Which grader model?** Any row of the cost table passes §8. The two cheapest cost about $0.12 per 100 cases expected, $1.20 worst case.
2. **Call cap and key limit** for the first IR-1428 run, from the table above.
3. **Factual correctness on v2:** skip it until IR-1430's references exist, or run it as a diagnostic only.
