"""Step 4c - Cohort and targets of the ALTERNATIVE design "supply escalation" (proposal).

The current design (04_labels.py) follows users who never posted in a crime thread and
asks whether they ENTER crime threads. With the LLM thread labels that cohort is small,
because most active users have replied in a crime thread at some point. The supply
design asks a different question: do users who only CONSUME crime content (reply in
crime threads) start to SUPPLY it (start a crime thread)?

Cohort at cut-off c (all windows half-open, as in config.RUNS):
  - at least 1 post in the feature window and at least 1 post in the label window;
  - never started a crime thread before c (since the forum start); replies in crime
    threads are allowed;
  - staff and id 0 are never in the cohort.
Targets, from threads started in the label window:
  y_supply         starts at least 1 crime thread                      (main target)
  y_supply_2       starts at least 2 crime threads                     (sensitivity)
  y_supply_r3      starts at least 1 crime thread that gets at least 3 distinct
                   repliers in the label window (id 0 and the starter not counted)  (sensitivity)
Context column (not a feature): crime_replies_before = the user's posts in crime threads
before c (all of them replies, because the user started no crime thread).

Writes data/interim/<tiers>/supply_labels_<run>.parquet for c1 and c2 (c2: counts only;
the test run is not modelled before Phase 5) and a section in the supply report.

Usage (from the project folder):
    python src/04c_supply_labels.py --tiers final
    python src/04c_supply_labels.py --tiers final_requests_grey     # sensitivity analysis (b)
"""

import pandas as pd

from config import FORUM_START, RUNS, interim_dir, report_path
from mappings import create_posts_table, create_user_tables, in_window
from utils import connect, df_to_markdown, parse_args, report_header, table, update_report

MIN_REPLIERS = 3


def supply_cohort(con, run):
    """One row per cohort user of this run, with the three targets and the context counts."""
    feature_window = in_window("post_date", run["feature_start"], run["feature_end"])
    label_window = in_window("post_date", run["label_start"], run["label_end"])
    before_cutoff = in_window("post_date", FORUM_START, run["cutoff"])
    return table(con, f"""
        WITH active_features AS (SELECT DISTINCT author_id AS user_id FROM posts WHERE {feature_window}),
             active_label    AS (SELECT DISTINCT author_id AS user_id FROM posts WHERE {label_window}),
             started_crime_before AS (     -- crime threads started at any time before the cut-off
                 SELECT DISTINCT author_id AS user_id FROM posts
                 WHERE is_first_post AND tier = 'crime' AND {before_cutoff}),
             base AS (
                 SELECT f.user_id FROM active_features f
                 JOIN active_label l USING (user_id)
                 WHERE f.user_id IN (SELECT user_id FROM population)),
             cohort AS (
                 SELECT user_id FROM base WHERE user_id NOT IN (SELECT user_id FROM started_crime_before)),
             new_crime_threads AS (        -- crime threads started in the label window
                 SELECT topic_id, author_id AS user_id FROM posts
                 WHERE is_first_post AND tier = 'crime' AND {label_window}),
             repliers AS (                 -- distinct repliers per thread in the label window
                 SELECT topic_id, count(DISTINCT replier) AS n_repliers FROM replies
                 WHERE {label_window} AND replier <> 0 GROUP BY topic_id),
             supply AS (
                 SELECT t.user_id, count(*) AS crime_threads_started,
                        count(*) FILTER (WHERE coalesce(r.n_repliers, 0) >= {MIN_REPLIERS}) AS threads_with_repliers
                 FROM new_crime_threads t LEFT JOIN repliers r USING (topic_id) GROUP BY t.user_id),
             consumed AS (                 -- posts in crime threads before the cut-off
                 SELECT author_id AS user_id, count(*) AS crime_replies_before FROM posts
                 WHERE tier = 'crime' AND {before_cutoff} GROUP BY author_id)
        SELECT c.user_id,
               coalesce(s.crime_threads_started, 0) AS crime_threads_started,
               coalesce(s.threads_with_repliers, 0) AS crime_threads_with_repliers,
               coalesce(k.crime_replies_before, 0)  AS crime_replies_before,
               (SELECT count(*) FROM base)           AS n_active_both,
               (SELECT count(*) FROM base WHERE user_id IN (SELECT user_id FROM started_crime_before))
                                                    AS n_removed
        FROM cohort c
        LEFT JOIN supply s   USING (user_id)
        LEFT JOIN consumed k USING (user_id)
        ORDER BY c.user_id""")


def main():
    args = parse_args("Step 4c: cohort and targets of the supply design")
    out_dir = interim_dir(args.tiers, args.sample)
    con = connect()
    create_user_tables(con, args.sample)
    create_posts_table(con, args.tiers)

    rows = []
    for run_name, run in RUNS.items():
        cohort = supply_cohort(con, run)
        cohort["run"] = run_name
        cohort["y_supply"] = cohort["crime_threads_started"] >= 1
        cohort["y_supply_2"] = cohort["crime_threads_started"] >= 2
        cohort["y_supply_r3"] = cohort["crime_threads_with_repliers"] >= 1
        n_active, n_removed = int(cohort["n_active_both"].iloc[0]), int(cohort["n_removed"].iloc[0])
        cohort = cohort.drop(columns=["n_active_both", "n_removed"])
        # Checks: every positive is in the cohort by construction; the sensitivity targets are subsets.
        assert (cohort["y_supply_2"] <= cohort["y_supply"]).all() and (cohort["y_supply_r3"] <= cohort["y_supply"]).all()
        assert cohort["user_id"].is_unique and len(cohort) == n_active - n_removed
        cohort.to_parquet(out_dir / f"supply_labels_{run_name}.parquet", index=False)

        n = len(cohort)
        consumers = int((cohort["crime_replies_before"] > 0).sum())
        rows.append({"run": run_name, "active in both windows": f"{n_active:,}",
                     "removed: started a crime thread before cut-off": f"{n_removed:,}",
                     "COHORT": f"{n:,}",
                     "cohort users who replied in crime threads before cut-off": f"{consumers:,} ({100 * consumers / n:.1f}%)",
                     **{f"{name} (%)": f"{int(cohort[col].sum()):,} ({100 * cohort[col].mean():.2f})"
                        for name, col in [("starts >= 1 crime thread", "y_supply"),
                                          ("starts >= 2 crime threads", "y_supply_2"),
                                          (f"crime thread with >= {MIN_REPLIERS} repliers", "y_supply_r3")]}})
        print(f"{run_name}: cohort {n:,}, y_supply {int(cohort['y_supply'].sum()):,}", flush=True)

    summary = pd.DataFrame(rows).set_index("run").T.reset_index().rename(columns={"index": ""})
    lines = ["## 4. Supply design: cohort and targets", "",
             "Cohort = at least 1 post in the feature window and in the label window, and never started a "
             "crime thread before the cut-off (replies in crime threads allowed). Targets count crime threads "
             "started in the label window. c2: counts only.", "",
             df_to_markdown(summary), ""]
    update_report(report_path(args.tiers, args.sample, design="supply"),
                  report_header(args.tiers, args.sample, design="supply"), "04 supply labels", lines)
    print(summary.to_string(index=False))
    print("Done.")


if __name__ == "__main__":
    main()
