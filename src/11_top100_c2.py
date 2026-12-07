"""Step 11 - The 100 highest-scored c2 users of the primary model (descriptive, RQ3).

The primary model is refitted on all of c1 with its c1 setting, exactly as in
07_test_c2.py, and scores c2. Nothing is tuned or changed here: this script only
describes the ranking that 07 already evaluated.

  1. Export of the top 100 (data/interim/final/top100_c2.csv, git-ignored): a
     pseudonymous id, rank, score, the actual outcome (started a crime thread; one with
     >= 3 repliers), tenure, posts and threads started in the feature window, and the
     three largest positive SHAP contributions with readable labels. No user ids, user
     names or text. The key pseudonym -> user_id is a separate file
     (top100_c2_key.csv), as in the manual check.
  2. Report (results/top100_summary.md): precision at 10, 25, 50, 100; mean feature
     values of the top 100 vs all other c2 users; three anonymised example users:
       - true positive  = the highest-ranked starter in the top 100;
       - false positive = the highest-ranked non-starter in the top 100;
       - missed starter = the starter outside the top 100 with the median rank among
         those starters (a typical miss, not an extreme one).
Ranking ties are broken as in 07 (random tie-breaker with the fixed seed), so the
precision@50/100 here equals the value in results/test_c2.md.

SHAP: for a linear model with independent features, SHAP = coefficient x (standardised
value - background mean), in log-odds; same formula and background as in 07.

Usage (from the project folder):
    python src/11_top100_c2.py
"""

import importlib.util
import json

import numpy as np
import pandas as pd
import shap

from config import RESULTS_DIR, RUNS, SEED, SRC_DIR, interim_dir, set_seeds
from feature_labels import load_labels, readable
from utils import df_to_markdown

_spec = importlib.util.spec_from_file_location("test_c2", SRC_DIR / "07_test_c2.py")
test_c2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(test_c2)

TOP_N = 100
PRECISION_KS = [10, 25, 50, 100]
N_COMPARE = 12          # features compared top 100 vs rest: the 12 with the largest mean |SHAP|


def feature_window_activity(user_ids, run):
    """Posts and threads started per user in the feature window [feature_start, cut-off)."""
    timelines = pd.read_parquet(interim_dir("final") / "timelines.parquet",
                                columns=["user_id", "month", "n_posts", "n_threads"])
    r = RUNS[run]
    in_window = (timelines["month"] >= r["feature_start"]) & (timelines["month"] < r["feature_end"])
    totals = timelines[in_window & timelines["user_id"].isin(user_ids)].groupby("user_id")[["n_posts", "n_threads"]].sum()
    return totals.reindex(user_ids, fill_value=0)


def shap_values_of(model, columns, c1, c2):
    """SHAP values on c2 (log-odds), one column per model input, incl. missing-value flags."""
    imputer, scaler, regression = (model.named_steps[name] for name in
                                   ["simpleimputer", "standardscaler", "logisticregression"])
    names_out = list(columns) + [f"missing: {columns[i]}" for i in imputer.indicator_.features_]
    X_c1 = scaler.transform(imputer.transform(c1[columns]))
    X_c2 = scaler.transform(imputer.transform(c2[columns]))
    # Same background as 07: shap's Independent masker draws 1,000 c1 rows (its own fixed
    # seed); for a linear model only their mean matters.
    background_mean = shap.maskers.Independent(X_c1, max_samples=1000).data.mean(axis=0)
    return pd.DataFrame((X_c2 - background_mean) * regression.coef_[0], columns=names_out)


def top_positive(shap_row, labels, n=3):
    """The n largest positive contributions as 'label (+0.12)'; fewer if fewer are positive."""
    positive = shap_row[shap_row > 0].sort_values(ascending=False).head(n)
    return [f"{readable(name, labels)} ({value:+.2f})" for name, value in positive.items()]


def scale(name):
    """The scale a feature is stored on (05, 05b-d): the values in the report are these
    stored values, not raw counts."""
    if name.endswith(("_pagerank", "_betweenness")):
        return "percentile rank"
    if any(part in name for part in ["share", "_sim_", "_contrast_"]) or name.startswith("beh_tt_days"):
        return "as is"
    if name in ["beh_tenure_days", "beh_recency_months"]:
        return "as is"
    return "log(1 + count)"


def contribution(name, shap_value, data_row, labels):
    """'label = stored value [scale] (SHAP)'; a missing-value flag is shown without a value."""
    if name.startswith("missing: "):
        return f"{readable(name, labels)} ({shap_value:+.2f})"
    value = data_row[name]
    shown = "missing" if pd.isna(value) else (f"{value:,.0f}" if abs(value) >= 10 else f"{value:.2f}")
    note = "" if scale(name) == "as is" else f" [{scale(name)}]"
    return f"{readable(name, labels)} = {shown}{note} ({shap_value:+.2f})"


