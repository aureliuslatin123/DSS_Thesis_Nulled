# RQ2 with all feature groups, and the overlap of behavioural and network features

Written by `src/07b_rq2_all_groups.py`. Primary model: Logistic regression. The sets N, S and N + S were **added on 17 Nov 2026, after the first c2 evaluation**, to complete the original RQ2 plan ("separately and combined"). Their settings were chosen on c1 only with the same nested cross-validation (`src/06d_rq2_extra_sets.py`); the pre-declared sets and their settings are unchanged. Every set is refitted on all of c1 and scored once on c2 (21,207 users, 802 positives, chance AUPRC 0.038; c1 chance 0.067). 95% CIs: 1,000 bootstrap resamples of c2 users (seed 42), the same for every set, so the differences against B are paired. * = the CI excludes 0.

B = behavioural, N = NLP (own text and thread context), S = reply and PM network.

## All feature sets on c2

| features | status | number of features | setting (from c1) | c1 CV AUPRC (x chance) | c1 CV ROC-AUC | AUPRC c2 (95% CI) | x chance c2 | ROC-AUC c2 (95% CI) | Delta AUPRC vs B (95% CI) | Delta ROC-AUC vs B (95% CI) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B | pre-declared | 57 | {'C': 0.001} | 0.157 (2.35) | 0.691 | 0.078 (0.069 to 0.092) | 2.07 | 0.652 (0.633 to 0.673) | reference | reference |
| N | added | 12 | {'C': 0.01} | 0.141 (2.11) | 0.664 | 0.068 (0.060 to 0.081) | 1.79 | 0.631 (0.612 to 0.651) | -0.0106 (-0.0198 to -0.0020) * | -0.0219 (-0.0364 to -0.0067) * |
| S | added | 10 | {'C': 0.003} | 0.144 (2.15) | 0.682 | 0.068 (0.061 to 0.079) | 1.81 | 0.641 (0.621 to 0.660) | -0.0102 (-0.0183 to -0.0033) * | -0.0118 (-0.0232 to +0.0004) |
| N + S | added | 22 | {'C': 0.001} | 0.150 (2.24) | 0.683 | 0.077 (0.068 to 0.090) | 2.04 | 0.652 (0.632 to 0.672) | -0.0014 (-0.0090 to +0.0069) | -0.0005 (-0.0122 to +0.0112) |
| B + N | pre-declared | 69 | {'C': 0.001} | 0.159 (2.38) | 0.691 | 0.078 (0.068 to 0.091) | 2.06 | 0.656 (0.637 to 0.677) | -0.0004 (-0.0029 to +0.0017) | +0.0034 (-0.0014 to +0.0082) |
| B + S | pre-declared | 67 | {'C': 0.001} | 0.160 (2.39) | 0.695 | 0.081 (0.071 to 0.095) | 2.14 | 0.660 (0.641 to 0.680) | +0.0026 (-0.0002 to +0.0055) | +0.0076 (+0.0023 to +0.0129) * |
| B + N + S | pre-declared | 79 | {'C': 0.001} | 0.161 (2.40) | 0.695 | 0.082 (0.071 to 0.096) | 2.17 | 0.664 (0.645 to 0.684) | +0.0036 (-0.0002 to +0.0068) | +0.0112 (+0.0049 to +0.0177) * |

![RQ2, all groups](figures/test_c2_rq2_all_groups.png)

## Do network features overlap with behavioural features?

R^2 of each network feature predicted from all 57 behavioural features (linear regression, fitted on c1; the c2 value is out of time). Median R^2: c1 0.52, c2 0.28; range c1 0.26 to 0.92. 5 of 10 network features have R^2 >= 0.5 on c1.

| network feature | R^2 c1 | R^2 c2 | most correlated behavioural feature | Spearman c1 |
| --- | --- | --- | --- | --- |
| sna_reply_in_degree | 0.92 | 0.82 | beh_mo_replies_received_mean | 1.00 |
| sna_reply_crime_neighbours | 0.90 | 0.81 | beh_mo_posts_mean | 0.75 |
| sna_reply_out_degree | 0.90 | 0.79 | beh_mo_posts_mean | 0.75 |
| sna_reply_betweenness | 0.66 | 0.54 | beh_mo_replies_received_mean | 0.91 |
| sna_reply_pagerank | 0.65 | 0.51 | beh_mo_replies_received_mean | 0.78 |
| sna_pm_crime_neighbours | 0.38 | 0.02 | beh_mo_threads_mean | 0.40 |
| sna_pm_out_degree | 0.36 | 0.01 | beh_mo_threads_mean | 0.38 |
| sna_pm_in_degree | 0.36 | 0.01 | beh_mo_threads_mean | 0.39 |
| sna_pm_pagerank | 0.34 | 0.06 | beh_mo_threads_mean | 0.39 |
| sna_pm_betweenness | 0.26 | 0.01 | beh_mo_threads_mean | 0.37 |

Spearman correlation between the c2 scores of the seven models (how similarly they rank users):

| features | B | N | S | N + S | B + N | B + S | B + N + S |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B | 1 | 0.75 | 0.82 | 0.82 | 0.97 | 0.96 | 0.94 |
| N | 0.75 | 1 | 0.82 | 0.91 | 0.83 | 0.78 | 0.83 |
| S | 0.82 | 0.82 | 1 | 0.96 | 0.82 | 0.90 | 0.88 |
| N + S | 0.82 | 0.91 | 0.96 | 1 | 0.86 | 0.89 | 0.91 |
| B + N | 0.97 | 0.83 | 0.82 | 0.86 | 1 | 0.94 | 0.97 |
| B + S | 0.96 | 0.78 | 0.90 | 0.89 | 0.94 | 1 | 0.98 |
| B + N + S | 0.94 | 0.83 | 0.88 | 0.91 | 0.97 | 0.98 | 1 |
