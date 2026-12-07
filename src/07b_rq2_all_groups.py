"""Step 7b - RQ2 with all feature groups, separately and combined, on c2; overlap of B and S.

Added on 17 Nov 2026, after the first c2 evaluation (an addition to the pre-declared plan).
  1. The primary model (logistic regression) on seven feature sets: the four pre-declared
     sets (B, B+N, B+S, B+N+S; settings from 06c) and the three added sets (N, S, N+S;
     settings from 06d, chosen on c1 only). Each is refitted on all of c1 with its c1
     setting and scored once on c2, exactly as in 07_test_c2.py. AUPRC and ROC-AUC with
     bootstrap 95% CIs, AUPRC / prevalence, and paired-bootstrap differences against B
     (the same resamples of c2 users for every set).
  2. Overlap check. If network features add little on top of B because they carry the
     same information, then (a) the behavioural features should predict the network
     features well, and (b) the B-only and S-only scores should rank users similarly.
       (a) R^2 of each network feature from all behavioural features (linear regression
           with median imputation plus missing flags, fitted on c1; R^2 on c1 and on c2);
       (b) for each network feature, the behavioural feature with the highest |Spearman|
           correlation on c1;
       (c) Spearman correlation between the c2 scores of the B-only and S-only models
           (and of the other sets, for reference).

Outputs: results/rq2_all_groups_c2.md, results/figures/test_c2_rq2_all_groups.png

Usage (from the project folder, after 06d_rq2_extra_sets.py):
    python src/07b_rq2_all_groups.py
"""

import importlib.util
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import average_precision_score, r2_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from config import BOOTSTRAP_B, RESULTS_DIR, SEED, SRC_DIR, interim_dir, set_seeds
from utils import df_to_markdown

_spec = importlib.util.spec_from_file_location("test_c2", SRC_DIR / "07_test_c2.py")
test_c2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(test_c2)

TARGET = "y_supply"
SET_ORDER = ["B", "N", "S", "N + S", "B + N", "B + S", "B + N + S"]
ADDED_SETS = {"N", "S", "N + S"}           # added after the first c2 evaluation


def overlap_r2(c1, c2, behavioural, network):
    """R^2 of each network feature from all behavioural features (fitted on c1)."""
    rows = []
    for column in network:
        train, test = c1[c1[column].notna()], c2[c2[column].notna()]
        model = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                              LinearRegression())
        model.fit(train[behavioural], train[column])
        rows.append({"network feature": column,
                     "R^2 c1": r2_score(train[column], model.predict(train[behavioural])),
                     "R^2 c2": r2_score(test[column], model.predict(test[behavioural]))})
    return pd.DataFrame(rows)


def strongest_partner(c1, behavioural, network):
    """For each network feature: the behavioural feature with the highest |Spearman| on c1."""
    correlations = c1[behavioural + network].corr(method="spearman").loc[network, behavioural]
    rows = []
    for column in network:
        partner = correlations.loc[column].abs().fillna(0).idxmax()     # a constant column has no correlation
        rows.append({"network feature": column, "most correlated behavioural feature": partner,
                     "Spearman c1": correlations.loc[column, partner]})
    return pd.DataFrame(rows)


