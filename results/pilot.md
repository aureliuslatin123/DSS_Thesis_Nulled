# Pilot (Phase 2) - PRELIMINARY

**Every number in this file is preliminary.** Threads get their tier from the provisional subforum coding (`config/forum_tiers_provisional.csv`), not from thread labels. Nothing here may be reported as a final result.

<!-- section: 02a tiers -->
## 2a. Provisional thread tiers

Source: `config/forum_tiers_provisional.csv`, 125 subforums. All of them match a subforum in the data and every subforum in the data is coded (names compared after stripping spaces). 121,486 threads got a tier.

A thread gets the tier of the subforum it sat in on 6 May 2016. Threads in Archive subforums are 'unknown'.

| tier | subforums | threads | posts | % of posts |
| --- | --- | --- | --- | --- |
| grey | 51 | 49,269 | 1,795,066 | 51.5 |
| crime | 23 | 11,112 | 660,853 | 18.9 |
| unknown | 6 | 33,917 | 577,319 | 16.6 |
| benign | 45 | 27,049 | 454,840 | 13.0 |

How sure the coding is (as coded by the student):

| certainty | subforums | posts | % of posts |
| --- | --- | --- | --- |
| high | 51 | 1,774,078 | 50.9 |
| medium | 46 | 920,660 | 26.4 |
| low | 28 | 793,340 | 22.7 |

<!-- section: 03 timelines -->
## 3. User timelines

`timelines.parquet`: 512,630 rows (one per user and active calendar month), 301,337 users. Staff and id 0 have no rows. Posts before the forum start and on the incomplete last day are not counted.

Columns per user-month: posts (total and per tier), threads started (total and per tier), replies written, very short replies (at most 10 characters), distinct subforums (Archive not counted), replies received, PM in-degree and out-degree.

