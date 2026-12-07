"""Step 2b - Gold sample for the human annotators (no API is called here).

Draws a stratified random sample of initial thread posts for one annotation round and
writes, in data/interim/gold/ (inside data/, so never committed):

  round 1 (development set)               round 2 (test set)
  gold_sample_annotator_A.csv             gold_sample_round2_annotator_A.csv
  gold_sample_annotator_B.csv             gold_sample_round2_annotator_B.csv
  gold_sample_key.csv                     gold_sample_round2_key.csv

  annotator files: item_id, subforum, title, text, label, comment
                   (the same items in both; each annotator fills in one file alone)
  key file:        item_id, thread_id, stratum   (not for the annotators)

Stratified = the same number of threads from each provisional tier (benign, grey,
crime, unknown), so every kind of content is present, including the Archive threads
that have no tier at all. Within a tier the draw is random with a fixed seed.
Threads of an earlier round are never drawn again.

No user information is exported: no author id, no user name. In the text, links,
e-mail addresses, logins, chat contacts and IP addresses are replaced by _URL_, _EMAIL_,
_CREDENTIAL_, _HANDLE_ and _IP_ (label_text.py). Round 1 was drawn with links and e-mail
addresses masked only.

Usage (from the project folder):
    python src/02b_gold_sample.py --round 2
    python src/02b_gold_sample.py --round 2 --force   # overwrite existing files (LOSES annotations!)
"""

import argparse
import sys

import numpy as np
import pandas as pd

from config import (DATA_END, FORUM_START, GOLD_DIR, GOLD_ROUNDS, GOLD_SAMPLE_SIZE, LABEL_TEXT_MAX_CHARS,
                    POSTS_PARQUET, GOLD_ROUND_TEXT_VERSION, SEED, THREAD_LABELS, TIERS, gold_paths,
                    interim_dir)
from mappings import in_window
from label_text import prepare_label_text
from utils import connect, df_to_markdown, spreadsheet_safe, table


def draw_sample(candidates, seed):
    """Draw the same number of threads from each provisional tier and shuffle them.
    `candidates` has one row per thread with the column `stratum`."""
    per_stratum = GOLD_SAMPLE_SIZE // len(TIERS)
    assert per_stratum * len(TIERS) == GOLD_SAMPLE_SIZE, "sample size must be divisible by the number of tiers"
    rng = np.random.default_rng(seed)
    drawn = []
    for tier in TIERS:   # fixed order, so the draw is the same every time
        pool = candidates[candidates["stratum"] == tier]
        drawn.append(pool.loc[rng.choice(pool.index, size=per_stratum, replace=False)])
    sample = pd.concat(drawn)
    # Shuffle, so the annotators cannot see from the order which stratum an item is from.
    sample = sample.loc[rng.permutation(sample.index)].reset_index(drop=True)
    sample.insert(0, "item_id", np.arange(1, len(sample) + 1))
    return sample


