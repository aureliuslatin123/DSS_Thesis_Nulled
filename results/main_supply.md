# Results with thread-level labels

**Design 'supply escalation' (decided 17 Nov 2026).** Cohort: users who never started a crime thread before the cut-off; target: starts a crime thread in the label window. See src/04c_supply_labels.py.

<!-- section: 04 supply labels -->
## 4. Supply design: cohort and targets

Cohort = at least 1 post in the feature window and in the label window, and never started a crime thread before the cut-off (replies in crime threads allowed). Targets count crime threads started in the label window. c2: counts only.

|  | c1 | c2 |
| --- | --- | --- |
| active in both windows | 19,175 | 24,986 |
| removed: started a crime thread before cut-off | 1,692 | 3,779 |
| COHORT | 17,483 | 21,207 |
| cohort users who replied in crime threads before cut-off | 15,286 (87.4%) | 19,915 (93.9%) |
| starts >= 1 crime thread (%) | 1,169 (6.69) | 802 (3.78) |
| starts >= 2 crime threads (%) | 432 (2.47) | 293 (1.38) |
| crime thread with >= 3 repliers (%) | 881 (5.04) | 485 (2.29) |

<!-- section: 05 features c1 -->
## 5. Behavioural features (run c1)

`supply_features_c1.parquet`: 17,483 cohort users, 57 features with prefix `beh_`.

Metrics (the same for both clocks): log(1 + posts) in total and per tier (benign, grey, unknown), smoothed grey share, log(1 + threads started), log(1 + replies received), log(1 + distinct subforums), smoothed share of very short replies (at most 10 characters). Supply design: monthly crime consumption is added (log(1 + posts in crime threads), smoothed share of posts in crime threads); the cohort started no crime thread before the cut-off (checked), so these posts are replies.

- **Monthly, calendar clock (`beh_mo_`)**: months 2015-02 to 2015-06; mean, change (last two months minus first two) and slope per metric, plus recent volume. Months before the tenure start are missing.
- **Weekly, own clock (`beh_wk_`)**: week 1 = the first 7 days after the user's tenure start. Only weeks that are complete before the cut-off count. Mean per metric over those weeks, and slope when there are at least 3 of them.
- **Time-to (`beh_tt_`)**: days from tenure start to the first grey-tier post and to the first thread started (missing when it has not happened before the cut-off), and log(1 + posts in the first 14 days) (missing when the user joined less than 14 days before the cut-off).
- **Both clocks**: tenure in days, recency in months.

How much history the cohort has:

| observed feature months | users |
| --- | --- |
| 5 | 2,074 |
| 4 | 2,160 |
| 3 | 2,170 |
| 2 | 5,117 |
| 1 | 5,962 |

| complete weeks before the cut-off | users |
| --- | --- |
| 0 | 1,745 |
| 1-2 | 2,616 |
| 3-4 | 2,482 |
| 5-8 | 4,532 |
| 9-12 | 1,874 |
| 13 or more | 4,234 |

Share of users for whom the features can be computed:

| features | part | number | users with a value % |
| --- | --- | --- | --- |
| monthly (beh_mo_) | mean | 11 | 100.0 |
| monthly (beh_mo_) | change | 11 | 24.2 |
| monthly (beh_mo_) | slope | 11 | 65.9 |
| weekly (beh_wk_) | mean | 9 | 90.0 |
| weekly (beh_wk_) | slope | 9 | 75.1 |
| time-to | beh_tt_days_to_first_grey | 1 | 68.4 |
| time-to | beh_tt_days_to_first_thread | 1 | 10.2 |
| time-to | beh_tt_posts_first_14d | 1 | 82.0 |

- Checks passed: no information from the cut-off or later (months end at the cut-off, weeks are complete before it, first events lie before it); no label or snapshot column in the feature file; no activity in a masked month.

### Mean trajectories by later outcome: calendar months

![Mean trajectories, calendar months](figures/main_supply_trajectories_months_c1.png)

Each line is the mean over the users of one group in that period; the band is +/- 1.96 standard errors. Groups are defined by what the user does AFTER the cut-off. Counts are raw (not log). The share of replies in crime threads is averaged over the users who wrote a reply in that period. The same numbers as a table:

