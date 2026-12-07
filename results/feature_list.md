# Appendix A: features of the final models (supply design, feature set B + N + S)

Definitions only: no data values and no user information. The list is the column list of
the B + N + S configurations in `data/interim/final/supply_final_settings_c1.json`
(written by `06c_tuned_models.py`), which is the same for all four algorithms (logistic
regression, random forest, XGBoost, MLP). Readable labels are those of the figures
(`config/feature_labels.csv`); the definitions were checked against the feature code
(`05_features.py`, `05b_features_nlp.py`, `05c_features_sna.py`,
`05d_features_thread_context.py`, `trajectories.py`).

**Reading the table.**
- Feature window: the 5 full calendar months before the cut-off (c1: 1 Feb to 1 Jul 2015;
  c2: 1 Aug 2015 to 1 Jan 2016). Month 1 is the earliest, month 5 the last before the cut-off.
- Tenure start = min(joined, first post on or after the forum start). Months that ended
  before the tenure start are masked (missing, not zero); an observed month without
  activity counts as 0. Weekly features use the user's own clock: complete weeks from the
  tenure start to the cut-off.
- Counts are stored as log(1 + count) per period before the summary is taken, so the
  mean, change and slope are in log units. Shares are smoothed, (n + 1) / (N + 2).
- Summary: mean = average over the observed periods; change = mean of months 4-5 minus
  mean of months 1-2; slope = OLS slope on the period number over the observed periods
  (with 5 observed months: sum_t (t - 3)(m_t - mean) / 10); single = one value per user.
- Thread tiers (benign / grey / crime / unknown) are the LLM labels of the initial posts;
  replies inherit the label of their thread. Tier unknown = LLM label "unclear".
- **M** = missing values are handled in the model pipeline: logistic regression, random
  forest and MLP replace a missing value by the median of the training data of that fit
  and add a 0/1 "value missing" indicator column for every feature that has missing
  values in the training data (for c2: the imputer is fitted on all of c1); logistic
  regression and MLP then standardise. XGBoost receives the missing values as they are
  and learns a default branch for them in every split. Features that are never missing
  get no indicator column.

## Feature list

