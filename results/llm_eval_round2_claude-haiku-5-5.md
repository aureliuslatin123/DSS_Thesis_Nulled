# LLM labels against gold round 2 (test set): claude-haiku-5-5 (Step 2)

Written by `src/02f_llm_eval.py --round 2 --model claude-haiku-5-5 --prompt v2`. Model `claude-haiku-5-5`, latest masking version, sent through the batch service. 100 items; gold labels after the revision under guide v2. Bootstrap: 1,000 resamples of the items, seed 42.

| prompt | accuracy (95% CI) | macro-F1 (95% CI) | crime found | false crime | unclear answers | errors | refused | not a label | cache hits | cost $ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v2 | 0.760 (0.670 to 0.840) | 0.650 (0.525 to 0.767) | 18 of 19 | 13 | 6 | 24 | 1 | 0 | 99 of 100 | 0.0017 |

- An answer without a label counts as wrong; an LLM 'unclear' is correct only where gold is unclear.
- 'Cache hits': requests that read the system text from the prompt cache. Cost at the batch price, cache reads at 0.1 and cache writes at 1.25 times the input price.
- Round 2 is the test set.

## Next to Hoheisel et al. (2026)

| source | accuracy | F1 |
| --- | --- | --- |
| this thesis, prompt v2, claude-haiku-5-5, gold round 2 | 0.760 (0.670 to 0.840) | 0.650 (0.525 to 0.767) (macro); 0.781 (weighted) |
| Hoheisel et al. (2026), GPT-4.1, 100 posts, four researchers | 0.830 | 0.837 (average not stated) |

Not directly comparable: different posts, gold set, model and prompt (theirs also receives a summary of the replies); their F1 may be a weighted average, which is usually higher than macro-F1 when a label is rare.

## Crime vs not crime

Benign, grey and unclear together are 'not crime', as are answers without a label. This is the question that decides the cohort (no crime posts before the cut-off) and the target (entry into crime threads). 95% bootstrap intervals in brackets.

| prompt | accuracy | precision (crime) | recall (crime) | F1 (crime) |
| --- | --- | --- | --- | --- |
| v2 | 0.860 (0.790 to 0.920) | 0.581 (0.400 to 0.750) | 0.947 (0.826 to 1.000) | 0.720 (0.553 to 0.839) |

## Per label

| label | gold items | v2 items | v2 F1 |
| --- | --- | --- | --- |
| benign | 44 | 37 | 0.84 |
| grey | 36 | 25 | 0.75 |
| crime | 19 | 31 | 0.72 |
| unclear | 1 | 6 | 0.29 |

## Confusion matrix, prompt v2 (rows: gold, columns: LLM)

| gold \ LLM | benign | grey | crime | unclear | no label | total gold |
| --- | --- | --- | --- | --- | --- | --- |
| benign | 34 | 2 | 3 | 5 | 0 | 44 |
| grey | 3 | 23 | 10 | 0 | 0 | 36 |
| crime | 0 | 0 | 18 | 0 | 1 | 19 |
| unclear | 0 | 0 | 0 | 1 | 0 | 1 |
| total LLM | 37 | 25 | 31 | 6 | 1 | 100 |

## Items wrong under at least one prompt version

24 items. Item ids refer to `data/interim/gold/gold_set_round2.csv`.

| item_id | subforum | gold | v2 |
| --- | --- | --- | --- |
| 12 | Archive | benign | unclear |
| 14 | YouTube | benign | unclear |
| 21 | Other Leaks | benign | crime |
| 54 | Archive | benign | unclear |
| 69 | Miscellaneous | benign | grey |
| 73 | Introductions | benign | crime |
| 74 | Trading Station Archive | benign | crime |
| 77 | Configs | benign | unclear |
| 83 | The Lounge | benign | grey |
| 96 | Archive | benign | unclear |
| 24 | Malicious Software | crime | no label |
| 7 | Solved | grey | benign |
| 15 | PHP/HTML/CSS/SQL Development | grey | crime |
| 16 | LeagueSharp | grey | benign |
| 20 | Answered | grey | crime |
| 26 | Archive | grey | benign |
| 34 | Requests | grey | crime |
| 46 | Dumps | grey | crime |
| 50 | Requests | grey | crime |
| 67 | Other Leaks | grey | crime |
| 68 | VIP Dumps | grey | crime |
| 75 | Beginner Hacking | grey | crime |
| 80 | Other Leaks | grey | crime |
| 81 | Other Leaks | grey | crime |

## Projected cost of all threads with prompt v2

121,251 threads; system text 1,216 tokens per request; user part 1.92 characters per token (measured on the gold round); 4.0 output tokens per answer.

| cache assumption | requests reading the cache % | requests writing the cache % | batch $ |
| --- | --- | --- | --- |
| measured on the gold round | 99 | 1 | 2.02 |
| no cache hits (every request writes) | 0 | 100 | 10.41 |
| no caching at all | 0 | 0 | 8.57 |

The hit rate was measured on a batch of 100 requests; in batches of 10,000 it can be different, because hits inside a batch are not guaranteed.
