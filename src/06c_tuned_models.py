"""Step 6c - Tuned models with nested cross-validation inside the train run c1 (Phase 4, RQ1).

Models: logistic regression, random forest, XGBoost and a multilayer perceptron
(PyTorch, src/mlp.py). Feature groups: B, B+N, B+S, B+N+S (N includes the thread-context
features of step 5d, S both networks of step 5c).

Nested cross-validation, all inside c1 (the test run c2 is not read):
  - OUTER: 5 folds, stratified on the target and grouped by user. Gives the reported
    AUPRC per fold and one out-of-fold score per user (for precision@k).
  - INNER: inside each outer training part, 3 folds (also stratified and grouped).
    Every candidate setting is scored by its mean inner AUPRC; the best one is refitted
    on the whole outer training part and scored on the outer validation fold.
  - F1 threshold: the threshold with the highest F1 on the inner out-of-fold scores of
    the chosen setting, then applied to the outer fold. It is never chosen on the fold
    it is scored on.
Class imbalance: class weights (LR, RF: 'balanced'; XGBoost: scale_pos_weight = N-/N+;
MLP: pos_weight = N-/N+), all computed on the training part. Imputers and scalers are
inside the pipelines, so they are fitted on training data only.

Search spaces (SEARCH_SPACES below; written to results/search_spaces.md for the
appendix): LR tries every value of C; RF, XGBoost and the MLP try N_CANDIDATES random
settings (fixed seed). The ranges were widened after a first run in which chosen settings
sat at the edge of their range; every report lists the settings that still do.

Final setting for c2: after the nested cross-validation, the same search is run once more
on ALL of c1 (3 folds, grouped by user). That setting is the one refitted on c1 and scored
once on c2; it is saved with the mean c1 AUPRC of the combination.

Outputs (supply design by default):
  data/interim/<tiers>/supply_oof_scores_c1.parquet   out-of-fold scores per model and set
  data/interim/<tiers>/supply_final_settings_c1.json  final setting per model and set (for c2)
  results/search_spaces.md                            the search spaces (appendix)
  section "06c tuned models" of the report

Usage (from the project folder):
    python src/06c_tuned_models.py --tiers final
"""

import json
import sys
import time
from collections import Counter

import numpy as np
import pandas as pd
import sklearn
import torch
import xgboost
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, roc_auc_score
from sklearn.model_selection import ParameterGrid, ParameterSampler, StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from config import DESIGNS, N_FOLDS, RESULTS_DIR, RUNS, SEED, TOP_K, interim_dir, report_path, set_seeds
from mlp import TorchMLP
from utils import df_to_markdown, parse_args, report_header, update_report

RUN = "c1"
INNER_FOLDS = 3
N_CANDIDATES = 12
SHUFFLE_MAX_RATIO = 2


# ---------------------------------------------------------------------------
# Models: a function that builds the pipeline for one setting, and the search space
# ---------------------------------------------------------------------------
def make_lr(params, y_train):
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                         LogisticRegression(C=params["C"], class_weight="balanced", max_iter=5000,
                                            random_state=SEED))


def make_rf(params, y_train):
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                         RandomForestClassifier(n_estimators=300, class_weight="balanced_subsample",
                                                n_jobs=-1, random_state=SEED, **params))


def make_xgb(params, y_train):
    weight = (y_train == 0).sum() / max((y_train == 1).sum(), 1)
    return XGBClassifier(scale_pos_weight=weight, subsample=0.8, eval_metric="aucpr", tree_method="hist",
                         n_jobs=-1, random_state=SEED, **params)        # missing values handled by the trees


def make_mlp(params, y_train):
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                         TorchMLP(random_state=SEED, **params))


