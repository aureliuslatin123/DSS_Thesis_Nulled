"""Step 9 - Robustness: users banned at the dump date, and the manual check (Phase 6).

1. Bans. Ban dates are unknown: a user banned on 6 May 2016 (`snap_g_title = 'Banned'`,
   data dictionary) may have been banned during the label window and so could not start
   a crime thread, which would make a "stays low" label wrong. The primary model is
   rerun without banned users: refitted on c1 without them and scored on c2 without
   them, with the same c1 setting. Ban status is only used to select users, never as a
   feature.
2. Manual check (reduced, as agreed: 20 starters and 20 non-starters on c2). Ten users
   each from true positives, false negatives, false positives and true negatives of the
   primary model at the c1 threshold (random, fixed seed); non-starters only from users
   who started at least one thread in the label window. For each user an activity
   summary without user names: feature-window activity, and the threads started in the
   label window with title, subforum and LLM label. The checker judges whether the label
   (started a crime thread or not) looks right.
   data/interim/final/manual_check_c2.csv      the 40 users (contains thread titles: not committed)
   data/interim/final/manual_check_c2_key.csv  check_id -> user_id (not for the checker)

Output: results/robustness.md (counts only).

Usage (from the project folder):
    python src/09_robustness.py
"""

import importlib.util
import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from config import (DATA_END, FORUM_START, LABEL_TEXT_MAX_CHARS, POSTS_PARQUET, RESULTS_DIR, RUNS, SEED, SRC_DIR,
                    USERS_PARQUET, interim_dir, set_seeds)
from label_text import prepare_label_text
from mappings import in_window
from utils import connect, df_to_markdown, spreadsheet_safe, table

PER_GROUP = 10            # users per cell of the confusion matrix in the manual check
TITLE_CHARS = 120         # thread titles are cut here in the check file
THREADS_SHOWN = 3         # threads per user shown in the check file

_spec = importlib.util.spec_from_file_location("test_c2", SRC_DIR / "07_test_c2.py")
test_c2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(test_c2)


def summarise_threads(threads):
    """'title [subforum; label]' for up to THREADS_SHOWN threads, separated by ' || '."""
    parts = [f"{spreadsheet_safe(prepare_label_text(t.title, TITLE_CHARS))} [{t.subforum}; {t.label}]"
             for t in threads.head(THREADS_SHOWN).itertuples()]
    return " || ".join(parts)


