"""Step 6 (pilot version) - Models with cross-validation inside the train run c1.

One target is modelled: entry (at least 3 posts in crime threads in the label window).
Providers (entrants who start a crime thread) get no model of their own: the scores of
the entry model are checked on them (do providers end up at the top of the ranking?).

Models: two heuristic baselines (no training), logistic regression, XGBoost.
Feature sets that are compared:
  - monthly calendar features vs weekly own-clock features vs both;
  - feature groups B (behavioural), B+N (plus NLP), B+S (plus SNA), B+N+S,
    when the NLP and SNA feature files exist (steps 05b and 05c).
Validation: 5 folds, stratified and grouped by user, inside c1 only. The test run c2
is not read by this script; it is used once, in Phase 5.

Sanity checks that run every time:
  - no feature uses information from the cut-off or later;
  - a model trained on shuffled labels must score an AUPRC close to the prevalence;
  - the prevalence (= AUPRC of random guessing) is printed next to every AUPRC.

With --design supply the cohort and target of the proposed supply design are used
(target: starts a crime thread; secondary: a crime thread with at least 3 repliers).

Usage (from the project folder):
    python src/06_models.py --tiers final --design supply
    python src/06_models.py --tiers provisional
    python src/06_models.py --tiers provisional --sample 0.3   # quick test
"""

import sys

import numpy as np
import pandas as pd
import sklearn
import xgboost
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from config import DESIGNS, N_FOLDS, RUNS, SEED, TOP_K, interim_dir, report_path, set_seeds
from utils import df_to_markdown, parse_args, report_header, update_report

RUN = "c1"   # the pilot only works inside the train run

# Shuffled-label check: stop when a model trained on permuted labels scores more than
# this many times the prevalence, provided a fold has at least this many positives.
SHUFFLE_MAX_RATIO = 2
SHUFFLE_MIN_POSITIVES = 20

STATIC_FEATURES = ["beh_tenure_days", "beh_recency_months"]   # used next to both clocks


# ---------------------------------------------------------------------------
# Models: each takes the training part and returns a score per validation user
# ---------------------------------------------------------------------------
def heuristic_grey_slope(X_train, y_train, X_valid):
    """Baseline without training: rank users by the monthly slope of their grey share."""
    return X_valid["beh_mo_grey_share_slope"].fillna(0).to_numpy()


def heuristic_recent_volume(X_train, y_train, X_valid):
    """Baseline without training: rank users by their posting volume in the last two months."""
    return X_valid["beh_mo_posts_recent"].to_numpy()


def logistic_regression(X_train, y_train, X_valid):
    """Logistic regression. Missing values -> median plus a 'was missing' flag; then
    standardise. Imputer and scaler are fitted on the training part only."""
    model = make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True),
        StandardScaler(),
        LogisticRegression(class_weight="balanced", max_iter=5000, random_state=SEED))
    model.fit(X_train, y_train)
    return model.predict_proba(X_valid)[:, 1]


def make_xgboost(y_train):
    """XGBoost with fixed settings (no tuning in the pilot). Missing values are handled
    by the trees themselves. Class weight w+ = N- / N+, from the training part only."""
    n_negative, n_positive = (y_train == 0).sum(), (y_train == 1).sum()
    return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05,
                         subsample=0.8, colsample_bytree=0.8,
                         scale_pos_weight=n_negative / n_positive,
                         eval_metric="aucpr", random_state=SEED, n_jobs=4)


def xgboost_model(X_train, y_train, X_valid):
    model = make_xgboost(y_train)
    model.fit(X_train, y_train)
    return model.predict_proba(X_valid)[:, 1]


HEURISTICS = {"Heuristic: grey-share slope": heuristic_grey_slope,
              "Heuristic: recent volume": heuristic_recent_volume}
