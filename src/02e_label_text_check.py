"""Step 2e - How many initial posts hold private details that are masked? (no API)

The text that goes to the annotators and to the LLM is prepared by
label_text.prepare_label_text: links, e-mail addresses, logins, chat contacts and IP
addresses are replaced by placeholders. This script applies it to the title and text of every initial
post (the input of the thread labelling) and counts the posts in which each placeholder
occurs. Results: results/label_text_masking.md (counts only).

With --examples N it also prints N short pieces of MASKED text per placeholder to the
terminal, to check by eye that the masking does what it should. They are not written to
any file.

Usage (from the project folder):
    python src/02e_label_text_check.py
    python src/02e_label_text_check.py --examples 5
"""

import argparse
import re

import numpy as np
import pandas as pd

from config import (CHAT_SERVICES, DATA_END, FORUM_START, LABEL_TEXT_MAX_CHARS, LABEL_TEXT_VERSION,
                    POSTS_PARQUET, RESULTS_DIR, SEED)
from label_text import prepare_label_text
from mappings import in_window
from utils import connect, df_to_markdown, table

PLACEHOLDERS = ["_URL_", "_EMAIL_", "_CREDENTIAL_", "_HANDLE_", "_IP_"]
PRIVATE_PLACEHOLDERS = ["_CREDENTIAL_", "_HANDLE_", "_IP_"]
SIZE_CLASSES = [("1", 1, 1), ("2 to 9", 2, 9), ("10 to 99", 10, 99), ("100 to 999", 100, 999),
                ("1,000 or more", 1000, 10**9)]


def count_masked(text, placeholder):
    """Number of items behind one placeholder in a prepared text: "_IP_ x 40" counts as 40."""
    found = re.findall(placeholder + r"(?: x (\d+))?", text)
    return sum(int(n) if n else 1 for n in found)


