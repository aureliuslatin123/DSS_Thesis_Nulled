"""Step 12 - Is the primary model more than an activity ranking? (two additions on c2)

Part A - Baselines on c2 (required by the guidelines). Fixed ranking rules without
training, so nothing is fitted and nothing is chosen on c2; a higher value = a higher
risk, as fixed in advance:
  - threads started per month (mean)   beh_mo_threads_mean
  - posts per month (mean)             beh_mo_posts_mean
  - the pre-declared heuristic baselines (06_models.py):
    grey-share slope (beh_mo_grey_share_slope, missing -> 0) and recent volume
    (beh_mo_posts_recent).
They are compared with the primary model (refitted on c1 with its c1 setting, as in 07):
AUPRC, ROC-AUC, precision@50/100, with paired bootstrap differences (the same 1,000
resamples of c2 users as in 07). The c1 value of each rule (whole c1 cohort) is given
for reference.

Part B - EXPLORATORY, POST-HOC (decided after the c2 results were seen). Among the c2
cohort users who started at least one thread in the label window: does the primary
score separate users whose threads include a crime thread from users whose threads do
not? AUPRC with this subgroup's own prevalence, and ROC-AUC. Plus the crime share of the
threads started in the label window by the top 100 vs the other thread starters.
"Thread started" and "crime thread" are counted as in 04c_supply_labels.py; threads
with tier unknown count as not crime, as everywhere else.

Output: results/activity_check.md

Usage (from the project folder):
    python src/12_activity_check.py
"""

import importlib.util
import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from config import RESULTS_DIR, RUNS, SEED, SRC_DIR, interim_dir, set_seeds
from mappings import create_posts_table, in_window
from utils import connect, df_to_markdown, table

_spec = importlib.util.spec_from_file_location("test_c2", SRC_DIR / "07_test_c2.py")
test_c2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(test_c2)

TOP_N = 100
KS = [50, 100]
RULES = {"Threads started per month (mean)": "beh_mo_threads_mean",
         "Posts per month (mean)": "beh_mo_posts_mean",
         "Heuristic (pre-declared): grey-share slope": "beh_mo_grey_share_slope",
         "Heuristic (pre-declared): recent volume": "beh_mo_posts_recent"}


def rule_scores(data, column):
    """The score of a fixed rule. Only the grey-share slope can be missing (fewer than two
    observed months); 06_models.py sets it to 0 (= no change), the same here."""
    values = data[column]
    if column == "beh_mo_grey_share_slope":
        values = values.fillna(0)
    assert values.notna().all(), f"{column} has missing values"
    return values.to_numpy()


def threads_in_label_window(user_ids, run):
    """Threads started in the label window per user: all tiers and crime only."""
    r = RUNS[run]
    con = connect()
    create_posts_table(con, "final")
    con.register("cohort", pd.DataFrame({"user_id": user_ids}))
    counts = table(con, f"""
        SELECT author_id AS user_id, count(*) AS threads_started,
               count(*) FILTER (WHERE tier = 'crime') AS crime_threads
        FROM posts
        WHERE is_first_post AND {in_window('post_date', r['label_start'], r['label_end'])}
              AND author_id IN (SELECT user_id FROM cohort)
        GROUP BY author_id""")
    return counts.set_index("user_id").reindex(user_ids, fill_value=0)


def ci_text(value, draws, digits=3, sign=False):
    low, high = test_c2.interval(draws)
    f = f"{{:{'+' if sign else ''}.{digits}f}}"
    return f"{f.format(value)} ({f.format(low)} to {f.format(high)})"


