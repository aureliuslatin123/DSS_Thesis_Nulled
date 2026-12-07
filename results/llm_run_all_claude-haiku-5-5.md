# LLM thread labels, all threads: claude-haiku-5-5, prompt v2 (Step 2)

Written by `src/02b_llm_label.py --scope all`. Threads: answered 121,251, waiting in a batch 0, still to send 0.

## Cost and prompt-cache hits per batch

From the token counts the API returned; batch price, cache reads at 0.1 and cache writes at 1.25 times the input price. The gold rounds (200 threads) are included.

| batch | answers | cache hits % | input tokens | cache read tokens | cache write tokens | output tokens | cost $ (batch price) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| msgbatch_01LRhzuieCEcdzERY519VpPK | 100 | 99.0 | 20,250 | 120,384 | 1,216 | 411 | 0.0018 |
| msgbatch_01U2N7gAoU7HNnij5wNWXhnC | 100 | 99.0 | 18,796 | 120,384 | 1,216 | 402 | 0.0017 |
| msgbatch_01GJP54L8tyuYncAemKVaHZ3 | 10,000 | 100.0 | 1,904,882 | 12,158,784 | 1,216 | 40,607 | 0.1663 |
| msgbatch_01SBosktzm9n9xmekU7A1iqm | 1,051 | 99.9 | 218,282 | 1,276,800 | 1,216 | 4,229 | 0.0184 |
| msgbatch_01J6WuBELPH3kPcbuPo6CQ43 | 10,000 | 100.0 | 1,813,529 | 12,160,000 | 0 | 40,808 | 0.1617 |
| msgbatch_01HjgMzPJXgWTe8tKRSDxRiK | 10,000 | 100.0 | 1,832,283 | 12,160,000 | 0 | 40,899 | 0.1626 |
| msgbatch_01HRjAAx2GqjKMq93fLLSQSQ | 10,000 | 100.0 | 1,837,371 | 12,160,000 | 0 | 40,710 | 0.1628 |
| msgbatch_01X5cRAuVKPTrSfEuFdLKDcQ | 10,000 | 100.0 | 1,629,571 | 12,160,000 | 0 | 41,363 | 0.1526 |
| msgbatch_016CBB4E7fKkqxJRkJEx2A7N | 10,000 | 100.0 | 1,670,090 | 12,160,000 | 0 | 41,255 | 0.1546 |
| msgbatch_01JrwGjTYEw6jxRWzswMit5d | 10,000 | 100.0 | 1,730,311 | 12,160,000 | 0 | 40,672 | 0.1575 |
| msgbatch_01V5XFHzBiWQEymdQxCYrxwm | 10,000 | 100.0 | 1,918,146 | 12,160,000 | 0 | 40,657 | 0.1669 |
| msgbatch_01PGfviRpBhVt7SPZh4x5XVg | 10,000 | 100.0 | 1,973,759 | 12,160,000 | 0 | 40,471 | 0.1696 |
| msgbatch_01V1QyNiSpZ8bvpzgUxxwt7G | 10,000 | 100.0 | 1,972,598 | 12,160,000 | 0 | 40,315 | 0.1695 |
| msgbatch_01GNuMzxSF2XbU8MLpyfAFBC | 10,000 | 100.0 | 1,881,609 | 12,160,000 | 0 | 40,374 | 0.1650 |
| msgbatch_01LAjwaJ6subADnxYmxmd5Tq | 10,000 | 100.0 | 1,874,257 | 12,160,000 | 0 | 40,363 | 0.1646 |
| total | 121,251 | 100.0 | 22,295,734 | 147,436,352 | 4,864 | 493,536 | 1.9757 |

## Labels

| label | threads |
| --- | --- |
| grey | 42,910 |
| benign | 36,941 |
| crime | 33,787 |
| unclear | 7,537 |
| no label | 76 |

- Threads labelled unclear (tier unknown): 7,537.
- Threads without a valid label (refused, error, not a label): 76; they get their provisional subforum tier.

## Tiers and where they come from

| tier_source | tier | threads |
| --- | --- | --- |
| llm | benign | 36,941 |
| llm | crime | 33,787 |
| llm | grey | 42,910 |
| llm | unknown | 7,537 |
| provisional fallback | benign | 5 |
| provisional fallback | crime | 9 |
| provisional fallback | grey | 48 |
| provisional fallback | unknown | 14 |

## Threads without a valid label, by reason and fallback tier

| status | tier | threads |
| --- | --- | --- |
| answered | benign | 3 |
| answered | crime | 1 |
| answered | grey | 35 |
| answered | unknown | 12 |
| refused | benign | 2 |
| refused | crime | 8 |
| refused | grey | 13 |
| refused | unknown | 2 |
