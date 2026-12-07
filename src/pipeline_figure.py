"""The pipeline flowchart for the thesis (results/figures/pipeline.png).

Data -> thread labels (gold sets, LLM) -> cohorts and windows (c1, c2) -> features
(B, N, S) -> nested cross-validation on c1 -> one-time test on c2 -> RQ1, RQ2, RQ3 and
robustness. Blue boxes use only the train run c1; the orange box is the only use of
the test run c2. The window dates come from config.RUNS, so the figure follows the code.

Usage (from the project folder):
    python src/pipeline_figure.py
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from config import LABEL_WINDOW_DAYS, RESULTS_DIR, RUNS

INK, MUTED = "#0b0b0b", "#52514e"
NEUTRAL = ("#f4f3ef", "#9a9890")      # (fill, edge)
C1_ONLY = ("#e6f0fc", "#2a78d6")
C2_ONLY = ("#fdece4", "#eb6834")


def box(ax, x, y, width, height, title, body, colours=NEUTRAL):
    """A rounded box with (x, y) = its top-left corner, a bold title and smaller body text.
    Returns (centre x, top y, bottom y) for the arrows."""
    fill, edge = colours
    ax.add_patch(FancyBboxPatch((x, y - height), width, height, boxstyle="round,pad=0.004,rounding_size=0.012",
                                facecolor=fill, edgecolor=edge, linewidth=1.8))
    ax.text(x + 0.012, y - 0.012, title, fontsize=13.5, fontweight="bold", color=INK, va="top")
    ax.text(x + 0.012, y - 0.042, body, fontsize=11.5, color=INK, va="top", linespacing=1.35)
    return x + width / 2, y, y - height


def arrow(ax, start, end, label=None):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=18, color=MUTED, linewidth=1.6,
                                 shrinkA=2, shrinkB=2))
    if label:
        ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.008, label, fontsize=10, color=MUTED,
                ha="center", va="bottom")


def window(run):
    """'[1 Feb 2015, 1 Jul 2015)' style text for the feature and label window of a run."""
    r = RUNS[run]
    day = lambda d: f"{d.day} {d.strftime('%b %Y')}"
    return (f"features [{day(r['feature_start'])}, {day(r['feature_end'])}),  "
            f"label [{day(r['label_start'])}, {day(r['label_end'])})")


def main():
    fig, ax = plt.subplots(figsize=(13, 17))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    left, full = 0.04, 0.92
    gap = 0.035

    # 1. Data
    data = box(ax, left, 0.985, full, 0.07, "1  Data and cleaning (01_audit.py)",
               "Nulled.io dump: users, public posts, private messages (14 Jan 2015 to 6 May 2016)\n"
               "HTML stripped, duplicates removed, staff and system messages removed")
    # 2. Thread labels: gold sets and LLM side by side
    y2 = data[2] - gap
    half = (full - 0.06) / 2
    gold = box(ax, left, y2, half, 0.115, "2a  Gold sets (02b-02d)",
               "2 rounds x 100 initial posts,\ntwo annotators working alone\nround 1 = development, round 2 = test\n"
               "Cohen's kappa; gold labels")
    llm = box(ax, left + half + 0.06, y2, half, 0.115, "2b  LLM thread labels (02b, 02g)",
              "claude-haiku-5-5, frozen prompt v2,\nmasked text; every initial post gets\ncrime / grey / benign / unclear;\n"
              "replies inherit their thread's label")
    arrow(ax, (data[0], data[2]), (gold[0], gold[1]))
    arrow(ax, (data[0], data[2]), (llm[0], llm[1]))
    arrow(ax, (left + half, y2 - 0.075), (left + half + 0.06, y2 - 0.075))
    ax.text(left + half + 0.03, y2 - 0.069, "eval-\nuates", fontsize=9, color=MUTED, ha="center", va="bottom")
    # 3. Cohorts and windows
    y3 = gold[2] - gap
    cohorts = box(ax, left, y3, full, 0.115, "3  Monthly timelines, cohorts and windows (03, 04c)",
                  f"c1 (train), cut-off {RUNS['c1']['cutoff']}:  {window('c1')}\n"
                  f"c2 (test),  cut-off {RUNS['c2']['cutoff']}:  {window('c2')}\n"
                  "Cohort: active in both windows, never started a crime thread before the cut-off\n"
                  f"Target: starts a crime thread in the {LABEL_WINDOW_DAYS}-day label window")
    arrow(ax, (llm[0], llm[2]), (llm[0], cohorts[1]))
    # 4. Features
    y4 = cohorts[2] - gap
    third = (full - 2 * 0.03) / 3
    features = []
    for i, (title, body) in enumerate([
            ("4B  Behavioural (05)", "monthly and weekly trajectories\n(mean, change, slope), time-to\nevents, tenure, recency"),
            ("4N  NLP (05b, 05d)", "TF-IDF and crime centroid fitted\non c1 only; own text and the\nthreads replied in"),
            ("4S  Network (05c)", "reply and PM networks of the\nfeature window: degree,\nPageRank, betweenness,\ncrime neighbours")]):
        features.append(box(ax, left + i * (third + 0.03), y4, third, 0.1, title, body))
        arrow(ax, (cohorts[0], cohorts[2]), (features[-1][0], features[-1][1]))
    # 5. Nested cross-validation on c1
    y5 = features[0][2] - gap
    tuning = box(ax, left, y5, full, 0.1, "5  Model selection on c1 only (06c, 06d)",
                 "LR, random forest, XGBoost, MLP  x  feature sets B, B+N, B+S, B+N+S (LR also N, S, N+S)\n"
                 "nested cross-validation: outer 5, inner 3 folds, grouped by user; class weights\n"
                 "settings, F1 threshold and primary model chosen on c1", C1_ONLY)
    for feature_box in features:
        arrow(ax, (feature_box[0], feature_box[2]), (feature_box[0], tuning[1]))
    # 6. One-time test on c2
    y6 = tuning[2] - gap
    test = box(ax, left, y6, full, 0.08, "6  One-time test on c2 (07)",
               "refit on all of c1 with the c1 setting, score c2 once; nothing changed after seeing c2\n"
               "AUPRC, ROC-AUC, F1 with bootstrap 95% CIs (1,000 resamples of c2 users)", C2_ONLY)
    arrow(ax, (tuning[0], tuning[2]), (test[0], test[1]))
    # 7. Results
    y7 = test[2] - gap
    quarter = (full - 3 * 0.02) / 4
    for i, (title, body) in enumerate([
            ("RQ1", "four algorithms\ncompared, paired\nbootstrap (07)"),
            ("RQ2", "feature groups\nseparately and\ncombined (07, 07b)"),
            ("RQ3", "coefficients, SHAP,\npermutation, error\nanalysis (07, 08)"),
            ("Robustness", "bans, sensitivity\ntargets, manual\ncheck (07, 09)")]):
        result = box(ax, left + i * (quarter + 0.02), y7, quarter, 0.1, title, body)
        arrow(ax, (test[0], test[2]), (result[0], result[1]))

    # Legend for the colours
    legend_y = y7 - 0.1 - 0.03
    for i, ((fill, edge), text) in enumerate([(C1_ONLY, "uses only the train run c1"),
                                              (C2_ONLY, "the only use of the test run c2")]):
        x = left + i * 0.42
        ax.add_patch(FancyBboxPatch((x, legend_y - 0.012), 0.03, 0.016, boxstyle="round,pad=0.002",
                                    facecolor=fill, edgecolor=edge, linewidth=1.5))
        ax.text(x + 0.04, legend_y - 0.004, text, fontsize=12, color=INK, va="center")
    ax.set_title("Research pipeline", loc="left", fontsize=18, color=INK, pad=4)

    out = RESULTS_DIR / "figures" / "pipeline.png"
    fig.savefig(out, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(f"Done. {out}")


if __name__ == "__main__":
    main()
