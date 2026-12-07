# Test run c2: the pre-declared evaluation (Phase 5)

Written by `src/07_test_c2.py`. Plan declared on 17 Nov 2026, before c2 was used. Supply design, final LLM tiers. c1: 17,483 users (6.69% positives); c2: 21,207 users, 802 positives (3.78%). Every model is refitted on all of c1 with the setting chosen on c1 and scored once on c2. 95% CIs: 1,000 bootstrap resamples of the c2 users (seed 42), the same resamples for every model (paired).

AUPRC depends on the prevalence, and the prevalence differs between c1 and c2; AUPRC / prevalence and ROC-AUC (chance 0.5 in both runs) are therefore given next to it.

## RQ1: the best configuration per algorithm on c2

| model (features) | AUPRC c2 (95% CI) | AUPRC / prevalence c2 | ROC-AUC c2 (95% CI) | F1 c2 (95% CI) | threshold (from c1) | precision@50/100/200 c2 |
| --- | --- | --- | --- | --- | --- | --- |
| Logistic regression (B + N + S) | 0.082 (0.071 to 0.096) | 2.17 | 0.664 (0.645 to 0.684) | 0.122 (0.111 to 0.134) | 0.576 | 0.240 / 0.160 / 0.160 |
| Random forest (B) | 0.071 (0.064 to 0.083) | 1.89 | 0.648 (0.627 to 0.667) | 0.118 (0.106 to 0.131) | 0.582 | 0.140 / 0.150 / 0.155 |
| XGBoost (B + S) | 0.072 (0.064 to 0.083) | 1.90 | 0.662 (0.643 to 0.682) | 0.122 (0.105 to 0.139) | 0.666 | 0.140 / 0.140 / 0.145 |
| MLP (B + S) | 0.088 (0.077 to 0.104) | 2.32 | 0.666 (0.647 to 0.685) | 0.131 (0.118 to 0.145) | 0.623 | 0.220 / 0.200 / 0.180 |
| Heuristic: grey-share slope (one feature, no training) | 0.036 (0.033 to 0.039) | 0.96 | 0.483 (0.462 to 0.503) | 0.072 (0.068 to 0.078) | -0.166 | 0.020 / 0.030 / 0.030 |
| Heuristic: recent volume (one feature, no training) | 0.070 (0.061 to 0.083) | 1.85 | 0.612 (0.591 to 0.634) | 0.125 (0.110 to 0.140) | 2.239 | 0.180 / 0.140 / 0.125 |

Chance: AUPRC = prevalence = 0.038; ROC-AUC = 0.5; precision@k = 0.038.

The two heuristics are the pre-declared baselines of Step 6 (`06_models.py`): fixed one-feature rules without training. Their c1 values are computed on the whole c1 cohort (nothing is fitted, so no folds), their F1 threshold is the best-F1 threshold on c1. They are not in the figure or in the pairwise tests between algorithms; paired differences against the primary model are in `results/activity_check.md`.

### Validation-to-test gap

| model (features) | AUPRC c1 (CV mean) | AUPRC c2 | gap (c2 - c1) | AUPRC / prevalence c1 | AUPRC / prevalence c2 | ROC-AUC c1 | ROC-AUC c2 | ROC-AUC gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic regression (B + N + S) | 0.161 | 0.082 | -0.079 | 2.40 | 2.17 | 0.695 | 0.664 | -0.031 |
| Random forest (B) | 0.160 | 0.071 | -0.088 | 2.39 | 1.89 | 0.696 | 0.648 | -0.049 |
| XGBoost (B + S) | 0.158 | 0.072 | -0.086 | 2.37 | 1.90 | 0.698 | 0.662 | -0.036 |
| MLP (B + S) | 0.157 | 0.088 | -0.070 | 2.35 | 2.32 | 0.694 | 0.666 | -0.028 |
| Heuristic: grey-share slope (one feature, no training) | 0.061 | 0.036 | -0.025 | 0.91 | 0.96 | 0.465 | 0.483 | +0.018 |
| Heuristic: recent volume (one feature, no training) | 0.128 | 0.070 | -0.058 | 1.92 | 1.85 | 0.649 | 0.612 | -0.038 |

### Paired bootstrap: differences between algorithms (AUPRC, c2)

| difference | Delta AUPRC (95% CI) | CI excludes 0 |
| --- | --- | --- |
| Logistic regression - Random forest | +0.011 (+0.003 to +0.018) | yes |
| Logistic regression - XGBoost | +0.010 (+0.004 to +0.017) | yes |
| Logistic regression - MLP | -0.006 (-0.014 to +0.001) | no |
| Random forest - XGBoost | -0.001 (-0.005 to +0.005) | no |
| Random forest - MLP | -0.016 (-0.026 to -0.008) | yes |
| XGBoost - MLP | -0.016 (-0.026 to -0.009) | yes |

![RQ1](figures/test_c2_rq1_models.png)

![Curves](figures/test_c2_rq1_curves.png)

## RQ2: feature groups, primary model (Logistic regression)