| metric | group | Feb 2015 | Mar 2015 | Apr 2015 | May 2015 | Jun 2015 |
| --- | --- | --- | --- | --- | --- | --- |
| Users observed | non-starters | 1,915 | 3,893 | 5,936 | 10,703 | 16,314 |
| Users observed | starters (< 3 repliers) | 34 | 73 | 105 | 187 | 288 |
| Users observed | starters (≥ 3 repliers) | 125 | 268 | 363 | 631 | 881 |
| Posts | non-starters | 5.91 | 5.12 | 4.16 | 5.07 | 4.24 |
| Posts | starters (< 3 repliers) | 3.68 | 7.86 | 8.95 | 12.78 | 9.56 |
| Posts | starters (≥ 3 repliers) | 10.42 | 9.17 | 7.27 | 11.55 | 10.37 |
| Posts in crime threads | non-starters | 4.17 | 3.14 | 2.56 | 2.62 | 2.23 |
| Posts in crime threads | starters (< 3 repliers) | 2.50 | 4.85 | 5.25 | 6.22 | 4.91 |
| Posts in crime threads | starters (≥ 3 repliers) | 7.10 | 5.46 | 4.31 | 5.59 | 5.42 |
| Share of replies in crime threads | non-starters | 0.80 | 0.69 | 0.72 | 0.59 | 0.53 |
| Share of replies in crime threads | starters (< 3 repliers) | 0.69 | 0.70 | 0.63 | 0.61 | 0.57 |
| Share of replies in crime threads | starters (≥ 3 repliers) | 0.79 | 0.66 | 0.67 | 0.57 | 0.54 |
| Threads started | non-starters | 0.05 | 0.05 | 0.04 | 0.09 | 0.06 |
| Threads started | starters (< 3 repliers) | 0.03 | 0.19 | 0.18 | 0.26 | 0.24 |
| Threads started | starters (≥ 3 repliers) | 0.12 | 0.10 | 0.13 | 0.31 | 0.21 |
| Replies received | non-starters | 0.30 | 1.13 | 0.70 | 1.37 | 0.90 |
| Replies received | starters (< 3 repliers) | 2.15 | 1.89 | 1.69 | 2.19 | 7.11 |
| Replies received | starters (≥ 3 repliers) | 0.19 | 1.44 | 1.15 | 2.73 | 2.51 |
| Grey share (smoothed) | non-starters | 0.36 | 0.41 | 0.42 | 0.43 | 0.45 |
| Grey share (smoothed) | starters (< 3 repliers) | 0.38 | 0.38 | 0.40 | 0.39 | 0.41 |
| Grey share (smoothed) | starters (≥ 3 repliers) | 0.33 | 0.40 | 0.41 | 0.39 | 0.41 |

### Mean trajectories by later outcome: weeks since joining

![Mean trajectories, weeks since joining](figures/main_supply_trajectories_weeks_c1.png)

Each line is the mean over the users of one group in that period; the band is +/- 1.96 standard errors. Groups are defined by what the user does AFTER the cut-off. Counts are raw (not log). The share of replies in crime threads is averaged over the users who wrote a reply in that period. Weeks: week 1 = the first 7 days after the tenure start; a week counts only when it was complete before the cut-off; weeks 1 to 20 are shown, later weeks have few users. The same numbers as a table:

| metric | group | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Users observed | non-starters | 14,685 | 13,355 | 12,210 | 11,032 | 9,886 | 8,796 | 7,718 | 6,643 | 5,661 | 5,039 | 4,446 | 4,138 | 3,893 | 3,460 | 2,716 | 2,253 | 1,991 | 1,791 | 1,551 | 1,176 |
| Users observed | starters (< 3 repliers) | 257 | 231 | 217 | 189 | 174 | 153 | 135 | 119 | 101 | 94 | 85 | 79 | 73 | 67 | 51 | 42 | 36 | 33 | 27 | 21 |
| Users observed | starters (≥ 3 repliers) | 796 | 752 | 695 | 647 | 580 | 533 | 478 | 402 | 346 | 312 | 289 | 276 | 268 | 249 | 191 | 143 | 129 | 120 | 107 | 92 |
| Posts | non-starters | 4.51 | 1.32 | 1.11 | 0.92 | 0.88 | 0.85 | 0.86 | 0.81 | 0.76 | 0.73 | 0.76 | 0.75 | 0.90 | 0.90 | 0.83 | 0.95 | 0.86 | 0.78 | 0.74 | 0.81 |
| Posts | starters (< 3 repliers) | 7.17 | 2.73 | 2.79 | 2.04 | 2.48 | 1.86 | 1.79 | 1.82 | 1.39 | 1.57 | 2.67 | 2.51 | 1.81 | 2.31 | 2.78 | 2.64 | 2.17 | 3.67 | 3.15 | 3.81 |
| Posts | starters (≥ 3 repliers) | 7.77 | 2.60 | 2.34 | 2.30 | 2.13 | 1.84 | 2.44 | 2.17 | 2.02 | 1.97 | 1.74 | 2.00 | 2.00 | 1.88 | 2.75 | 2.73 | 3.24 | 2.05 | 2.52 | 3.21 |
| Posts in crime threads | non-starters | 2.76 | 0.72 | 0.61 | 0.49 | 0.46 | 0.47 | 0.44 | 0.41 | 0.40 | 0.39 | 0.39 | 0.39 | 0.44 | 0.47 | 0.41 | 0.50 | 0.41 | 0.36 | 0.37 | 0.44 |
| Posts in crime threads | starters (< 3 repliers) | 4.06 | 1.49 | 1.39 | 1.08 | 1.48 | 0.95 | 0.91 | 0.95 | 0.69 | 0.77 | 1.21 | 1.37 | 0.93 | 1.19 | 1.49 | 1.24 | 1.06 | 1.73 | 1.33 | 1.81 |
| Posts in crime threads | starters (≥ 3 repliers) | 4.52 | 1.34 | 1.34 | 1.21 | 1.13 | 1.01 | 1.30 | 1.06 | 1.05 | 1.04 | 0.94 | 1.17 | 0.96 | 0.88 | 1.29 | 1.18 | 1.58 | 1.09 | 1.19 | 1.59 |
| Share of replies in crime threads | non-starters | 0.68 | 0.57 | 0.55 | 0.54 | 0.53 | 0.56 | 0.54 | 0.52 | 0.55 | 0.57 | 0.57 | 0.56 | 0.54 | 0.54 | 0.55 | 0.54 | 0.57 | 0.54 | 0.49 | 0.55 |
| Share of replies in crime threads | starters (< 3 repliers) | 0.68 | 0.57 | 0.53 | 0.57 | 0.56 | 0.62 | 0.58 | 0.58 | 0.48 | 0.56 | 0.55 | 0.57 | 0.62 | 0.66 | 0.58 | 0.65 | 0.40 | 0.39 | 0.42 | 0.37 |
| Share of replies in crime threads | starters (≥ 3 repliers) | 0.67 | 0.55 | 0.61 | 0.54 | 0.51 | 0.59 | 0.58 | 0.54 | 0.54 | 0.52 | 0.55 | 0.60 | 0.60 | 0.51 | 0.52 | 0.51 | 0.47 | 0.51 | 0.44 | 0.54 |
| Threads started | non-starters | 0.06 | 0.02 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.02 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 |
| Threads started | starters (< 3 repliers) | 0.18 | 0.06 | 0.06 | 0.06 | 0.05 | 0.04 | 0.03 | 0.07 | 0.01 | 0.06 | 0.05 | 0.05 | 0.00 | 0.03 | 0.18 | 0.05 | 0.06 | 0.00 | 0.00 | 0.05 |
| Threads started | starters (≥ 3 repliers) | 0.19 | 0.05 | 0.03 | 0.05 | 0.04 | 0.03 | 0.03 | 0.05 | 0.07 | 0.05 | 0.03 | 0.03 | 0.05 | 0.04 | 0.03 | 0.03 | 0.08 | 0.01 | 0.03 | 0.04 |
| Replies received | non-starters | 0.46 | 0.31 | 0.32 | 0.30 | 0.27 | 0.28 | 0.26 | 0.27 | 0.29 | 0.23 | 0.24 | 0.33 | 0.27 | 0.26 | 0.24 | 0.25 | 0.23 | 0.13 | 0.11 | 0.18 |
| Replies received | starters (< 3 repliers) | 0.85 | 0.70 | 0.99 | 0.35 | 0.94 | 0.51 | 0.66 | 0.50 | 0.36 | 0.38 | 1.20 | 0.91 | 0.49 | 1.31 | 2.06 | 0.29 | 0.19 | 0.06 | 0.15 | 0.14 |
| Replies received | starters (≥ 3 repliers) | 1.20 | 0.72 | 0.30 | 0.57 | 0.31 | 0.40 | 0.54 | 0.73 | 0.71 | 0.42 | 0.25 | 0.21 | 0.43 | 0.32 | 0.25 | 0.19 | 0.58 | 0.18 | 0.21 | 0.20 |
| Grey share (smoothed) | non-starters | 0.39 | 0.47 | 0.48 | 0.48 | 0.49 | 0.48 | 0.49 | 0.49 | 0.49 | 0.48 | 0.49 | 0.48 | 0.48 | 0.48 | 0.49 | 0.48 | 0.48 | 0.49 | 0.49 | 0.48 |
| Grey share (smoothed) | starters (< 3 repliers) | 0.36 | 0.45 | 0.46 | 0.47 | 0.46 | 0.46 | 0.47 | 0.47 | 0.47 | 0.47 | 0.49 | 0.48 | 0.46 | 0.46 | 0.47 | 0.45 | 0.47 | 0.45 | 0.48 | 0.49 |
| Grey share (smoothed) | starters (≥ 3 repliers) | 0.36 | 0.46 | 0.45 | 0.47 | 0.47 | 0.47 | 0.45 | 0.47 | 0.47 | 0.48 | 0.46 | 0.46 | 0.46 | 0.47 | 0.46 | 0.46 | 0.46 | 0.47 | 0.45 | 0.45 |

