# Design comparison: entry (previous design) and supply escalation (main design)

Written by `src/06b_design_comparison.py`. Final LLM thread tiers unless stated. Models: cross-validation inside c1 only; c2 is counted, never modelled. The supply design became the main design on 17 Nov 2026; the entry design is kept for this comparison only.

| | Entry (previous design) | Supply escalation (main design) |
| --- | --- | --- |
| Cohort at cut-off | active in feature and label window; NO post in a crime thread before the cut-off | active in feature and label window; never STARTED a crime thread before the cut-off (crime replies allowed) |
| Target | at least 3 posts in crime threads in the label window | starts at least 1 crime thread in the label window |
| Sensitivity | m = 5; requests as grey | at least 2 crime threads; a crime thread with at least 3 repliers; requests as grey |
| Secondary outcome (scored, not modelled) | provider (entrant who starts a crime thread) | crime thread with at least 3 repliers |
| Extra features | none | monthly crime replies and crime share (mean, change, slope); crime-active neighbours in the reply network |

## Cohorts and positives

| design | tiers | run | cohort | target | positives | prevalence % |
| --- | --- | --- | --- | --- | --- | --- |
| entry (current) | final LLM tiers | c1 | 2,197 | entry, m = 3 | 713 | 32.45 |
| entry (current) | final LLM tiers | c1 | 2,197 | entry, m = 5 (sensitivity a) | 383 | 17.43 |
| entry (current) | final LLM tiers | c1 | 2,197 | provider (secondary) | 57 | 2.59 |
| entry (current) | final LLM tiers | c2 | 1,292 | entry, m = 3 | 361 | 27.94 |
| entry (current) | final LLM tiers | c2 | 1,292 | entry, m = 5 (sensitivity a) | 178 | 13.78 |
| entry (current) | final LLM tiers | c2 | 1,292 | provider (secondary) | 28 | 2.17 |
| supply (proposal) | final LLM tiers | c1 | 17,483 | starts >= 1 crime thread (main) | 1,169 | 6.69 |
| supply (proposal) | final LLM tiers | c1 | 17,483 | starts >= 2 crime threads (sensitivity) | 432 | 2.47 |
| supply (proposal) | final LLM tiers | c1 | 17,483 | crime thread with >= 3 repliers (sensitivity) | 881 | 5.04 |
| supply (proposal) | final LLM tiers | c2 | 21,207 | starts >= 1 crime thread (main) | 802 | 3.78 |
| supply (proposal) | final LLM tiers | c2 | 21,207 | starts >= 2 crime threads (sensitivity) | 293 | 1.38 |
| supply (proposal) | final LLM tiers | c2 | 21,207 | crime thread with >= 3 repliers (sensitivity) | 485 | 2.29 |
| entry (current) | requests as grey (sensitivity b) | c1 | 2,229 | entry, m = 3 | 716 | 32.12 |
| entry (current) | requests as grey (sensitivity b) | c1 | 2,229 | entry, m = 5 (sensitivity a) | 385 | 17.27 |
| entry (current) | requests as grey (sensitivity b) | c1 | 2,229 | provider (secondary) | 52 | 2.33 |
| entry (current) | requests as grey (sensitivity b) | c2 | 1,340 | entry, m = 3 | 371 | 27.69 |
| entry (current) | requests as grey (sensitivity b) | c2 | 1,340 | entry, m = 5 (sensitivity a) | 182 | 13.58 |
| entry (current) | requests as grey (sensitivity b) | c2 | 1,340 | provider (secondary) | 28 | 2.09 |
| supply (proposal) | requests as grey (sensitivity b) | c1 | 17,670 | starts >= 1 crime thread (main) | 1,147 | 6.49 |
| supply (proposal) | requests as grey (sensitivity b) | c1 | 17,670 | starts >= 2 crime threads (sensitivity) | 423 | 2.39 |
| supply (proposal) | requests as grey (sensitivity b) | c1 | 17,670 | crime thread with >= 3 repliers (sensitivity) | 886 | 5.01 |
| supply (proposal) | requests as grey (sensitivity b) | c2 | 21,465 | starts >= 1 crime thread (main) | 777 | 3.62 |
| supply (proposal) | requests as grey (sensitivity b) | c2 | 21,465 | starts >= 2 crime threads (sensitivity) | 281 | 1.31 |
| supply (proposal) | requests as grey (sensitivity b) | c2 | 21,465 | crime thread with >= 3 repliers (sensitivity) | 491 | 2.29 |

- Supply cohort users who replied in crime threads before the cut-off: c1: 15,286 of 17,483 (87.4%); c2: 19,915 of 21,207 (93.9%).

## Pilot models, entry design (c1 cross-validation)

