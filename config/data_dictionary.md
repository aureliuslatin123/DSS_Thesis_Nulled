# Data dictionary

Status: **fixed on 2026-11-13**, with the changes of that date included.
Updated 2026-11-25: section 2 statuses brought up to date; feature
definitions added (short reply, NLP centroids, network measures, crime-active neighbour);
"crime-active peer" and "crime-active neighbour" separated. Documentation only: no rule
used by the code changed. The full feature list is Appendix A, `results/feature_list.md`.
Written on 2026-11-11 from the full-data run of `src/01_audit.py` (see `results/audit.md`).
To change a mapping: change this file first, then the code.

This file fixes what every concept of the study design means in terms of the data. All code
must use these mappings. Each entry gives the source, the rule, the assumptions and a
check with numbers from the data.

Status labels:

- **CONFIRMED**: the data supports the mapping (see the check).
- **DECISION**: a choice between reasonable options, decided by the author. Cite in Methods.
- **UNSURE**: an assumption the data cannot prove. Listed again in section 4.

File names used below:

| Short name | Raw file (`data/raw/`) | Cleaned file (`data/interim/`) |
| --- | --- | --- |
| users | `all_users_limited_meta.csv` | `users.parquet` |
| posts | `all_public_posts_limited_meta.csv` | `posts.parquet` |
| PMs | `all_private_messages_limited_meta.csv` | `pms.parquet` |

Later steps read only the cleaned files. Column names below are written as
`raw name` -> `cleaned name` when they differ.

---

## 1. Concepts

### 1.1 User — CONFIRMED

- **Source:** users, `member_id`. Linked to posts by `author_id` and to PMs by
  `msg_author_id` -> `author_id`, `mt_starter_id` -> `starter_id`, `mt_to_member_id` -> `to_member_id`.
- **Rule:** one user = one `member_id`. Id 0 is not a user (see 1.2).
- **User-level population (DECISION):** every user-level table (cohort, percentile
  population, feature matrix) holds users with `member_id <> 0` and `is_staff = false`.
  Posts and messages by id 0 and by staff still count for OTHER users (as replies
  received and as network edges).
- **Assumptions:** one account is one person. People with several accounts cannot be
  merged (the forum itself sent 2,026 "Duplicate accounts detected" notices).
- **Check:** 599,085 rows, 599,085 distinct `member_id`, range 1 to 599,199 (114 ids absent).
  299,700 users (50.0%) have at least one post in the file.

### 1.2 Unknown author (`author_id = 0`) — DECISION

- **Source:** posts, `author_id = 0`; PMs, id 0 as author, starter or recipient.
- **Rule:** id 0 is a guest or deleted account. It is never a user in any user-level
  table. Its posts stay in the posts file and **count as replies received** by the
  thread starter. In PMs, conversations with id 0 as starter or recipient and messages
  written by id 0 are removed in cleaning.
- **Check:** 1,298 posts by id 0 after cleaning (0.04%), 156 of them initial posts.
  No other `author_id` is missing from the users file.

### 1.3 Post — CONFIRMED

- **Source:** posts, one row per post, key `pid`. Text: `post` -> `text`.
- **Rule:** `text` is the raw HTML with tags removed, entities decoded, whitespace
  collapsed, and quoted text of other users (`<blockquote>`) removed.
- **Duplicates (DECISION):** a row is dropped when the same author wrote exactly the
  same raw text in the same thread at most 60 seconds earlier
  (`DUPLICATE_WINDOW_SECONDS`). The first copy is kept. Later repeats are kept as real
  behaviour.
- **Assumptions:** the file holds only posts that were public and still present on
  6 May 2016. 17.5% of all post ids are absent (see section 4).
- **Check:** 3,495,593 raw rows, `pid` unique; 7,281 duplicates removed; 3,488,312
  cleaned posts. 12,445 posts (0.36%) have empty `text` after cleaning and are kept as
  activity. Median `text` length is 6 characters; 62.4% of posts have 10 characters or fewer.

### 1.4 Thread — CONFIRMED