def example(kind, row, shap_row, data_row, labels):
    """A short anonymised SHAP explanation of one user, for the thesis."""
    largest = shap_row.sort_values(ascending=False)
    up = [contribution(n, v, data_row, labels) for n, v in largest.head(3).items() if v > 0]
    down = [contribution(n, v, data_row, labels) for n, v in largest.tail(2)[::-1].items() if v < 0]
    outcome = ("started a crime thread" + (" with >= 3 repliers" if row["r3"] else " (< 3 repliers)")
               if row["started"] else "did not start a crime thread")
    return [f"### {kind}", "",
            f"Rank {row['rank']:,} of {row['n']:,}, score {row['score']:.3f}; tenure {row['tenure']:.0f} days; "
            f"{row['posts']:,} posts and {row['threads']:,} threads started in the "
            f"feature window; outcome: {outcome}.", "",
            "- Pushed the score up most: " + ("; ".join(up) if up else "none"),
            "- Pushed the score down most: " + ("; ".join(down) if down else "none"), ""]


def main():
    set_seeds()
    settings = json.loads((interim_dir("final") / "supply_final_settings_c1.json").read_text(encoding="utf-8"))
    primary = settings["configurations"][settings["primary model (RQ2, RQ3)"]]
    columns, target = primary["columns"], "y_supply"
    c1, c2 = test_c2.load_run("final", "supply", "c1"), test_c2.load_run("final", "supply", "c2")
    scores, _, model = test_c2.fit_and_score(primary["model"], primary["setting"], columns, c1, c2, target)
    saved = pd.read_parquet(interim_dir("final") / "supply_test_scores_c2.parquet")
    saved_scores = saved.set_index("user_id").loc[c2["user_id"], f"{primary['model']} | {primary['features']}"]
    assert np.allclose(scores, saved_scores.to_numpy()), "scores differ from the ones evaluated in 07"

    # Ranking with the same tie-breaker as precision@k in 07.
    tie_breaker = np.random.default_rng(SEED).random(len(c2))
    order = np.lexsort((tie_breaker, -scores))
    rank = np.empty(len(c2), dtype=int)
    rank[order] = np.arange(1, len(c2) + 1)
    y, y_r3 = c2[target].to_numpy().astype(int), c2["y_supply_r3"].to_numpy().astype(int)
    activity = feature_window_activity(c2["user_id"], "c2")
    shap_frame = shap_values_of(model, columns, c1, c2)
    labels = load_labels()

    # ---- 1. Export of the top 100 (pseudonymous) ---------------------------------------------
    top = order[:TOP_N]
    pseudonyms = np.random.default_rng(SEED + 11).choice(np.arange(10000, 100000), size=TOP_N, replace=False)
    export = pd.DataFrame({
        "pseudonym": [f"U{p}" for p in pseudonyms], "rank": rank[top], "risk score": scores[top].round(4),
        "started a crime thread": np.where(y[top] == 1, "yes", "no"),
        "crime thread with >= 3 repliers": np.where(y_r3[top] == 1, "yes", "no"),
        "tenure (days)": c2["beh_tenure_days"].to_numpy()[top].round().astype(int),
        "posts in feature window": activity["n_posts"].to_numpy()[top],
        "threads started in feature window": activity["n_threads"].to_numpy()[top]})
    for i in range(3):
        export[f"SHAP contribution {i + 1}"] = [(top_positive(shap_frame.iloc[j], labels) + ["", "", ""])[i] for j in top]
    out_dir = interim_dir("final")
    export.to_csv(out_dir / "top100_c2.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame({"pseudonym": export["pseudonym"], "user_id": c2["user_id"].to_numpy()[top]}).to_csv(
        out_dir / "top100_c2_key.csv", index=False)

    # ---- 2a. Precision at k ----------------------------------------------------------------
    precision_rows = [{"k": k, "starters in top k": int(y[order[:k]].sum()), "precision@k": f"{y[order[:k]].mean():.3f}",
                       "starters with >= 3 repliers in top k": int(y_r3[order[:k]].sum()),
                       "precision@k (>= 3 repliers)": f"{y_r3[order[:k]].mean():.3f}"} for k in PRECISION_KS]

    # ---- 2b. Top 100 vs all other c2 users -------------------------------------------------
    in_top = rank <= TOP_N
    descriptive = pd.DataFrame({"tenure (days)": c2["beh_tenure_days"].to_numpy(),
                                "posts in feature window": activity["n_posts"].to_numpy(),
                                "threads started in feature window": activity["n_threads"].to_numpy(),
                                "replies in crime threads before the cut-off": c2["crime_replies_before"].to_numpy(),
                                "started a crime thread (label window)": y,
                                "crime thread with >= 3 repliers (label window)": y_r3})
    # Tenure is already in the descriptive rows, so it is skipped among the features.
    main_features = [f for f in shap_frame.abs().mean().sort_values(ascending=False).index
                     if not f.startswith("missing") and f != "beh_tenure_days"][:N_COMPARE]
    compare_rows = []
    for name, shown_scale, values in ([(n, "plain", v) for n, v in descriptive.items()]
                                      + [(readable(f, labels), scale(f), c2[f].to_numpy()) for f in main_features]):
        values = pd.Series(values, dtype=float)
        compare_rows.append({"variable": name, "scale": shown_scale, f"mean, top {TOP_N}": f"{values[in_top].mean():,.3f}",
                             "mean, all other c2 users": f"{values[~in_top].mean():,.3f}",
                             f"missing, top {TOP_N}": int(values[in_top].isna().sum()),
                             "missing, others": f"{int(values[~in_top].isna().sum()):,}"})

    # ---- 2c. Three anonymised examples ---------------------------------------------------------
    def info(i):
        return {"rank": rank[i], "n": len(c2), "score": scores[i], "started": y[i], "r3": y_r3[i],
                "tenure": c2["beh_tenure_days"].iloc[i], "posts": int(activity["n_posts"].iloc[i]),
                "threads": int(activity["n_threads"].iloc[i])}
    true_positive = next(i for i in top if y[i] == 1)
    false_positive = next(i for i in top if y[i] == 0)
    missed = [i for i in order[TOP_N:] if y[i] == 1]
    missed_typical = missed[len(missed) // 2]
    examples = []
    for kind, i in [("Example A: true positive (highest-ranked starter in the top 100)", true_positive),
                    ("Example B: false positive (highest-ranked non-starter in the top 100)", false_positive),
                    (f"Example C: missed starter (median rank among the {len(missed)} starters outside the top 100)",
                     missed_typical)]:
        examples += example(kind, info(i), shap_frame.iloc[i], c2.iloc[i], labels)

    lines = ["# Top 100 of the c2 ranking, primary model (descriptive, RQ3)", "",
             f"Written by `src/11_top100_c2.py`. Primary model {primary['model']} ({primary['features']}, setting "
             f"{primary['setting']}), refitted on all of c1 as in `07_test_c2.py`; the scores equal the ones evaluated "
             f"there (checked). c2: {len(c2):,} users, {y.sum():,} starters (prevalence {y.mean():.3f}; chance "
             f"precision@k = {y.mean():.3f}), {y_r3.sum():,} with >= 3 repliers ({y_r3.mean():.3f}). Nothing here "
             "changes the model, setting or threshold.", "",
             "The user-level export is `data/interim/final/top100_c2.csv` (not committed): pseudonymous id, rank, "
             "score, outcome, tenure, activity in the feature window and the three largest positive SHAP "
             "contributions. It has no user ids or names; the key is a separate file.", "",
             "## Precision at k", "", df_to_markdown(pd.DataFrame(precision_rows)), "",
             f"## Top {TOP_N} vs all other c2 users (means)", "",
             "The first rows are plain counts (tenure in days; the last two rows are the outcome, so their mean is "
             f"a share). The model features below them are the {N_COMPARE} with the largest mean |SHAP| on c2 "
             "(missing-value flags and tenure left out), on the scale they are stored on before standardising: "
             "log(1 + count) for volumes (mean, change and slope of the monthly or weekly log counts), percentile "
             "rank for PageRank and betweenness, smoothed shares (n + 1) / (N + 2), and cosine similarities. "
             "Missing values are left out of the means and counted.", "",
             df_to_markdown(pd.DataFrame(compare_rows)), "",
             "## Three anonymised example users", "",
             "SHAP values are in log-odds of the model; positive = towards \"starter\". Ranks and rounded values only; "
             "no ids, names or text. Feature values are the stored values before standardising; the scale is in "
             "brackets where it is not the plain value. Posts and threads in the first sentence are plain counts.",
             ""] + examples
    (RESULTS_DIR / "top100_summary.md").write_text("\n".join(lines), encoding="utf-8")
    print(pd.DataFrame(precision_rows).to_string(index=False))
    print("Done. Report: results/top100_summary.md; export: data/interim/final/top100_c2.csv")


if __name__ == "__main__":
    main()
