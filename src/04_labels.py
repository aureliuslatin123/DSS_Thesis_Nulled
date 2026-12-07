"""Step 4 - Cohort and labels for both runs.

For each run (c1 = train, c2 = test) this script
  1. measures what every user did in crime threads in the label window,
  2. computes the percentile limits over ALL users active in crime threads,
  3. selects the cohort (data dictionary, section 2),
  4. gives every cohort user the entry label and several key-actor label variants,
  5. writes data/interim/<tiers>/labels_<run>.parquet and a report section.

Only counts are made for c2 here. No c2 features or predictions before Phase 5.

Usage (from the project folder):
    python src/04_labels.py --tiers provisional
    python src/04_labels.py --tiers provisional --sample 0.05   # quick test

In a --sample run the cohort is a sample, but the percentile limits are still
computed over all users, because they describe the whole forum.
"""

import pandas as pd

from config import (KEY_PERCENTILES_NONZERO, M_ENTRY, POSTS_CSV, PROVIDER_MIN_REPLIERS, RUNS,
                    interim_dir, report_path)
from mappings import create_pm_edges, create_posts_table, create_user_tables, in_window
from raw_data import POSTS_COLUMNS, csv_source
from utils import (connect, df_to_markdown, number, parse_args, report_header, table,
                   update_report)

# The three measures of the key-actor rule, all taken in the label window.
METRICS = {"crime_threads": "crime threads started",
           "crime_replies": "replies received on own crime threads",
           "pm_in_crime": "PM in-degree from crime-active peers"}


def crime_activity(con, run):
    """What every user did in crime threads in the label window of this run.

    Returns one row per user with at least one post in a crime thread in the label
    window ("crime-active users"). This is the population for the percentiles: all
    users, veterans included, not only the cohort.
    """
    window = in_window("post_date", run["label_start"], run["label_end"])
    pm_window = in_window("msg_date", run["label_start"], run["label_end"])
    return table(con, f"""
        WITH own AS (      -- posts and threads started in crime threads
                 SELECT author_id AS user_id, count(*) AS crime_posts,
                        count(*) FILTER (WHERE is_first_post) AS crime_threads
                 FROM posts
                 WHERE tier = 'crime' AND {window}
                   AND author_id IN (SELECT user_id FROM all_users)
                 GROUP BY author_id),
             received AS ( -- replies by others on the user's own crime threads
                 SELECT starter AS user_id, count(*) AS crime_replies,
                        count(DISTINCT replier) FILTER (WHERE replier <> 0) AS crime_repliers
                 FROM replies
                 WHERE tier = 'crime' AND {window}
                 GROUP BY starter),
             pm AS (       -- distinct PM senders who are themselves crime-active
                 SELECT recipient AS user_id, count(DISTINCT sender) AS pm_in_crime
                 FROM pm_edges
                 WHERE {pm_window} AND sender IN (SELECT user_id FROM own)
                 GROUP BY recipient)
        SELECT own.user_id, own.crime_posts, own.crime_threads,
               coalesce(received.crime_replies, 0)  AS crime_replies,
               coalesce(received.crime_repliers, 0) AS crime_repliers,
               coalesce(pm.pm_in_crime, 0)          AS pm_in_crime
        FROM own
        LEFT JOIN received ON received.user_id = own.user_id
        LEFT JOIN pm       ON pm.user_id = own.user_id""")


def percentile_limits(crime_active):
    """The limits a user must reach, under each way of computing the percentile."""
    entrants = crime_active[crime_active["crime_posts"] >= M_ENTRY]
    limits = {"P90 over all crime-active users":
              {m: crime_active[m].quantile(0.90) for m in METRICS}}
    for q in KEY_PERCENTILES_NONZERO:
        limits[f"P{q} over users with a value above 0"] = {
            m: crime_active.loc[crime_active[m] > 0, m].quantile(q / 100) for m in METRICS}
    limits["P90 over all entrants"] = {m: entrants[m].quantile(0.90) for m in METRICS}
    return limits


