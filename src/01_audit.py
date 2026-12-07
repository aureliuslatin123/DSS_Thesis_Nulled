"""Step 1 - Data audit and cleaning.

Reads the three raw CSV files, writes cleaned parquet files to data/interim and a
report to results/audit.md. No modelling happens here.

Usage (from the project folder):
    python src/01_audit.py                # full data: profile raw files + clean + report
    python src/01_audit.py --part clean   # only redo the cleaning and its report sections
    python src/01_audit.py --sample 0.05  # quick test on 5% of the users

A --sample run is only a fast test of this script. It writes to data/interim/sample/
and results/audit_sample.md, so it never overwrites the full output.

Privacy: the report contains only counts and column names, never user names or text.
"""

import argparse
import sys
from datetime import timedelta

import bs4
import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from config import (ARCHIVE_SUBFORUMS, AUDIT_MD, DATA_START, DUPLICATE_WINDOW_SECONDS,
                    FORUM_START, INTERIM_DIR, LAST_COMPLETE_DAY, PMS_CSV, PMS_PARQUET, POSTS_CSV,
                    POSTS_PARQUET, RESULTS_DIR, RUNS, SEED, STAFF_GROUP_TITLES,
                    SYSTEM_PM_TITLE_PATTERNS, USERS_CSV, USERS_PARQUET)
from raw_data import PMS_COLUMNS, POSTS_COLUMNS, USERS_COLUMNS, csv_source
from utils import (df_to_markdown, number, sample_user_ids, sql_list, strip_html, table,
                   unescape)

BATCH_ROWS = 100_000   # rows per chunk when stripping HTML, keeps memory use small

# Line in the report that separates the raw-file profile (above) from the cleaning
# sections (below). "--part clean" keeps everything above it and rewrites the rest.
CLEAN_MARKER = "<!-- cleaning part: everything below is rewritten by --part clean -->"


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def profile_columns(con, view):
    """One row per column: type, missing values and empty strings."""
    described = table(con, f"DESCRIBE {view}")
    parts = []
    for name, dtype in zip(described["column_name"], described["column_type"]):
        parts.append(f"count(*) - count({name}) AS missing_{name}")
        if dtype == "VARCHAR":
            parts.append(f"count(*) FILTER (WHERE trim({name}) = '') AS empty_{name}")
    counts = table(con, f"SELECT {', '.join(parts)} FROM {view}").iloc[0]
    rows = []
    for name, dtype in zip(described["column_name"], described["column_type"]):
        rows.append({"column": name, "type": dtype,
                     "missing": int(counts[f"missing_{name}"]),
                     "empty text": int(counts[f"empty_{name}"]) if dtype == "VARCHAR" else None})
    return pd.DataFrame(rows)


