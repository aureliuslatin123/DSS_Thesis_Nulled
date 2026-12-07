# Results with thread-level labels

**Previous design 'entry'** (kept for the design comparison in the appendix only).

<!-- section: 03 timelines -->
## 3. User timelines

`timelines.parquet`: 512,630 rows (one per user and active calendar month), 301,337 users. Staff and id 0 have no rows. Posts before the forum start and on the incomplete last day are not counted.

Columns per user-month: posts (total and per tier), threads started (total and per tier), replies written, very short replies (at most 10 characters), distinct subforums (Archive not counted), replies received, PM in-degree and out-degree.

`timelines_weekly.parquet`: 743,936 rows (one per user and active week on the user's own clock; week 1 = the first 7 days after the tenure start). Same columns without the PM degrees. Highest week number: 69; median: 4.

`user_firsts.parquet`: 299,691 users with at least one post. 172,066 have a grey-tier post and 33,124 started a thread at some time. Median number of posts in the first 14 days: 2.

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
| removed: crime post before cut-off | 16,978 | 23,694 |
| COHORT | 2,197 | 1,292 |
| cohort if only the feature window counted | 2,218 | 1,724 |
| extra users removed by 'any time before' | 21 | 432 |
| cohort users with any crime post in label window | 1,833 | 1,006 |

- Users in both cohorts: 17. A c1 entrant can never be in the c2 cohort (checked: 0).

### 4.2 Crime-active users and percentile limits

The percentiles are computed over all users with at least one post in a crime thread in the label window (veterans included), never over the cohort.

|  | c1 | c2 |
| --- | --- | --- |
| crime-active users (label window) | 118,741 | 79,982 |
| with >= 3 crime posts (entrants, all users) | 55,063 | 36,219 |
| % who started a crime thread | 5.0 | 4.3 |
| % with a reply on an own crime thread | 4.9 | 5.3 |
| % with a PM from a crime-active peer | 11.0 | 8.6 |

Limits per way of computing the percentile:

| run | limit computed as | crime threads started | replies received on own crime threads | PM in-degree from crime-active peers |
| --- | --- | --- | --- | --- |
| c1 | P90 over all crime-active users | 0.0 | 0.0 | 1.0 |
| c1 | P90 over users with a value above 0 | 4.0 | 211.0 | 7.0 |
| c1 | P75 over users with a value above 0 | 2.0 | 60.0 | 3.0 |
| c1 | P90 over all entrants | 0.0 | 0.0 | 2.0 |
| c2 | P90 over all crime-active users | 0.0 | 0.0 | 0.0 |
| c2 | P90 over users with a value above 0 | 5.0 | 210.0 | 13.0 |
| c2 | P75 over users with a value above 0 | 2.0 | 63.0 | 4.0 |
| c2 | P90 over all entrants | 0.0 | 1.0 | 1.0 |

A limit of 0 is raised to 1, otherwise every user would qualify.

### 4.3 Label variants

Entry = at least 3 posts in crime threads in the label window. 'Provider' = an entrant who started a crime thread. All counts are cohort users.

| label | rule | c1 positives | c1 % of cohort | c1 % of entrants | c2 positives | c2 % of cohort | c2 % of entrants |
| --- | --- | --- | --- | --- | --- | --- | --- |
| y_entry | at least 3 posts in crime threads | 713 | 32.45 | 100.0 | 361 | 27.94 | 100.0 |
| y_key_p90_all | REFERENCE ONLY (dropped): entry AND (threads OR replies OR PM in-degree >= P90 over all crime-active users, at least 1) | 134 | 6.10 | 18.8 | 69 | 5.34 | 19.1 |
| y_key_p90_nonzero | entry AND (threads OR replies >= P90 among non-zero, OR PM in-degree >= P90 among non-zero) | 19 | 0.86 | 2.7 | 6 | 0.46 | 1.7 |
| y_key_p75_nonzero | entry AND (threads OR replies >= P75 among non-zero, OR PM in-degree >= P90 among non-zero) | 33 | 1.50 | 4.6 | 15 | 1.16 | 4.2 |
| y_key_p90_entrants | entry AND (threads OR replies >= P90 over all entrants, at least 1, OR PM in-degree >= P90 among non-zero) | 59 | 2.69 | 8.3 | 30 | 2.32 | 8.3 |
| y_provider | entry AND at least 1 crime thread started | 57 | 2.59 | 8.0 | 28 | 2.17 | 7.8 |
| y_provider_r3 | provider AND at least 3 distinct repliers on own crime threads | 44 | 2.00 | 6.2 | 16 | 1.24 | 4.4 |
| y_provider_r5 | provider AND at least 5 distinct repliers on own crime threads | 35 | 1.59 | 4.9 | 12 | 0.93 | 3.3 |
| y_provider_or_pm_hub | provider OR (entry AND PM in-degree >= P90 among non-zero) | 59 | 2.69 | 8.3 | 30 | 2.32 | 8.3 |

### 4.4 Missing posts next to the share of positives

Data dictionary 1.17: the cause of the missing posts is unknown, so the rate is shown next to the label shares of each run.

| run | cohort | entry % | provider % | missing post ids %, feature window | missing post ids %, label window |
| --- | --- | --- | --- | --- | --- |
| c1 | 2,197 | 32.45 | 2.59 | 19.6 | 23.6 |
| c2 | 1,292 | 27.94 | 2.17 | 21.8 | 4.6 |

<!-- section: 05 features c1 -->
## 5. Behavioural features (run c1)

`features_c1.parquet`: 2,197 cohort users, 51 features with prefix `beh_`.

Metrics (the same for both clocks): log(1 + posts) in total and per tier (benign, grey, unknown), smoothed grey share, log(1 + threads started), log(1 + replies received), log(1 + distinct subforums), smoothed share of very short replies (at most 10 characters). Crime-tier counts are not features: they are zero for every cohort user by definition (checked).

- **Monthly, calendar clock (`beh_mo_`)**: months 2015-02 to 2015-06; mean, change (last two months minus first two) and slope per metric, plus recent volume. Months before the tenure start are missing.
- **Weekly, own clock (`beh_wk_`)**: week 1 = the first 7 days after the user's tenure start. Only weeks that are complete before the cut-off count. Mean per metric over those weeks, and slope when there are at least 3 of them.
- **Time-to (`beh_tt_`)**: days from tenure start to the first grey-tier post and to the first thread started (missing when it has not happened before the cut-off), and log(1 + posts in the first 14 days) (missing when the user joined less than 14 days before the cut-off).
- **Both clocks**: tenure in days, recency in months.

How much history the cohort has:

| observed feature months | users |
| --- | --- |
| 5 | 63 |
| 4 | 81 |
| 3 | 112 |
| 2 | 749 |
| 1 | 1,192 |

| complete weeks before the cut-off | users |
| --- | --- |
| 0 | 394 |
| 1-2 | 494 |
| 3-4 | 439 |
| 5-8 | 641 |
| 9-12 | 85 |
| 13 or more | 144 |

Share of users for whom the features can be computed:

| features | part | number | users with a value % |
| --- | --- | --- | --- |
| monthly (beh_mo_) | mean | 9 | 100.0 |
| monthly (beh_mo_) | change | 9 | 6.6 |
| monthly (beh_mo_) | slope | 9 | 45.7 |
| weekly (beh_wk_) | mean | 9 | 82.1 |
| weekly (beh_wk_) | slope | 9 | 59.6 |
| time-to | beh_tt_days_to_first_grey | 1 | 93.5 |
| time-to | beh_tt_days_to_first_thread | 1 | 2.3 |
| time-to | beh_tt_posts_first_14d | 1 | 69.0 |

- Checks passed: no information from the cut-off or later (months end at the cut-off, weeks are complete before it, first events lie before it); no label or snapshot column in the feature file; no activity in a masked month.

### Mean trajectories by later outcome: calendar months

![Mean trajectories, calendar months](figures/main_trajectories_months_c1.png)

Each line is the mean over the users of one group in that period; the band is +/- 1.96 standard errors. Groups are defined by what the user does AFTER the cut-off. Counts are raw (not log). The share of replies in crime threads is averaged over the users who wrote a reply in that period. Posts in crime threads and the share of replies in crime threads are not shown: the entry cohort has no crime-thread post before the cut-off, so both are 0 by definition. The same numbers as a table:

| metric | group | Feb 2015 | Mar 2015 | Apr 2015 | May 2015 | Jun 2015 |
| --- | --- | --- | --- | --- | --- | --- |
| Users observed | non-entrants | 42 | 89 | 158 | 685 | 1,484 |
| Users observed | entrants (no crime thread started) | 20 | 49 | 89 | 299 | 656 |
| Users observed | providers | 1 | 6 | 9 | 21 | 57 |
| Posts | non-entrants | 0.69 | 0.62 | 0.32 | 0.74 | 1.07 |
| Posts | entrants (no crime thread started) | 0.70 | 0.61 | 0.43 | 0.77 | 1.20 |
| Posts | providers | 2.00 | 0.67 | 0.56 | 0.86 | 1.14 |
| Threads started | non-entrants | 0.02 | 0.01 | 0.01 | 0.01 | 0.01 |
| Threads started | entrants (no crime thread started) | 0.00 | 0.02 | 0.03 | 0.01 | 0.04 |
| Threads started | providers | 0.00 | 0.00 | 0.00 | 0.00 | 0.05 |
| Replies received | non-entrants | 0.05 | 0.01 | 0.06 | 0.03 | 0.12 |
| Replies received | entrants (no crime thread started) | 0.00 | 0.00 | 0.42 | 0.02 | 0.11 |
| Replies received | providers | 0.00 | 0.00 | 0.00 | 0.00 | 1.86 |
| Grey share (smoothed) | non-entrants | 0.60 | 0.57 | 0.53 | 0.58 | 0.63 |
| Grey share (smoothed) | entrants (no crime thread started) | 0.57 | 0.55 | 0.55 | 0.56 | 0.62 |
| Grey share (smoothed) | providers | 0.75 | 0.61 | 0.55 | 0.59 | 0.58 |

### Mean trajectories by later outcome: weeks since the tenure start

![Mean trajectories, weeks since the tenure start](figures/main_trajectories_weeks_c1.png)

Each line is the mean over the users of one group in that period; the band is +/- 1.96 standard errors. Groups are defined by what the user does AFTER the cut-off. Counts are raw (not log). The share of replies in crime threads is averaged over the users who wrote a reply in that period. Posts in crime threads and the share of replies in crime threads are not shown: the entry cohort has no crime-thread post before the cut-off, so both are 0 by definition. Weeks: week 1 = the first 7 days after the tenure start; a week counts only when it was complete before the cut-off; weeks 1 to 20 are shown, later weeks have few users. The same numbers as a table:

| metric | group | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Users observed | non-entrants | 1,226 | 1,032 | 894 | 751 | 591 | 446 | 319 | 207 | 139 | 121 | 106 | 98 | 89 | 74 | 52 | 49 | 45 | 36 | 33 | 26 |
| Users observed | entrants (no crime thread started) | 533 | 448 | 387 | 324 | 260 | 208 | 157 | 108 | 81 | 70 | 64 | 56 | 49 | 41 | 34 | 29 | 21 | 18 | 14 | 7 |
| Users observed | providers | 44 | 37 | 28 | 22 | 19 | 16 | 14 | 10 | 9 | 8 | 8 | 8 | 6 | 6 | 1 | 1 | 1 | 1 | 1 | 0 |
| Posts | non-entrants | 0.99 | 0.12 | 0.18 | 0.11 | 0.12 | 0.09 | 0.10 | 0.09 | 0.02 | 0.02 | 0.03 | 0.03 | 0.07 | 0.09 | 0.04 | 0.10 | 0.00 | 0.03 | 0.18 | 0.08 |
| Posts | entrants (no crime thread started) | 1.10 | 0.12 | 0.16 | 0.15 | 0.09 | 0.09 | 0.06 | 0.04 | 0.04 | 0.04 | 0.03 | 0.07 | 0.00 | 0.05 | 0.00 | 0.14 | 0.10 | 0.22 | 0.14 | 0.00 |
| Posts | providers | 1.27 | 0.08 | 0.11 | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.12 | 0.38 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | nan |
| Threads started | non-entrants | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Threads started | entrants (no crime thread started) | 0.03 | 0.00 | 0.01 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.07 | 0.00 |
| Threads started | providers | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | nan |
| Replies received | non-entrants | 0.14 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Replies received | entrants (no crime thread started) | 0.11 | 0.00 | 0.02 | 0.02 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.29 | 0.00 |
| Replies received | providers | 0.14 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | nan |
| Grey share (smoothed) | non-entrants | 0.62 | 0.52 | 0.52 | 0.51 | 0.52 | 0.51 | 0.51 | 0.51 | 0.50 | 0.50 | 0.50 | 0.50 | 0.51 | 0.51 | 0.50 | 0.51 | 0.50 | 0.50 | 0.52 | 0.50 |
| Grey share (smoothed) | entrants (no crime thread started) | 0.60 | 0.51 | 0.52 | 0.52 | 0.51 | 0.51 | 0.51 | 0.51 | 0.51 | 0.51 | 0.51 | 0.51 | 0.50 | 0.51 | 0.50 | 0.52 | 0.52 | 0.51 | 0.52 | 0.50 |
| Grey share (smoothed) | providers | 0.62 | 0.50 | 0.51 | 0.51 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.52 | 0.51 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | nan |

<!-- section: 05 features c2 -->
## 5. Behavioural features (run c2)

`features_c2.parquet`: 1,292 cohort users, 51 features with prefix `beh_`.

Metrics (the same for both clocks): log(1 + posts) in total and per tier (benign, grey, unknown), smoothed grey share, log(1 + threads started), log(1 + replies received), log(1 + distinct subforums), smoothed share of very short replies (at most 10 characters). Crime-tier counts are not features: they are zero for every cohort user by definition (checked).

- **Monthly, calendar clock (`beh_mo_`)**: months 2015-08 to 2015-12; mean, change (last two months minus first two) and slope per metric, plus recent volume. Months before the tenure start are missing.
- **Weekly, own clock (`beh_wk_`)**: week 1 = the first 7 days after the user's tenure start. Only weeks that are complete before the cut-off count. Mean per metric over those weeks, and slope when there are at least 3 of them.
- **Time-to (`beh_tt_`)**: days from tenure start to the first grey-tier post and to the first thread started (missing when it has not happened before the cut-off), and log(1 + posts in the first 14 days) (missing when the user joined less than 14 days before the cut-off).
- **Both clocks**: tenure in days, recency in months.

How much history the cohort has:

| observed feature months | users |
| --- | --- |
| 5 | 256 |
| 4 | 171 |
| 3 | 169 |
| 2 | 210 |
| 1 | 486 |

| complete weeks before the cut-off | users |
| --- | --- |
| 0 | 165 |
| 1-2 | 262 |
| 3-4 | 87 |
| 5-8 | 191 |
| 9-12 | 156 |
| 13 or more | 431 |

Share of users for whom the features can be computed:

| features | part | number | users with a value % |
| --- | --- | --- | --- |
| monthly (beh_mo_) | mean | 9 | 100.0 |
| monthly (beh_mo_) | change | 9 | 33.0 |
| monthly (beh_mo_) | slope | 9 | 62.4 |
| weekly (beh_wk_) | mean | 9 | 87.2 |
| weekly (beh_wk_) | slope | 9 | 67.0 |
| time-to | beh_tt_days_to_first_grey | 1 | 85.0 |
| time-to | beh_tt_days_to_first_thread | 1 | 8.2 |
| time-to | beh_tt_posts_first_14d | 1 | 77.9 |

- Checks passed: no information from the cut-off or later (months end at the cut-off, weeks are complete before it, first events lie before it); no label or snapshot column in the feature file; no activity in a masked month.

<!-- section: 05b nlp features c1 -->
## 5b. Light NLP features (run c1)

TF-IDF fitted on the 558,636 posts with text of the c1 feature window (2015-02-01 to 2015-07-01, end not included) and then frozen: 18,759 words (English stop words removed, a word must occur in at least 5 posts, sublinear term frequency; scikit-learn 1.5.2).

- Crime centroid: mean TF-IDF vector of 317,892 posts in crime-tier threads. Other centroid: 223,388 posts in benign- and grey-tier threads. Posts in 'unknown' threads are in neither.
- Per cohort user and month: `crime_sim` = cosine similarity of the month's text to the crime centroid; `crime_contrast` = that similarity minus the similarity to the other centroid. The contrast is an addition to the plan: most posts in every tier are short 'thanks'-type replies, so plain similarity partly measures that style instead of topic.
- 2,310 user-months with text for 2,189 of 2,197 cohort users; 103 of these texts contain no known word and count as missing.
- TF-IDF and centroids use text and thread tiers only, never a user's label. In the cross-validation they are fitted once on the whole c1 window, not per fold.

Words most typical of the crime centroid: thanks, thank, thx, nice, man, share, sharing, bro, works, work, mate, try, job, awesome, great, lot, dude, wow, crack, testing.

Words most typical of the other centroid: ty, welcome, bump, kappa, account, hi, bol, just, script, like, hello, com, game, scripts, nulled, pm, don, got, think, forum.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_crime_sim_mean | 95.2 | 0.2599 |
| nlp_crime_sim_change | 0.4 | -0.1042 |
| nlp_crime_sim_slope | 5.0 | -0.0379 |
| nlp_crime_contrast_mean | 95.2 | 0.0161 |
| nlp_crime_contrast_change | 0.4 | -0.0515 |
| nlp_crime_contrast_slope | 5.0 | -0.0060 |

<!-- section: 05b nlp features c2 -->
## 5b. Light NLP features (run c2)

TF-IDF fitted on the 558,636 posts with text of the c1 feature window (2015-02-01 to 2015-07-01, end not included) and then frozen: 18,759 words (English stop words removed, a word must occur in at least 5 posts, sublinear term frequency; scikit-learn 1.5.2).

- Crime centroid: mean TF-IDF vector of 317,892 posts in crime-tier threads. Other centroid: 223,388 posts in benign- and grey-tier threads. Posts in 'unknown' threads are in neither.
- Per cohort user and month: `crime_sim` = cosine similarity of the month's text to the crime centroid; `crime_contrast` = that similarity minus the similarity to the other centroid. The contrast is an addition to the plan: most posts in every tier are short 'thanks'-type replies, so plain similarity partly measures that style instead of topic.
- 1,411 user-months with text for 1,289 of 1,292 cohort users; 41 of these texts contain no known word and count as missing.
- TF-IDF and centroids use text and thread tiers only, never a user's label. In the cross-validation they are fitted once on the whole c1 window, not per fold.

Words most typical of the crime centroid: thanks, thank, thx, nice, man, share, sharing, bro, works, work, mate, try, job, awesome, great, lot, dude, wow, crack, testing.

Words most typical of the other centroid: ty, welcome, bump, kappa, account, hi, bol, just, script, like, hello, com, game, scripts, nulled, pm, don, got, think, forum.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_crime_sim_mean | 97.0 | 0.2653 |
| nlp_crime_sim_change | 1.8 | -0.0212 |
| nlp_crime_sim_slope | 7.7 | -0.0083 |
| nlp_crime_contrast_mean | 97.0 | 0.0084 |
| nlp_crime_contrast_change | 1.8 | 0.0015 |
| nlp_crime_contrast_slope | 7.7 | -0.0045 |

<!-- section: 05c sna features c1 -->
## 5c. SNA features: reply and PM network (run c1)

Both networks are built from the feature window only (2015-02-01 to 2015-07-01, end not included). Degrees on log scale; PageRank and betweenness as percentile ranks among the users of the network with a value above 0 (a value of 0 stays 0; scale-free); betweenness approximated with 300 random sources (seed 42); crime-active neighbours = linked users who posted in a crime thread in the feature window. Eigenvector centrality is not used (PageRank is its damped, convergent version).

| network | users | edges (pairs) | cohort users in the network % | cohort users with a crime-active neighbour % | betweenness sample |
| --- | --- | --- | --- | --- | --- |
| sna_reply | 61,116 | 396,804 | 62.0 | 61.7 | 300 |
| sna_pm | 6,224 | 27,580 | 2.2 | 2.1 | 300 |

| feature | cohort users above 0 % | mean |
| --- | --- | --- |
| sna_reply_in_degree | 1.9 | 0.031 |
| sna_reply_out_degree | 61.1 | 0.542 |
| sna_reply_pagerank | 62.0 | 0.296 |
| sna_reply_betweenness | 0.5 | 0.001 |
| sna_reply_crime_neighbours | 61.7 | 0.561 |
| sna_pm_in_degree | 1.5 | 0.013 |
| sna_pm_out_degree | 2.0 | 0.017 |
| sna_pm_pagerank | 2.2 | 0.008 |
| sna_pm_betweenness | 0.5 | 0.001 |
| sna_pm_crime_neighbours | 2.1 | 0.019 |

<!-- section: 05c sna features c2 -->
## 5c. SNA features: reply and PM network (run c2)

Both networks are built from the feature window only (2015-08-01 to 2016-01-01, end not included). Degrees on log scale; PageRank and betweenness as percentile ranks among the users of the network with a value above 0 (a value of 0 stays 0; scale-free); betweenness approximated with 300 random sources (seed 42); crime-active neighbours = linked users who posted in a crime thread in the feature window. Eigenvector centrality is not used (PageRank is its damped, convergent version).

| network | users | edges (pairs) | cohort users in the network % | cohort users with a crime-active neighbour % | betweenness sample |
| --- | --- | --- | --- | --- | --- |
| sna_reply | 155,022 | 1,341,540 | 98.5 | 96.3 | 300 |
| sna_pm | 20,279 | 69,375 | 7.0 | 6.8 | 300 |

| feature | cohort users above 0 % | mean |
| --- | --- | --- |
| sna_reply_in_degree | 5.5 | 0.097 |
| sna_reply_out_degree | 95.8 | 0.870 |
| sna_reply_pagerank | 98.5 | 0.458 |
| sna_reply_betweenness | 1.8 | 0.006 |
| sna_reply_crime_neighbours | 96.3 | 0.915 |
| sna_pm_in_degree | 5.7 | 0.055 |
| sna_pm_out_degree | 6.6 | 0.062 |
| sna_pm_pagerank | 7.0 | 0.035 |
| sna_pm_betweenness | 1.7 | 0.005 |
| sna_pm_crime_neighbours | 6.8 | 0.066 |

<!-- section: 05d thread context c1 -->
## 5d. Thread-context NLP features (run c1)

TF-IDF fitted on the 17,865 opening posts (title + text) of threads started in the c1 feature window, then frozen (11,660 words; scikit-learn 1.5.2). Crime centroid: 6,108 crime-tier opening posts; other centroid: 10,588 benign and grey ones.

- Per cohort user and month: the opening posts of the threads the user replied in (3,260 user-month-thread rows, 2,301 user-months), averaged; cosine similarity to the crime centroid and contrast with the other centroid.
- Every opening post used was written before the cut-off (checked).

Words most typical of crime opening posts: crack, cracked, hide, file, download, www, http, checker, mega, nz, password, https, virustotal, combo, cracking, cracker, leak, pass, analysis, version.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_ctx_crime_sim_mean | 98.9 | 0.2024 |
| nlp_ctx_crime_sim_change | 0.4 | -0.0224 |
| nlp_ctx_crime_sim_slope | 5.1 | -0.0061 |
| nlp_ctx_crime_contrast_mean | 98.9 | 0.0157 |
| nlp_ctx_crime_contrast_change | 0.4 | -0.0227 |
| nlp_ctx_crime_contrast_slope | 5.1 | -0.0043 |

<!-- section: 05d thread context c2 -->
## 5d. Thread-context NLP features (run c2)

TF-IDF fitted on the 17,865 opening posts (title + text) of threads started in the c1 feature window, then frozen (11,660 words; scikit-learn 1.5.2). Crime centroid: 6,108 crime-tier opening posts; other centroid: 10,588 benign and grey ones.

- Per cohort user and month: the opening posts of the threads the user replied in (2,272 user-month-thread rows, 1,368 user-months), averaged; cosine similarity to the crime centroid and contrast with the other centroid.
- Every opening post used was written before the cut-off (checked).

Words most typical of crime opening posts: crack, cracked, hide, file, download, www, http, checker, mega, nz, password, https, virustotal, combo, cracking, cracker, leak, pass, analysis, version.

| feature | users with a value % | mean |
| --- | --- | --- |
| nlp_ctx_crime_sim_mean | 97.1 | 0.1898 |
| nlp_ctx_crime_sim_change | 1.8 | -0.0023 |
| nlp_ctx_crime_sim_slope | 7.6 | -0.0029 |
| nlp_ctx_crime_contrast_mean | 97.1 | 0.0137 |
| nlp_ctx_crime_contrast_change | 1.8 | 0.0151 |
| nlp_ctx_crime_contrast_slope | 7.6 | -0.0047 |

<!-- section: 06 models -->
## 6. Pilot models (cross-validation inside c1)

**PRELIMINARY.** Design: entry. 2,197 cohort users of run c1; 713 positives for entry (32.45%), of whom 57 are positive for provider (2.59% of the cohort). 5-fold cross-validation (stratified, grouped by user), about 143 positives per validation fold. No tuning: fixed settings. The test run c2 is not used. Libraries: scikit-learn 1.5.2, xgboost 2.1.3; seed 42.

Only entry is modelled. AUPRC of random guessing equals the prevalence, so read every AUPRC against that column.

### 6.1 Entry: monthly calendar features versus weekly own-clock features

Tenure and recency are in every set. The heuristics use one monthly feature each.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) |
| --- | --- | --- | --- | --- | --- | --- |
| (none: fixed rule) | 1 | Heuristic: grey-share slope | 0.322 +/- 0.022 | 0.325 | 0.99 | 0.484 +/- 0.021 |
| (none: fixed rule) | 1 | Heuristic: recent volume | 0.355 +/- 0.030 | 0.325 | 1.10 | 0.516 +/- 0.043 |
| Monthly (calendar clock) | 30 | Logistic regression | 0.403 +/- 0.038 | 0.325 | 1.24 | 0.564 +/- 0.032 |
| Monthly (calendar clock) | 30 | XGBoost | 0.394 +/- 0.034 | 0.325 | 1.21 | 0.574 +/- 0.028 |
| Weekly + time-to (own clock) | 23 | Logistic regression | 0.408 +/- 0.051 | 0.325 | 1.26 | 0.575 +/- 0.017 |
| Weekly + time-to (own clock) | 23 | XGBoost | 0.399 +/- 0.022 | 0.325 | 1.23 | 0.581 +/- 0.025 |
| Monthly + weekly + time-to | 51 | Logistic regression | 0.399 +/- 0.039 | 0.325 | 1.23 | 0.562 +/- 0.020 |
| Monthly + weekly + time-to | 51 | XGBoost | 0.397 +/- 0.026 | 0.325 | 1.22 | 0.578 +/- 0.024 |