<!-- section: 05 features c2 -->
## 5. Behavioural features (run c2)

`supply_features_c2.parquet`: 21,207 cohort users, 57 features with prefix `beh_`.

Metrics (the same for both clocks): log(1 + posts) in total and per tier (benign, grey, unknown), smoothed grey share, log(1 + threads started), log(1 + replies received), log(1 + distinct subforums), smoothed share of very short replies (at most 10 characters). Supply design: monthly crime consumption is added (log(1 + posts in crime threads), smoothed share of posts in crime threads); the cohort started no crime thread before the cut-off (checked), so these posts are replies.

- **Monthly, calendar clock (`beh_mo_`)**: months 2015-08 to 2015-12; mean, change (last two months minus first two) and slope per metric, plus recent volume. Months before the tenure start are missing.
- **Weekly, own clock (`beh_wk_`)**: week 1 = the first 7 days after the user's tenure start. Only weeks that are complete before the cut-off count. Mean per metric over those weeks, and slope when there are at least 3 of them.
- **Time-to (`beh_tt_`)**: days from tenure start to the first grey-tier post and to the first thread started (missing when it has not happened before the cut-off), and log(1 + posts in the first 14 days) (missing when the user joined less than 14 days before the cut-off).
- **Both clocks**: tenure in days, recency in months.

How much history the cohort has:

| observed feature months | users |
| --- | --- |
| 5 | 8,759 |
| 4 | 2,373 |
| 3 | 2,480 |
| 2 | 2,943 |
| 1 | 4,652 |

| complete weeks before the cut-off | users |
| --- | --- |
| 0 | 1,028 |
| 1-2 | 2,757 |
| 3-4 | 1,241 |
| 5-8 | 2,754 |
| 9-12 | 2,232 |
| 13 or more | 11,195 |

Share of users for whom the features can be computed:

| features | part | number | users with a value % |
| --- | --- | --- | --- |
| monthly (beh_mo_) | mean | 11 | 100.0 |
| monthly (beh_mo_) | change | 11 | 52.5 |
| monthly (beh_mo_) | slope | 11 | 78.1 |
| weekly (beh_wk_) | mean | 9 | 95.2 |
| weekly (beh_wk_) | slope | 9 | 82.2 |
| time-to | beh_tt_days_to_first_grey | 1 | 73.5 |
| time-to | beh_tt_days_to_first_thread | 1 | 18.2 |
| time-to | beh_tt_posts_first_14d | 1 | 90.5 |

