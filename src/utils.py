"""Small helper functions shared by the pipeline scripts."""

import argparse
import html
import warnings

import duckdb
import numpy as np
from bs4 import BeautifulSoup, MarkupResemblesLocatorWarning

from config import DESIGNS, RUNS, SEED, TIER_SOURCES

# BeautifulSoup warns when a text looks like a URL or file name. Many forum posts are
# just a link, so the warning is expected here and only clutters the output.
warnings.filterwarnings("ignore", category=MarkupResemblesLocatorWarning)


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------
def strip_html(raw):
    """Return the plain text a user wrote, without HTML.

    - Quoted text (<blockquote>) is removed: it was written by somebody else.
    - HTML tags are dropped and entities such as &amp; are decoded.
    - Runs of spaces/newlines are collapsed into one space.
    """
    if raw is None:
        return ""
    # Only parse when there can be HTML in the text; parsing is the slow part.
    if "<" in raw or "&" in raw:
        soup = BeautifulSoup(raw, "html.parser")
        for quote in soup.find_all("blockquote"):
            quote.decompose()   # delete the quote including its content
        raw = soup.get_text(separator=" ")
    return " ".join(raw.split())


def unescape(text):
    """Decode HTML entities in short fields such as titles (&lt;3 -> <3)."""
    if text is None:
        return None
    return html.unescape(text)


def spreadsheet_safe(text):
    """Stop Excel from running a cell as a formula.

    A cell that starts with = + - or @ is treated as a formula by spreadsheet programs.
    Forum text is untrusted, so such cells get a leading apostrophe (shown as text).
    """
    if text and text[0] in "=+-@":
        return "'" + text
    return text


# ---------------------------------------------------------------------------
# Command line and sampling
# ---------------------------------------------------------------------------
def parse_args(description, choose_run=False):
    """Arguments shared by steps 2-6: which tiers to use and an optional test sample.

    choose_run=True adds --run for the steps that work on one run at a time. The
    default is c1; c2 is the test run and is only touched in Phase 5.
    """
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--tiers", choices=TIER_SOURCES, required=True,
                        help="provisional = subforum tiers (pilot), final = thread labels")
    parser.add_argument("--sample", type=float, default=None, metavar="FRAC",
                        help="test run on this fraction of users (e.g. 0.05)")
    if choose_run:
        parser.add_argument("--run", choices=list(RUNS), default="c1",
                            help="c1 = train run (default); c2 = test run, Phase 5 only")
    parser.add_argument("--design", choices=list(DESIGNS), default="supply",
                        help="supply = main design (default); entry = previous design, "
                             "kept for the design comparison in the appendix")
    return parser.parse_args()


def sample_user_ids(all_ids, frac, seed=SEED):
    """Pick a reproducible random fraction of user ids (for --sample FRAC test runs)."""
    ids = np.sort(np.asarray(all_ids))          # sort first so the draw does not depend on input order
    rng = np.random.default_rng(seed)
    n = int(round(frac * len(ids)))
    return np.sort(rng.choice(ids, size=n, replace=False))


# ---------------------------------------------------------------------------
# DuckDB shortcuts
# ---------------------------------------------------------------------------
def connect():
    """In-memory DuckDB connection. All timestamps in this project are UTC."""
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    return con


def table(con, sql):
    """Run a query and return the result as a DataFrame."""
    return con.execute(sql).df()


def number(con, sql):
    """Run a query that returns one number."""
    value = con.execute(sql).fetchone()[0]
    return 0 if value is None else int(value)


def sql_list(values):
    """['a', 'b'] -> 'a', 'b' for use inside SQL IN (...)."""
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


# ---------------------------------------------------------------------------
# Markdown reports
# ---------------------------------------------------------------------------
def _format_cell(value):
    """Format one table cell: thousands separators for numbers, plain text otherwise."""
    if value is None:
        return ""
    if isinstance(value, (bool, np.bool_)):
        return "yes" if value else "no"
    if isinstance(value, (int, np.integer)):
        return f"{value:,}"
    if isinstance(value, (float, np.floating)):
        if np.isnan(value):
            return ""
        return f"{int(value):,}" if float(value).is_integer() else f"{value:,.2f}"
    return str(value).replace("|", "\\|")


def df_to_markdown(df):
    """Turn a small DataFrame into a markdown table."""
    lines = ["| " + " | ".join(str(c) for c in df.columns) + " |",
             "|" + "|".join(" --- " for _ in df.columns) + "|"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(_format_cell(v) for v in row) + " |")
    return "\n".join(lines)


SECTION_START = "<!-- section: "
SECTION_END = " -->"


def update_report(path, header_lines, key, lines):
    """Write one section of a report file and leave the other sections untouched.

    Every step of the pipeline owns one section (key, e.g. "04 labels"). In the file a
    section starts with the line <!-- section: key -->. Sections are sorted by key,
    so the report keeps the order of the pipeline whichever step is rerun.
    """
    sections = {}
    if path.exists():
        current = None
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.startswith(SECTION_START) and line.endswith(SECTION_END):
                current = line[len(SECTION_START):-len(SECTION_END)]
                sections[current] = []
            elif current is not None:
                sections[current].append(line)
    sections[key] = list(lines)

    out = list(header_lines) + [""]
    for name in sorted(sections):
        body = "\n".join(sections[name]).strip("\n")
        out += [SECTION_START + name + SECTION_END, body, ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out), encoding="utf-8")


def report_header(tier_source, sample=None, design="entry"):
    """Title lines of the results report; provisional tiers are always marked preliminary."""
    if tier_source == "provisional":
        lines = ["# Pilot (Phase 2) - PRELIMINARY",
                 "",
                 "**Every number in this file is preliminary.** Threads get their tier from the "
                 "provisional subforum coding (`config/forum_tiers_provisional.csv`), not from "
                 "thread labels. Nothing here may be reported as a final result."]
    else:
        lines = ["# Results with thread-level labels"]
    if design == "supply":
        lines += ["", "**Design 'supply escalation' (decided 17 Nov 2026).** Cohort: users "
                  "who never started a crime thread before the cut-off; target: starts a crime thread in the "
                  "label window. See src/04c_supply_labels.py."]
    elif design == "entry" and tier_source != "provisional":
        lines += ["", "**Previous design 'entry'** (kept for the design comparison in the appendix only)."]
    if sample is not None:
        lines += ["", f"**SAMPLE RUN on {sample:.0%} of users (seed {SEED}): test of the code only.**"]
    return lines
