"""Step 2c - Agreement between the two human annotators on the gold sample (no API).

Reads the two labelled files of one annotation round, written by 02b_gold_sample.py
(round 1: data/interim/gold/gold_sample_annotator_A.csv and ..._B.csv; the file names
of every round are in config.gold_paths), and reports, in
results/gold_agreement_round<N>.md (counts only, no post text):

  - Cohen's kappa between A and B, with a bootstrap confidence interval,
  - the confusion matrix A x B,
  - the label distribution per annotator,
  - agreement per provisional tier (the strata of the sample).

It also writes the disagreements file of the round: the items with two different
labels, with both labels and both comments, and an empty column `final_label` for the
agreed label. That file contains post text, so it stays inside data/.

Kappa is computed on the labels as first given (config/annotation_guide.md).

Usage (from the project folder):
    python src/02c_gold_agreement.py --round 1
    python src/02c_gold_agreement.py --round 1 --force   # overwrite the disagreements file (LOSES final labels!)
"""

import argparse

import numpy as np
import pandas as pd

from config import BOOTSTRAP_B, CI_LEVEL, GOLD_ROUNDS, SEED, THREAD_LABELS, TIERS, gold_paths
from gold import load_annotations
from utils import df_to_markdown


def cohen_kappa(labels_a, labels_b):
    """Cohen's kappa of two annotators who labelled the same items.

    kappa = (p_o - p_e) / (1 - p_e)
      p_o = share of items with the same label (observed agreement)
      p_e = agreement expected by chance: for each label, the share of A's items with
            that label times the share of B's items with that label, summed over labels.
    Works for any set of labels: the four thread labels, or "crime" / "not crime".
    """
    labels_a, labels_b = np.asarray(labels_a), np.asarray(labels_b)
    observed = (labels_a == labels_b).mean()
    expected = sum((labels_a == label).mean() * (labels_b == label).mean()
                   for label in np.union1d(labels_a, labels_b))
    if expected == 1:      # both annotators used one and the same label for everything
        return np.nan
    return (observed - expected) / (1 - expected)


def kappa_interval(labels_a, labels_b):
    """Bootstrap confidence interval of kappa: draw the items again with replacement."""
    labels_a, labels_b = np.asarray(labels_a), np.asarray(labels_b)
    rng = np.random.default_rng(SEED)
    kappas = []
    for _ in range(BOOTSTRAP_B):
        drawn = rng.integers(0, len(labels_a), size=len(labels_a))
        kappas.append(cohen_kappa(labels_a[drawn], labels_b[drawn]))
    tail = 100 * (1 - CI_LEVEL) / 2
    return np.nanpercentile(kappas, tail), np.nanpercentile(kappas, 100 - tail)


def crime_or_not(labels):
    """The four labels as a yes/no question: "crime" or "not crime"."""
    return np.where(np.asarray(labels) == "crime", "crime", "not crime")


def agreement_summary(both):
    """Agreement of one round: four-label kappa and crime-vs-not-crime kappa, each with
    its bootstrap interval, and the share of items with the same label."""
    binary_a, binary_b = crime_or_not(both["label_A"]), crime_or_not(both["label_B"])
    return {"items": len(both),
            "same label %": f"{100 * both['same'].mean():.1f}",
            "kappa, 4 labels": cohen_kappa(both["label_A"], both["label_B"]),
            "interval, 4 labels": kappa_interval(both["label_A"], both["label_B"]),
            "same crime/not %": f"{100 * (binary_a == binary_b).mean():.1f}",
            "kappa, crime vs not": cohen_kappa(binary_a, binary_b),
            "interval, crime vs not": kappa_interval(binary_a, binary_b)}


def summary_row(round_number, summary):
    """One row of the comparison table between rounds."""
    def with_interval(name):
        low, high = summary[f"interval, {name}"]
        return f"{summary[f'kappa, {name}']:.3f} ({low:.3f} to {high:.3f})"
    return {"round": f"{round_number} ({GOLD_ROUNDS[round_number]})", "items": summary["items"],
            "same label %": summary["same label %"], "kappa, 4 labels (95% CI)": with_interval("4 labels"),
            "same crime/not %": summary["same crime/not %"],
            "kappa, crime vs not (95% CI)": with_interval("crime vs not")}


def confusion_matrix(labels_a, labels_b):
    """Counts of items per pair of labels: rows = annotator A, columns = annotator B."""
    counts = pd.crosstab(pd.Series(labels_a, name="A"), pd.Series(labels_b, name="B"))
    counts = counts.reindex(index=THREAD_LABELS, columns=THREAD_LABELS, fill_value=0)
    counts["total A"] = counts.sum(axis=1)
    counts.loc["total B"] = counts.sum(axis=0)
    return counts


