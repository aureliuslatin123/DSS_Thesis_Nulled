"""Reading and checking the files of the human annotators (gold sample, Step 2).

Used by 02c_gold_agreement.py and 02d_gold_set.py, so both scripts read the labels in
exactly the same way and run the same checks before computing anything.
"""

import io
import sys

import pandas as pd

from config import (DATA_END, FORUM_START, GOLD_CORRECTIONS_CSV, LABEL_TEXT_MAX_CHARS, POSTS_PARQUET,
                    GOLD_ROUND_TEXT_VERSION, THREAD_LABELS, gold_paths)
from mappings import in_window
from label_text import prepare_label_text
from utils import connect, spreadsheet_safe, table

SHEET_COLUMNS = ["item_id", "subforum", "title", "text", "label", "comment"]


def read_table(path, required_columns):
    """Read a CSV that a person edited, with every column as text.

    Excel sometimes saves a CSV with ';' between the columns and in the Windows
    encoding instead of UTF-8, so both are tried.
    """
    try:
        content = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        content = path.read_text(encoding="cp1252")
    first_line = content.split("\n", 1)[0]
    separator = ";" if first_line.count(";") > first_line.count(",") else ","
    # dtype=str and keep_default_na=False: an empty cell stays "" and nothing is converted.
    sheet = pd.read_csv(io.StringIO(content), sep=separator, dtype=str, keep_default_na=False)
    missing = [c for c in required_columns if c not in sheet.columns]
    if missing:
        sys.exit(f"{path}: column(s) {missing} not found. Columns in the file: {list(sheet.columns)}")
    sheet["item_id"] = sheet["item_id"].astype(int)
    return sheet[required_columns].sort_values("item_id").reset_index(drop=True)


def read_annotations(path):
    """Read one annotator's file, with the label in lower case and without spaces around it."""
    sheet = read_table(path, SHEET_COLUMNS)
    sheet["label"] = sheet["label"].str.strip().str.lower()
    return sheet


def original_items(key, text_version):
    """The items exactly as 02b_gold_sample.py wrote them, rebuilt from the cleaned posts
    and the key. Used to check that nothing but the labels changed in an annotator's file.
    text_version: the version of the masking the round was drawn with."""
    con = connect()
    con.register("key", key)
    items = table(con, f"""
        SELECT k.item_id, trim(p.subforum_name) AS subforum, p.title, p.text
        FROM key k
        JOIN read_parquet('{POSTS_PARQUET.as_posix()}') p ON p.topic_id = k.thread_id
        WHERE p.is_first_post AND {in_window('p.post_date', FORUM_START, DATA_END)}
        ORDER BY k.item_id""")
    assert len(items) == len(key), "every item of the key must be found exactly once"
    for column in ["title", "text"]:
        items[column] = items[column].map(lambda t: prepare_label_text(t, LABEL_TEXT_MAX_CHARS, text_version))
    for column in ["subforum", "title", "text"]:
        items[column] = items[column].map(spreadsheet_safe)
    return items


def content_problems(sheet, name, original):
    """List the items whose subforum, title or text differs from the original sample.
    Both tables are sorted by item_id. Line ends are compared as '\\n' (a spreadsheet
    program may rewrite them)."""
    if list(sheet["item_id"]) != list(original["item_id"]):
        return []      # reported by label_problems; rows cannot be compared one to one
    problems = []
    for column in ["subforum", "title", "text"]:
        ours = original[column].fillna("").str.replace("\r\n", "\n").str.replace("\r", "\n")
        theirs = sheet[column].str.replace("\r\n", "\n").str.replace("\r", "\n")
        changed = sheet.loc[(ours != theirs).to_numpy(), "item_id"].tolist()
        if changed:
            problems.append(f"{name}: column '{column}' differs from the original sample "
                            f"for {len(changed)} item(s): {changed}")
    return problems


