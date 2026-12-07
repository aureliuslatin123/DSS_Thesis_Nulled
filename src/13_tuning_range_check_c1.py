"""Step 13 - Sensitivity check of the tuning ranges, on c1 ONLY (c2 is not read).

In the widened nested search (06c_tuned_models.py) the random forest on B and XGBoost on
B + S chose settings at the edge of their ranges in all 5 outer folds
(results/main_supply.md, "Settings at the edge of their search range"). This check
repeats exactly the same nested cross-validation (06c's nested_cv: outer 5, inner 3
folds, stratified and grouped by user, same seed, same model builders, same class
weights) with ranges that go further at the edges that were hit:

  Random forest (B):   max_depth 2-8, min_samples_leaf up to 300, max_features down
                       to 0.05 and up to 1.0.
  XGBoost (B + S):     learning_rate down to 0.001, n_estimators up to 5000,
                       min_child_weight up to 200, colsample_bytree down to 0.3.
                       max_depth stays from 1 (a stump is the smallest tree).

The original ranges are run again first, on the same folds, so old and new are compared
on equal terms (and the rerun must reproduce the stored c1 values). The wider spaces are
larger, so more random settings are drawn from them (N_CANDIDATES_WIDE). Nothing is
refitted for c2 and no stored result or setting is changed: this is a report only.

Output: results/tuning_range_check_c1.md

Usage (from the project folder):
    python src/13_tuning_range_check_c1.py
"""

import importlib.util
import json
import time

import pandas as pd
from sklearn.model_selection import ParameterSampler

from config import DESIGNS, RESULTS_DIR, RUNS, SEED, SRC_DIR, interim_dir, set_seeds
from utils import df_to_markdown

_spec = importlib.util.spec_from_file_location("tuned", SRC_DIR / "06c_tuned_models.py")
tuned = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tuned)

RUN = "c1"                  # the only run this script reads
N_CANDIDATES_WIDE = 24      # random settings drawn from each wider space (original: 12)

WIDE_SPACES = {
    "Random forest": {"max_depth": [2, 3, 4, 5, 6, 8],
                      "min_samples_leaf": [300, 200, 100, 50, 20, 5],
                      "max_features": [0.05, "sqrt", 0.3, 0.5, 0.7, 1.0]},
    "XGBoost": {"max_depth": [1, 2, 3, 4],
                "learning_rate": [0.001, 0.002, 0.005, 0.01, 0.03],
                "n_estimators": [200, 500, 1000, 2000, 3000, 5000],
                "min_child_weight": [200, 100, 50, 20, 5],
                "reg_lambda": [100.0, 30.0, 10.0, 1.0],
                "colsample_bytree": [0.3, 0.5, 0.7, 0.9]},
}
CHECKS = [("Random forest", "B"), ("XGBoost", "B + S")]


def load_c1():
    """Features (all groups) and labels of the c1 run of the supply design: c1 files only."""
    data_dir, setting = interim_dir("final"), DESIGNS["supply"]
    prefix = setting["prefix"]
    data = pd.read_parquet(data_dir / f"{prefix}features_{RUN}.parquet")
    for extra in ["nlp", "ctx", "sna"]:
        data = data.merge(pd.read_parquet(data_dir / f"{prefix}features_{extra}_{RUN}.parquet"),
                          on=["user_id", "run"], validate="one_to_one")
    labels = pd.read_parquet(data_dir / f"{setting['labels']}_{RUN}.parquet")
    data = data.merge(labels, on=["user_id", "run"], validate="one_to_one")
    assert (data["run"] == RUN).all()
    for column in [c for c in data.columns if c.startswith("meta_last_feature_month")]:
        assert data[column].max() < pd.Timestamp(RUNS[RUN]["cutoff"])        # leakage rule
    return data


def at_edge(space, params):
    """Parameters whose chosen value is the first or last of its range (>= 3 values)."""
    return [f"{name}={value}" for name, value in params.items()
            if len(space[name]) >= 3 and value in (space[name][0], space[name][-1])]


def run_search(model_name, space, n_candidates, X, y, groups):
    candidates = list(ParameterSampler(space, n_iter=n_candidates, random_state=SEED))
    make_model, _ = tuned.MODELS[model_name]
    start = time.time()
    folds, _ = tuned.nested_cv(make_model, candidates, X, y, groups)
    edges = [at_edge(space, p) for p in folds["params"]]
    return {"folds": folds, "edges": edges, "minutes": (time.time() - start) / 60}


