# Feature checks (descriptive)

Written by `src/10_feature_checks.py`. Supply design, final tiers, cohort users of both runs. No model is fitted.

## PageRank as a percentile rank

Each user in a network gets at least PageRank's teleport share, and all users that nobody links to get exactly the same PageRank. In the percentile rank (`05c_features_sna.py`) these ties share one middle rank. Unlike betweenness, PageRank is never 0 inside the network, so the rule "a value of 0 stays 0" does not apply to these ties. The feature therefore has three parts: 0 (not in the network), one tie value (in the network, no incoming edge), and graded values near the top (at least one incoming edge).

| run | network | cohort users | distinct values | value 0 (not in the network) % | tie value (in the network, no incoming edge) % | the tie value | >= 1 incoming edge (graded values) % | range of graded values | Spearman with in-degree |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| c1 | reply | 17,483 | 1,485 | 6.8 | 84.2 | 0.462 | 8.9 | 0.924 to 1.000 | 0.78 |
| c1 | pm | 17,483 | 1,587 | 86.1 | 3.0 | 0.107 | 10.9 | 0.216 to 0.997 | 0.90 |
| c2 | reply | 21,207 | 2,588 | 3.8 | 83.0 | 0.437 | 13.2 | 0.874 to 1.000 | 0.90 |
| c2 | pm | 21,207 | 2,487 | 82.7 | 3.2 | 0.099 | 14.1 | 0.197 to 0.998 | 0.92 |

## Thread-context NLP features

Contrast = similarity to the crime centroid minus similarity to the benign-and-grey centroid, so the two features share a term.

| run | text | features | users with both | Pearson | Spearman |
| --- | --- | --- | --- | --- | --- |
| c1 | thread context (05d) | nlp_ctx_crime_sim_mean vs nlp_ctx_crime_contrast_mean | 17,458 | 0.34 | 0.30 |
| c1 | own text (05b), for reference | nlp_crime_sim_mean vs nlp_crime_contrast_mean | 17,119 | -0.31 | -0.14 |
| c2 | thread context (05d) | nlp_ctx_crime_sim_mean vs nlp_ctx_crime_contrast_mean | 21,155 | 0.40 | 0.39 |
| c2 | own text (05b), for reference | nlp_crime_sim_mean vs nlp_crime_contrast_mean | 20,913 | -0.38 | -0.25 |
