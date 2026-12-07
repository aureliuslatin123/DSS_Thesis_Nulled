"""Central configuration: every path, date, seed and threshold lives here.

No other script should hard-code these values; import them instead:
    from src.config import RUNS, M_ENTRY, SEED

All date windows are HALF-OPEN: [start, end), i.e. start <= timestamp < end.
The end date itself is never part of a window. All timestamps are UTC.
"""

import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]   # project folder (one level above src/)
SRC_DIR = ROOT / "src"
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
RESULTS_DIR = ROOT / "results"
CONFIG_DIR = ROOT / "config"

USERS_CSV = RAW_DIR / "all_users_limited_meta.csv"
POSTS_CSV = RAW_DIR / "all_public_posts_limited_meta.csv"
PMS_CSV = RAW_DIR / "all_private_messages_limited_meta.csv"

# Provisional subforum tiers for the Phase 2 pilot (hand-coded by the student)
FORUM_TIERS_PROVISIONAL_CSV = CONFIG_DIR / "forum_tiers_provisional.csv"

# Cleaned outputs of Step 1 (01_audit.py)
USERS_PARQUET = INTERIM_DIR / "users.parquet"
POSTS_PARQUET = INTERIM_DIR / "posts.parquet"
PMS_PARQUET = INTERIM_DIR / "pms.parquet"
AUDIT_MD = RESULTS_DIR / "audit.md"

# Steps 2-6 exist in two versions, chosen with --tiers on the command line:
#   provisional = subforum-level tiers hand-coded by the student (Phase 2 pilot)
#   final       = thread-level labels (Phase 3)
# Each version writes to its own folder and report, so they can never be mixed up.
# provisional          = subforum tiers (pilot)
# final                = LLM thread labels (Step 2), fallback to the provisional tier
# final_requests_grey  = final, but LLM "crime" in request subforums recoded as grey
#                        (pre-declared sensitivity analysis (b))
TIER_SOURCES = ["provisional", "final", "final_requests_grey"]
REQUEST_SUBFORUMS = ["Requests", "Graphic Requests"]
SENSITIVITY_M = 5          # pre-declared sensitivity analysis (a): entry with m = 5
TIERS = ["benign", "grey", "crime", "unknown"]


def interim_dir(tier_source, sample=None):
    """Folder for the intermediate files of one tier source (sample runs get a subfolder)."""
    folder = INTERIM_DIR / tier_source
    return folder / "sample" if sample else folder


# The two study designs. "supply" is the main design (17 Nov 2026);
# "entry" is the previous design, kept for the design comparison in the appendix.
# Per design: the cohort/label file, the modelled target, the secondary outcome that is
# scored with the target's ranking, their names in reports, and the file name prefix.
DESIGNS = {
    "entry": {"labels": "labels", "prefix": "", "target": "y_entry", "secondary": "y_provider",
              "target_name": "entry", "secondary_name": "provider", "report_suffix": ""},
    "supply": {"labels": "supply_labels", "prefix": "supply_", "target": "y_supply", "secondary": "y_supply_r3",
               "target_name": "supply (starts a crime thread)", "secondary_name": "supply with >= 3 repliers",
               "report_suffix": "_supply"},
}


def report_path(tier_source, sample=None, design="entry"):
    """Report file of one tier source and design. Provisional tiers -> pilot.md (preliminary)."""
    name = {"provisional": "pilot", "final": "main", "final_requests_grey": "sensitivity_requests_grey"}[tier_source]
    name += DESIGNS[design]["report_suffix"]
    return RESULTS_DIR / (f"{name}_sample.md" if sample else f"{name}.md")


# ---------------------------------------------------------------------------
# Step 1 cleaning rules
# ---------------------------------------------------------------------------
# Member groups (g_title) that count as forum staff. PM conversations started by
# staff are removed (welcome/warning notices, Sun et al. 2019).
STAFF_GROUP_TITLES = ["Administrators", "Moderators", "Senior Moderator"]

