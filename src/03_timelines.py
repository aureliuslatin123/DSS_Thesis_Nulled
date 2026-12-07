"""Step 3 - User timelines.

Builds three files with one user per row group:

  timelines.parquet         one row per user x CALENDAR MONTH with activity
                            (posts, replies received, private messages).
  timelines_weekly.parquet  one row per user x WEEK ON THE USER'S OWN CLOCK with activity.
                            Week 1 = the first 7 days after the user's tenure start,
                            week 2 = days 8-14, and so on.
  user_firsts.parquet       one row per user with posts: date of the first post, first
                            grey-tier post and first thread started, and the number of
                            posts in the first FIRST_DAYS days after the tenure start.

Periods without any activity have no row; Step 5 fills them in (zero when the user
could have been active, missing otherwise). None of the three files depends on a
cut-off: Step 5 takes only the part before the cut-off of its run.

Usage (from the project folder):
    python src/03_timelines.py --tiers provisional
    python src/03_timelines.py --tiers provisional --sample 0.05   # quick test

All definitions (reply, PM edge, observed period ...) come from src/mappings.py.
"""

from config import FIRST_DAYS, SHORT_REPLY_MAX_CHARS, TIERS, USERS_PARQUET, interim_dir, report_path
from mappings import create_pm_edges, create_posts_table, create_user_tables
from utils import (connect, df_to_markdown, number, parse_args, report_header, table,
                   update_report)

SECONDS_PER_WEEK = 7 * 24 * 3600

# The counts of a user's own posts in one period (month or week), as SQL.
POSTS_PER_TIER = ",\n".join(
    f"count(*) FILTER (WHERE tier = '{t}') AS n_posts_{t}" for t in TIERS)
THREADS_PER_TIER = ",\n".join(
    f"count(*) FILTER (WHERE is_first_post AND tier = '{t}') AS n_threads_{t}" for t in TIERS)
OWN_COUNTS = f"""
    count(*) AS n_posts,
    {POSTS_PER_TIER},
    count(*) FILTER (WHERE is_first_post) AS n_threads,
    {THREADS_PER_TIER},
    count(*) FILTER (WHERE NOT is_first_post) AS n_replies_written,
    count(*) FILTER (WHERE NOT is_first_post
                     AND text_length <= {SHORT_REPLY_MAX_CHARS}) AS n_short_replies,
    -- Archive is a storage place, not a topic, so it is not counted as a subforum.
    count(DISTINCT subforum_name) FILTER (WHERE NOT is_archive) AS n_subforums"""
OWN_COLUMNS = (["n_posts"] + [f"n_posts_{t}" for t in TIERS] + ["n_threads"]
               + [f"n_threads_{t}" for t in TIERS]
               + ["n_replies_written", "n_short_replies", "n_subforums"])
SELECT_OWN = ",\n".join(f"coalesce(o.{c}, 0) AS {c}" for c in OWN_COLUMNS)