| variable name | group | readable label | definition (unit) | source | granularity | summary | missing values |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `beh_mo_posts_mean` | B | Posts per month (mean) | Posts written per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_posts_change` | B | Posts per month (change) | Posts written per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_posts_slope` | B | Posts per month (slope) | Posts written per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_posts_recent` | B | Posts per month (last two months) | Posts written per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 (month 5 only if month 4 is before the tenure start). | posts | monthly | mean (months 4-5) | never missing (month 5 is always observed) |
| `beh_mo_posts_benign_mean` | B | Posts in benign threads per month (mean) | Posts in benign-tier threads per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_posts_benign_change` | B | Posts in benign threads per month (change) | Posts in benign-tier threads per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_posts_benign_slope` | B | Posts in benign threads per month (slope) | Posts in benign-tier threads per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_posts_grey_mean` | B | Posts in grey threads per month (mean) | Posts in grey-tier threads per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_posts_grey_change` | B | Posts in grey threads per month (change) | Posts in grey-tier threads per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_posts_grey_slope` | B | Posts in grey threads per month (slope) | Posts in grey-tier threads per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_posts_unknown_mean` | B | Posts in unlabelled threads per month (mean) | Posts in threads with tier unknown (LLM label unclear) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_posts_unknown_change` | B | Posts in unlabelled threads per month (change) | Posts in threads with tier unknown (LLM label unclear) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_posts_unknown_slope` | B | Posts in unlabelled threads per month (slope) | Posts in threads with tier unknown (LLM label unclear) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_grey_share_mean` | B | Grey share of posts per month (mean) | Smoothed grey share (grey-thread posts + 1) / (posts + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without posts); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_grey_share_change` | B | Grey share of posts per month (change) | Smoothed grey share (grey-thread posts + 1) / (posts + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without posts); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_grey_share_slope` | B | Grey share of posts per month (slope) | Smoothed grey share (grey-thread posts + 1) / (posts + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without posts); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_threads_mean` | B | Threads started per month (mean) | Threads started (initial posts, any tier) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_threads_change` | B | Threads started per month (change) | Threads started (initial posts, any tier) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_threads_slope` | B | Threads started per month (slope) | Threads started (initial posts, any tier) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_replies_received_mean` | B | Replies received per month (mean) | Replies by other users (id 0 included) in threads the user started per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_replies_received_change` | B | Replies received per month (change) | Replies by other users (id 0 included) in threads the user started per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_replies_received_slope` | B | Replies received per month (slope) | Replies by other users (id 0 included) in threads the user started per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_subforums_mean` | B | Subforums posted in per month (mean) | Distinct subforums posted in (Archive not counted) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_subforums_change` | B | Subforums posted in per month (change) | Distinct subforums posted in (Archive not counted) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_subforums_slope` | B | Subforums posted in per month (slope) | Distinct subforums posted in (Archive not counted) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_short_reply_share_mean` | B | Share of short "thanks" replies per month (mean) | Smoothed share of short replies (at most 10 characters after cleaning), (short replies + 1) / (replies written + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without replies); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_short_reply_share_change` | B | Share of short "thanks" replies per month (change) | Smoothed share of short replies (at most 10 characters after cleaning), (short replies + 1) / (replies written + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without replies); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_short_reply_share_slope` | B | Share of short "thanks" replies per month (slope) | Smoothed share of short replies (at most 10 characters after cleaning), (short replies + 1) / (replies written + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without replies); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_crime_replies_mean` | B | Posts in crime threads per month (mean) | Posts in crime-tier threads (all replies in this cohort) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_crime_replies_change` | B | Posts in crime threads per month (change) | Posts in crime-tier threads (all replies in this cohort) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_crime_replies_slope` | B | Posts in crime threads per month (slope) | Posts in crime-tier threads (all replies in this cohort) per calendar month of the 5-month feature window (months before the tenure start are masked), as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_mo_crime_share_mean` | B | Crime share of posts per month (mean) | Smoothed crime share (crime-thread posts + 1) / (posts + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without posts); mean over the observed periods. | posts | monthly | mean | never missing (month 5 is always observed) |
| `beh_mo_crime_share_change` | B | Crime share of posts per month (change) | Smoothed crime share (crime-thread posts + 1) / (posts + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without posts); mean of months 4-5 minus mean of months 1-2. | posts | monthly | change | missing if months 1 and 2 are both before the tenure start; M |
| `beh_mo_crime_share_slope` | B | Crime share of posts per month (slope) | Smoothed crime share (crime-thread posts + 1) / (posts + 2) per calendar month of the 5-month feature window (months before the tenure start are masked), as a share 0-1 (0.5 in a period without posts); OLS slope on the period number over the observed periods (unit: change per period). | posts | monthly | slope | missing if fewer than 2 observed months (tenure start in month 5); M |
| `beh_wk_posts_mean` | B | Posts per week since joining (mean) | Posts written per complete week since the user's tenure start, up to the cut-off, as log(1 + count); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_posts_slope` | B | Posts per week since joining (slope) | Posts written per complete week since the user's tenure start, up to the cut-off, as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_wk_posts_benign_mean` | B | Posts in benign threads per week (mean) | Posts in benign-tier threads per complete week since the user's tenure start, up to the cut-off, as log(1 + count); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_posts_benign_slope` | B | Posts in benign threads per week (slope) | Posts in benign-tier threads per complete week since the user's tenure start, up to the cut-off, as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_wk_posts_grey_mean` | B | Posts in grey threads per week (mean) | Posts in grey-tier threads per complete week since the user's tenure start, up to the cut-off, as log(1 + count); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_posts_grey_slope` | B | Posts in grey threads per week (slope) | Posts in grey-tier threads per complete week since the user's tenure start, up to the cut-off, as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_wk_posts_unknown_mean` | B | Posts in unlabelled threads per week (mean) | Posts in threads with tier unknown (LLM label unclear) per complete week since the user's tenure start, up to the cut-off, as log(1 + count); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_posts_unknown_slope` | B | Posts in unlabelled threads per week (slope) | Posts in threads with tier unknown (LLM label unclear) per complete week since the user's tenure start, up to the cut-off, as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_wk_grey_share_mean` | B | Grey share of posts per week (mean) | Smoothed grey share (grey-thread posts + 1) / (posts + 2) per complete week since the user's tenure start, up to the cut-off, as a share 0-1 (0.5 in a period without posts); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_grey_share_slope` | B | Grey share of posts per week (slope) | Smoothed grey share (grey-thread posts + 1) / (posts + 2) per complete week since the user's tenure start, up to the cut-off, as a share 0-1 (0.5 in a period without posts); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_wk_threads_mean` | B | Threads started per week (mean) | Threads started (initial posts, any tier) per complete week since the user's tenure start, up to the cut-off, as log(1 + count); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_threads_slope` | B | Threads started per week (slope) | Threads started (initial posts, any tier) per complete week since the user's tenure start, up to the cut-off, as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_wk_replies_received_mean` | B | Replies received per week (mean) | Replies by other users (id 0 included) in threads the user started per complete week since the user's tenure start, up to the cut-off, as log(1 + count); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_replies_received_slope` | B | Replies received per week (slope) | Replies by other users (id 0 included) in threads the user started per complete week since the user's tenure start, up to the cut-off, as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_wk_subforums_mean` | B | Subforums posted in per week (mean) | Distinct subforums posted in (Archive not counted) per complete week since the user's tenure start, up to the cut-off, as log(1 + count); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_subforums_slope` | B | Subforums posted in per week (slope) | Distinct subforums posted in (Archive not counted) per complete week since the user's tenure start, up to the cut-off, as log(1 + count); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_wk_short_reply_share_mean` | B | Share of short "thanks" replies per week (mean) | Smoothed share of short replies (at most 10 characters after cleaning), (short replies + 1) / (replies written + 2) per complete week since the user's tenure start, up to the cut-off, as a share 0-1 (0.5 in a period without replies); mean over the observed periods. | posts | weekly | mean | missing if no complete week before the cut-off; M |
| `beh_wk_short_reply_share_slope` | B | Share of short "thanks" replies per week (slope) | Smoothed share of short replies (at most 10 characters after cleaning), (short replies + 1) / (replies written + 2) per complete week since the user's tenure start, up to the cut-off, as a share 0-1 (0.5 in a period without replies); OLS slope on the period number over the observed periods (unit: change per period). | posts | weekly | slope | missing if fewer than 3 complete weeks; M |
| `beh_tt_days_to_first_grey` | B | Days from joining to first grey post | Days from the tenure start to the user's first post in a grey-tier thread at any time before the cut-off (unit: days, fractional). | posts | none | single | missing if no grey-thread post before the cut-off; M |
| `beh_tt_days_to_first_thread` | B | Days from joining to first thread started | Days from the tenure start to the first thread the user started (any tier) before the cut-off (unit: days, fractional). | posts | none | single | missing if no thread started before the cut-off; M |
| `beh_tt_posts_first_14d` | B | Posts in the first 14 days | Posts written in the first 14 days after the tenure start, as log(1 + count). | posts | none | single | missing if the tenure start is less than 14 days before the cut-off; M |
| `beh_tenure_days` | B | Tenure (days since joining) | Days from the tenure start, min(joined, first post on or after the forum start), to the cut-off (unit: days). | posts | none | single | never missing |
| `beh_recency_months` | B | Months since last post | Number of feature months after the month of the user's last post (unit: months, 0-4; 0 = posted in month 5). | posts | none | single | never missing (every cohort user posts in the feature window) |
| `nlp_crime_sim_mean` | N | Own text: similarity to crime posts (mean) | Per feature month, the cosine similarity to the crime centroid (0-1) of the user's own posts of that month, joined into one text; mean over the observed periods (TF-IDF and centroids fitted on the posts of the c1 feature window, then frozen). | posts (own text) | monthly | mean | a month without usable own text is missing (not 0); missing if there is no such month; M |
| `nlp_crime_sim_change` | N | Own text: similarity to crime posts (change) | Per feature month, the cosine similarity to the crime centroid (0-1) of the user's own posts of that month, joined into one text; mean of months 4-5 minus mean of months 1-2 (TF-IDF and centroids fitted on the posts of the c1 feature window, then frozen). | posts (own text) | monthly | change | missing if no month with usable own text among months 1-2 or among months 4-5; M |
| `nlp_crime_sim_slope` | N | Own text: similarity to crime posts (slope) | Per feature month, the cosine similarity to the crime centroid (0-1) of the user's own posts of that month, joined into one text; OLS slope on the period number over the observed periods (TF-IDF and centroids fitted on the posts of the c1 feature window, then frozen). | posts (own text) | monthly | slope | missing if fewer than 2 months with usable own text; M |
| `nlp_crime_contrast_mean` | N | Own text: crime minus non-crime similarity (mean) | Per feature month, the cosine similarity to the crime centroid minus that to the benign-and-grey centroid (-1 to 1) of the user's own posts of that month, joined into one text; mean over the observed periods (TF-IDF and centroids fitted on the posts of the c1 feature window, then frozen). | posts (own text) | monthly | mean | a month without usable own text is missing (not 0); missing if there is no such month; M |
| `nlp_crime_contrast_change` | N | Own text: crime minus non-crime similarity (change) | Per feature month, the cosine similarity to the crime centroid minus that to the benign-and-grey centroid (-1 to 1) of the user's own posts of that month, joined into one text; mean of months 4-5 minus mean of months 1-2 (TF-IDF and centroids fitted on the posts of the c1 feature window, then frozen). | posts (own text) | monthly | change | missing if no month with usable own text among months 1-2 or among months 4-5; M |
| `nlp_crime_contrast_slope` | N | Own text: crime minus non-crime similarity (slope) | Per feature month, the cosine similarity to the crime centroid minus that to the benign-and-grey centroid (-1 to 1) of the user's own posts of that month, joined into one text; OLS slope on the period number over the observed periods (TF-IDF and centroids fitted on the posts of the c1 feature window, then frozen). | posts (own text) | monthly | slope | missing if fewer than 2 months with usable own text; M |
| `nlp_ctx_crime_sim_mean` | N | Threads replied in: similarity to crime opening posts (mean) | Per feature month, the cosine similarity to the crime centroid (0-1) of the opening posts (title + text) of the distinct threads the user replied in that month (TF-IDF vectors averaged and scaled to length 1); mean over the observed periods (TF-IDF and centroids fitted on the opening posts of threads started in the c1 feature window, then frozen). | posts (opening posts of the threads replied in) | monthly | mean | a month without replies is missing (not 0); missing if there is no such month; M |
| `nlp_ctx_crime_sim_change` | N | Threads replied in: similarity to crime opening posts (change) | Per feature month, the cosine similarity to the crime centroid (0-1) of the opening posts (title + text) of the distinct threads the user replied in that month (TF-IDF vectors averaged and scaled to length 1); mean of months 4-5 minus mean of months 1-2 (TF-IDF and centroids fitted on the opening posts of threads started in the c1 feature window, then frozen). | posts (opening posts of the threads replied in) | monthly | change | missing if no month with replies among months 1-2 or among months 4-5; M |
| `nlp_ctx_crime_sim_slope` | N | Threads replied in: similarity to crime opening posts (slope) | Per feature month, the cosine similarity to the crime centroid (0-1) of the opening posts (title + text) of the distinct threads the user replied in that month (TF-IDF vectors averaged and scaled to length 1); OLS slope on the period number over the observed periods (TF-IDF and centroids fitted on the opening posts of threads started in the c1 feature window, then frozen). | posts (opening posts of the threads replied in) | monthly | slope | missing if fewer than 2 months with replies; M |
| `nlp_ctx_crime_contrast_mean` | N | Threads replied in: crime minus non-crime similarity (mean) | Per feature month, the cosine similarity to the crime centroid minus that to the benign-and-grey centroid (-1 to 1) of the opening posts (title + text) of the distinct threads the user replied in that month (TF-IDF vectors averaged and scaled to length 1); mean over the observed periods (TF-IDF and centroids fitted on the opening posts of threads started in the c1 feature window, then frozen). | posts (opening posts of the threads replied in) | monthly | mean | a month without replies is missing (not 0); missing if there is no such month; M |
| `nlp_ctx_crime_contrast_change` | N | Threads replied in: crime minus non-crime similarity (change) | Per feature month, the cosine similarity to the crime centroid minus that to the benign-and-grey centroid (-1 to 1) of the opening posts (title + text) of the distinct threads the user replied in that month (TF-IDF vectors averaged and scaled to length 1); mean of months 4-5 minus mean of months 1-2 (TF-IDF and centroids fitted on the opening posts of threads started in the c1 feature window, then frozen). | posts (opening posts of the threads replied in) | monthly | change | missing if no month with replies among months 1-2 or among months 4-5; M |
| `nlp_ctx_crime_contrast_slope` | N | Threads replied in: crime minus non-crime similarity (slope) | Per feature month, the cosine similarity to the crime centroid minus that to the benign-and-grey centroid (-1 to 1) of the opening posts (title + text) of the distinct threads the user replied in that month (TF-IDF vectors averaged and scaled to length 1); OLS slope on the period number over the observed periods (TF-IDF and centroids fitted on the opening posts of threads started in the c1 feature window, then frozen). | posts (opening posts of the threads replied in) | monthly | slope | missing if fewer than 2 months with replies; M |
| `sna_reply_in_degree` | S | Distinct users replying to own threads (reply network) | Number of distinct users with an edge to the user, as log(1 + count). | reply network (edge replier -> thread starter, weight = replies; id 0 left out) | none (whole feature window) | single | never missing; 0 = not in the network |
| `sna_reply_out_degree` | S | Distinct thread starters replied to (reply network) | Number of distinct users the user has an edge to, as log(1 + count). | reply network (edge replier -> thread starter, weight = replies; id 0 left out) | none (whole feature window) | single | never missing; 0 = not in the network |
| `sna_reply_pagerank` | S | PageRank (reply network) | Weighted PageRank as a percentile rank (0-1) among the users of the network. | reply network (edge replier -> thread starter, weight = replies; id 0 left out) | none (whole feature window) | single | never missing; 0 = not in the network |
| `sna_reply_betweenness` | S | Betweenness (reply network) | Betweenness centrality, approximated from 300 random source users (fixed seed), as a percentile rank (0-1) among the users with a value above 0. | reply network (edge replier -> thread starter, weight = replies; id 0 left out) | none (whole feature window) | single | never missing; 0 = not in the network or betweenness 0 |
| `sna_reply_crime_neighbours` | S | Crime-active neighbours (reply network) | Number of distinct users linked to the user in either direction who posted in a crime-tier thread in the feature window, as log(1 + count). | reply network (edge replier -> thread starter, weight = replies; id 0 left out) | none (whole feature window) | single | never missing; 0 = not in the network |
| `sna_pm_in_degree` | S | Distinct PM senders (PM network) | Number of distinct users with an edge to the user, as log(1 + count). | PM network (edge sender -> recipient, weight = messages; cleaned PMs) | none (whole feature window) | single | never missing; 0 = not in the network |
| `sna_pm_out_degree` | S | Distinct PM recipients (PM network) | Number of distinct users the user has an edge to, as log(1 + count). | PM network (edge sender -> recipient, weight = messages; cleaned PMs) | none (whole feature window) | single | never missing; 0 = not in the network |
| `sna_pm_pagerank` | S | PageRank (PM network) | Weighted PageRank as a percentile rank (0-1) among the users of the network. | PM network (edge sender -> recipient, weight = messages; cleaned PMs) | none (whole feature window) | single | never missing; 0 = not in the network |
| `sna_pm_betweenness` | S | Betweenness (PM network) | Betweenness centrality, approximated from 300 random source users (fixed seed), as a percentile rank (0-1) among the users with a value above 0. | PM network (edge sender -> recipient, weight = messages; cleaned PMs) | none (whole feature window) | single | never missing; 0 = not in the network or betweenness 0 |
| `sna_pm_crime_neighbours` | S | Crime-active neighbours (PM network) | Number of distinct users linked to the user in either direction who posted in a crime-tier thread in the feature window, as log(1 + count). | PM network (edge sender -> recipient, weight = messages; cleaned PMs) | none (whole feature window) | single | never missing; 0 = not in the network |

