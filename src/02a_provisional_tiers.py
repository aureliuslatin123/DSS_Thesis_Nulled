"""Step 2a (pilot only) - Give every thread a provisional tier from its subforum.

Reads the hand-coded file config/forum_tiers_provisional.csv (subforum, tier,
certainty, reason) and writes one row per thread:
    data/interim/provisional/thread_tiers.parquet  (topic_id, tier, certainty, source)

Phase 3 (02_label_threads.py) will write the same table from real thread labels to
data/interim/final/, so every later step works with either version (--tiers).

Usage (from the project folder):
    python src/02a_provisional_tiers.py

Matching rule (data dictionary, section 2): subforum names are compared after
stripping leading and trailing spaces. The script stops if a name does not match.
"""

import sys

import pandas as pd

from config import (FORUM_START, FORUM_TIERS_PROVISIONAL_CSV, POSTS_PARQUET, TIERS,
                    interim_dir, report_path)
from utils import connect, df_to_markdown, report_header, table, update_report

TIER_SOURCE = "provisional"


def main():
    out_dir = interim_dir(TIER_SOURCE)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "thread_tiers.parquet"

    # ---- Read and check the hand-coded file ------------------------------------
    # keep_default_na=False: an empty cell stays an empty text instead of becoming NaN.
    coded = pd.read_csv(FORUM_TIERS_PROVISIONAL_CSV, dtype=str, keep_default_na=False)
    expected = ["subforum", "tier", "certainty", "reason"]
    if list(coded.columns) != expected:
        sys.exit(f"Expected columns {expected}, found {list(coded.columns)}")
    for col in expected:
        coded[col] = coded[col].str.strip()
    wrong_tier = coded[~coded["tier"].isin(TIERS)]
    if len(wrong_tier) > 0:
        sys.exit(f"Unknown tier values: {sorted(wrong_tier['tier'].unique())}; allowed: {TIERS}")
    doubles = coded["subforum"][coded["subforum"].duplicated()]
    if len(doubles) > 0:
        sys.exit(f"Subforums listed more than once: {sorted(doubles)}")

    # ---- Match with the subforums in the data ----------------------------------
    con = connect()
    con.execute(f"CREATE VIEW posts AS SELECT * FROM read_parquet('{POSTS_PARQUET.as_posix()}')")
    con.register("coded", coded)
    in_data = table(con, "SELECT DISTINCT trim(subforum_name) AS subforum FROM posts")
    not_coded = sorted(set(in_data["subforum"]) - set(coded["subforum"]))
    not_in_data = sorted(set(coded["subforum"]) - set(in_data["subforum"]))
    if not_coded or not_in_data:
        sys.exit(f"Subforum names do not match.\n  In the data but not coded: {not_coded}\n"
                 f"  Coded but not in the data: {not_in_data}")

    # ---- One row per thread ------------------------------------------------------
    # A thread has exactly one subforum (data dictionary 1.4), so any_value() is safe.
    con.execute(f"""
        COPY (SELECT t.topic_id, c.tier, c.certainty, 'subforum' AS source
              FROM (SELECT topic_id, any_value(trim(subforum_name)) AS subforum
                    FROM posts GROUP BY topic_id) t
              JOIN coded c ON c.subforum = t.subforum
              ORDER BY t.topic_id)
        TO '{out_path.as_posix()}' (FORMAT parquet)""")

    # ---- Report --------------------------------------------------------------------
    # Posts dated before the forum start are left out of every count (dictionary 1.7).
    summary = table(con, f"""
        SELECT t.tier,
               count(DISTINCT c.subforum) AS subforums,
               count(DISTINCT p.topic_id) AS threads,
               count(*) AS posts
        FROM posts p
        JOIN read_parquet('{out_path.as_posix()}') t ON t.topic_id = p.topic_id
        JOIN coded c ON c.subforum = trim(p.subforum_name)
        WHERE p.post_date >= DATE '{FORUM_START}'
        GROUP BY t.tier ORDER BY posts DESC""")
    summary["% of posts"] = (100 * summary["posts"] / summary["posts"].sum()).map("{:.1f}".format)
    certainty = table(con, f"""
        SELECT c.certainty, count(DISTINCT c.subforum) AS subforums, count(*) AS posts
        FROM posts p JOIN coded c ON c.subforum = trim(p.subforum_name)
        WHERE p.post_date >= DATE '{FORUM_START}'
        GROUP BY c.certainty ORDER BY posts DESC""")
    certainty["% of posts"] = (100 * certainty["posts"] / certainty["posts"].sum()).map("{:.1f}".format)
    n_threads = len(table(con, f"SELECT topic_id FROM read_parquet('{out_path.as_posix()}')"))

    lines = ["## 2a. Provisional thread tiers", "",
             f"Source: `config/{FORUM_TIERS_PROVISIONAL_CSV.name}`, {len(coded)} subforums. All of them "
             f"match a subforum in the data and every subforum in the data is coded "
             f"(names compared after stripping spaces). {n_threads:,} threads got a tier.", "",
             "A thread gets the tier of the subforum it sat in on 6 May 2016. Threads in Archive "
             "subforums are 'unknown'.", "",
             df_to_markdown(summary), "",
             "How sure the coding is (as coded by the student):", "",
             df_to_markdown(certainty), ""]
    update_report(report_path(TIER_SOURCE), report_header(TIER_SOURCE), "02a tiers", lines)
    print(summary.to_string(index=False))
    print(f"Done. {n_threads:,} threads written to {out_path}")


if __name__ == "__main__":
    main()