- Checks passed: no information from the cut-off or later (months end at the cut-off, weeks are complete before it, first events lie before it); no label or snapshot column in the feature file; no activity in a masked month.

<!-- section: 05b nlp features c1 -->
## 5b. Light NLP features (run c1)

TF-IDF fitted on the 558,636 posts with text of the c1 feature window (2015-02-01 to 2015-07-01, end not included) and then frozen: 18,759 words (English stop words removed, a word must occur in at least 5 posts, sublinear term frequency; scikit-learn 1.5.2).

- Crime centroid: mean TF-IDF vector of 317,892 posts in crime-tier threads. Other centroid: 223,388 posts in benign- and grey-tier threads. Posts in 'unknown' threads are in neither.
- Per cohort user and month: `crime_sim` = cosine similarity of the month's text to the crime centroid; `crime_contrast` = that similarity minus the similarity to the other centroid. The contrast is an addition to the plan: most posts in every tier are short 'thanks'-type replies, so plain similarity partly measures that style instead of topic.
- 26,932 user-months with text for 17,450 of 17,483 cohort users; 634 of these texts contain no known word and count as missing.
- TF-IDF and centroids use text and thread tiers only, never a user's label. In the cross-validation they are fitted once on the whole c1 window, not per fold. Supply design: cohort users may have replied in crime threads, so their own replies of the feature window can be part of the crime centroid (feature-window text only, no label).

Words most typical of the crime centroid: thanks, thank, thx, nice, man, share, sharing, bro, works, work, mate, try, job, awesome, great, lot, dude, wow, crack, testing.

Words most typical of the other centroid: ty, welcome, bump, kappa, account, hi, bol, just, script, like, hello, com, game, scripts, nulled, pm, don, got, think, forum.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_crime_sim_mean | 97.9 | 0.2565 |
| nlp_crime_sim_change | 11.5 | 0.0595 |
| nlp_crime_sim_slope | 34.3 | 0.0296 |
| nlp_crime_contrast_mean | 97.9 | 0.0108 |
| nlp_crime_contrast_change | 11.5 | -0.0078 |
| nlp_crime_contrast_slope | 34.3 | -0.0039 |

<!-- section: 05b nlp features c2 -->
## 5b. Light NLP features (run c2)

TF-IDF fitted on the 558,636 posts with text of the c1 feature window (2015-02-01 to 2015-07-01, end not included) and then frozen: 18,759 words (English stop words removed, a word must occur in at least 5 posts, sublinear term frequency; scikit-learn 1.5.2).

- Crime centroid: mean TF-IDF vector of 317,892 posts in crime-tier threads. Other centroid: 223,388 posts in benign- and grey-tier threads. Posts in 'unknown' threads are in neither.
- Per cohort user and month: `crime_sim` = cosine similarity of the month's text to the crime centroid; `crime_contrast` = that similarity minus the similarity to the other centroid. The contrast is an addition to the plan: most posts in every tier are short 'thanks'-type replies, so plain similarity partly measures that style instead of topic.
- 40,482 user-months with text for 21,185 of 21,207 cohort users; 742 of these texts contain no known word and count as missing.
- TF-IDF and centroids use text and thread tiers only, never a user's label. In the cross-validation they are fitted once on the whole c1 window, not per fold. Supply design: cohort users may have replied in crime threads, so their own replies of the feature window can be part of the crime centroid (feature-window text only, no label).

Words most typical of the crime centroid: thanks, thank, thx, nice, man, share, sharing, bro, works, work, mate, try, job, awesome, great, lot, dude, wow, crack, testing.

Words most typical of the other centroid: ty, welcome, bump, kappa, account, hi, bol, just, script, like, hello, com, game, scripts, nulled, pm, don, got, think, forum.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_crime_sim_mean | 98.6 | 0.2783 |
| nlp_crime_sim_change | 23.7 | 0.0526 |
| nlp_crime_sim_slope | 47.8 | 0.0235 |
| nlp_crime_contrast_mean | 98.6 | 0.0096 |
| nlp_crime_contrast_change | 23.7 | -0.0015 |
| nlp_crime_contrast_slope | 47.8 | -0.0015 |

<!-- section: 05c sna features c1 -->
## 5c. SNA features: reply and PM network (run c1)

Both networks are built from the feature window only (2015-02-01 to 2015-07-01, end not included). Degrees on log scale; PageRank and betweenness as percentile ranks among all users of the network (scale-free); betweenness approximated with 300 random sources (seed 42); crime-active neighbours = linked users who posted in a crime thread in the feature window. Eigenvector centrality is not used (PageRank is its damped, convergent version).

| network | users | edges (pairs) | cohort users in the network % | cohort users with a crime-active neighbour % | betweenness sample |
| --- | --- | --- | --- | --- | --- |
| sna_reply | 61,116 | 396,804 | 93.2 | 93.1 | 300 |
| sna_pm | 6,224 | 27,580 | 13.9 | 13.8 | 300 |

