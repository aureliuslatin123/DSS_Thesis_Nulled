"""Step 2g - Final thread tiers from the LLM thread labels (no API).

Writes the thread -> tier table that steps 3 to 6 read with --tiers final:

  data/interim/final/thread_tiers.parquet
      topic_id, tier, label, tier_source
  data/interim/final_requests_grey/thread_tiers.parquet
      the same, but LLM "crime" in the request subforums (Requests, Graphic Requests) is
      recoded as grey: pre-declared sensitivity analysis (b).

Rules:
  - tier = the LLM label of the thread's initial post (prompt v2, claude-haiku-5-5);
  - LLM "unclear" -> tier "unknown" (never crime);
  - a thread without a valid LLM label (refused, not a label) gets its provisional
    subforum tier: tier_source = "provisional fallback";
  - a thread whose initial post was not labelled at all gets its provisional tier too:
    tier_source = "provisional fallback, no labelled initial post". These are the threads
    started before the forum start (their posts before 12 Jan 2015 are outside every
    window) and threads without a flagged first post.

Usage (from the project folder):
    python src/02g_final_tiers.py
"""

import duckdb
import pandas as pd

from config import (LLM_DIR, LLM_PROMPT_VERSION, POSTS_PARQUET, REQUEST_SUBFORUMS, RESULTS_DIR, TIERS,
                    interim_dir)
from utils import df_to_markdown

LLM_MODEL = "claude-haiku-5-5"


def build_final_tiers(provisional, llm):
    """One row per thread of the provisional table: the LLM tier where there is one,
    else the provisional tier, with the source of each tier."""
    tiers = provisional[["topic_id", "tier"]].rename(columns={"tier": "provisional_tier"})
    llm = llm[["thread_id", "label", "tier", "tier_source"]].rename(columns={"thread_id": "topic_id"})
    tiers = tiers.merge(llm, on="topic_id", how="left")
    not_labelled = tiers["tier"].isna()
    tiers.loc[not_labelled, "tier"] = tiers.loc[not_labelled, "provisional_tier"]
    tiers.loc[not_labelled, "tier_source"] = "provisional fallback, no labelled initial post"
    assert tiers["tier"].isin(TIERS).all() and tiers["topic_id"].is_unique
    return tiers[["topic_id", "tier", "label", "tier_source"]]


def recode_requests(tiers, subforum_of_thread):
    """Sensitivity analysis (b): LLM 'crime' in a request subforum becomes grey."""
    tiers = tiers.copy()
    in_request_subforum = tiers["topic_id"].map(subforum_of_thread).isin(REQUEST_SUBFORUMS)
    recode = in_request_subforum & (tiers["tier"] == "crime") & (tiers["tier_source"] == "llm")
    tiers.loc[recode, "tier"] = "grey"
    tiers.loc[recode, "tier_source"] = "llm, request subforum recoded crime -> grey"
    return tiers, int(recode.sum())


def main():
    provisional = pd.read_parquet(interim_dir("provisional") / "thread_tiers.parquet")
    llm = pd.read_parquet(LLM_DIR / f"{LLM_MODEL}__{LLM_PROMPT_VERSION}" / "thread_labels_all.parquet")
    final = build_final_tiers(provisional, llm)

    subforums = duckdb.sql(f"""SELECT topic_id, any_value(trim(subforum_name)) AS subforum
                               FROM read_parquet('{POSTS_PARQUET.as_posix()}') GROUP BY topic_id""").df()
    subforum_of_thread = dict(zip(subforums["topic_id"], subforums["subforum"]))
    requests_grey, n_recoded = recode_requests(final, subforum_of_thread)

    for name, table in [("final", final), ("final_requests_grey", requests_grey)]:
        folder = interim_dir(name)
        folder.mkdir(parents=True, exist_ok=True)
        table.to_parquet(folder / "thread_tiers.parquet", index=False)

    # ---- Report (counts only) ----------------------------------------------------------
    by_source = final.groupby(["tier_source", "tier"]).size().unstack(fill_value=0).reindex(columns=TIERS,
                                                                                            fill_value=0)
    by_source["threads"] = by_source.sum(axis=1)
    side_by_side = pd.DataFrame({"tier": TIERS,
                                 "provisional (subforum)": provisional["tier"].value_counts().reindex(TIERS, fill_value=0).to_numpy(),
                                 "final (LLM)": final["tier"].value_counts().reindex(TIERS, fill_value=0).to_numpy(),
                                 "final, requests as grey": requests_grey["tier"].value_counts().reindex(TIERS, fill_value=0).to_numpy()})
    agree = provisional.merge(final, on="topic_id", suffixes=("_provisional", "_final"))
    crosstab = pd.crosstab(agree["tier_provisional"], agree["tier_final"]).reindex(index=TIERS, columns=TIERS,
                                                                                  fill_value=0)
    lines = ["# Final thread tiers from the LLM labels (Step 2g)", "",
             f"Written by `src/02g_final_tiers.py`. LLM labels: {LLM_MODEL}, prompt {LLM_PROMPT_VERSION}. "
             f"{len(final):,} threads.", "",
             df_to_markdown(side_by_side), "",
             "## Where the final tier comes from", "",
             df_to_markdown(by_source.reset_index()), "",
             f"- Sensitivity variant (b): {n_recoded:,} LLM 'crime' threads in {', '.join(REQUEST_SUBFORUMS)} "
             f"recoded as grey.", "",
             "## Provisional tier (rows) against final tier (columns)", "",
             df_to_markdown(crosstab.reset_index().rename(columns={"tier_provisional": "provisional \\ final"})), ""]
    (RESULTS_DIR / "final_tiers.md").write_text("\n".join(lines), encoding="utf-8")
    print(side_by_side.to_string(index=False))
    print(by_source.to_string())
    print(f"Recoded in request subforums: {n_recoded:,}. Done. Report: results/final_tiers.md")


if __name__ == "__main__":
    main()