def main():
    parser = argparse.ArgumentParser(description="Step 2e: count masked private details in the label text")
    parser.add_argument("--examples", type=int, default=0,
                        help="print this many short masked examples per placeholder (terminal only)")
    args = parser.parse_args()

    con = connect()
    posts = table(con, f"""
        SELECT topic_id AS thread_id, title, text
        FROM read_parquet('{POSTS_PARQUET.as_posix()}')
        WHERE is_first_post AND {in_window('post_date', FORUM_START, DATA_END)}
        ORDER BY topic_id""")

    # The whole text is masked here (no cut), so the counts cover everything a post holds.
    # The text that is sent is cut at LABEL_TEXT_MAX_CHARS after the masking.
    no_cut = 10**9
    posts["masked_text"] = [prepare_label_text(t, no_cut) for t in posts["text"]]
    posts["masked_title"] = [prepare_label_text(t, no_cut) for t in posts["title"]]
    both = posts["masked_title"] + " " + posts["masked_text"]

    n_posts = len(posts)
    rows = []
    for placeholder in PLACEHOLDERS:
        in_post = both.str.contains(placeholder, regex=False)
        rows.append({"placeholder": placeholder, "initial posts": int(in_post.sum()),
                     "% of initial posts": f"{100 * in_post.mean():.1f}"})
    counts = pd.DataFrame(rows)
    private = both.str.contains("|".join(PRIVATE_PLACEHOLDERS), regex=True)

    # How many logins and IP addresses does a post hold? (one row per size class)
    n_logins = both.map(lambda text: count_masked(text, "_CREDENTIAL_"))
    n_ips = both.map(lambda text: count_masked(text, "_IP_"))
    sizes = pd.DataFrame([
        {"number masked in the post": label,
         "posts with logins": int(((n_logins >= low) & (n_logins <= high)).sum()),
         "posts with IP addresses": int(((n_ips >= low) & (n_ips <= high)).sum())}
        for label, low, high in SIZE_CLASSES])

    # Does the cut at LABEL_TEXT_MAX_CHARS still leave a placeholder for a long list?
    cut_text = posts["masked_text"].str.slice(0, LABEL_TEXT_MAX_CHARS)
    lost = int((posts["masked_text"].str.contains("_CREDENTIAL_", regex=False)
                & ~cut_text.str.contains("_CREDENTIAL_", regex=False)).sum())

    # Posts that name a chat service but have no masked contact: most only mention the
    # service ("add me on skype"), but a contact written in an unusual way would be here too.
    names_service = both.str.contains(r"\b(?:" + "|".join(CHAT_SERVICES) + r")\b", case=False, regex=True)
    service_no_handle = int((names_service & ~both.str.contains("_HANDLE_", regex=False)).sum())

    # What still looks private after the masking? (counts of posts)
    left_email = int(both.str.contains(r"[A-Za-z0-9._%+-]{2,}@[A-Za-z0-9-]{2,}", regex=True).sum())
    left_ip = int(both.str.contains(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])", regex=True).sum())
    left_pairs = int(both.str.contains(
        r"(?:(?<!\S)[A-Za-z][\w.-]{2,31}:[^\s:\[\]]*\d[^\s:\[\]]*\s+){2,}", regex=True).sum())

    lines = ["# Private details masked in the label text (Step 2)", "",
             f"Written by `src/02e_label_text_check.py`. Title and text of all {n_posts:,} initial thread "
             f"posts of the observed period, after `label_text.prepare_label_text` (masking version "
             f"{LABEL_TEXT_VERSION}). A post counts for a "
             f"placeholder when it occurs at least once in its title or text.", "",
             df_to_markdown(counts), "",
             f"- Initial posts with at least one masked login, chat contact or IP address: "
             f"{int(private.sum()):,} ({100 * private.mean():.1f}%).",
             f"- Logins masked in total: {int(n_logins.sum()):,}; IP addresses masked in total: "
             f"{int(n_ips.sum()):,}. A row of them is shown as `_CREDENTIAL_ x N` or `_IP_ x N`.", "",
             df_to_markdown(sizes), "",
             f"- Chat services looked for: {', '.join(CHAT_SERVICES)}.",
             f"- Posts whose masked logins all lie beyond the cut at {LABEL_TEXT_MAX_CHARS:,} characters "
             f"(the placeholder is then not in the text that is sent): {lost:,}.", "",
             "## What is left after the masking", "",
             f"- Initial posts that still contain something of the form `name@word`: {left_email:,}.",
             f"- Initial posts that still contain four numbers with dots (`1.0.0.8`): {left_ip:,}. A single "
             f"one without a port is only masked when it does not look like a version number.",
             f"- Initial posts that still contain two or more `word:value` pairs with a digit in a row "
             f"(mostly settings such as `Level:30`; a login list would look the same): {left_pairs:,}.",
             f"- Initial posts that name a chat service without a masked contact: {service_no_handle:,}.", "",
             "## Limits", "",
             "- The patterns are rules of thumb. A login written in another form (for example user name "
             "and password on separate lines without a colon, or inside a picture or a linked file) is "
             "not found. A single `name:password` without a digit in the password is not masked, because "
             "it cannot be told apart from an ordinary `word:value`.",
             "- A single `word: value9` that is not a login is sometimes masked as `_CREDENTIAL_` (for "
             "example account details such as points or a balance). Words that clearly are not account "
             "details are excluded (`CREDENTIAL_LABEL_WORDS` in `src/config.py`).",
             "- IPv6 addresses are not masked. A single IPv4 address without a port is left alone when "
             "fewer than two of its four numbers have two digits, or when a word such as `version` stands "
             "in front of it, because version numbers have the same form.",
             f"- A chat contact is only found directly after the name of the service. {service_no_handle:,} "
             f"initial posts name a chat service without a masked contact. Most of them only mention "
             f"the service, but a contact written in an unusual way would be among them.", ""]
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "label_text_masking.md").write_text("\n".join(lines), encoding="utf-8")
    print(counts.to_string(index=False))
    print(sizes.to_string(index=False))
    print(f"Posts with a masked login, chat contact or IP address: {int(private.sum()):,} of {n_posts:,}")
    print(f"Left after masking: name@word in {left_email:,} posts, four dotted numbers in {left_ip:,} posts")

    # ---- Examples of MASKED text, terminal only -------------------------------------------
    if args.examples > 0:
        rng = np.random.default_rng(SEED)
        for placeholder in PRIVATE_PLACEHOLDERS:
            texts = posts.loc[posts["masked_text"].str.contains(placeholder, regex=False), "masked_text"]
            print(f"\n{placeholder}: {args.examples} of {len(texts):,} posts, 70 characters on each side")
            for text in texts.iloc[rng.choice(len(texts), size=args.examples, replace=False)]:
                at = text.index(placeholder)
                print("  ..." + text[max(0, at - 70): at + len(placeholder) + 70].replace("\n", " ") + "...")
    print("Done. Report: results/label_text_masking.md")


if __name__ == "__main__":
    main()