def add_label_variants(cohort, limits):
    """Add one true/false column per label variant to the cohort table."""
    def reaches(metric, basis):
        # A limit of 0 would make every user a key actor, so the limit is at least 1.
        return cohort[metric] >= max(limits[basis][metric], 1)

    nonzero_90 = f"P{KEY_PERCENTILES_NONZERO[0]} over users with a value above 0"
    entry = cohort["crime_posts"] >= M_ENTRY
    pm_hub = reaches("pm_in_crime", nonzero_90)   # the only PM rule that is kept

    cohort["y_entry"] = entry
    # Reference only: the rule as first written. Its limits are 0, 0 and 1 in practice.
    basis = "P90 over all crime-active users"
    cohort["y_key_p90_all"] = entry & (reaches("crime_threads", basis) | reaches("crime_replies", basis)
                                       | reaches("pm_in_crime", basis))
    for q in KEY_PERCENTILES_NONZERO:
        basis = f"P{q} over users with a value above 0"
        cohort[f"y_key_p{q}_nonzero"] = entry & (reaches("crime_threads", basis)
                                                 | reaches("crime_replies", basis) | pm_hub)
    basis = "P90 over all entrants"
    cohort["y_key_p90_entrants"] = entry & (reaches("crime_threads", basis)
                                            | reaches("crime_replies", basis) | pm_hub)
    provider = entry & (cohort["crime_threads"] >= 1)
    cohort["y_provider"] = provider
    for r in PROVIDER_MIN_REPLIERS:
        cohort[f"y_provider_r{r}"] = provider & (cohort["crime_repliers"] >= r)
    cohort["y_provider_or_pm_hub"] = provider | (entry & pm_hub)
    return cohort


def variant_descriptions():
    """Plain-language rule of every label column, for the report."""
    q0 = KEY_PERCENTILES_NONZERO[0]
    pm = f"PM in-degree >= P{q0} among non-zero"
    rules = {"y_entry": f"at least {M_ENTRY} posts in crime threads",
             "y_key_p90_all": "REFERENCE ONLY (dropped): entry AND (threads OR replies OR PM in-degree "
                              ">= P90 over all crime-active users, at least 1)"}
    for q in KEY_PERCENTILES_NONZERO:
        rules[f"y_key_p{q}_nonzero"] = (f"entry AND (threads OR replies >= P{q} among non-zero, OR {pm})")
    rules["y_key_p90_entrants"] = f"entry AND (threads OR replies >= P90 over all entrants, at least 1, OR {pm})"
    rules["y_provider"] = "entry AND at least 1 crime thread started"
    for r in PROVIDER_MIN_REPLIERS:
        rules[f"y_provider_r{r}"] = f"provider AND at least {r} distinct repliers on own crime threads"
    rules["y_provider_or_pm_hub"] = f"provider OR (entry AND {pm})"
    return rules


def missing_post_rates(con):
    """Share of post ids that are not in the raw file, per run window (dictionary 1.17).

    Post ids are numbered in order, so a gap between two ids is content that existed
    once. Each gap is booked on the date of the post just before it. The RAW file is
    used, so duplicates removed in cleaning are not mistaken for missing posts.
    """
    con.execute(f"""
        CREATE TABLE id_gaps AS
        SELECT epoch_ms(post_date * 1000) AS post_date,
               lead(pid) OVER (ORDER BY pid) - pid - 1 AS gap
        FROM {csv_source(POSTS_CSV, POSTS_COLUMNS)}""")
    rates = {}
    for run_name, run in RUNS.items():
        for window in ["feature", "label"]:
            present, missing = con.execute(f"""
                SELECT count(*), coalesce(sum(gap), 0) FROM id_gaps
                WHERE {in_window('post_date', run[window + '_start'], run[window + '_end'])}""").fetchone()
            rates[(run_name, window)] = 100 * missing / (present + missing)
    return rates