def main():
    set_seeds()
    settings = json.loads((interim_dir("final") / "supply_final_settings_c1.json").read_text(encoding="utf-8"))
    primary = settings["configurations"][settings["primary model (RQ2, RQ3)"]]
    target = "y_supply"
    c1, c2 = test_c2.load_run("final", "supply", "c1"), test_c2.load_run("final", "supply", "c2")
    primary_scores, _, _ = test_c2.fit_and_score(primary["model"], primary["setting"], primary["columns"],
                                                 c1, c2, target)
    y, y_c1 = c2[target].to_numpy().astype(int), c1[target].to_numpy().astype(int)
    draws = test_c2.bootstrap_draws(len(y))                     # the same resamples as in 07
    tie_breaker = np.random.default_rng(SEED).random(len(y))    # the same tie-breaker as in 07
    primary_name = f"Primary model: {primary['model']} ({primary['features']})"

    # ---- Part A: baselines --------------------------------------------------------------------
    scores = {primary_name: primary_scores, **{name: rule_scores(c2, col) for name, col in RULES.items()}}
    c1_values = {primary_name: (primary["c1 mean AUPRC (nested CV)"], primary["c1 mean ROC-AUC (nested CV)"],
                                "nested CV mean")}
    for name, column in RULES.items():
        values = rule_scores(c1, column)
        c1_values[name] = (average_precision_score(y_c1, values), roc_auc_score(y_c1, values), "whole cohort")

    def precision_draws(s, k):
        return np.array([test_c2.precision_at_k(y[d], s[d], k, tie_breaker[d]) for d in draws])

    rows, differences = [], []
    for name, s in scores.items():
        row = {"ranking": name,
               "AUPRC c2 (95% CI)": ci_text(average_precision_score(y, s),
                                            test_c2.metric_draws(y, s, draws, average_precision_score)),
               "AUPRC / prevalence": f"{average_precision_score(y, s) / y.mean():.2f}",
               "ROC-AUC c2 (95% CI)": ci_text(roc_auc_score(y, s), test_c2.metric_draws(y, s, draws, roc_auc_score))}
        for k in KS:
            row[f"precision@{k} c2 (95% CI)"] = ci_text(test_c2.precision_at_k(y, s, k, tie_breaker),
                                                        precision_draws(s, k))
        row["c1 AUPRC / ROC-AUC (reference)"] = (f"{c1_values[name][0]:.3f} / {c1_values[name][1]:.3f} "
                                                 f"({c1_values[name][2]})")
        rows.append(row)
        if name == primary_name:
            continue
        # Paired: primary minus rule, on the same resampled users.
        row = {"primary model minus": name}
        for label, metric in [("AUPRC", average_precision_score), ("ROC-AUC", roc_auc_score)]:
            point, d = test_c2.paired_difference(y, primary_scores, s, draws, metric)
            low, high = test_c2.interval(d)
            row[f"Delta {label} (95% CI)"] = ci_text(point, d, 4, sign=True)
            row[f"{label}: CI excludes 0"] = "yes" if low > 0 or high < 0 else "no"
        for k in KS:
            d = precision_draws(primary_scores, k) - precision_draws(s, k)
            point = (test_c2.precision_at_k(y, primary_scores, k, tie_breaker)
                     - test_c2.precision_at_k(y, s, k, tie_breaker))
            row[f"Delta precision@{k} (95% CI)"] = ci_text(point, d, 3, sign=True)
        differences.append(row)
        print(f"A: {name} done", flush=True)
    ties = {name: f"{100 * (c2[col] == 0).mean():.1f}" for name, col in RULES.items() if "mean" in col}

    # ---- Part B: exploratory, among users who started a thread in the label window -------------
    threads = threads_in_label_window(c2["user_id"].to_numpy(), "c2")
    assert (threads["crime_threads"].to_numpy() == c2["crime_threads_started"].to_numpy()).all(), \
        "crime-thread counts differ from the labels of 04c"
    starter = threads["threads_started"].to_numpy() > 0
    y_sub, s_sub = y[starter], primary_scores[starter]
    sub_draws = test_c2.bootstrap_draws(len(y_sub))
    rank = np.empty(len(y), dtype=int)
    rank[np.lexsort((tie_breaker, -primary_scores))] = np.arange(1, len(y) + 1)
    in_top = rank <= TOP_N
    subgroup_rows = [{
        "users who started >= 1 thread in the label window": f"{starter.sum():,} of {len(y):,}",
        "of them with >= 1 crime thread (prevalence)": f"{y_sub.sum():,} ({y_sub.mean():.3f})",
        "AUPRC (95% CI)": ci_text(average_precision_score(y_sub, s_sub),
                                  test_c2.metric_draws(y_sub, s_sub, sub_draws, average_precision_score)),
        "AUPRC / prevalence": f"{average_precision_score(y_sub, s_sub) / y_sub.mean():.2f}",
        "ROC-AUC (95% CI)": ci_text(roc_auc_score(y_sub, s_sub),
                                    test_c2.metric_draws(y_sub, s_sub, sub_draws, roc_auc_score))}]
    share_rows = []
    for name, mask in [(f"top {TOP_N}, thread starters", in_top & starter),
                       (f"outside the top {TOP_N}, thread starters", ~in_top & starter)]:
        t = threads[mask]
        share_rows.append({"group": name, "users": f"{int(mask.sum()):,}",
                           "threads started": f"{int(t['threads_started'].sum()):,}",
                           "of which crime": f"{int(t['crime_threads'].sum()):,}",
                           "crime share, pooled (crime threads / threads)":
                               f"{t['crime_threads'].sum() / t['threads_started'].sum():.3f}",
                           "crime share, mean per user": f"{(t['crime_threads'] / t['threads_started']).mean():.3f}",
                           "users with >= 1 crime thread": f"{(t['crime_threads'] > 0).mean():.3f}"})
    starters_in_top = int((in_top & starter).sum())

    lines = ["# Activity check: baselines and thread starters (c2)", "",
             f"Written by `src/12_activity_check.py`. Supply design, final tiers. c2: {len(y):,} users, {y.sum():,} "
             f"starters of a crime thread (prevalence {y.mean():.3f}). Primary model {primary['model']} "
             f"({primary['features']}, setting {primary['setting']}), refitted on all of c1 as in `07_test_c2.py`. "
             f"95% CIs: the same {len(draws):,} bootstrap resamples of c2 users as in 07 (paired).", "",
             "## A. Baselines on c2 (fixed rules, no training)", "",
             "Each rule ranks users by one feature, higher = riskier; the direction was fixed in advance and nothing "
             "is fitted, so no setting is chosen on c2. The two heuristics are the ones pre-declared heuristic "
             "baselines (`06_models.py`). The two single-feature rules were added post hoc, after the c2 run. "
             "Ties are broken at random with the fixed seed of 07 for precision@k; AUPRC and ROC-AUC treat ties "
             "as ties.", "",
             df_to_markdown(pd.DataFrame(rows)), "",
             f"Chance: AUPRC = precision@k = {y.mean():.3f}; ROC-AUC = 0.5. Share of c2 users at value 0 (no "
             "activity of that kind in any observed month): " +
             "; ".join(f"{n.lower()} {v}%" for n, v in ties.items()) + ".", "",
             "### Paired bootstrap: primary model minus each rule", "",
             df_to_markdown(pd.DataFrame(differences)), "",
             "## B. EXPLORATORY, POST-HOC: separating crime from non-crime thread starters", "",
             "Decided after the c2 results were seen; not part of the pre-declared plan. Subgroup: c2 cohort users "
             "who started at least one thread (any tier) in the label window. Question: given that a user starts "
             "threads, does the primary score tell whether one of them is a crime thread? Threads with tier "
             "unknown count as not crime. Bootstrap: 1,000 resamples of the subgroup users (seed of 07).", "",
             df_to_markdown(pd.DataFrame(subgroup_rows)), "",
             f"### Crime share of the threads started in the label window: top {TOP_N} vs other thread starters",
             "",
             f"{starters_in_top} of the top {TOP_N} started at least one thread in the label window.", "",
             df_to_markdown(pd.DataFrame(share_rows)), ""]
    (RESULTS_DIR / "activity_check.md").write_text("\n".join(lines), encoding="utf-8")
    print(pd.DataFrame(rows).iloc[:, :4].to_string(index=False))
    print(pd.DataFrame(subgroup_rows).to_string(index=False))
    print(pd.DataFrame(share_rows).to_string(index=False))
    print("Done. Report: results/activity_check.md")


if __name__ == "__main__":
    main()