def main():
    parser = argparse.ArgumentParser(description="Step 2c: agreement between the two annotators")
    parser.add_argument("--round", type=int, required=True, choices=list(GOLD_ROUNDS),
                        help="annotation round: 1 = development set, 2 = test set")
    parser.add_argument("--force", action="store_true",
                        help="overwrite an existing disagreements file (final labels in it are lost)")
    args = parser.parse_args()
    paths = gold_paths(args.round)

    both, corrections = load_annotations(args.round)   # reads, corrects and checks both files (gold.py)
    n_items, n_same = len(both), int(both["same"].sum())

    # ---- Kappa, confusion matrix, distributions ----------------------------------------
    summary = agreement_summary(both)
    kappa, (kappa_low, kappa_high) = summary["kappa, 4 labels"], summary["interval, 4 labels"]
    binary, (binary_low, binary_high) = summary["kappa, crime vs not"], summary["interval, crime vs not"]
    matrix = confusion_matrix(both["label_A"], both["label_B"])

    # The same numbers for the earlier rounds, to compare (labels as first given in each round).
    comparison = pd.DataFrame([summary_row(earlier, agreement_summary(load_annotations(earlier)[0]))
                               for earlier in range(1, args.round)] + [summary_row(args.round, summary)])

    distribution = pd.DataFrame({"label": THREAD_LABELS})
    for name in ["A", "B"]:
        counts = both[f"label_{name}"].value_counts().reindex(THREAD_LABELS, fill_value=0).to_numpy()
        distribution[f"{name} items"] = counts
        distribution[f"{name} %"] = [f"{100 * c / n_items:.1f}" for c in counts]

    per_stratum = (both.groupby("stratum").agg(items=("same", "size"), same_label=("same", "sum"))
                   .reindex(TIERS).reset_index())
    per_stratum["agreement %"] = [f"{100 * s / n:.1f}" for s, n in zip(per_stratum["same_label"], per_stratum["items"])]
    per_stratum = per_stratum.rename(columns={"stratum": "provisional tier", "same_label": "same label"})

    # ---- Disagreements file (contains post text: stays in data/) ----------------------------
    disagreements = both.loc[~both["same"], ["item_id", "subforum", "title", "text",
                                             "label_A", "label_B", "comment_A", "comment_B"]].copy()
    disagreements["final_label"] = ""        # to fill in: the label both annotators agree on
    disagreements["resolution_note"] = ""    # optional: why this label
    out_path = paths["disagreements"]
    if out_path.exists() and not args.force:
        file_note = (f"{out_path} already exists and was NOT overwritten (it may hold final labels). "
                     f"Use --force for a fresh file.")
    else:
        disagreements.to_csv(out_path, index=False, encoding="utf-8-sig")   # utf-8-sig: for Excel
        file_note = f"{len(disagreements)} items written to {out_path}"

    # ---- Report (counts only) ------------------------------------------------------------------
    lines = [f"# Agreement between the two annotators, round {args.round}: {GOLD_ROUNDS[args.round]} (Step 2)", "",
             f"Written by `src/02c_gold_agreement.py --round {args.round}`. {n_items} initial thread posts, each labelled by "
             f"annotator A and annotator B working alone. Labels as first given, before any discussion.", "",
             f"- **Cohen's kappa: {kappa:.3f}** ({CI_LEVEL:.0%} bootstrap interval {kappa_low:.3f} to "
             f"{kappa_high:.3f}; {BOOTSTRAP_B:,} resamples of the items, seed {SEED}).",
             f"- **Cohen's kappa, crime vs not crime: {binary:.3f}** ({binary_low:.3f} to {binary_high:.3f}): "
             f"the labels benign, grey and unclear taken together as 'not crime'.",
             f"- Same label on {n_same} of {n_items} items ({100 * n_same / n_items:.1f}%); "
             f"{n_items - n_same} disagreements.",
             "- Reading aid (Landis & Koch, 1977): 0.41-0.60 moderate, 0.61-0.80 substantial, "
             "above 0.80 almost perfect agreement.",
             "- `unclear` counts as a label like the other three.", "",
             "## Comparison between rounds", "",
             df_to_markdown(comparison), "",
             "Round 1 was labelled with annotation guide version 1, round 2 with version 2. The rounds hold "
             "different threads, drawn in the same way.", "",
             "## Confusion matrix (rows: annotator A, columns: annotator B)", "",
             df_to_markdown(matrix.reset_index().rename(columns={"index": "A \\ B", "A": "A \\ B"})), "",
             "## Label distribution per annotator", "",
             df_to_markdown(distribution), "",
             "The sample holds the same number of threads from each provisional tier, so these shares "
             "are not the shares of the whole forum.", "",
             "## Agreement per provisional tier", "",
             df_to_markdown(per_stratum), "",
             "## Checks on the two files", "",
             f"- Both files hold the {n_items} items of the sample; item ids, subforums, titles and texts "
             f"are equal to the original sample (rebuilt from the cleaned posts); all labels are one of "
             f"{', '.join(THREAD_LABELS)}.",
             f"- Entries that were not a label and were corrected by the annotator afterwards "
             f"(`config/gold_label_corrections.csv`; the annotator files are not changed): "
             f"{len(corrections)}.", ""]
    if len(corrections) > 0:
        lines += [df_to_markdown(corrections), ""]
    lines += ["## Disagreements", "",
             f"The {n_items - n_same} items with two different labels are in "
             f"`data/interim/gold/{out_path.name}` (not committed: it contains post text), with both "
             f"labels, both comments and an empty column `final_label` for the agreed label.", ""]
    paths["agreement_report"].write_text("\n".join(lines), encoding="utf-8")

    print(f"Cohen's kappa {kappa:.3f} ({kappa_low:.3f} to {kappa_high:.3f}); "
          f"same label on {n_same} of {n_items} items.")
    print(f"Crime vs not crime: kappa {binary:.3f} ({binary_low:.3f} to {binary_high:.3f})")
    print(comparison.to_string(index=False))
    print(matrix.to_string())
    print(file_note)
    print(f"Done. Report: {paths['agreement_report']}")


if __name__ == "__main__":
    main()
