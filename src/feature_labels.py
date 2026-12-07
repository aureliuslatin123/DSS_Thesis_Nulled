"""Readable names for the features, for figures (config/feature_labels.csv).

The CSV holds one row per feature: column name, group (B, N, S), a short label for
figures and a one-line definition. Run this file to write the table for the appendix:

    python src/feature_labels.py        -> results/feature_labels.md
"""

import pandas as pd

from config import CONFIG_DIR, RESULTS_DIR
from utils import df_to_markdown

LABELS_CSV = CONFIG_DIR / "feature_labels.csv"
MISSING_PREFIX = "missing: "        # name of a missing-value flag added by the imputer (07_test_c2.py)


def load_labels():
    """{feature column: readable label}."""
    table = pd.read_csv(LABELS_CSV)
    assert table["feature"].is_unique
    return dict(zip(table["feature"], table["label"]))


def readable(name, labels):
    """The label of a feature; a missing-value flag gets ' (value missing)' after the label.
    A feature without a label is an error, so no raw name ends up in a figure unnoticed."""
    if name.startswith(MISSING_PREFIX):
        return f"{labels[name[len(MISSING_PREFIX):]]} (value missing)"
    return labels[name]


def main():
    table = pd.read_csv(LABELS_CSV)
    lines = ["# Feature names and labels (appendix)", "",
             "Written by `src/feature_labels.py` from `config/feature_labels.csv`. Figures use the label; "
             "code and tables use the column name. Group: B = behavioural, N = NLP, S = network. "
             "Change = mean of months 4-5 minus mean of months 1-2 of the feature window; slope = OLS slope over "
             "the periods. A missing-value flag of a feature is shown as \"<label> (value missing)\".", "",
             df_to_markdown(table.rename(columns={"feature": "column name"})), ""]
    (RESULTS_DIR / "feature_labels.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(table)} features. Done. Table: results/feature_labels.md")


if __name__ == "__main__":
    main()
