"""Step 5b - Light NLP features (prefix nlp_).

Idea: does a user's own text look more and more like the text in crime threads?

  1. Fit TF-IDF on all posts of the c1 FEATURE WINDOW (the training period) and freeze
     it. The same fitted TF-IDF is used for every run, also for c2 later.
  2. Crime centroid = mean TF-IDF vector of the posts in crime-tier threads in that
     window. "Other" centroid = the same for posts in benign- and grey-tier threads.
  3. For each cohort user and feature month: join the user's posts of that month into
     one text and measure its cosine similarity to the crime centroid, and the
     difference between its similarity to the crime and to the other centroid.
     A month without usable text is missing (NaN), not zero.
  4. Features: mean, change and slope of both monthly values.

Cohort users have no post in a crime thread before the cut-off, so the centroid never
contains their own text.

Usage (from the project folder):
    python src/05b_features_nlp.py --tiers provisional
    python src/05b_features_nlp.py --tiers provisional --sample 0.3   # quick test
"""

import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer

from config import (DESIGNS, FEATURE_MONTHS, POSTS_PARQUET, RUNS, TFIDF_MAX_FEATURES, TFIDF_MIN_DF,
                    interim_dir, report_path)
from mappings import in_window
from trajectories import trajectory
from unit_vectors import unit_centroid
from utils import connect, df_to_markdown, parse_args, report_header, table, update_report

FIT_RUN = "c1"   # TF-IDF and centroids always come from the training period


