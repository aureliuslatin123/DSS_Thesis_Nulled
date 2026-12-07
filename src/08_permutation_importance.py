"""Step 8 - Permutation importance on c2 for the primary model, next to SHAP (RQ3).

The primary model (pre-declared) is refitted on all of c1 with its c1
setting, exactly as in 07_test_c2.py. Then each feature is shuffled on c2, one at a
time, PERMUTATION_REPEATS times; the drop in c2 AUPRC is that feature's importance.
SHAP (from 07) says how much a feature moves each prediction; permutation importance
says how much the ranking quality on the test run depends on it. Correlated features
share their information, so shuffling one of them costs little: a low permutation
importance does not mean the information is useless.

Outputs: results/permutation_importance_c2.md, results/figures/test_c2_rq3_permutation.png

Usage (from the project folder):
    python src/08_permutation_importance.py
"""

import importlib.util
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score

from config import RESULTS_DIR, SEED, SRC_DIR, interim_dir, set_seeds
from feature_labels import load_labels, readable
from utils import df_to_markdown

PERMUTATION_REPEATS = 10

_spec = importlib.util.spec_from_file_location("test_c2", SRC_DIR / "07_test_c2.py")
test_c2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(test_c2)


def main():
    set_seeds()
    settings = json.loads((interim_dir("final") / "supply_final_settings_c1.json").read_text(encoding="utf-8"))
    primary = settings["configurations"][settings["primary model (RQ2, RQ3)"]]
    columns, target = primary["columns"], "y_supply"
    c1, c2 = test_c2.load_run("final", "supply", "c1"), test_c2.load_run("final", "supply", "c2")
    scores, _, model = test_c2.fit_and_score(primary["model"], primary["setting"], columns, c1, c2, target)
    y = c2[target].to_numpy().astype(int)
    baseline = average_precision_score(y, scores)

    result = permutation_importance(model, c2[columns], y, scoring="average_precision",
                                    n_repeats=PERMUTATION_REPEATS, random_state=SEED, n_jobs=1)
    importance = pd.DataFrame({"feature": columns, "mean AUPRC drop": result.importances_mean,
                               "SD": result.importances_std})
    # SHAP and coefficients of the same model, for the comparison (same formulas as in 07).
    imputer, scaler, regression = (model.named_steps[name] for name in
                                   ["simpleimputer", "standardscaler", "logisticregression"])
    X_c1 = scaler.transform(imputer.transform(c1[columns]))
    X_c2 = scaler.transform(imputer.transform(c2[columns]))
    weights = regression.coef_[0][:len(columns)]               # the original columns come first
    background = X_c1[np.random.default_rng(SEED).choice(len(X_c1), size=min(1000, len(X_c1)), replace=False)]
    mean_abs_shap = np.abs((X_c2[:, :len(columns)] - background[:, :len(columns)].mean(axis=0)) * weights).mean(axis=0)
    importance["mean |SHAP|"] = mean_abs_shap
    importance["coefficient"] = weights
    importance["rank, permutation"] = importance["mean AUPRC drop"].rank(ascending=False, method="min").astype(int)
    importance["rank, SHAP"] = importance["mean |SHAP|"].rank(ascending=False, method="min").astype(int)
    importance = importance.sort_values("mean AUPRC drop", ascending=False).reset_index(drop=True)
    spearman = importance[["mean AUPRC drop", "mean |SHAP|"]].corr(method="spearman").iloc[0, 1]
    n_hurting = int((importance["mean AUPRC drop"] < 0).sum())

    # ---- Figure: top 15 by permutation importance, with SD over the repeats -------------------
    plt.rcParams.update({"font.size": 15})
    top = importance.head(15)[::-1]
    labels = load_labels()
    fig, ax = plt.subplots(figsize=(13, 9))
    ax.barh(range(len(top)), top["mean AUPRC drop"], xerr=top["SD"], color="#86b6ef",
            edgecolor="#fcfcfb", height=0.7, error_kw={"ecolor": "#0b0b0b", "capsize": 4})
    ax.set_yticks(range(len(top)), labels=[readable(name, labels) for name in top["feature"]])
    ax.axvline(0, color="#52514e", linewidth=1.2)
    ax.set_xlabel("drop in c2 AUPRC when the feature is shuffled")
    # Short lines, so the title fits next to the long feature labels.
    ax.set_title(f"Primary model: permutation importance on c2 (top 15)\n{PERMUTATION_REPEATS} shuffles per "
                 f"feature; bar = mean, line = SD\nAUPRC without shuffling: {baseline:.3f}", loc="left", fontsize=16)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color="#e1e0d9", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "figures" / "test_c2_rq3_permutation.png", dpi=200, facecolor="white")
    plt.close(fig)

    table = importance.head(20).copy()
    table["mean AUPRC drop"] = table["mean AUPRC drop"].map("{:+.4f}".format)
    table["SD"] = table["SD"].map("{:.4f}".format)
    table["mean |SHAP|"] = table["mean |SHAP|"].map("{:.4f}".format)
    table["coefficient"] = table["coefficient"].map("{:+.3f}".format)
    lines = ["# Permutation importance on c2, primary model (Step 8, RQ3)", "",
             f"Written by `src/08_permutation_importance.py`. Primary model {primary['model']} ({primary['features']}, "
             f"setting {primary['setting']}), refitted on all of c1 as in `07_test_c2.py`; c2 AUPRC without "
             f"shuffling {baseline:.3f}. Each feature shuffled {PERMUTATION_REPEATS} times on c2 (seed {SEED}); "
             "importance = mean drop in AUPRC. SHAP and coefficient of the same model next to it.", "",
             df_to_markdown(table), "",
             f"- Rank correlation (Spearman) between permutation importance and mean |SHAP| over all "
             f"{len(columns)} features: {spearman:.2f}.",
             f"- {n_hurting} features have a negative mean drop: shuffling them makes c2 slightly better, i.e. they "
             "add only noise on c2.",
             "- Correlated features share information (for example out-degree, PageRank and crime-active "
             "neighbours in the reply network), so each one alone loses little when shuffled.", "",
             "![Permutation importance](figures/test_c2_rq3_permutation.png)", ""]
    (RESULTS_DIR / "permutation_importance_c2.md").write_text("\n".join(lines), encoding="utf-8")
    print(importance.head(10)[["feature", "mean AUPRC drop", "rank, SHAP"]].to_string(index=False))
    print(f"Spearman with SHAP: {spearman:.2f}. Done. Report: results/permutation_importance_c2.md")


if __name__ == "__main__":
    main()
