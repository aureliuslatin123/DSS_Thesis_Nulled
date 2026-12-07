# Top 100 of the c2 ranking, primary model (descriptive, RQ3)

Written by `src/11_top100_c2.py`. Primary model Logistic regression (B + N + S, setting {'C': 0.001}), refitted on all of c1 as in `07_test_c2.py`; the scores equal the ones evaluated there (checked). c2: 21,207 users, 802 starters (prevalence 0.038; chance precision@k = 0.038), 485 with >= 3 repliers (0.023). Nothing here changes the model, setting or threshold.

The user-level export is `data/interim/final/top100_c2.csv` (not committed): pseudonymous id, rank, score, outcome, tenure, activity in the feature window and the three largest positive SHAP contributions. It has no user ids or names; the key is a separate file.

## Precision at k

| k | starters in top k | precision@k | starters with >= 3 repliers in top k | precision@k (>= 3 repliers) |
| --- | --- | --- | --- | --- |
| 10 | 2 | 0.200 | 1 | 0.100 |
| 25 | 7 | 0.280 | 4 | 0.160 |
| 50 | 12 | 0.240 | 6 | 0.120 |
| 100 | 16 | 0.160 | 8 | 0.080 |

## Top 100 vs all other c2 users (means)

The first rows are plain counts (tenure in days; the last two rows are the outcome, so their mean is a share). The model features below them are the 12 with the largest mean |SHAP| on c2 (missing-value flags and tenure left out), on the scale they are stored on before standardising: log(1 + count) for volumes (mean, change and slope of the monthly or weekly log counts), percentile rank for PageRank and betweenness, smoothed shares (n + 1) / (N + 2), and cosine similarities. Missing values are left out of the means and counted.

| variable | scale | mean, top 100 | mean, all other c2 users | missing, top 100 | missing, others |
| --- | --- | --- | --- | --- | --- |
| tenure (days) | plain | 92.770 | 111.909 | 0 | 0 |
| posts in feature window | plain | 146.830 | 17.045 | 0 | 0 |
| threads started in feature window | plain | 4.070 | 0.321 | 0 | 0 |
| replies in crime threads before the cut-off | plain | 77.390 | 12.041 | 0 | 0 |
| started a crime thread (label window) | plain | 0.160 | 0.037 | 0 | 0 |
| crime thread with >= 3 repliers (label window) | plain | 0.080 | 0.023 | 0 | 0 |
| Crime-active neighbours (reply network) | log(1 + count) | 4.714 | 2.014 | 0 | 0 |
| Distinct thread starters replied to (reply network) | log(1 + count) | 4.446 | 1.957 | 0 | 0 |
| Share of short "thanks" replies per month (mean) | as is | 0.514 | 0.569 | 0 | 0 |
| PageRank (reply network) | percentile rank | 0.905 | 0.484 | 0 | 0 |
| Threads replied in: similarity to crime opening posts (mean) | as is | 0.583 | 0.318 | 0 | 52 |
| Subforums posted in per month (mean) | log(1 + count) | 2.262 | 0.785 | 0 | 0 |
| Posts per month (last two months) | log(1 + count) | 3.625 | 1.059 | 0 | 0 |
| Threads replied in: crime minus non-crime similarity (mean) | as is | 0.034 | 0.036 | 0 | 52 |
| Posts in the first 14 days | log(1 + count) | 3.170 | 1.590 | 10 | 1,995 |
| Grey share of posts per month (mean) | as is | 0.370 | 0.422 | 0 | 0 |
| Posts per month (mean) | log(1 + count) | 3.494 | 1.144 | 0 | 0 |
| Threads started per month (mean) | log(1 + count) | 0.620 | 0.053 | 0 | 0 |

## Three anonymised example users

SHAP values are in log-odds of the model; positive = towards "starter". Ranks and rounded values only; no ids, names or text. Feature values are the stored values before standardising; the scale is in brackets where it is not the plain value. Posts and threads in the first sentence are plain counts.

### Example A: true positive (highest-ranked starter in the top 100)

Rank 1 of 21,207, score 0.945; tenure 25 days; 64 posts and 3 threads started in the feature window; outcome: started a crime thread with >= 3 repliers.

- Pushed the score up most: Threads started per month (mean) = 1.39 [log(1 + count)] (+0.53); Threads started per week (slope) = 0.35 [log(1 + count)] (+0.43); Share of short "thanks" replies per week (slope) = 0.24 (+0.39)
- Pushed the score down most: Betweenness (PM network) = 0.93 [percentile rank] (-0.42); Share of short "thanks" replies per month (mean) = 0.94 (-0.24)

### Example B: false positive (highest-ranked non-starter in the top 100)

Rank 3 of 21,207, score 0.938; tenure 177 days; 161 posts and 23 threads started in the feature window; outcome: did not start a crime thread.

- Pushed the score up most: Threads started per month (change) = 2.45 [log(1 + count)] (+1.02); Threads started per month (mean) = 1.12 [log(1 + count)] (+0.43); Crime-active neighbours (PM network) = 4.49 [log(1 + count)] (+0.41)
- Pushed the score down most: Replies received per month (change) = 4.15 [log(1 + count)] (-0.49); Betweenness (PM network) = 0.97 [percentile rank] (-0.44)

### Example C: missed starter (median rank among the 786 starters outside the top 100)

Rank 6,275 of 21,207, score 0.542; tenure 53 days; 15 posts and 0 threads started in the feature window; outcome: started a crime thread (< 3 repliers).

- Pushed the score up most: Threads replied in: crime minus non-crime similarity (mean) = -0.05 (+0.15); Distinct thread starters replied to (reply network) = 2.77 [log(1 + count)] (+0.10); Posts in benign threads per month (mean) = 1.15 [log(1 + count)] (+0.10)
- Pushed the score down most: Posts per month (slope) = -2.77 [log(1 + count)] (-0.06); Crime share of posts per month (mean) = 0.34 (-0.05)
