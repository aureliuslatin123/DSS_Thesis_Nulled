"""Step 10 - Descriptive checks of two feature definitions (no modelling).

1. PageRank as a percentile rank (05c_features_sna.py). In PageRank every user in the
   network gets at least the "teleport" share, and all users that nobody links to get
   exactly the same value. In the percentile rank these ties share one middle rank, so
   the feature may take only a few distinct values. Reported per run and network:
     - share of cohort users with value 0 (not in the network in the feature window);
     - share at the single tie value (in the network, no incoming edge) and that value;
     - share with at least one incoming edge (the only users with a graded value).
2. Correlation between the two thread-context NLP features
   nlp_ctx_crime_sim_mean and nlp_ctx_crime_contrast_mean (05d), and for reference the
   same pair on the user's own text (05b).

Output: results/feature_checks.md

Usage (from the project folder):
    python src/10_feature_checks.py
"""

import importlib.util

import pandas as pd

from config import RESULTS_DIR, SRC_DIR
from utils import df_to_markdown

_spec = importlib.util.spec_from_file_location("test_c2", SRC_DIR / "07_test_c2.py")
test_c2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(test_c2)


def pagerank_profile(data, network, run):
    """How the percentile-ranked PageRank of one network is spread over the cohort."""
    pagerank, in_degree = data[f"sna_{network}_pagerank"], data[f"sna_{network}_in_degree"]
    tied = (pagerank > 0) & (in_degree == 0)                    # in the network, nobody links to the user
    tie_values = pagerank[tied].round(6).unique()
    assert len(tie_values) <= 1, "users without incoming edges should share one value"
    return {"run": run, "network": network, "cohort users": f"{len(data):,}",
            "distinct values": f"{pagerank.nunique():,}",
            "value 0 (not in the network) %": f"{100 * (pagerank == 0).mean():.1f}",
            "tie value (in the network, no incoming edge) %": f"{100 * tied.mean():.1f}",
            "the tie value": f"{tie_values[0]:.3f}" if len(tie_values) else "-",
            ">= 1 incoming edge (graded values) %": f"{100 * (in_degree > 0).mean():.1f}",
            "range of graded values": (f"{pagerank[in_degree > 0].min():.3f} to {pagerank[in_degree > 0].max():.3f}"
                                       if (in_degree > 0).any() else "-"),
            "Spearman with in-degree": f"{pagerank.corr(in_degree, method='spearman'):.2f}"}


def correlation_row(data, run, text, a, b):
    both = data[a].notna() & data[b].notna()
    return {"run": run, "text": text, "features": f"{a} vs {b}", "users with both": f"{int(both.sum()):,}",
            "Pearson": f"{data[a].corr(data[b]):.2f}", "Spearman": f"{data[a].corr(data[b], method='spearman'):.2f}"}


def main():
    pagerank_rows, correlation_rows = [], []
    for run in ["c1", "c2"]:
        data = test_c2.load_run("final", "supply", run)
        for network in ["reply", "pm"]:
            pagerank_rows.append(pagerank_profile(data, network, run))
        correlation_rows.append(correlation_row(data, run, "thread context (05d)",
                                                "nlp_ctx_crime_sim_mean", "nlp_ctx_crime_contrast_mean"))
        correlation_rows.append(correlation_row(data, run, "own text (05b), for reference",
                                                "nlp_crime_sim_mean", "nlp_crime_contrast_mean"))
    pagerank_table, correlation_table = pd.DataFrame(pagerank_rows), pd.DataFrame(correlation_rows)
    print(pagerank_table.to_string(index=False))
    print(correlation_table.to_string(index=False))

    lines = ["# Feature checks (descriptive)", "",
             "Written by `src/10_feature_checks.py`. Supply design, final tiers, cohort users of both runs. "
             "No model is fitted.", "",
             "## PageRank as a percentile rank", "",
             "Each user in a network gets at least PageRank's teleport share, and all users that nobody links to "
             "get exactly the same PageRank. In the percentile rank (`05c_features_sna.py`) these ties share "
             "one middle rank. Unlike betweenness, PageRank is never 0 inside the network, so the rule \"a value "
             "of 0 stays 0\" does not apply to these ties. The feature therefore has three parts: 0 (not in the "
             "network), one tie value (in the network, no incoming edge), and graded values near the top (at "
             "least one incoming edge).", "",
             df_to_markdown(pagerank_table), "",
             "## Thread-context NLP features", "",
             "Contrast = similarity to the crime centroid minus similarity to the benign-and-grey centroid, so the "
             "two features share a term.", "",
             df_to_markdown(correlation_table), ""]
    (RESULTS_DIR / "feature_checks.md").write_text("\n".join(lines), encoding="utf-8")
    print("Done. Report: results/feature_checks.md")


if __name__ == "__main__":
    main()