- **Source:** posts, `topic_id`. Thread title: `title`.
- **Rule:** one thread = one `topic_id`. A post belongs to exactly one thread.
- **Assumptions:** `title` is the title on the dump date; it may have been edited.
- **Check:** 121,486 threads. Every thread has exactly one `title` and one
  `subforum_name` across all its posts (0 exceptions). Raw columns `title_right`
  (identical to `title` in all rows) and `title_seo` (URL form) are dropped.

### 1.5 Initial post and thread starter — CONFIRMED, with one DECISION

- **Source:** posts, `new_topic` -> `is_first_post`.
- **Rule:** the initial post of a thread is the post with `is_first_post = true`.
  The thread starter is the `author_id` of that post.
- **DECISION:** 6 threads have no flagged first post. Their earliest post (lowest `pid`
  on a tie) is set as the initial post.
- **Check:** `new_topic = 1` for exactly one post in 121,480 of 121,486 threads
  (99.995%); never more than one. The flagged post has the lowest `pid` of its thread in
  all 121,480 cases and the earliest date in 121,474. In the other 6 the flag is kept.
  After cleaning every thread has exactly one initial post. 33,132 distinct starters.

### 1.6 Subforum — CONFIRMED mapping, UNSURE timing

- **Source:** posts, `subforum_name` (text). There is no forum id in the data, so the
  name is the identifier. HTML entities in names are decoded.
- **Rule:** the subforum of a post is the subforum of its thread.
- **Archive (DECISION):** `is_archive = true` when the subforum is "Archive" or
  "Archived" (`ARCHIVE_SUBFORUMS`). The original subforum of these threads is not in
  the data. In the pilot they count for volume but get tier "unknown".
- **UNSURE:** the subforum is the thread's location on 6 May 2016, not at posting time.
  Threads may have been moved after a cut-off. Phase 3 thread labels do not depend on it.
- **Check:** 125 subforums. 542,748 posts (15.6%) are archived: 30.2% of posts in the
  c1 feature window and 13.1% in the c2 feature window.

### 1.7 Post timestamp, month and forum start — CONFIRMED format, two DECISIONS

- **Source:** posts, `post_date`; PMs, `msg_date`.
- **Rule:** raw values are Unix seconds. Cleaned value = `epoch_ms(seconds * 1000)`
  in DuckDB, a timestamp without time zone. A post belongs to window `[start, end)`
  when `start <= post_date < end`. "Month" is the calendar month of this timestamp.
- **DECISION (time zone):** all timestamps are treated as UTC (the forum software
  default). The data cannot prove it. A different zone would shift a post by a few
  hours, which matters only at month and window borders. It is also assumed that
  `post_date` is the creation time, not the last edit.
- **DECISION (forum start):** the forum started on 2015-01-12 (`FORUM_START`). Posts
  dated before that day are excluded from all windows, from the "any time before the
  cut-off" history and from tenure. "Observed history before cut-off c" means
  `[2015-01-12, c)`. The rows stay in the posts file, because they are the initial
  posts of threads that received replies later.
- **Check:** all values fall between 2012-11-26 and 2016-05-06 00:13; no missing values.
  Posts per hour are lowest at 04-06 UTC (2.6% per hour) and highest at 15-17 UTC (5.6%),
  a normal day pattern for a mainly European audience. 234 posts are dated before
  2015-01-12 (1 in 2012, 39 in 2013, 187 in 2014, 7 in 2015): all by one account, all
  initial posts, all now in "Archive". 95 of these threads got 489 replies after the
  forum start. No PM is dated before 2015-01-12.

### 1.8 Join date and tenure start — CONFIRMED, with one DECISION

- **Source:** users, `joined` (Unix seconds, converted as in 1.7).
- **Rule:** join date = `joined`.
- **DECISION (tenure):** `tenure_start = min(joined, first post on or after the forum
  start)`. Tenure at cut-off c = days between `tenure_start` and c. Months before
  `tenure_start` are masked.
- **No left-censoring:** the forum started on 2015-01-12 and join dates confirm full
  coverage from the start. The column `fully_observed` (`joined >= 2015-01-14`) stays
  in the users file but is true for 599,084 of 599,085 users, so no subgroup analysis
  is done on it. Activity on other or earlier forums is not observed.
