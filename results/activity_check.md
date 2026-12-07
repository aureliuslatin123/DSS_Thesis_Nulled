# Activity check: baselines and thread starters (c2)

Written by `src/12_activity_check.py`. Supply design, final tiers. c2: 21,207 users, 802 starters of a crime thread (prevalence 0.038). Primary model Logistic regression (B + N + S, setting {'C': 0.001}), refitted on all of c1 as in `07_test_c2.py`. 95% CIs: the same 1,000 bootstrap resamples of c2 users as in 07 (paired).

## A. Baselines on c2 (fixed rules, no training)

Each rule ranks users by one feature, higher = riskier; the direction was fixed in advance and nothing is fitted, so no setting is chosen on c2. The two heuristics are the ones pre-declared heuristic baselines (`06_models.py`). The two single-feature rules were added post hoc, after the c2 run. Ties are broken at random with the fixed seed of 07 for precision@k; AUPRC and ROC-AUC treat ties as ties.

| ranking | AUPRC c2 (95% CI) | AUPRC / prevalence | ROC-AUC c2 (95% CI) | precision@50 c2 (95% CI) | precision@100 c2 (95% CI) | c1 AUPRC / ROC-AUC (reference) |
| --- | --- | --- | --- | --- | --- | --- |
| Primary model: Logistic regression (B + N + S) | 0.082 (0.071 to 0.096) | 2.17 | 0.664 (0.645 to 0.684) | 0.240 (0.120 to 0.340) | 0.160 (0.100 to 0.240) | 0.161 / 0.695 (nested CV mean) |
| Threads started per month (mean) | 0.061 (0.053 to 0.074) | 1.63 | 0.582 (0.566 to 0.600) | 0.240 (0.120 to 0.380) | 0.180 (0.100 to 0.270) | 0.101 / 0.589 (whole cohort) |
| Posts per month (mean) | 0.069 (0.060 to 0.082) | 1.82 | 0.607 (0.587 to 0.628) | 0.180 (0.080 to 0.300) | 0.170 (0.110 to 0.250) | 0.123 / 0.652 (whole cohort) |
| Heuristic (pre-declared): grey-share slope | 0.036 (0.033 to 0.039) | 0.96 | 0.483 (0.462 to 0.503) | 0.020 (0.000 to 0.060) | 0.030 (0.000 to 0.070) | 0.061 / 0.465 (whole cohort) |
| Heuristic (pre-declared): recent volume | 0.070 (0.061 to 0.083) | 1.85 | 0.612 (0.591 to 0.634) | 0.180 (0.080 to 0.300) | 0.140 (0.080 to 0.220) | 0.128 / 0.649 (whole cohort) |

Chance: AUPRC = precision@k = 0.038; ROC-AUC = 0.5. Share of c2 users at value 0 (no activity of that kind in any observed month): threads started per month (mean) 85.1%; posts per month (mean) 0.0%.

### Paired bootstrap: primary model minus each rule

| primary model minus | Delta AUPRC (95% CI) | AUPRC: CI excludes 0 | Delta ROC-AUC (95% CI) | ROC-AUC: CI excludes 0 | Delta precision@50 (95% CI) | Delta precision@100 (95% CI) |
| --- | --- | --- | --- | --- | --- | --- |
| Threads started per month (mean) | +0.0205 (+0.0092 to +0.0309) | yes | +0.0813 (+0.0657 to +0.0973) | yes | +0.000 (-0.180 to +0.140) | -0.020 (-0.110 to +0.080) |
| Posts per month (mean) | +0.0133 (+0.0027 to +0.0232) | yes | +0.0565 (+0.0429 to +0.0712) | yes | +0.060 (-0.100 to +0.200) | -0.010 (-0.100 to +0.090) |
| Heuristic (pre-declared): grey-share slope | +0.0459 (+0.0357 to +0.0589) | yes | +0.1810 (+0.1516 to +0.2086) | yes | +0.220 (+0.100 to +0.340) | +0.130 (+0.060 to +0.220) |
| Heuristic (pre-declared): recent volume | +0.0122 (+0.0009 to +0.0227) | yes | +0.0518 (+0.0364 to +0.0671) | yes | +0.060 (-0.120 to +0.200) | +0.020 (-0.060 to +0.120) |

## B. EXPLORATORY, POST-HOC: separating crime from non-crime thread starters

Decided after the c2 results were seen; not part of the pre-declared plan. Subgroup: c2 cohort users who started at least one thread (any tier) in the label window. Question: given that a user starts threads, does the primary score tell whether one of them is a crime thread? Threads with tier unknown count as not crime. Bootstrap: 1,000 resamples of the subgroup users (seed of 07).

| users who started >= 1 thread in the label window | of them with >= 1 crime thread (prevalence) | AUPRC (95% CI) | AUPRC / prevalence | ROC-AUC (95% CI) |
| --- | --- | --- | --- | --- |
| 2,061 of 21,207 | 802 (0.389) | 0.387 (0.359 to 0.417) | 1.00 | 0.494 (0.469 to 0.519) |

### Crime share of the threads started in the label window: top 100 vs other thread starters

47 of the top 100 started at least one thread in the label window.

| group | users | threads started | of which crime | crime share, pooled (crime threads / threads) | crime share, mean per user | users with >= 1 crime thread |
| --- | --- | --- | --- | --- | --- | --- |
| top 100, thread starters | 47 | 288 | 58 | 0.201 | 0.147 | 0.340 |
| outside the top 100, thread starters | 2,014 | 5,669 | 1,595 | 0.281 | 0.270 | 0.390 |