| features | number of features | setting (from c1) | AUPRC c2 (95% CI) | ROC-AUC c2 (95% CI) |
| --- | --- | --- | --- | --- |
| B | 57 | {'C': 0.001} | 0.078 (0.069 to 0.092) | 0.652 (0.633 to 0.673) |
| B + N | 69 | {'C': 0.001} | 0.078 (0.068 to 0.091) | 0.656 (0.637 to 0.677) |
| B + S | 67 | {'C': 0.001} | 0.081 (0.071 to 0.095) | 0.660 (0.641 to 0.680) |
| B + N + S | 79 | {'C': 0.001} | 0.082 (0.071 to 0.096) | 0.664 (0.645 to 0.684) |

| features | Delta AUPRC vs B (95% CI) | CI excludes 0 |
| --- | --- | --- |
| B + N | -0.0004 (-0.0029 to +0.0017) | no |
| B + S | +0.0026 (-0.0002 to +0.0055) | no |
| B + N + S | +0.0036 (-0.0002 to +0.0068) | no |

![RQ2](figures/test_c2_rq2_groups.png)

## RQ3: what drives the primary model (Logistic regression, B + N + S)

Setting from c1: {'C': 0.001}. Threshold for the confusion matrix: 0.576, chosen on c1 (best F1 on c1 out-of-fold scores).

### Largest standardised coefficients (log-odds per standard deviation)

| feature | coefficient |
| --- | --- |
| sna_reply_pagerank | +0.143 |
| beh_mo_short_reply_share_mean | -0.113 |
| sna_reply_crime_neighbours | +0.094 |
| sna_reply_out_degree | +0.092 |
| beh_mo_subforums_mean | +0.084 |
| nlp_ctx_crime_sim_mean | +0.082 |
| beh_mo_threads_mean | +0.071 |
| beh_mo_posts_recent | +0.070 |
| nlp_ctx_crime_contrast_mean | -0.067 |
| beh_wk_short_reply_share_slope | +0.065 |
| beh_mo_grey_share_mean | -0.060 |
| sna_pm_betweenness | -0.056 |
| missing: beh_tt_days_to_first_thread | -0.052 |
| beh_tenure_days | -0.052 |
| beh_wk_threads_slope | +0.051 |

### Mean |SHAP| on c2 (top 15)

| feature | mean |SHAP| (log-odds) |
| --- | --- |
| beh_tenure_days | 0.0898 |
| sna_reply_crime_neighbours | 0.0881 |
| sna_reply_out_degree | 0.0861 |
| beh_mo_short_reply_share_mean | 0.0858 |
| sna_reply_pagerank | 0.0826 |
| nlp_ctx_crime_sim_mean | 0.0712 |
| beh_mo_subforums_mean | 0.0709 |
| beh_mo_posts_recent | 0.0611 |
| nlp_ctx_crime_contrast_mean | 0.0531 |
| beh_tt_posts_first_14d | 0.0469 |
| missing: beh_tt_days_to_first_thread | 0.0438 |
| beh_mo_grey_share_mean | 0.0390 |
| beh_mo_posts_mean | 0.0384 |
| beh_mo_threads_mean | 0.0365 |
| beh_mo_short_reply_share_change | 0.0354 |

SHAP values of a linear model with independent features equal coefficient x (value - background mean); the code checks this. Background: c1 (up to 1,000 users).

![Coefficients](figures/test_c2_rq3_coefficients.png)

![SHAP](figures/test_c2_rq3_shap.png)

### Confusion matrix on c2

| | predicted: no | predicted: starts |
| --- | --- | --- |
| true: no | 15,548 | 4,857 |
| true: starts | 435 | 367 |

Precision 0.070, recall 0.458, F1 0.122.

![Confusion matrix](figures/confusion_matrix_apa.png)

### Error rates by subgroup (95% bootstrap CIs)

New = joined in the c2 feature window (2015-08-01 to 2016-01-01); long-term = joined before it. Consumer = replied in a crime thread before the cut-off.

| split | group | users | positives | prevalence | AUPRC | FPR (95% CI) | FNR (95% CI) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| tenure | long-term (joined before it) | 6,273 | 243 | 0.039 | 0.075 | 0.256 (0.243 to 0.266) | 0.560 (0.500 to 0.621) |
| tenure | new (joined in the feature window) | 14,934 | 559 | 0.037 | 0.085 | 0.231 (0.224 to 0.238) | 0.535 (0.493 to 0.574) |
| crime consumption | consumer (replied in crime threads) | 19,915 | 770 | 0.039 | 0.083 | 0.252 (0.245 to 0.258) | 0.531 (0.496 to 0.565) |
| crime consumption | non-consumer | 1,292 | 32 | 0.025 | 0.119 | 0.029 (0.020 to 0.038) | 0.812 (0.656 to 0.938) |
| runs | c2 only | 18,104 | 680 | 0.038 | 0.086 | 0.230 (0.223 to 0.236) | 0.538 (0.500 to 0.576) |
| runs | in both runs (also in the c1 cohort) | 3,103 | 122 | 0.039 | 0.064 | 0.287 (0.271 to 0.302) | 0.566 (0.474 to 0.650) |