- **Check:** `joined` rises with `member_id` in 99.77% of consecutive pairs, as expected
  for a sign-up date. Earliest `joined` is 2015-01-12. 285 posts by 12 users are dated
  before `joined`; for these users `tenure_start` is earlier than `joined`.

### 1.9 Member group and staff — CONFIRMED mapping, UNSURE timing

- **Source:** users, `member_group_id` and `g_title` -> `snap_member_group_id`, `snap_g_title`.
- **Rule:** `is_staff = g_title in {Administrators, Moderators, Senior Moderator}`
  (`STAFF_GROUP_TITLES`). Used only to remove staff-started PM conversations.
- **Leakage:** the group is a May 2016 snapshot. It is never a feature. All snapshot
  fields carry the prefix `snap_` (`snap_leecher_value`, `snap_last_post`,
  `snap_last_visit`, `snap_last_activity`, `snap_ban_reason`, `snap_temp_ban`).
- **UNSURE:** people who were staff earlier but not on the dump date are not recognised.
- **DECISION (staff):** the 6 staff accounts are excluded from all user-level analysis
  (see 1.1). They wrote 5,868 posts.
- **DECISION (bans):** ban status (`snap_g_title = 'Banned'`, `snap_ban_reason`,
  `snap_temp_ban`) is never a feature. Step 9 repeats the main results without users
  who are banned on the dump date.
- **Check:** 16 group ids with 14 titles; 6 staff accounts. 111,967 users are "Banned"
  on the dump date, 47,989 of them have posts.

### 1.10 PM conversation — CONFIRMED

- **Source:** PMs, `msg_topic_id` -> `conv_id`; subject `mt_title` -> `title`.
- **Rule:** one conversation = one `conv_id`; a message (`msg_id`) belongs to one conversation.
- **Check:** 404,355 raw conversations, 800,593 messages, `msg_id` unique. Starter,
  recipient and title are constant inside every conversation. Every conversation has
  exactly one message with `msg_is_first_post = 1`, and in the cleaned file it is
  always written by the starter (122,379 of 122,379). Only 1.3% of message ids are
  absent, so the PM file is nearly complete.

### 1.11 System and staff PMs — DECISION

- **Source:** PMs joined to users.
- **Rule:** a conversation is removed when at least one holds:
  a) the starter is staff (1.9);
  b) the title matches `Welcome to Nulled%` or `Duplicate accounts detected`
     (`SYSTEM_PM_TITLE_PATTERNS`);
  c) the starter or the recipient is not a known user (id 0).
  After that, messages by id 0 and duplicate messages (rule of 1.3) are removed.
- **Assumptions:** all staff-started conversations are treated as notices, including
  the few hundred that are personal chats.
- **Check:** a) 280,320 conversations, b) 279,754, c) 1,662; together 281,976 (69.73%).
  Sun et al. (2019) report about 71%. Kept: 122,379 conversations, 505,192 messages.

### 1.12 PM sender — CONFIRMED

- **Source:** PMs, `msg_author_id` -> `author_id`.
- **Rule:** the sender of a message is its `author_id`.
- **Check:** 30,492 distinct senders in the cleaned file; no missing values.

### 1.13 PM recipient(s) — DECISION

- **Source:** PMs, `starter_id` and `to_member_id`. The data names one recipient per
  conversation; there is no recipient per message.
- **Rule:** the recipient of a message is the other party of the conversation:
  if `author_id = starter_id` the recipient is `to_member_id`;
  if `author_id = to_member_id` the recipient is `starter_id`.
- **DECISION:** extra participants are ignored. Messages written by someone who is
  neither starter nor recipient get no recipient and form no edge. Messages sent to
  extra participants are not visible in the data. This is a stated limitation.
- **Check:** of 505,192 cleaned messages, 302,011 are by the starter, 201,938 by the
  recipient and 1,243 (0.25%) by a third party, spread over 330 conversations (0.27%).
  No conversation has starter = recipient. Result: 162,225 distinct sender-recipient pairs.

### 1.14 PM in-degree and out-degree — DECISION

- **Source:** the directed edges of 1.13, using `msg_date`.
- **Rule:** for user i and a time window, in-degree = number of **distinct senders**
  with at least one message to i in that window; out-degree = number of distinct
  recipients of i's messages. The number of messages is kept as the edge weight.