## Count per group

| group | features |
| --- | --- |
| B, behavioural (prefix `beh_`) | 57 |
| N, NLP (prefix `nlp_`) | 12 |
| S, network (prefix `sna_`) | 10 |
| **total** | **79** |

Behavioural: 34 monthly trajectory features (11 base measures; the 9 measures shared with
the entry design have mean, change and slope, plus the recent-volume variant of posts; the
2 crime-consumption measures exist only in the supply design), 18 weekly features (9 base
measures x mean and slope), 3 time-to features, tenure and recency.

## Base measures and their variants

| group | base measure | variants | which |
| --- | --- | --- | --- |
| B | posts | 6 | monthly mean, monthly change, monthly slope, monthly recent (months 4-5), weekly mean, weekly slope |
| B | posts in benign threads | 5 | monthly mean, monthly change, monthly slope, weekly mean, weekly slope |
| B | posts in grey threads | 5 | monthly mean, monthly change, monthly slope, weekly mean, weekly slope |
| B | posts in unknown-tier threads | 5 | monthly mean, monthly change, monthly slope, weekly mean, weekly slope |
| B | grey share | 5 | monthly mean, monthly change, monthly slope, weekly mean, weekly slope |
| B | threads started | 5 | monthly mean, monthly change, monthly slope, weekly mean, weekly slope |
| B | replies received | 5 | monthly mean, monthly change, monthly slope, weekly mean, weekly slope |
| B | subforums | 5 | monthly mean, monthly change, monthly slope, weekly mean, weekly slope |
| B | short-reply share | 5 | monthly mean, monthly change, monthly slope, weekly mean, weekly slope |
| B | posts in crime threads | 3 | monthly mean, monthly change, monthly slope |
| B | crime share | 3 | monthly mean, monthly change, monthly slope |
| B | days to first grey-thread post | 1 | single |
| B | days to first thread started | 1 | single |
| B | posts in the first 14 days | 1 | single |
| B | tenure | 1 | single |
| B | recency | 1 | single |
| N | own text: similarity to crime centroid | 3 | monthly mean, monthly change, monthly slope |
| N | own text: crime minus non-crime similarity | 3 | monthly mean, monthly change, monthly slope |
| N | threads replied in: similarity to crime centroid | 3 | monthly mean, monthly change, monthly slope |
| N | threads replied in: crime minus non-crime similarity | 3 | monthly mean, monthly change, monthly slope |
| S | in-degree | 2 | reply network, PM network |
| S | out-degree | 2 | reply network, PM network |
| S | PageRank | 2 | reply network, PM network |
| S | betweenness | 2 | reply network, PM network |
| S | crime-active neighbours | 2 | reply network, PM network |

