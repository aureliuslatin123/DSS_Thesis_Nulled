# Estimated cost of the LLM thread labels (Step 2)

Written by `src/02b_llm_label.py --dry-run`. No API call was made. Prompt `thread_label_v2`, texts cut at 2,000 characters, masking version 3.

| threads | model | input tokens | output tokens | batch $ | batch $, cautious | no batch $ |
| --- | --- | --- | --- | --- | --- | --- |
| gold round 2 | claude-haiku-5-5 | 146,177 | 1,000 | 0.0076 | 0.0078 | 0.0151 |
| gold round 2 | claude-sonnet-5-5 | 146,177 | 1,000 | 0.1512 | 0.1560 | 0.3024 |
| gold round 2 | claude-opus-5-5 | 146,177 | 15,000 | 0.4424 | 0.4520 | 0.8847 |
| gold round 2 | gpt-4.1 | 146,177 | 1,000 | 0.1502 | 0.1550 | 0.3004 |
| gold round 2 | gpt-4.1-mini | 146,177 | 1,000 | 0.0300 | 0.0310 | 0.0601 |
| all threads | claude-haiku-5-5 | 175,886,690 | 1,212,510 | 9.10 | 9.38 | 18.19 |
| all threads | claude-sonnet-5-5 | 175,886,690 | 1,212,510 | 181.95 | 187.55 | 363.90 |
| all threads | claude-opus-5-5 | 175,886,690 | 18,187,650 | 533.65 | 544.85 | 1,067.30 |
| all threads | gpt-4.1 | 175,886,690 | 1,212,510 | 180.74 | 186.34 | 361.47 |
| all threads | gpt-4.1-mini | 175,886,690 | 1,212,510 | 36.15 | 37.27 | 72.29 |

- Tokens are estimated, not counted, without prompt caching: forum text at 1.8 characters per token (cautious column: 1.5), the system prompt at 3; both measured on claude-haiku-5-5 runs. With caching, see `02f_llm_eval.py --project-full-run`.
- Output tokens are an assumption per model (`assumed_output_tokens`): about 10 for a one-word answer, more for a model whose reasoning cannot be switched off. Replace it by the measured number after the round-2 run.
- 'batch' is the price through the provider's batch service (half the standard price).
- Prices in US dollars per million tokens, from `config/llm_models.csv`. Check them on the provider's price page before a run.

| key | provider | input_usd_per_mtok | output_usd_per_mtok | assumed_output_tokens | temperature_0 | price_checked | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | anthropic | 0.10 | 0.50 | 10 | no | 2026-11-16 | price for prompts up to 100K tokens |
| claude-sonnet-5-5 | anthropic | 2 | 10 | 10 | no | 2026-11-16 |  |
| claude-opus-5-5 | anthropic | 4 | 20 | 150 | no | 2026-11-16 | thinking cannot be turned off; the 150 output tokens are a guess until measured |
| gpt-4.1 | openai | 2 | 8 | 10 | yes | 2026-11-16 | model of Hoheisel et al.; price from third-party price lists and not yet checked on the official page; sending is not implemented |
| gpt-4.1-mini | openai | 0.40 | 1.60 | 10 | yes | 2026-11-16 | price from third-party price lists and not yet checked on the official page; sending is not implemented |