def main():
    set_seeds()
    settings = json.loads((interim_dir("final") / "supply_final_settings_c1.json").read_text(encoding="utf-8"))
    data = load_c1()
    y = data[DESIGNS["supply"]["target"]].to_numpy().astype(int)
    groups = data["user_id"].to_numpy()

    summary, fold_rows, space_lines = [], [], []
    for model_name, feature_set in CHECKS:
        stored = settings["configurations"][f"{model_name} | {feature_set}"]
        columns = stored["columns"]
        X = data[columns]
        results = {}
        for label, space, n in [("original ranges (rerun)", tuned.SEARCH_SPACES[model_name], tuned.N_CANDIDATES),
                                ("wider ranges", WIDE_SPACES[model_name], N_CANDIDATES_WIDE)]:
            print(f"{model_name} ({feature_set}), {label}: {n} settings ...", flush=True)
            results[label] = result = run_search(model_name, space, n, X, y, groups)
            folds = result["folds"]
            n_edge = sum(bool(e) for e in result["edges"])
            summary.append({
                "model (features)": f"{model_name} ({feature_set})", "search": label,
                "settings tried": n,
                "AUPRC, mean +- SD (5 outer folds)": f"{folds['AUPRC'].mean():.4f} +- {folds['AUPRC'].std():.4f}",
                "ROC-AUC, mean +- SD": f"{folds['ROC-AUC'].mean():.4f} +- {folds['ROC-AUC'].std():.4f}",
                "folds with a setting at an edge": f"{n_edge} of 5",
                "minutes": f"{result['minutes']:.0f}"})
            for i, ((_, row), edges) in enumerate(zip(folds.iterrows(), result["edges"]), start=1):
                fold_rows.append({"model (features)": f"{model_name} ({feature_set})", "search": label,
                                  "outer fold": i, "AUPRC": f"{row['AUPRC']:.4f}", "ROC-AUC": f"{row['ROC-AUC']:.4f}",
                                  "chosen setting": str(row["params"]), "at an edge": ", ".join(edges) or "none"})
            print(f"  AUPRC {folds['AUPRC'].mean():.4f} +- {folds['AUPRC'].std():.4f}, "
                  f"ROC-AUC {folds['ROC-AUC'].mean():.4f}; {result['minutes']:.0f} min", flush=True)
        # The rerun of the original ranges must reproduce the stored c1 result.
        rerun = results["original ranges (rerun)"]["folds"]
        assert abs(rerun["AUPRC"].mean() - stored["c1 mean AUPRC (nested CV)"]) < 1e-6, "rerun differs from 06c"
        summary.insert(len(summary) - 2, {
            "model (features)": f"{model_name} ({feature_set})", "search": "original ranges (stored, 06c)",
            "settings tried": tuned.N_CANDIDATES,
            "AUPRC, mean +- SD (5 outer folds)": f"{stored['c1 mean AUPRC (nested CV)']:.4f} +- "
                                                 f"{stored['c1 SD AUPRC (nested CV)']:.4f}",
            "ROC-AUC, mean +- SD": f"{stored['c1 mean ROC-AUC (nested CV)']:.4f} (SD: see rerun)",
            "folds with a setting at an edge": "5 of 5", "minutes": "-"})
        wide = results["wider ranges"]["folds"]
        diff = wide["AUPRC"].to_numpy() - rerun["AUPRC"].to_numpy()
        summary[-1]["Delta AUPRC vs original, mean over folds (min to max)"] = \
            f"{diff.mean():+.4f} ({diff.min():+.4f} to {diff.max():+.4f})"
        space_lines += [f"- **{model_name} ({feature_set})**, wider ranges:"] + \
                       [f"  - `{name}`: {values}" for name, values in WIDE_SPACES[model_name].items()] + \
                       [f"  - original: " + "; ".join(f"`{k}` {v}" for k, v in tuned.SEARCH_SPACES[model_name].items())]

    summary_table = pd.DataFrame(summary).fillna("")
    lines = ["# Tuning-range check on c1 (sensitivity, c1 only)", "",
             "Written by `src/13_tuning_range_check_c1.py` (30 Nov 2026). **Only the train run c1 is read; c2 is "
             "not used.** No stored result, setting or c2 score is changed; the configurations evaluated on c2 "
             "stay those of `06c_tuned_models.py`.", "",
             "Why: in the widened nested search the random forest (B) and XGBoost (B + S) chose settings at the edge "
             "of their ranges in all 5 outer folds. This check repeats the same nested cross-validation (06c's "
             "`nested_cv`: outer 5, inner 3 folds, stratified and grouped by user, seed "
             f"{SEED}, same model builders and class weights) with ranges that go further at those edges. The "
             f"original ranges are rerun on the same folds (it reproduces the stored mean AUPRC). The wider spaces "
             f"are larger, so {N_CANDIDATES_WIDE} random settings are drawn instead of {tuned.N_CANDIDATES}. "
             f"c1 prevalence: {y.mean():.3f} ({y.sum():,} of {len(y):,} users) = chance level of AUPRC.", "",
             "## Result", "", df_to_markdown(summary_table), "",
             "Delta AUPRC is per outer fold (same folds), wider minus original rerun.", "",
             "## Search ranges", ""] + space_lines + [
             "", "## Per outer fold", "", df_to_markdown(pd.DataFrame(fold_rows)), ""]
    (RESULTS_DIR / "tuning_range_check_c1.md").write_text("\n".join(lines), encoding="utf-8")
    print(summary_table.to_string(index=False))
    print("Done. Report: results/tuning_range_check_c1.md")


if __name__ == "__main__":
    main()
