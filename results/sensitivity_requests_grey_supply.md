# Results with thread-level labels

**Design 'supply escalation' (decided 17 Nov 2026).** Cohort: users who never started a crime thread before the cut-off; target: starts a crime thread in the label window. See src/04c_supply_labels.py.

<!-- section: 04 supply labels -->
## 4. Supply design: cohort and targets

Cohort = at least 1 post in the feature window and in the label window, and never started a crime thread before the cut-off (replies in crime threads allowed). Targets count crime threads started in the label window. c2: counts only.

|  | c1 | c2 |
| --- | --- | --- |
| active in both windows | 19,175 | 24,986 |
| removed: started a crime thread before cut-off | 1,505 | 3,521 |
| COHORT | 17,670 | 21,465 |
| cohort users who replied in crime threads before cut-off | 15,441 (87.4%) | 20,125 (93.8%) |
| starts >= 1 crime thread (%) | 1,147 (6.49) | 777 (3.62) |
| starts >= 2 crime threads (%) | 423 (2.39) | 281 (1.31) |
| crime thread with >= 3 repliers (%) | 886 (5.01) | 491 (2.29) |

<!-- section: 05 features c1 -->
## 5. Behavioural features (run c1)

`supply_features_c1.parquet`: 17,670 cohort users, 57 features with prefix `beh_`.

Metrics (the same for both clocks): log(1 + posts) in total and per tier (benign, grey, unknown), smoothed grey share, log(1 + threads started), log(1 + replies received), log(1 + distinct subforums), smoothed share of very short replies (at most 10 characters). Supply design: monthly crime consumption is added (log(1 + posts in crime threads), smoothed share of posts in crime threads); the cohort started no crime thread before the cut-off (checked), so these posts are replies.

- **Monthly, calendar clock (`beh_mo_`)**: months 2015-02 to 2015-06; mean, change (last two months minus first two) and slope per metric, plus recent volume. Months before the tenure start are missing.
- **Weekly, own clock (`beh_wk_`)**: week 1 = the first 7 days after the user's tenure start. Only weeks that are complete before the cut-off count. Mean per metric over those weeks, and slope when there are at least 3 of them.
- **Time-to (`beh_tt_`)**: days from tenure start to the first grey-tier post and to the first thread started (missing when it has not happened before the cut-off), and log(1 + posts in the first 14 days) (missing when the user joined less than 14 days before the cut-off).
- **Both clocks**: tenure in days, recency in months.

How much history the cohort has:

| observed feature months | users |
| --- | --- |
| 5 | 2,139 |
| 4 | 2,192 |
| 3 | 2,206 |
| 2 | 5,149 |
| 1 | 5,984 |

| complete weeks before the cut-off | users |
| --- | --- |
| 0 | 1,749 |
| 1-2 | 2,627 |
| 3-4 | 2,493 |
| 5-8 | 4,563 |
| 9-12 | 1,907 |
| 13 or more | 4,331 |

Share of users for whom the features can be computed:

| features | part | number | users with a value % |
| --- | --- | --- | --- |
| monthly (beh_mo_) | mean | 11 | 100.0 |
| monthly (beh_mo_) | change | 11 | 24.5 |
| monthly (beh_mo_) | slope | 11 | 66.1 |
| weekly (beh_wk_) | mean | 9 | 90.1 |
| weekly (beh_wk_) | slope | 9 | 75.2 |
| time-to | beh_tt_days_to_first_grey | 1 | 68.9 |
| time-to | beh_tt_days_to_first_thread | 1 | 11.1 |
| time-to | beh_tt_posts_first_14d | 1 | 82.2 |

- Checks passed: no information from the cut-off or later (months end at the cut-off, weeks are complete before it, first events lie before it); no label or snapshot column in the feature file; no activity in a masked month.

### Mean trajectories by later outcome: calendar months

![Mean trajectories, calendar months](figures/sensitivity_requests_grey_supply_trajectories_months_c1.png)

Each line is the mean over the users of one group in that period; the band is +/- 1.96 standard errors. Groups are defined by what the user does AFTER the cut-off. Counts are raw (not log). The share of replies in crime threads is averaged over the users who wrote a reply in that period. The same numbers as a table:

| metric | group | Feb 2015 | Mar 2015 | Apr 2015 | May 2015 | Jun 2015 |
| --- | --- | --- | --- | --- | --- | --- |
| Users observed | non-starters | 1,974 | 3,981 | 6,061 | 10,874 | 16,523 |
| Users observed | starters (< 3 repliers) | 32 | 69 | 98 | 171 | 261 |
| Users observed | starters (≥ 3 repliers) | 133 | 281 | 378 | 641 | 886 |
| Posts | non-starters | 6.18 | 5.29 | 4.30 | 5.20 | 4.33 |
| Posts | starters (< 3 repliers) | 11.09 | 10.03 | 10.97 | 14.61 | 10.35 |
| Posts | starters (≥ 3 repliers) | 10.98 | 9.96 | 7.89 | 12.47 | 11.10 |
| Posts in crime threads | non-starters | 4.32 | 3.21 | 2.62 | 2.68 | 2.27 |
| Posts in crime threads | starters (< 3 repliers) | 6.34 | 6.06 | 6.30 | 6.94 | 5.19 |
| Posts in crime threads | starters (≥ 3 repliers) | 7.43 | 5.89 | 4.58 | 6.04 | 5.77 |
| Share of replies in crime threads | non-starters | 0.79 | 0.68 | 0.71 | 0.59 | 0.53 |
| Share of replies in crime threads | starters (< 3 repliers) | 0.66 | 0.70 | 0.63 | 0.61 | 0.56 |
| Share of replies in crime threads | starters (≥ 3 repliers) | 0.77 | 0.65 | 0.66 | 0.56 | 0.54 |
| Threads started | non-starters | 0.07 | 0.07 | 0.05 | 0.10 | 0.07 |
| Threads started | starters (< 3 repliers) | 0.25 | 0.20 | 0.22 | 0.32 | 0.26 |
| Threads started | starters (≥ 3 repliers) | 0.13 | 0.12 | 0.17 | 0.33 | 0.24 |
| Replies received | non-starters | 0.33 | 1.39 | 0.74 | 1.41 | 0.93 |
| Replies received | starters (< 3 repliers) | 2.91 | 2.00 | 1.86 | 2.67 | 7.69 |
| Replies received | starters (≥ 3 repliers) | 0.52 | 1.73 | 1.44 | 2.95 | 2.56 |
| Grey share (smoothed) | non-starters | 0.36 | 0.41 | 0.42 | 0.43 | 0.45 |
| Grey share (smoothed) | starters (< 3 repliers) | 0.39 | 0.38 | 0.40 | 0.39 | 0.41 |
| Grey share (smoothed) | starters (≥ 3 repliers) | 0.33 | 0.40 | 0.42 | 0.40 | 0.41 |

### Mean trajectories by later outcome: weeks since the tenure start

![Mean trajectories, weeks since the tenure start](figures/sensitivity_requests_grey_supply_trajectories_weeks_c1.png)

Each line is the mean over the users of one group in that period; the band is +/- 1.96 standard errors. Groups are defined by what the user does AFTER the cut-off. Counts are raw (not log). The share of replies in crime threads is averaged over the users who wrote a reply in that period. Weeks: week 1 = the first 7 days after the tenure start; a week counts only when it was complete before the cut-off; weeks 1 to 20 are shown, later weeks have few users. The same numbers as a table:

| metric | group | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Users observed | non-starters | 14,878 | 13,541 | 12,389 | 11,204 | 10,051 | 8,952 | 7,866 | 6,780 | 5,785 | 5,153 | 4,545 | 4,236 | 3,981 | 3,543 | 2,788 | 2,316 | 2,051 | 1,846 | 1,599 | 1,215 |
| Users observed | starters (< 3 repliers) | 236 | 212 | 200 | 174 | 158 | 141 | 125 | 111 | 94 | 89 | 82 | 76 | 69 | 63 | 47 | 40 | 34 | 30 | 23 | 18 |
| Users observed | starters (≥ 3 repliers) | 807 | 763 | 705 | 655 | 592 | 545 | 490 | 416 | 359 | 324 | 302 | 289 | 281 | 262 | 201 | 152 | 137 | 128 | 114 | 99 |
| Posts | non-starters | 4.59 | 1.37 | 1.14 | 0.96 | 0.91 | 0.88 | 0.88 | 0.84 | 0.78 | 0.76 | 0.79 | 0.78 | 0.94 | 0.96 | 0.85 | 0.97 | 0.90 | 0.84 | 0.77 | 0.90 |
| Posts | starters (< 3 repliers) | 8.10 | 3.18 | 3.17 | 2.24 | 3.08 | 2.50 | 2.62 | 2.25 | 1.95 | 2.10 | 3.41 | 3.04 | 2.45 | 2.89 | 3.26 | 2.42 | 3.41 | 3.20 | 2.78 | 4.00 |
| Posts | starters (≥ 3 repliers) | 8.13 | 2.81 | 2.43 | 2.32 | 2.19 | 1.88 | 2.59 | 2.43 | 2.18 | 2.24 | 2.01 | 2.35 | 2.37 | 2.15 | 3.09 | 3.49 | 3.43 | 2.90 | 2.60 | 3.38 |
| Posts in crime threads | non-starters | 2.80 | 0.74 | 0.63 | 0.51 | 0.48 | 0.48 | 0.45 | 0.42 | 0.41 | 0.40 | 0.41 | 0.40 | 0.46 | 0.50 | 0.42 | 0.50 | 0.44 | 0.40 | 0.37 | 0.47 |
| Posts in crime threads | starters (< 3 repliers) | 4.56 | 1.61 | 1.57 | 1.18 | 1.77 | 1.28 | 1.34 | 1.10 | 0.85 | 0.93 | 1.55 | 1.59 | 1.35 | 1.52 | 1.79 | 1.00 | 1.65 | 1.30 | 1.26 | 2.28 |
| Posts in crime threads | starters (≥ 3 repliers) | 4.75 | 1.45 | 1.39 | 1.20 | 1.16 | 1.01 | 1.40 | 1.23 | 1.13 | 1.20 | 1.07 | 1.29 | 1.14 | 1.03 | 1.45 | 1.37 | 1.63 | 1.54 | 1.22 | 1.70 |
| Share of replies in crime threads | non-starters | 0.68 | 0.57 | 0.55 | 0.53 | 0.53 | 0.56 | 0.53 | 0.52 | 0.55 | 0.56 | 0.57 | 0.56 | 0.53 | 0.54 | 0.54 | 0.54 | 0.56 | 0.54 | 0.48 | 0.55 |
| Share of replies in crime threads | starters (< 3 repliers) | 0.67 | 0.53 | 0.54 | 0.58 | 0.53 | 0.62 | 0.63 | 0.54 | 0.43 | 0.52 | 0.60 | 0.57 | 0.64 | 0.66 | 0.60 | 0.61 | 0.44 | 0.32 | 0.52 | 0.37 |
| Share of replies in crime threads | starters (≥ 3 repliers) | 0.67 | 0.55 | 0.60 | 0.54 | 0.52 | 0.57 | 0.58 | 0.54 | 0.54 | 0.51 | 0.53 | 0.58 | 0.59 | 0.50 | 0.52 | 0.47 | 0.47 | 0.50 | 0.44 | 0.55 |
| Threads started | non-starters | 0.07 | 0.02 | 0.02 | 0.02 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.02 | 0.01 | 0.01 | 0.02 | 0.01 | 0.01 | 0.01 | 0.01 |
| Threads started | starters (< 3 repliers) | 0.19 | 0.07 | 0.07 | 0.06 | 0.06 | 0.06 | 0.06 | 0.08 | 0.05 | 0.10 | 0.07 | 0.05 | 0.01 | 0.05 | 0.19 | 0.03 | 0.06 | 0.00 | 0.00 | 0.00 |
| Threads started | starters (≥ 3 repliers) | 0.20 | 0.06 | 0.03 | 0.05 | 0.05 | 0.03 | 0.04 | 0.05 | 0.08 | 0.07 | 0.04 | 0.04 | 0.05 | 0.04 | 0.03 | 0.09 | 0.09 | 0.02 | 0.03 | 0.04 |
| Replies received | non-starters | 0.51 | 0.33 | 0.32 | 0.31 | 0.30 | 0.29 | 0.28 | 0.29 | 0.29 | 0.24 | 0.24 | 0.33 | 0.27 | 0.28 | 0.25 | 0.25 | 0.24 | 0.14 | 0.12 | 0.21 |
| Replies received | starters (< 3 repliers) | 0.94 | 0.69 | 1.21 | 0.28 | 1.01 | 0.57 | 0.54 | 0.57 | 0.62 | 0.64 | 1.35 | 0.91 | 0.52 | 1.43 | 2.26 | 0.38 | 0.32 | 0.07 | 0.17 | 0.11 |
| Replies received | starters (≥ 3 repliers) | 1.09 | 0.74 | 0.31 | 0.65 | 0.36 | 0.37 | 0.53 | 0.76 | 0.70 | 0.74 | 0.32 | 0.47 | 0.83 | 0.44 | 0.36 | 0.56 | 0.67 | 0.24 | 0.26 | 0.22 |
| Grey share (smoothed) | non-starters | 0.39 | 0.47 | 0.48 | 0.48 | 0.49 | 0.48 | 0.49 | 0.49 | 0.48 | 0.48 | 0.49 | 0.48 | 0.48 | 0.48 | 0.49 | 0.48 | 0.48 | 0.48 | 0.49 | 0.48 |
| Grey share (smoothed) | starters (< 3 repliers) | 0.37 | 0.45 | 0.46 | 0.47 | 0.45 | 0.46 | 0.46 | 0.47 | 0.47 | 0.46 | 0.47 | 0.47 | 0.46 | 0.45 | 0.46 | 0.45 | 0.46 | 0.44 | 0.46 | 0.48 |
| Grey share (smoothed) | starters (≥ 3 repliers) | 0.36 | 0.46 | 0.45 | 0.47 | 0.47 | 0.47 | 0.45 | 0.47 | 0.47 | 0.47 | 0.47 | 0.46 | 0.46 | 0.47 | 0.46 | 0.46 | 0.47 | 0.46 | 0.45 | 0.44 |

