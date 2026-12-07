"""Step 5d - Thread-context NLP features (prefix nlp_ctx_), Phase 4.

The NLP features of step 5b describe what a user WRITES. Most posts are short replies,
so they say little. These features describe the content a user CONSUMES: the opening
posts of the threads the user replies in.

  1. Fit TF-IDF on the opening posts (title + text) of the threads started in the c1
     FEATURE WINDOW (the training period) and freeze it; the same TF-IDF is used for
     every run.
  2. Crime centroid = mean TF-IDF vector of the opening posts of crime-tier threads in
     that window; "other" centroid = the same for benign- and grey-tier threads.
  3. For each cohort user and feature month: the distinct threads the user replied in
     that month (posts that are not opening posts). Their opening-post vectors are
     averaged and scaled to length 1; then the cosine similarity to the crime centroid
     (ctx_crime_sim) and that similarity minus the similarity to the other centroid
     (ctx_crime_contrast). A month without replies is missing (NaN), not zero.
  4. Features: mean, change and slope of both monthly values.

Leakage: a reply in the feature window can only be in a thread whose opening post was
written earlier, so every text used lies before the cut-off (checked). Thread tiers
enter only through the centroids of the c1 feature window, never a user's label.

Usage (from the project folder):
    python src/05d_features_thread_context.py --tiers final      # supply design, run c1
"""

import numpy as np
import pandas as pd
import sklearn
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer

from config import (DESIGNS, FEATURE_MONTHS, POSTS_PARQUET, RUNS, TFIDF_MAX_FEATURES, TFIDF_MIN_DF,
                    interim_dir, report_path)
from mappings import in_window
from trajectories import trajectory
from unit_vectors import unit_centroid, unit_rows
from utils import connect, df_to_markdown, parse_args, report_header, table, update_report

FIT_RUN = "c1"   # TF-IDF and centroids always come from the training period