# PM conversation titles of automatic system notices (SQL ILIKE patterns, % = anything).
SYSTEM_PM_TITLE_PATTERNS = ["Welcome to Nulled%", "Duplicate accounts detected"]

# A post is a duplicate if the same author repeats exactly the same text in the same
# thread within this many seconds (double submission). Later repeats are kept: they
# are real behaviour (e.g. "bump" posts).
DUPLICATE_WINDOW_SECONDS = 60

# Subforums that only hold moved threads; the original subforum is not in the data.
# In the pilot these posts count for volume but get tier "unknown".
ARCHIVE_SUBFORUMS = ["Archive", "Archived"]

# ---------------------------------------------------------------------------
# Data coverage (verified in Phase 1; 01_audit.py stops if the data disagrees)
# ---------------------------------------------------------------------------
FORUM_START = date(2015, 1, 12)         # first account created; posts dated earlier are ignored
DATA_START = date(2015, 1, 14)          # regular posting starts
LAST_COMPLETE_DAY = date(2016, 5, 5)    # 6 May 2016 has only 13 minutes of data and is dropped
DATA_END = LAST_COMPLETE_DAY + timedelta(days=1)   # exclusive end of the usable data (2016-05-06)

# ---------------------------------------------------------------------------
# Runs: one cut-off per run. c1 = train/validation, c2 = final test (Phase 5 only)
# ---------------------------------------------------------------------------
FEATURE_MONTHS = 5   # full calendar months before the cut-off (January 2015 is partial)

C1_CUTOFF = date(2015, 7, 1)
C2_CUTOFF = date(2016, 1, 1)

# The test label window runs from the cut-off to the end of the usable data.
# Its length follows from the last complete day: 2016-01-01 .. 2016-05-05 = 126 days.
LABEL_WINDOW_DAYS = (DATA_END - C2_CUTOFF).days

# Both runs get a label window of the same length, so users have the same amount of
# time to escalate. c1: 2015-07-01 + 126 days = 2015-11-04 (exclusive).
RUNS = {
    "c1": {
        "feature_start": date(2015, 2, 1),
        "feature_end": C1_CUTOFF,                                    # exclusive
        "cutoff": C1_CUTOFF,
        "label_start": C1_CUTOFF,
        "label_end": C1_CUTOFF + timedelta(days=LABEL_WINDOW_DAYS),  # exclusive
    },
    "c2": {
        "feature_start": date(2015, 8, 1),
        "feature_end": C2_CUTOFF,                                    # exclusive
        "cutoff": C2_CUTOFF,
        "label_start": C2_CUTOFF,
        "label_end": C2_CUTOFF + timedelta(days=LABEL_WINDOW_DAYS),  # exclusive
    },
}

# ---------------------------------------------------------------------------
# Labels (Step 4)
# ---------------------------------------------------------------------------
M_ENTRY = 3              # entry: >= m posts in crime threads in the label window
MIN_POSITIVES = 100      # fewer positives than this in a run: report to the student first

# Targets (decision of 2026-11-14, rechecked after the Phase 3 thread labels).
# The names are columns of labels_<run>.parquet written by 04_labels.py.
PRIMARY_TARGET = "y_entry"         # ENTRY DESIGN (appendix only): at least M_ENTRY posts in crime threads; the only target a model is trained on
SECONDARY_TARGET = "y_provider"    # ENTRY DESIGN (appendix only): entry AND at least 1 crime thread started; scored with the entry model
ROBUSTNESS_TARGETS = ["y_provider_r3", "y_provider_r5", "y_provider_or_pm_hub"]   # Step 9 only

# Label variants reported next to each other in the pilot (the student picks one):
KEY_PERCENTILES_NONZERO = [90, 75]   # percentiles computed among users with a value above 0
PROVIDER_MIN_REPLIERS = [3, 5]       # provider variants: at least r distinct repliers

# Sensitivity analyses (Step 9)
SENS_M = [1, 5]

