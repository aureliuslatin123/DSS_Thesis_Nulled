# Feature names and labels (appendix)

Written by `src/feature_labels.py` from `config/feature_labels.csv`. Figures use the label; code and tables use the column name. Group: B = behavioural, N = NLP, S = network. Change = mean of months 4-5 minus mean of months 1-2 of the feature window; slope = OLS slope over the periods. A missing-value flag of a feature is shown as "<label> (value missing)".

| column name | group | label | definition |
| --- | --- | --- | --- |
| beh_mo_posts_mean | B | Posts per month (mean) | log(1 + posts) per calendar month, mean over the feature window |
| beh_mo_posts_change | B | Posts per month (change) | log(1 + posts) per calendar month, mean of months 4-5 minus mean of months 1-2 |
| beh_mo_posts_slope | B | Posts per month (slope) | log(1 + posts) per calendar month, OLS slope over months 1-5 |
| beh_mo_posts_recent | B | Posts per month (last two months) | log(1 + posts) per calendar month, mean of months 4-5 |
| beh_mo_posts_benign_mean | B | Posts in benign threads per month (mean) | log(1 + posts in benign threads) per calendar month, mean |
| beh_mo_posts_benign_change | B | Posts in benign threads per month (change) | log(1 + posts in benign threads) per calendar month, change |
| beh_mo_posts_benign_slope | B | Posts in benign threads per month (slope) | log(1 + posts in benign threads) per calendar month, slope |
| beh_mo_posts_grey_mean | B | Posts in grey threads per month (mean) | log(1 + posts in grey threads) per calendar month, mean |
| beh_mo_posts_grey_change | B | Posts in grey threads per month (change) | log(1 + posts in grey threads) per calendar month, change |
| beh_mo_posts_grey_slope | B | Posts in grey threads per month (slope) | log(1 + posts in grey threads) per calendar month, slope |
| beh_mo_posts_unknown_mean | B | Posts in unlabelled threads per month (mean) | log(1 + posts in threads with tier unknown) per calendar month, mean |
| beh_mo_posts_unknown_change | B | Posts in unlabelled threads per month (change) | log(1 + posts in threads with tier unknown) per calendar month, change |
| beh_mo_posts_unknown_slope | B | Posts in unlabelled threads per month (slope) | log(1 + posts in threads with tier unknown) per calendar month, slope |
| beh_mo_grey_share_mean | B | Grey share of posts per month (mean) | (grey posts + 1) / (posts + 2) per calendar month, mean |
| beh_mo_grey_share_change | B | Grey share of posts per month (change) | (grey posts + 1) / (posts + 2) per calendar month, change |
| beh_mo_grey_share_slope | B | Grey share of posts per month (slope) | (grey posts + 1) / (posts + 2) per calendar month, slope |
| beh_mo_threads_mean | B | Threads started per month (mean) | log(1 + threads started) per calendar month, mean |
| beh_mo_threads_change | B | Threads started per month (change) | log(1 + threads started) per calendar month, change |
| beh_mo_threads_slope | B | Threads started per month (slope) | log(1 + threads started) per calendar month, slope |
| beh_mo_replies_received_mean | B | Replies received per month (mean) | log(1 + replies received on own threads) per calendar month, mean |
| beh_mo_replies_received_change | B | Replies received per month (change) | log(1 + replies received on own threads) per calendar month, change |
| beh_mo_replies_received_slope | B | Replies received per month (slope) | log(1 + replies received on own threads) per calendar month, slope |
| beh_mo_subforums_mean | B | Subforums posted in per month (mean) | log(1 + distinct subforums) per calendar month, mean |
| beh_mo_subforums_change | B | Subforums posted in per month (change) | log(1 + distinct subforums) per calendar month, change |
| beh_mo_subforums_slope | B | Subforums posted in per month (slope) | log(1 + distinct subforums) per calendar month, slope |
| beh_mo_short_reply_share_mean | B | Share of short "thanks" replies per month (mean) | (short replies + 1) / (replies written + 2) per calendar month, mean |
| beh_mo_short_reply_share_change | B | Share of short "thanks" replies per month (change) | (short replies + 1) / (replies written + 2) per calendar month, change |
| beh_mo_short_reply_share_slope | B | Share of short "thanks" replies per month (slope) | (short replies + 1) / (replies written + 2) per calendar month, slope |
| beh_mo_crime_replies_mean | B | Posts in crime threads per month (mean) | log(1 + posts in crime threads) per calendar month, mean (supply design only) |
| beh_mo_crime_replies_change | B | Posts in crime threads per month (change) | log(1 + posts in crime threads) per calendar month, change (supply design only) |
| beh_mo_crime_replies_slope | B | Posts in crime threads per month (slope) | log(1 + posts in crime threads) per calendar month, slope (supply design only) |
| beh_mo_crime_share_mean | B | Crime share of posts per month (mean) | (posts in crime threads + 1) / (posts + 2) per calendar month, mean (supply design only) |
| beh_mo_crime_share_change | B | Crime share of posts per month (change) | (posts in crime threads + 1) / (posts + 2) per calendar month, change (supply design only) |
| beh_mo_crime_share_slope | B | Crime share of posts per month (slope) | (posts in crime threads + 1) / (posts + 2) per calendar month, slope (supply design only) |
| beh_wk_posts_mean | B | Posts per week since joining (mean) | log(1 + posts) per complete week since the tenure start, mean |
| beh_wk_posts_slope | B | Posts per week since joining (slope) | log(1 + posts) per complete week since the tenure start, OLS slope (>= 3 weeks) |
| beh_wk_posts_benign_mean | B | Posts in benign threads per week (mean) | log(1 + posts in benign threads) per week since the tenure start, mean |
| beh_wk_posts_benign_slope | B | Posts in benign threads per week (slope) | log(1 + posts in benign threads) per week since the tenure start, slope |
| beh_wk_posts_grey_mean | B | Posts in grey threads per week (mean) | log(1 + posts in grey threads) per week since the tenure start, mean |
| beh_wk_posts_grey_slope | B | Posts in grey threads per week (slope) | log(1 + posts in grey threads) per week since the tenure start, slope |
| beh_wk_posts_unknown_mean | B | Posts in unlabelled threads per week (mean) | log(1 + posts in threads with tier unknown) per week since the tenure start, mean |
| beh_wk_posts_unknown_slope | B | Posts in unlabelled threads per week (slope) | log(1 + posts in threads with tier unknown) per week since the tenure start, slope |
| beh_wk_grey_share_mean | B | Grey share of posts per week (mean) | (grey posts + 1) / (posts + 2) per week since the tenure start, mean |
| beh_wk_grey_share_slope | B | Grey share of posts per week (slope) | (grey posts + 1) / (posts + 2) per week since the tenure start, slope |
| beh_wk_threads_mean | B | Threads started per week (mean) | log(1 + threads started) per week since the tenure start, mean |
| beh_wk_threads_slope | B | Threads started per week (slope) | log(1 + threads started) per week since the tenure start, slope |
| beh_wk_replies_received_mean | B | Replies received per week (mean) | log(1 + replies received) per week since the tenure start, mean |
| beh_wk_replies_received_slope | B | Replies received per week (slope) | log(1 + replies received) per week since the tenure start, slope |
| beh_wk_subforums_mean | B | Subforums posted in per week (mean) | log(1 + distinct subforums) per week since the tenure start, mean |
| beh_wk_subforums_slope | B | Subforums posted in per week (slope) | log(1 + distinct subforums) per week since the tenure start, slope |
| beh_wk_short_reply_share_mean | B | Share of short "thanks" replies per week (mean) | (short replies + 1) / (replies written + 2) per week since the tenure start, mean |
| beh_wk_short_reply_share_slope | B | Share of short "thanks" replies per week (slope) | (short replies + 1) / (replies written + 2) per week since the tenure start, slope |
| beh_tt_days_to_first_grey | B | Days from joining to first grey post | days from the tenure start to the first post in a grey thread (missing if none before the cut-off) |
| beh_tt_days_to_first_thread | B | Days from joining to first thread started | days from the tenure start to the first thread started (missing if none before the cut-off) |
| beh_tt_posts_first_14d | B | Posts in the first 14 days | log(1 + posts in the first 14 days after the tenure start) (missing if joined < 14 days before the cut-off) |
| beh_tenure_days | B | Tenure (days since joining) | days from the tenure start to the cut-off |
| beh_recency_months | B | Months since last post | months from the last post to the cut-off |
| nlp_crime_sim_mean | N | Own text: similarity to crime posts (mean) | cosine similarity of the user's monthly text to the crime centroid (TF-IDF fitted on c1), mean |
| nlp_crime_sim_change | N | Own text: similarity to crime posts (change) | cosine similarity of the user's monthly text to the crime centroid, change |
| nlp_crime_sim_slope | N | Own text: similarity to crime posts (slope) | cosine similarity of the user's monthly text to the crime centroid, slope |
| nlp_crime_contrast_mean | N | Own text: crime minus non-crime similarity (mean) | similarity to the crime centroid minus similarity to the non-crime (benign and grey) centroid, mean |
| nlp_crime_contrast_change | N | Own text: crime minus non-crime similarity (change) | similarity to the crime centroid minus similarity to the non-crime (benign and grey) centroid, change |
| nlp_crime_contrast_slope | N | Own text: crime minus non-crime similarity (slope) | similarity to the crime centroid minus similarity to the non-crime (benign and grey) centroid, slope |
| nlp_ctx_crime_sim_mean | N | Threads replied in: similarity to crime opening posts (mean) | cosine similarity of the opening posts of the threads the user replied in to the crime centroid, mean |
| nlp_ctx_crime_sim_change | N | Threads replied in: similarity to crime opening posts (change) | same, change |
| nlp_ctx_crime_sim_slope | N | Threads replied in: similarity to crime opening posts (slope) | same, slope |
| nlp_ctx_crime_contrast_mean | N | Threads replied in: crime minus non-crime similarity (mean) | similarity of the threads replied in to the crime centroid minus to the non-crime (benign and grey) centroid, mean |
| nlp_ctx_crime_contrast_change | N | Threads replied in: crime minus non-crime similarity (change) | same, change |
| nlp_ctx_crime_contrast_slope | N | Threads replied in: crime minus non-crime similarity (slope) | same, slope |
| sna_reply_in_degree | S | Distinct users replying to own threads (reply network) | log(1 + distinct users with a reply edge to the user) |
| sna_reply_out_degree | S | Distinct thread starters replied to (reply network) | log(1 + distinct thread starters the user replied to) |
| sna_reply_pagerank | S | PageRank (reply network) | weighted PageRank, percentile rank among the users of the network; 0 = not in the network |
| sna_reply_betweenness | S | Betweenness (reply network) | approximate betweenness, percentile rank among users with a value above 0; 0 stays 0 |
| sna_reply_crime_neighbours | S | Crime-active neighbours (reply network) | log(1 + distinct linked users who posted in a crime thread in the feature window) |
| sna_pm_in_degree | S | Distinct PM senders (PM network) | log(1 + distinct users who sent the user a private message) |
| sna_pm_out_degree | S | Distinct PM recipients (PM network) | log(1 + distinct users the user sent a private message to) |
| sna_pm_pagerank | S | PageRank (PM network) | weighted PageRank, percentile rank among the users of the network; 0 = not in the network |
| sna_pm_betweenness | S | Betweenness (PM network) | approximate betweenness, percentile rank among users with a value above 0; 0 stays 0 |
| sna_pm_crime_neighbours | S | Crime-active neighbours (PM network) | log(1 + distinct linked users who posted in a crime thread in the feature window) |