def main():
    args = parse_args("Step 3: user timelines")
    out_dir = interim_dir(args.tiers, args.sample)
    out_dir.mkdir(parents=True, exist_ok=True)
    monthly_path = out_dir / "timelines.parquet"
    weekly_path = out_dir / "timelines_weekly.parquet"
    firsts_path = out_dir / "user_firsts.parquet"

    con = connect()
    create_user_tables(con, args.sample)
    create_posts_table(con, args.tiers)
    create_pm_edges(con)
    # Tenure start of the users this run makes rows for (data dictionary 1.8).
    con.execute(f"""
        CREATE TABLE tenure AS
        SELECT member_id AS user_id, tenure_start
        FROM read_parquet('{USERS_PARQUET.as_posix()}')
        WHERE member_id IN (SELECT user_id FROM population)""")

    # =========================================================================
    # A. Calendar months
    # =========================================================================
    # ---- 1. What the user wrote, per month ---------------------------------------
    con.execute(f"""
        CREATE TABLE own AS
        SELECT author_id AS user_id, month, {OWN_COUNTS}
        FROM posts
        WHERE author_id IN (SELECT user_id FROM population)
        GROUP BY author_id, month""")

    # ---- 2. Replies received on own threads, in the month the reply was written ----
    con.execute("""
        CREATE TABLE received AS
        SELECT starter AS user_id, month, count(*) AS n_replies_received
        FROM replies
        WHERE starter IN (SELECT user_id FROM population)
        GROUP BY starter, month""")

    # ---- 3. PM in-degree and out-degree: distinct partners per month ---------------
    con.execute("""
        CREATE TABLE pm_in AS
        SELECT recipient AS user_id, month, count(DISTINCT sender) AS pm_in_degree
        FROM pm_edges WHERE recipient IN (SELECT user_id FROM population)
        GROUP BY recipient, month""")
    con.execute("""
        CREATE TABLE pm_out AS
        SELECT sender AS user_id, month, count(DISTINCT recipient) AS pm_out_degree
        FROM pm_edges WHERE sender IN (SELECT user_id FROM population)
        GROUP BY sender, month""")

    # ---- 4. Put the four parts next to each other ----------------------------------
    # First every (user, month) that occurs in any part, then the counts; a part
    # without a row for that month means zero.
    con.execute(f"""
        COPY (SELECT k.user_id, k.month,
                     {SELECT_OWN},
                     coalesce(r.n_replies_received, 0) AS n_replies_received,
                     coalesce(i.pm_in_degree, 0)       AS pm_in_degree,
                     coalesce(u.pm_out_degree, 0)      AS pm_out_degree
              FROM (SELECT user_id, month FROM own UNION
                    SELECT user_id, month FROM received UNION
                    SELECT user_id, month FROM pm_in UNION
                    SELECT user_id, month FROM pm_out) k
              LEFT JOIN own      o ON o.user_id = k.user_id AND o.month = k.month
              LEFT JOIN received r ON r.user_id = k.user_id AND r.month = k.month
              LEFT JOIN pm_in    i ON i.user_id = k.user_id AND i.month = k.month
              LEFT JOIN pm_out   u ON u.user_id = k.user_id AND u.month = k.month
              ORDER BY k.user_id, k.month)
        TO '{monthly_path.as_posix()}' (FORMAT parquet)""")

    # =========================================================================
    # B. Weeks on the user's own clock
    # =========================================================================
    # Week number = 1 + whole weeks between the user's tenure start and the post.
    # A post in the first 7 days is in week 1.
    week_of_post = f"1 + date_diff('second', t.tenure_start, p.post_date) // {SECONDS_PER_WEEK}"
    con.execute(f"""
        CREATE TABLE own_weekly AS
        SELECT p.author_id AS user_id, {week_of_post} AS week, {OWN_COUNTS}
        FROM posts p JOIN tenure t ON t.user_id = p.author_id
        GROUP BY p.author_id, week""")
    # Replies are booked on the clock of the user who RECEIVES them (the thread starter).
    # A reply dated before the starter's tenure start is left out (this can only happen
    # on threads whose initial post is dated before the forum start).
    con.execute(f"""
        CREATE TABLE received_weekly AS
        SELECT p.starter AS user_id, {week_of_post} AS week, count(*) AS n_replies_received
        FROM replies p JOIN tenure t ON t.user_id = p.starter
        WHERE p.post_date >= t.tenure_start
        GROUP BY p.starter, week""")
    con.execute(f"""
        COPY (SELECT k.user_id, k.week,
                     {SELECT_OWN},
                     coalesce(r.n_replies_received, 0) AS n_replies_received
              FROM (SELECT user_id, week FROM own_weekly UNION
                    SELECT user_id, week FROM received_weekly) k
              LEFT JOIN own_weekly      o ON o.user_id = k.user_id AND o.week = k.week
              LEFT JOIN received_weekly r ON r.user_id = k.user_id AND r.week = k.week
              ORDER BY k.user_id, k.week)
        TO '{weekly_path.as_posix()}' (FORMAT parquet)""")

    # =========================================================================
    # C. First events per user
    # =========================================================================
    con.execute(f"""
        COPY (SELECT t.user_id, t.tenure_start,
                     min(p.post_date)                                  AS first_post_date,
                     min(p.post_date) FILTER (WHERE p.tier = 'grey')   AS first_grey_post_date,
                     min(p.post_date) FILTER (WHERE p.is_first_post)   AS first_thread_date,
                     count(*) FILTER (WHERE p.post_date < t.tenure_start
                                      + INTERVAL {FIRST_DAYS} DAY)     AS posts_first_days
              FROM tenure t JOIN posts p ON p.author_id = t.user_id
              GROUP BY t.user_id, t.tenure_start
              ORDER BY t.user_id)
        TO '{firsts_path.as_posix()}' (FORMAT parquet)""")

    # =========================================================================
    # Checks
    # =========================================================================
    monthly = f"read_parquet('{monthly_path.as_posix()}')"
    weekly = f"read_parquet('{weekly_path.as_posix()}')"
    firsts = f"read_parquet('{firsts_path.as_posix()}')"
    posts_expected = number(con, "SELECT count(*) FROM posts WHERE author_id IN (SELECT user_id FROM population)")
    for panel, period in [(monthly, "month"), (weekly, "week")]:
        # Every post of a population user is counted exactly once ...
        assert number(con, f"SELECT sum(n_posts) FROM {panel}") == posts_expected
        # ... the tier counts add up to the total, and there is one row per user and period.
        assert number(con, f"SELECT count(*) FROM {panel} WHERE n_posts <> "
                           f"{' + '.join('n_posts_' + t for t in TIERS)}") == 0
        assert number(con, f"SELECT count(*) FROM (SELECT user_id, {period} FROM {panel} "
                           f"GROUP BY 1, 2 HAVING count(*) > 1)") == 0
        # No staff, no id 0.
        assert number(con, f"SELECT count(*) FROM {panel} WHERE user_id NOT IN (SELECT user_id FROM all_users)") == 0
    # No activity before the tenure start: the first week is week 1.
    assert number(con, f"SELECT min(week) FROM {weekly}") >= 1
    assert number(con, f"SELECT count(*) FROM {firsts} WHERE first_post_date < tenure_start") == 0
    assert number(con, f"SELECT sum(posts_first_days) FROM {firsts}") <= posts_expected

    # =========================================================================
    # Report
    # =========================================================================
    per_month = table(con, f"""
        SELECT strftime(month, '%Y-%m') AS month,
               count(*) AS "active users",
               sum(n_posts) AS posts,
               sum(n_threads) AS "threads started",
               sum(n_replies_received) AS "replies received",
               count(*) FILTER (WHERE pm_in_degree > 0 OR pm_out_degree > 0) AS "users with PMs"
        FROM {monthly} GROUP BY 1 ORDER BY 1""")
    n_rows = number(con, f"SELECT count(*) FROM {monthly}")
    n_users = number(con, f"SELECT count(DISTINCT user_id) FROM {monthly}")
    n_weekly = number(con, f"SELECT count(*) FROM {weekly}")
    weeks = con.execute(f"SELECT max(week), median(week) FROM {weekly}").fetchone()
    first = con.execute(f"""
        SELECT count(*), count(first_grey_post_date), count(first_thread_date),
               median(posts_first_days) FROM {firsts}""").fetchone()
    lines = ["## 3. User timelines", "",
             f"`{monthly_path.name}`: {n_rows:,} rows (one per user and active calendar month), {n_users:,} "
             f"users. Staff and id 0 have no rows. Posts before the forum start and on the incomplete "
             f"last day are not counted.", "",
             "Columns per user-month: posts (total and per tier), threads started (total and per "
             f"tier), replies written, very short replies (at most {SHORT_REPLY_MAX_CHARS} characters), "
             "distinct subforums (Archive not counted), replies received, PM in-degree and out-degree.", "",
             f"`{weekly_path.name}`: {n_weekly:,} rows (one per user and active week on the user's own "
             f"clock; week 1 = the first 7 days after the tenure start). Same columns without the PM "
             f"degrees. Highest week number: {weeks[0]}; median: {weeks[1]:.0f}.", "",
             f"`{firsts_path.name}`: {first[0]:,} users with at least one post. {first[1]:,} have a "
             f"grey-tier post and {first[2]:,} started a thread at some time. Median number of posts in "
             f"the first {FIRST_DAYS} days: {first[3]:.0f}.", "",
             f"Checks passed: both timelines hold exactly the {posts_expected:,} posts of these users; "
             f"no activity is dated before a user's tenure start.", "",
             df_to_markdown(per_month), ""]
    update_report(report_path(args.tiers, args.sample), report_header(args.tiers, args.sample),
                  "03 timelines", lines)
    print(f"Done. {n_rows:,} user-months, {n_weekly:,} user-weeks, {first[0]:,} users with posts. "
          f"Files in {out_dir}")


if __name__ == "__main__":
    main()
