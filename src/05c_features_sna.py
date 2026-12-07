"""Step 5c - SNA features from two networks of the feature window (Phase 4).

Two directed networks are built from the FEATURE WINDOW of a run only:
  sna_reply_  public reply network (data dictionary 1.16): edge replier -> thread starter,
              weight = number of replies. Edges to or from id 0 are left out.
  sna_pm_     private-message network (1.13): edge sender -> recipient, weight = number
              of messages (system and staff conversations were removed in Step 1).

The same measures on both networks, for every cohort user (a user who is not in a
network gets 0):
  _in_degree           log(1 + number of DIFFERENT users with an edge TO the user)
  _out_degree          log(1 + number of DIFFERENT users the user has an edge to)
  _pagerank            PageRank (weighted), as a percentile rank (0 to 1) among the users of
                       the network: scale-free, so windows of different size compare
  _betweenness         betweenness centrality, approximated from SNA_BETWEENNESS_SAMPLES
                       random source users (fixed seed), as a percentile rank among the
                       users with a value above 0; a value of 0 stays 0
  _crime_neighbours    log(1 + number of DIFFERENT users linked to the user in either
                       direction who posted in a crime thread in the feature window)

Eigenvector centrality (in the original plan) is not computed: on these directed,
sparse networks it does not converge reliably, and PageRank is its damped version.

Usage (from the project folder):
    python src/05c_features_sna.py --tiers final                   # supply design, run c1
    python src/05c_features_sna.py --tiers final --sample 0.3      # quick test
"""

import networkx as nx
import numpy as np
import pandas as pd

from config import DESIGNS, FEATURE_MONTHS, RUNS, SEED, SNA_BETWEENNESS_SAMPLES, interim_dir, report_path
from mappings import create_pm_edges, create_posts_table, create_user_tables, in_window
from utils import connect, df_to_markdown, parse_args, report_header, table, update_report


def percentile_rank(values, user_ids):
    """Percentile rank (0 to 1) of each cohort user among the users of the network with a
    value above 0. A value of exactly 0 (for betweenness: on no shortest path in the
    sample) stays 0, as do users outside the network; otherwise the many ties at 0 would
    get a middling rank."""
    values = pd.Series(values)
    ranks = values[values > 0].rank(pct=True)
    return pd.Series(user_ids).map(ranks).fillna(0.0).to_numpy()


def network_features(edges, user_ids, crime_users, prefix):
    """All measures of one network. `edges` has columns source, target, weight
    (one row per pair). Returns the feature table and a summary of the network."""
    graph = nx.DiGraph()
    graph.add_weighted_edges_from(edges[["source", "target", "weight"]].itertuples(index=False, name=None))
    in_degree = pd.Series(dict(graph.in_degree()))     # one edge per pair, so these count DIFFERENT users
    out_degree = pd.Series(dict(graph.out_degree()))
    pagerank = nx.pagerank(graph, weight="weight")
    k = min(SNA_BETWEENNESS_SAMPLES, graph.number_of_nodes())
    betweenness = nx.betweenness_centrality(graph, k=k, seed=SEED, normalized=True)

    # Crime-active neighbours: linked in either direction (the undirected view of the graph).
    undirected = graph.to_undirected(as_view=True)
    crime_set = set(crime_users)
    in_graph = set(graph.nodes)
    crime_neighbours = np.array([sum(1 for other in undirected.neighbors(user) if other in crime_set and other != user)
                                 if user in in_graph else 0 for user in user_ids])
    features = pd.DataFrame({
        f"{prefix}in_degree": np.log1p(pd.Series(user_ids).map(in_degree).fillna(0).to_numpy()),
        f"{prefix}out_degree": np.log1p(pd.Series(user_ids).map(out_degree).fillna(0).to_numpy()),
        f"{prefix}pagerank": percentile_rank(pagerank, user_ids),
        f"{prefix}betweenness": percentile_rank(betweenness, user_ids),
        f"{prefix}crime_neighbours": np.log1p(crime_neighbours)})
    summary = {"network": prefix.rstrip("_"), "users": graph.number_of_nodes(), "edges (pairs)": graph.number_of_edges(),
               "cohort users in the network %": f"{100 * np.isin(user_ids, list(in_graph)).mean():.1f}",
               "cohort users with a crime-active neighbour %": f"{100 * (crime_neighbours > 0).mean():.1f}",
               "betweenness sample": k}
    return features, summary