AUPRC of random guessing = prevalence.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) |
| --- | --- | --- | --- | --- | --- | --- |
| B (behavioural) | 51 | Logistic regression | 0.399 +/- 0.039 | 0.325 | 1.23 | 0.562 +/- 0.020 |
| B (behavioural) | 51 | XGBoost | 0.397 +/- 0.026 | 0.325 | 1.22 | 0.578 +/- 0.024 |
| B + N (NLP) | 57 | Logistic regression | 0.402 +/- 0.038 | 0.325 | 1.24 | 0.571 +/- 0.021 |
| B + N (NLP) | 57 | XGBoost | 0.398 +/- 0.024 | 0.325 | 1.23 | 0.584 +/- 0.023 |
| B + S (SNA) | 53 | Logistic regression | 0.410 +/- 0.036 | 0.325 | 1.26 | 0.584 +/- 0.018 |
| B + S (SNA) | 53 | XGBoost | 0.401 +/- 0.025 | 0.325 | 1.24 | 0.588 +/- 0.017 |
| B + N + S | 59 | Logistic regression | 0.408 +/- 0.035 | 0.325 | 1.26 | 0.586 +/- 0.018 |
| B + N + S | 59 | XGBoost | 0.402 +/- 0.028 | 0.325 | 1.24 | 0.589 +/- 0.022 |

Top k of the entry ranking:

| features | model | entry precision@50/100/200 | provider precision@50/100/200 | provider recall@50/100/200 | provider AUPRC from entry scores |
| --- | --- | --- | --- | --- | --- |
| CHANCE (random ranking) |  | 0.325 at every k | 0.026 at every k | 0.023 / 0.046 / 0.091 | 0.026 |
| (none: fixed rule) | Heuristic: grey-share slope | 0.280 / 0.350 / 0.280 | 0.000 / 0.020 / 0.010 | 0.000 / 0.035 / 0.035 | 0.024 |
| (none: fixed rule) | Heuristic: recent volume | 0.440 / 0.450 / 0.405 | 0.020 / 0.050 / 0.050 | 0.018 / 0.088 / 0.175 | 0.032 |
| Monthly (calendar clock) | Logistic regression | 0.540 / 0.510 / 0.460 | 0.040 / 0.040 / 0.040 | 0.035 / 0.070 / 0.140 | 0.041 |
| Monthly (calendar clock) | XGBoost | 0.520 / 0.390 / 0.415 | 0.060 / 0.050 / 0.040 | 0.053 / 0.088 / 0.140 | 0.041 |
| Weekly + time-to (own clock) | Logistic regression | 0.420 / 0.500 / 0.485 | 0.020 / 0.050 / 0.050 | 0.018 / 0.088 / 0.175 | 0.042 |
| Weekly + time-to (own clock) | XGBoost | 0.440 / 0.450 / 0.460 | 0.020 / 0.060 / 0.050 | 0.018 / 0.105 / 0.175 | 0.041 |
| Monthly + weekly + time-to | Logistic regression | 0.520 / 0.460 / 0.475 | 0.020 / 0.050 / 0.045 | 0.018 / 0.088 / 0.158 | 0.041 |
| Monthly + weekly + time-to | XGBoost | 0.360 / 0.410 / 0.445 | 0.020 / 0.060 / 0.065 | 0.018 / 0.105 / 0.228 | 0.044 |
| B (behavioural) | Logistic regression | 0.520 / 0.460 / 0.475 | 0.020 / 0.050 / 0.045 | 0.018 / 0.088 / 0.158 | 0.041 |
| B (behavioural) | XGBoost | 0.360 / 0.410 / 0.445 | 0.020 / 0.060 / 0.065 | 0.018 / 0.105 / 0.228 | 0.044 |
| B + N (NLP) | Logistic regression | 0.480 / 0.460 / 0.475 | 0.020 / 0.040 / 0.045 | 0.018 / 0.070 / 0.158 | 0.039 |
| B + N (NLP) | XGBoost | 0.340 / 0.410 / 0.430 | 0.040 / 0.040 / 0.050 | 0.035 / 0.070 / 0.175 | 0.041 |
| B + S (SNA) | Logistic regression | 0.480 / 0.470 / 0.455 | 0.020 / 0.070 / 0.050 | 0.018 / 0.123 / 0.175 | 0.046 |
| B + S (SNA) | XGBoost | 0.380 / 0.390 / 0.455 | 0.040 / 0.040 / 0.060 | 0.035 / 0.070 / 0.211 | 0.044 |
| B + N + S | Logistic regression | 0.460 / 0.470 / 0.440 | 0.020 / 0.060 / 0.040 | 0.018 / 0.105 / 0.140 | 0.043 |
| B + N + S | XGBoost | 0.280 / 0.330 / 0.410 | 0.040 / 0.030 / 0.040 | 0.035 / 0.053 / 0.140 | 0.040 |

Shuffled-label check:

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) |
| --- | --- | --- | --- | --- | --- | --- |
| all behavioural, SHUFFLED labels | 51 | Logistic regression | 0.327 +/- 0.026 | 0.325 | 1.01 | 0.490 +/- 0.009 |
| all behavioural, SHUFFLED labels | 51 | XGBoost | 0.320 +/- 0.022 | 0.325 | 0.99 | 0.494 +/- 0.017 |

## Pilot models, supply design (c1 cross-validation)