<!-- section: 05 features c2 -->
## 5. Behavioural features (run c2)

`supply_features_c2.parquet`: 21,465 cohort users, 57 features with prefix `beh_`.

Metrics (the same for both clocks): log(1 + posts) in total and per tier (benign, grey, unknown), smoothed grey share, log(1 + threads started), log(1 + replies received), log(1 + distinct subforums), smoothed share of very short replies (at most 10 characters). Supply design: monthly crime consumption is added (log(1 + posts in crime threads), smoothed share of posts in crime threads); the cohort started no crime thread before the cut-off (checked), so these posts are replies.

- **Monthly, calendar clock (`beh_mo_`)**: months 2015-08 to 2015-12; mean, change (last two months minus first two) and slope per metric, plus recent volume. Months before the tenure start are missing.
- **Weekly, own clock (`beh_wk_`)**: week 1 = the first 7 days after the user's tenure start. Only weeks that are complete before the cut-off count. Mean per metric over those weeks, and slope when there are at least 3 of them.
- **Time-to (`beh_tt_`)**: days from tenure start to the first grey-tier post and to the first thread started (missing when it has not happened before the cut-off), and log(1 + posts in the first 14 days) (missing when the user joined less than 14 days before the cut-off).
- **Both clocks**: tenure in days, recency in months.

How much history the cohort has:

| observed feature months | users |
| --- | --- |
| 5 | 8,949 |
| 4 | 2,389 |
| 3 | 2,496 |
| 2 | 2,961 |
| 1 | 4,670 |

| complete weeks before the cut-off | users |
| --- | --- |
| 0 | 1,029 |
| 1-2 | 2,767 |
| 3-4 | 1,252 |
| 5-8 | 2,769 |
| 9-12 | 2,247 |
| 13 or more | 11,401 |

Share of users for whom the features can be computed:

| features | part | number | users with a value % |
| --- | --- | --- | --- |
| monthly (beh_mo_) | mean | 11 | 100.0 |
| monthly (beh_mo_) | change | 11 | 52.8 |
| monthly (beh_mo_) | slope | 11 | 78.2 |
| weekly (beh_wk_) | mean | 9 | 95.2 |
| weekly (beh_wk_) | slope | 9 | 82.3 |
| time-to | beh_tt_days_to_first_grey | 1 | 74.3 |
| time-to | beh_tt_days_to_first_thread | 1 | 19.2 |
| time-to | beh_tt_posts_first_14d | 1 | 90.6 |

- Checks passed: no information from the cut-off or later (months end at the cut-off, weeks are complete before it, first events lie before it); no label or snapshot column in the feature file; no activity in a masked month.

<!-- section: 05b nlp features c1 -->
## 5b. Light NLP features (run c1)

TF-IDF fitted on the 558,636 posts with text of the c1 feature window (2015-02-01 to 2015-07-01, end not included) and then frozen: 18,759 words (English stop words removed, a word must occur in at least 5 posts, sublinear term frequency; scikit-learn 1.5.2).

