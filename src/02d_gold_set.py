"""Step 2d - Gold set of one annotation round from the two annotators (no API).

Joins two kinds of items into one file with one gold label per item:

  agreed    both annotators gave the same label                -> that label
  resolved  the annotators differed and discussed the item     -> `final_label` from the
            disagreements file of the round (written by 02c_gold_agreement.py)

Before anything is written, the script checks that the disagreements file still holds
exactly the items on which the annotators differ, with the same texts and the same two
labels, and that every `final_label` is one of the four labels.

Gold labels that were revised after the annotation guide changed are listed in
config/gold_relabels.csv (item, label before, label after, note) and applied last. The
annotator files and the disagreements file are never changed by this.

Output for round N (file names in config.gold_paths):
  data/interim/gold/gold_set_round<N>.csv           one row per item (post text: not committed)
  results/gold_set_round<N>.md                      counts only
  results/slides/gold_round<N>_tier_vs_gold.md      provisional tier x gold label, as a table
  results/slides/gold_round<N>_tier_vs_gold.png     the same table as a figure for a slide

Usage (from the project folder):
    python src/02d_gold_set.py --round 1
"""

import argparse
import sys

import matplotlib
matplotlib.use("Agg")      # draw to a file, no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from config import GOLD_RELABELS_CSV, GOLD_ROUNDS, SLIDES_DIR, THREAD_LABELS, TIERS, gold_paths
from gold import content_problems, label_problems, load_annotations, read_table
from utils import df_to_markdown

RESOLVED_COLUMNS = ["item_id", "subforum", "title", "text", "label_A", "label_B",
                    "final_label", "resolution_note"]
GOLD_COLUMNS = ["item_id", "thread_id", "subforum", "title", "text", "label_A", "label_B",
                "gold_label", "source", "resolution_note", "first_gold_label", "relabel_note"]

# Figure colours: one blue hue from the background colour (0 items) to darker (many items).
SURFACE, INK, MUTED_INK = "#fcfcfb", "#0b0b0b", "#52514e"
BLUE_RAMP = [SURFACE, "#cde2fb", "#86b6ef", "#3987e5"]


def resolved_problems(both, resolved):
    """List what is wrong with the filled-in disagreements file (an empty list = nothing).
    `both` has one row per item with the labels of A and B; `resolved` is the file."""
    differ = both[~both["same"]].sort_values("item_id").reset_index(drop=True)
    name = "Disagreements file"
    problems = label_problems(resolved, name, differ["item_id"].tolist(), column="final_label")
    if list(resolved["item_id"]) != list(differ["item_id"]):
        return problems      # the rows cannot be compared one to one
    problems += content_problems(resolved, name, differ)
    for column in ["label_A", "label_B"]:
        changed = resolved.loc[(resolved[column] != differ[column]).to_numpy(), "item_id"].tolist()
        if changed:
            problems.append(f"{name}: column '{column}' is not the annotator's label "
                            f"for {len(changed)} item(s): {changed}")
    return problems


def build_gold_set(both, resolved):
    """One row per item: the shared label when A and B agree, else the resolved label."""
    gold = both.merge(resolved[["item_id", "final_label", "resolution_note"]], on="item_id", how="left")
    gold["source"] = np.where(gold["same"], "agreed", "resolved")
    gold["gold_label"] = np.where(gold["same"], gold["label_A"], gold["final_label"])
    gold["resolution_note"] = gold["resolution_note"].fillna("")     # agreed items have no note
    assert gold["gold_label"].isin(THREAD_LABELS).all()
    return gold.sort_values("item_id").reset_index(drop=True)


def apply_relabels(gold, relabels):
    """Apply the gold labels that were revised after the annotation guide changed.

    `relabels` has one row per item: old_label, new_label and a note. The script stops
    when old_label is not the label the item has now, so a relabel can never land on a
    different label than the one that was looked at. The label before the revision is
    kept in `first_gold_label`. A row with the same old and new label only adds a note.
    """
    gold = gold.copy()
    gold["first_gold_label"] = gold["gold_label"]
    gold["relabel_note"] = ""
    for row in relabels.itertuples():
        is_item = gold["item_id"] == row.item_id
        current = gold.loc[is_item, "gold_label"].item()      # fails if the item is not there exactly once
        if current != row.old_label or row.new_label not in THREAD_LABELS:
            sys.exit(f"Relabel of item {row.item_id} cannot be applied: the gold label is '{current}', the "
                     f"relabel is '{row.old_label}' -> '{row.new_label}'. Check {GOLD_RELABELS_CSV}.")
        gold.loc[is_item, "gold_label"] = row.new_label
        gold.loc[is_item, "relabel_note"] = row.note
    return gold