- **For the label (key actor c):** "PM in-degree from crime-active peers" = distinct
  senders to i in the label window who also have at least one post in a crime thread
  in that label window.
- **Assumptions:** a message was delivered and read. 43.2% of kept conversations were
  never answered.
- **Check:** 46,400 user-months with at least one incoming message; median in-degree 1,
  P90 7, P99 42, maximum 578. Only 34,673 users appear in the cleaned PM network, and
  only 9.3% of users active in the c1 feature window (11.9% in c2) have any PM in it.

### 1.15 Replies received — DECISION

- **Source:** posts.
- **Rule:** replies received by user i in a window = number of posts with
  `is_first_post = false`, in threads started by i, written by anyone other than i
  (id 0 included), with `post_date` in the window. A reply is counted in the month it
  was written, not the month the thread started.
- **DECISION:** every such post counts as a reply to the starter. The data has no
  reply-to field, so replies aimed at another replier are counted too.
- **Check:** 3,374,113 raw replies; 104,041 (3.1%) are by the thread starter and are
  excluded; 1,144 are by id 0 and are included. 21,327 threads (17.6%) have no reply
  from others; median 4 replies per thread, P90 51. 45.6% of replies arrive in a later
  calendar month than the thread start.

### 1.16 Public reply network — DECISION

- **Source:** posts; the same replies as in 1.15.
- **Rule:** one directed edge **replier -> thread starter** for every reply of 1.15
  whose `post_date` lies in the window. Edge weight = number of such replies. Edges
  where the replier or the starter is id 0 are left out of the graph; self-replies are
  never edges. The graph is built once per feature window.
- **Use:** features with prefix `sna_reply_`. The PM graph of 1.13-1.14 gives the same
  measures with prefix `sna_pm_`. The key-actor label uses PM in-degree only.
- **Assumptions:** as in 1.15, a reply is taken as directed at the thread starter.
- **Why both graphs:** the PM graph covers about 10% of active posters (1.14); the
  reply graph covers every poster who replied or was replied to.

### 1.17 Missing content — DECISION (limitation)

- **Rule:** the analysis uses the posts that are in the file. Nothing is imputed.
  Every results table that compares the runs reports the missing-post rate of the
  run's windows next to the share of positives.
- **Assumptions:** absent posts are either removed content or sections outside the
  public export; the files cannot tell which. Removal is probably not random.
- **Check:** 17.5% of post ids are absent overall; 19.6% for February-June 2015,
  21.4% for July-December 2015, 4.8% for January-April 2016. Only 1.3% of PM ids are absent.

---

## 2. Concepts that wait for thread tiers

These could not be mapped before tiers existed (Phase 2: provisional subforum tiers;
Phase 3: thread labels). Since the full LLM run (Phase 3) all of them are computed with the
final tiers (`data/interim/final/thread_tiers.parquet`, written by `02g_final_tiers.py`).