def main():
    args = parse_args("Step 5c: SNA features (reply and PM network)", choose_run=True)
    run = RUNS[args.run]
    cutoff = pd.Timestamp(run["cutoff"])
    data_dir = interim_dir(args.tiers, args.sample)
    setting = DESIGNS[args.design]
    labels = pd.read_parquet(data_dir / f"{setting['labels']}_{args.run}.parquet")     # the cohort of this run
    user_ids = np.sort(labels["user_id"].to_numpy())

    con = connect()
    create_user_tables(con, args.sample)
    create_posts_table(con, args.tiers)      # also creates the view `replies`
    create_pm_edges(con)

    # ---- The two networks of the feature window -------------------------------------------
    post_window = in_window("post_date", run["feature_start"], run["feature_end"])
    pm_window = in_window("msg_date", run["feature_start"], run["feature_end"])
    reply_edges = table(con, f"""
        SELECT replier AS source, starter AS target, count(*) AS weight, max(post_date) AS last_date
        FROM replies WHERE {post_window} AND replier <> 0 AND starter <> 0 AND replier <> starter
        GROUP BY replier, starter""")
    pm_edges = table(con, f"""
        SELECT sender AS source, recipient AS target, count(*) AS weight, max(msg_date) AS last_date
        FROM pm_edges WHERE {pm_window} AND sender <> 0 AND recipient <> 0 AND sender <> recipient
        GROUP BY sender, recipient""")
    # Leakage rule: no edge uses a reply or message from the cut-off or later.
    assert reply_edges["last_date"].max() < cutoff and pm_edges["last_date"].max() < cutoff
    crime_users = table(con, f"""SELECT DISTINCT author_id AS user_id FROM posts
                                 WHERE tier = 'crime' AND {post_window} AND author_id <> 0""")["user_id"]

    parts, summaries = [], []
    for edges, prefix in [(reply_edges, "sna_reply_"), (pm_edges, "sna_pm_")]:
        print(f"{prefix}: {len(edges):,} edges ...", flush=True)
        features, summary = network_features(edges, user_ids, crime_users, prefix)
        parts.append(features)
        summaries.append(summary)

    months = pd.date_range(run["feature_start"], periods=FEATURE_MONTHS, freq="MS")
    features = pd.concat([pd.DataFrame({"user_id": user_ids, "run": args.run})] + parts, axis=1)
    features["meta_last_feature_month_sna"] = months[-1]
    assert features["user_id"].is_unique and len(features) == len(user_ids)
    out_path = data_dir / f"{setting['prefix']}features_sna_{args.run}.parquet"
    features.to_parquet(out_path, index=False)

    # ---- Report -------------------------------------------------------------------------------
    feature_columns = [c for c in features.columns if c.startswith("sna_")]
    spread = pd.DataFrame([{"feature": c, "cohort users above 0 %": f"{100 * (features[c] > 0).mean():.1f}",
                            "mean": f"{features[c].mean():.3f}"} for c in feature_columns])
    lines = [f"## 5c. SNA features: reply and PM network (run {args.run})", "",
             f"Both networks are built from the feature window only ({run['feature_start']} to "
             f"{run['feature_end']}, end not included). Degrees on log scale; PageRank and betweenness as "
             f"percentile ranks among the users of the network with a value above 0 (a value of 0 stays 0; "
             f"scale-free); betweenness approximated with "
             f"{SNA_BETWEENNESS_SAMPLES} random sources (seed {SEED}); crime-active neighbours = linked users "
             f"who posted in a crime thread in the feature window. Eigenvector centrality is not used "
             f"(PageRank is its damped, convergent version).", "",
             df_to_markdown(pd.DataFrame(summaries)), "",
             df_to_markdown(spread), ""]
    update_report(report_path(args.tiers, args.sample, args.design),
                  report_header(args.tiers, args.sample, args.design), f"05c sna features {args.run}", lines)
    print(f"Done. {len(user_ids):,} users x {len(feature_columns)} SNA features written to {out_path}")


if __name__ == "__main__":
    main()