# ---------------------------------------------------------------------------
# Features (Steps 3 and 5)
# ---------------------------------------------------------------------------
# Smoothed grey share g = (n_grey + GREY_PRIOR_NUM) / (n + GREY_PRIOR_DEN)
GREY_PRIOR_NUM = 1
GREY_PRIOR_DEN = 2

# A reply of at most this many characters counts as "very short" ("thanks"-type reply).
SHORT_REPLY_MAX_CHARS = 10

# Thread labelling (Step 2). The same text preparation is used for the human
# annotators and for the LLM, so both judge exactly the same input.
GOLD_SAMPLE_SIZE = 100          # initial posts labelled by two human annotators
LABEL_TEXT_MAX_CHARS = 2000     # longer initial posts are cut here (about 90% fit completely)
THREAD_LABELS = ["benign", "grey", "crime", "unclear"]

# Private details in the label text (src/label_text.py). Logins become _CREDENTIAL_ and
# the contact after one of these chat services becomes _HANDLE_.
CHAT_SERVICES = ["skype", "discord", "icq", "telegram", "kik", "jabber", "xmpp", "msn",
                 "whatsapp", "wickr", "snapchat", "viber"]
# "word:value" pairs that start with one of these words are not logins. Hand-picked from
# the words that stand most often in front of a colon in the initial posts and clearly
# do not describe an account: prices and versions, file and network settings, search
# operators (intext:, inurl:), memory offsets of game cheats.
CREDENTIAL_LABEL_WORDS = {
    "price", "prices", "cost", "version", "edition", "update", "updated", "changelog", "date", "time",
    "year", "month", "hour", "level", "rank", "server", "game", "games", "play", "skins", "bots",
    "format", "size", "filesize", "capacity", "height", "margin", "color", "resolution", "class",
    "features", "example", "result", "available", "online", "download", "link", "http", "https",
    "host", "port", "range", "charset", "user-agent", "keep-alive", "socks4", "socks5",
    "intext", "inurl", "intitle", "offset", "base", "rva", "md5", "value", "rating", "checked",
    "scammed", "this", "default",
}
# Version of the masking in src/label_text.py. Text for an API always uses the latest.
LABEL_TEXT_VERSION = 3
# The version each annotation round was drawn with. The annotator files of a round are
# rebuilt and checked with that version (round 1: URLs and e-mail addresses only).
GOLD_ROUND_TEXT_VERSION = {1: 1, 2: 2}
GOLD_DIR = INTERIM_DIR / "gold"   # contains post text: inside data/, never committed
GOLD_CORRECTIONS_CSV = CONFIG_DIR / "gold_label_corrections.csv"   # entries that were not a label
GOLD_RELABELS_CSV = CONFIG_DIR / "gold_relabels.csv"   # gold labels revised after a change of the guide
# Two annotation rounds. Round 1 is used to improve the annotation guide and the prompt;
# the reported kappa and LLM accuracy come from round 2, which is not used for that.
GOLD_ROUNDS = {1: "development set", 2: "test set"}
SLIDES_DIR = RESULTS_DIR / "slides"


def gold_paths(round_number):
    """The files of one annotation round. Round 1 keeps the file names it was created with."""
    assert round_number in GOLD_ROUNDS, f"round must be one of {list(GOLD_ROUNDS)}"
    tag = "" if round_number == 1 else f"_round{round_number}"
    return {
        # In data/interim/gold (contain post text, never committed):
        "A": GOLD_DIR / f"gold_sample{tag}_annotator_A.csv",
        "B": GOLD_DIR / f"gold_sample{tag}_annotator_B.csv",
        "key": GOLD_DIR / f"gold_sample{tag}_key.csv",               # item_id, thread_id, stratum
        "disagreements": GOLD_DIR / f"gold_disagreements{tag}.csv",
        "gold_set": GOLD_DIR / f"gold_set_round{round_number}.csv",
        # In results (counts only):
        "sample_report": RESULTS_DIR / f"gold_sample_round{round_number}.md",
        "agreement_report": RESULTS_DIR / f"gold_agreement_round{round_number}.md",
        "gold_set_report": RESULTS_DIR / f"gold_set_round{round_number}.md",
    }


