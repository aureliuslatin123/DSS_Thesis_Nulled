# LLM labels against gold round 1 (development set): claude-haiku-5-5 (Step 2)

Written by `src/02f_llm_eval.py --round 1 --model claude-haiku-5-5 --prompt v1 v2 v3`. Model `claude-haiku-5-5`, latest masking version, sent through the batch service. 100 items; gold labels after the revision under guide v2. Bootstrap: 1,000 resamples of the items, seed 42.

| prompt | accuracy (95% CI) | macro-F1 (95% CI) | crime found | false crime | unclear answers | errors | refused | not a label | cache hits | cost $ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 0.610 (0.520 to 0.710) | 0.525 (0.412 to 0.654) | 24 of 26 | 23 | 7 | 39 | 0 | 0 | 0 of 100 | 0.0042 |
| v2 | 0.740 (0.660 to 0.820) | 0.626 (0.536 to 0.725) | 25 of 26 | 8 | 11 | 26 | 0 | 0 | 99 of 100 | 0.0018 |
| v3 | 0.720 (0.630 to 0.800) | 0.632 (0.500 to 0.777) | 25 of 26 | 14 | 5 | 28 | 0 | 0 | 99 of 100 | 0.0019 |

- An answer without a label counts as wrong; an LLM 'unclear' is correct only where gold is unclear.
- 'Cache hits': requests that read the system text from the prompt cache. Cost at the batch price, cache reads at 0.1 and cache writes at 1.25 times the input price.
- Round 1 is the development set. It was used to write guide v2 and prompt v2, so these numbers are for developing the prompt and are not the reported LLM accuracy (that comes from round 2).

## Next to Hoheisel et al. (2026)

| source | accuracy | F1 |
| --- | --- | --- |
| this thesis, prompt v1, claude-haiku-5-5, gold round 1 | 0.610 (0.520 to 0.710) | 0.525 (0.412 to 0.654) (macro); 0.600 (weighted) |
| this thesis, prompt v2, claude-haiku-5-5, gold round 1 | 0.740 (0.660 to 0.820) | 0.626 (0.536 to 0.725) (macro); 0.765 (weighted) |
| this thesis, prompt v3, claude-haiku-5-5, gold round 1 | 0.720 (0.630 to 0.800) | 0.632 (0.500 to 0.777) (macro); 0.719 (weighted) |
| Hoheisel et al. (2026), GPT-4.1, 100 posts, four researchers | 0.830 | 0.837 (average not stated) |

Not directly comparable: different posts, gold set, model and prompt (theirs also receives a summary of the replies); their F1 may be a weighted average, which is usually higher than macro-F1 when a label is rare.

## Crime vs not crime

Benign, grey and unclear together are 'not crime', as are answers without a label. This is the question that decides the cohort (no crime posts before the cut-off) and the target (entry into crime threads). 95% bootstrap intervals in brackets.

| prompt | accuracy | precision (crime) | recall (crime) | F1 (crime) |
| --- | --- | --- | --- | --- |
| v1 | 0.750 (0.670 to 0.840) | 0.511 (0.366 to 0.653) | 0.923 (0.800 to 1.000) | 0.658 (0.515 to 0.775) |
| v2 | 0.910 (0.850 to 0.960) | 0.758 (0.594 to 0.900) | 0.962 (0.875 to 1.000) | 0.847 (0.733 to 0.933) |
| v3 | 0.850 (0.780 to 0.920) | 0.641 (0.487 to 0.793) | 0.962 (0.875 to 1.000) | 0.769 (0.634 to 0.866) |

## Per label

| label | gold items | v1 items | v1 F1 | v2 items | v2 F1 | v3 items | v3 F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| benign | 34 | 29 | 0.76 | 25 | 0.75 | 31 | 0.80 |
| grey | 39 | 17 | 0.43 | 31 | 0.74 | 25 | 0.62 |
| crime | 26 | 47 | 0.66 | 33 | 0.85 | 39 | 0.77 |
| unclear | 1 | 7 | 0.25 | 11 | 0.17 | 5 | 0.33 |

## Confusion matrix, prompt v1 (rows: gold, columns: LLM)

| gold \ LLM | benign | grey | crime | unclear | total gold |
| --- | --- | --- | --- | --- | --- |
| benign | 24 | 4 | 2 | 4 | 34 |
| grey | 4 | 12 | 21 | 2 | 39 |
| crime | 1 | 1 | 24 | 0 | 26 |
| unclear | 0 | 0 | 0 | 1 | 1 |
| total LLM | 29 | 17 | 47 | 7 | 100 |

