"""The data dictionary in code.

config/data_dictionary.md defines what a user, post, reply, PM edge etc. is. This
module turns those definitions into DuckDB tables and views, so every later step uses
exactly the same rules. The number after each function is the dictionary entry.

Tables/views created in the connection:
    all_users   user_id                              (1.1)  every user except staff
    population  user_id                              (1.1)  all_users, or a sample of it
    posts       one row per post in the observed period, with tier and month   (1.3-1.7)
    starters    topic_id, starter                    (1.5)  thread starter of every thread
    replies     one row per reply received           (1.15, 1.16)
    pm_edges    one row per message sender -> recipient   (1.13, 1.14)
"""

import sys

import pandas as pd

from config import (DATA_END, FORUM_START, PMS_PARQUET, POSTS_PARQUET, TIERS, USERS_PARQUET,
                    interim_dir)
from utils import sample_user_ids, table


def in_window(column, start, end):
    """SQL condition for the half-open window [start, end): start <= column < end."""
    return f"{column} >= DATE '{start}' AND {column} < DATE '{end}'"


def create_user_tables(con, sample=None):
    """(1.1) all_users = every known user except staff; id 0 is not in the users file.

    population = the users this run produces rows for: all_users, or a random fraction
    of it when --sample is given. Posts and messages by staff and id 0 still count for
    OTHER users (as replies received and as PM senders).
    """
    con.execute(f"""CREATE TABLE all_users AS
                    SELECT member_id AS user_id FROM read_parquet('{USERS_PARQUET.as_posix()}')
                    WHERE NOT is_staff""")
    if sample is None:
        con.execute("CREATE TABLE population AS SELECT user_id FROM all_users")
    else:
        ids = table(con, "SELECT user_id FROM all_users")["user_id"]
        sampled = pd.DataFrame({"user_id": sample_user_ids(ids, sample)})
        con.register("sampled", sampled)
        con.execute("CREATE TABLE population AS SELECT user_id FROM sampled")


def create_posts_table(con, tier_source):
    """(1.3-1.7) posts in the observed period [FORUM_START, DATA_END) with their thread tier.

    Posts dated before the forum start and the incomplete last day are left out here,
    so no later step can count them. `month` is the first day of the calendar month (UTC).
    The thread tiers always come from the full tier table, also in a --sample run.
    """
    tiers_path = interim_dir(tier_source) / "thread_tiers.parquet"
    if not tiers_path.exists():
        sys.exit(f"{tiers_path} not found: run the thread tier step first")
    con.execute(f"""
        CREATE TABLE posts AS
        SELECT p.pid, p.author_id, p.post_date,
               date_trunc('month', p.post_date)::DATE AS month,
               p.topic_id, p.is_first_post, p.subforum_name, p.is_archive,
               length(p.text) AS text_length, t.tier
        FROM read_parquet('{POSTS_PARQUET.as_posix()}') p
        JOIN read_parquet('{tiers_path.as_posix()}') t ON t.topic_id = p.topic_id
        WHERE {in_window('p.post_date', FORUM_START, DATA_END)}""")
    found = set(table(con, "SELECT DISTINCT tier FROM posts")["tier"])
    if not found <= set(TIERS):
        sys.exit(f"Unexpected tier values {sorted(found - set(TIERS))}; allowed: {TIERS}")

    # (1.5) The thread starter is the author of the initial post. Taken from ALL posts:
    # a thread started before the forum start still has a starter who receives replies.
    con.execute(f"""
        CREATE TABLE starters AS
        SELECT topic_id, author_id AS starter
        FROM read_parquet('{POSTS_PARQUET.as_posix()}') WHERE is_first_post""")

    # (1.15) A reply received = a post that is not the initial post, in a thread started
    # by `starter`, written by somebody else (id 0 included). (1.16) The same rows are the
    # edges replier -> starter of the public reply network.
    con.execute("""
        CREATE VIEW replies AS
        SELECT p.pid, p.post_date, p.month, p.topic_id, p.tier,
               p.author_id AS replier, s.starter
        FROM posts p JOIN starters s ON s.topic_id = p.topic_id
        WHERE NOT p.is_first_post AND p.author_id <> s.starter""")


def create_pm_edges(con):
    """(1.13) One row per private message: sender -> recipient, in the observed period.

    The recipient is the other party of the conversation. Messages by a third party
    (neither starter nor recipient of the conversation) have no recipient and are left out.
    """
    con.execute(f"""
        CREATE VIEW pm_edges AS
        SELECT msg_id, msg_date, date_trunc('month', msg_date)::DATE AS month, sender, recipient
        FROM (SELECT msg_id, msg_date, author_id AS sender,
                     CASE WHEN author_id = starter_id   THEN to_member_id
                          WHEN author_id = to_member_id THEN starter_id END AS recipient
              FROM read_parquet('{PMS_PARQUET.as_posix()}'))
        WHERE recipient IS NOT NULL AND {in_window('msg_date', FORUM_START, DATA_END)}""")