def apply_corrections(sheet, name, corrections):
    """Replace entries that are not a label by the label the annotator gave afterwards
    (config/gold_label_corrections.csv). The annotator's file itself is never changed.

    Only an entry that is NOT one of the four labels can be corrected, so this file can
    never be used to change a valid label after the two annotators were compared.
    """
    sheet = sheet.copy()
    for row in corrections[corrections["annotator"] == name].itertuples():
        is_item = sheet["item_id"] == row.item_id
        entered = sheet.loc[is_item, "label"].item()
        if entered != row.entered_label or entered in THREAD_LABELS or row.corrected_label not in THREAD_LABELS:
            sys.exit(f"Correction for annotator {name}, item {row.item_id} cannot be applied: the file has "
                     f"'{entered[:20]}', the correction is '{row.entered_label}' -> '{row.corrected_label}'. "
                     f"Only an entry that is not a label can be corrected. Check {GOLD_CORRECTIONS_CSV}.")
        sheet.loc[is_item, "label"] = row.corrected_label
    return sheet


def label_problems(sheet, name, expected_ids, column="label"):
    """List what is wrong with the labels in one file (an empty list = nothing)."""
    problems = []
    if sorted(sheet["item_id"]) != sorted(expected_ids):
        problems.append(f"{name}: the item ids are not the {len(expected_ids)} expected ids "
                        f"(rows added, removed or duplicated).")
    empty = sheet.loc[sheet[column] == "", "item_id"].tolist()
    if empty:
        problems.append(f"{name}: {len(empty)} item(s) without a {column}: {empty}")
    wrong = sheet[(sheet[column] != "") & ~sheet[column].isin(THREAD_LABELS)]
    for item_id, value in zip(wrong["item_id"], wrong[column]):
        problems.append(f"{name}: item {item_id} has {column} '{value[:20]}', not one of {THREAD_LABELS}")
    return problems


def load_annotations(round_number):
    """Read, correct and check both annotator files of one round. Stops the script when a
    file is not valid. Returns one row per item with both labels (`label_A`, `label_B`,
    `same`), the thread id and the provisional tier of the item, plus the table of
    corrections of that round."""
    paths = gold_paths(round_number)
    key = pd.read_csv(paths["key"])      # item_id, thread_id, stratum
    sheet_a = read_annotations(paths["A"])
    sheet_b = read_annotations(paths["B"])

    # Documented corrections of entries that are not a label.
    corrections = pd.DataFrame(columns=["round", "annotator", "item_id", "entered_label",
                                        "corrected_label", "date", "reason"])
    if GOLD_CORRECTIONS_CSV.exists():
        corrections = pd.read_csv(GOLD_CORRECTIONS_CSV, dtype={"round": int, "item_id": int})
    corrections = corrections[corrections["round"] == round_number]
    sheet_a = apply_corrections(sheet_a, "A", corrections)
    sheet_b = apply_corrections(sheet_b, "B", corrections)

    # Checks: stop before computing anything on incomplete or changed files.
    expected_ids = key["item_id"].tolist()
    original = original_items(key, GOLD_ROUND_TEXT_VERSION[round_number])
    problems = (label_problems(sheet_a, "Annotator A", expected_ids)
                + label_problems(sheet_b, "Annotator B", expected_ids)
                + content_problems(sheet_a, "Annotator A", original)
                + content_problems(sheet_b, "Annotator B", original))
    if problems:
        sys.exit("The annotator files are not valid, so nothing was computed or written:\n  "
                 + "\n  ".join(problems))
    print(f"Annotator files are valid: {len(sheet_a)} items each, ids, subforums, titles and texts "
          f"equal to the original sample, all labels in {THREAD_LABELS}.")

    # One row per item with both labels. Matched on item_id, not on the order of the rows.
    both = sheet_a.merge(sheet_b[["item_id", "label", "comment"]], on="item_id", suffixes=("_A", "_B"))
    both = both.merge(key, on="item_id")
    assert len(both) == len(key)
    both["same"] = both["label_A"] == both["label_B"]
    return both, corrections