def find_duplicates(con, view, id_col, author_col, thread_col, text_col, date_col, out_table):
    """Store the ids of duplicate rows in a temporary table.

    A row is a duplicate when the same author already wrote exactly the same text in
    the same thread at most DUPLICATE_WINDOW_SECONDS earlier. The first copy is kept.
    """
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE {out_table} AS
        SELECT {id_col} AS id
        FROM (SELECT {id_col},
                     {date_col} - lag({date_col}) OVER (
                         PARTITION BY {author_col}, {thread_col}, {text_col}
                         ORDER BY {date_col}, {id_col}) AS gap_seconds
              FROM {view})
        WHERE gap_seconds <= {DUPLICATE_WINDOW_SECONDS}""")
    return number(con, f"SELECT count(*) FROM {out_table}")


def write_clean_parquet(con, sql, raw_text_col, unescape_cols, out_path):
    """Run the query in chunks, strip HTML from the text column and write parquet."""
    reader = con.execute(sql).fetch_record_batch(BATCH_ROWS)
    writer = None
    n_rows = 0
    for batch in reader:
        df = batch.to_pandas()
        df["text"] = df[raw_text_col].map(strip_html)
        df = df.drop(columns=[raw_text_col])
        for col in unescape_cols:
            df[col] = df[col].map(unescape)
        if writer is None:
            chunk = pa.Table.from_pandas(df, preserve_index=False)
            writer = pq.ParquetWriter(out_path, chunk.schema)
        else:   # reuse the schema of the first chunk so all chunks have identical types
            chunk = pa.Table.from_pandas(df, schema=writer.schema, preserve_index=False)
        writer.write_table(chunk)
        n_rows += len(df)
        print(f"    {out_path.name}: {n_rows:,} rows written", flush=True)
    if writer is None:
        sys.exit(f"No rows to write for {out_path.name}")
    writer.close()
    return n_rows


def missing_content_section(con, archive):
    """Report section 7: is older content missing (pruned) or was the forum just quiet?

    Always computed on ALL posts and users (tables post_meta and raw_users), because
    gaps in id numbers mean nothing inside a sample.
    """
    # Post ids are handed out in order. A jump from pid 10 to pid 14 means three posts
    # existed once and are not in the file. Each gap is booked on the month of the post
    # just before it.
    posts = table(con, f"""
        SELECT strftime(post_date, '%Y-%m') AS month, count(*) AS posts,
               count(DISTINCT author_id) AS authors,
               count(*) FILTER (WHERE subforum_name IN ({archive})) AS archive_posts,
               sum(gap) AS missing_post_ids
        FROM (SELECT *, lead(pid) OVER (ORDER BY pid) - pid - 1 AS gap FROM post_meta)
        WHERE post_date >= DATE '2015-01-01' GROUP BY 1""")
    threads = table(con, """
        SELECT strftime(started, '%Y-%m') AS month, count(*) AS threads, sum(gap) AS missing_thread_ids
        FROM (SELECT topic_id, started, lead(topic_id) OVER (ORDER BY topic_id) - topic_id - 1 AS gap
              FROM (SELECT topic_id, min(post_date) AS started FROM post_meta GROUP BY topic_id))
        WHERE started >= DATE '2015-01-01' GROUP BY 1""")
    new_users = table(con, "SELECT strftime(epoch_ms(joined * 1000), '%Y-%m') AS month, "
                           "count(*) AS new_users FROM raw_users GROUP BY 1")
    # Users whose profile says they posted (last_post is filled) but who have no post in the file.
    silent = table(con, """
        SELECT strftime(epoch_ms(last_post * 1000), '%Y-%m') AS month, count(*) AS users_without_posts
        FROM raw_users
        WHERE last_post IS NOT NULL AND member_id NOT IN (SELECT author_id FROM post_meta)
        GROUP BY 1""")
    m = (posts.merge(threads, on="month", how="left").merge(new_users, on="month", how="left")
         .merge(silent, on="month", how="left").fillna(0).sort_values("month"))

    def summarise(df):
        """The ratios of the check, for one month or for a group of months.

        Ratios are written as text with one decimal so the table prints them evenly.
        For a group of months, "active authors" are counted per month and added up.
        """
        one_decimal = "{:.1f}".format
        return {"posts": int(df["posts"].sum()),
                "new users": int(df["new_users"].sum()),
                "posts per new user": one_decimal(df["posts"].sum() / df["new_users"].sum()),
                "posts per active author": one_decimal(df["posts"].sum() / df["authors"].sum()),
                "Archive % of posts": one_decimal(100 * df["archive_posts"].sum() / df["posts"].sum()),
                "missing post ids %": one_decimal(100 * df["missing_post_ids"].sum()
                                                  / (df["posts"].sum() + df["missing_post_ids"].sum())),
                "missing thread ids %": one_decimal(100 * df["missing_thread_ids"].sum()
                                                    / (df["threads"].sum() + df["missing_thread_ids"].sum())),
                "users with last_post here but no posts in file": int(df["users_without_posts"].sum())}

    by_month = pd.DataFrame([{"month": month, **summarise(m[m["month"] == month])}
                             for month in m["month"]])
    periods = {"2015-02 to 2015-06 (c1 features)": ("2015-02", "2015-06"),
               "2015-07 to 2015-12": ("2015-07", "2015-12"),
               "2016-01 to 2016-04": ("2016-01", "2016-04")}
    by_period = pd.DataFrame([{"period": name, **summarise(m[(m["month"] >= first) & (m["month"] <= last)])}
                              for name, (first, last) in periods.items()])

    last_post = con.execute(f"""
        SELECT count(*) FILTER (WHERE last_post IS NOT NULL),
               count(*) FILTER (WHERE last_post IS NOT NULL AND a.author_id IS NULL),
               count(*) FILTER (WHERE last_post IS NOT NULL AND a.author_id IS NULL
                                AND epoch_ms(last_post * 1000) < DATE '{DATA_START}'),
               count(*) FILTER (WHERE last_post IS NOT NULL AND a.author_id IS NULL
                                AND epoch_ms(last_post * 1000) >= DATE '{DATA_START}'),
               count(*) FILTER (WHERE a.author_id IS NOT NULL AND epoch_ms(last_post * 1000) > a.last_in_file),
               count(*) FILTER (WHERE a.author_id IS NOT NULL)
        FROM raw_users u
        LEFT JOIN (SELECT author_id, max(post_date) AS last_in_file FROM post_meta GROUP BY author_id) a
               ON a.author_id = u.member_id""").fetchone()
    ids = con.execute("SELECT min(pid), max(pid), count(*) FROM post_meta").fetchone()
    first_users = con.execute(f"""
        SELECT min(epoch_ms(joined * 1000)), min(member_id),
               count(*) FILTER (WHERE epoch_ms(joined * 1000) < DATE '{DATA_START}')
        FROM raw_users""").fetchone()

    return ["## 7. Check for missing older content (pruned or quiet?)", "",
            "Computed on all posts and users, also in a sample run. Per month: posts and new "
            "registrations; the share of that month's posts that now sit in "
            f"{' / '.join(ARCHIVE_SUBFORUMS)}; and the share of post ids and thread ids handed out in that "
            "month that are not in the file (ids are numbered in order, so a gap is content that existed once).", "",
            df_to_markdown(by_month), "",
            df_to_markdown(by_period), "",
            "Facts:", "",
            f"- Post ids run from {ids[0]:,} to {ids[1]:,}, but the file has {ids[2]:,} posts: "
            f"{1 - ids[2] / (ids[1] - ids[0] + 1):.1%} of all post ids are missing.",
            f"- The forum itself is new: the lowest `member_id` is {first_users[1]}, the earliest `joined` is "
            f"{first_users[0]}, and only {first_users[2]} user(s) joined before {DATA_START}.",
            f"- {last_post[0]:,} users have a `last_post` date in their profile. {last_post[1]:,} of them have "
            f"no post in the file. `last_post` before {DATA_START} (explained by the collection window): "
            f"**{last_post[2]:,}**. `last_post` inside the window (content that is really missing): "
            f"**{last_post[3]:,}**.",
            f"- Of the {last_post[5]:,} users who do have posts in the file, {last_post[4]:,} have a `last_post` "
            f"date later than their last post in the file, so their most recent post(s) are missing.", "",
            "Reading of these numbers (fixed text, written after the full-data run; re-check it if the "
            "numbers above change):", "",
            "- Early 2015 looks QUIET, not pruned. Posts per new user and posts per active author in "
            "February-June 2015 are close to later months, and the share of missing ids is not higher "
            "than later. The forum was simply new and small.",
            "- Content is missing in EVERY period, most of all for July-October 2015, and almost none for "
            "the last weeks before the dump. That is the pattern of posts and threads being removed over "
            "time (moderation, banned users, hidden sections), not of an old-data cut-off.",
            "- The Archive share is high for posts from February-September 2015 and drops from October 2015. "
            "With subforum tiers (pilot) the train run therefore has more 'unknown' posts than the test run.", ""]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Step 1: data audit and cleaning")
    parser.add_argument("--sample", type=float, default=None, metavar="FRAC",
                        help="test run on this fraction of users (e.g. 0.05)")
    parser.add_argument("--part", choices=["all", "clean"], default="all",
                        help="'clean' skips the raw-file profile and keeps that report section")
    args = parser.parse_args()

    if args.sample is None:
        out_dir, report_path, mode = INTERIM_DIR, AUDIT_MD, "full data"
    else:
        out_dir = INTERIM_DIR / "sample"
        report_path = RESULTS_DIR / "audit_sample.md"
        mode = f"SAMPLE of {args.sample:.0%} of users (seed {SEED}) - test run, not for reporting"
    out_dir.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    users_out = out_dir / USERS_PARQUET.name
    posts_out = out_dir / POSTS_PARQUET.name
    pms_out = out_dir / PMS_PARQUET.name
    if args.part == "clean":   # fail now, not after ten minutes of cleaning
        if not report_path.exists() or CLEAN_MARKER not in report_path.read_text(encoding="utf-8"):
            sys.exit(f"{report_path} has no raw-file section yet: run once without --part clean")

    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")   # all dates in this project are UTC

    # ---- Raw views: nothing is loaded into memory until a query needs it --------
    con.execute(f"CREATE VIEW raw_users AS SELECT * FROM {csv_source(USERS_CSV, USERS_COLUMNS)}")
    con.execute(f"CREATE VIEW raw_posts AS SELECT * FROM {csv_source(POSTS_CSV, POSTS_COLUMNS)}")
    con.execute(f"CREATE VIEW raw_pms   AS SELECT * FROM {csv_source(PMS_CSV, PMS_COLUMNS)}")

    # ---- Optional sample: keep only rows that belong to the sampled users -------
    if args.sample is None:
        con.execute("CREATE VIEW users_in AS SELECT * FROM raw_users")
        con.execute("CREATE VIEW posts_in AS SELECT * FROM raw_posts")
        con.execute("CREATE VIEW pms_in   AS SELECT * FROM raw_pms")
    else:
        all_ids = table(con, "SELECT member_id FROM raw_users")["member_id"]
        sample_ids = pd.DataFrame({"member_id": sample_user_ids(all_ids, args.sample)})
        con.register("sample_ids", sample_ids)
        con.execute("CREATE TEMP TABLE sampled AS SELECT member_id FROM sample_ids")
        con.execute("CREATE VIEW users_in AS SELECT * FROM raw_users "
                    "WHERE member_id IN (SELECT member_id FROM sampled)")
        con.execute("CREATE VIEW posts_in AS SELECT * FROM raw_posts "
                    "WHERE author_id IN (SELECT member_id FROM sampled)")
        con.execute("CREATE VIEW pms_in AS SELECT * FROM raw_pms "
                    "WHERE mt_starter_id IN (SELECT member_id FROM sampled) "
                    "   OR mt_to_member_id IN (SELECT member_id FROM sampled)")

    # ---- Slim copy of ALL posts without the text (ids, dates, subforum) --------
    # Used for checks that need every post, also in a --sample run.
    con.execute("""
        CREATE TEMP TABLE post_meta AS
        SELECT pid, author_id, epoch_ms(post_date * 1000) AS post_date, topic_id,
               new_topic, subforum_name
        FROM raw_posts""")

    # The dump was taken shortly after midnight, so the last calendar day in the data
    # is incomplete and the last COMPLETE day is the day before it. config.py builds
    # the label windows on that date, so stop if the data says something else.
    last_day = con.execute("SELECT max(post_date)::DATE FROM post_meta").fetchone()[0]
    if last_day - timedelta(days=1) != LAST_COMPLETE_DAY:
        sys.exit(f"Last complete day in the data is {last_day - timedelta(days=1)}, "
                 f"but config.LAST_COMPLETE_DAY is {LAST_COMPLETE_DAY}")

    head = ["# Data audit (Step 1)", "",
            f"Generated by `src/01_audit.py`. Mode: **{mode}**.  ",
            f"Libraries: duckdb {duckdb.__version__}, beautifulsoup4 {bs4.__version__}, "
            f"pandas {pd.__version__}, pyarrow {pa.__version__}.  ",
            "All dates are UTC. The report shows counts only (no user names, no text).", ""]

    # =========================================================================
    # 1. Raw files: columns, types, rows, date range, missing values
    # =========================================================================
    if args.part == "all":
        print("1/5 Profiling raw files ...", flush=True)
        head += ["## 1. Raw files", ""]
        raw_files = [("users", "users_in", USERS_CSV, "joined"),
                     ("public posts", "posts_in", POSTS_CSV, "post_date"),
                     ("private messages", "pms_in", PMS_CSV, "msg_date")]
        for label, view, path, date_col in raw_files:
            info = con.execute(f"SELECT count(*), epoch_ms(min({date_col}) * 1000), "
                               f"epoch_ms(max({date_col}) * 1000) FROM {view}").fetchone()
            head += [f"### {label}: `{path.name}`", "",
                     f"- Rows: **{info[0]:,}** (file size {path.stat().st_size / 1e6:,.0f} MB)",
                     f"- Date range of `{date_col}`: {info[1]} to {info[2]}", "",
                     df_to_markdown(profile_columns(con, view)), ""]
    report = []   # the cleaning sections (2 and later)

    # =========================================================================
    # 2. Users
    # =========================================================================
    print("2/5 Cleaning users ...", flush=True)
    staff = sql_list(STAFF_GROUP_TITLES)
    # Fields that describe the user at the moment of the dump (May 2016) get the prefix
    # snap_ so they cannot be mistaken for features (leakage rule). The user name is
    # dropped: it is personal data and no later step needs it.
    # tenure_start = min(joined, first post): a few users have posts dated before their
    # join date, and tenure must not be negative for them. Posts dated before the forum
    # start are ignored here (data dictionary 1.7).
    # fully_observed = joined on or after the first day of regular data.
    con.execute(f"""
        COPY (SELECT member_id,
                     epoch_ms(joined * 1000)        AS joined,
                     CASE WHEN f.first_post < epoch_ms(joined * 1000)
                          THEN f.first_post ELSE epoch_ms(joined * 1000) END AS tenure_start,
                     epoch_ms(joined * 1000) >= DATE '{DATA_START}'          AS fully_observed,
                     g_title IN ({staff})           AS is_staff,
                     member_group_id                AS snap_member_group_id,
                     g_title                        AS snap_g_title,
                     leecherValue                   AS snap_leecher_value,
                     epoch_ms(last_post * 1000)     AS snap_last_post,
                     epoch_ms(last_visit * 1000)    AS snap_last_visit,
                     epoch_ms(last_activity * 1000) AS snap_last_activity,
                     ban_reason                     AS snap_ban_reason,
                     temp_ban                       AS snap_temp_ban
              FROM users_in
              LEFT JOIN (SELECT author_id, min(post_date) AS first_post
                         FROM post_meta WHERE post_date >= DATE '{FORUM_START}'
                         GROUP BY author_id) f ON f.author_id = member_id
              ORDER BY member_id)
        TO '{users_out.as_posix()}' (FORMAT parquet)""")

    n_users = number(con, "SELECT count(*) FROM users_in")
    users_file = f"read_parquet('{users_out.as_posix()}')"
    n_tenure_earlier = number(con, f"SELECT count(*) FROM {users_file} WHERE tenure_start < joined")
    n_fully_observed = number(con, f"SELECT count(*) FROM {users_file} WHERE fully_observed")
    first_joined = con.execute(f"SELECT min(joined) FROM {users_file}").fetchone()[0]
    groups = table(con, f"""
        SELECT g_title AS "member group (g_title)", member_group_id AS "group id",
               count(*) AS users, g_title IN ({staff}) AS "counted as staff"
        FROM users_in GROUP BY ALL ORDER BY users DESC""")
    report += ["## 2. Users", "",
               f"- {n_users:,} users, `member_id` unique: "
               f"{'yes' if number(con, 'SELECT count(DISTINCT member_id) FROM users_in') == n_users else 'NO'}.",
               f"- Users counted as staff: {number(con, f'SELECT count(*) FROM users_in WHERE g_title IN ({staff})'):,} "
               f"(groups: {', '.join(STAFF_GROUP_TITLES)}).",
               "- The member group is a May 2016 snapshot. It is used here only to recognise "
               "staff for PM cleaning, never as a feature.",
               "- Cleaned file: `member_id`, `joined`, `tenure_start`, `fully_observed`, `is_staff`; "
               "all snapshot fields are kept with the prefix `snap_`; the user name is dropped.",
               f"- `tenure_start` = min(`joined`, first post on or after the forum start, {FORUM_START}). "
               f"It is earlier than `joined` for {n_tenure_earlier:,} users.",
               f"- `fully_observed` = `joined` >= {DATA_START}. True for {n_fully_observed:,} of "
               f"{n_users:,} users; the earliest `joined` is {first_joined}.", "",
               df_to_markdown(groups), ""]

    # =========================================================================
    # 3. Posts
    # =========================================================================
    print("3/5 Cleaning posts (HTML stripping takes several minutes on full data) ...", flush=True)
    n_posts_raw = number(con, "SELECT count(*) FROM posts_in")
    n_dup_posts = find_duplicates(con, "posts_in", "pid", "author_id", "topic_id", "post",
                                  "post_date", "dup_posts")
    n_dup_first = number(con, "SELECT count(*) FROM posts_in WHERE new_topic = 1 "
                              "AND pid IN (SELECT id FROM dup_posts)")
    # Threads without a post flagged as first post: the earliest post (lowest pid on a
    # tie) becomes the initial post. Looked up in ALL posts, so a sample run is not fooled
    # by first posts of users outside the sample.
    con.execute("""
        CREATE TEMP TABLE first_post_fix AS
        SELECT pid
        FROM (SELECT pid, row_number() OVER (PARTITION BY topic_id ORDER BY post_date, pid) AS position
              FROM post_meta
              WHERE topic_id IN (SELECT topic_id FROM post_meta
                                 GROUP BY topic_id HAVING max(new_topic) = 0))
        WHERE position = 1""")
    n_first_fixed = number(con, "SELECT count(*) FROM first_post_fix")
    n_flag_not_earliest = number(con, """
        SELECT count(*) FROM (SELECT min(post_date) AS earliest,
                                     min(post_date) FILTER (WHERE new_topic = 1) AS flagged
                              FROM post_meta GROUP BY topic_id)
        WHERE flagged > earliest""")
    archive = sql_list(ARCHIVE_SUBFORUMS)
    # title_seo and title_right are dropped: title_right always equals title and
    # title_seo is the same title in URL form.
    n_posts = write_clean_parquet(con, f"""
        SELECT pid, author_id, epoch_ms(post_date * 1000) AS post_date, topic_id,
               (new_topic = 1 OR pid IN (SELECT pid FROM first_post_fix)) AS is_first_post,
               subforum_name, subforum_name IN ({archive}) AS is_archive, title, post
        FROM posts_in
        WHERE pid NOT IN (SELECT id FROM dup_posts)""",
        raw_text_col="post", unescape_cols=["subforum_name", "title"], out_path=posts_out)

    con.execute(f"CREATE VIEW posts AS SELECT * FROM read_parquet('{posts_out.as_posix()}')")
    con.execute(f"CREATE VIEW users AS SELECT * FROM read_parquet('{users_out.as_posix()}')")

    post_range = con.execute("SELECT min(post_date), max(post_date) FROM posts").fetchone()
    n_title_diff = number(con, "SELECT count(*) FROM posts_in WHERE title <> title_right")
    n_pre2015 = number(con, "SELECT count(*) FROM posts WHERE post_date < DATE '2015-01-01'")
    n_pre2015_authors = number(con, "SELECT count(DISTINCT author_id) FROM posts WHERE post_date < DATE '2015-01-01'")
    n_author0 = number(con, "SELECT count(*) FROM posts WHERE author_id = 0")
    n_author_unknown = number(con, "SELECT count(*) FROM posts WHERE author_id <> 0 "
                                   "AND author_id NOT IN (SELECT member_id FROM raw_users)")
    before_join = con.execute("""
        SELECT count(*), count(DISTINCT p.author_id) FROM posts p
        JOIN users u ON u.member_id = p.author_id WHERE p.post_date < u.joined""").fetchone()
    threads = con.execute("""
        SELECT count(*), count(*) FILTER (WHERE n_first = 0), count(*) FILTER (WHERE n_first > 1),
               count(*) FILTER (WHERE n_subforums > 1)
        FROM (SELECT topic_id, count(*) FILTER (WHERE is_first_post) AS n_first,
                     count(DISTINCT subforum_name) AS n_subforums
              FROM posts GROUP BY topic_id)""").fetchone()
    n_empty_text = number(con, "SELECT count(*) FROM posts WHERE text = ''")
    n_with_quote = number(con, "SELECT count(*) FROM posts_in WHERE post ILIKE '%<blockquote%'")
    n_authors = number(con, "SELECT count(DISTINCT author_id) FROM posts WHERE author_id <> 0")
    n_archive = number(con, "SELECT count(*) FROM posts WHERE is_archive")
    n_subforums = number(con, "SELECT count(DISTINCT subforum_name) FROM posts")

    report += ["## 3. Public posts", "",
               "Cleaning steps:", "",
               f"1. Duplicates removed: **{n_dup_posts:,}** of {n_posts_raw:,} rows. Rule: same author, same "
               f"thread, exactly the same text, at most {DUPLICATE_WINDOW_SECONDS} seconds after the earlier "
               f"copy (double submission). Thread-starting posts removed by this rule: {n_dup_first}.",
               f"2. HTML stripped from the text; quoted text of other users (`<blockquote>`, in "
               f"{n_with_quote:,} raw posts) removed; HTML entities decoded in text, title and subforum name.",
               f"3. Columns `title_seo` and `title_right` dropped (rows where `title` differs from "
               f"`title_right`: {n_title_diff}).",
               f"4. Initial post: {n_first_fixed} threads had no post flagged as first post; their earliest "
               f"post is now the initial post (`is_first_post`). In {n_flag_not_earliest} other threads the "
               f"flagged first post is not the earliest post; there the flag is kept.",
               f"5. New column `is_archive`: the thread sits in {' or '.join(ARCHIVE_SUBFORUMS)}.", "",
               f"Result: **{n_posts:,} posts**, {threads[0]:,} threads, {n_authors:,} authors, "
               f"{n_subforums} subforums, from {post_range[0]} to {post_range[1]}.", "",
               "Checks:", "",
               f"- `pid` unique: {'yes' if number(con, 'SELECT count(DISTINCT pid) FROM posts') == n_posts else 'NO'}.",
               f"- Threads without a post flagged as first post: {threads[1]:,}; with more than one: {threads[2]:,}; "
               f"threads in more than one subforum: {threads[3]:,}.",
               f"- Posts with `author_id = 0` (guest or deleted account): {n_author0:,}; "
               f"posts by other ids missing from the users file: {n_author_unknown:,}. These rows are kept "
               f"(DECISION: they count as replies received by the thread starter) but are excluded from all "
               f"user-level analysis.",
               f"- Posts dated before 2015: {n_pre2015:,} (by {n_pre2015_authors} author(s)).",
               f"- Posts dated before the author's `joined` date: {before_join[0]:,} (by {before_join[1]:,} users). "
               f"DECISION: the users are kept and their tenure starts at `tenure_start`.",
               f"- Posts with no text left after cleaning (only an image, link or quote): {n_empty_text:,} "
               f"({n_empty_text / n_posts:.2%}). Kept, because they still count as activity.",
               f"- The data has no forum id, only `subforum_name`. A thread has one subforum: its location "
               f"at the time of the dump. Posts in 'Archive' or 'Archived': {n_archive:,} "
               f"({n_archive / n_posts:.1%}); their original subforum is not in the data. DECISION: in the pilot "
               f"they count for volume but get tier 'unknown'.", ""]

    # =========================================================================
    # 4. Private messages
    # =========================================================================
    print("4/5 Cleaning private messages ...", flush=True)
    title_rule = " OR ".join(f"title ILIKE '{p}'" for p in SYSTEM_PM_TITLE_PATTERNS)
    # One row per conversation with the reason(s) for removal. Starter, recipient and
    # title are the same on every message of a conversation, so any_value() is enough.
    # Staff and "known user" are looked up in the FULL users file, also in a sample run.
    con.execute(f"""
        CREATE TEMP TABLE pm_convs AS
        SELECT c.*,
               coalesce(s.g_title IN ({staff}), false)        AS staff_started,
               ({title_rule})                                 AS system_title,
               (s.member_id IS NULL OR r.member_id IS NULL)   AS unknown_party
        FROM (SELECT msg_topic_id               AS conv_id,
                     any_value(mt_starter_id)   AS starter_id,
                     any_value(mt_to_member_id) AS to_member_id,
                     any_value(mt_title)        AS title,
                     count(*)                   AS n_msgs,
                     count(DISTINCT msg_author_id) AS n_authors
              FROM pms_in GROUP BY msg_topic_id) c
        LEFT JOIN raw_users s ON s.member_id = c.starter_id
        LEFT JOIN raw_users r ON r.member_id = c.to_member_id""")
    con.execute("ALTER TABLE pm_convs ADD COLUMN removed BOOLEAN")
    con.execute("UPDATE pm_convs SET removed = staff_started OR system_title OR unknown_party")

    pm_rules = table(con, """
        SELECT 'all conversations (raw)' AS rule, count(*) AS conversations, sum(n_msgs) AS messages FROM pm_convs
        UNION ALL SELECT 'a) started by staff', count(*), sum(n_msgs) FROM pm_convs WHERE staff_started
        UNION ALL SELECT 'b) system notice title', count(*), sum(n_msgs) FROM pm_convs WHERE system_title
        UNION ALL SELECT 'c) starter or recipient unknown (id 0 / not in users)', count(*), sum(n_msgs) FROM pm_convs WHERE unknown_party
        UNION ALL SELECT 'removed (a or b or c)', count(*), sum(n_msgs) FROM pm_convs WHERE removed
        UNION ALL SELECT 'kept', count(*), sum(n_msgs) FROM pm_convs WHERE NOT removed""")
    n_convs_raw = int(pm_rules["conversations"][0])
    pm_rules["% of conversations"] = (100 * pm_rules["conversations"] / n_convs_raw).round(2)

    # Messages of kept conversations whose author is a known user.
    con.execute("""
        CREATE VIEW pms_kept AS
        SELECT * FROM pms_in
        WHERE msg_topic_id IN (SELECT conv_id FROM pm_convs WHERE NOT removed)
          AND msg_author_id IN (SELECT member_id FROM raw_users)""")
    n_pm_unknown_author = number(con, """
        SELECT count(*) FROM pms_in
        WHERE msg_topic_id IN (SELECT conv_id FROM pm_convs WHERE NOT removed)
          AND msg_author_id NOT IN (SELECT member_id FROM raw_users)""")
    n_dup_pms = find_duplicates(con, "pms_kept", "msg_id", "msg_author_id", "msg_topic_id",
                                "msg_post", "msg_date", "dup_pms")
    n_pms = write_clean_parquet(con, """
        SELECT msg_id, msg_topic_id AS conv_id, epoch_ms(msg_date * 1000) AS msg_date,
               msg_author_id AS author_id, msg_is_first_post = 1 AS is_first_msg,
               mt_starter_id AS starter_id, mt_to_member_id AS to_member_id,
               mt_title AS title, msg_post
        FROM pms_kept
        WHERE msg_id NOT IN (SELECT id FROM dup_pms)""",
        raw_text_col="msg_post", unescape_cols=["title"], out_path=pms_out)
    con.execute(f"CREATE VIEW pms AS SELECT * FROM read_parquet('{pms_out.as_posix()}')")

    pm_stats = con.execute("""
        SELECT count(DISTINCT conv_id), count(DISTINCT author_id), min(msg_date), max(msg_date) FROM pms""").fetchone()
    n_one_sided = number(con, "SELECT count(*) FROM (SELECT conv_id FROM pms GROUP BY conv_id "
                              "HAVING count(DISTINCT author_id) = 1)")
    n_third_party = number(con, "SELECT count(DISTINCT conv_id) FROM pms "
                                "WHERE author_id NOT IN (starter_id, to_member_id)")
    n_pm_long = number(con, "SELECT count(*) FROM pms_in WHERE length(msg_post) >= 65535")

    report += ["## 4. Private messages", "",
               "Conversations removed (a conversation can match more than one rule):", "",
               df_to_markdown(pm_rules), "",
               f"- System titles used for rule b: {', '.join('`' + p + '`' for p in SYSTEM_PM_TITLE_PATTERNS)} "
               f"(% = any text).",
               "- For comparison: Sun et al. (2019) report that about 71% of PM threads are such notices.",
               f"- Messages in kept conversations written by an unknown author (id 0): {n_pm_unknown_author:,}, removed.",
               f"- Duplicate messages removed (same rule as for posts): {n_dup_pms:,}.",
               "- HTML stripped and quoted text removed, as for posts.", "",
               f"Result: **{n_pms:,} messages** in {pm_stats[0]:,} conversations by {pm_stats[1]:,} senders, "
               f"from {pm_stats[2]} to {pm_stats[3]}.", "",
               "Checks:", "",
               f"- Kept conversations with only one sender (never answered): {n_one_sided:,} "
               f"({n_one_sided / pm_stats[0]:.1%}).",
               f"- Kept conversations with a sender who is neither starter nor recipient "
               f"(extra invited participant): {n_third_party:,}.",
               f"- Raw messages of 65,535 characters or more (possibly cut off in the dump): {n_pm_long:,}.", ""]

    # =========================================================================
    # 5. Activity over time, run windows, subforums
    # =========================================================================
    print("5/5 Monthly counts and report ...", flush=True)
    month = "strftime({}, '%Y-%m')"
    users_month = table(con, f"SELECT {month.format('joined')} AS month, count(*) AS \"new users\" "
                             f"FROM users GROUP BY 1")
    posts_month = table(con, f"""
        SELECT {month.format('post_date')} AS month, count(*) AS posts,
               count(*) FILTER (WHERE is_first_post) AS "threads started",
               count(DISTINCT author_id) AS "active authors"
        FROM posts WHERE post_date >= DATE '2015-01-01' GROUP BY 1""")
    pms_raw_month = table(con, f"SELECT {month.format('epoch_ms(msg_date * 1000)')} AS month, "
                               f"count(*) AS \"PMs raw\" FROM pms_in GROUP BY 1")
    pms_month = table(con, f"SELECT {month.format('msg_date')} AS month, count(*) AS \"PMs kept\", "
                           f"count(DISTINCT author_id) AS \"PM senders\" FROM pms GROUP BY 1")
    monthly = (posts_month.merge(users_month, on="month", how="outer")
               .merge(pms_raw_month, on="month", how="outer")
               .merge(pms_month, on="month", how="outer")
               .sort_values("month").fillna(0))
    monthly[monthly.columns[1:]] = monthly[monthly.columns[1:]].astype(int)

    report += ["## 5. Activity per month (cleaned data)", "",
               "Posts dated before 2015 are left out of this table. The first and the last month are incomplete.", "",
               df_to_markdown(monthly), ""]

    # Posts and authors inside each window of the two runs (dates from config.py).
    # All windows are half-open: start <= post_date < end.
    window_rows = []
    cohort_rows = []
    for run_name, run in RUNS.items():
        for window in ["feature", "label"]:
            start, end = run[f"{window}_start"], run[f"{window}_end"]
            counts = con.execute(f"""
                SELECT count(*), count(DISTINCT author_id) FROM posts
                WHERE author_id <> 0 AND post_date >= DATE '{start}' AND post_date < DATE '{end}'
                """).fetchone()
            window_rows.append({"run": run_name, "window": window, "from": str(start),
                                "to (exclusive)": str(end), "days": (end - start).days,
                                "posts": counts[0], "active authors": counts[1]})
        # Upper bound of the cohort: active in the feature window AND in the label window.
        # The crime rule (no crime-thread posts before the cut-off) needs thread tiers,
        # which do not exist yet, so it is not applied here.
        cohort = con.execute(f"""
            WITH in_feature AS (SELECT DISTINCT author_id FROM posts WHERE author_id <> 0
                                AND post_date >= DATE '{run["feature_start"]}'
                                AND post_date <  DATE '{run["feature_end"]}'),
                 in_label   AS (SELECT DISTINCT author_id FROM posts WHERE author_id <> 0
                                AND post_date >= DATE '{run["label_start"]}'
                                AND post_date <  DATE '{run["label_end"]}'),
                 earlier    AS (SELECT DISTINCT author_id FROM posts WHERE author_id <> 0
                                AND post_date <  DATE '{run["feature_start"]}')
            SELECT count(*),
                   count(l.author_id),
                   count(*) FILTER (WHERE l.author_id IS NOT NULL AND u.fully_observed),
                   count(*) FILTER (WHERE l.author_id IS NOT NULL AND e.author_id IS NOT NULL)
            FROM in_feature f
            LEFT JOIN in_label l ON l.author_id = f.author_id
            LEFT JOIN earlier  e ON e.author_id = f.author_id
            LEFT JOIN users    u ON u.member_id = f.author_id""").fetchone()
        cohort_rows.append({"run": run_name, "active in feature window": cohort[0],
                            "also active in label window": cohort[1],
                            "of these: fully observed": cohort[2],
                            "of these: posts before the feature window": cohort[3]})
    last_day_posts = number(con, f"SELECT count(*) FROM post_meta WHERE post_date::DATE = DATE '{last_day}'")
    report += ["## 6. Size of the run windows (descriptive only)", "",
               "Windows are half-open: the end date is not included.", "",
               df_to_markdown(pd.DataFrame(window_rows)), "",
               f"- The last day in the data is {last_day} with only {last_day_posts:,} posts "
               f"(last post at {post_range[1]}). It is outside every window; the last complete day is "
               f"{LAST_COMPLETE_DAY}.", "",
               "Users who can be in the cohort BEFORE the crime rule is applied (upper bound):", "",
               df_to_markdown(pd.DataFrame(cohort_rows)), "",
               "- The crime rule (zero posts in crime threads at any time before the cut-off) can only be "
               "applied once threads have a tier (Phase 2: provisional subforum tiers; Phase 3: thread labels).",
               "- The last column shows how many users have history before the feature window. Only these "
               "users can be treated differently by 'any time before the cut-off' than by 'in the feature window'.", ""]

    report += missing_content_section(con, archive)

    # Subforum overview and subforum x month table.
    subforums = table(con, f"""
        SELECT subforum_name AS subforum, count(*) AS posts,
               count(*) FILTER (WHERE is_first_post) AS threads,
               count(DISTINCT author_id) AS authors,
               {month.format('min(post_date)')} AS "first post", {month.format('max(post_date)')} AS "last post"
        FROM posts GROUP BY 1 ORDER BY posts DESC""")
    subforums["% of posts"] = (100 * subforums["posts"] / n_posts).round(2)
    by_month = table(con, f"""
        SELECT subforum_name AS subforum,
               CASE WHEN post_date < DATE '2015-01-01' THEN '<2015' ELSE {month.format('post_date')} END AS month,
               count(*) AS posts
        FROM posts GROUP BY 1, 2""")
    pivot = by_month.pivot(index="subforum", columns="month", values="posts").fillna(0).astype(int)
    pivot = pivot.loc[subforums["subforum"]].reset_index()   # same order as the overview table

    report += ["## Appendix A. Subforums (cleaned posts)", "",
               "There is no forum id in the data; the subforum name is the identifier.", "",
               df_to_markdown(subforums), "",
               "## Appendix B. Posts per subforum per month", "",
               df_to_markdown(pivot), ""]

    report_text = "\n".join([CLEAN_MARKER, ""] + report)
    if args.part == "all":
        report_text = "\n".join(head) + "\n" + report_text
    else:   # keep the existing raw-file section, replace everything after the marker
        old_text = report_path.read_text(encoding="utf-8")
        report_text = old_text.split(CLEAN_MARKER)[0] + report_text
    report_path.write_text(report_text, encoding="utf-8")
    print(f"Done. Report: {report_path}")
    print(f"Cleaned files: {users_out}, {posts_out}, {pms_out}")


if __name__ == "__main__":
    main()