PROMPT_DIR = CONFIG_DIR / "prompts"

# LLM labelling (02b_llm_label.py). Nothing is sent without --submit --confirm.
LLM_MODELS_CSV = CONFIG_DIR / "llm_models.csv"     # candidate models with prices (checked by hand)
LLM_PROMPT_VERSION = "v2"                          # FROZEN 2026-11-17; config/prompts/thread_label_<version>_*.txt
# The fixed system text is stored in the provider's prompt cache for 5 minutes, so later
# requests in the same batch can read it at a tenth of the input price. Writing it once
# costs 1.25 times the input price. Hits inside a batch are not guaranteed.
LLM_CACHE_SYSTEM_PROMPT = True
LLM_DIR = INTERIM_DIR / "llm_labels"               # cache of answers: contains post text, inside data/
LLM_BATCH_SIZE = 10_000                            # threads per batch (provider limit: 100,000)
LLM_EFFORT = "low"                                 # a one-word answer needs little reasoning
# No tokenizer runs on this machine, so tokens are estimated from the number of characters.
# Measured on the round-1 and round-2 runs (claude-haiku-5-5): about 1.8 characters per
# token for forum text with the prompt; 1.5 gives a cautious upper estimate.
LLM_CHARS_PER_TOKEN = 1.8
LLM_CHARS_PER_TOKEN_CAUTIOUS = 1.5
# The English system prompt packs more characters into a token: v2 has 3,659 characters and
# 1,216 tokens (token-counting endpoint), about 3.0 characters per token.
LLM_SYSTEM_CHARS_PER_TOKEN = 3.0

# Weekly features on the user's own clock (weeks counted from the tenure start).
WEEKLY_MIN_WEEKS_FOR_SLOPE = 3   # fewer complete weeks before the cut-off: slope is missing
FIRST_DAYS = 14                  # "posts in the first 14 days" after the tenure start

# Light NLP features: TF-IDF fitted on the text of the c1 feature window only, then frozen.
TFIDF_MIN_DF = 5
SNA_BETWEENNESS_SAMPLES = 300     # sources for the approximated betweenness centrality (Step 5c)              # a word must occur in at least this many documents
TFIDF_MAX_FEATURES = 50_000   # keep the most frequent words only

# ---------------------------------------------------------------------------
# Modelling and evaluation (Steps 6-8)
# ---------------------------------------------------------------------------
SEED = 42
N_FOLDS = 5           # StratifiedGroupKFold by user_id, inside the c1 run only
TOP_K = [50, 100, 200]   # precision and recall among the k highest-scored users
BOOTSTRAP_B = 1000    # bootstrap resamples of test users for 95% CIs
CI_LEVEL = 0.95


def set_seeds(seed: int = SEED) -> None:
    """Fix all random number generators so results are reproducible."""
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
        torch.manual_seed(seed)
    except ImportError:   # torch is only needed for the MLP step
        pass


def check_config() -> None:
    """Basic consistency checks on the dates above. Raises if something is off."""
    for name, r in RUNS.items():
        # Features end exactly where labels start: at the cut-off (windows are half-open).
        assert r["feature_end"] == r["cutoff"] == r["label_start"], name
        # The feature window is FEATURE_MONTHS full calendar months, inside the data.
        start = r["feature_start"]
        months = (r["cutoff"].year - start.year) * 12 + (r["cutoff"].month - start.month)
        assert months == FEATURE_MONTHS and start.day == 1 and r["cutoff"].day == 1, name
        assert start >= DATA_START, name
        # Every label window has the same length and stays inside the usable data.
        assert (r["label_end"] - r["label_start"]).days == LABEL_WINDOW_DAYS, name
        assert r["label_end"] <= DATA_END, name
    # Train labels must be complete before the test cut-off.
    assert RUNS["c1"]["label_end"] <= RUNS["c2"]["cutoff"]


check_config()