| feature | cohort users above 0 % | mean |
| --- | --- | --- |
| sna_reply_in_degree | 8.9 | 0.181 |
| sna_reply_out_degree | 93.1 | 1.633 |
| sna_reply_pagerank | 93.2 | 0.475 |
| sna_reply_betweenness | 7.4 | 0.033 |
| sna_reply_crime_neighbours | 93.1 | 1.673 |
| sna_pm_in_degree | 10.9 | 0.125 |
| sna_pm_out_degree | 12.8 | 0.149 |
| sna_pm_pagerank | 13.9 | 0.068 |
| sna_pm_betweenness | 5.6 | 0.025 |
| sna_pm_crime_neighbours | 13.8 | 0.163 |

<!-- section: 05c sna features c2 -->
## 5c. SNA features: reply and PM network (run c2)

Both networks are built from the feature window only (2015-08-01 to 2016-01-01, end not included). Degrees on log scale; PageRank and betweenness as percentile ranks among the users of the network with a value above 0 (a value of 0 stays 0; scale-free); betweenness approximated with 300 random sources (seed 42); crime-active neighbours = linked users who posted in a crime thread in the feature window. Eigenvector centrality is not used (PageRank is its damped, convergent version).

| network | users | edges (pairs) | cohort users in the network % | cohort users with a crime-active neighbour % | betweenness sample |
| --- | --- | --- | --- | --- | --- |
| sna_reply | 155,022 | 1,341,540 | 96.2 | 95.7 | 300 |
| sna_pm | 20,279 | 69,375 | 17.3 | 16.9 | 300 |

| feature | cohort users above 0 % | mean |
| --- | --- | --- |
| sna_reply_in_degree | 13.2 | 0.319 |
| sna_reply_out_degree | 96.0 | 1.969 |
| sna_reply_pagerank | 96.2 | 0.486 |
| sna_reply_betweenness | 10.1 | 0.048 |
| sna_reply_crime_neighbours | 95.7 | 2.026 |
| sna_pm_in_degree | 14.1 | 0.156 |
| sna_pm_out_degree | 15.3 | 0.176 |
| sna_pm_pagerank | 17.3 | 0.087 |
| sna_pm_betweenness | 6.5 | 0.029 |
| sna_pm_crime_neighbours | 16.9 | 0.194 |

<!-- section: 05d thread context c1 -->
## 5d. Thread-context NLP features (run c1)

TF-IDF fitted on the 17,865 opening posts (title + text) of threads started in the c1 feature window, then frozen (11,660 words; scikit-learn 1.5.2). Crime centroid: 6,108 crime-tier opening posts; other centroid: 10,588 benign and grey ones.

- Per cohort user and month: the opening posts of the threads the user replied in (198,343 user-month-thread rows, 26,943 user-months), averaged; cosine similarity to the crime centroid and contrast with the other centroid.
- Every opening post used was written before the cut-off (checked).

Words most typical of crime opening posts: crack, cracked, hide, file, download, www, http, checker, mega, nz, password, https, virustotal, combo, cracking, cracker, leak, pass, analysis, version.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_ctx_crime_sim_mean | 99.9 | 0.3322 |
| nlp_ctx_crime_sim_change | 11.8 | -0.0565 |
| nlp_ctx_crime_sim_slope | 35.3 | -0.0314 |
| nlp_ctx_crime_contrast_mean | 99.9 | 0.0391 |
| nlp_ctx_crime_contrast_change | 11.8 | -0.0218 |
| nlp_ctx_crime_contrast_slope | 35.3 | -0.0087 |

<!-- section: 05d thread context c2 -->
## 5d. Thread-context NLP features (run c2)

TF-IDF fitted on the 17,865 opening posts (title + text) of threads started in the c1 feature window, then frozen (11,660 words; scikit-learn 1.5.2). Crime centroid: 6,108 crime-tier opening posts; other centroid: 10,588 benign and grey ones.

- Per cohort user and month: the opening posts of the threads the user replied in (356,889 user-month-thread rows, 40,362 user-months), averaged; cosine similarity to the crime centroid and contrast with the other centroid.
- Every opening post used was written before the cut-off (checked).

Words most typical of crime opening posts: crack, cracked, hide, file, download, www, http, checker, mega, nz, password, https, virustotal, combo, cracking, cracker, leak, pass, analysis, version.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_ctx_crime_sim_mean | 99.8 | 0.3191 |
| nlp_ctx_crime_sim_change | 24.3 | -0.0383 |
| nlp_ctx_crime_sim_slope | 48.7 | -0.0248 |
| nlp_ctx_crime_contrast_mean | 99.8 | 0.0365 |
| nlp_ctx_crime_contrast_change | 24.3 | -0.0021 |
| nlp_ctx_crime_contrast_slope | 48.7 | -0.0016 |

<!-- section: 06 models -->
## 6. Pilot models (cross-validation inside c1)

**PRELIMINARY.** Design: supply. 17,483 cohort users of run c1; 1,169 positives for supply (starts a crime thread) (6.69%), of whom 881 are positive for supply with >= 3 repliers (5.04% of the cohort). 5-fold cross-validation (stratified, grouped by user), about 234 positives per validation fold. No tuning: fixed settings. The test run c2 is not used. Libraries: scikit-learn 1.5.2, xgboost 2.1.3; seed 42.

Only entry is modelled. AUPRC of random guessing equals the prevalence, so read every AUPRC against that column.

### 6.1 Entry: monthly calendar features versus weekly own-clock features

