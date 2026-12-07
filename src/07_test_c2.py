"""Step 7 - The pre-declared evaluation on the test run c2 (Phase 5; RQ1, RQ2, RQ3).

Everything below was declared on 17 Nov 2026, before c2 was used.
Every model is refitted on ALL of c1 with the setting chosen on c1 (06c_tuned_models.py,
data/interim/final/supply_final_settings_c1.json) and scored once on c2. No setting,
threshold or feature choice is changed after seeing c2.

  RQ1  the best configuration per algorithm (LR, RF, XGBoost, MLP), each with its best
       feature set on c1: AUPRC, ROC-AUC, F1 (threshold chosen on c1), precision@k;
       bootstrap 95% CIs (B = BOOTSTRAP_B, resampling c2 users) and a paired bootstrap for
       every difference between algorithms; the validation-to-test gap. The two
       pre-declared heuristic baselines (grey-share slope, recent volume) are added to
       the RQ1 table (added to the table on 18 Nov 2026; fixed rules, nothing fitted).
  RQ2  the primary model (LR) on B, B+N, B+S, B+N+S, each with its own c1 setting; paired
       bootstrap Delta AUPRC against B.
  RQ3  coefficients and SHAP of the primary model; confusion matrix at the c1 threshold;
       FPR / FNR for new vs long-term users, for crime consumers vs non-consumers, and for
       users in both runs vs c2-only users; SHAP of false negatives vs true positives.
  Pre-declared secondary analyses (primary model, its c1 setting):
       secondary target (crime thread with >= 3 repliers) scored with the main scores;
       sensitivity target >= 2 crime threads; tier variant 'requests as grey';
       the entry design (its own cohort and target, its own B+N+S features).

Outputs: results/test_c2.md, figures in results/figures/test_c2_*.png, and the c2 scores
in data/interim/final/supply_test_scores_c2.parquet.

Usage (from the project folder):
    python src/07_test_c2.py
"""

import importlib.util
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score, precision_recall_curve,
                             roc_auc_score, roc_curve)

from config import BOOTSTRAP_B, CI_LEVEL, DESIGNS, RESULTS_DIR, RUNS, SEED, SRC_DIR, TOP_K, interim_dir, set_seeds
from feature_labels import load_labels, readable
from utils import df_to_markdown

# The model builders, folds and threshold rule of the tuning step, so models are built the same way.
_spec = importlib.util.spec_from_file_location("tuned", SRC_DIR / "06c_tuned_models.py")
tuned = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tuned)
# The pre-declared heuristic baselines (fixed rules), with the definitions of the pilot step.
_spec = importlib.util.spec_from_file_location("heuristics", SRC_DIR / "06_models.py")
heuristics = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(heuristics)

FIGURE_DIR = RESULTS_DIR / "figures"
ALGORITHM_COLOURS = {"Logistic regression": "#2a78d6", "Random forest": "#eb6834",
                     "XGBoost": "#1baf7a", "MLP": "#8a5cc4"}
ALGORITHM_MARKERS = {"Logistic regression": "o", "Random forest": "s", "XGBoost": "^", "MLP": "D"}
plt.rcParams.update({"font.size": 15, "axes.titlesize": 17, "axes.labelsize": 15, "legend.fontsize": 13,
                     "xtick.labelsize": 13, "ytick.labelsize": 13})


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_run(tiers, design, run):
    """Features (all groups) and labels of one run, one row per cohort user."""
    data_dir = interim_dir(tiers)
    prefix = DESIGNS[design]["prefix"]
    features = pd.read_parquet(data_dir / f"{prefix}features_{run}.parquet")
    for extra in ["nlp", "ctx", "sna"]:
        features = features.merge(pd.read_parquet(data_dir / f"{prefix}features_{extra}_{run}.parquet"),
                                  on=["user_id", "run"], validate="one_to_one")
    labels = pd.read_parquet(data_dir / f"{DESIGNS[design]['labels']}_{run}.parquet")
    data = features.merge(labels, on=["user_id", "run"], validate="one_to_one")
    assert len(data) == len(features) == len(labels)
    # Leakage rule: every feature looks only at activity before this run's cut-off.
    for column in [c for c in data.columns if c.startswith("meta_last_feature_month")]:
        assert data[column].max() < pd.Timestamp(RUNS[run]["cutoff"])
    return data


def fit_and_score(model_name, setting, columns, train, test, target):
    """Refit one configuration on all of c1 and score c2. The F1 threshold is chosen on c1:
    the threshold with the best F1 on c1 out-of-fold scores (3 user-grouped folds) of the
    same setting. Returns the c2 scores, the threshold and the fitted model."""
    make_model, _ = tuned.MODELS[model_name]
    X, y, groups = train[columns], train[target].to_numpy().astype(int), train["user_id"].to_numpy()
    out_of_fold = np.full(len(y), np.nan)
    for train_index, valid_index in tuned.folds(tuned.INNER_FOLDS, X, y, groups):
        model = make_model(setting, y[train_index])
        model.fit(X.iloc[train_index], y[train_index])
        out_of_fold[valid_index] = model.predict_proba(X.iloc[valid_index])[:, 1]
    threshold = tuned.best_f1_threshold(y, out_of_fold)
    model = make_model(setting, y)
    model.fit(X, y)
    return model.predict_proba(test[columns])[:, 1], threshold, model