def draw_tier_matrix(counts, title, subtitle, path):
    """Figure for a slide: items per provisional tier (rows) and gold label (columns).
    The number is printed in every cell; a darker blue means more items."""
    values = counts.to_numpy()
    fig, ax = plt.subplots(figsize=(7.2, 4.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    ax.pcolormesh(values, cmap=LinearSegmentedColormap.from_list("blue", BLUE_RAMP), vmin=0,
                  edgecolors=SURFACE, linewidth=3)
    for row in range(values.shape[0]):
        for column in range(values.shape[1]):
            ax.text(column + 0.5, row + 0.5, str(values[row, column]), ha="center", va="center",
                    fontsize=15, color=INK if values[row, column] > 0 else MUTED_INK)
    ax.invert_yaxis()                      # first tier at the top, as in the table
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.set_xticks(np.arange(values.shape[1]) + 0.5, labels=counts.columns, fontsize=12)
    ax.set_yticks(np.arange(values.shape[0]) + 0.5, labels=counts.index, fontsize=12)
    ax.set_xlabel("Gold label of the thread's first post (two annotators)", fontsize=11, color=MUTED_INK,
                  labelpad=10)
    ax.set_ylabel("Provisional tier of the subforum", fontsize=11, color=MUTED_INK, labelpad=10)
    ax.tick_params(length=0, colors=INK)
    for side in ax.spines.values():
        side.set_visible(False)
    fig.text(0.02, 0.95, title, fontsize=14, color=INK, ha="left")
    fig.text(0.02, 0.89, subtitle, fontsize=11, color=MUTED_INK, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Step 2d: gold set from agreed and resolved labels")
    parser.add_argument("--round", type=int, required=True, choices=list(GOLD_ROUNDS),
                        help="annotation round: 1 = development set, 2 = test set")
    args = parser.parse_args()
    paths = gold_paths(args.round)
    round_name = f"round {args.round} ({GOLD_ROUNDS[args.round]})"

    both, _ = load_annotations(args.round)   # reads, corrects and checks both annotator files (gold.py)
    if not paths["disagreements"].exists():
        sys.exit(f"{paths['disagreements']} not found. Run 02c_gold_agreement.py --round {args.round} first.")
    resolved = read_table(paths["disagreements"], RESOLVED_COLUMNS)
    resolved["final_label"] = resolved["final_label"].str.strip().str.lower()

    problems = resolved_problems(both, resolved)
    if problems:
        sys.exit("The disagreements file is not valid, so nothing was written:\n  " + "\n  ".join(problems))
    print(f"Disagreements file is valid: {len(resolved)} items, the same items, texts and labels as "
          f"the annotators' disagreements, every final label in {THREAD_LABELS}.")

    gold = build_gold_set(both, resolved)
    relabels = pd.read_csv(GOLD_RELABELS_CSV, dtype={"round": int, "item_id": int})
    relabels = relabels[relabels["round"] == args.round]
    gold = apply_relabels(gold, relabels)
    n_relabelled = int((gold["gold_label"] != gold["first_gold_label"]).sum())
    gold[GOLD_COLUMNS].to_csv(paths["gold_set"], index=False, encoding="utf-8-sig")   # utf-8-sig: for Excel

    # ---- Counts ------------------------------------------------------------------------------
    n_items = len(gold)
    is_resolved = gold["source"] == "resolved"
    n_resolved = int(is_resolved.sum())

    by_source = pd.crosstab(gold["gold_label"], gold["source"]).reindex(
        index=THREAD_LABELS, columns=["agreed", "resolved"], fill_value=0)
    by_source["total"] = by_source.sum(axis=1)
    by_source.loc["total"] = by_source.sum(axis=0)
    by_source = by_source.reset_index().rename(columns={"gold_label": "gold label"})

    # Which annotator's first label became the gold label of a resolved item?
    # (the label the annotators settled on, before any later relabel)
    took_a = int((is_resolved & (gold["first_gold_label"] == gold["label_A"])).sum())
    took_b = int((is_resolved & (gold["first_gold_label"] == gold["label_B"])).sum())
    took_other = n_resolved - took_a - took_b
    first_a = int((gold["label_A"] == gold["gold_label"]).sum())
    first_b = int((gold["label_B"] == gold["gold_label"]).sum())
    n_notes = int((gold.loc[is_resolved, "resolution_note"].str.strip() != "").sum())

    # Provisional tier of the subforum against the gold label of the thread.
    tier_counts = pd.crosstab(gold["stratum"], gold["gold_label"]).reindex(
        index=TIERS, columns=THREAD_LABELS, fill_value=0)
    by_tier = tier_counts.reset_index().rename(columns={"stratum": "provisional tier \\ gold label"})
    tiered = gold[gold["stratum"] != "unknown"]              # benign, grey and crime subforums
    n_tiered, n_tier_same = len(tiered), int((tiered["stratum"] == tiered["gold_label"]).sum())
    tier_sentence = (f"The provisional tier equals the gold label for {n_tier_same} of the {n_tiered} items "
                     f"from benign, grey and crime subforums ({100 * n_tier_same / n_tiered:.0f}%). The 'unknown' "
                     f"tier (Archive and similar subforums) has no label to compare with.")

    # ---- Report (counts only) ------------------------------------------------------------------
    lines = [f"# Gold set, round {args.round}: {GOLD_ROUNDS[args.round]} (Step 2)", "",
             f"Written by `src/02d_gold_set.py --round {args.round}`. {n_items} initial thread posts with one "
             f"gold label each: {n_items - n_resolved} on which annotators A and B agreed at once, and "
             f"{n_resolved} on which they differed and then settled on a final label. File: "
             f"`data/interim/gold/{paths['gold_set'].name}` (not committed: it contains post text).", "",
             f"Agreement between the annotators on the labels as first given is in "
             f"`results/{paths['agreement_report'].name}`.", "",
             "## Gold labels", "",
             df_to_markdown(by_source), "",
             "## How the disagreements were resolved", "",
             f"- Final label = A's first label: {took_a} of {n_resolved}; = B's first label: {took_b}; "
             f"a label neither of them gave first: {took_other}.",
             f"- First label equal to the gold label (after the revision below), over all {n_items} items: "
             f"A {first_a}, B {first_b}.",
             f"- Resolved items with a resolution note: {n_notes} of {n_resolved}.", "",
             "## Gold labels revised after the guide changed", "",
             f"{n_relabelled} gold labels were changed under the revised annotation guide "
             f"(`config/gold_relabels.csv`); {len(relabels) - n_relabelled} kept the label with a revised "
             f"reason. All tables in this report use the labels after this revision. The label before it is "
             f"in the column `first_gold_label` of the gold file.", "",
             df_to_markdown(relabels[["item_id", "old_label", "new_label", "note"]]) if len(relabels) else "",
             "",
             "Gold labels before the revision: "
             + ", ".join(f"{label} {int((gold['first_gold_label'] == label).sum())}" for label in THREAD_LABELS)
             + ".", "",
             "## Gold label per provisional tier", "",
             "Rows: the provisional tier of the item's subforum (the strata of the sample, "
             f"{n_items // len(TIERS)} items each). Columns: the gold label of the item's initial post.", "",
             df_to_markdown(by_tier), "",
             tier_sentence, "",
             "## Checks before writing", "",
             "- Both annotator files: the items of the sample, texts unchanged, all labels valid "
             "(the same checks as in `02c_gold_agreement.py`).",
             f"- Disagreements file: exactly the {n_resolved} items on which A and B differ, texts and both "
             f"labels unchanged, every final label one of {', '.join(THREAD_LABELS)}.", ""]
    paths["gold_set_report"].write_text("\n".join(lines), encoding="utf-8")

    # ---- The tier table for the slides: as a table and as a figure ---------------------------
    SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    slide_name = f"gold_round{args.round}_tier_vs_gold"
    title = "Provisional subforum tier against gold label"
    subtitle = f"Number of threads per cell; {n_items} threads, {round_name}"
    slide_lines = [f"# {title}", "", f"{subtitle}.", "",
                   "Rows: provisional tier of the thread's subforum (hand-coded, used in the pilot). "
                   "Columns: gold label of the thread's initial post (two annotators, disagreements "
                   f"resolved). The sample has {n_items // len(TIERS)} threads per provisional tier.", "",
                   df_to_markdown(by_tier), "",
                   tier_sentence, "",
                   f"Figure: `{slide_name}.png`. Source: `src/02d_gold_set.py --round {args.round}`.", ""]
    (SLIDES_DIR / f"{slide_name}.md").write_text("\n".join(slide_lines), encoding="utf-8")
    draw_tier_matrix(tier_counts, title, subtitle, SLIDES_DIR / f"{slide_name}.png")

    print(by_source.to_string(index=False))
    print(f"Done. {n_items} items written to {paths['gold_set']}; report: {paths['gold_set_report']}; "
          f"slide table and figure: {SLIDES_DIR / slide_name}.md / .png")


if __name__ == "__main__":
    main()