TRAINED_MODELS = {"Logistic regression": logistic_regression, "XGBoost": xgboost_model}


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def cross_validate(model, X, y, groups):
    """Run one model over the folds.

    Returns (a) AUPRC and prevalence per validation fold and (b) one score per user:
    the score from the fold in which that user was in the validation part
    ("out-of-fold" score, so no user is scored by a model that saw their label).
    The folds are the same for every model (fixed seed), stratified on the label and
    grouped by user.
    """
    folds = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)
    rows = []
    out_of_fold = np.full(len(y), np.nan)
    for train_index, valid_index in folds.split(X, y, groups):
        # A user is never in the training part and the validation part at the same time.
        assert not set(groups[train_index]) & set(groups[valid_index])
        scores = model(X.iloc[train_index], y[train_index], X.iloc[valid_index])
        out_of_fold[valid_index] = scores
        rows.append({"prevalence": y[valid_index].mean(),
                     "AUPRC": average_precision_score(y[valid_index], scores),
                     "ROC-AUC": roc_auc_score(y[valid_index], scores)})
    assert not np.isnan(out_of_fold).any()
    return pd.DataFrame(rows), out_of_fold


def auprc_row(feature_set, model_name, n_features, fold_scores):
    """Report row: AUPRC as mean +/- SD over the folds, next to the chance level, and
    ROC-AUC (chance 0.5) for comparison with other studies."""
    return {"features": feature_set, "number of features": n_features, "model": model_name,
            "AUPRC (mean +/- SD)": f"{fold_scores['AUPRC'].mean():.3f} +/- {fold_scores['AUPRC'].std():.3f}",
            "prevalence (= chance)": f"{fold_scores['prevalence'].mean():.3f}",
            "AUPRC / prevalence": f"{fold_scores['AUPRC'].mean() / fold_scores['prevalence'].mean():.2f}",
            "ROC-AUC (mean +/- SD)": f"{fold_scores['ROC-AUC'].mean():.3f} +/- {fold_scores['ROC-AUC'].std():.3f}"}


def top_k_row(feature_set, model_name, scores, y_entry, y_provider, tie_breaker, names=("entry", "provider")):
    """Report row: who is in the top k of the ranking by the target score?

    All cohort users are ranked once by their out-of-fold score. For each k: precision
    for the target (share of the top k with the target), precision for the secondary
    outcome, and recall of the secondary outcome (share of all its users in the top k).
    Ties are broken at random (fixed seed), not by user id. names = (target, secondary)
    as written in the report (entry design: entry and provider).
    """
    target_name, secondary_name = names
    order = np.lexsort((tie_breaker, -scores))    # highest score first
    entry_precision, provider_precision, provider_recall = [], [], []
    for k in TOP_K:
        top = order[:k]
        entry_precision.append(f"{y_entry[top].mean():.3f}")
        provider_precision.append(f"{y_provider[top].mean():.3f}")
        provider_recall.append(f"{y_provider[top].sum() / y_provider.sum():.3f}")
    ks = "/".join(str(k) for k in TOP_K)
    return {"features": feature_set, "model": model_name,
            f"{target_name} precision@{ks}": " / ".join(entry_precision),
            f"{secondary_name} precision@{ks}": " / ".join(provider_precision),
            f"{secondary_name} recall@{ks}": " / ".join(provider_recall),
            f"{secondary_name} AUPRC from {target_name} scores": f"{average_precision_score(y_provider, scores):.3f}"}