# ---------------------------------------------------------------------------
# Metrics and bootstrap
# ---------------------------------------------------------------------------
def precision_at_k(y, scores, k, tie_breaker):
    order = np.lexsort((tie_breaker, -scores))
    return y[order[:k]].mean()


def bootstrap_draws(n, seed=SEED):
    """The same B resamples of the test users for every model, so differences are paired."""
    rng = np.random.default_rng(seed)
    return [rng.integers(0, n, size=n) for _ in range(BOOTSTRAP_B)]


def interval(values):
    tail = 100 * (1 - CI_LEVEL) / 2
    return np.percentile(values, tail), np.percentile(values, 100 - tail)


def with_ci(value, values, digits=3):
    low, high = interval(values)
    return f"{value:.{digits}f} ({low:.{digits}f} to {high:.{digits}f})"


def metric_draws(y, scores, draws, metric):
    return np.array([metric(y[d], scores[d]) for d in draws])


def paired_difference(y, scores_a, scores_b, draws, metric=average_precision_score):
    """Point difference a - b, its bootstrap CI, and the share of resamples where a <= b."""
    differences = np.array([metric(y[d], scores_a[d]) - metric(y[d], scores_b[d]) for d in draws])
    return metric(y, scores_a) - metric(y, scores_b), differences


# ---------------------------------------------------------------------------
# Figures (large fonts, subplots stacked vertically)
# ---------------------------------------------------------------------------
def style_axis(ax):
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_color("#c3c2b7")
    ax.grid(axis="x", color="#e1e0d9", linewidth=0.8)
    ax.set_axisbelow(True)


def figure_rq1(rows, prevalence_c1, path):
    """Thesis figure: AUPRC and AUROC on c2 (2016 test) with 95% CIs per algorithm, next to
    the c1 (2015) cross-validation mean. Chance: dashed = 2016 prevalence (AUPRC) or 0.5
    (AUROC); dotted = 2015 prevalence, the chance level of the c1 AUPRC values.
    7 x 7 inches, fonts 9-10, 300 dpi. Fonts are set only inside this figure."""
    grey = "#52514e"
    with plt.rc_context({"font.size": 9, "axes.titlesize": 10, "axes.labelsize": 10, "legend.fontsize": 9,
                         "xtick.labelsize": 9, "ytick.labelsize": 9}):
        fig, axes = plt.subplots(2, 1, figsize=(7, 7))
        names = [r["model"] for r in rows]
        panels = [(axes[0], "AUPRC", "AUPRC", "(a) AUPRC", rows[0]["prevalence c2"], "2016 chance"),
                  (axes[1], "ROC-AUC", "AUROC", "(b) AUROC", 0.5, "chance")]
        for ax, metric, axis_label, title, chance, chance_label in panels:
            for i, row in enumerate(rows):
                colour = ALGORITHM_COLOURS[row["model"]]
                low, high = row[f"{metric} c2 ci"]
                ax.errorbar(row[f"{metric} c2"], i, xerr=[[row[f"{metric} c2"] - low], [high - row[f"{metric} c2"]]],
                            fmt=ALGORITHM_MARKERS[row["model"]], color=colour, markersize=6, capsize=3,
                            linewidth=1.5)
                ax.plot(row[f"{metric} c1"], i, marker="|", markersize=14, markeredgewidth=2, color=grey,
                        linestyle="none")
            # Chance labels sit in a free strip above the first row (y = -0.8).
            ax.axvline(chance, color=grey, linestyle="--", linewidth=1)
            ax.text(chance, -0.8, f"{chance_label} ", color=grey, fontsize=9, ha="right", va="center")
            if metric == "AUPRC":
                ax.axvline(prevalence_c1, color=grey, linestyle=":", linewidth=1)
                ax.text(prevalence_c1, -0.8, " 2015 chance", color=grey, fontsize=9, ha="left", va="center")
            ax.set_yticks(range(len(rows)))
            ax.set_yticklabels([f"{n}\n({r['features']})" for n, r in zip(names, rows)])
            ax.set_ylim(len(rows) - 0.5, -1.2)          # inverted: first row at the top, room for the labels
            ax.set_xlabel(axis_label)
            ax.set_title(title, loc="left")
            style_axis(ax)
        # Legend symbols in neutral grey: they stand for all algorithms, not for the first one.
        handles = [matplotlib.lines.Line2D([], [], marker="|", markersize=14, markeredgewidth=2, color=grey,
                                           linestyle="none"),
                   matplotlib.lines.Line2D([], [], marker="o", markersize=6, linewidth=1.5, color=grey)]
        labels = ["2015 cross-validation mean", "2016 test, 95% CI"]
        fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)     # below the panels, over no data
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        fig.savefig(path, dpi=300, facecolor="white")
        plt.close(fig)