- Crime centroid: mean TF-IDF vector of 314,725 posts in crime-tier threads. Other centroid: 226,555 posts in benign- and grey-tier threads. Posts in 'unknown' threads are in neither.
- Per cohort user and month: `crime_sim` = cosine similarity of the month's text to the crime centroid; `crime_contrast` = that similarity minus the similarity to the other centroid. The contrast is an addition to the plan: most posts in every tier are short 'thanks'-type replies, so plain similarity partly measures that style instead of topic.
- 27,466 user-months with text for 17,637 of 17,670 cohort users; 635 of these texts contain no known word and count as missing.
- TF-IDF and centroids use text and thread tiers only, never a user's label. In the cross-validation they are fitted once on the whole c1 window, not per fold. Supply design: cohort users may have replied in crime threads, so their own replies of the feature window can be part of the crime centroid (feature-window text only, no label).

Words most typical of the crime centroid: thanks, thank, thx, nice, man, share, sharing, bro, works, work, mate, job, try, awesome, dude, great, lot, wow, testing, gonna.

Words most typical of the other centroid: ty, welcome, bump, kappa, account, just, hi, bol, like, com, script, hello, http, nulled, www, scripts, don, game, pm, think.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_crime_sim_mean | 97.9 | 0.2555 |
| nlp_crime_sim_change | 11.8 | 0.0612 |
| nlp_crime_sim_slope | 34.7 | 0.0299 |
| nlp_crime_contrast_mean | 97.9 | 0.0105 |
| nlp_crime_contrast_change | 11.8 | -0.0076 |
| nlp_crime_contrast_slope | 34.7 | -0.0038 |

<!-- section: 05b nlp features c2 -->
## 5b. Light NLP features (run c2)

TF-IDF fitted on the 558,636 posts with text of the c1 feature window (2015-02-01 to 2015-07-01, end not included) and then frozen: 18,759 words (English stop words removed, a word must occur in at least 5 posts, sublinear term frequency; scikit-learn 1.5.2).

- Crime centroid: mean TF-IDF vector of 314,725 posts in crime-tier threads. Other centroid: 226,555 posts in benign- and grey-tier threads. Posts in 'unknown' threads are in neither.
- Per cohort user and month: `crime_sim` = cosine similarity of the month's text to the crime centroid; `crime_contrast` = that similarity minus the similarity to the other centroid. The contrast is an addition to the plan: most posts in every tier are short 'thanks'-type replies, so plain similarity partly measures that style instead of topic.
- 41,275 user-months with text for 21,443 of 21,465 cohort users; 746 of these texts contain no known word and count as missing.
- TF-IDF and centroids use text and thread tiers only, never a user's label. In the cross-validation they are fitted once on the whole c1 window, not per fold. Supply design: cohort users may have replied in crime threads, so their own replies of the feature window can be part of the crime centroid (feature-window text only, no label).

Words most typical of the crime centroid: thanks, thank, thx, nice, man, share, sharing, bro, works, work, mate, job, try, awesome, dude, great, lot, wow, testing, gonna.

Words most typical of the other centroid: ty, welcome, bump, kappa, account, just, hi, bol, like, com, script, hello, http, nulled, www, scripts, don, game, pm, think.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_crime_sim_mean | 98.6 | 0.2775 |
| nlp_crime_sim_change | 24.1 | 0.0526 |
| nlp_crime_sim_slope | 48.2 | 0.0232 |
| nlp_crime_contrast_mean | 98.6 | 0.0093 |
| nlp_crime_contrast_change | 24.1 | -0.0014 |
| nlp_crime_contrast_slope | 48.2 | -0.0013 |

<!-- section: 05c sna features c1 -->
## 5c. SNA features: reply and PM network (run c1)

Both networks are built from the feature window only (2015-02-01 to 2015-07-01, end not included). Degrees on log scale; PageRank and betweenness as percentile ranks among the users of the network with a value above 0 (a value of 0 stays 0; scale-free); betweenness approximated with 300 random sources (seed 42); crime-active neighbours = linked users who posted in a crime thread in the feature window. Eigenvector centrality is not used (PageRank is its damped, convergent version).

| network | users | edges (pairs) | cohort users in the network % | cohort users with a crime-active neighbour % | betweenness sample |
| --- | --- | --- | --- | --- | --- |
| sna_reply | 61,116 | 396,804 | 93.3 | 93.2 | 300 |
| sna_pm | 6,224 | 27,580 | 14.4 | 14.3 | 300 |