## Check against the code, and discrepancies

**Feature columns vs code: no discrepancy.** The 79 columns of `feature_labels.csv` are
exactly the 79 model columns of the primary model, in the same order, and the B + N + S
configuration of each algorithm uses the same set. The groups follow the column prefixes
(`06c_tuned_models.py` selects `beh_`, `nlp_`, `sna_`); no `y_`, `snap_` or `crime_` label
column is among them (asserted in 06c). The counts are 57 / 12 / 10 = 79.

**Differences between the original plan and the implementation** (no code was changed).
Status 25 Nov 2026: items 1-5 are documented as implemented, item 8 is fixed in `config/data_dictionary.md`; items 6
and 7 are left as they are (this appendix has the exact definitions):

1. *SNA:* eigenvector centrality is listed but not computed. The
   reason is documented in `05c_features_sna.py`: on these directed, sparse networks it
   does not converge reliably, and PageRank is its damped variant. To be stated in Methods.
2. *NLP:* the "optional SVD components" are not used.
3. *Monthly timelines:* PM in-degree and out-degree are listed as monthly metrics. They are
   in the monthly timelines, but there are no monthly PM trajectory features; the PM
   network enters only as the five window-level `sna_pm_` features.
4. *NLP:* "TF-IDF fitted ONLY on text before c1; centroid = crime posts
   before c1". In the code both are fitted on the c1 FEATURE WINDOW [1 Feb, 1 Jul 2015),
   which leaves out the partial January. The thread-context variant (`nlp_ctx_`, step 5d)
   is fitted on the opening posts of threads started in that window.