AUPRC of random guessing = prevalence.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) |
| --- | --- | --- | --- | --- | --- | --- |
| B (behavioural) | 57 | Logistic regression | 0.153 +/- 0.009 | 0.067 | 2.28 | 0.687 +/- 0.008 |
| B (behavioural) | 57 | XGBoost | 0.135 +/- 0.007 | 0.067 | 2.03 | 0.657 +/- 0.010 |
| B + N (NLP) | 63 | Logistic regression | 0.151 +/- 0.009 | 0.067 | 2.26 | 0.684 +/- 0.011 |
| B + N (NLP) | 63 | XGBoost | 0.134 +/- 0.004 | 0.067 | 2.01 | 0.655 +/- 0.012 |
| B + S (SNA) | 67 | Logistic regression | 0.155 +/- 0.007 | 0.067 | 2.33 | 0.687 +/- 0.011 |
| B + S (SNA) | 67 | XGBoost | 0.133 +/- 0.010 | 0.067 | 1.98 | 0.651 +/- 0.010 |
| B + N + S | 73 | Logistic regression | 0.154 +/- 0.008 | 0.067 | 2.30 | 0.685 +/- 0.014 |
| B + N + S | 73 | XGBoost | 0.135 +/- 0.006 | 0.067 | 2.02 | 0.660 +/- 0.012 |

Top k of the supply ranking:

| features | model | supply precision@50/100/200 | supply-r3 precision@50/100/200 | supply-r3 recall@50/100/200 | supply-r3 AUPRC from supply scores |
| --- | --- | --- | --- | --- | --- |
| CHANCE (random ranking) |  | 0.067 at every k | 0.050 at every k | 0.003 / 0.006 / 0.011 | 0.050 |
| (none: fixed rule) | Heuristic: grey-share slope | 0.100 / 0.090 / 0.060 | 0.080 / 0.080 / 0.045 | 0.005 / 0.009 / 0.010 | 0.046 |
| (none: fixed rule) | Heuristic: recent volume | 0.220 / 0.240 / 0.240 | 0.160 / 0.170 / 0.180 | 0.009 / 0.019 / 0.041 | 0.099 |
| Monthly (calendar clock) | Logistic regression | 0.240 / 0.230 / 0.225 | 0.160 / 0.160 / 0.170 | 0.009 / 0.018 / 0.039 | 0.115 |
| Monthly (calendar clock) | XGBoost | 0.280 / 0.250 / 0.245 | 0.200 / 0.210 / 0.195 | 0.011 / 0.024 / 0.044 | 0.102 |
| Weekly + time-to (own clock) | Logistic regression | 0.320 / 0.280 / 0.240 | 0.260 / 0.220 / 0.190 | 0.015 / 0.025 / 0.043 | 0.113 |
| Weekly + time-to (own clock) | XGBoost | 0.260 / 0.270 / 0.230 | 0.200 / 0.220 / 0.185 | 0.011 / 0.025 / 0.042 | 0.101 |
| Monthly + weekly + time-to | Logistic regression | 0.160 / 0.230 / 0.275 | 0.120 / 0.170 / 0.215 | 0.007 / 0.019 / 0.049 | 0.118 |
| Monthly + weekly + time-to | XGBoost | 0.220 / 0.250 / 0.240 | 0.180 / 0.180 / 0.180 | 0.010 / 0.020 / 0.041 | 0.103 |
| B (behavioural) | Logistic regression | 0.160 / 0.230 / 0.275 | 0.120 / 0.170 / 0.215 | 0.007 / 0.019 / 0.049 | 0.118 |
| B (behavioural) | XGBoost | 0.220 / 0.250 / 0.240 | 0.180 / 0.180 / 0.180 | 0.010 / 0.020 / 0.041 | 0.103 |
| B + N (NLP) | Logistic regression | 0.160 / 0.220 / 0.270 | 0.100 / 0.160 / 0.215 | 0.006 / 0.018 / 0.049 | 0.116 |
| B + N (NLP) | XGBoost | 0.220 / 0.220 / 0.220 | 0.100 / 0.140 / 0.170 | 0.006 / 0.016 / 0.039 | 0.103 |
| B + S (SNA) | Logistic regression | 0.240 / 0.230 / 0.260 | 0.180 / 0.180 / 0.205 | 0.010 / 0.020 / 0.047 | 0.118 |
| B + S (SNA) | XGBoost | 0.220 / 0.240 / 0.240 | 0.160 / 0.190 / 0.195 | 0.009 / 0.022 / 0.044 | 0.103 |
| B + N + S | Logistic regression | 0.240 / 0.250 / 0.255 | 0.180 / 0.200 / 0.200 | 0.010 / 0.023 / 0.045 | 0.116 |
| B + N + S | XGBoost | 0.160 / 0.220 / 0.220 | 0.080 / 0.140 / 0.175 | 0.005 / 0.016 / 0.040 | 0.103 |

Shuffled-label check:

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) |
| --- | --- | --- | --- | --- | --- | --- |
| all behavioural, SHUFFLED labels | 57 | Logistic regression | 0.070 +/- 0.007 | 0.067 | 1.05 | 0.509 +/- 0.014 |
| all behavioural, SHUFFLED labels | 57 | XGBoost | 0.068 +/- 0.006 | 0.067 | 1.02 | 0.499 +/- 0.024 |