Tenure and recency are in every set. The heuristics use one monthly feature each.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) |
| --- | --- | --- | --- | --- | --- | --- |
| (none: fixed rule) | 1 | Heuristic: grey-share slope | 0.063 +/- 0.005 | 0.067 | 0.95 | 0.465 +/- 0.023 |
| (none: fixed rule) | 1 | Heuristic: recent volume | 0.132 +/- 0.006 | 0.067 | 1.98 | 0.650 +/- 0.021 |
| Monthly (calendar clock) | 36 | Logistic regression | 0.149 +/- 0.008 | 0.067 | 2.22 | 0.688 +/- 0.010 |
| Monthly (calendar clock) | 36 | XGBoost | 0.130 +/- 0.005 | 0.067 | 1.95 | 0.656 +/- 0.006 |
| Weekly + time-to (own clock) | 23 | Logistic regression | 0.147 +/- 0.011 | 0.067 | 2.20 | 0.675 +/- 0.012 |
| Weekly + time-to (own clock) | 23 | XGBoost | 0.136 +/- 0.014 | 0.067 | 2.03 | 0.651 +/- 0.011 |
| Monthly + weekly + time-to | 57 | Logistic regression | 0.153 +/- 0.009 | 0.067 | 2.28 | 0.687 +/- 0.008 |
| Monthly + weekly + time-to | 57 | XGBoost | 0.135 +/- 0.007 | 0.067 | 2.03 | 0.657 +/- 0.010 |

### 6.2 Entry: feature groups

B = all behavioural features (monthly + weekly + time-to); N = light NLP features; S = reply-network degrees.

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

### 6.3 Who is in the top k of the entry ranking? Entrants and providers

All 17,483 cohort users are ranked once by their out-of-fold entry score (each user is scored by the model that did not see that user). Precision@k = share of the top k with the label; provider recall@k = share of all 881 providers found in the top k. No model is trained on the provider label.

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

### 6.4 Leakage check: shuffled labels

Models trained and scored on randomly permuted entry labels must fall back to the prevalence.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) |
| --- | --- | --- | --- | --- | --- | --- |
| all behavioural, SHUFFLED labels | 57 | Logistic regression | 0.070 +/- 0.007 | 0.067 | 1.05 | 0.509 +/- 0.014 |
| all behavioural, SHUFFLED labels | 57 | XGBoost | 0.068 +/- 0.006 | 0.067 | 1.02 | 0.499 +/- 0.024 |

### 6.5 Sanity check: top 10 features by XGBoost gain (entry, all features, fitted on all of c1)

For a plausibility check only, not a result: importance and SHAP belong to Phase 5.

| feature | % of total gain |
| --- | --- |
| sna_reply_crime_neighbours | 12.4 |
| sna_reply_pagerank | 2.2 |
| beh_mo_subforums_mean | 2.2 |
| sna_pm_pagerank | 2.0 |
| beh_mo_posts_mean | 2.0 |
| beh_mo_posts_benign_mean | 2.0 |
| beh_mo_crime_replies_mean | 2.0 |
| sna_reply_out_degree | 1.8 |
| beh_tt_days_to_first_thread | 1.7 |
| beh_mo_crime_replies_slope | 1.6 |

<!-- section: 06c tuned models -->
## 6c. Tuned models, nested cross-validation inside c1 (Phase 4, RQ1)

Design: supply. 17,483 cohort users of run c1, 1,169 positives for supply (starts a crime thread) (6.69%). Outer 5 folds and inner 3 folds, stratified and grouped by user; the setting with the best mean inner AUPRC is refitted on the outer training part. F1 uses a threshold chosen on the inner out-of-fold scores. The test run c2 is not used. Libraries: scikit-learn 1.5.2, xgboost 2.1.3, torch 2.5.1+cpu; seed 42.