def figure_all_groups(rows, prevalence, path):
    """Thesis figure. (a) c2 (2016 test) AUPRC per feature set with 95% CI; (b) paired
    Delta AUPRC against B. Filled = pre-declared set, open = added after the first c2
    results (post-hoc). Same style as the RQ1 figure: 7 x 7 inches, fonts 9-10, 300 dpi,
    legend symbols in neutral grey. Fonts are set only inside this figure."""
    blue, grey = "#2a78d6", "#52514e"
    with plt.rc_context({"font.size": 9, "axes.titlesize": 10, "axes.labelsize": 10, "legend.fontsize": 9,
                         "xtick.labelsize": 9, "ytick.labelsize": 9}):
        fig, axes = plt.subplots(2, 1, figsize=(7, 7))
        for i, row in enumerate(rows):
            added = row["features"] in ADDED_SETS
            style = {"fmt": "o", "color": blue, "markersize": 6, "capsize": 3, "linewidth": 1.5,
                     "markerfacecolor": "white" if added else blue, "markeredgewidth": 1.5}
            low, high = row["AUPRC ci"]
            axes[0].errorbar(row["AUPRC"], i, xerr=[[row["AUPRC"] - low], [high - row["AUPRC"]]], **style)
            if row["features"] != "B":
                low, high = row["delta ci"]
                axes[1].errorbar(row["delta"], i, xerr=[[row["delta"] - low], [high - row["delta"]]], **style)
        # Reference lines; their labels sit in a free strip above the first row (y = -0.8).
        axes[0].axvline(prevalence, color=grey, linestyle="--", linewidth=1)
        axes[0].text(prevalence, -0.8, " chance", color=grey, fontsize=9, va="center")
        axes[1].axvline(0, color=grey, linestyle="--", linewidth=1)
        axes[1].text(0, 0, " B = reference", color=grey, fontsize=9, va="center")
        axes[0].set_xlabel("AUPRC (2016 test, 95% CI)")
        axes[0].set_title("(a) AUPRC per feature set", loc="left")
        axes[1].set_xlabel("ΔAUPRC vs B (paired bootstrap, 95% CI)")
        axes[1].set_title("(b) Difference with behavioural features (B)", loc="left")
        for ax in axes:
            ax.set_yticks(range(len(rows)), labels=[r["features"] for r in rows])
            ax.set_ylim(len(rows) - 0.5, -1.2)          # inverted: first row at the top, room for the labels
            test_c2.style_axis(ax)
        # Legend symbols in neutral grey: they mark the kind of set, not a colour of the data.
        symbol = {"marker": "o", "markersize": 6, "linewidth": 1.5, "markeredgewidth": 1.5, "color": grey}
        handles = [matplotlib.lines.Line2D([], [], markerfacecolor=grey, **symbol),
                   matplotlib.lines.Line2D([], [], markerfacecolor="white", **symbol)]
        labels = ["pre-declared", "post-hoc (added after the first 2016 results)"]
        fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        fig.savefig(path, dpi=300, facecolor="white")
        plt.close(fig)