# Each list is ordered from the strongest to the weakest regularisation (or from low to
# high), so "at the edge" means the first or the last value of a list.
SEARCH_SPACES = {
    "Logistic regression": {"C": [1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2, 0.1, 0.3, 1.0]},
    "Random forest": {"max_depth": [3, 5, 8, 12, 20, None],
                      "min_samples_leaf": [100, 50, 20, 10, 5, 1],
                      "max_features": ["sqrt", 0.3, 0.5]},
    "XGBoost": {"max_depth": [1, 2, 3, 4, 6],
                "learning_rate": [0.005, 0.01, 0.03, 0.1],
                "n_estimators": [200, 500, 1000, 2000],
                "min_child_weight": [50, 20, 5, 1],
                "reg_lambda": [100.0, 30.0, 10.0, 1.0],
                "colsample_bytree": [0.5, 0.7, 0.9]},
    "MLP": {"hidden_units": [16, 32, 64, 128, 256],
            "n_layers": [1, 2, 3],
            "dropout": [0.5, 0.3, 0.1, 0.0],
            "weight_decay": [1e-2, 1e-3, 1e-4, 1e-5]},
}
BUILDERS = {"Logistic regression": make_lr, "Random forest": make_rf, "XGBoost": make_xgb, "MLP": make_mlp}
MODELS = {name: (BUILDERS[name],
                 list(ParameterGrid(space)) if name == "Logistic regression"
                 else list(ParameterSampler(space, n_iter=N_CANDIDATES, random_state=SEED)))
          for name, space in SEARCH_SPACES.items()}


def at_edge(model_name, params):
    """The parameters of a setting that take the first or last value of their range
    (ranges with fewer than 3 values are not checked)."""
    edges = []
    for name, value in params.items():
        values = SEARCH_SPACES[model_name][name]
        if len(values) >= 3 and value in (values[0], values[-1]):
            edges.append(f"{name}={value}")
    return edges


def final_setting(make_model, candidates, X, y, groups):
    """The setting with the best mean AUPRC over 3 user-grouped folds of ALL of c1: the
    one that is refitted on c1 and scored once on c2."""
    best = None
    for params in candidates:
        auprc = []
        for train_index, valid_index in folds(INNER_FOLDS, X, y, groups):
            model = make_model(params, y[train_index])
            model.fit(X.iloc[train_index], y[train_index])
            auprc.append(average_precision_score(y[valid_index], model.predict_proba(X.iloc[valid_index])[:, 1]))
        if best is None or np.mean(auprc) > best[1]:
            best = (params, float(np.mean(auprc)))
    return best


def folds(n_splits, X, y, groups):
    """Stratified, user-grouped folds with a fixed seed (the same for every model)."""
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    for train_index, valid_index in splitter.split(X, y, groups):
        assert not set(groups[train_index]) & set(groups[valid_index])     # no user on both sides
        yield train_index, valid_index


def best_f1_threshold(y, scores):
    """The score threshold with the highest F1 (computed on training-side scores only)."""
    precision, recall, thresholds = precision_recall_curve(y, scores)
    f1 = 2 * precision * recall / np.where(precision + recall > 0, precision + recall, 1)
    return thresholds[np.argmax(f1[:-1])]


def nested_cv(make_model, candidates, X, y, groups):
    """Outer folds with an inner search. Returns per-fold results and out-of-fold scores."""
    rows, out_of_fold = [], np.full(len(y), np.nan)
    for outer_train, outer_valid in folds(N_FOLDS, X, y, groups):
        X_tr, y_tr, g_tr = X.iloc[outer_train], y[outer_train], groups[outer_train]
        best = None
        for params in candidates:
            inner_scores = np.full(len(y_tr), np.nan)
            fold_auprc = []
            for inner_train, inner_valid in folds(INNER_FOLDS, X_tr, y_tr, g_tr):
                model = make_model(params, y_tr[inner_train])
                model.fit(X_tr.iloc[inner_train], y_tr[inner_train])
                inner_scores[inner_valid] = model.predict_proba(X_tr.iloc[inner_valid])[:, 1]
                fold_auprc.append(average_precision_score(y_tr[inner_valid], inner_scores[inner_valid]))
            if best is None or np.mean(fold_auprc) > best["inner_auprc"]:
                best = {"params": params, "inner_auprc": np.mean(fold_auprc), "inner_scores": inner_scores}
        threshold = best_f1_threshold(y_tr, best["inner_scores"])
        model = make_model(best["params"], y_tr)
        model.fit(X_tr, y_tr)
        scores = model.predict_proba(X.iloc[outer_valid])[:, 1]
        out_of_fold[outer_valid] = scores
        y_va = y[outer_valid]
        rows.append({"prevalence": y_va.mean(), "AUPRC": average_precision_score(y_va, scores),
                     "ROC-AUC": roc_auc_score(y_va, scores),
                     "F1": f1_score(y_va, scores >= threshold), "params": best["params"],
                     "inner AUPRC": best["inner_auprc"]})
    assert not np.isnan(out_of_fold).any()
    return pd.DataFrame(rows), out_of_fold


