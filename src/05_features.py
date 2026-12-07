"""Step 5 - Behavioural features (prefix beh_).

For every cohort user of one run this script builds four kinds of features:

  beh_mo_*  MONTHLY, calendar clock: mean, change and slope of each metric over the 5
            calendar months of the feature window. Months before the user's tenure
            start are missing, not zero.
  beh_wk_*  WEEKLY, the user's own clock: mean and slope of each metric over the
            complete weeks between the user's tenure start and the cut-off.
  beh_tt_*  TIME-TO: days from the tenure start to the first grey-tier post and to the
            first thread started, and the number of posts in the first 14 days.
  beh_tenure_days, beh_recency_months: used next to both clocks.

With --design supply (proposed alternative design, 04c_supply_labels.py) the cohort
may have replied in crime threads, so two crime-CONSUMPTION metrics are added to the
monthly clock: beh_mo_crime_replies (log 1 + posts in crime threads) and
beh_mo_crime_share (smoothed share of the month's posts that are in crime threads).
The cohort started no crime thread before the cut-off, so these posts are all replies.

It writes data/interim/<tiers>/features_<run>.parquet and, for c1, a figure with the
mean monthly trajectories per later outcome.

Usage (from the project folder):
    python src/05_features.py --tiers provisional              # run c1
    python src/05_features.py --tiers provisional --sample 0.1 # quick test
    (--run c2 exists for Phase 5; the test run is not touched before that)

Leakage: every feature uses only activity before the cut-off. Calendar months end at
the cut-off; weeks count only when they are complete before the cut-off; first events
count only when they happened before the cut-off. Labels are read only to draw the
figure; they never enter a feature.
"""

import matplotlib
matplotlib.use("Agg")   # draw to a file, no window needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import (DESIGNS, FEATURE_MONTHS, FIRST_DAYS, GREY_PRIOR_DEN, GREY_PRIOR_NUM,
                    RESULTS_DIR, RUNS, SHORT_REPLY_MAX_CHARS,
                    WEEKLY_MIN_WEEKS_FOR_SLOPE, interim_dir, report_path)
from trajectories import trajectory
from utils import df_to_markdown, parse_args, report_header, update_report

FIGURE_DIR = RESULTS_DIR / "figures"
FIGURE_WEEKS = 20     # weeks since the tenure start shown in the weekly figure (c1: at most 24)

# Count columns of the timelines that the behavioural metrics are made from.
COUNT_COLUMNS = ["n_posts", "n_posts_benign", "n_posts_grey", "n_posts_unknown", "n_threads",
                 "n_replies_received", "n_subforums", "n_short_replies", "n_replies_written"]


# ---------------------------------------------------------------------------
# Shared building blocks
# ---------------------------------------------------------------------------
def activity_metrics(counts, crime_consumption=False):
    """The metrics whose course over time becomes features.

    `counts` maps a count column to a table with one row per user and one column per
    period (month or week); a period the user could not be active in is NaN. All
    metrics are scale-free: log(1 + count) for volumes and smoothed shares, so runs of
    different size can be compared. NaN stays NaN.
    With crime_consumption (supply design) two metrics on posts in crime threads are added.
    """
    metrics = {
        "posts": np.log1p(counts["n_posts"]),
        "posts_benign": np.log1p(counts["n_posts_benign"]),
        "posts_grey": np.log1p(counts["n_posts_grey"]),
        "posts_unknown": np.log1p(counts["n_posts_unknown"]),
        # g = (n_grey + 1) / (n + 2): equals 0.5 in a period without posts
        "grey_share": (counts["n_posts_grey"] + GREY_PRIOR_NUM) / (counts["n_posts"] + GREY_PRIOR_DEN),
        "threads": np.log1p(counts["n_threads"]),
        "replies_received": np.log1p(counts["n_replies_received"]),
        "subforums": np.log1p(counts["n_subforums"]),
        # same smoothing as the grey share: short replies / replies written
        "short_reply_share": (counts["n_short_replies"] + GREY_PRIOR_NUM)
                             / (counts["n_replies_written"] + GREY_PRIOR_DEN),
    }
    if crime_consumption:
        metrics["crime_replies"] = np.log1p(counts["n_posts_crime"])
        # same smoothing as the grey share: (n_crime + 1) / (n + 2)
        metrics["crime_share"] = (counts["n_posts_crime"] + GREY_PRIOR_NUM) / (counts["n_posts"] + GREY_PRIOR_DEN)
    return metrics


