"""Step 6b - The current design (entry) and the proposed design (supply) side by side.

Counts come from the label files of both designs and both tier sources (final LLM tiers,
and the pre-declared sensitivity variant with request subforums as grey). Model results
are copied from the step-6 sections of the two reports (c1 cross-validation only; the
test run c2 is counted, never modelled). Output: results/design_comparison.md

Usage (from the project folder):
    python src/06b_design_comparison.py
"""

import pandas as pd

from config import M_ENTRY, RESULTS_DIR, RUNS, SENSITIVITY_M, interim_dir, report_path
from utils import df_to_markdown

TIER_SOURCES = [("final", "final LLM tiers"), ("final_requests_grey", "requests as grey (sensitivity b)")]


def entry_rows(tier_source, tier_name):
    """Counts of the current design: cohort, entry (m = 3 and m = 5), provider."""
    rows = []
    for run in RUNS:
        labels = pd.read_parquet(interim_dir(tier_source) / f"labels_{run}.parquet")
        n = len(labels)
        rows.append({"design": "entry (current)", "tiers": tier_name, "run": run, "cohort": n,
                     "target": f"entry, m = {M_ENTRY}", "positives": int(labels["y_entry"].sum()),
                     "prevalence %": f"{100 * labels['y_entry'].mean():.2f}"})
        for name, values in [(f"entry, m = {SENSITIVITY_M} (sensitivity a)", labels["crime_posts"] >= SENSITIVITY_M),
                             ("provider (secondary)", labels["y_provider"])]:
            rows.append({"design": "entry (current)", "tiers": tier_name, "run": run, "cohort": n,
                         "target": name, "positives": int(values.sum()), "prevalence %": f"{100 * values.mean():.2f}"})
    return rows


def supply_rows(tier_source, tier_name):
    """Counts of the supply design: cohort, the three targets, crime consumers in the cohort."""
    rows = []
    for run in RUNS:
        labels = pd.read_parquet(interim_dir(tier_source) / f"supply_labels_{run}.parquet")
        n = len(labels)
        for name, column in [("starts >= 1 crime thread (main)", "y_supply"),
                             ("starts >= 2 crime threads (sensitivity)", "y_supply_2"),
                             ("crime thread with >= 3 repliers (sensitivity)", "y_supply_r3")]:
            rows.append({"design": "supply (proposal)", "tiers": tier_name, "run": run, "cohort": n,
                         "target": name, "positives": int(labels[column].sum()),
                         "prevalence %": f"{100 * labels[column].mean():.2f}"})
    return rows


def model_tables(design):
    """The tables of sections 6.2 (feature groups) and 6.3 (top k) of a step-6 report."""
    text = report_path("final", design=design).read_text(encoding="utf-8")
    section = text.split("## 6. Pilot models", 1)[1]
    parts = {}
    for key, start in [("groups", "### 6.2"), ("top", "### 6.3"), ("shuffled", "### 6.4")]:
        block = section.split(start, 1)[1].split("###", 1)[0]
        parts[key] = "\n".join(line for line in block.splitlines() if line.startswith("|"))
    return parts


def main():
    counts = pd.DataFrame([row for source, name in TIER_SOURCES
                           for row in entry_rows(source, name) + supply_rows(source, name)])
    counts["cohort"] = counts["cohort"].map("{:,}".format)
    counts["positives"] = counts["positives"].map("{:,}".format)
    consumers = []
    for run in RUNS:
        labels = pd.read_parquet(interim_dir("final") / f"supply_labels_{run}.parquet")
        share = (labels["crime_replies_before"] > 0).mean()
        consumers.append(f"{run}: {int((labels['crime_replies_before'] > 0).sum()):,} of {len(labels):,} "
                         f"({100 * share:.1f}%)")
    entry_models, supply_models = model_tables("entry"), model_tables("supply")

    lines = ["# Design comparison: entry (previous design) and supply escalation (main design)", "",
             "Written by `src/06b_design_comparison.py`. Final LLM thread tiers unless stated. Models: "
             "cross-validation inside c1 only; c2 is counted, never modelled. The supply design became the main "
             "design on 17 Nov 2026; the entry design is kept for this comparison only.", "",
             "| | Entry (previous design) | Supply escalation (main design) |",
             "| --- | --- | --- |",
             "| Cohort at cut-off | active in feature and label window; NO post in a crime thread before the "
             "cut-off | active in feature and label window; never STARTED a crime thread before the cut-off "
             "(crime replies allowed) |",
             f"| Target | at least {M_ENTRY} posts in crime threads in the label window | starts at least 1 "
             "crime thread in the label window |",
             f"| Sensitivity | m = {SENSITIVITY_M}; requests as grey | at least 2 crime threads; a crime thread "
             "with at least 3 repliers; requests as grey |",
             "| Secondary outcome (scored, not modelled) | provider (entrant who starts a crime thread) | crime "
             "thread with at least 3 repliers |",
             "| Extra features | none | monthly crime replies and crime share (mean, change, slope); "
             "crime-active neighbours in the reply network |", "",
             "## Cohorts and positives", "",
             df_to_markdown(counts), "",
             f"- Supply cohort users who replied in crime threads before the cut-off: {'; '.join(consumers)}.", "",
             "## Pilot models, entry design (c1 cross-validation)", "",
             "AUPRC of random guessing = prevalence.", "",
             entry_models["groups"], "", "Top k of the entry ranking:", "", entry_models["top"], "",
             "Shuffled-label check:", "", entry_models["shuffled"], "",
             "## Pilot models, supply design (c1 cross-validation)", "",
             "AUPRC of random guessing = prevalence.", "",
             supply_models["groups"], "", "Top k of the supply ranking:", "", supply_models["top"], "",
             "Shuffled-label check:", "", supply_models["shuffled"], ""]
    (RESULTS_DIR / "design_comparison.md").write_text("\n".join(lines), encoding="utf-8")
    print(counts.to_string(index=False))
    print("Done. Report: results/design_comparison.md")


if __name__ == "__main__":
    main()