def top_k(scores, y, y_secondary, tie_breaker):
    """Precision@k for the target and the secondary target, recall of the secondary target."""
    order = np.lexsort((tie_breaker, -scores))
    result = {}
    for name, values in [("target", y), ("secondary", y_secondary)]:
        result[f"{name} precision"] = " / ".join(f"{values[order[:k]].mean():.3f}" for k in TOP_K)
    result["secondary recall"] = " / ".join(f"{y_secondary[order[:k]].sum() / y_secondary.sum():.3f}" for k in TOP_K)
    result["secondary AUPRC"] = f"{average_precision_score(y_secondary, scores):.3f}"
    return result


def main():
    args = parse_args("Step 6c: tuned models with nested cross-validation inside c1")
    set_seeds()
    torch.set_num_threads(4)
    run = RUNS[RUN]
    data_dir = interim_dir(args.tiers, args.sample)
    setting = DESIGNS[args.design]
    prefix = setting["prefix"]
    features = pd.read_parquet(data_dir / f"{prefix}features_{RUN}.parquet")
    for extra in ["nlp", "ctx", "sna"]:
        path = data_dir / f"{prefix}features_{extra}_{RUN}.parquet"
        if not path.exists():
            sys.exit(f"{path} not found: run the feature steps 5b, 5c and 5d first.")
        features = features.merge(pd.read_parquet(path), on=["user_id", "run"], validate="one_to_one")
    labels = pd.read_parquet(data_dir / f"{setting['labels']}_{RUN}.parquet")

    # ---- Leakage checks (as in step 6) --------------------------------------------------
    for column in [c for c in features.columns if c.startswith("meta_last_feature_month")]:
        assert features[column].max() < pd.Timestamp(run["cutoff"])
    all_features = [c for c in features.columns if c.startswith(("beh_", "nlp_", "sna_"))]
    assert not any(c.startswith(("y_", "snap_", "crime_")) for c in all_features)
    data = features.merge(labels, on=["user_id", "run"], validate="one_to_one")
    assert len(data) == len(features) == len(labels)

    def columns_with(*prefixes):
        return [c for c in all_features if c.startswith(prefixes)]
    behavioural, nlp, sna = columns_with("beh_"), columns_with("nlp_"), columns_with("sna_")
    feature_sets = {"B": behavioural, "B + N": behavioural + nlp, "B + S": behavioural + sna,
                    "B + N + S": behavioural + nlp + sna}

    groups = data["user_id"].to_numpy()
    y = data[setting["target"]].to_numpy().astype(int)
    y_secondary = data[setting["secondary"]].to_numpy().astype(int)
    tie_breaker = np.random.default_rng(SEED).random(len(y))
    print(f"{len(y):,} users, {y.sum():,} positives ({y.mean():.2%}); sets: "
          + ", ".join(f"{k} ({len(v)})" for k, v in feature_sets.items()), flush=True)

    # ---- Nested cross-validation ------------------------------------------------------------
    auprc_rows, top_rows, edge_rows, final = [], [], [], {}
    oof = {"user_id": data["user_id"].to_numpy()}
    for set_name, columns in feature_sets.items():
        for model_name, (make_model, candidates) in MODELS.items():
            started = time.time()
            fold_results, scores = nested_cv(make_model, candidates, data[columns], y, groups)
            oof[f"{model_name} | {set_name}"] = scores
            chosen = Counter(str(p) for p in fold_results["params"]).most_common(1)[0]
            final_params, final_auprc = final_setting(make_model, candidates, data[columns], y, groups)
            final[f"{model_name} | {set_name}"] = {
                "model": model_name, "features": set_name, "columns": columns, "setting": final_params,
                "c1 mean AUPRC (nested CV)": float(fold_results["AUPRC"].mean()),
                "c1 SD AUPRC (nested CV)": float(fold_results["AUPRC"].std()),
                "c1 mean ROC-AUC (nested CV)": float(fold_results["ROC-AUC"].mean())}
            fold_edges = [at_edge(model_name, params) for params in fold_results["params"]]
            edge_rows.append({"features": set_name, "model": model_name,
                              "folds with a setting at an edge": f"{sum(bool(e) for e in fold_edges)} of {N_FOLDS}",
                              "parameters at an edge (all folds)": ", ".join(sorted(set(sum(fold_edges, [])))) or "none",
                              "final setting for c2": str(final_params),
                              "final setting at an edge": ", ".join(at_edge(model_name, final_params)) or "none"})
            auprc_rows.append({
                "features": set_name, "number of features": len(columns), "model": model_name,
                "AUPRC (mean +/- SD)": f"{fold_results['AUPRC'].mean():.3f} +/- {fold_results['AUPRC'].std():.3f}",
                "prevalence (= chance)": f"{fold_results['prevalence'].mean():.3f}",
                "AUPRC / prevalence": f"{fold_results['AUPRC'].mean() / fold_results['prevalence'].mean():.2f}",
                "ROC-AUC (mean +/- SD)": f"{fold_results['ROC-AUC'].mean():.3f} +/- {fold_results['ROC-AUC'].std():.3f}",
                "F1 (mean +/- SD)": f"{fold_results['F1'].mean():.3f} +/- {fold_results['F1'].std():.3f}",
                "setting chosen most often": f"{chosen[0]} ({chosen[1]} of {N_FOLDS} folds)"})
            top_rows.append({"features": set_name, "model": model_name, **top_k(scores, y, y_secondary, tie_breaker)})
            print(f"  {set_name} | {model_name}: AUPRC {fold_results['AUPRC'].mean():.3f}, ROC-AUC "
                  f"{fold_results['ROC-AUC'].mean():.3f}, F1 {fold_results['F1'].mean():.3f}; edges: "
                  f"{edge_rows[-1]['parameters at an edge (all folds)']} ({time.time() - started:.0f} s)", flush=True)
    pd.DataFrame(oof).to_parquet(data_dir / f"{prefix}oof_scores_{RUN}.parquet", index=False)

    # ---- Final settings for c2 and the pre-declared choices -----------------
    best_per_algorithm = {}
    for key, entry in final.items():
        current = best_per_algorithm.get(entry["model"])
        if current is None or entry["c1 mean AUPRC (nested CV)"] > final[current]["c1 mean AUPRC (nested CV)"]:
            best_per_algorithm[entry["model"]] = key
    primary = max(final, key=lambda key: final[key]["c1 mean AUPRC (nested CV)"])
    with open(data_dir / f"{prefix}final_settings_{RUN}.json", "w", encoding="utf-8") as file:
        json.dump({"design": args.design, "tiers": args.tiers, "configurations": final,
                   "best per algorithm (RQ1)": best_per_algorithm, "primary model (RQ2, RQ3)": primary},
                  file, indent=1, default=str)
    space_lines = ["# Hyperparameter search spaces (appendix)", "",
                   f"Written by `src/06c_tuned_models.py`. Nested cross-validation inside c1: outer {N_FOLDS} and inner "
                   f"{INNER_FOLDS} folds, stratified and grouped by user. LR: full grid; the other models: "
                   f"{N_CANDIDATES} random settings from the space (seed {SEED}). Fixed settings: RF 300 trees, "
                   "class_weight balanced_subsample; XGBoost subsample 0.8, tree_method hist, scale_pos_weight = "
                   "N-/N+; MLP Adam (learning rate 0.001), batch 256, at most 60 epochs, at least 10, early "
                   "stopping on 15% of the training data (patience 8), pos_weight = N-/N+; LR class_weight "
                   "balanced. Imputation (median plus missing flag) and scaling inside the pipelines.", ""]
    for name, space in SEARCH_SPACES.items():
        space_lines += [f"## {name}", ""] + [f"- `{param}`: {values}" for param, values in space.items()]
        space_lines += [f"- settings tried: {len(MODELS[name][1])}", ""]
    (RESULTS_DIR / "search_spaces.md").write_text("\n".join(space_lines), encoding="utf-8")

    # ---- Shuffled-label check (fixed settings, all features) -------------------------------------
    y_shuffled = np.random.default_rng(SEED).permutation(y)
    shuffled_rows = []
    for model_name in ["Logistic regression", "XGBoost"]:
        make_model, candidates = MODELS[model_name]
        fold_auprc, fold_prevalence = [], []
        for train_index, valid_index in folds(N_FOLDS, data[all_features], y_shuffled, groups):
            model = make_model(candidates[0], y_shuffled[train_index])
            model.fit(data[all_features].iloc[train_index], y_shuffled[train_index])
            fold_auprc.append(average_precision_score(y_shuffled[valid_index],
                                                      model.predict_proba(data[all_features].iloc[valid_index])[:, 1]))
            fold_prevalence.append(y_shuffled[valid_index].mean())
        ratio = np.mean(fold_auprc) / np.mean(fold_prevalence)
        shuffled_rows.append({"model": model_name, "AUPRC (mean +/- SD)": f"{np.mean(fold_auprc):.3f} +/- {np.std(fold_auprc, ddof=1):.3f}",
                              "prevalence": f"{np.mean(fold_prevalence):.3f}", "AUPRC / prevalence": f"{ratio:.2f}"})
        if ratio > SHUFFLE_MAX_RATIO:
            sys.exit(f"Shuffled-label check FAILED for {model_name} (ratio {ratio:.1f}). Look for leakage.")

    # ---- Report -----------------------------------------------------------------------------
    ks = "/".join(str(k) for k in TOP_K)
    names = ("supply", "supply-r3") if args.design == "supply" else ("entry", "provider")
    top_table = pd.DataFrame(top_rows).rename(columns={
        "target precision": f"{names[0]} precision@{ks}", "secondary precision": f"{names[1]} precision@{ks}",
        "secondary recall": f"{names[1]} recall@{ks}", "secondary AUPRC": f"{names[1]} AUPRC from {names[0]} scores"})
    chance = {"features": "CHANCE (random ranking)", "model": "",
              f"{names[0]} precision@{ks}": f"{y.mean():.3f} at every k",
              f"{names[1]} precision@{ks}": f"{y_secondary.mean():.3f} at every k",
              f"{names[1]} recall@{ks}": " / ".join(f"{k / len(y):.3f}" for k in TOP_K),
              f"{names[1]} AUPRC from {names[0]} scores": f"{y_secondary.mean():.3f}"}
    lines = ["## 6c. Tuned models, nested cross-validation inside c1 (Phase 4, RQ1)", "",
             f"Design: {args.design}. {len(y):,} cohort users of run c1, {y.sum():,} positives for "
             f"{setting['target_name']} ({y.mean():.2%}). Outer {N_FOLDS} folds and inner {INNER_FOLDS} folds, "
             f"stratified and grouped by user; the setting with the best mean inner AUPRC is refitted on the outer "
             f"training part. F1 uses a threshold chosen on the inner out-of-fold scores. The test run c2 is not "
             f"used. Libraries: scikit-learn {sklearn.__version__}, xgboost {xgboost.__version__}, torch "
             f"{torch.__version__}; seed {SEED}.", "",
             "Feature groups: B = behavioural (monthly, weekly, time-to, crime consumption); N = NLP (own text "
             "and thread context); S = reply and PM network.", "",
             df_to_markdown(pd.DataFrame(auprc_rows)), "",
             "### Settings at the edge of their search range", "",
             "A chosen value that is the first or last value of its range (ranges with at least 3 values) "
             "suggests the range is too narrow. The final setting is the one refitted on all of c1 for c2.", "",
             df_to_markdown(pd.DataFrame(edge_rows)), "",
             "### Pre-declared choices for c2", "",
             "Best configuration per algorithm (highest mean c1 AUPRC): "
             + "; ".join(f"{model}: {key.split(' | ')[1]} ({final[key]['c1 mean AUPRC (nested CV)']:.3f})"
                         for model, key in best_per_algorithm.items())
             + f". Primary model for RQ2 and RQ3: **{primary}** (mean c1 AUPRC "
             f"{final[primary]['c1 mean AUPRC (nested CV)']:.3f}).", "",
             f"### Top k of the {names[0]} ranking (pooled out-of-fold scores)", "",
             df_to_markdown(pd.concat([pd.DataFrame([chance]), top_table], ignore_index=True)), "",
             "### Leakage check: shuffled labels (fixed settings, all features)", "",
             df_to_markdown(pd.DataFrame(shuffled_rows)), "",
             "Search spaces: `results/search_spaces.md`.", ""]
    update_report(report_path(args.tiers, args.sample, args.design),
                  report_header(args.tiers, args.sample, args.design), "06c tuned models", lines)
    print("Done.")


if __name__ == "__main__":
    main()
