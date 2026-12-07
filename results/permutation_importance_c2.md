# Permutation importance on c2, primary model (Step 8, RQ3)

Written by `src/08_permutation_importance.py`. Primary model Logistic regression (B + N + S, setting {'C': 0.001}), refitted on all of c1 as in `07_test_c2.py`; c2 AUPRC without shuffling 0.082. Each feature shuffled 10 times on c2 (seed 42); importance = mean drop in AUPRC. SHAP and coefficient of the same model next to it.

| feature | mean AUPRC drop | SD | mean |SHAP| | coefficient | rank, permutation | rank, SHAP |
| --- | --- | --- | --- | --- | --- | --- |
| beh_mo_threads_change | +0.0062 | 0.0006 | 0.0217 | +0.041 | 1 | 27 |
| beh_mo_threads_mean | +0.0052 | 0.0007 | 0.0351 | +0.071 | 2 | 13 |
| sna_reply_pagerank | +0.0037 | 0.0018 | 0.0848 | +0.143 | 3 | 5 |
| sna_pm_crime_neighbours | +0.0033 | 0.0005 | 0.0290 | +0.045 | 4 | 17 |
| beh_tenure_days | +0.0031 | 0.0009 | 0.0901 | -0.052 | 5 | 1 |
| beh_mo_short_reply_share_mean | +0.0027 | 0.0011 | 0.0859 | -0.113 | 6 | 4 |
| nlp_ctx_crime_sim_mean | +0.0027 | 0.0009 | 0.0704 | +0.082 | 7 | 6 |
| beh_mo_subforums_mean | +0.0027 | 0.0011 | 0.0702 | +0.084 | 8 | 7 |
| beh_mo_posts_recent | +0.0022 | 0.0009 | 0.0604 | +0.070 | 9 | 8 |
| beh_wk_threads_slope | +0.0022 | 0.0003 | 0.0113 | +0.051 | 10 | 47 |
| beh_tt_days_to_first_thread | +0.0021 | 0.0012 | 0.0102 | +0.015 | 11 | 51 |
| nlp_ctx_crime_sim_slope | +0.0019 | 0.0006 | 0.0242 | +0.048 | 12 | 22 |
| nlp_crime_sim_change | +0.0018 | 0.0006 | 0.0194 | -0.038 | 13 | 32 |
| beh_mo_replies_received_mean | +0.0018 | 0.0005 | 0.0183 | +0.038 | 14 | 33 |
| sna_pm_pagerank | +0.0017 | 0.0003 | 0.0225 | +0.034 | 15 | 26 |
| beh_mo_crime_share_mean | +0.0015 | 0.0003 | 0.0245 | +0.037 | 16 | 21 |
| beh_mo_crime_replies_mean | +0.0014 | 0.0005 | 0.0300 | +0.038 | 17 | 15 |
| sna_pm_out_degree | +0.0014 | 0.0002 | 0.0113 | +0.018 | 18 | 46 |
| beh_wk_posts_slope | +0.0014 | 0.0004 | 0.0151 | +0.026 | 19 | 41 |
| sna_reply_in_degree | +0.0013 | 0.0005 | 0.0238 | -0.036 | 20 | 24 |

- Rank correlation (Spearman) between permutation importance and mean |SHAP| over all 79 features: 0.51.
- 17 features have a negative mean drop: shuffling them makes c2 slightly better, i.e. they add only noise on c2.
- Correlated features share information (for example out-degree, PageRank and crime-active neighbours in the reply network), so each one alone loses little when shuffled.

![Permutation importance](figures/test_c2_rq3_permutation.png)