# ---------------------------------------------------------------------------
# Monthly features (calendar clock)
# ---------------------------------------------------------------------------
def monthly_grid(user_ids, panel, tenure_start, run):
    """One row per cohort user and feature month, also for months without activity.

    The timeline file only has rows for active months. Here the missing rows are added
    with zeros, and the column `observed` says whether the month counts for this user:
    a month that ended before the user's tenure start is not observed.
    """
    months = pd.date_range(run["feature_start"], periods=FEATURE_MONTHS, freq="MS")
    # The last feature month must end exactly at the cut-off (leakage rule).
    assert months[-1] + pd.offsets.MonthBegin(1) == pd.Timestamp(run["cutoff"])

    grid = pd.MultiIndex.from_product([user_ids, months], names=["user_id", "month"]).to_frame(index=False)
    grid = grid.merge(panel, on=["user_id", "month"], how="left")
    count_columns = [c for c in panel.columns if c not in ("user_id", "month")]
    grid[count_columns] = grid[count_columns].fillna(0)

    grid["tenure_start"] = grid["user_id"].map(tenure_start)
    month_end = grid["month"] + pd.offsets.MonthBegin(1)
    grid["observed"] = month_end > grid["tenure_start"]
    grid["month_number"] = grid.groupby("user_id").cumcount() + 1   # 1 .. 5
    return grid.sort_values(["user_id", "month"]).reset_index(drop=True), months


def monthly_features(grid, n_users, crime_consumption=False):
    """beh_mo_*: mean, change and slope per metric over the calendar months."""
    observed = grid["observed"].to_numpy().reshape(n_users, FEATURE_MONTHS)
    counts = {}
    columns = COUNT_COLUMNS + (["n_posts_crime"] if crime_consumption else [])
    for column in columns:          # rows: users, columns: months; masked months become NaN
        matrix = grid[column].to_numpy(dtype=float).reshape(n_users, FEATURE_MONTHS)
        counts[column] = np.where(observed, matrix, np.nan)
    features = {}
    for name, values in activity_metrics(counts, crime_consumption).items():
        mean, change, slope = trajectory(values)
        features[f"beh_mo_{name}_mean"] = mean
        features[f"beh_mo_{name}_change"] = change
        features[f"beh_mo_{name}_slope"] = slope
        if name == "posts":   # recent volume: last two months (used by the heuristic baseline)
            features["beh_mo_posts_recent"] = np.nanmean(values[:, -2:], axis=1)
    return pd.DataFrame(features)


