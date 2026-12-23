# IR-1455: where UniLink's models run, and on what terms

Read 2026-12-24 from OpenRouter's public model catalogue and documentation.
**Nothing here is approved, and no UniLink model has been called.** UniLink sends
unpublished proposals, so ADR-082 (Proposed) allows only US or EU hosts that do
not train on what they receive, confirmed by a named person before the first call.

## Finding

**The proposed models do not meet the US/EU rule on what we can see today.**
OpenRouter's catalogue, filtered by data region, lists no Anthropic model with a
US host and none with an EU host. The same filter lists 89 other models with a US host.

| Task | Proposed model | Hosts listed | Region shown | Price per million tokens (in / out) |
|---|---|---|---|---|
| `unilink_read` | `anthropic/claude-haiku-5.5` | `google-vertex/global`, `amazon-bedrock` | None. "global" may run in any region | US$0.10 / US$0.50; US$0.50 / US$2.50 from 100,000 prompt tokens |
| `unilink_gaps`, `unilink_judge` | `anthropic/claude-sonnet-5.6` | `google-vertex/global`, `amazon-bedrock` | None, as above | US$2 / US$10 |

- **Region.** OpenRouter guarantees a region only through `us.openrouter.ai` or `eu.openrouter.ai`, on its Business and Enterprise plans. A request no host there can serve fails.
- **Training.** Every IRIS request sends `data_collection: "deny"`, so OpenRouter should skip hosts that store or train on prompts. That is a request setting. It is not written evidence of a vendor's terms.
- **Voyage.** Its training opt-out still has no recorded evidence ([SECURITY.md](../security/SECURITY.md) §11 risk 11, IR-827).

## The choice this leaves

| Option | Gain | Cost |
|---|---|---|
| Get written confirmation that a pinned Bedrock or Vertex host serves these models in the US or EU | Keeps the proposed models | Someone must ask, and the answer may be no |
| Pick a model that has a US or EU host today | Meets the rule as written | Quality on gap finding is unknown until measured |
| Accept global hosting in ADR-082 | Works at once | Unpublished proposals may be processed in any country |

## To be filled in by a person before the first real call

| Item | Confirmed value | Evidence (link or file) | Name | Date |
|---|---|---|---|---|
| Models and spending limit | | | | |
| `unilink_read` host and region | | | | |
| `unilink_gaps` host and region | | | | |
| `unilink_judge` host and region | | | | |
| No training, for each host | | | | |
| Voyage training opt-out | | | | |

Then set the confirmed hosts in `LLM_UNILINK_*_PROVIDER_ONLY`. Django refuses to
start with UniLink on while a host list is empty, but it can't check this table.
