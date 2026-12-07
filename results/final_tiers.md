# Final thread tiers from the LLM labels (Step 2g)

Written by `src/02g_final_tiers.py`. LLM labels: claude-haiku-5-5, prompt v2. 121,486 threads.

| tier | provisional (subforum) | final (LLM) | final, requests as grey |
| --- | --- | --- | --- |
| benign | 27,049 | 36,946 | 36,946 |
| grey | 49,269 | 42,959 | 44,984 |
| crime | 11,112 | 33,796 | 31,771 |
| unknown | 34,056 | 7,785 | 7,785 |

## Where the final tier comes from

| tier_source | benign | grey | crime | unknown | threads |
| --- | --- | --- | --- | --- | --- |
| llm | 36,941 | 42,910 | 33,787 | 7,537 | 121,175 |
| provisional fallback | 5 | 48 | 9 | 14 | 76 |
| provisional fallback, no labelled initial post | 0 | 1 | 0 | 234 | 235 |

- Sensitivity variant (b): 2,025 LLM 'crime' threads in Requests, Graphic Requests recoded as grey.

## Provisional tier (rows) against final tier (columns)

| provisional \ final | benign | grey | crime | unknown |
| --- | --- | --- | --- | --- |
| benign | 17,962 | 3,407 | 4,527 | 1,153 |
| grey | 6,215 | 26,874 | 14,729 | 1,451 |
| crime | 768 | 1,930 | 8,031 | 383 |
| unknown | 12,001 | 10,748 | 6,509 | 4,798 |