# ---------------------------------------------------------------------------
# Weekly features (the user's own clock) and time-to features
# ---------------------------------------------------------------------------
def weekly_features(user_ids, weekly_panel, tenure_start, cutoff):
    """beh_wk_*: mean and slope per metric over the user's complete weeks before the cut-off.

    Week w of a user covers days 7(w-1) .. 7w after the tenure start. It counts only
    when it ended at or before the cut-off, so the number of observed weeks is
    floor(days between tenure start and cut-off / 7). Returns the features and that number.
    """
    n_users = len(user_ids)
    n_weeks = ((cutoff - tenure_start.loc[user_ids]) // pd.Timedelta(days=7)).to_numpy()
    max_weeks = max(int(n_weeks.max()), 1)
    # Leakage rule: the last week used ends at or before the cut-off, for every user.
    last_week_end = tenure_start.loc[user_ids].to_numpy() + n_weeks * np.timedelta64(7, "D")
    assert (last_week_end <= np.datetime64(cutoff)).all()

    # Table with one row per user and one column per week: zero in an observed week
    # without activity, NaN in weeks that were not complete before the cut-off.
    row_of_user = pd.Series(np.arange(n_users), index=user_ids)
    panel = weekly_panel[weekly_panel["user_id"].isin(row_of_user.index)]
    rows = row_of_user.loc[panel["user_id"]].to_numpy()
    columns = panel["week"].to_numpy() - 1
    complete = columns < n_weeks[rows]
    not_observed = np.arange(max_weeks)[None, :] >= n_weeks[:, None]
    counts = {}
    for column in COUNT_COLUMNS:
        matrix = np.zeros((n_users, max_weeks))
        matrix[rows[complete], columns[complete]] = panel[column].to_numpy()[complete]
        matrix[not_observed] = np.nan
        counts[column] = matrix

    features = {}
    for name, values in activity_metrics(counts).items():
        mean, _, slope = trajectory(values, min_points_for_slope=WEEKLY_MIN_WEEKS_FOR_SLOPE)
        features[f"beh_wk_{name}_mean"] = mean
        features[f"beh_wk_{name}_slope"] = slope
    return pd.DataFrame(features), n_weeks


def time_to_features(user_ids, firsts, cutoff):
    """beh_tt_*: how fast the user got going, measured from the tenure start.

    An event after the cut-off is treated as "not happened yet" (missing). The count of
    posts in the first FIRST_DAYS days is only used when those days lie fully before
    the cut-off; otherwise it would be a count over fewer days.
    """
    first = firsts.set_index("user_id").loc[user_ids]
    one_day = pd.Timedelta(days=1)

    def days_until(event_date):
        happened = event_date < cutoff                       # NaT (never) compares as False
        return ((event_date - first["tenure_start"]) / one_day).where(happened)

    fully_seen = first["tenure_start"] + pd.Timedelta(days=FIRST_DAYS) <= cutoff
    return pd.DataFrame({
        "beh_tt_days_to_first_grey": days_until(first["first_grey_post_date"]).to_numpy(),
        "beh_tt_days_to_first_thread": days_until(first["first_thread_date"]).to_numpy(),
        f"beh_tt_posts_first_{FIRST_DAYS}d": np.log1p(first["posts_first_days"]).where(fully_seen).to_numpy(),
    })


# ---------------------------------------------------------------------------
# Figure
# ---------------------------------------------------------------------------
def outcome_groups(labels, design):
    """Three groups that do not overlap, by what the user does AFTER the cut-off."""
    setting = DESIGNS[design]
    # The same three names in every figure of the thesis.
    if design == "supply":
        groups = ["non-starters", "starters (< 3 repliers)", "starters (≥ 3 repliers)"]
    else:
        groups = ["non-entrants", "entrants (no crime thread started)", "providers"]
    outcome = pd.Series(groups[0], index=labels["user_id"])
    outcome[labels[setting["target"]].to_numpy()] = groups[1]
    outcome[labels[setting["secondary"]].to_numpy()] = groups[2]
    return outcome, groups


DESIGN_TITLES = {
    "supply": "Supply design: cohort = never started a crime thread before the cut-off; "
              "groups = crime threads started after it",
    "entry": "Entry design: cohort = no crime-thread post before the cut-off; groups = crime posts after it"}


def weekly_grid(user_ids, weekly_panel, tenure_start, cutoff, max_weeks):
    """Long table like the monthly grid, on the user's own clock: one row per user and
    week since the tenure start (week 1 = days 1-7), for weeks 1..max_weeks. A week is
    observed only when it was complete before the cut-off; observed weeks without
    activity get zeros."""
    n_weeks = ((cutoff - tenure_start.loc[user_ids]) // pd.Timedelta(days=7)).to_numpy()
    grid = pd.DataFrame({"user_id": np.repeat(user_ids, max_weeks),
                         "week": np.tile(np.arange(1, max_weeks + 1), len(user_ids))})
    grid["observed"] = grid["week"].to_numpy() <= np.repeat(n_weeks, max_weeks)
    grid = grid.merge(weekly_panel, on=["user_id", "week"], how="left")
    count_columns = [c for c in weekly_panel.columns if c.startswith("n_")]
    grid[count_columns] = grid[count_columns].fillna(0)
    # Leakage rule: an observed week ends at or before the cut-off.
    week_end = grid["user_id"].map(tenure_start) + pd.to_timedelta(grid["week"] * 7, unit="D")
    assert (week_end[grid["observed"]] <= cutoff).all()
    return grid


def draw_trajectories(grid, period_column, periods, period_labels, labels, run_name, out_path,
                      design="supply", clock="calendar months", thesis_layout=False):
    """Figure: mean activity per period before the cut-off, per LATER outcome.

    `grid` has one row per user and period (calendar month, or week since the tenure
    start), the count columns of the timelines and `observed` (False = the user could
    not be active then; such rows are left out of the means). Three groups that do not
    overlap (see outcome_groups). Shaded band = mean +/- 1.96 standard errors.
    The share of replies in crime threads is averaged over the users who wrote at least
    one reply in that period (it is undefined otherwise).
    thesis_layout=True draws the figure for a thesis page: 2 columns (3 rows for six
    panels), 7 x 8 inches, 300 dpi, no figure title (the thesis caption carries it) and
    the legend above the panels in two rows. Otherwise: 2 rows, wide, with a title.
    Returns the plotted numbers as a table, so the figure can also be read as text.
    """
    outcome, groups = outcome_groups(labels, design)
    # Fixed colour and marker per group; the marker keeps groups apart in a grey print.
    style = dict(zip(groups, [("#2a78d6", "o"), ("#eb6834", "s"), ("#1baf7a", "^")]))
    replies = grid["n_replies_written"]
    plot_data = pd.DataFrame({
        "group": grid["user_id"].map(outcome),
        "period": grid[period_column],
        "Posts": grid["n_posts"],
        "Posts in crime threads": grid["n_posts_crime"],
        "Share of replies in crime threads": np.where(replies > 0, grid["n_posts_crime"] / replies.where(replies > 0), np.nan),
        "Threads started": grid["n_threads"],
        "Replies received": grid["n_replies_received"],
        "Grey share (smoothed)": (grid["n_posts_grey"] + GREY_PRIOR_NUM) / (grid["n_posts"] + GREY_PRIOR_DEN),
    })[grid["observed"].to_numpy()]     # periods the user could not be active in are left out
    panels = ["Posts", "Posts in crime threads", "Share of replies in crime threads",
              "Threads started", "Replies received", "Grey share (smoothed)"]
    shares = ["Share of replies in crime threads", "Grey share (smoothed)"]
    footnote = None
    if design == "entry":
        # The entry cohort has no post in a crime thread before the cut-off (the cohort rule),
        # so these two panels would be 0 for every user and every period.
        panels = [p for p in panels if p not in ("Posts in crime threads", "Share of replies in crime threads")]
        footnote = ("Not shown: posts in crime threads and the share of replies in crime threads. Both are 0 "
                    "by definition, because the entry cohort has no crime-thread post before the cut-off.")
    sizes = outcome.value_counts()

    ink, secondary, grid_colour, axis_colour = "#0b0b0b", "#52514e", "#e1e0d9", "#c3c2b7"
    if thesis_layout:
        n_rows, n_columns, figsize = (len(panels) + 1) // 2, 2, (7, 8)
        title_size, label_size, tick_size, legend_size = 10, 10, 9, 9
        marker_size, line_width, dpi = 3.5, 1.5, 300        # smaller marks for the smaller panels
    else:
        n_rows, n_columns = 2, len(panels) // 2
        figsize = (4.4 * n_columns, 7.2)
        title_size, label_size, tick_size, legend_size = 11, 9, 9, 10
        marker_size, line_width, dpi = 5, 2, 200
    fig, axes = plt.subplots(n_rows, n_columns, figsize=figsize, sharex=True)
    # First the number of users behind each point: early months (or late weeks) have
    # fewer users, because many joined late.
    table_rows = []
    for group in groups:
        observed_users = plot_data[plot_data["group"] == group].groupby("period").size().reindex(periods)
        table_rows.append({"metric": "Users observed", "group": group,
                           **{label: f"{int(n):,}" for label, n in zip(period_labels, observed_users.fillna(0))}})
    x = np.arange(len(periods))
    for ax, panel in zip(axes.flat, panels):
        for group in groups:
            stats = (plot_data[plot_data["group"] == group].groupby("period")[panel]
                     .agg(["mean", "sem"]).reindex(periods))
            colour, marker = style[group]
            ax.fill_between(x, stats["mean"] - 1.96 * stats["sem"], stats["mean"] + 1.96 * stats["sem"],
                            color=colour, alpha=0.15, linewidth=0)
            ax.plot(x, stats["mean"], color=colour, marker=marker, markersize=marker_size, linewidth=line_width,
                    label=f"{group} (n = {sizes.get(group, 0):,})")
            table_rows.append({"metric": panel, "group": group,
                               **{label: f"{value:.2f}" for label, value in zip(period_labels, stats["mean"])}})
        ax.set_title(panel + (" per user" if panel not in shares else ""), loc="left", fontsize=title_size, color=ink)
        ticks = x if len(x) <= 8 else x[::4]
        ax.set_xticks(ticks)
        ax.set_xticklabels([period_labels[i] for i in ticks])
        ax.grid(axis="y", color=grid_colour, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
        for side in ["left", "bottom"]:
            ax.spines[side].set_color(axis_colour)
        ax.tick_params(colors=secondary, labelsize=tick_size)
        if panel != "Grey share (smoothed)":
            ax.set_ylim(bottom=0)       # counts and the crime share start at zero
    for ax in axes[-1]:
        ax.set_xlabel("calendar month" if clock == "calendar months" else "week since joining",
                      color=secondary, fontsize=label_size)
    handles, legend_labels = axes.flat[0].get_legend_handles_labels()
    if thesis_layout:
        # No title; legend at the very top in two rows (three entries do not fit in 7 inches).
        legend_y, legend_columns, top = 0.995, 2, 0.91
    else:
        period_name = "calendar month" if clock == "calendar months" else "week since joining"
        title = DESIGN_TITLES[design] if n_columns == 3 else DESIGN_TITLES[design].replace("; ", ";\n")
        fig.suptitle(f"{title}\nMean activity per {period_name} before the cut-off, by later outcome "
                     f"(run {run_name}, cut-off {RUNS[run_name]['cutoff']})",
                     fontsize=11.5, color=ink, x=0.5, y=0.995)
        legend_y, legend_columns = 0.925, (3 if n_columns == 3 else 1)
        top = 0.84 if n_columns == 3 else 0.77          # the narrower figure needs more room
    fig.legend(handles, legend_labels, loc="upper center", ncol=legend_columns, frameon=False,
               fontsize=legend_size, bbox_to_anchor=(0.5, legend_y))
    bottom = 0.0
    if footnote:
        fig.text(0.01, 0.01, footnote, fontsize=9, color=secondary, wrap=True)
        bottom = 0.06
    fig.tight_layout(rect=(0, bottom, 1, top + 0.045), h_pad=1.5)
    fig.subplots_adjust(top=top)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor="white")
    plt.close(fig)
    return pd.DataFrame(table_rows)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    args = parse_args("Step 5: behavioural features", choose_run=True)
    run = RUNS[args.run]
    cutoff = pd.Timestamp(run["cutoff"])
    data_dir = interim_dir(args.tiers, args.sample)

    setting = DESIGNS[args.design]
    supply = args.design == "supply"
    labels = pd.read_parquet(data_dir / f"{setting['labels']}_{args.run}.parquet")     # the cohort of this run
    panel = pd.read_parquet(data_dir / "timelines.parquet")
    panel["month"] = pd.to_datetime(panel["month"])
    weekly_panel = pd.read_parquet(data_dir / "timelines_weekly.parquet")
    firsts = pd.read_parquet(data_dir / "user_firsts.parquet")

    user_ids = np.sort(labels["user_id"].to_numpy())
    n_users = len(user_ids)
    tenure_start = firsts.set_index("user_id")["tenure_start"]
    # Every cohort user has posts, so a tenure start, and joined before the cut-off.
    assert tenure_start.loc[user_ids].notna().all() and (tenure_start.loc[user_ids] < cutoff).all()

    # ---- Monthly grid and checks -------------------------------------------------
    grid, months = monthly_grid(user_ids, panel, tenure_start, run)
    assert len(grid) == n_users * FEATURE_MONTHS and (grid["user_id"].to_numpy()[::FEATURE_MONTHS] == user_ids).all()
    # Entry design: the cohort has no post in a crime thread before the cut-off.
    # Supply design: the cohort started no crime thread before the cut-off (replies allowed).
    assert grid["n_threads_crime"].sum() == 0
    if not supply:
        assert grid["n_posts_crime"].sum() == 0
    # Every cohort user has at least one post in the feature window.
    assert (grid.groupby("user_id")["n_posts"].sum() > 0).all()
    # A user cannot be active in a month that is masked as "before tenure start".
    assert grid.loc[~grid["observed"], "n_posts"].sum() == 0

    # ---- Features -------------------------------------------------------------------
    weekly, n_weeks = weekly_features(user_ids, weekly_panel, tenure_start, cutoff)
    features = pd.concat([pd.DataFrame({"user_id": user_ids, "run": args.run}),
                          monthly_features(grid, n_users, crime_consumption=supply),
                          weekly,
                          time_to_features(user_ids, firsts, cutoff)], axis=1)
    # Tenure: days between tenure start and the cut-off.
    features["beh_tenure_days"] = (cutoff - tenure_start.loc[user_ids]).dt.days.to_numpy()
    # Recency: number of feature months after the user's last post (0 = posted in the last month).
    last_post_month = grid[grid["n_posts"] > 0].groupby("user_id")["month_number"].max()
    features["beh_recency_months"] = FEATURE_MONTHS - features["user_id"].map(last_post_month)
    # Not a feature: the last month from which any information was taken (for the leakage check).
    features["meta_last_feature_month"] = months[-1]

    # ---- Checks on the features -------------------------------------------------------
    feature_columns = [c for c in features.columns if c.startswith("beh_")]
    assert features["meta_last_feature_month"].max() < cutoff                       # leakage rule
    assert (features["beh_tenure_days"] >= 0).all()
    assert features[[c for c in feature_columns if c.startswith("beh_mo_") and c.endswith("_mean")]].notna().all().all()
    # A first event counted as a feature happened before the cut-off (days <= tenure).
    for column in ["beh_tt_days_to_first_grey", "beh_tt_days_to_first_thread"]:
        seen = features[column].notna()
        assert (features.loc[seen, column] <= features.loc[seen, "beh_tenure_days"] + 1).all()
    assert not any(c.startswith(("y_", "snap_")) for c in features.columns)

    out_path = data_dir / f"{setting['prefix']}features_{args.run}.parquet"
    features.to_parquet(out_path, index=False)

    # ---- Report ------------------------------------------------------------------------
    def count_by(values, name):
        return pd.Series(values).value_counts().sort_index(ascending=False).rename_axis(name).reset_index(name="users")

    observed_months = count_by(grid.groupby("user_id")["observed"].sum().to_numpy(), "observed feature months")
    week_bands = pd.cut(n_weeks, bins=[-1, 0, 2, 4, 8, 12, 1000],
                        labels=["0", "1-2", "3-4", "5-8", "9-12", "13 or more"])
    observed_weeks = (pd.Series(week_bands).value_counts().sort_index()
                      .rename_axis("complete weeks before the cut-off").reset_index(name="users"))
    # For how many users can each kind of feature be computed?
    def available(columns):
        return f"{100 * features[columns].notna().all(axis=1).mean():.1f}"

    missing_rows = []
    for kind, prefix in {"monthly (beh_mo_)": "beh_mo_", "weekly (beh_wk_)": "beh_wk_"}.items():
        for part in ["mean", "change", "slope"]:
            subset = [c for c in feature_columns if c.startswith(prefix) and c.endswith("_" + part)]
            if subset:
                missing_rows.append({"features": kind, "part": part, "number": len(subset),
                                     "users with a value %": available(subset)})
    for column in [c for c in feature_columns if c.startswith("beh_tt_")]:
        missing_rows.append({"features": "time-to", "part": column, "number": 1,
                             "users with a value %": available([column])})
    lines = [f"## 5. Behavioural features (run {args.run})", "",
             f"`{out_path.name}`: {n_users:,} cohort users, {len(feature_columns)} features with prefix `beh_`.", "",
             "Metrics (the same for both clocks): log(1 + posts) in total and per tier (benign, grey, "
             "unknown), smoothed grey share, log(1 + threads started), log(1 + replies received), "
             f"log(1 + distinct subforums), smoothed share of very short replies (at most "
             f"{SHORT_REPLY_MAX_CHARS} characters). "
             + ("Supply design: monthly crime consumption is added (log(1 + posts in crime threads), smoothed "
                "share of posts in crime threads); the cohort started no crime thread before the cut-off "
                "(checked), so these posts are replies." if supply else
                "Crime-tier counts are not features: they are zero for every cohort user by definition "
                "(checked)."), "",
             f"- **Monthly, calendar clock (`beh_mo_`)**: months {months[0]:%Y-%m} to {months[-1]:%Y-%m}; "
             "mean, change (last two months minus first two) and slope per metric, plus recent volume. "
             "Months before the tenure start are missing.",
             "- **Weekly, own clock (`beh_wk_`)**: week 1 = the first 7 days after the user's tenure start. "
             "Only weeks that are complete before the cut-off count. Mean per metric over those weeks, and "
             f"slope when there are at least {WEEKLY_MIN_WEEKS_FOR_SLOPE} of them.",
             f"- **Time-to (`beh_tt_`)**: days from tenure start to the first grey-tier post and to the first "
             f"thread started (missing when it has not happened before the cut-off), and log(1 + posts in "
             f"the first {FIRST_DAYS} days) (missing when the user joined less than {FIRST_DAYS} days before "
             "the cut-off).",
             "- **Both clocks**: tenure in days, recency in months.", "",
             "How much history the cohort has:", "",
             df_to_markdown(observed_months), "",
             df_to_markdown(observed_weeks), "",
             "Share of users for whom the features can be computed:", "",
             df_to_markdown(pd.DataFrame(missing_rows)), "",
             "- Checks passed: no information from the cut-off or later (months end at the cut-off, weeks "
             "are complete before it, first events lie before it); no label or snapshot column in the "
             "feature file; no activity in a masked month.", ""]

    # ---- Figure (train run only: the test labels are not looked at before Phase 5) ------------
    if args.run == "c1":
        suffix = "_sample" if args.sample else ""
        stem = report_path(args.tiers, design=args.design).stem
        month_labels = [m.strftime("%b %Y") for m in months]
        weeks = np.arange(1, FIGURE_WEEKS + 1)
        # The weeks figure goes into the thesis: page layout, no title (the caption carries it).
        figures = [("calendar months", f"{stem}_trajectories_months_{args.run}{suffix}.png",
                    grid, "month", list(months), month_labels, False),
                   ("weeks since joining", f"{stem}_trajectories_weeks_{args.run}{suffix}.png",
                    weekly_grid(user_ids, weekly_panel, tenure_start, cutoff, FIGURE_WEEKS), "week",
                    list(weeks), [str(w) for w in weeks], True)]
        for clock, file_name, plot_grid, column, periods, period_labels, thesis_layout in figures:
            means = draw_trajectories(plot_grid, column, periods, period_labels, labels, args.run,
                                      FIGURE_DIR / file_name, args.design, clock, thesis_layout)
            lines += [f"### Mean trajectories by later outcome: {clock}", "",
                      f"![Mean trajectories, {clock}](figures/{file_name})", "",
                      "Each line is the mean over the users of one group in that period; the band is "
                      "+/- 1.96 standard errors. Groups are defined by what the user does AFTER the cut-off. "
                      "Counts are raw (not log). The share of replies in crime threads is averaged over the "
                      "users who wrote a reply in that period. "
                      + ("Posts in crime threads and the share of replies in crime threads are not shown: the "
                         "entry cohort has no crime-thread post before the cut-off, so both are 0 by definition. "
                         if args.design == "entry" else "")
                      + (f"Weeks: week 1 = the first 7 days after the tenure start; a week counts only when it "
                         f"was complete before the cut-off; weeks 1 to {FIGURE_WEEKS} are shown, later weeks "
                         f"have few users. " if column == "week" else "")
                      + "The same numbers as a table:", "", df_to_markdown(means), ""]
    update_report(report_path(args.tiers, args.sample, args.design),
                  report_header(args.tiers, args.sample, args.design), f"05 features {args.run}", lines)
    print(f"Done. {n_users:,} users x {len(feature_columns)} features written to {out_path}")


if __name__ == "__main__":
    main()