Feature groups: B = behavioural (monthly, weekly, time-to, crime consumption); N = NLP (own text and thread context); S = reply and PM network.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) | F1 (mean +/- SD) | setting chosen most often |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B | 57 | Logistic regression | 0.157 +/- 0.006 | 0.067 | 2.35 | 0.691 +/- 0.012 | 0.220 +/- 0.011 | {'C': 0.0003} (3 of 5 folds) |
| B | 57 | Random forest | 0.160 +/- 0.006 | 0.067 | 2.39 | 0.696 +/- 0.011 | 0.226 +/- 0.010 | {'min_samples_leaf': 100, 'max_features': 0.5, 'max_depth': 5} (4 of 5 folds) |
| B | 57 | XGBoost | 0.156 +/- 0.010 | 0.067 | 2.33 | 0.695 +/- 0.014 | 0.223 +/- 0.014 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} (4 of 5 folds) |
| B | 57 | MLP | 0.157 +/- 0.007 | 0.067 | 2.34 | 0.689 +/- 0.014 | 0.224 +/- 0.019 | {'weight_decay': 0.01, 'n_layers': 1, 'hidden_units': 64, 'dropout': 0.5} (2 of 5 folds) |
| B + N | 69 | Logistic regression | 0.159 +/- 0.006 | 0.067 | 2.38 | 0.691 +/- 0.017 | 0.228 +/- 0.012 | {'C': 0.0003} (4 of 5 folds) |
| B + N | 69 | Random forest | 0.157 +/- 0.005 | 0.067 | 2.34 | 0.696 +/- 0.012 | 0.223 +/- 0.011 | {'min_samples_leaf': 5, 'max_features': 0.3, 'max_depth': 3} (2 of 5 folds) |
| B + N | 69 | XGBoost | 0.155 +/- 0.009 | 0.067 | 2.32 | 0.697 +/- 0.017 | 0.228 +/- 0.020 | {'reg_lambda': 10.0, 'n_estimators': 200, 'min_child_weight': 20, 'max_depth': 3, 'learning_rate': 0.01, 'colsample_bytree': 0.5} (3 of 5 folds) |
| B + N | 69 | MLP | 0.148 +/- 0.009 | 0.067 | 2.21 | 0.682 +/- 0.030 | 0.221 +/- 0.024 | {'weight_decay': 0.001, 'n_layers': 2, 'hidden_units': 256, 'dropout': 0.0} (2 of 5 folds) |
| B + S | 67 | Logistic regression | 0.160 +/- 0.007 | 0.067 | 2.39 | 0.695 +/- 0.013 | 0.229 +/- 0.013 | {'C': 0.0003} (4 of 5 folds) |
| B + S | 67 | Random forest | 0.160 +/- 0.006 | 0.067 | 2.39 | 0.698 +/- 0.011 | 0.231 +/- 0.017 | {'min_samples_leaf': 100, 'max_features': 0.5, 'max_depth': 5} (3 of 5 folds) |
| B + S | 67 | XGBoost | 0.158 +/- 0.011 | 0.067 | 2.37 | 0.698 +/- 0.013 | 0.232 +/- 0.015 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} (3 of 5 folds) |
| B + S | 67 | MLP | 0.157 +/- 0.005 | 0.067 | 2.35 | 0.694 +/- 0.011 | 0.230 +/- 0.012 | {'weight_decay': 0.001, 'n_layers': 3, 'hidden_units': 16, 'dropout': 0.5} (2 of 5 folds) |
| B + N + S | 79 | Logistic regression | 0.161 +/- 0.004 | 0.067 | 2.40 | 0.695 +/- 0.018 | 0.227 +/- 0.015 | {'C': 0.0003} (5 of 5 folds) |
| B + N + S | 79 | Random forest | 0.157 +/- 0.004 | 0.067 | 2.35 | 0.693 +/- 0.018 | 0.232 +/- 0.023 | {'min_samples_leaf': 100, 'max_features': 0.5, 'max_depth': 5} (2 of 5 folds) |
| B + N + S | 79 | XGBoost | 0.158 +/- 0.011 | 0.067 | 2.36 | 0.697 +/- 0.014 | 0.232 +/- 0.020 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} (3 of 5 folds) |
| B + N + S | 79 | MLP | 0.156 +/- 0.008 | 0.067 | 2.33 | 0.691 +/- 0.009 | 0.229 +/- 0.013 | {'weight_decay': 0.001, 'n_layers': 1, 'hidden_units': 256, 'dropout': 0.3} (3 of 5 folds) |

### Settings at the edge of their search range

A chosen value that is the first or last value of its range (ranges with at least 3 values) suggests the range is too narrow. The final setting is the one refitted on all of c1 for c2.

| features | model | folds with a setting at an edge | parameters at an edge (all folds) | final setting for c2 | final setting at an edge |
| --- | --- | --- | --- | --- | --- |
| B | Logistic regression | 0 of 5 | none | {'C': 0.001} | none |
| B | Random forest | 5 of 5 | max_depth=3, max_features=0.5, min_samples_leaf=100 | {'min_samples_leaf': 5, 'max_features': 'sqrt', 'max_depth': 3} | max_features=sqrt, max_depth=3 |
| B | XGBoost | 5 of 5 | colsample_bytree=0.5, learning_rate=0.005, max_depth=1, min_child_weight=50, n_estimators=200, n_estimators=2000 | {'reg_lambda': 10.0, 'n_estimators': 500, 'min_child_weight': 5, 'max_depth': 1, 'learning_rate': 0.01, 'colsample_bytree': 0.7} | max_depth=1 |
| B | MLP | 5 of 5 | dropout=0.0, dropout=0.5, hidden_units=256, n_layers=1, n_layers=3, weight_decay=0.01, weight_decay=1e-05 | {'weight_decay': 0.001, 'n_layers': 3, 'hidden_units': 64, 'dropout': 0.3} | n_layers=3 |
| B + N | Logistic regression | 0 of 5 | none | {'C': 0.001} | none |
| B + N | Random forest | 4 of 5 | max_depth=3, max_features=0.5, max_features=sqrt, min_samples_leaf=100 | {'min_samples_leaf': 100, 'max_features': 0.5, 'max_depth': 5} | min_samples_leaf=100, max_features=0.5 |
| B + N | XGBoost | 5 of 5 | colsample_bytree=0.5, learning_rate=0.005, max_depth=1, min_child_weight=50, n_estimators=200, n_estimators=2000 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} | n_estimators=2000, min_child_weight=50, max_depth=1, learning_rate=0.005 |
| B + N | MLP | 5 of 5 | dropout=0.0, dropout=0.5, hidden_units=16, hidden_units=256, n_layers=1, n_layers=3 | {'weight_decay': 0.01, 'n_layers': 2, 'hidden_units': 256, 'dropout': 0.1} | weight_decay=0.01, hidden_units=256 |
| B + S | Logistic regression | 0 of 5 | none | {'C': 0.001} | none |
| B + S | Random forest | 5 of 5 | max_depth=3, max_features=0.5, max_features=sqrt, min_samples_leaf=100 | {'min_samples_leaf': 5, 'max_features': 'sqrt', 'max_depth': 3} | max_features=sqrt, max_depth=3 |
| B + S | XGBoost | 5 of 5 | colsample_bytree=0.5, learning_rate=0.005, max_depth=1, min_child_weight=50, n_estimators=200, n_estimators=2000 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} | n_estimators=2000, min_child_weight=50, max_depth=1, learning_rate=0.005 |
| B + S | MLP | 5 of 5 | dropout=0.5, hidden_units=16, hidden_units=256, n_layers=1, n_layers=3, weight_decay=0.01 | {'weight_decay': 0.001, 'n_layers': 1, 'hidden_units': 256, 'dropout': 0.3} | n_layers=1, hidden_units=256 |
| B + N + S | Logistic regression | 0 of 5 | none | {'C': 0.001} | none |
| B + N + S | Random forest | 5 of 5 | max_depth=3, max_features=0.5, max_features=sqrt, min_samples_leaf=1, min_samples_leaf=100 | {'min_samples_leaf': 5, 'max_features': 'sqrt', 'max_depth': 3} | max_features=sqrt, max_depth=3 |
| B + N + S | XGBoost | 5 of 5 | colsample_bytree=0.5, learning_rate=0.005, max_depth=1, min_child_weight=50, n_estimators=200, n_estimators=2000 | {'reg_lambda': 10.0, 'n_estimators': 2000, 'min_child_weight': 50, 'max_depth': 1, 'learning_rate': 0.005, 'colsample_bytree': 0.7} | n_estimators=2000, min_child_weight=50, max_depth=1, learning_rate=0.005 |
| B + N + S | MLP | 5 of 5 | dropout=0.0, dropout=0.5, hidden_units=16, hidden_units=256, n_layers=1, n_layers=3 | {'weight_decay': 0.01, 'n_layers': 2, 'hidden_units': 256, 'dropout': 0.1} | weight_decay=0.01, hidden_units=256 |