5. *Trajectories:* "for each monthly metric: mean, change, slope". The
   weekly features have mean and slope only (as decided for the weekly clock), and
   `beh_mo_posts_recent` (mean of months 4-5) is a fourth monthly variant of posts, kept
   because the pre-declared recent-volume heuristic uses it.
6. *config/feature_labels.csv, definition column:* a few definitions are shorter than the
   code: `beh_mo_posts_recent` (month 5 only when month 4 is masked),
   `beh_recency_months` (feature months after the month of the last post, 0-4, not a
   time difference to the cut-off), `beh_tt_days_*` (fractional days; events at any time
   before the cut-off), `nlp_*` ("fitted on c1" = on the c1 feature window). This appendix
   uses the exact wording.
7. *config/feature_labels.csv, labels:* "Posts in unlabelled threads" (`beh_*_posts_unknown_*`)
   means threads the LLM labelled "unclear" (tier unknown); they are labelled, so
   "unclear-label threads" would be more exact. Changing it would change figure labels,
   so it is left as it is.
8. *config/data_dictionary.md:* (a) it has no entries for the NLP and network feature
   definitions (only the underlying reply network 1.16, replies received 1.15 and PM
   edges 1.13) and none for the short-reply threshold (10 characters,
   `config.SHORT_REPLY_MAX_CHARS`); (b) section 2 still says "not yet computable" for
   thread tier and crime-thread post; (c) "crime-active peer" there means a crime-thread
   post in the LABEL window (entry-design robustness label), while the
   `sna_*_crime_neighbours` features count users with a crime-thread post in the FEATURE
   window. Same words, different window: use different names in the thesis.
