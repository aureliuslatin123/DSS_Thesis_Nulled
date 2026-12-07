"""Confusion matrix of the primary model on the 2016 test run, APA 7 style, for the thesis.

Reads SAVED outputs only: no model is refitted and the c2 test is not run again.
- The four counts come from the confusion table in results/test_c2.md (written by
  07_test_c2.py at the threshold chosen on c1, 0.576). The exact threshold is not saved
  (only rounded), and the rounded value gives slightly different counts, so the counts
  are read from the report instead of recomputed from the saved scores.
- Check: the row totals must equal the number of negatives and positives in the saved
  c2 labels (data/interim/final/supply_labels_c2.parquet).

Figure: no title (the caption is in LaTeX), greyscale shading by row percentage, white
lines between cells, no colour bar, no frame; 4.6 x 3.4 inches; PDF and PNG (300 dpi).

Usage (from the project folder):
    python src/plot_confusion_apa.py
"""

import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np                # noqa: E402
import pandas as pd               # noqa: E402

from config import RESULTS_DIR, interim_dir   # noqa: E402

FIGURE_DIR = RESULTS_DIR / "figures"
ROW_LABELS = ["Did not start\na crime thread", "Started\na crime thread"]
COLUMN_LABELS = ["Not flagged", "Flagged"]


def read_counts():
    """2 x 2 counts (rows: observed no / yes; columns: not flagged / flagged) from results/test_c2.md."""
    text = (RESULTS_DIR / "test_c2.md").read_text(encoding="utf-8")
    section = text.split("### Confusion matrix on c2", 1)[1]
    rows = []
    for name in ["true: no", "true: starts"]:
        line = re.search(rf"^\| {re.escape(name)} \|(.*)\|\s*$", section, re.MULTILINE).group(1)
        rows.append([int(cell.strip().replace(",", "")) for cell in line.split("|")])
    return np.array(rows)


def check_against_labels(counts):
    """The row totals must be the negatives and positives of the saved c2 labels."""
    y = pd.read_parquet(interim_dir("final") / "supply_labels_c2.parquet", columns=["y_supply"])["y_supply"]
    expected = [(y == 0).sum(), (y == 1).sum()]
    assert list(counts.sum(axis=1)) == expected, f"row totals {counts.sum(axis=1)} != labels {expected}"


def figure(counts, stem):
    shares = counts / counts.sum(axis=1, keepdims=True)          # row percentages
    with plt.rc_context({"font.size": 9, "axes.labelsize": 9}):
        fig, ax = plt.subplots(figsize=(4.6, 3.4))
        ax.imshow(shares, cmap="Greys", vmin=0, vmax=1)
        for i in range(2):
            for j in range(2):
                ink = "white" if shares[i, j] > 0.5 else "black"   # readable on dark and light cells
                ax.text(j, i, f"{counts[i, j]:,}\n({100 * shares[i, j]:.1f}%)", ha="center", va="center",
                        fontsize=11, color=ink)
        ax.set_xticks([0, 1], labels=COLUMN_LABELS)
        ax.set_yticks([0, 1], labels=ROW_LABELS)
        ax.xaxis.tick_top()
        ax.xaxis.set_label_position("top")
        ax.set_xlabel("Prediction of the primary model", labelpad=8)
        ax.set_ylabel("Observed in the label window", labelpad=8)
        ax.tick_params(length=0)
        ax.set_xticks([0.5], minor=True)                         # white lines between the cells
        ax.set_yticks([0.5], minor=True)
        ax.grid(which="minor", color="white", linewidth=3, solid_capstyle="butt")
        ax.tick_params(which="minor", length=0)
        for side in ax.spines.values():
            side.set_visible(False)
        fig.tight_layout()
        for suffix in ["pdf", "png"]:
            fig.savefig(FIGURE_DIR / f"{stem}.{suffix}", dpi=300, facecolor="white")
        plt.close(fig)


def main():
    counts = read_counts()
    check_against_labels(counts)
    figure(counts, "confusion_matrix_apa")
    print("Counts (rows: did not start / started; columns: not flagged / flagged):")
    print(counts)
    print("Written: results/figures/confusion_matrix_apa.pdf and .png")


if __name__ == "__main__":
    main()