### Pre-declared choices for c2

Best configuration per algorithm (highest mean c1 AUPRC): Logistic regression: B + N + S (0.161); Random forest: B (0.160); XGBoost: B + S (0.158); MLP: B + S (0.157). Primary model for RQ2 and RQ3: **Logistic regression | B + N + S** (mean c1 AUPRC 0.161).

### Top k of the supply ranking (pooled out-of-fold scores)

| features | model | supply precision@50/100/200 | supply-r3 precision@50/100/200 | supply-r3 recall@50/100/200 | supply-r3 AUPRC from supply scores |
| --- | --- | --- | --- | --- | --- |
| CHANCE (random ranking) |  | 0.067 at every k | 0.050 at every k | 0.003 / 0.006 / 0.011 | 0.050 |
| B | Logistic regression | 0.340 / 0.300 / 0.275 | 0.260 / 0.230 / 0.215 | 0.015 / 0.026 / 0.049 | 0.120 |
| B | Random forest | 0.340 / 0.280 / 0.275 | 0.260 / 0.210 / 0.220 | 0.015 / 0.024 / 0.050 | 0.123 |
| B | XGBoost | 0.300 / 0.260 / 0.230 | 0.240 / 0.200 / 0.175 | 0.014 / 0.023 / 0.040 | 0.119 |
| B | MLP | 0.380 / 0.340 / 0.290 | 0.280 / 0.250 / 0.210 | 0.016 / 0.028 / 0.048 | 0.118 |
| B + N | Logistic regression | 0.400 / 0.340 / 0.270 | 0.280 / 0.240 / 0.215 | 0.016 / 0.027 / 0.049 | 0.122 |
| B + N | Random forest | 0.260 / 0.300 / 0.285 | 0.220 / 0.250 / 0.230 | 0.012 / 0.028 / 0.052 | 0.123 |
| B + N | XGBoost | 0.240 / 0.230 / 0.225 | 0.180 / 0.170 / 0.175 | 0.010 / 0.019 / 0.040 | 0.117 |
| B + N | MLP | 0.260 / 0.220 / 0.235 | 0.220 / 0.190 / 0.195 | 0.012 / 0.022 / 0.044 | 0.114 |
| B + S | Logistic regression | 0.340 / 0.330 / 0.260 | 0.260 / 0.260 / 0.200 | 0.015 / 0.030 / 0.045 | 0.122 |
| B + S | Random forest | 0.320 / 0.290 / 0.280 | 0.200 / 0.220 / 0.205 | 0.011 / 0.025 / 0.047 | 0.122 |
| B + S | XGBoost | 0.300 / 0.260 / 0.225 | 0.220 / 0.170 / 0.170 | 0.012 / 0.019 / 0.039 | 0.120 |
| B + S | MLP | 0.220 / 0.230 / 0.270 | 0.160 / 0.180 / 0.185 | 0.009 / 0.020 / 0.042 | 0.114 |
| B + N + S | Logistic regression | 0.420 / 0.320 / 0.270 | 0.320 / 0.230 / 0.210 | 0.018 / 0.026 / 0.048 | 0.122 |
| B + N + S | Random forest | 0.280 / 0.260 / 0.265 | 0.220 / 0.210 / 0.210 | 0.012 / 0.024 / 0.048 | 0.120 |
| B + N + S | XGBoost | 0.280 / 0.280 / 0.230 | 0.240 / 0.180 / 0.175 | 0.014 / 0.020 / 0.040 | 0.120 |
| B + N + S | MLP | 0.280 / 0.250 / 0.250 | 0.200 / 0.200 / 0.190 | 0.011 / 0.023 / 0.043 | 0.118 |

### Leakage check: shuffled labels (fixed settings, all features)

| model | AUPRC (mean +/- SD) | prevalence | AUPRC / prevalence |
| --- | --- | --- | --- |
| Logistic regression | 0.067 +/- 0.002 | 0.067 | 1.00 |
| XGBoost | 0.066 +/- 0.006 | 0.067 | 0.99 |

Search spaces: `results/search_spaces.md`.
