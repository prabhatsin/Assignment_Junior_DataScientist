"""Inspect and clean raw REFIT House 1, resampled to 1-minute intervals.

Pipeline (each step is justified in DATA.md):
  1. Load Part1 + Part2 and parse timestamps.
  2. Inspect: ordering, duplicates, intervals/gaps, missing and extreme values.
  3. Clean:
     a. Stable sort by Unix timestamp.
     b. Overlap rule: Part1 and Part2 overlap by ~95 days; Part1 is used for
        the overlap and Part2 only after Part1's last timestamp.
     c. Time zone: raw timestamps are UK local wall-clock time, so convert
        Europe/London -> UTC; drop the ambiguous repeated hour when the
        clocks go back.
     d. De-duplicate: one row per Unix second, keeping the last non-missing
        value of each column (the latest write wins).
     e. Invalid values -> NaN: aggregate <= 0 W or > 23 kW;
        appliance < 0 W or > 4000 W.
     f. Resample to 1-min means (UTC, label = start of minute).
     g. Fill gaps of <= MAX_FILL_MIN minutes by holding the last value;
        longer gaps stay NaN and are flagged.
  4. Save the cleaned table, the summary table and before/after figures.

Usage:
    .venv/bin/python src/clean_raw_house1.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "refit_raw"
OUT_CSV = ROOT / "data" / "clean" / "house1_raw_cleaned_1min.csv"
SUMMARY_CSV = ROOT / "reports" / "house1_quality_summary.csv"
FIG_DIR = ROOT / "reports" / "figures"

# House 1 channel names, from CLEAN_READ_ME_081116.txt ("House 1 ... 1.Fridge ...").
CHANNELS = {
    "Aggregate": "aggregate",
    "Appliance1": "fridge",
    "Appliance2": "freezer_1",
    "Appliance3": "freezer_2",
    "Appliance4": "washer_dryer",
    "Appliance5": "washing_machine",
    "Appliance6": "dishwasher",
    "Appliance7": "computer",
    "Appliance8": "television_site",
    "Appliance9": "electric_heater",
}
APPS = [f"Appliance{i}" for i in range(1, 10)]
POWER = ["Aggregate"] + APPS

AGG_MAX_W = 23_000  # 100 A main fuse x 230 V ~= 23 kW: the most a UK home can draw
IAM_MAX_W = 4_000   # 13 A plug x 240 V ~= 3.1 kW; same 4000 W limit the official cleaning uses
MAX_FILL_MIN = 5    # gaps up to 5 min are filled; longer gaps are outages
PLOT_APPS = ["Appliance1", "Appliance5"]  # fridge, washing machine


# ---------------------------------------------------------------- load
def load_part(part: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / f"RAW_House1_{part}.csv", dtype={c: "float32" for c in POWER})
    df["part"] = part
    return df


# ---------------------------------------------------------------- inspect
def inspect(df: pd.DataFrame) -> dict:
    """Quality metrics for one raw part (rows in original file order)."""
    t = pd.to_datetime(df["Time"], errors="coerce")
    du = df["Unix"].diff()
    dup_unix = df["Unix"].duplicated(keep=False)
    full_dup = df.duplicated(subset=["Unix"] + POWER, keep="first")
    n_dup_ts = int(df["Unix"].duplicated().sum())
    agg, iam = df["Aggregate"], df[APPS]
    both = agg.notna() & iam.notna().any(axis=1)
    m = {
        "rows": len(df),
        "first_timestamp": str(t.min()),
        "last_timestamp": str(t.max()),
        "unparsable_timestamps": int(t.isna().sum()),
        "max_|Time-Unix|_s": float((t - pd.to_datetime(df["Unix"], unit="s")).dt.total_seconds().abs().max()),
        "rows_backwards_in_time": int((du < 0).sum()),
        "duplicate_timestamps": n_dup_ts,
        "  of_which_identical_rows": int(full_dup.sum()),
        "  of_which_conflicting_values": n_dup_ts - int(full_dup.sum()),
        "rows_sharing_a_timestamp": int(dup_unix.sum()),
        "median_interval_s": float(du[du > 0].median()),
        "p99_interval_s": float(du[du > 0].quantile(0.99)),
        "gaps_>1min": int((du > 60).sum()),
        "gaps_>5min": int((du > 300).sum()),
        "gaps_>1h": int((du > 3600).sum()),
        "gaps_>1day": int((du > 86400).sum()),
        "hours_in_gaps_>5min": round(float(du[du > 300].sum()) / 3600, 1),
        "aggregate_missing_%": round(100 * agg.isna().mean(), 2),
        "appliances_missing_%(mean)": round(100 * iam.isna().mean().mean(), 2),
        "negative_values": int((df[POWER] < 0).sum().sum()),
        "aggregate_<=0": int((agg <= 0).sum()),
        f"aggregate_>{AGG_MAX_W}W": int((agg > AGG_MAX_W).sum()),
        "aggregate_max_W": float(agg.max()),
        f"appliance_>{IAM_MAX_W}W": int((iam > IAM_MAX_W).sum().sum()),
        "appliance_max_W": float(iam.max().max()),
        "rows_any_appliance_>_aggregate": int((iam.gt(agg, axis=0).any(axis=1) & both).sum()),
        "rows_sum_appliances_>_aggregate": int((iam.sum(axis=1) > agg)[both].sum()),
    }
    for c in APPS:
        m[f"  {CHANNELS[c]}_>{IAM_MAX_W}W"] = int((df[c] > IAM_MAX_W).sum())
    return m


def naive_1min(df: pd.DataFrame) -> pd.DataFrame:
    """'Before' view for plots: raw readings averaged per minute on the raw
    clock, with no de-duplication, overlap handling, value checks or gap filling."""
    idx = pd.to_datetime(df["Unix"], unit="s")
    return df[POWER].set_index(idx).sort_index().resample("1min").mean()


# ---------------------------------------------------------------- clean
def to_utc(unix: pd.Series) -> pd.Series:
    """Raw Unix values are UK wall-clock time read as UTC; return true UTC (naive).
    Ambiguous (clocks-back) and non-existent (clocks-forward) times become NaT."""
    wall = pd.to_datetime(unix, unit="s")
    local = wall.dt.tz_localize("Europe/London", ambiguous="NaT", nonexistent="NaT")
    return local.dt.tz_convert("UTC").dt.tz_localize(None)


def clean(p1: pd.DataFrame, p2: pd.DataFrame, log: dict) -> pd.DataFrame:
    # (a) stable sort: rows sharing a timestamp keep their file order, so "last" = latest write
    p1 = p1.sort_values("Unix", kind="mergesort")
    p2 = p2.sort_values("Unix", kind="mergesort")

    # (b) overlap: in the overlap Part2's clock is 5-7 min off Part1 on ~1 day
    # in 5, while Part1 matches the official cleaned data, so Part1 is kept
    cut = p1["Unix"].max()
    log["part2_rows_dropped_overlap"] = int((p2["Unix"] <= cut).sum())
    df = pd.concat([p1, p2[p2["Unix"] > cut]], ignore_index=True)

    # (c) time zone: raw Unix is the UK wall clock read as UTC (see DATA.md)
    ts = to_utc(df["Unix"])
    bad = ts.isna()
    log["rows_dropped_dst_ambiguous_or_nonexistent"] = int(bad.sum())
    df = df[~bad].copy()
    df["ts_utc"] = ts[~bad]

    # (d) de-duplicate: one row per second, last non-missing value per column
    n0 = len(df)
    df = df.groupby("ts_utc", sort=True)[POWER].last()
    log["rows_merged_by_dedup"] = n0 - len(df)

    # (e) impossible / extreme values -> NaN (treated as missing, not zero)
    agg_bad = (df["Aggregate"] <= 0) | (df["Aggregate"] > AGG_MAX_W)
    iam_bad = (df[APPS] < 0) | (df[APPS] > IAM_MAX_W)
    log["aggregate_values_set_nan"] = int(agg_bad.sum())
    log["appliance_values_set_nan"] = int(iam_bad.sum().sum())
    df.loc[agg_bad, "Aggregate"] = np.nan
    df[APPS] = df[APPS].mask(iam_bad)

    # (f) resample to 1 minute
    m = df.resample("1min").mean()

    # (g) fill short gaps by holding the last value (REFIT logs on change, so a
    # missing reading most likely means "unchanged"); leave longer gaps as NaN
    filled = pd.DataFrame(index=m.index)
    for c in POWER:
        isna = m[c].isna()
        run_id = (~isna).cumsum()
        run_len = isna.groupby(run_id).transform("sum")
        short = isna & (run_len <= MAX_FILL_MIN)
        m[c] = m[c].where(~short, m[c].ffill())
        filled[c] = short & m[c].notna()
    log["aggregate_minutes_filled"] = int(filled["Aggregate"].sum())
    log["appliance_minutes_filled"] = int(filled[APPS].sum().sum())

    out = m.rename(columns=CHANNELS)
    out["aggregate_filled"] = filled["Aggregate"]
    out["outage"] = out["aggregate"].isna()  # aggregate missing for > MAX_FILL_MIN min
    iam_sum = out[list(CHANNELS.values())[1:]].sum(axis=1, min_count=1)
    out["sub_gt_agg"] = (iam_sum > out["aggregate"]).fillna(False)
    out.index.name = "timestamp_utc"
    return out


def outage_runs(mask: pd.Series) -> pd.DataFrame:
    run_id = (mask != mask.shift()).cumsum()
    g = mask[mask].groupby(run_id[mask])
    runs = pd.DataFrame({"start": g.apply(lambda s: s.index[0]), "end": g.apply(lambda s: s.index[-1])})
    runs["minutes"] = g.size().values
    return runs.reset_index(drop=True)


# ---------------------------------------------------------------- plots
def shade_outages(ax, runs, min_minutes=60):
    for r in runs[runs.minutes >= min_minutes].itertuples():
        ax.axvspan(r.start, r.end, color="#d62728", alpha=0.15, lw=0)


def plot_overview(before: pd.DataFrame, after: pd.DataFrame, runs: pd.DataFrame) -> Path:
    cols = ["Aggregate"] + PLOT_APPS
    fig, axes = plt.subplots(len(cols), 1, figsize=(12, 8), sharex=True)
    for ax, c in zip(axes, cols):
        b = before[c].resample("1D").mean()
        a = after[CHANNELS[c]].resample("1D").mean()
        ax.plot(b.index, b, color="#999999", lw=1, label="before (raw, per-minute mean)")
        ax.plot(a.index, a, color="#1f77b4", lw=1.2, label="after cleaning")
        shade_outages(ax, runs)
        ax.set_ylabel(f"{CHANNELS[c]}\ndaily mean (W)")
    axes[0].legend(loc="upper right", fontsize=8)
    axes[0].set_title("Raw House 1 - daily mean power before vs after cleaning "
                      "(red = aggregate outage >= 1 h, left unfilled)")
    fig.tight_layout()
    path = FIG_DIR / "house1_before_after_overview.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def plot_zoom(after: pd.DataFrame, raw_p: pd.DataFrame) -> Path:
    """Pick (deterministically) the day with most appliance glitch readings
    among days when the washing machine runs, and show raw readings vs cleaned 1-min."""
    t = to_utc(raw_p["Unix"])
    days = t.dt.floor("D")
    wm = raw_p["Appliance5"]
    wm_days = days[(wm > 1000) & (wm <= IAM_MAX_W)].unique()
    glitch = (raw_p[PLOT_APPS] > IAM_MAX_W).any(axis=1)
    day = days[glitch & days.isin(wm_days)].value_counts().index[0]
    s, e = day, day + pd.Timedelta(days=1)
    cols = ["Aggregate"] + PLOT_APPS
    fig, axes = plt.subplots(len(cols), 1, figsize=(12, 8), sharex=True)
    w = raw_p[(t >= s) & (t < e)]
    tw = t[(t >= s) & (t < e)]
    for ax, c in zip(axes, cols):
        ax.plot(tw, w[c], ".", ms=2, color="#999999", label="raw readings (shifted to UTC)")
        a = after[CHANNELS[c]][s:e]
        ax.plot(a.index, a, color="#1f77b4", lw=1, label="cleaned 1-min (UTC)")
        cap = AGG_MAX_W if c == "Aggregate" else IAM_MAX_W
        ax.axhline(cap, color="#d62728", ls="--", lw=0.8, label=f"validity limit {cap} W")
        ax.set_ylabel(f"{CHANNELS[c]} (W)")
        ax.set_yscale("symlog", linthresh=100)
    axes[0].legend(loc="upper right", fontsize=8)
    axes[0].set_title(f"Raw House 1, {day.date()} - glitch readings above the limit are removed; "
                      "short gaps filled, long gaps left empty")
    fig.tight_layout()
    path = FIG_DIR / "house1_before_after_zoom.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


# ---------------------------------------------------------------- main
def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    p1, p2 = load_part("Part1"), load_part("Part2")
    summary = pd.DataFrame({"Part1": inspect(p1), "Part2": inspect(p2)})

    log: dict = {}
    before = naive_1min(pd.concat([p1, p2]))
    out = clean(p1, p2, log)
    runs = outage_runs(out["outage"])

    cleaned = {
        "rows (1-min)": len(out),
        "first_timestamp": str(out.index[0]),
        "last_timestamp": str(out.index[-1]),
        **log,
        "aggregate_missing_%_after": round(100 * out["outage"].mean(), 2),
        "outages_>5min": len(runs),
        "outages_>1h": int((runs.minutes > 60).sum()),
        "outages_>1day": int((runs.minutes > 1440).sum()),
        "outage_hours_total": round(runs.minutes.sum() / 60, 1),
        "longest_outage": f"{runs.minutes.max() / 1440:.1f} days from {runs.loc[runs.minutes.idxmax(), 'start']}",
        "minutes_sum_appliances_>_aggregate_%": round(100 * out["sub_gt_agg"].mean(), 2),
    }
    summary = pd.concat([summary, pd.Series(cleaned, name="Cleaned_1min")], axis=1)
    summary.index.name = "metric"
    summary.to_csv(SUMMARY_CSV)
    with pd.option_context("display.max_rows", 200, "display.width", 160):
        print(summary.fillna(""))

    print("\nOutages longer than 1 day:")
    print(runs[runs.minutes > 1440].assign(days=lambda r: (r.minutes / 1440).round(1)).to_string(index=False))

    out.to_csv(OUT_CSV, float_format="%.1f")
    print(f"\nwrote {OUT_CSV.relative_to(ROOT)}  ({len(out):,} rows)")
    print(f"wrote {SUMMARY_CSV.relative_to(ROOT)}")
    print(f"wrote {plot_overview(before, out, runs).relative_to(ROOT)}")
    print(f"wrote {plot_zoom(out, p1).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