def main():
    set_seeds()
    declared = json.loads((interim_dir("final") / "supply_final_settings_c1.json").read_text(encoding="utf-8"))
    added = json.loads((interim_dir("final") / "supply_final_settings_rq2_extra_c1.json").read_text(encoding="utf-8"))
    model_name = declared["configurations"][declared["primary model (RQ2, RQ3)"]]["model"]
    configurations = {c["features"]: c for c in declared["configurations"].values() if c["model"] == model_name}
    configurations.update({c["features"]: c for c in added["configurations"].values()})

    c1, c2 = test_c2.load_run("final", "supply", "c1"), test_c2.load_run("final", "supply", "c2")
    y = c2[TARGET].to_numpy().astype(int)
    prevalence, c1_prevalence = y.mean(), c1[TARGET].mean()
    draws = test_c2.bootstrap_draws(len(y))

    # ---- 1. All seven feature sets on c2 ---------------------------------------------------------
    scores = {}
    for set_name in SET_ORDER:
        configuration = configurations[set_name]
        scores[set_name], _, _ = test_c2.fit_and_score(model_name, configuration["setting"], configuration["columns"],
                                                       c1, c2, TARGET)
        print(f"{set_name}: AUPRC c2 {average_precision_score(y, scores[set_name]):.3f}", flush=True)
    rows, table = [], []
    for set_name in SET_ORDER:
        configuration, s = configurations[set_name], scores[set_name]
        auprc, roc = average_precision_score(y, s), roc_auc_score(y, s)
        auprc_draws = test_c2.metric_draws(y, s, draws, average_precision_score)
        row = {"features": set_name, "AUPRC": auprc, "AUPRC ci": test_c2.interval(auprc_draws)}
        entry = {"features": set_name, "status": "added" if set_name in ADDED_SETS else "pre-declared",
                 "number of features": len(configuration["columns"]), "setting (from c1)": str(configuration["setting"]),
                 "c1 CV AUPRC (x chance)": f"{configuration['c1 mean AUPRC (nested CV)']:.3f} "
                                           f"({configuration['c1 mean AUPRC (nested CV)'] / c1_prevalence:.2f})",
                 "c1 CV ROC-AUC": f"{configuration['c1 mean ROC-AUC (nested CV)']:.3f}",
                 "AUPRC c2 (95% CI)": test_c2.with_ci(auprc, auprc_draws),
                 "x chance c2": f"{auprc / prevalence:.2f}",
                 "ROC-AUC c2 (95% CI)": test_c2.with_ci(roc, test_c2.metric_draws(y, s, draws, roc_auc_score))}
        if set_name == "B":
            entry["Delta AUPRC vs B (95% CI)"] = entry["Delta ROC-AUC vs B (95% CI)"] = "reference"
        else:
            for metric, label in [(average_precision_score, "AUPRC"), (roc_auc_score, "ROC-AUC")]:
                point, differences = test_c2.paired_difference(y, s, scores["B"], draws, metric)
                low, high = test_c2.interval(differences)
                entry[f"Delta {label} vs B (95% CI)"] = (f"{point:+.4f} ({low:+.4f} to {high:+.4f})"
                                                         + (" *" if low > 0 or high < 0 else ""))
                if label == "AUPRC":
                    row.update({"delta": point, "delta ci": (low, high)})
        rows.append(row)
        table.append(entry)
    figure_all_groups(rows, prevalence, RESULTS_DIR / "figures" / "test_c2_rq2_all_groups.png")

    # ---- 2. Overlap of behavioural and network features --------------------------------------------
    behavioural = configurations["B"]["columns"]
    network = configurations["S"]["columns"]
    r2 = overlap_r2(c1, c2, behavioural, network)
    partners = strongest_partner(c1, behavioural, network)
    overlap = r2.merge(partners, on="network feature")
    score_correlation = pd.DataFrame(scores).corr(method="spearman")
    print(f"R^2 of network features from B: median c1 {r2['R^2 c1'].median():.2f}, c2 {r2['R^2 c2'].median():.2f}; "
          f"Spearman B-only vs S-only scores {score_correlation.loc['B', 'S']:.2f}", flush=True)
    overlap_table = overlap.sort_values("R^2 c1", ascending=False).copy()
    for column in ["R^2 c1", "R^2 c2", "Spearman c1"]:
        overlap_table[column] = overlap_table[column].map("{:.2f}".format)

    lines = ["# RQ2 with all feature groups, and the overlap of behavioural and network features", "",
             f"Written by `src/07b_rq2_all_groups.py`. Primary model: {model_name}. The sets N, S and N + S were "
             "**added on 17 Nov 2026, after the first c2 evaluation**, to complete the original RQ2 plan "
             "(\"separately and combined\"). Their settings were chosen on c1 only with the same "
             "nested cross-validation (`src/06d_rq2_extra_sets.py`); the pre-declared sets and their settings are "
             f"unchanged. Every set is refitted on all of c1 and scored once on c2 ({len(y):,} users, {y.sum():,} "
             f"positives, chance AUPRC {prevalence:.3f}; c1 chance {c1_prevalence:.3f}). 95% CIs: {BOOTSTRAP_B:,} "
             f"bootstrap resamples of c2 users (seed {SEED}), the same for every set, so the differences against B "
             "are paired. * = the CI excludes 0.", "",
             "B = behavioural, N = NLP (own text and thread context), S = reply and PM network.", "",
             "## All feature sets on c2", "", df_to_markdown(pd.DataFrame(table)), "",
             "![RQ2, all groups](figures/test_c2_rq2_all_groups.png)", "",
             "## Do network features overlap with behavioural features?", "",
             f"R^2 of each network feature predicted from all {len(behavioural)} behavioural features (linear "
             "regression, fitted on c1; the c2 value is out of time). Median R^2: "
             f"c1 {r2['R^2 c1'].median():.2f}, c2 {r2['R^2 c2'].median():.2f}; range c1 {r2['R^2 c1'].min():.2f} to "
             f"{r2['R^2 c1'].max():.2f}. {int((r2['R^2 c1'] >= 0.5).sum())} of {len(network)} network features have "
             "R^2 >= 0.5 on c1.", "",
             df_to_markdown(overlap_table), "",
             "Spearman correlation between the c2 scores of the seven models (how similarly they rank users):", "",
             df_to_markdown(score_correlation.round(2).reset_index().rename(columns={"index": "features"})), ""]
    (RESULTS_DIR / "rq2_all_groups_c2.md").write_text("\n".join(lines), encoding="utf-8")
    print("Done. Report: results/rq2_all_groups_c2.md")


if __name__ == "__main__":
    main()