def main():
    args = parse_args("Step 5d: thread-context NLP features", choose_run=True)
    run, fit_run = RUNS[args.run], RUNS[FIT_RUN]
    cutoff = pd.Timestamp(run["cutoff"])
    data_dir = interim_dir(args.tiers, args.sample)
    setting = DESIGNS[args.design]
    tiers_path = interim_dir(args.tiers) / "thread_tiers.parquet"
    labels = pd.read_parquet(data_dir / f"{setting['labels']}_{args.run}.parquet")     # the cohort of this run
    user_ids = np.sort(labels["user_id"].to_numpy())
    con = connect()

    # ---- 1. Opening posts of all threads, with tier and date -----------------------------
    openings = table(con, f"""
        SELECT p.topic_id, p.post_date, t.tier,
               coalesce(p.title, '') || ' ' || coalesce(p.text, '') AS document
        FROM read_parquet('{POSTS_PARQUET.as_posix()}') p
        JOIN read_parquet('{tiers_path.as_posix()}') t ON t.topic_id = p.topic_id
        WHERE p.is_first_post""")
    in_fit_window = ((openings["post_date"] >= pd.Timestamp(fit_run["feature_start"]))
                     & (openings["post_date"] < pd.Timestamp(fit_run["feature_end"]))).to_numpy()
    vectorizer = TfidfVectorizer(lowercase=True, stop_words="english", sublinear_tf=True,
                                 min_df=TFIDF_MIN_DF, max_features=TFIDF_MAX_FEATURES, dtype=np.float32)
    vectorizer.fit(openings.loc[in_fit_window, "document"])     # fitted on the c1 window only, then frozen

    # ---- 2. Centroids from the opening posts of the c1 feature window ------------------------
    fit_vectors = vectorizer.transform(openings.loc[in_fit_window, "document"])
    fit_tiers = openings.loc[in_fit_window, "tier"].to_numpy()
    crime_centroid = unit_centroid(fit_vectors[fit_tiers == "crime"])
    other_centroid = unit_centroid(fit_vectors[np.isin(fit_tiers, ["benign", "grey"])])

    # ---- 3. Threads each cohort user replied in, per feature month ----------------------------
    con.register("cohort", pd.DataFrame({"user_id": user_ids}))
    window = in_window("p.post_date", run["feature_start"], run["feature_end"])
    replied = table(con, f"""
        SELECT DISTINCT p.author_id AS user_id, date_trunc('month', p.post_date)::DATE AS month, p.topic_id
        FROM read_parquet('{POSTS_PARQUET.as_posix()}') p
        WHERE NOT p.is_first_post AND {window} AND p.author_id IN (SELECT user_id FROM cohort)""")
    thread_row = pd.Series(np.arange(len(openings)), index=openings["topic_id"])
    replied = replied[replied["topic_id"].isin(thread_row.index)]       # threads without an opening post are left out
    # Leakage rule: every opening post used was written before the cut-off.
    assert openings.set_index("topic_id").loc[replied["topic_id"].unique(), "post_date"].max() < cutoff

    months = pd.date_range(run["feature_start"], periods=FEATURE_MONTHS, freq="MS")
    assert months[-1] + pd.offsets.MonthBegin(1) == cutoff                         # leakage rule
    user_months = replied[["user_id", "month"]].drop_duplicates().reset_index(drop=True)
    user_month_row = pd.Series(np.arange(len(user_months)),
                               index=pd.MultiIndex.from_frame(user_months))
    rows = user_month_row.loc[pd.MultiIndex.from_frame(replied[["user_id", "month"]])].to_numpy()
    # Incidence matrix: user-month x thread. Multiplying it with the opening-post vectors
    # sums the vectors of the threads a user replied in that month.
    used_threads = replied["topic_id"].unique()
    thread_vectors = vectorizer.transform(openings.set_index("topic_id").loc[used_threads, "document"])
    column_of_thread = pd.Series(np.arange(len(used_threads)), index=used_threads)
    incidence = sparse.csr_matrix((np.ones(len(replied), dtype=np.float32),
                                   (rows, column_of_thread.loc[replied["topic_id"]].to_numpy())),
                                  shape=(len(user_months), len(used_threads)))
    context = unit_rows(incidence @ thread_vectors)          # mean direction of the opening posts
    has_words = np.asarray(abs(context).sum(axis=1)).ravel() > 0
    user_months["ctx_crime_sim"] = context @ crime_centroid
    user_months["ctx_crime_contrast"] = user_months["ctx_crime_sim"] - context @ other_centroid
    user_months.loc[~has_words, ["ctx_crime_sim", "ctx_crime_contrast"]] = np.nan

    # ---- 4. Trajectory features ------------------------------------------------------------
    row_of_user = pd.Series(np.arange(len(user_ids)), index=user_ids)
    column_of_month = pd.Series(np.arange(FEATURE_MONTHS), index=months)
    grid_rows = row_of_user.loc[user_months["user_id"]].to_numpy()
    grid_columns = column_of_month.loc[pd.to_datetime(user_months["month"])].to_numpy()
    features = pd.DataFrame({"user_id": user_ids, "run": args.run})
    for name in ["ctx_crime_sim", "ctx_crime_contrast"]:
        values = np.full((len(user_ids), FEATURE_MONTHS), np.nan)   # NaN = month without replies
        values[grid_rows, grid_columns] = user_months[name].to_numpy()
        mean, change, slope = trajectory(values)
        features[f"nlp_{name}_mean"] = mean
        features[f"nlp_{name}_change"] = change
        features[f"nlp_{name}_slope"] = slope
    features["meta_last_feature_month_ctx"] = months[-1]
    out_path = data_dir / f"{setting['prefix']}features_ctx_{args.run}.parquet"
    features.to_parquet(out_path, index=False)

    # ---- Report -------------------------------------------------------------------------------
    words = vectorizer.get_feature_names_out()
    difference = crime_centroid - other_centroid
    feature_columns = [c for c in features.columns if c.startswith("nlp_")]
    availability = pd.DataFrame([{"feature": c, "users with a value %": f"{100 * features[c].notna().mean():.1f}",
                                  "mean": f"{features[c].mean():.4f}"} for c in feature_columns])
    lines = [f"## 5d. Thread-context NLP features (run {args.run})", "",
             f"TF-IDF fitted on the {int(in_fit_window.sum()):,} opening posts (title + text) of threads started in "
             f"the c1 feature window, then frozen ({len(words):,} words; scikit-learn {sklearn.__version__}). Crime "
             f"centroid: {int((fit_tiers == 'crime').sum()):,} crime-tier opening posts; other centroid: "
             f"{int(np.isin(fit_tiers, ['benign', 'grey']).sum()):,} benign and grey ones.", "",
             f"- Per cohort user and month: the opening posts of the threads the user replied in "
             f"({len(replied):,} user-month-thread rows, {len(user_months):,} user-months), averaged; cosine "
             f"similarity to the crime centroid and contrast with the other centroid.",
             "- Every opening post used was written before the cut-off (checked).", "",
             f"Words most typical of crime opening posts: {', '.join(words[np.argsort(-difference)[:20]])}.", "",
             df_to_markdown(availability), ""]
    update_report(report_path(args.tiers, args.sample, args.design),
                  report_header(args.tiers, args.sample, args.design), f"05d thread context {args.run}", lines)
    print(f"Done. {len(user_ids):,} users x {len(feature_columns)} thread-context features written to {out_path}")


if __name__ == "__main__":
    main()