def main():
    parser = argparse.ArgumentParser(description="Step 2b: gold sample for human annotation")
    parser.add_argument("--round", type=int, required=True, choices=list(GOLD_ROUNDS),
                        help="annotation round: 1 = development set, 2 = test set")
    parser.add_argument("--force", action="store_true",
                        help="overwrite existing sample files (annotations in them are lost)")
    args = parser.parse_args()
    paths = gold_paths(args.round)

    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    annotator_paths = [paths["A"], paths["B"]]
    existing = [p for p in annotator_paths + [paths["key"]] if p.exists()]
    if existing and not args.force:
        sys.exit(f"{existing[0]} already exists. The annotators may have started; nothing was "
                 f"changed. Use --force only if you really want a fresh sample.")

    # ---- Candidates: one row per thread = its initial post, in the observed period ----
    con = connect()
    tiers_path = interim_dir("provisional") / "thread_tiers.parquet"
    candidates = table(con, f"""
        SELECT p.topic_id AS thread_id, t.tier AS stratum, trim(p.subforum_name) AS subforum,
               p.title, p.text
        FROM read_parquet('{POSTS_PARQUET.as_posix()}') p
        JOIN read_parquet('{tiers_path.as_posix()}') t ON t.topic_id = p.topic_id
        WHERE p.is_first_post AND {in_window('p.post_date', FORUM_START, DATA_END)}
        ORDER BY p.topic_id""")
    n_threads = len(candidates)

    # ---- Threads of earlier rounds are not drawn again ---------------------------------------
    used_threads = set()
    for earlier_round in range(1, args.round):
        earlier_key = gold_paths(earlier_round)["key"]
        if not earlier_key.exists():
            sys.exit(f"{earlier_key} not found: round {earlier_round} must exist before round {args.round}.")
        used_threads.update(pd.read_csv(earlier_key)["thread_id"])
    candidates = candidates[~candidates["thread_id"].isin(used_threads)]

    # ---- Stratified draw: the same number of threads per provisional tier ---------------
    # Each round has its own fixed seed: SEED for round 1, SEED + 1 for round 2.
    seed = SEED + args.round - 1
    sample = draw_sample(candidates, seed)
    assert not sample["thread_id"].isin(used_threads).any()

    # ---- Text as the annotators (and later the LLM) see it ------------------------------------
    sample["was_cut"] = sample["text"].str.len() > LABEL_TEXT_MAX_CHARS
    # Each round has its own version of the masking (round 1: links and e-mail addresses only).
    text_version = GOLD_ROUND_TEXT_VERSION[args.round]
    for column in ["text", "title"]:
        sample[column] = sample[column].map(
            lambda t: prepare_label_text(t, LABEL_TEXT_MAX_CHARS, text_version))

    sheet = sample[["item_id", "subforum", "title", "text"]].copy()
    for column in ["subforum", "title", "text"]:
        sheet[column] = sheet[column].map(spreadsheet_safe)
    sheet["label"] = ""      # to fill in: one of THREAD_LABELS
    sheet["comment"] = ""    # optional remark of the annotator
    for path in annotator_paths:
        # utf-8-sig: Excel then recognises the file as UTF-8.
        sheet.to_csv(path, index=False, encoding="utf-8-sig")
    sample[["item_id", "thread_id", "stratum"]].to_csv(paths["key"], index=False)

    # ---- Report (counts only) ------------------------------------------------------------------
    strata = (sample.groupby("stratum").agg(items=("item_id", "size"), subforums=("subforum", "nunique"))
              .reindex(TIERS).reset_index())
    pool_sizes = candidates["stratum"].value_counts()
    strata["threads to draw from"] = strata["stratum"].map(pool_sizes)
    lengths = sample["text"].str.len()
    lines = [f"# Gold sample for thread labels, round {args.round}: {GOLD_ROUNDS[args.round]} (Step 2)", "",
             f"Written by `src/02b_gold_sample.py --round {args.round}` (seed {seed}). {len(sample)} initial "
             f"thread posts, {GOLD_SAMPLE_SIZE // len(TIERS)} from each provisional tier, drawn at random from "
             f"the {len(candidates):,} threads started in the observed period that were not in an earlier "
             f"round ({n_threads:,} threads in total, {len(used_threads)} left out). The files are in "
             f"`data/interim/gold/` and are not committed, because they contain post text.", "",
             df_to_markdown(strata), "",
             f"- Text length (characters, after preparation): median {lengths.median():.0f}, "
             f"longest {lengths.max():,}; {int(sample['was_cut'].sum())} texts were cut at "
             f"{LABEL_TEXT_MAX_CHARS:,} characters; {int((lengths == 0).sum())} have no text (title only).",
             "- URLs and e-mail addresses are replaced by `_URL_` and `_EMAIL_` (as in Hoheisel et al. 2026)"
             + ("; logins by `_CREDENTIAL_`, chat contacts by `_HANDLE_` and IP addresses by `_IP_`"
                if text_version >= 2 else "; logins, chat contacts and IP addresses were not yet masked")
             + f" (masking version {text_version}).",
             f"- Items with a masked login, chat contact or IP address: "
             f"{int((sample['text'] + sample['title']).str.contains('_CREDENTIAL_|_HANDLE_|_IP_').sum())}.",
             "- No author id or user name is exported.",
             f"- Labels to fill in: {', '.join(THREAD_LABELS)}. Instructions: `config/annotation_guide.md`.", ""]
    paths["sample_report"].write_text("\n".join(lines), encoding="utf-8")
    print(strata.to_string(index=False))
    print(f"Done. Files for the annotators: {annotator_paths[0]} and {annotator_paths[1].name}")


if __name__ == "__main__":
    main()