| feature | cohort users above 0 % | mean |
| --- | --- | --- |
| sna_reply_in_degree | 9.8 | 0.197 |
| sna_reply_out_degree | 93.1 | 1.649 |
| sna_reply_pagerank | 93.3 | 0.479 |
| sna_reply_betweenness | 8.1 | 0.037 |
| sna_reply_crime_neighbours | 93.2 | 1.691 |
| sna_pm_in_degree | 11.4 | 0.132 |
| sna_pm_out_degree | 13.2 | 0.156 |
| sna_pm_pagerank | 14.4 | 0.071 |
| sna_pm_betweenness | 5.9 | 0.027 |
| sna_pm_crime_neighbours | 14.3 | 0.171 |

<!-- section: 05c sna features c2 -->
## 5c. SNA features: reply and PM network (run c2)

Both networks are built from the feature window only (2015-08-01 to 2016-01-01, end not included). Degrees on log scale; PageRank and betweenness as percentile ranks among the users of the network with a value above 0 (a value of 0 stays 0; scale-free); betweenness approximated with 300 random sources (seed 42); crime-active neighbours = linked users who posted in a crime thread in the feature window. Eigenvector centrality is not used (PageRank is its damped, convergent version).

| network | users | edges (pairs) | cohort users in the network % | cohort users with a crime-active neighbour % | betweenness sample |
| --- | --- | --- | --- | --- | --- |
| sna_reply | 155,022 | 1,341,540 | 96.3 | 95.8 | 300 |
| sna_pm | 20,279 | 69,375 | 17.7 | 17.3 | 300 |

| feature | cohort users above 0 % | mean |
| --- | --- | --- |
| sna_reply_in_degree | 13.9 | 0.334 |
| sna_reply_out_degree | 96.0 | 1.980 |
| sna_reply_pagerank | 96.3 | 0.489 |
| sna_reply_betweenness | 10.6 | 0.050 |
| sna_reply_crime_neighbours | 95.8 | 2.041 |
| sna_pm_in_degree | 14.5 | 0.160 |
| sna_pm_out_degree | 15.7 | 0.181 |
| sna_pm_pagerank | 17.7 | 0.090 |
| sna_pm_betweenness | 6.9 | 0.030 |
| sna_pm_crime_neighbours | 17.3 | 0.200 |

<!-- section: 05d thread context c1 -->
## 5d. Thread-context NLP features (run c1)

TF-IDF fitted on the 17,865 opening posts (title + text) of threads started in the c1 feature window, then frozen (11,660 words; scikit-learn 1.5.2). Crime centroid: 5,477 crime-tier opening posts; other centroid: 11,219 benign and grey ones.

- Per cohort user and month: the opening posts of the threads the user replied in (208,164 user-month-thread rows, 27,473 user-months), averaged; cosine similarity to the crime centroid and contrast with the other centroid.
- Every opening post used was written before the cut-off (checked).

Words most typical of crime opening posts: hide, cracked, file, download, mega, nz, https, virustotal, crack, www, combo, checker, http, password, leak, analysis, cracking, pass, dump, scan.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_ctx_crime_sim_mean | 99.9 | 0.3362 |
| nlp_ctx_crime_sim_change | 12.2 | -0.0566 |
| nlp_ctx_crime_sim_slope | 35.8 | -0.0306 |
| nlp_ctx_crime_contrast_mean | 99.9 | 0.0394 |
| nlp_ctx_crime_contrast_change | 12.2 | -0.0206 |
| nlp_ctx_crime_contrast_slope | 35.8 | -0.0068 |

<!-- section: 05d thread context c2 -->
## 5d. Thread-context NLP features (run c2)

TF-IDF fitted on the 17,865 opening posts (title + text) of threads started in the c1 feature window, then frozen (11,660 words; scikit-learn 1.5.2). Crime centroid: 5,477 crime-tier opening posts; other centroid: 11,219 benign and grey ones.

- Per cohort user and month: the opening posts of the threads the user replied in (367,253 user-month-thread rows, 41,148 user-months), averaged; cosine similarity to the crime centroid and contrast with the other centroid.
- Every opening post used was written before the cut-off (checked).

Words most typical of crime opening posts: hide, cracked, file, download, mega, nz, https, virustotal, crack, www, combo, checker, http, password, leak, analysis, cracking, pass, dump, scan.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_ctx_crime_sim_mean | 99.8 | 0.3238 |
| nlp_ctx_crime_sim_change | 24.7 | -0.0383 |
| nlp_ctx_crime_sim_slope | 49.1 | -0.0248 |
| nlp_ctx_crime_contrast_mean | 99.8 | 0.0387 |
| nlp_ctx_crime_contrast_change | 24.7 | -0.0013 |
| nlp_ctx_crime_contrast_slope | 49.1 | -0.0014 |
