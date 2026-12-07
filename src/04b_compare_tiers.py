"""Step 4b - Cohort and labels side by side: provisional tiers, final LLM tiers, and the
pre-declared sensitivity variants. No modelling, counts only.

  provisional            subforum tiers (pilot)
  final                  LLM thread labels, entry = at least M_ENTRY crime-thread posts
  final, m = 5           sensitivity (a): entry = at least SENSITIVITY_M crime-thread posts
  final, requests grey   sensitivity (b): LLM crime in request subforums recoded as grey

Reads labels_<run>.parquet of each tier source (written by 04_labels.py) and the cohort
table of the step-4 report of each source (active users, churn, removed users).
Output: results/tier_comparison.md

Usage (from the project folder):
    python src/04b_compare_tiers.py
"""

import pandas as pd

from config import M_ENTRY, RESULTS_DIR, RUNS, SENSITIVITY_M, interim_dir, report_path
from utils import df_to_markdown

VARIANTS = [("provisional", "provisional", M_ENTRY),
            ("final (LLM)", "final", M_ENTRY),
            (f"final, m = {SENSITIVITY_M}", "final", SENSITIVITY_M),
            ("final, requests as grey", "final_requests_grey", M_ENTRY)]
REPORT_ROWS = ["active in feature window", "not active in label window (churn)", "active in both windows",
               "removed: crime post before cut-off", "COHORT"]


def report_table(tier_source):
    """The cohort table (section 4.1) of the step-4 report: {row name: {run: number}}."""
    text = report_path(tier_source).read_text(encoding="utf-8")
    section = text.split("### 4.1", 1)[1].split("###", 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 1 + len(RUNS) and cells[0] in REPORT_ROWS:
            rows[cells[0]] = dict(zip(RUNS, cells[1:]))
    return rows


def main():
    rows = []
    for name, tier_source, m in VARIANTS:
        table = report_table(tier_source)
        for run in RUNS:
            labels = pd.read_parquet(interim_dir(tier_source) / f"labels_{run}.parquet")
            entry = labels["crime_posts"] >= m
            provider = entry & (labels["crime_threads"] >= 1)
            rows.append({"variant": name, "run": run,
                         **{row: table[row][run] for row in REPORT_ROWS[:-1]},
                         "cohort": f"{len(labels):,}",
                         "entry": f"{int(entry.sum()):,}", "entry %": f"{100 * entry.mean():.2f}",
                         "provider": f"{int(provider.sum()):,}", "provider %": f"{100 * provider.mean():.2f}"})
    comparison = pd.DataFrame(rows)
    lines = ["# Cohort and labels: provisional tiers against the final LLM tiers (Step 4b)", "",
             "Written by `src/04b_compare_tiers.py`. Counts only, no modelling. Entry = at least m posts in "
             f"crime threads in the label window (main analysis m = {M_ENTRY}); provider = entrant who started "
             "a crime thread. The cohort excludes users with any crime-thread post before the cut-off, so a "
             "tier source with more crime threads gives a smaller cohort. Churn = active in the feature "
             "window but not in the label window; it does not depend on the tiers.", "",
             df_to_markdown(comparison), ""]
    (RESULTS_DIR / "tier_comparison.md").write_text("\n".join(lines), encoding="utf-8")
    print(comparison.to_string(index=False))
    print("Done. Report: results/tier_comparison.md")


if __name__ == "__main__":
    main()