`timelines_weekly.parquet`: 743,936 rows (one per user and active week on the user's own clock; week 1 = the first 7 days after the tenure start). Same columns without the PM degrees. Highest week number: 69; median: 4.

`user_firsts.parquet`: 299,691 users with at least one post. 220,178 have a grey-tier post and 33,124 started a thread at some time. Median number of posts in the first 14 days: 2.

Checks passed: both timelines hold exactly the 3,480,869 posts of these users; no activity is dated before a user's tenure start.

| month | active users | posts | threads started | replies received | users with PMs |
| --- | --- | --- | --- | --- | --- |
| 2015-01 | 2,211 | 5,404 | 202 | 4,248 | 139 |
| 2015-02 | 5,203 | 36,339 | 1,055 | 31,839 | 691 |
| 2015-03 | 9,995 | 66,848 | 1,712 | 59,469 | 1,227 |
| 2015-04 | 12,047 | 90,509 | 2,529 | 79,664 | 1,335 |
| 2015-05 | 27,854 | 183,466 | 6,614 | 165,513 | 2,621 |
| 2015-06 | 30,945 | 182,421 | 5,821 | 165,604 | 2,961 |
| 2015-07 | 48,701 | 372,501 | 14,705 | 333,021 | 5,578 |
| 2015-08 | 47,459 | 387,706 | 15,925 | 354,137 | 6,255 |
| 2015-09 | 50,144 | 388,459 | 15,191 | 358,730 | 6,101 |
| 2015-10 | 45,722 | 320,957 | 10,891 | 297,930 | 5,654 |
| 2015-11 | 45,655 | 335,904 | 10,871 | 308,615 | 5,262 |
| 2015-12 | 41,699 | 252,626 | 7,624 | 225,662 | 4,108 |
| 2016-01 | 34,194 | 214,225 | 6,224 | 196,705 | 3,706 |
| 2016-02 | 33,930 | 199,860 | 6,485 | 182,514 | 3,689 |
| 2016-03 | 35,946 | 224,796 | 7,882 | 206,065 | 3,883 |
| 2016-04 | 30,951 | 181,503 | 5,980 | 168,545 | 3,209 |
| 2016-05 | 9,974 | 37,345 | 1,156 | 35,003 | 1,161 |

<!-- section: 04 labels -->
## 4. Cohort and labels

Windows (half-open, the end date is not included):

| run | features | cut-off | label |
| --- | --- | --- | --- |
| c1 | [2015-02-01, 2015-07-01) | 2015-07-01 | [2015-07-01, 2015-11-04) |
| c2 | [2015-08-01, 2016-01-01) | 2016-01-01 | [2016-01-01, 2016-05-06) |

### 4.1 From active users to the cohort

Cohort = at least 1 post in the feature window, at least 1 post in the label window, and no post in a crime thread at any time before the cut-off. Staff and id 0 are never included.

|  | c1 | c2 |
| --- | --- | --- |
| active in feature window | 64,459 | 159,565 |
| not active in label window (churn) | 45,284 | 134,579 |
| active in both windows | 19,175 | 24,986 |
| removed: crime post before cut-off | 8,511 | 14,299 |
| COHORT | 10,664 | 10,687 |
| cohort if only the feature window counted | 10,707 | 11,813 |
| extra users removed by 'any time before' | 43 | 1,126 |
| cohort users with any crime post in label window | 2,747 | 2,349 |

- Users in both cohorts: 856. A c1 entrant can never be in the c2 cohort (checked: 0).

### 4.2 Crime-active users and percentile limits

The percentiles are computed over all users with at least one post in a crime thread in the label window (veterans included), never over the cohort.

|  | c1 | c2 |
| --- | --- | --- |
| crime-active users (label window) | 47,816 | 36,642 |
| with >= 3 crime posts (entrants, all users) | 19,853 | 15,740 |
| % who started a crime thread | 4.7 | 3.7 |
| % with a reply on an own crime thread | 4.8 | 4.8 |
| % with a PM from a crime-active peer | 16.9 | 13.3 |

Limits per way of computing the percentile:

| run | limit computed as | crime threads started | replies received on own crime threads | PM in-degree from crime-active peers |
| --- | --- | --- | --- | --- |
| c1 | P90 over all crime-active users | 0.0 | 0.0 | 1.0 |
| c1 | P90 over users with a value above 0 | 4.0 | 190.7 | 8.0 |
| c1 | P75 over users with a value above 0 | 2.0 | 62.0 | 4.0 |
| c1 | P90 over all entrants | 0.0 | 0.0 | 3.0 |
| c2 | P90 over all crime-active users | 0.0 | 0.0 | 1.0 |
| c2 | P90 over users with a value above 0 | 4.0 | 249.4 | 15.0 |
| c2 | P75 over users with a value above 0 | 2.0 | 77.0 | 5.0 |
| c2 | P90 over all entrants | 0.0 | 0.0 | 3.0 |

A limit of 0 is raised to 1, otherwise every user would qualify.

### 4.3 Label variants

Entry = at least 3 posts in crime threads in the label window. 'Provider' = an entrant who started a crime thread. All counts are cohort users.

| label | rule | c1 positives | c1 % of cohort | c1 % of entrants | c2 positives | c2 % of cohort | c2 % of entrants |
| --- | --- | --- | --- | --- | --- | --- | --- |
| y_entry | at least 3 posts in crime threads | 1,054 | 9.88 | 100.0 | 781 | 7.31 | 100.0 |
| y_key_p90_all | REFERENCE ONLY (dropped): entry AND (threads OR replies OR PM in-degree >= P90 over all crime-active users, at least 1) | 444 | 4.16 | 42.1 | 244 | 2.28 | 31.2 |
| y_key_p90_nonzero | entry AND (threads OR replies >= P90 among non-zero, OR PM in-degree >= P90 among non-zero) | 65 | 0.61 | 6.2 | 30 | 0.28 | 3.8 |
| y_key_p75_nonzero | entry AND (threads OR replies >= P75 among non-zero, OR PM in-degree >= P90 among non-zero) | 87 | 0.82 | 8.3 | 42 | 0.39 | 5.4 |
| y_key_p90_entrants | entry AND (threads OR replies >= P90 over all entrants, at least 1, OR PM in-degree >= P90 among non-zero) | 152 | 1.43 | 14.4 | 75 | 0.70 | 9.6 |
| y_provider | entry AND at least 1 crime thread started | 120 | 1.13 | 11.4 | 60 | 0.56 | 7.7 |
| y_provider_r3 | provider AND at least 3 distinct repliers on own crime threads | 99 | 0.93 | 9.4 | 42 | 0.39 | 5.4 |
| y_provider_r5 | provider AND at least 5 distinct repliers on own crime threads | 80 | 0.75 | 7.6 | 33 | 0.31 | 4.2 |
| y_provider_or_pm_hub | provider OR (entry AND PM in-degree >= P90 among non-zero) | 152 | 1.43 | 14.4 | 75 | 0.70 | 9.6 |

### 4.4 Missing posts next to the share of positives

Data dictionary 1.17: the cause of the missing posts is unknown, so the rate is shown next to the label shares of each run.

| run | cohort | entry % | provider % | missing post ids %, feature window | missing post ids %, label window |
| --- | --- | --- | --- | --- | --- |
| c1 | 10,664 | 9.88 | 1.13 | 19.6 | 23.6 |
| c2 | 10,687 | 7.31 | 0.56 | 21.8 | 4.6 |

<!-- section: 05 features c1 -->
## 5. Behavioural features (run c1)

`features_c1.parquet`: 10,664 cohort users, 51 features with prefix `beh_`.

Metrics (the same for both clocks): log(1 + posts) in total and per tier (benign, grey, unknown), smoothed grey share, log(1 + threads started), log(1 + replies received), log(1 + distinct subforums), smoothed share of very short replies (at most 10 characters). Crime-tier counts are not features: they are zero for every cohort user by definition (checked).

- **Monthly, calendar clock (`beh_mo_`)**: months 2015-02 to 2015-06; mean, change (last two months minus first two) and slope per metric, plus recent volume. Months before the tenure start are missing.
- **Weekly, own clock (`beh_wk_`)**: week 1 = the first 7 days after the user's tenure start. Only weeks that are complete before the cut-off count. Mean per metric over those weeks, and slope when there are at least 3 of them.
- **Time-to (`beh_tt_`)**: days from tenure start to the first grey-tier post and to the first thread started (missing when it has not happened before the cut-off), and log(1 + posts in the first 14 days) (missing when the user joined less than 14 days before the cut-off).
- **Both clocks**: tenure in days, recency in months.

How much history the cohort has:

| observed feature months | users |
| --- | --- |
| 5 | 908 |
| 4 | 1,071 |
| 3 | 1,287 |
| 2 | 3,376 |
| 1 | 4,022 |

| complete weeks before the cut-off | users |
| --- | --- |
| 0 | 1,273 |
| 1-2 | 1,740 |
| 3-4 | 1,599 |
| 5-8 | 2,971 |
| 9-12 | 1,102 |
| 13 or more | 1,979 |

Share of users for whom the features can be computed:

| features | part | number | users with a value % |
| --- | --- | --- | --- |
| monthly (beh_mo_) | mean | 9 | 100.0 |
| monthly (beh_mo_) | change | 9 | 18.6 |
| monthly (beh_mo_) | slope | 9 | 62.3 |
| weekly (beh_wk_) | mean | 9 | 88.1 |
| weekly (beh_wk_) | slope | 9 | 71.7 |
| time-to | beh_tt_days_to_first_grey | 1 | 87.8 |
| time-to | beh_tt_days_to_first_thread | 1 | 7.0 |
| time-to | beh_tt_posts_first_14d | 1 | 79.2 |

- Checks passed: no information from the cut-off or later (months end at the cut-off, weeks are complete before it, first events lie before it); no label or snapshot column in the feature file; no activity in a masked month.

### Mean monthly trajectories by later outcome

![Mean monthly trajectories](figures/pilot_trajectories_c1.png)

Each line is the mean over the users of one group in that month; the band is +/- 1.96 standard errors. Groups are defined by what the user does AFTER the cut-off. Counts are raw (not log). The same numbers as a table:

| metric | group | Feb 2015 | Mar 2015 | Apr 2015 | May 2015 | Jun 2015 |
| --- | --- | --- | --- | --- | --- | --- |
| Users observed | Non-escalators | 827 | 1,767 | 2,942 | 5,997 | 9,610 |
| Users observed | Entrants (no crime thread) | 71 | 194 | 293 | 571 | 934 |
| Users observed | Providers | 10 | 18 | 31 | 74 | 120 |
| Posts per month | Non-escalators | 1.55 | 2.15 | 1.53 | 2.45 | 2.02 |
| Posts per month | Entrants (no crime thread) | 1.66 | 2.19 | 1.32 | 2.53 | 3.24 |
| Posts per month | Providers | 0.90 | 2.72 | 1.16 | 3.58 | 3.74 |
| Grey share (smoothed) | Non-escalators | 0.56 | 0.50 | 0.55 | 0.54 | 0.55 |
| Grey share (smoothed) | Entrants (no crime thread) | 0.51 | 0.49 | 0.51 | 0.52 | 0.52 |
| Grey share (smoothed) | Providers | 0.57 | 0.50 | 0.51 | 0.52 | 0.51 |
| Threads started per month | Non-escalators | 0.03 | 0.03 | 0.02 | 0.06 | 0.06 |
| Threads started per month | Entrants (no crime thread) | 0.03 | 0.07 | 0.03 | 0.09 | 0.14 |
| Threads started per month | Providers | 0.00 | 0.17 | 0.10 | 0.14 | 0.28 |
| Replies received per month | Non-escalators | 0.10 | 0.15 | 0.19 | 0.95 | 1.01 |
| Replies received per month | Entrants (no crime thread) | 0.14 | 1.43 | 1.06 | 1.61 | 3.66 |
| Replies received per month | Providers | 0.00 | 5.50 | 1.16 | 0.36 | 4.81 |

<!-- section: 05b nlp features c1 -->
## 5b. Light NLP features (run c1)

TF-IDF fitted on the 558,636 posts with text of the c1 feature window (2015-02-01 to 2015-07-01, end not included) and then frozen: 18,759 words (English stop words removed, a word must occur in at least 5 posts, sublinear term frequency; scikit-learn 1.5.2).

- Crime centroid: mean TF-IDF vector of 114,567 posts in crime-tier threads. Other centroid: 268,525 posts in benign- and grey-tier threads. Posts in 'unknown' threads are in neither.
- Per cohort user and month: `crime_sim` = cosine similarity of the month's text to the crime centroid; `crime_contrast` = that similarity minus the similarity to the other centroid. The contrast is an addition to the plan: most posts in every tier are short 'thanks'-type replies, so plain similarity partly measures that style instead of topic.
- 13,938 user-months with text for 10,634 of 10,664 cohort users; 460 of these texts contain no known word and count as missing.
- TF-IDF and centroids use text and thread tiers only, never a user's label. In the cross-validation they are fitted once on the whole c1 window, not per fold.

Words most typical of the crime centroid: ty, share, sharing, bro, man, fap, rat, fud, alot, hide, dude, crypter, thnx, mate, m8, lel, tyty, clean, config, password.

Words most typical of the other centroid: try, thank, test, welcome, work, nice, bump, good, testing, thanks, thx, hi, just, tks, like, account, bot, let, hello, works.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_crime_sim_mean | 97.1 | 0.2464 |
| nlp_crime_sim_change | 5.2 | 0.0954 |
| nlp_crime_sim_slope | 23.3 | 0.0330 |
| nlp_crime_contrast_mean | 97.1 | -0.0050 |
| nlp_crime_contrast_change | 5.2 | 0.0044 |
| nlp_crime_contrast_slope | 23.3 | 0.0021 |

<!-- section: 05c sna features c1 -->
## 5c. Light SNA features: reply network (run c1)

Network of the feature window (2015-02-01 to 2015-07-01, end not included): 396,804 edges replier -> thread starter between 61,116 users. Features for the 10,664 cohort users: log(1 + in-degree) and log(1 + out-degree).

| measure | cohort users above 0 % | median | 90th percentile | maximum |
| --- | --- | --- | --- | --- |
| in-degree (different users replying in own threads) | 6.1 | 0 | 0 | 1,691 |
| out-degree (different thread starters replied to) | 88.9 | 2 | 8 | 87 |

- Not yet included: betweenness, eigenvector, PageRank, crime-active neighbours, and the PM network (Phase 4).

<!-- section: 06 models -->
## 6. Pilot models (cross-validation inside c1)

**PRELIMINARY.** 10,664 cohort users of run c1; 1,054 entrants (9.88%), of whom 120 are providers (1.13% of the cohort). 5-fold cross-validation (stratified, grouped by user), about 211 entrants per validation fold. No tuning: fixed settings. The test run c2 is not used. Libraries: scikit-learn 1.5.2, xgboost 2.1.3; seed 42.

Only entry is modelled. AUPRC of random guessing equals the prevalence, so read every AUPRC against that column.

### 6.1 Entry: monthly calendar features versus weekly own-clock features

Tenure and recency are in every set. The heuristics use one monthly feature each.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence |
| --- | --- | --- | --- | --- | --- |
| (none: fixed rule) | 1 | Heuristic: grey-share slope | 0.105 +/- 0.013 | 0.099 | 1.06 |
| (none: fixed rule) | 1 | Heuristic: recent volume | 0.132 +/- 0.017 | 0.099 | 1.33 |
| Monthly (calendar clock) | 30 | Logistic regression | 0.144 +/- 0.023 | 0.099 | 1.46 |
| Monthly (calendar clock) | 30 | XGBoost | 0.133 +/- 0.020 | 0.099 | 1.34 |
| Weekly + time-to (own clock) | 23 | Logistic regression | 0.149 +/- 0.020 | 0.099 | 1.51 |
| Weekly + time-to (own clock) | 23 | XGBoost | 0.136 +/- 0.019 | 0.099 | 1.38 |
| Monthly + weekly + time-to | 51 | Logistic regression | 0.152 +/- 0.021 | 0.099 | 1.53 |
| Monthly + weekly + time-to | 51 | XGBoost | 0.139 +/- 0.015 | 0.099 | 1.40 |

### 6.2 Entry: feature groups

B = all behavioural features (monthly + weekly + time-to); N = light NLP features; S = reply-network degrees.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence |
| --- | --- | --- | --- | --- | --- |
| B (behavioural) | 51 | Logistic regression | 0.152 +/- 0.021 | 0.099 | 1.53 |
| B (behavioural) | 51 | XGBoost | 0.139 +/- 0.015 | 0.099 | 1.40 |
| B + N (NLP) | 57 | Logistic regression | 0.152 +/- 0.022 | 0.099 | 1.54 |
| B + N (NLP) | 57 | XGBoost | 0.140 +/- 0.016 | 0.099 | 1.42 |
| B + S (SNA) | 53 | Logistic regression | 0.152 +/- 0.018 | 0.099 | 1.54 |
| B + S (SNA) | 53 | XGBoost | 0.146 +/- 0.017 | 0.099 | 1.47 |
| B + N + S | 59 | Logistic regression | 0.152 +/- 0.020 | 0.099 | 1.54 |
| B + N + S | 59 | XGBoost | 0.145 +/- 0.014 | 0.099 | 1.47 |

### 6.3 Who is in the top k of the entry ranking? Entrants and providers

All 10,664 cohort users are ranked once by their out-of-fold entry score (each user is scored by the model that did not see that user). Precision@k = share of the top k with the label; provider recall@k = share of all 120 providers found in the top k. No model is trained on the provider label.

| features | model | entry precision@50/100/200 | provider precision@50/100/200 | provider recall@50/100/200 | provider AUPRC from entry scores |
| --- | --- | --- | --- | --- | --- |
| CHANCE (random ranking) |  | 0.099 at every k | 0.011 at every k | 0.005 / 0.009 / 0.019 | 0.011 |
| (none: fixed rule) | Heuristic: grey-share slope | 0.080 / 0.100 / 0.080 | 0.000 / 0.000 / 0.005 | 0.000 / 0.000 / 0.008 | 0.013 |
| (none: fixed rule) | Heuristic: recent volume | 0.280 / 0.230 / 0.210 | 0.020 / 0.020 / 0.030 | 0.008 / 0.017 / 0.050 | 0.019 |
| Monthly (calendar clock) | Logistic regression | 0.420 / 0.330 / 0.270 | 0.080 / 0.060 / 0.060 | 0.033 / 0.050 / 0.100 | 0.025 |
| Monthly (calendar clock) | XGBoost | 0.260 / 0.230 / 0.185 | 0.040 / 0.030 / 0.020 | 0.017 / 0.025 / 0.033 | 0.018 |
| Weekly + time-to (own clock) | Logistic regression | 0.400 / 0.350 / 0.240 | 0.080 / 0.080 / 0.050 | 0.033 / 0.067 / 0.083 | 0.031 |
| Weekly + time-to (own clock) | XGBoost | 0.280 / 0.240 / 0.205 | 0.040 / 0.040 / 0.035 | 0.017 / 0.033 / 0.058 | 0.018 |
| Monthly + weekly + time-to | Logistic regression | 0.400 / 0.320 / 0.290 | 0.060 / 0.060 / 0.060 | 0.025 / 0.050 / 0.100 | 0.032 |
| Monthly + weekly + time-to | XGBoost | 0.300 / 0.270 / 0.240 | 0.060 / 0.040 / 0.030 | 0.025 / 0.033 / 0.050 | 0.020 |
| B (behavioural) | Logistic regression | 0.400 / 0.320 / 0.290 | 0.060 / 0.060 / 0.060 | 0.025 / 0.050 / 0.100 | 0.032 |
| B (behavioural) | XGBoost | 0.300 / 0.270 / 0.240 | 0.060 / 0.040 / 0.030 | 0.025 / 0.033 / 0.050 | 0.020 |
| B + N (NLP) | Logistic regression | 0.400 / 0.340 / 0.280 | 0.080 / 0.070 / 0.060 | 0.033 / 0.058 / 0.100 | 0.032 |
| B + N (NLP) | XGBoost | 0.320 / 0.270 / 0.235 | 0.080 / 0.060 / 0.045 | 0.033 / 0.050 / 0.075 | 0.023 |
| B + S (SNA) | Logistic regression | 0.340 / 0.310 / 0.265 | 0.060 / 0.050 / 0.065 | 0.025 / 0.042 / 0.108 | 0.027 |
| B + S (SNA) | XGBoost | 0.340 / 0.290 / 0.210 | 0.040 / 0.030 / 0.035 | 0.017 / 0.025 / 0.058 | 0.017 |
| B + N + S | Logistic regression | 0.340 / 0.330 / 0.250 | 0.080 / 0.060 / 0.055 | 0.033 / 0.050 / 0.092 | 0.027 |
| B + N + S | XGBoost | 0.280 / 0.270 / 0.230 | 0.040 / 0.040 / 0.030 | 0.017 / 0.033 / 0.050 | 0.018 |

### 6.4 Leakage check: shuffled labels

Models trained and scored on randomly permuted entry labels must fall back to the prevalence.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence |
| --- | --- | --- | --- | --- | --- |
| all behavioural, SHUFFLED labels | 51 | Logistic regression | 0.096 +/- 0.007 | 0.099 | 0.97 |
| all behavioural, SHUFFLED labels | 51 | XGBoost | 0.097 +/- 0.006 | 0.099 | 0.98 |

### 6.5 Sanity check: top 10 features by XGBoost gain (entry, all features, fitted on all of c1)

For a plausibility check only, not a result: importance and SHAP belong to Phase 5.

| feature | % of total gain |
| --- | --- |
| sna_reply_out_degree | 3.6 |
| beh_wk_posts_unknown_mean | 3.2 |
| beh_mo_posts_mean | 2.6 |
| beh_mo_posts_grey_change | 2.4 |
| beh_mo_posts_grey_mean | 2.4 |
| beh_tt_days_to_first_thread | 2.3 |
| beh_mo_threads_mean | 2.0 |
| beh_mo_posts_recent | 2.0 |
| sna_reply_in_degree | 2.0 |
| beh_wk_short_reply_share_slope | 1.9 |