| Concept | Planned rule | Status |
| --- | --- | --- |
| Thread tier | benign / grey / crime / unclear label of the initial post; every reply inherits it. A thread labelled `unclear` gets tier `unknown` (never crime); the number of such threads is reported | DECISION of 2026-11-16; computed (`02g_final_tiers.py`) |
| Crime-thread post | a post in a thread with tier crime | computed (thread tier joined to every post, `mappings.create_posts_table`) |
| Cohort (supply design, main) | at least 1 post in the feature window and in the label window; never started a crime thread (initial post of a crime-tier thread) in `[2015-01-12, cut-off)`; replies in crime threads allowed; id 0 and staff excluded | DECISION of 2026-11-17; c1 17,483, c2 21,207 users with the final LLM tiers |
| Supply (main target, `y_supply`) | starts at least 1 crime thread (initial post of a crime-tier thread) in the label window | DECISION of 2026-11-17; the only label a model is trained on |
| Supply with repliers (secondary target, `y_supply_r3`) | starts a crime thread in the label window that gets at least 3 distinct repliers in the label window (id 0 and the starter not counted) | DECISION of 2026-11-17; replaces provider; scored with the main model |
| Supply, 2 threads (sensitivity, `y_supply_2`) | starts at least 2 crime threads in the label window | DECISION of 2026-11-17; Step 9 |
| Crime consumption (feature) | posts in crime threads before the cut-off by a supply-cohort user (all replies, because the user started no crime thread) | `beh_mo_crime_replies_*`, `beh_mo_crime_share_*` |
| Cohort (entry design, appendix only) | at least 1 post in the feature window, zero crime-thread posts in the observed history `[2015-01-12, cut-off)`, at least 1 post in the label window; id 0 and staff excluded | previous design; design comparison only |
| Provisional tier (pilot only) | tier of the thread's subforum from `config/forum_tiers_provisional.csv`, matched on the subforum name after stripping leading and trailing spaces | DECISION; all 125 subforums match (45 benign, 51 grey, 23 crime, 6 unknown) |
| Crime-active peer (entry design, appendix only) | a user with at least 1 crime-thread post in the LABEL window; used only by the robustness label `y_provider_or_pm_hub` | DECISION; computed in `04_labels.py`. Not the same as a crime-active neighbour (below) |
| Crime-active neighbour (feature) | a user linked to the cohort user in either direction in the reply or PM network of the FEATURE window, with at least 1 crime-thread post in the FEATURE window | `sna_reply_crime_neighbours`, `sna_pm_crime_neighbours` = log(1 + number of such users); `05c_features_sna.py` |
| Short reply | a reply (not an initial post) of at most 10 characters after cleaning (`config.SHORT_REPLY_MAX_CHARS`); mostly "thanks"-type replies that unlock hidden content | `beh_*_short_reply_share_*` = (short replies + 1) / (replies written + 2) per period; `03_timelines.py` |
| NLP crime centroid, own text | TF-IDF fitted on the posts of the c1 FEATURE WINDOW [2015-02-01, 2015-07-01) and frozen for both runs; crime centroid = mean vector of the posts in crime-tier threads in that window, other centroid = the same for benign- and grey-tier threads; a user-month = the user's posts of that month joined into one text | `nlp_crime_sim_*` (cosine similarity to the crime centroid), `nlp_crime_contrast_*` (minus the similarity to the other centroid); a month without usable text is missing; `05b_features_nlp.py` |
| NLP crime centroid, thread context | TF-IDF fitted on the opening posts (title + text) of the threads started in the c1 feature window and frozen; centroids as above; a user-month = the mean of the opening-post vectors of the distinct threads the user replied in that month, scaled to length 1 | `nlp_ctx_crime_sim_*`, `nlp_ctx_crime_contrast_*`; a month without replies is missing; `05d_features_thread_context.py` |
| Network measures | on the reply network (1.16) and the PM network (1.13) of the feature window: in- and out-degree = log(1 + distinct partners); PageRank (weighted by replies / messages) and betweenness (approximated from 300 sources, fixed seed) as percentile ranks among the users of the network (betweenness: among users above 0); 0 = not in the network. Eigenvector centrality is not computed (does not converge reliably on these directed, sparse networks; PageRank is its damped variant) | `sna_reply_*`, `sna_pm_*`; `05c_features_sna.py` |
| Monthly PM degrees (timelines) | distinct PM senders / recipients per calendar month (`pm_in_degree`, `pm_out_degree` in `timelines.parquet`) | in the timelines only; not a feature. PMs enter the models only through the window-level `sna_pm_` features |
| Entry (target, `y_entry`; entry design, appendix only) | at least 3 posts in crime threads in the label window | DECISION of 2026-11-14; the only label a model is trained on |
| Provider (secondary outcome, `y_provider`; entry design, appendix only) | entry AND at least 1 crime thread started in the label window | DECISION of 2026-11-14; replaces the P90 key-actor rule, whose limit is 0 because about 95% of crime-active users never start a crime thread. DECISION of 2026-11-16: no separate model; the entry model's scores are evaluated on providers |
| Own clock (weekly features) | week w of a user = days 7(w-1) to 7w after `tenure_start`; a week counts for a run only when it ended at or before the cut-off | DECISION of 2026-11-16 |
| Time-to features | days from `tenure_start` to the first grey-tier post / first thread started, missing when not before the cut-off; posts in the first 14 days, missing when the user joined less than 14 days before the cut-off | DECISION of 2026-11-16 |
| Robustness labels (entry design, appendix only) | `y_provider_r3`, `y_provider_r5`: provider with at least 3 / 5 distinct repliers (id 0 not counted) on own crime threads; `y_provider_or_pm_hub`: provider OR (entry AND PM in-degree from crime-active peers at or above P90 among non-zero values) | DECISION; Step 9 only |