def main():
    args = parse_args("Step 6 (pilot): models with cross-validation inside c1")
    set_seeds()
    run = RUNS[RUN]
    data_dir = interim_dir(args.tiers, args.sample)
    setting = DESIGNS[args.design]
    prefix = setting["prefix"]
    names = ("entry", "provider") if args.design == "entry" else ("supply", "supply-r3")
    features = pd.read_parquet(data_dir / f"{prefix}features_{RUN}.parquet")
    labels = pd.read_parquet(data_dir / f"{setting['labels']}_{RUN}.parquet")
    # NLP and SNA features are optional: they are added when steps 05b / 05c have been run.
    for extra in [f"{prefix}features_nlp_{RUN}.parquet", f"{prefix}features_sna_{RUN}.parquet"]:
        if (data_dir / extra).exists():
            features = features.merge(pd.read_parquet(data_dir / extra), on=["user_id", "run"],
                                      validate="one_to_one")

    # ---- Leakage checks ---------------------------------------------------------
    # 1. The last month any feature looked at lies before the cut-off.
    meta_columns = [c for c in features.columns if c.startswith("meta_last_feature_month")]
    for column in meta_columns:
        assert features[column].max() < pd.Timestamp(run["cutoff"])
    # 2. Only columns with a feature prefix go into the models; no label, no snapshot field.
    all_features = [c for c in features.columns if c.startswith(("beh_", "nlp_", "sna_"))]
    assert not any(c.startswith(("y_", "snap_", "crime_")) for c in all_features)
    # 3. Features and labels describe exactly the same users, one row each.
    data = features.merge(labels, on=["user_id", "run"], validate="one_to_one")
    assert len(data) == len(features) == len(labels)

    def columns_with(*prefixes):
        return [c for c in all_features if c.startswith(prefixes)]

    behavioural = columns_with("beh_")
    clock_sets = {"Monthly (calendar clock)": columns_with("beh_mo_") + STATIC_FEATURES,
                  "Weekly + time-to (own clock)": columns_with("beh_wk_", "beh_tt_") + STATIC_FEATURES,
                  "Monthly + weekly + time-to": behavioural}
    group_sets = {"B (behavioural)": behavioural}
    if columns_with("nlp_"):
        group_sets["B + N (NLP)"] = behavioural + columns_with("nlp_")
    if columns_with("sna_"):
        group_sets["B + S (SNA)"] = behavioural + columns_with("sna_")
    if columns_with("nlp_") and columns_with("sna_"):
        group_sets["B + N + S"] = all_features

    groups = data["user_id"].to_numpy()
    y = data[setting["target"]].to_numpy().astype(int)
    y_provider = data[setting["secondary"]].to_numpy().astype(int)
    rng = np.random.default_rng(SEED)
    tie_breaker = rng.random(len(y))
    print(f"{len(y):,} users, {y.sum():,} {names[0]} positives, {y_provider.sum():,} {names[1]} positives", flush=True)

    # ---- Fit and score: heuristics once, trained models once per feature set ---------
    def evaluate(set_name, columns, models):
        auprc_rows, top_rows = [], []
        for model_name, model in models.items():
            fold_scores, scores = cross_validate(model, data[columns], y, groups)
            n_features = len(columns) if models is TRAINED_MODELS else 1
            auprc_rows.append(auprc_row(set_name, model_name, n_features, fold_scores))
            top_rows.append(top_k_row(set_name, model_name, scores, y, y_provider, tie_breaker, names))
            print(f"  {set_name} | {model_name}: AUPRC {fold_scores['AUPRC'].mean():.3f}", flush=True)
        return auprc_rows, top_rows

    baseline_auprc, baseline_top = evaluate("(none: fixed rule)", behavioural, HEURISTICS)
    clock_auprc, clock_top = list(baseline_auprc), list(baseline_top)
    for set_name, columns in clock_sets.items():
        auprc_rows, top_rows = evaluate(set_name, columns, TRAINED_MODELS)
        clock_auprc += auprc_rows
        clock_top += top_rows
    group_auprc, group_top = [], []
    if len(group_sets) > 1:
        for set_name, columns in group_sets.items():
            auprc_rows, top_rows = evaluate(set_name, columns, TRAINED_MODELS)
            group_auprc += auprc_rows
            group_top += top_rows

    # ---- Shuffled-label check (all behavioural features) -------------------------------
    # With very few positives per fold the AUPRC of pure chance jumps around a lot,
    # so the check only stops the script when a fold has enough positives to judge.
    y_shuffled = rng.permutation(y)
    positives_per_fold = y.sum() / N_FOLDS
    shuffled_rows = []
    for model_name, model in TRAINED_MODELS.items():
        fold_scores, _ = cross_validate(model, data[behavioural], y_shuffled, groups)
        shuffled_rows.append(auprc_row("all behavioural, SHUFFLED labels", model_name, len(behavioural), fold_scores))
        ratio = fold_scores["AUPRC"].mean() / fold_scores["prevalence"].mean()
        if ratio > SHUFFLE_MAX_RATIO and positives_per_fold >= SHUFFLE_MIN_POSITIVES:
            sys.exit(f"Shuffled-label check FAILED for {model_name}: AUPRC is {ratio:.1f} times the "
                     f"prevalence. Look for leakage before going on.")
    shuffle_note = ("" if positives_per_fold >= SHUFFLE_MIN_POSITIVES else
                    f" NOT INFORMATIVE in this run: only about {positives_per_fold:.0f} positives per fold.")

    # ---- Which features does XGBoost lean on? (sanity check) -----------------------------
    # One feature carrying almost all the gain would be a warning sign for leakage.
    model = make_xgboost(y)
    model.fit(data[all_features], y)
    gain = pd.Series(model.get_booster().get_score(importance_type="gain"))
    gain = (100 * gain / gain.sum()).sort_values(ascending=False).head(10)
    top_gain = pd.DataFrame({"feature": gain.index, "% of total gain": gain.map("{:.1f}".format).to_numpy()})

    # ---- Report -----------------------------------------------------------------------------
    n = len(y)
    ks = "/".join(str(k) for k in TOP_K)
    target_name, secondary_name = names
    chance = pd.DataFrame([{
        "features": "CHANCE (random ranking)", "model": "",
        f"{target_name} precision@{ks}": f"{y.mean():.3f} at every k",
        f"{secondary_name} precision@{ks}": f"{y_provider.mean():.3f} at every k",
        f"{secondary_name} recall@{ks}": " / ".join(f"{k / n:.3f}" for k in TOP_K),
        f"{secondary_name} AUPRC from {target_name} scores": f"{y_provider.mean():.3f}"}])
    lines = ["## 6. Pilot models (cross-validation inside c1)", "",
             f"**PRELIMINARY.** Design: {args.design}. {n:,} cohort users of run c1; {y.sum():,} positives for "
             f"{setting['target_name']} ({y.mean():.2%}), of whom {y_provider.sum():,} are positive for "
             f"{setting['secondary_name']} ({y_provider.mean():.2%} of the cohort). {N_FOLDS}-fold "
             f"cross-validation (stratified, grouped by user), about {positives_per_fold:.0f} positives per "
             f"validation fold. No tuning: fixed settings. The test run c2 is not used. Libraries: "
             f"scikit-learn {sklearn.__version__}, xgboost {xgboost.__version__}; seed {SEED}.", "",
             "Only entry is modelled. AUPRC of random guessing equals the prevalence, so read every AUPRC "
             "against that column.", "",
             "### 6.1 Entry: monthly calendar features versus weekly own-clock features", "",
             "Tenure and recency are in every set. The heuristics use one monthly feature each.", "",
             df_to_markdown(pd.DataFrame(clock_auprc)), ""]
    if group_auprc:
        lines += ["### 6.2 Entry: feature groups", "",
                  "B = all behavioural features (monthly + weekly + time-to); N = light NLP features; "
                  "S = reply-network degrees.", "",
                  df_to_markdown(pd.DataFrame(group_auprc)), ""]
    lines += ["### 6.3 Who is in the top k of the entry ranking? Entrants and providers", "",
              f"All {n:,} cohort users are ranked once by their out-of-fold entry score (each user is scored "
              f"by the model that did not see that user). Precision@k = share of the top k with the label; "
              f"provider recall@k = share of all {y_provider.sum():,} providers found in the top k. "
              f"No model is trained on the provider label.", "",
              df_to_markdown(pd.concat([chance, pd.DataFrame(clock_top + group_top)], ignore_index=True)), "",
              "### 6.4 Leakage check: shuffled labels", "",
              f"Models trained and scored on randomly permuted entry labels must fall back to the "
              f"prevalence.{shuffle_note}", "",
              df_to_markdown(pd.DataFrame(shuffled_rows)), "",
              "### 6.5 Sanity check: top 10 features by XGBoost gain (entry, all features, fitted on all of c1)", "",
              "For a plausibility check only, not a result: importance and SHAP belong to Phase 5.", "",
              df_to_markdown(top_gain), ""]
    update_report(report_path(args.tiers, args.sample, args.design),
                  report_header(args.tiers, args.sample, args.design), "06 models", lines)
    print("Done.")


if __name__ == "__main__":
    main()
