"""Step 6d - RQ2 completion: tune the primary model on N only, S only and N + S, inside c1.

Added on 17 Nov 2026, after the first c2 evaluation (an addition to the pre-declared plan). RQ2
asks for the feature groups "separately and combined"; the pre-declared plan only had
B, B+N, B+S and B+N+S. This script adds N, S and N+S for the primary model (logistic
regression), with exactly the same procedure as 06c_tuned_models.py:
  - nested cross-validation inside c1 (outer 5, inner 3 folds, stratified, grouped by
    user) for the reported c1 AUPRC and ROC-AUC;
  - the final setting for c2 from the same search on all of c1 (3 folds).
Only c1 is read here. The settings are written to a separate file, so the pre-declared
settings file of 06c is not changed.

Output: data/interim/final/supply_final_settings_rq2_extra_c1.json

Usage (from the project folder):
    python src/06d_rq2_extra_sets.py
"""

import importlib.util
import json
import time

from config import SEED, SRC_DIR, interim_dir, set_seeds

_spec = importlib.util.spec_from_file_location("tuned", SRC_DIR / "06c_tuned_models.py")
tuned = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tuned)
_spec = importlib.util.spec_from_file_location("test_c2", SRC_DIR / "07_test_c2.py")
test_c2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(test_c2)

TARGET = "y_supply"


def main():
    set_seeds()
    settings = json.loads((interim_dir("final") / "supply_final_settings_c1.json").read_text(encoding="utf-8"))
    model_name = settings["configurations"][settings["primary model (RQ2, RQ3)"]]["model"]
    make_model, candidates = tuned.MODELS[model_name]

    c1 = test_c2.load_run("final", "supply", "c1")          # c1 only: c2 is not read in this script
    nlp = [c for c in c1.columns if c.startswith("nlp_")]
    sna = [c for c in c1.columns if c.startswith("sna_")]
    feature_sets = {"N": nlp, "S": sna, "N + S": nlp + sna}
    X_all, y = c1, c1[TARGET].to_numpy().astype(int)
    groups = c1["user_id"].to_numpy()
    print(f"{model_name}; c1: {len(y):,} users, {y.sum():,} positives; sets: "
          + ", ".join(f"{k} ({len(v)})" for k, v in feature_sets.items()), flush=True)

    configurations = {}
    for set_name, columns in feature_sets.items():
        started = time.time()
        fold_results, _ = tuned.nested_cv(make_model, candidates, X_all[columns], y, groups)
        final_params, _ = tuned.final_setting(make_model, candidates, X_all[columns], y, groups)
        configurations[f"{model_name} | {set_name}"] = {
            "model": model_name, "features": set_name, "columns": columns, "setting": final_params,
            "c1 mean AUPRC (nested CV)": float(fold_results["AUPRC"].mean()),
            "c1 SD AUPRC (nested CV)": float(fold_results["AUPRC"].std()),
            "c1 mean ROC-AUC (nested CV)": float(fold_results["ROC-AUC"].mean()),
            "c1 mean prevalence (outer folds)": float(fold_results["prevalence"].mean()),
            "final setting at an edge": tuned.at_edge(model_name, final_params)}
        print(f"  {set_name}: c1 AUPRC {fold_results['AUPRC'].mean():.3f} +/- {fold_results['AUPRC'].std():.3f}, "
              f"ROC-AUC {fold_results['ROC-AUC'].mean():.3f}; final setting {final_params} "
              f"({time.time() - started:.0f} s)", flush=True)

    out = interim_dir("final") / "supply_final_settings_rq2_extra_c1.json"
    with open(out, "w", encoding="utf-8") as file:
        json.dump({"added": "17 Nov 2026, after the first c2 evaluation", "seed": SEED,
                   "configurations": configurations}, file, indent=1, default=str)
    print(f"Done. Settings: {out}")


if __name__ == "__main__":
    main()