The choice of targets is rechecked after the Phase 3 thread labels.

---

## 3. Candidate features not in the study design

All use only data before the cut-off unless stated. None is implemented, and none is
used. (The thread-reply network from the first draft was adopted and is now entry 1.16.)

| Feature | Group | How it would be built | Why it may help | Note |
| --- | --- | --- | --- | --- |
| Hidden-content threads | beh_ | initial posts whose `text` contains `[hide]` | marks users who provide gated content; 36,853 initial posts (30.4% of threads) have it | available in cleaned text |
| Thread-starter ratio | beh_ | threads started / posts, per month | separates providers from consumers | scale-free |
| Active days | beh_ | distinct posting days per month | regular presence versus one burst; median 1 day, P90 5 | scale-free |
| Night share / hour spread | beh_ | share of posts in each part of the day | routine and commitment | depends on the UTC assumption (1.7) |
| Days from join to first post | beh_ | first post minus `tenure_start` | 87.6% of posters post within one day of joining | fixed per user |
| New subforums entered | beh_ | subforums in month t not visited before | widening interests before escalation | subforum is a snapshot (1.6) |
| Exposure to crime threads' starters | beh_ / sna_ | share of a user's replies that go to threads started by crime-active users | contact with offenders before own offending | needs tiers |
| Quote network | sna_ | edge from quoting user to quoted post; 156,769 raw posts carry the quoted post id | a true reply-to link | needs a new parse of the raw HTML |
| PM reciprocity and initiation | sna_ | share of answered conversations; conversations started versus received | trading relations are two-sided | PM coverage is low |
| New PM contacts per month | sna_ | distinct partners not seen before | growing network | PM coverage is low |
| Trade vocabulary | nlp_ | share of posts with selling or contact words (regular expression) | market behaviour without a full model | list must be fixed on c1 data only |
| Thread-title text | nlp_ | TF-IDF of titles of threads the user started | titles are longer and more informative than the 6-character median post | title is a snapshot (1.4) |
| Link / code share | beh_ | share of posts with a link or code block | sharing tools and resources | needs flags added in cleaning; hrefs are dropped now |

Not allowed as features (May 2016 snapshot, validation only): every `snap_` column,
including ban status and `snap_leecher_value`.

---

## 4. Uncertain points and limitations (for Methods / Limitations)

1. **Missing content (cause unknown; see 1.17).** 17.5% of post ids and many thread ids are absent,
   most for July-October 2015 (22-27% of post ids) and almost none for the last weeks.
   16,045 users have a `last_post` date but no post in the file, all inside the window.
   29,582 more have a `last_post` later than their last post in the file. The files do
   not say whether this is deleted content or sections left out of the public export.
   Removed content is probably not random (moderation, banned users).
2. **No left-censoring inside the forum.** The forum started on 2015-01-12
   (`member_id` 1 joined that day). Activity on other or earlier forums is not observed.
3. **Snapshots.** Subforum, thread title, member group and ban status describe 6 May
   2016, not the cut-off.
4. **Time zone.** UTC is used by decision (1.7); the data cannot prove it.
5. **PM recipients.** One recipient per conversation is known; 330 conversations had
   extra participants (1.13).
6. **Replies.** All posts by others in a user's thread count as replies to that user (1.15).
7. **Bans.** 47,989 posting users are banned on the dump date and the ban date is
   unknown. A banned user cannot escalate afterwards, so some "stays low" labels may be
   bans. Step 9 repeats the results without these users.
8. **PM coverage.** About 10% of active posters have any PM in a feature window, so
   `sna_pm_` features are zero for most users. The reply network (1.16) covers the rest.
9. **Provisional tiers.** Subforum tiers are a pilot device: 16.6% of posts fall in
   "unknown" subforums and 22.7% in subforums coded with low certainty.