![Error rates](figures/test_c2_rq3_error_rates.png)

### SHAP profile: false negatives against true positives (top 10 features)

| users | feature | true positives | false negatives | mean SHAP, true positives | mean SHAP, false negatives |
| --- | --- | --- | --- | --- | --- |
| all | beh_tenure_days | 367 | 435 | -0.065 | -0.069 |
| all | sna_reply_crime_neighbours | 367 | 435 | +0.162 | -0.004 |
| all | sna_reply_out_degree | 367 | 435 | +0.148 | -0.000 |
| all | beh_mo_short_reply_share_mean | 367 | 435 | +0.005 | +0.021 |
| all | sna_reply_pagerank | 367 | 435 | +0.173 | -0.017 |
| all | nlp_ctx_crime_sim_mean | 367 | 435 | +0.083 | -0.021 |
| all | beh_mo_subforums_mean | 367 | 435 | +0.110 | -0.024 |
| all | beh_mo_posts_recent | 367 | 435 | +0.088 | -0.024 |
| all | nlp_ctx_crime_contrast_mean | 367 | 435 | -0.013 | -0.010 |
| all | beh_tt_posts_first_14d | 367 | 435 | +0.056 | -0.003 |
| long-term (joined before it) | beh_tenure_days | 107 | 136 | -0.196 | -0.210 |
| long-term (joined before it) | sna_reply_crime_neighbours | 107 | 136 | +0.174 | +0.006 |
| long-term (joined before it) | sna_reply_out_degree | 107 | 136 | +0.150 | +0.012 |
| long-term (joined before it) | beh_mo_short_reply_share_mean | 107 | 136 | -0.005 | +0.028 |
| long-term (joined before it) | sna_reply_pagerank | 107 | 136 | +0.203 | -0.012 |
| long-term (joined before it) | nlp_ctx_crime_sim_mean | 107 | 136 | +0.064 | -0.031 |
| long-term (joined before it) | beh_mo_subforums_mean | 107 | 136 | +0.048 | -0.059 |
| long-term (joined before it) | beh_mo_posts_recent | 107 | 136 | +0.059 | -0.047 |
| long-term (joined before it) | nlp_ctx_crime_contrast_mean | 107 | 136 | -0.018 | -0.005 |
| long-term (joined before it) | beh_tt_posts_first_14d | 107 | 136 | +0.039 | -0.004 |
| new (joined in the feature window) | beh_tenure_days | 260 | 299 | -0.011 | -0.006 |
| new (joined in the feature window) | sna_reply_crime_neighbours | 260 | 299 | +0.157 | -0.008 |
| new (joined in the feature window) | sna_reply_out_degree | 260 | 299 | +0.147 | -0.006 |
| new (joined in the feature window) | beh_mo_short_reply_share_mean | 260 | 299 | +0.009 | +0.018 |
| new (joined in the feature window) | sna_reply_pagerank | 260 | 299 | +0.162 | -0.019 |
| new (joined in the feature window) | nlp_ctx_crime_sim_mean | 260 | 299 | +0.090 | -0.017 |
| new (joined in the feature window) | beh_mo_subforums_mean | 260 | 299 | +0.136 | -0.008 |
| new (joined in the feature window) | beh_mo_posts_recent | 260 | 299 | +0.100 | -0.013 |
| new (joined in the feature window) | nlp_ctx_crime_contrast_mean | 260 | 299 | -0.012 | -0.012 |
| new (joined in the feature window) | beh_tt_posts_first_14d | 260 | 299 | +0.063 | -0.003 |

## Pre-declared secondary analyses

All with the primary model (Logistic regression, setting {'C': 0.001}).

| analysis | users c2 | positives c2 | prevalence | AUPRC c2 (95% CI) | AUPRC / prevalence | ROC-AUC c2 (95% CI) | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| main target (reference) | 21,207 | 802 | 0.038 | 0.082 (0.071 to 0.096) | 2.17 | 0.664 (0.645 to 0.684) | primary model as in RQ3 |
| secondary target: crime thread with >= 3 repliers | 21,207 | 485 | 0.023 | 0.049 (0.040 to 0.061) | 2.13 | 0.650 (0.625 to 0.674) | scored with the main scores; recall@50/100/200: 0.012 / 0.016 / 0.043 |
| sensitivity: >= 2 crime threads started | 21,207 | 293 | 0.014 | 0.042 (0.033 to 0.058) | 3.06 | 0.708 (0.677 to 0.737) | primary model retrained on c1 with this target |
| sensitivity: request subforums as grey | 21,465 | 777 | 0.036 | 0.079 (0.069 to 0.094) | 2.20 | 0.668 (0.648 to 0.687) | own cohort and target from the recoded tiers; primary model retrained on its c1 |
| design comparison: entry design | 1,292 | 361 | 0.279 | 0.332 (0.292 to 0.379) | 1.19 | 0.556 (0.521 to 0.591) | entry cohort and target; primary model with the entry design's B+N+S (73 features), retrained on its c1 (2,197 users) |