### 6.2 Entry: feature groups

B = all behavioural features (monthly + weekly + time-to); N = light NLP features; S = reply-network degrees.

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

### 6.3 Who is in the top k of the entry ranking? Entrants and providers

All 2,197 cohort users are ranked once by their out-of-fold entry score (each user is scored by the model that did not see that user). Precision@k = share of the top k with the label; provider recall@k = share of all 57 providers found in the top k. No model is trained on the provider label.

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

### 6.4 Leakage check: shuffled labels

Models trained and scored on randomly permuted entry labels must fall back to the prevalence.

| features | number of features | model | AUPRC (mean +/- SD) | prevalence (= chance) | AUPRC / prevalence | ROC-AUC (mean +/- SD) |
| --- | --- | --- | --- | --- | --- | --- |
| all behavioural, SHUFFLED labels | 51 | Logistic regression | 0.327 +/- 0.026 | 0.325 | 1.01 | 0.490 +/- 0.009 |
| all behavioural, SHUFFLED labels | 51 | XGBoost | 0.320 +/- 0.022 | 0.325 | 0.99 | 0.494 +/- 0.017 |

### 6.5 Sanity check: top 10 features by XGBoost gain (entry, all features, fitted on all of c1)

For a plausibility check only, not a result: importance and SHAP belong to Phase 5.

| feature | % of total gain |
| --- | --- |
| sna_reply_out_degree | 3.4 |
| beh_mo_threads_mean | 2.7 |
| beh_mo_subforums_mean | 2.7 |
| beh_tt_days_to_first_thread | 2.6 |
| beh_wk_posts_unknown_mean | 2.4 |
| beh_wk_subforums_mean | 2.3 |
| beh_mo_posts_unknown_slope | 2.3 |
| beh_wk_grey_share_mean | 2.3 |
| nlp_crime_contrast_mean | 2.2 |
| beh_mo_short_reply_share_change | 2.1 |