def figure_curves(y, scores_by_model, labels_by_model, path):
    """Precision-recall curves (top) and ROC curves (bottom) on c2."""
    fig, axes = plt.subplots(2, 1, figsize=(9.5, 13))
    for name, scores in scores_by_model.items():
        colour = ALGORITHM_COLOURS[name]
        precision, recall, _ = precision_recall_curve(y, scores)
        axes[0].plot(recall, precision, color=colour, linewidth=2.5, label=labels_by_model[name])
        fpr, tpr, _ = roc_curve(y, scores)
        axes[1].plot(fpr, tpr, color=colour, linewidth=2.5, label=labels_by_model[name])
    axes[0].axhline(y.mean(), color="#52514e", linestyle="--", linewidth=1.5, label=f"chance ({y.mean():.3f})")
    axes[1].plot([0, 1], [0, 1], color="#52514e", linestyle="--", linewidth=1.5, label="chance")
    axes[0].set(xlabel="Recall", ylabel="Precision")
    axes[0].set_title("Precision-recall curves, test run c2", loc="left")
    axes[1].set(xlabel="False positive rate", ylabel="True positive rate")
    axes[1].set_title("ROC curves, test run c2", loc="left")
    for ax in axes:
        style_axis(ax)
        ax.grid(axis="y", color="#e1e0d9", linewidth=0.8)
        ax.legend(frameon=False, loc="upper right" if ax is axes[0] else "lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def figure_rq2(rows, path):
    """Delta AUPRC on c2 against B, with paired-bootstrap 95% CIs."""
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for i, row in enumerate(rows):
        low, high = row["ci"]
        ax.errorbar(row["delta"], i, xerr=[[row["delta"] - low], [high - row["delta"]]], fmt="o", color="#2a78d6",
                    markersize=11, capsize=6, linewidth=2.5)
    ax.axvline(0, color="#52514e", linestyle="--", linewidth=1.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r["features"] for r in rows])
    ax.invert_yaxis()
    ax.set_xlabel("Delta AUPRC against B (c2)")
    ax.set_title("RQ2: what NLP and network features add, primary model", loc="left")
    style_axis(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


# Thesis labels and order of the error-analysis subgroups: (split heading, [(group in the data, label)]).
ERROR_GROUPS = [("Tenure", [("new (joined in the feature window)", "New (joined in feature window)"),
                            ("long-term (joined before it)", "Long-term")]),
                ("Crime consumption", [("consumer (replied in crime threads)", "Consumers"),
                                       ("non-consumer", "Non-consumers")]),
                ("Cohort", [("c2 only", "Only in 2016 cohort"),
                            ("in both runs (also in the c1 cohort)", "Also in 2015 cohort")])]


def figure_error_rates(rows, flag_rate, path):
    """Thesis appendix figure: (a) false negative rate and (b) false positive rate per
    subgroup on c2, with 95% bootstrap CIs, grouped under a heading per split. Dashed line =
    random flagging at the same overall flag rate (FNR = 1 - flag rate, FPR = flag rate).
    7 x 6 inches, fonts 9-10, 300 dpi, no figure title. Fonts are set only inside this figure."""
    grey = "#52514e"
    by_group = {r["group"]: r for r in rows}
    # y positions: a heading row (no bar) above each split, then its two groups, then a gap.
    tick_positions, tick_labels, bars = [], [], []
    y = 0
    for heading, groups in ERROR_GROUPS:
        tick_positions.append(y)
        tick_labels.append(heading)
        for group, label in groups:
            y += 1
            tick_positions.append(y)
            tick_labels.append(label)
            bars.append((y, by_group[group]))
        y += 1.5
    with plt.rc_context({"font.size": 9, "axes.titlesize": 10, "axes.labelsize": 10,
                         "xtick.labelsize": 9, "ytick.labelsize": 9}):
        fig, axes = plt.subplots(2, 1, figsize=(7, 6), sharex=True)
        panels = [(axes[0], "FNR", "(a) False negative rate", 1 - flag_rate),
                  (axes[1], "FPR", "(b) False positive rate", flag_rate)]
        for ax, column, title, random_rate in panels:
            positions = [p for p, _ in bars]
            values = [r[column] for _, r in bars]
            low = [r[column] - r[f"{column} ci"][0] for _, r in bars]
            high = [r[f"{column} ci"][1] - r[column] for _, r in bars]
            ax.barh(positions, values, color="#86b6ef", edgecolor="#fcfcfb", height=0.7)
            ax.errorbar(values, positions, xerr=[low, high], fmt="none", color="#0b0b0b", capsize=3, linewidth=1.2)
            ax.axvline(random_rate, color=grey, linestyle="--", linewidth=1)
            ax.text(random_rate, 0, " random", color=grey, fontsize=9, va="center")   # in the first heading row
            ax.set_yticks(tick_positions, labels=tick_labels)
            for tick, label in zip(ax.get_yticklabels(), tick_labels):
                if label in [heading for heading, _ in ERROR_GROUPS]:
                    tick.set_fontweight("bold")
            ax.tick_params(axis="y", length=0)
            ax.set_ylim(y - 1, -0.6)                # inverted: first heading at the top
            ax.set_title(title, loc="left")
            style_axis(ax)
        axes[1].set_xlabel("rate (2016 test, 95% CI)")
        fig.tight_layout()
        fig.savefig(path, dpi=300, facecolor="white")
        plt.close(fig)


def figure_coefficients(coefficients, path, n=15):
    top = coefficients.reindex(coefficients.abs().sort_values(ascending=False).index).head(n)[::-1]
    labels = load_labels()
    fig, ax = plt.subplots(figsize=(13, 9))
    colours = ["#2a78d6" if value > 0 else "#eb6834" for value in top]
    ax.barh(range(len(top)), top.to_numpy(), color=colours, height=0.7)
    ax.set_yticks(range(len(top)), labels=[readable(name, labels) for name in top.index])
    ax.axvline(0, color="#52514e", linewidth=1.2)
    ax.set_xlabel("standardised coefficient (log-odds per SD)")
    ax.set_title(f"Primary model: {n} largest coefficients\n(blue raises, orange lowers the predicted risk)", loc="left")
    style_axis(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def figure_shap(shap_values, X_shap, path, n=15):
    """Thesis figure: SHAP beeswarm of the primary model on c2 (top n features), no title
    (the caption carries it), 7 x 6 inches, font size 9 for names and ticks, 300 dpi."""
    labels = load_labels()
    # One label written out for this figure: the flag "days to first thread is missing" means
    # that the user started no thread before the cut-off.
    figure_labels = {"missing: beh_tt_days_to_first_thread": "Never started a thread (missing indicator)"}
    X_shap = X_shap.rename(columns=lambda name: figure_labels.get(name) or readable(name, labels))
    shap.summary_plot(shap_values, X_shap, max_display=n, show=False, plot_size=(7, 6))
    fig = plt.gcf()
    ax, colour_bar = fig.axes[0], fig.axes[1]
    ax.set_xlabel("SHAP value (effect on log-odds of escalation)", fontsize=10)
    ax.tick_params(labelsize=9)
    # The axis is narrow (long feature names): a tick every 0.4 with short labels (-0.4, 0, 0.4, 0.8).
    ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.4))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    colour_bar.tick_params(labelsize=9)                       # "Low" / "High"
    colour_bar.set_ylabel("Feature value", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
def main():
    set_seeds()
    settings = json.loads((interim_dir("final") / "supply_final_settings_c1.json").read_text(encoding="utf-8"))
    configurations = settings["configurations"]
    best_per_algorithm = settings["best per algorithm (RQ1)"]
    primary_key = settings["primary model (RQ2, RQ3)"]
    primary = configurations[primary_key]
    target, secondary = DESIGNS["supply"]["target"], DESIGNS["supply"]["secondary"]

    c1, c2 = load_run("final", "supply", "c1"), load_run("final", "supply", "c2")
    y = c2[target].to_numpy().astype(int)
    y_secondary = c2[secondary].to_numpy().astype(int)
    draws = bootstrap_draws(len(y))
    tie_breaker = np.random.default_rng(SEED).random(len(y))
    lines = ["# Test run c2: the pre-declared evaluation (Phase 5)", "",
             f"Written by `src/07_test_c2.py`. Plan declared on 17 Nov 2026, before c2 was used. "
             f"Supply design, final LLM tiers. c1: {len(c1):,} users ({c1[target].mean():.2%} positives); c2: "
             f"{len(y):,} users, {y.sum():,} positives ({y.mean():.2%}). Every model is refitted on all of c1 with "
             f"the setting chosen on c1 and scored once on c2. 95% CIs: {BOOTSTRAP_B:,} bootstrap resamples of the "
             f"c2 users (seed {SEED}), the same resamples for every model (paired).", "",
             "AUPRC depends on the prevalence, and the prevalence differs between c1 and c2; AUPRC / prevalence "
             "and ROC-AUC (chance 0.5 in both runs) are therefore given next to it.", ""]

    # ---- RQ1 ---------------------------------------------------------------------------------
    rq1, scores_by_model, labels_by_model, thresholds = [], {}, {}, {}
    for model_name, key in best_per_algorithm.items():
        configuration = configurations[key]
        scores, threshold, _ = fit_and_score(model_name, configuration["setting"], configuration["columns"],
                                             c1, c2, target)
        scores_by_model[model_name], thresholds[model_name] = scores, threshold
        labels_by_model[model_name] = f"{model_name} ({configuration['features']})"
        auprc_draws = metric_draws(y, scores, draws, average_precision_score)
        roc_draws = metric_draws(y, scores, draws, roc_auc_score)
        predicted = scores >= threshold
        f1_draws = np.array([f1_score(y[d], predicted[d]) for d in draws])
        rq1.append({"model": model_name, "features": configuration["features"], "prevalence c2": y.mean(),
                    "AUPRC c1": configuration["c1 mean AUPRC (nested CV)"],
                    "ROC-AUC c1": configuration["c1 mean ROC-AUC (nested CV)"],
                    "AUPRC c2": average_precision_score(y, scores), "AUPRC c2 ci": interval(auprc_draws),
                    "ROC-AUC c2": roc_auc_score(y, scores), "ROC-AUC c2 ci": interval(roc_draws),
                    "F1 c2": f1_score(y, predicted), "F1 c2 ci": interval(f1_draws), "threshold": threshold,
                    "precision@k": " / ".join(f"{precision_at_k(y, scores, k, tie_breaker):.3f}" for k in TOP_K)})
        print(f"RQ1 {model_name}: AUPRC c2 {rq1[-1]['AUPRC c2']:.3f}, ROC-AUC {rq1[-1]['ROC-AUC c2']:.3f}", flush=True)
    algorithm_rows = list(rq1)          # the figure and the pairwise tests compare the algorithms only
    # The two pre-declared heuristic baselines (Step 6, 06_models.py): fixed rules, nothing is
    # fitted. Their c1 value is computed on the whole c1 cohort (no training, so no folds are
    # needed) and their F1 threshold is the best-F1 threshold on c1, as for the models.
    y_c1 = c1[target].to_numpy().astype(int)
    for rule_name, rule in heuristics.HEURISTICS.items():
        scores_c1, scores = rule(None, None, c1), rule(None, None, c2)
        threshold = tuned.best_f1_threshold(y_c1, scores_c1)
        predicted = scores >= threshold
        rq1.append({"model": rule_name, "features": "one feature, no training", "prevalence c2": y.mean(),
                    "AUPRC c1": average_precision_score(y_c1, scores_c1), "ROC-AUC c1": roc_auc_score(y_c1, scores_c1),
                    "AUPRC c2": average_precision_score(y, scores),
                    "AUPRC c2 ci": interval(metric_draws(y, scores, draws, average_precision_score)),
                    "ROC-AUC c2": roc_auc_score(y, scores),
                    "ROC-AUC c2 ci": interval(metric_draws(y, scores, draws, roc_auc_score)),
                    "F1 c2": f1_score(y, predicted),
                    "F1 c2 ci": interval(np.array([f1_score(y[d], predicted[d]) for d in draws])),
                    "threshold": threshold,
                    "precision@k": " / ".join(f"{precision_at_k(y, scores, k, tie_breaker):.3f}" for k in TOP_K)})
        print(f"RQ1 {rule_name}: AUPRC c2 {rq1[-1]['AUPRC c2']:.3f}", flush=True)
    c1_prevalence = c1[target].mean()
    rq1_table = pd.DataFrame([{
        "model (features)": f"{r['model']} ({r['features']})",
        "AUPRC c2 (95% CI)": f"{r['AUPRC c2']:.3f} ({r['AUPRC c2 ci'][0]:.3f} to {r['AUPRC c2 ci'][1]:.3f})",
        "AUPRC / prevalence c2": f"{r['AUPRC c2'] / y.mean():.2f}",
        "ROC-AUC c2 (95% CI)": f"{r['ROC-AUC c2']:.3f} ({r['ROC-AUC c2 ci'][0]:.3f} to {r['ROC-AUC c2 ci'][1]:.3f})",
        "F1 c2 (95% CI)": f"{r['F1 c2']:.3f} ({r['F1 c2 ci'][0]:.3f} to {r['F1 c2 ci'][1]:.3f})",
        "threshold (from c1)": f"{r['threshold']:.3f}",
        f"precision@{'/'.join(map(str, TOP_K))} c2": r["precision@k"]} for r in rq1])
    gap_table = pd.DataFrame([{
        "model (features)": f"{r['model']} ({r['features']})",
        "AUPRC c1 (CV mean)": f"{r['AUPRC c1']:.3f}", "AUPRC c2": f"{r['AUPRC c2']:.3f}",
        "gap (c2 - c1)": f"{r['AUPRC c2'] - r['AUPRC c1']:+.3f}",
        "AUPRC / prevalence c1": f"{r['AUPRC c1'] / c1_prevalence:.2f}",
        "AUPRC / prevalence c2": f"{r['AUPRC c2'] / y.mean():.2f}",
        "ROC-AUC c1": f"{r['ROC-AUC c1']:.3f}", "ROC-AUC c2": f"{r['ROC-AUC c2']:.3f}",
        "ROC-AUC gap": f"{r['ROC-AUC c2'] - r['ROC-AUC c1']:+.3f}"} for r in rq1])
    pairs = []
    names = list(scores_by_model)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            point, differences = paired_difference(y, scores_by_model[a], scores_by_model[b], draws)
            low, high = interval(differences)
            pairs.append({"difference": f"{a} - {b}", "Delta AUPRC (95% CI)": f"{point:+.3f} ({low:+.3f} to {high:+.3f})",
                          "CI excludes 0": "yes" if low > 0 or high < 0 else "no"})
    figure_rq1(algorithm_rows, c1_prevalence, FIGURE_DIR / "test_c2_rq1_models.png")
    figure_curves(y, scores_by_model, labels_by_model, FIGURE_DIR / "test_c2_rq1_curves.png")
    lines += ["## RQ1: the best configuration per algorithm on c2", "",
              df_to_markdown(rq1_table), "",
              f"Chance: AUPRC = prevalence = {y.mean():.3f}; ROC-AUC = 0.5; precision@k = {y.mean():.3f}.", "",
              "The two heuristics are the pre-declared baselines of Step 6 (`06_models.py`): fixed one-feature "
              "rules without training. Their c1 values are computed on the whole c1 cohort (nothing is fitted, so "
              "no folds), their F1 threshold is the best-F1 threshold on c1. They are not in the figure or in the "
              "pairwise tests between algorithms; paired differences against the primary model are in "
              "`results/activity_check.md`.", "",
              "### Validation-to-test gap", "", df_to_markdown(gap_table), "",
              "### Paired bootstrap: differences between algorithms (AUPRC, c2)", "", df_to_markdown(pd.DataFrame(pairs)), "",
              "![RQ1](figures/test_c2_rq1_models.png)", "", "![Curves](figures/test_c2_rq1_curves.png)", ""]

    # ---- RQ2 ---------------------------------------------------------------------------------
    lr_keys = {configurations[k]["features"]: k for k in configurations if configurations[k]["model"] == primary["model"]}
    rq2_scores, rq2_rows = {}, []
    for set_name in ["B", "B + N", "B + S", "B + N + S"]:
        configuration = configurations[lr_keys[set_name]]
        scores, _, _ = fit_and_score(primary["model"], configuration["setting"], configuration["columns"], c1, c2, target)
        rq2_scores[set_name] = scores
        rq2_rows.append({"features": set_name, "number of features": len(configuration["columns"]),
                         "setting (from c1)": str(configuration["setting"]),
                         "AUPRC c2 (95% CI)": with_ci(average_precision_score(y, scores),
                                                      metric_draws(y, scores, draws, average_precision_score)),
                         "ROC-AUC c2 (95% CI)": with_ci(roc_auc_score(y, scores),
                                                        metric_draws(y, scores, draws, roc_auc_score))})
    delta_rows, delta_figure = [], []
    for set_name in ["B + N", "B + S", "B + N + S"]:
        point, differences = paired_difference(y, rq2_scores[set_name], rq2_scores["B"], draws)
        low, high = interval(differences)
        delta_rows.append({"features": set_name, "Delta AUPRC vs B (95% CI)": f"{point:+.4f} ({low:+.4f} to {high:+.4f})",
                           "CI excludes 0": "yes" if low > 0 or high < 0 else "no"})
        delta_figure.append({"features": set_name, "delta": point, "ci": (low, high)})
    figure_rq2(delta_figure, FIGURE_DIR / "test_c2_rq2_groups.png")
    lines += [f"## RQ2: feature groups, primary model ({primary['model']})", "",
              df_to_markdown(pd.DataFrame(rq2_rows)), "", df_to_markdown(pd.DataFrame(delta_rows)), "",
              "![RQ2](figures/test_c2_rq2_groups.png)", ""]
    print("RQ2 done", flush=True)

    # ---- RQ3: coefficients, SHAP, error analysis ------------------------------------------------
    columns = primary["columns"]
    scores, threshold, model = fit_and_score(primary["model"], primary["setting"], columns, c1, c2, target)
    imputer, scaler, regression = model.named_steps["simpleimputer"], model.named_steps["standardscaler"], \
        model.named_steps["logisticregression"]
    names_out = list(columns) + [f"missing: {columns[i]}" for i in imputer.indicator_.features_]
    coefficients = pd.Series(regression.coef_[0], index=names_out)
    X_c1 = scaler.transform(imputer.transform(c1[columns]))
    X_c2 = scaler.transform(imputer.transform(c2[columns]))
    explainer = shap.LinearExplainer(regression, shap.maskers.Independent(X_c1, max_samples=1000))
    shap_values = explainer.shap_values(X_c2)
    # For a linear model with independent features, SHAP = coefficient x (value - mean of the background).
    background_mean = explainer.masker.data.mean(axis=0)
    assert np.allclose(shap_values, (X_c2 - background_mean) * regression.coef_[0], atol=1e-6)
    shap_frame = pd.DataFrame(shap_values, columns=names_out)
    mean_abs = shap_frame.abs().mean().sort_values(ascending=False)
    figure_coefficients(coefficients, FIGURE_DIR / "test_c2_rq3_coefficients.png")
    figure_shap(shap_values, pd.DataFrame(X_c2, columns=names_out), FIGURE_DIR / "test_c2_rq3_shap.png")

    predicted = (scores >= threshold).astype(int)
    matrix = confusion_matrix(y, predicted, labels=[0, 1])
    # The thesis figure of this matrix is made from the saved report by src/plot_confusion_apa.py.

    run = RUNS["c2"]
    window_days = (pd.Timestamp(run["cutoff"]) - pd.Timestamp(run["feature_start"])).days
    in_c1 = c2["user_id"].isin(c1["user_id"]).to_numpy()
    splits = {"tenure": np.where(c2["beh_tenure_days"].to_numpy() <= window_days, "new (joined in the feature window)",
                                 "long-term (joined before it)"),
              "crime consumption": np.where(c2["crime_replies_before"].to_numpy() > 0,
                                            "consumer (replied in crime threads)", "non-consumer"),
              "runs": np.where(in_c1, "in both runs (also in the c1 cohort)", "c2 only")}
    error_rows, error_figure = [], []
    for split, groups in splits.items():
        for group in sorted(set(groups)):
            mask = groups == group
            yg, pg = y[mask], predicted[mask]
            fpr_draws, fnr_draws = [], []
            index = np.flatnonzero(mask)
            rng = np.random.default_rng(SEED)
            for _ in range(BOOTSTRAP_B):
                d = rng.choice(index, size=len(index))
                negatives, positives = y[d] == 0, y[d] == 1
                fpr_draws.append(predicted[d][negatives].mean() if negatives.any() else np.nan)
                fnr_draws.append((1 - predicted[d][positives]).mean() if positives.any() else np.nan)
            fpr, fnr = pg[yg == 0].mean(), (1 - pg[yg == 1]).mean()
            row = {"split": split, "group": group, "users": int(mask.sum()), "positives": int(yg.sum()),
                   "FPR": fpr, "FPR ci": (np.nanpercentile(fpr_draws, 2.5), np.nanpercentile(fpr_draws, 97.5)),
                   "FNR": fnr, "FNR ci": (np.nanpercentile(fnr_draws, 2.5), np.nanpercentile(fnr_draws, 97.5)),
                   "AUPRC": average_precision_score(yg, scores[mask]) if yg.any() else np.nan,
                   "prevalence": yg.mean()}
            error_figure.append(row)
            error_rows.append({"split": split, "group": group, "users": f"{row['users']:,}", "positives": row["positives"],
                               "prevalence": f"{row['prevalence']:.3f}", "AUPRC": f"{row['AUPRC']:.3f}",
                               "FPR (95% CI)": f"{fpr:.3f} ({row['FPR ci'][0]:.3f} to {row['FPR ci'][1]:.3f})",
                               "FNR (95% CI)": f"{fnr:.3f} ({row['FNR ci'][0]:.3f} to {row['FNR ci'][1]:.3f})"})
    figure_error_rates(error_figure, predicted.mean(), FIGURE_DIR / "test_c2_rq3_error_rates.png")

    # SHAP profile of false negatives against true positives (overall and per tenure group).
    top_features = list(mean_abs.index[:10])
    profile_rows = []
    for group_name, mask in [("all", np.ones(len(y), dtype=bool))] + \
            [(g, splits["tenure"] == g) for g in sorted(set(splits["tenure"]))]:
        tp, fn = mask & (y == 1) & (predicted == 1), mask & (y == 1) & (predicted == 0)
        for feature in top_features:
            profile_rows.append({"users": group_name, "feature": feature,
                                 "true positives": int(tp.sum()), "false negatives": int(fn.sum()),
                                 "mean SHAP, true positives": f"{shap_frame.loc[tp, feature].mean():+.3f}",
                                 "mean SHAP, false negatives": f"{shap_frame.loc[fn, feature].mean():+.3f}"})
    tn, fp, fn, tp = matrix.ravel()
    lines += [f"## RQ3: what drives the primary model ({primary['model']}, {primary['features']})", "",
              f"Setting from c1: {primary['setting']}. Threshold for the confusion matrix: {threshold:.3f}, chosen "
              "on c1 (best F1 on c1 out-of-fold scores).", "",
              "### Largest standardised coefficients (log-odds per standard deviation)", "",
              df_to_markdown(coefficients.reindex(coefficients.abs().sort_values(ascending=False).index).head(15)
                             .rename("coefficient").map("{:+.3f}".format).rename_axis("feature").reset_index()), "",
              "### Mean |SHAP| on c2 (top 15)", "",
              df_to_markdown(mean_abs.head(15).map("{:.4f}".format).rename("mean |SHAP| (log-odds)")
                             .rename_axis("feature").reset_index()), "",
              "SHAP values of a linear model with independent features equal coefficient x (value - background "
              "mean); the code checks this. Background: c1 (up to 1,000 users).", "",
              "![Coefficients](figures/test_c2_rq3_coefficients.png)", "", "![SHAP](figures/test_c2_rq3_shap.png)", "",
              "### Confusion matrix on c2", "",
              f"| | predicted: no | predicted: starts |\n| --- | --- | --- |\n| true: no | {tn:,} | {fp:,} |\n"
              f"| true: starts | {fn:,} | {tp:,} |", "",
              f"Precision {tp / (tp + fp):.3f}, recall {tp / (tp + fn):.3f}, F1 {f1_score(y, predicted):.3f}.", "",
              "![Confusion matrix](figures/confusion_matrix_apa.png)", "",
              "### Error rates by subgroup (95% bootstrap CIs)", "",
              f"New = joined in the c2 feature window ({run['feature_start']} to {run['feature_end']}); "
              "long-term = joined before it. Consumer = replied in a crime thread before the cut-off.", "",
              df_to_markdown(pd.DataFrame(error_rows)), "",
              "![Error rates](figures/test_c2_rq3_error_rates.png)", "",
              "### SHAP profile: false negatives against true positives (top 10 features)", "",
              df_to_markdown(pd.DataFrame(profile_rows)), ""]
    print("RQ3 done", flush=True)

    # ---- Pre-declared secondary analyses -------------------------------------------------------
    secondary_rows = []

    def summarise(name, y_test, test_scores, note):
        test_draws = bootstrap_draws(len(y_test))
        secondary_rows.append({"analysis": name, "users c2": f"{len(y_test):,}", "positives c2": int(y_test.sum()),
                               "prevalence": f"{y_test.mean():.3f}",
                               "AUPRC c2 (95% CI)": with_ci(average_precision_score(y_test, test_scores),
                                                            metric_draws(y_test, test_scores, test_draws, average_precision_score)),
                               "AUPRC / prevalence": f"{average_precision_score(y_test, test_scores) / y_test.mean():.2f}",
                               "ROC-AUC c2 (95% CI)": with_ci(roc_auc_score(y_test, test_scores),
                                                              metric_draws(y_test, test_scores, test_draws, roc_auc_score)),
                               "note": note})

    summarise("main target (reference)", y, scores, "primary model as in RQ3")
    order = np.lexsort((tie_breaker, -scores))
    summarise("secondary target: crime thread with >= 3 repliers", y_secondary, scores,
              "scored with the main scores; recall@50/100/200: "
              + " / ".join(f"{y_secondary[order[:k]].sum() / y_secondary.sum():.3f}" for k in TOP_K))
    two_scores, _, _ = fit_and_score(primary["model"], primary["setting"], columns, c1, c2, "y_supply_2")
    summarise("sensitivity: >= 2 crime threads started", c2["y_supply_2"].to_numpy().astype(int), two_scores,
              "primary model retrained on c1 with this target")
    grey_c1, grey_c2 = load_run("final_requests_grey", "supply", "c1"), load_run("final_requests_grey", "supply", "c2")
    grey_scores, _, _ = fit_and_score(primary["model"], primary["setting"], columns, grey_c1, grey_c2, target)
    summarise("sensitivity: request subforums as grey", grey_c2[target].to_numpy().astype(int), grey_scores,
              "own cohort and target from the recoded tiers; primary model retrained on its c1")
    entry_c1, entry_c2 = load_run("final", "entry", "c1"), load_run("final", "entry", "c2")
    entry_columns = [c for c in entry_c1.columns if c.startswith(("beh_", "nlp_", "sna_"))]
    entry_scores, _, _ = fit_and_score(primary["model"], primary["setting"], entry_columns, entry_c1, entry_c2, "y_entry")
    summarise("design comparison: entry design", entry_c2["y_entry"].to_numpy().astype(int), entry_scores,
              f"entry cohort and target; primary model with the entry design's B+N+S ({len(entry_columns)} features), "
              f"retrained on its c1 ({len(entry_c1):,} users)")
    lines += ["## Pre-declared secondary analyses", "",
              f"All with the primary model ({primary['model']}, setting {primary['setting']}).", "",
              df_to_markdown(pd.DataFrame(secondary_rows)), ""]

    pd.DataFrame({"user_id": c2["user_id"], **{f"{k} | {best_per_algorithm[k].split(' | ')[1]}": v
                                               for k, v in scores_by_model.items()}}).to_parquet(
        interim_dir("final") / "supply_test_scores_c2.parquet", index=False)
    (RESULTS_DIR / "test_c2.md").write_text("\n".join(lines), encoding="utf-8")
    print("Done. Report: results/test_c2.md")


if __name__ == "__main__":
    main()
