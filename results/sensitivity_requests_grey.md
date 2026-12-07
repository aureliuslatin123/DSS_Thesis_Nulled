# Results with thread-level labels

<!-- section: 03 timelines -->
## 3. User timelines

`timelines.parquet`: 512,630 rows (one per user and active calendar month), 301,337 users. Staff and id 0 have no rows. Posts before the forum start and on the incomplete last day are not counted.

Columns per user-month: posts (total and per tier), threads started (total and per tier), replies written, very short replies (at most 10 characters), distinct subforums (Archive not counted), replies received, PM in-degree and out-degree.

`timelines_weekly.parquet`: 743,936 rows (one per user and active week on the user's own clock; week 1 = the first 7 days after the tenure start). Same columns without the PM degrees. Highest week number: 69; median: 4.

`user_firsts.parquet`: 299,691 users with at least one post. 173,154 have a grey-tier post and 33,124 started a thread at some time. Median number of posts in the first 14 days: 2.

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
| removed: crime post before cut-off | 16,946 | 23,646 |
| COHORT | 2,229 | 1,340 |
| cohort if only the feature window counted | 2,251 | 1,777 |
| extra users removed by 'any time before' | 22 | 437 |
| cohort users with any crime post in label window | 1,856 | 1,044 |

- Users in both cohorts: 19. A c1 entrant can never be in the c2 cohort (checked: 0).

### 4.2 Crime-active users and percentile limits

The percentiles are computed over all users with at least one post in a crime thread in the label window (veterans included), never over the cohort.

|  | c1 | c2 |
| --- | --- | --- |
| crime-active users (label window) | 118,563 | 79,728 |
| with >= 3 crime posts (entrants, all users) | 54,911 | 36,054 |
| % who started a crime thread | 4.8 | 4.1 |
| % with a reply on an own crime thread | 4.7 | 5.1 |
| % with a PM from a crime-active peer | 11.0 | 8.6 |

Limits per way of computing the percentile:

| run | limit computed as | crime threads started | replies received on own crime threads | PM in-degree from crime-active peers |
| --- | --- | --- | --- | --- |
| c1 | P90 over all crime-active users | 0.0 | 0.0 | 1.0 |
| c1 | P90 over users with a value above 0 | 4.0 | 220.0 | 7.0 |
| c1 | P75 over users with a value above 0 | 2.0 | 63.0 | 3.0 |
| c1 | P90 over all entrants | 0.0 | 0.0 | 2.0 |
| c2 | P90 over all crime-active users | 0.0 | 0.0 | 0.0 |
| c2 | P90 over users with a value above 0 | 5.0 | 217.1 | 13.0 |
| c2 | P75 over users with a value above 0 | 2.0 | 66.0 | 4.0 |
| c2 | P90 over all entrants | 0.0 | 0.0 | 1.0 |

A limit of 0 is raised to 1, otherwise every user would qualify.

### 4.3 Label variants

Entry = at least 3 posts in crime threads in the label window. 'Provider' = an entrant who started a crime thread. All counts are cohort users.

| label | rule | c1 positives | c1 % of cohort | c1 % of entrants | c2 positives | c2 % of cohort | c2 % of entrants |
| --- | --- | --- | --- | --- | --- | --- | --- |
| y_entry | at least 3 posts in crime threads | 716 | 32.12 | 100.0 | 371 | 27.69 | 100.0 |
| y_key_p90_all | REFERENCE ONLY (dropped): entry AND (threads OR replies OR PM in-degree >= P90 over all crime-active users, at least 1) | 132 | 5.92 | 18.4 | 72 | 5.37 | 19.4 |
| y_key_p90_nonzero | entry AND (threads OR replies >= P90 among non-zero, OR PM in-degree >= P90 among non-zero) | 18 | 0.81 | 2.5 | 6 | 0.45 | 1.6 |
| y_key_p75_nonzero | entry AND (threads OR replies >= P75 among non-zero, OR PM in-degree >= P90 among non-zero) | 29 | 1.30 | 4.1 | 15 | 1.12 | 4.0 |
| y_key_p90_entrants | entry AND (threads OR replies >= P90 over all entrants, at least 1, OR PM in-degree >= P90 among non-zero) | 55 | 2.47 | 7.7 | 30 | 2.24 | 8.1 |
| y_provider | entry AND at least 1 crime thread started | 52 | 2.33 | 7.3 | 28 | 2.09 | 7.5 |
| y_provider_r3 | provider AND at least 3 distinct repliers on own crime threads | 40 | 1.79 | 5.6 | 16 | 1.19 | 4.3 |
| y_provider_r5 | provider AND at least 5 distinct repliers on own crime threads | 32 | 1.44 | 4.5 | 12 | 0.90 | 3.2 |
| y_provider_or_pm_hub | provider OR (entry AND PM in-degree >= P90 among non-zero) | 55 | 2.47 | 7.7 | 30 | 2.24 | 8.1 |

### 4.4 Missing posts next to the share of positives

Data dictionary 1.17: the cause of the missing posts is unknown, so the rate is shown next to the label shares of each run.

| run | cohort | entry % | provider % | missing post ids %, feature window | missing post ids %, label window |
| --- | --- | --- | --- | --- | --- |
| c1 | 2,229 | 32.12 | 2.33 | 19.6 | 23.6 |
| c2 | 1,340 | 27.69 | 2.09 | 21.8 | 4.6 |