def main():
    args = parse_args("Step 4: cohort and labels")
    out_dir = interim_dir(args.tiers, args.sample)
    out_dir.mkdir(parents=True, exist_ok=True)

    con = connect()
    create_user_tables(con, args.sample)
    create_posts_table(con, args.tiers)
    create_pm_edges(con)

    funnel_rows, limit_rows, share_rows = [], [], []
    cohorts = {}
    for run_name, run in RUNS.items():
        print(f"Run {run_name} ...", flush=True)
        feature_window = in_window("post_date", run["feature_start"], run["feature_end"])
        label_window = in_window("post_date", run["label_start"], run["label_end"])

        # ---- 1 and 2. Crime activity of all users, and the percentile limits -----
        crime_active = crime_activity(con, run)
        limits = percentile_limits(crime_active)
        for basis, values in limits.items():
            limit_rows.append({"run": run_name, "limit computed as": basis,
                               **{METRICS[m]: f"{values[m]:.1f}" for m in METRICS}})
        n_active = len(crime_active)
        share_rows.append({
            "run": run_name, "crime-active users (label window)": n_active,
            f"with >= {M_ENTRY} crime posts (entrants, all users)": int((crime_active["crime_posts"] >= M_ENTRY).sum()),
            "% who started a crime thread": f"{100 * (crime_active['crime_threads'] > 0).mean():.1f}",
            "% with a reply on an own crime thread": f"{100 * (crime_active['crime_replies'] > 0).mean():.1f}",
            "% with a PM from a crime-active peer": f"{100 * (crime_active['pm_in_crime'] > 0).mean():.1f}"})

        # ---- 3. Cohort -----------------------------------------------------------------
        # The posts table starts at the forum start, so "before the cut-off" means the
        # whole observed history [forum start, cut-off).
        con.register("crime_active", crime_active)
        flags = table(con, f"""
            SELECT u.user_id,
                   u.user_id IN (SELECT author_id FROM posts WHERE {feature_window}) AS active_in_features,
                   u.user_id IN (SELECT author_id FROM posts WHERE {label_window})   AS active_in_label,
                   u.user_id IN (SELECT author_id FROM posts WHERE tier = 'crime'
                                 AND {feature_window})                               AS crime_in_features,
                   u.user_id IN (SELECT author_id FROM posts WHERE tier = 'crime'
                                 AND post_date < DATE '{run["cutoff"]}')             AS crime_before_cutoff
            FROM population u""")
        active = flags[flags["active_in_features"]]
        returned = active[active["active_in_label"]]
        cohort = returned[~returned["crime_before_cutoff"]][["user_id"]]
        cohort = cohort.merge(crime_active, on="user_id", how="left").fillna(0)
        for column in ["crime_posts", "crime_threads", "crime_replies", "crime_repliers", "pm_in_crime"]:
            cohort[column] = cohort[column].astype(int)

        # ---- 4. Labels -------------------------------------------------------------------
        cohort = add_label_variants(cohort, limits)
        cohort.insert(1, "run", run_name)
        cohort.to_parquet(out_dir / f"labels_{run_name}.parquet", index=False)
        cohorts[run_name] = cohort

        funnel_rows.append({
            "run": run_name,
            "active in feature window": len(active),
            "not active in label window (churn)": len(active) - len(returned),
            "active in both windows": len(returned),
            "removed: crime post before cut-off": int(returned["crime_before_cutoff"].sum()),
            "COHORT": len(cohort),
            "cohort if only the feature window counted": int((~returned["crime_in_features"]).sum()),
            "extra users removed by 'any time before'": int((returned["crime_before_cutoff"]
                                                             & ~returned["crime_in_features"]).sum()),
            "cohort users with any crime post in label window": int((cohort["crime_posts"] > 0).sum())})

    # ---- Checks ---------------------------------------------------------------------------
    # A c1 entrant has crime posts before the c2 cut-off, so can never be in the c2 cohort.
    c1, c2 = cohorts["c1"], cohorts["c2"]
    c1_entrants_in_c2 = c1.loc[c1["y_entry"], "user_id"].isin(c2["user_id"]).sum()
    assert c1_entrants_in_c2 == 0, c1_entrants_in_c2
    for cohort in cohorts.values():
        assert cohort["user_id"].is_unique
        assert (cohort["y_provider"] <= cohort["y_entry"]).all()   # every provider is an entrant

    # ---- Variants table -------------------------------------------------------------------
    rules = variant_descriptions()
    variant_rows = []
    for column, rule in rules.items():
        row = {"label": column, "rule": rule}
        for run_name, cohort in cohorts.items():
            positives = int(cohort[column].sum())
            entrants = int(cohort["y_entry"].sum())
            row[f"{run_name} positives"] = positives
            row[f"{run_name} % of cohort"] = f"{100 * positives / len(cohort):.2f}"
            row[f"{run_name} % of entrants"] = f"{100 * positives / entrants:.1f}" if entrants else ""
        variant_rows.append(row)

    # ---- Missing posts next to positives -----------------------------------------------------
    rates = missing_post_rates(con)
    side_rows = []
    for run_name, cohort in cohorts.items():
        side_rows.append({"run": run_name, "cohort": len(cohort),
                          "entry %": f"{100 * cohort['y_entry'].mean():.2f}",
                          "provider %": f"{100 * cohort['y_provider'].mean():.2f}",
                          "missing post ids %, feature window": f"{rates[(run_name, 'feature')]:.1f}",
                          "missing post ids %, label window": f"{rates[(run_name, 'label')]:.1f}"})
    overlap = int(c1["user_id"].isin(c2["user_id"]).sum())

    # ---- Report ----------------------------------------------------------------------------------
    windows = pd.DataFrame([{"run": name, "features": f"[{r['feature_start']}, {r['feature_end']})",
                             "cut-off": str(r["cutoff"]), "label": f"[{r['label_start']}, {r['label_end']})"}
                            for name, r in RUNS.items()])
    lines = ["## 4. Cohort and labels", "",
             "Windows (half-open, the end date is not included):", "",
             df_to_markdown(windows), "",
             "### 4.1 From active users to the cohort", "",
             "Cohort = at least 1 post in the feature window, at least 1 post in the label window, and "
             "no post in a crime thread at any time before the cut-off. Staff and id 0 are never included.", "",
             df_to_markdown(pd.DataFrame(funnel_rows).set_index("run").T.reset_index(names="")), "",
             f"- Users in both cohorts: {overlap:,}. A c1 entrant can never be in the c2 cohort "
             f"(checked: {c1_entrants_in_c2}).", "",
             "### 4.2 Crime-active users and percentile limits", "",
             "The percentiles are computed over all users with at least one post in a crime thread in the "
             "label window (veterans included), never over the cohort.", "",
             df_to_markdown(pd.DataFrame(share_rows).set_index("run").T.reset_index(names="")), "",
             "Limits per way of computing the percentile:", "",
             df_to_markdown(pd.DataFrame(limit_rows)), "",
             "A limit of 0 is raised to 1, otherwise every user would qualify.", "",
             "### 4.3 Label variants", "",
             f"Entry = at least {M_ENTRY} posts in crime threads in the label window. 'Provider' = an entrant "
             "who started a crime thread. All counts are cohort users.", "",
             df_to_markdown(pd.DataFrame(variant_rows)), "",
             "### 4.4 Missing posts next to the share of positives", "",
             "Data dictionary 1.17: the cause of the missing posts is unknown, so the rate is shown next "
             "to the label shares of each run.", "",
             df_to_markdown(pd.DataFrame(side_rows)), ""]
    update_report(report_path(args.tiers, args.sample), report_header(args.tiers, args.sample),
                  "04 labels", lines)
    print(pd.DataFrame(variant_rows).drop(columns="rule").to_string(index=False))
    print(f"Done. Labels written to {out_dir}")


if __name__ == "__main__":
    main()