## Confusion matrix, prompt v2 (rows: gold, columns: LLM)

| gold \ LLM | benign | grey | crime | unclear | total gold |
| --- | --- | --- | --- | --- | --- |
| benign | 22 | 5 | 1 | 6 | 34 |
| grey | 2 | 26 | 7 | 4 | 39 |
| crime | 1 | 0 | 25 | 0 | 26 |
| unclear | 0 | 0 | 0 | 1 | 1 |
| total LLM | 25 | 31 | 33 | 11 | 100 |

## Confusion matrix, prompt v3 (rows: gold, columns: LLM)

| gold \ LLM | benign | grey | crime | unclear | total gold |
| --- | --- | --- | --- | --- | --- |
| benign | 26 | 5 | 1 | 2 | 34 |
| grey | 4 | 20 | 13 | 2 | 39 |
| crime | 1 | 0 | 25 | 0 | 26 |
| unclear | 0 | 0 | 0 | 1 | 1 |
| total LLM | 31 | 25 | 39 | 5 | 100 |

## Items wrong under at least one prompt version

47 items. Item ids refer to `data/interim/gold/gold_set_round1.csv`.

| item_id | subforum | gold | v1 | v2 | v3 |
| --- | --- | --- | --- | --- | --- |
| 5 | Currency Exchange | benign | grey | benign | grey |
| 6 | Archived | benign | crime | crime | crime |
| 10 | Combos | benign | crime | grey | grey |
| 12 | Video | benign | unclear | unclear | benign |
| 25 | Archive | benign | unclear | benign | benign |
| 38 | Archive | benign | benign | unclear | unclear |
| 45 | Archive | benign | unclear | unclear | benign |
| 56 | Support | benign | benign | unclear | benign |
| 65 | Archive | benign | grey | grey | benign |
| 66 | The Lounge | benign | benign | grey | grey |
| 67 | League of Legends | benign | grey | grey | grey |
| 70 | PHP / CSS / Javascript | benign | grey | grey | grey |
| 74 | PHP / CSS / Javascript | benign | benign | unclear | benign |
| 80 | The Lounge | benign | unclear | unclear | unclear |
| 15 | Requests | crime | grey | crime | crime |
| 18 | Configs | crime | benign | benign | benign |
| 4 | Other Leaks | grey | crime | crime | crime |
| 7 | Miscellaneous | grey | benign | unclear | unclear |
| 9 | The Lounge | grey | crime | grey | grey |
| 11 | Archived | grey | crime | grey | crime |
| 16 | Other Leaks | grey | crime | grey | grey |
| 17 | Private Crack List | grey | crime | crime | grey |
| 22 | Archived | grey | crime | unclear | crime |
| 24 | League of Legends | grey | crime | grey | grey |
| 27 | League of Legends | grey | crime | grey | grey |
| 32 | Answered | grey | grey | grey | crime |
| 33 | Archive | grey | grey | grey | benign |
| 34 | MOBA Bots | grey | crime | crime | crime |
| 35 | MOBA Bots | grey | grey | grey | benign |
| 47 | Archived | grey | crime | grey | crime |
| 49 | Archived | grey | crime | crime | crime |
| 51 | Other Leaks | grey | grey | crime | crime |
| 52 | Other Leaks | grey | crime | unclear | unclear |
| 57 | Other Leaks | grey | benign | grey | grey |
| 58 | Answered | grey | unclear | unclear | grey |
| 60 | Miscellaneous | grey | crime | crime | crime |
| 68 | Archived | grey | crime | grey | grey |
| 69 | Sellers Archive | grey | crime | grey | grey |
| 71 | Sellers Archive | grey | crime | grey | grey |
| 72 | PHP / CSS / Javascript | grey | crime | grey | grey |
| 77 | Archived | grey | crime | grey | crime |
| 86 | League of Legends | grey | crime | crime | crime |
| 88 | Archived | grey | crime | grey | grey |
| 89 | Archive | grey | benign | benign | benign |
| 91 | PHP / CSS / Javascript | grey | unclear | grey | crime |
| 95 | Archive | grey | benign | benign | benign |
| 98 | VIP Dumps | grey | crime | grey | crime |
