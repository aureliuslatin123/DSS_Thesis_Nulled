# Cohort and labels: provisional tiers against the final LLM tiers (Step 4b)

Written by `src/04b_compare_tiers.py`. Counts only, no modelling. Entry = at least m posts in crime threads in the label window (main analysis m = 3); provider = entrant who started a crime thread. The cohort excludes users with any crime-thread post before the cut-off, so a tier source with more crime threads gives a smaller cohort. Churn = active in the feature window but not in the label window; it does not depend on the tiers.

| variant | run | active in feature window | not active in label window (churn) | active in both windows | removed: crime post before cut-off | cohort | entry | entry % | provider | provider % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| provisional | c1 | 64,459 | 45,284 | 19,175 | 8,511 | 10,664 | 1,054 | 9.88 | 120 | 1.13 |
| provisional | c2 | 159,565 | 134,579 | 24,986 | 14,299 | 10,687 | 781 | 7.31 | 60 | 0.56 |
| final (LLM) | c1 | 64,459 | 45,284 | 19,175 | 16,978 | 2,197 | 713 | 32.45 | 57 | 2.59 |
| final (LLM) | c2 | 159,565 | 134,579 | 24,986 | 23,694 | 1,292 | 361 | 27.94 | 28 | 2.17 |
| final, m = 5 | c1 | 64,459 | 45,284 | 19,175 | 16,978 | 2,197 | 383 | 17.43 | 51 | 2.32 |
| final, m = 5 | c2 | 159,565 | 134,579 | 24,986 | 23,694 | 1,292 | 178 | 13.78 | 24 | 1.86 |
| final, requests as grey | c1 | 64,459 | 45,284 | 19,175 | 16,946 | 2,229 | 716 | 32.12 | 52 | 2.33 |
| final, requests as grey | c2 | 159,565 | 134,579 | 24,986 | 23,646 | 1,340 | 371 | 27.69 | 28 | 2.09 |