def main():
    set_seeds()
    settings = json.loads((interim_dir("final") / "supply_final_settings_c1.json").read_text(encoding="utf-8"))
    primary = settings["configurations"][settings["primary model (RQ2, RQ3)"]]
    columns, target = primary["columns"], "y_supply"
    c1, c2 = test_c2.load_run("final", "supply", "c1"), test_c2.load_run("final", "supply", "c2")
    users = pd.read_parquet(USERS_PARQUET, columns=["member_id", "snap_g_title"])
    banned = set(users.loc[users["snap_g_title"] == "Banned", "member_id"])

    # ---- 1. Without banned users ---------------------------------------------------------
    rows = []
    for name, keep_c1, keep_c2 in [("all users (main result)", None, None),
                                   ("without users banned at the dump date", ~c1["user_id"].isin(banned),
                                    ~c2["user_id"].isin(banned))]:
        train = c1 if keep_c1 is None else c1[keep_c1].reset_index(drop=True)
        test = c2 if keep_c2 is None else c2[keep_c2].reset_index(drop=True)
        scores, _, _ = test_c2.fit_and_score(primary["model"], primary["setting"], columns, train, test, target)
        y = test[target].to_numpy().astype(int)
        draws = test_c2.bootstrap_draws(len(y))
        rows.append({"users": name, "c1 users": f"{len(train):,}", "c2 users": f"{len(test):,}",
                     "c2 positives": int(y.sum()), "c2 prevalence": f"{y.mean():.3f}",
                     "AUPRC c2 (95% CI)": test_c2.with_ci(average_precision_score(y, scores),
                                                          test_c2.metric_draws(y, scores, draws, average_precision_score)),
                     "AUPRC / prevalence": f"{average_precision_score(y, scores) / y.mean():.2f}",
                     "ROC-AUC c2 (95% CI)": test_c2.with_ci(roc_auc_score(y, scores),
                                                            test_c2.metric_draws(y, scores, draws, roc_auc_score))})
    ban_share = pd.DataFrame([{"run": run, "group": group,
                               "users": f"{int(mask.sum()):,}",
                               "banned at the dump date %": f"{100 * data.loc[mask, 'user_id'].isin(banned).mean():.1f}"}
                              for run, data in [("c1", c1), ("c2", c2)]
                              for group, mask in [("starters (y = 1)", data[target]), ("non-starters (y = 0)", ~data[target])]])
    print(pd.DataFrame(rows).to_string(index=False))

    # ---- 2. Manual check: 10 users per confusion-matrix cell on c2 -----------------------------
    scores, threshold, _ = test_c2.fit_and_score(primary["model"], primary["setting"], columns, c1, c2, target)
    c2 = c2.assign(score=scores, predicted=scores >= threshold)
    c2["cell"] = np.select([c2[target] & c2["predicted"], c2[target] & ~c2["predicted"],
                            ~c2[target] & c2["predicted"]],
                           ["true positive", "false negative", "false positive"], "true negative")
    run = RUNS["c2"]
    con = connect()
    # A non-starter's label can only be wrong when the user started a thread in the label
    # window that is not labelled crime, so non-starters are drawn from those users.
    con.register("c2_users", c2[["user_id"]])
    thread_counts = table(con, f"""
        SELECT author_id AS user_id, count(*) AS n FROM read_parquet('{POSTS_PARQUET.as_posix()}')
        WHERE is_first_post AND {in_window('post_date', run['label_start'], run['label_end'])}
          AND author_id IN (SELECT user_id FROM c2_users)
        GROUP BY author_id""")
    started_any = c2["user_id"].isin(thread_counts["user_id"]).to_numpy()
    rng = np.random.default_rng(SEED)
    pools = {"true positive": c2["cell"] == "true positive", "false negative": c2["cell"] == "false negative",
             "false positive": (c2["cell"] == "false positive") & started_any,
             "true negative": (c2["cell"] == "true negative") & started_any}
    picked = pd.concat([c2[pool].iloc[rng.choice(pool.sum(), PER_GROUP, replace=False)] for pool in pools.values()])
    picked = picked.iloc[rng.permutation(len(picked))].reset_index(drop=True)   # mixed order for the checker
    picked.insert(0, "check_id", np.arange(1, len(picked) + 1))
    pool_sizes = ", ".join(f"{cell} {int(pool.sum()):,}" for cell, pool in pools.items())
    con.register("picked", picked[["check_id", "user_id"]])
    tiers_path = interim_dir("final") / "thread_tiers.parquet"
    posts = f"""read_parquet('{POSTS_PARQUET.as_posix()}') p JOIN read_parquet('{tiers_path.as_posix()}') t
                ON t.topic_id = p.topic_id"""
    feature_window = in_window("p.post_date", run["feature_start"], run["feature_end"])
    label_window = in_window("p.post_date", run["label_start"], run["label_end"])
    activity = table(con, f"""
        SELECT k.check_id,
               count(*) FILTER (WHERE {feature_window})                                  AS posts_feature_window,
               count(*) FILTER (WHERE {feature_window} AND t.tier = 'crime')             AS crime_posts_feature_window,
               count(*) FILTER (WHERE {feature_window} AND p.is_first_post)              AS threads_started_feature_window,
               count(DISTINCT trim(p.subforum_name)) FILTER (WHERE {feature_window})     AS subforums_feature_window,
               count(*) FILTER (WHERE {label_window})                                    AS posts_label_window,
               count(*) FILTER (WHERE {label_window} AND t.tier = 'crime')               AS crime_posts_label_window,
               count(*) FILTER (WHERE {label_window} AND p.is_first_post)                AS threads_started_label_window,
               count(*) FILTER (WHERE {label_window} AND p.is_first_post AND t.tier = 'crime') AS crime_threads_started_label_window
        FROM picked k JOIN {posts} ON p.author_id = k.user_id
        WHERE {in_window('p.post_date', FORUM_START, DATA_END)}
        GROUP BY k.check_id""")
    started = table(con, f"""
        SELECT k.check_id, p.post_date, p.title, trim(p.subforum_name) AS subforum,
               coalesce(t.label, t.tier) AS label, t.tier
        FROM picked k JOIN {posts} ON p.author_id = k.user_id
        WHERE p.is_first_post AND {label_window}
        ORDER BY k.check_id, (t.tier = 'crime') DESC, p.post_date""")
    top_subforums = table(con, f"""
        SELECT check_id, string_agg(subforum || ' (' || n || ')', ', ' ORDER BY n DESC) AS top_subforums
        FROM (SELECT k.check_id, trim(p.subforum_name) AS subforum, count(*) AS n,
                     row_number() OVER (PARTITION BY k.check_id ORDER BY count(*) DESC) AS r
              FROM picked k JOIN {posts} ON p.author_id = k.user_id
              WHERE {feature_window} GROUP BY k.check_id, trim(p.subforum_name))
        WHERE r <= 3 GROUP BY check_id""")

    sheet = picked[["check_id", "cell", target, "predicted", "score", "beh_tenure_days", "crime_replies_before"]].rename(
        columns={target: "label: started a crime thread", "predicted": "model: predicted to start",
                 "score": "model score", "beh_tenure_days": "tenure at cut-off (days)",
                 "crime_replies_before": "crime-thread posts before the cut-off (all time)"})
    sheet["model score"] = sheet["model score"].round(3)
    sheet = sheet.merge(activity, on="check_id", how="left").merge(top_subforums, on="check_id", how="left")
    sheet["threads started in the label window (crime first)"] = sheet["check_id"].map(
        {check_id: summarise_threads(group) for check_id, group in started.groupby("check_id")}).fillna("")
    sheet["CHECK: label looks right? (yes / no / unsure)"] = ""
    sheet["CHECK: comment"] = ""
    out_dir = interim_dir("final")
    sheet.to_csv(out_dir / "manual_check_c2.csv", index=False, encoding="utf-8-sig")
    picked[["check_id", "user_id", "cell"]].to_csv(out_dir / "manual_check_c2_key.csv", index=False)

    lines = ["# Robustness (Step 9)", "",
             "Written by `src/09_robustness.py`. Primary model with its c1 setting, as in `07_test_c2.py`.", "",
             "## Without users banned at the dump date", "",
             "Banned = `snap_g_title = 'Banned'` on 6 May 2016 (the ban date is unknown). Banned users are left out "
             "of both the c1 training data and the c2 test data; ban status is never a feature.", "",
             df_to_markdown(pd.DataFrame(rows)), "",
             "Share of banned users per group:", "", df_to_markdown(ban_share), "",
             "## Manual check (reduced to 40 users)", "",
             f"{PER_GROUP} users from each cell of the c2 confusion matrix of the primary model (threshold {threshold:.3f} "
             f"from c1): true positives, false negatives, false positives, true negatives; random with seed {SEED}, "
             "in mixed order. Non-starters (false positives, true negatives) are drawn only from users who started "
             "at least one thread in the label window: only then can 'did not start a crime thread' be wrong "
             f"(pool sizes: {pool_sizes}). File: `data/interim/final/manual_check_c2.csv` (not committed: thread titles). "
             "No user names; the key to user ids is a separate file.", "",
             "For each user: activity in the feature window (posts, crime-thread posts, threads started, "
             "subforums, top 3 subforums), activity in the label window, and up to "
             f"{THREADS_SHOWN} threads the user started in the label window (title cut at {TITLE_CHARS} characters, "
             "masked as for the LLM; subforum; LLM label). Fill in the two CHECK columns: does 'started a crime "
             "thread' look right from these threads? The 'cell' column shows the model's result; judge the label, "
             "not the model.", ""]
    (RESULTS_DIR / "robustness.md").write_text("\n".join(lines), encoding="utf-8")
    print(sheet["cell"].value_counts().to_string())
    print("Done. Report: results/robustness.md; check file: data/interim/final/manual_check_c2.csv")


if __name__ == "__main__":
    main()