def main():
    args = parse_args("Step 5b: light NLP features", choose_run=True)
    run, fit_run = RUNS[args.run], RUNS[FIT_RUN]
    data_dir = interim_dir(args.tiers, args.sample)
    tiers_path = interim_dir(args.tiers) / "thread_tiers.parquet"
    setting = DESIGNS[args.design]
    labels = pd.read_parquet(data_dir / f"{setting['labels']}_{args.run}.parquet")     # the cohort of this run
    user_ids = np.sort(labels["user_id"].to_numpy())

    con = connect()
    posts_with_tier = (f"read_parquet('{POSTS_PARQUET.as_posix()}') p "
                       f"JOIN read_parquet('{tiers_path.as_posix()}') t ON t.topic_id = p.topic_id")

    # ---- 1. Fit TF-IDF on the posts of the c1 feature window ---------------------------
    fit_window = in_window("p.post_date", fit_run["feature_start"], fit_run["feature_end"])
    fit_posts = table(con, f"SELECT p.text, t.tier FROM {posts_with_tier} "
                           f"WHERE {fit_window} AND length(p.text) > 0")
    vectorizer = TfidfVectorizer(lowercase=True, stop_words="english", sublinear_tf=True,
                                 min_df=TFIDF_MIN_DF, max_features=TFIDF_MAX_FEATURES,
                                 dtype=np.float32)
    tfidf = vectorizer.fit_transform(fit_posts["text"])     # one row per post, each of length 1
    words = vectorizer.get_feature_names_out()

    # ---- 2. Centroids ----------------------------------------------------------------------
    is_crime = (fit_posts["tier"] == "crime").to_numpy()
    is_other = fit_posts["tier"].isin(["benign", "grey"]).to_numpy()
    crime_centroid = unit_centroid(tfidf[is_crime])
    other_centroid = unit_centroid(tfidf[is_other])

    # ---- 3. One text per cohort user and feature month --------------------------------------
    months = pd.date_range(run["feature_start"], periods=FEATURE_MONTHS, freq="MS")
    assert months[-1] + pd.offsets.MonthBegin(1) == pd.Timestamp(run["cutoff"])   # leakage rule
    con.register("cohort", pd.DataFrame({"user_id": user_ids}))
    run_window = in_window("p.post_date", run["feature_start"], run["feature_end"])
    documents = table(con, f"""
        SELECT p.author_id AS user_id, date_trunc('month', p.post_date)::DATE AS month,
               string_agg(p.text, ' ') AS text, max(p.post_date) AS last_post
        FROM read_parquet('{POSTS_PARQUET.as_posix()}') p
        WHERE {run_window} AND length(p.text) > 0
          AND p.author_id IN (SELECT user_id FROM cohort)
        GROUP BY 1, 2""")
    assert documents["last_post"].max() < pd.Timestamp(run["cutoff"])             # leakage rule
    document_tfidf = vectorizer.transform(documents["text"])       # the frozen TF-IDF, not refitted
    has_known_words = np.asarray(document_tfidf.sum(axis=1)).ravel() > 0
    # Rows have length 1 and so do the centroids, so the dot product is the cosine similarity.
    documents["crime_sim"] = document_tfidf @ crime_centroid
    documents["crime_contrast"] = documents["crime_sim"] - document_tfidf @ other_centroid
    documents.loc[~has_known_words, ["crime_sim", "crime_contrast"]] = np.nan

    # ---- 4. Trajectory features ------------------------------------------------------------
    row_of_user = pd.Series(np.arange(len(user_ids)), index=user_ids)
    column_of_month = pd.Series(np.arange(FEATURE_MONTHS), index=months)
    rows = row_of_user.loc[documents["user_id"]].to_numpy()
    columns = column_of_month.loc[pd.to_datetime(documents["month"])].to_numpy()
    features = pd.DataFrame({"user_id": user_ids, "run": args.run})
    for name in ["crime_sim", "crime_contrast"]:
        values = np.full((len(user_ids), FEATURE_MONTHS), np.nan)   # NaN = month without text
        values[rows, columns] = documents[name].to_numpy()
        mean, change, slope = trajectory(values)
        features[f"nlp_{name}_mean"] = mean
        features[f"nlp_{name}_change"] = change
        features[f"nlp_{name}_slope"] = slope
    features["meta_last_feature_month_nlp"] = months[-1]

    out_path = data_dir / f"{setting['prefix']}features_nlp_{args.run}.parquet"
    features.to_parquet(out_path, index=False)

    # ---- Report -------------------------------------------------------------------------------
    # Words that separate the two centroids most: a check that "crime" text is about crime topics.
    difference = crime_centroid - other_centroid
    most_crime = ", ".join(words[np.argsort(-difference)[:20]])
    most_other = ", ".join(words[np.argsort(difference)[:20]])
    feature_columns = [c for c in features.columns if c.startswith("nlp_")]
    availability = pd.DataFrame([{"feature": c, "users with a value %": f"{100 * features[c].notna().mean():.1f}",
                                  "mean": f"{features[c].mean():.4f}"} for c in feature_columns])
    lines = [f"## 5b. Light NLP features (run {args.run})", "",
             f"TF-IDF fitted on the {len(fit_posts):,} posts with text of the c1 feature window "
             f"({fit_run['feature_start']} to {fit_run['feature_end']}, end not included) and then frozen: "
             f"{len(words):,} words (English stop words removed, a word must occur in at least "
             f"{TFIDF_MIN_DF} posts, sublinear term frequency; scikit-learn {sklearn.__version__}).", "",
             f"- Crime centroid: mean TF-IDF vector of {int(is_crime.sum()):,} posts in crime-tier threads. "
             f"Other centroid: {int(is_other.sum()):,} posts in benign- and grey-tier threads. Posts in "
             f"'unknown' threads are in neither.",
             "- Per cohort user and month: `crime_sim` = cosine similarity of the month's text to the "
             "crime centroid; `crime_contrast` = that similarity minus the similarity to the other "
             "centroid. The contrast is an addition to the plan: most posts in every tier are short "
             "'thanks'-type replies, so plain similarity partly measures that style instead of topic.",
             f"- {len(documents):,} user-months with text for {documents['user_id'].nunique():,} of "
             f"{len(user_ids):,} cohort users; {int((~has_known_words).sum()):,} of these texts contain no "
             f"known word and count as missing.",
             "- TF-IDF and centroids use text and thread tiers only, never a user's label. In the "
             "cross-validation they are fitted once on the whole c1 window, not per fold."
             + (" Supply design: cohort users may have replied in crime threads, so their own replies of "
                "the feature window can be part of the crime centroid (feature-window text only, no label)."
                if args.design == "supply" else ""), "",
             f"Words most typical of the crime centroid: {most_crime}.", "",
             f"Words most typical of the other centroid: {most_other}.", "",
             df_to_markdown(availability), ""]
    update_report(report_path(args.tiers, args.sample, args.design),
                  report_header(args.tiers, args.sample, args.design), f"05b nlp features {args.run}", lines)
    print(f"Done. {len(user_ids):,} users x {len(feature_columns)} NLP features written to {out_path}")


if __name__ == "__main__":
    main()
