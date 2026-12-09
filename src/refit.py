"""Shared helpers for the official cleaned REFIT data (used by Phases 3 and 4).

load_house_1min(h) returns a 1-minute table (UTC) with the aggregate and the
washing-machine channel of house h: 2015 summer-time fix, 1-min mean, stuck
(forward-filled) values set to NaN, gaps <= 5 min held, longer gaps left NaN.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "raw" / "refit_clean"
PROCESSED_DIR = ROOT / "data" / "processed"

# Houses analysed and their washing-machine channel, from CLEAN_READ_ME_081116.txt
# (e.g. "House 2 ... 2.Washing Machine, LG, F1289TD"). Selection criteria: DATA.md / RESULTS.md.
WM_CHANNEL = {2: 2, 3: 6, 5: 3, 7: 5, 8: 4, 9: 3, 10: 5, 15: 3}

MAX_FILL_MIN = 5  # same short-gap rule as Phase 2
ON_W = 20         # washing machine "on" threshold (justified in RESULTS.md)

# The cleaned set forward-fills sensor drop-outs ("NaN values have been forward
# filled", readme), so outages look like a flat line. A 1-min mean of ~8 readings
# repeating to the watt for this many minutes is treated as a drop-out (RESULTS.md).
STUCK_MIN = 10

# The cleaned files are still UK local time from the 2015 clocks-forward change
# onwards: every house has a 1-h hole at 2015-03-29 01:00 and summer 2015 is 1 h
# ahead of the raw data converted to UTC (DATA.md). All files end before the
# October 2015 clocks-back change, so subtracting 1 h from this point on gives UTC.
BST_2015_START_LOCAL = pd.Timestamp("2015-03-29 02:00:00")


def fill_short_gaps(s: pd.Series, max_len: int = MAX_FILL_MIN) -> tuple[pd.Series, pd.Series]:
    """Hold the last value through NaN runs of <= max_len samples. Returns (series, filled_mask)."""
    isna = s.isna()
    run_len = isna.groupby((~isna).cumsum()).transform("sum")
    short = isna & (run_len <= max_len)
    out = s.where(~short, s.ffill())
    return out, short & out.notna()


def stuck_mask(s: pd.Series, min_len: int = STUCK_MIN) -> pd.Series:
    """True where s repeats exactly the same value for >= min_len consecutive samples."""
    key = (s.diff() != 0).cumsum()
    run_len = s.groupby(key).transform("size")
    return s.notna() & (run_len >= min_len)


def load_house_1min(house: int, use_cache: bool = True) -> pd.DataFrame:
    """1-min table for one house: aggregate, wm (washing machine), issues, flags."""
    cache = PROCESSED_DIR / f"house{house}_1min.csv"
    if use_cache and cache.exists():
        return pd.read_csv(cache, index_col=0, parse_dates=True)

    ch = f"Appliance{WM_CHANNEL[house]}"
    df = pd.read_csv(CLEAN_DIR / f"CLEAN_House{house}.csv",
                     usecols=["Unix", "Aggregate", ch, "Issues"],
                     dtype={"Aggregate": "float32", ch: "float32", "Issues": "float32"})
    ts = pd.to_datetime(df["Unix"], unit="s")
    ts = ts.where(ts < BST_2015_START_LOCAL, ts - pd.Timedelta(hours=1))
    df = df.drop(columns="Unix").set_index(ts).sort_index()
    df.columns = ["aggregate", "wm", "issues"]

    m = df.resample("1min").agg({"aggregate": "mean", "wm": "mean", "issues": "max"})
    stuck_agg = stuck_mask(m["aggregate"])
    stuck_wm = stuck_mask(m["wm"]) & (m["wm"] > ON_W)
    m["stuck"] = stuck_agg | stuck_wm
    m.loc[m["stuck"], ["aggregate", "wm"]] = np.nan
    m["missing"] = m["aggregate"].isna() | m["wm"].isna()  # before filling
    m["aggregate"], agg_filled = fill_short_gaps(m["aggregate"])
    m["wm"], wm_filled = fill_short_gaps(m["wm"])
    m["filled"] = agg_filled | wm_filled
    m["outage"] = m["aggregate"].isna() | m["wm"].isna()  # still missing after filling
    m["issues"] = m["issues"].fillna(0).astype(np.int8)
    m.index.name = "timestamp_utc"

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    m.to_csv(cache, float_format="%.1f")
    return m


# ---------------------------------------------------------------- cycle rule
# A washing-machine cycle = power above ON_W (standby is <= 5 W in every house;
# drum motion is >= ~50 W), with pauses shorter than MERGE_GAP_MIN bridged,
# lasting at least MIN_DURATION_MIN. Thresholds are justified in RESULTS.md.
MERGE_GAP_MIN = 10    # 83 % of off-gaps under 1 h are < 10 min (pauses inside a cycle)
MIN_DURATION_MIN = 20  # trough in the event-duration histogram; shorter events are blips


def detect_cycles(wm: pd.Series) -> pd.DataFrame:
    """Return one row per cycle: start, end (inclusive), duration_min, peak_w,
    mean_w, energy_kwh, has_missing. wm is a 1-min series (NaN = missing, treated as off)."""
    on = (wm > ON_W).to_numpy()
    # bridge internal off-runs shorter than MERGE_GAP_MIN
    idx = np.flatnonzero(np.diff(np.r_[0, on.astype(np.int8), 0]))
    starts, ends = idx[::2], idx[1::2]  # on-runs [start, end)
    keep_s, keep_e = [], []
    for s, e in zip(starts, ends):
        if keep_e and s - keep_e[-1] < MERGE_GAP_MIN:
            keep_e[-1] = e
        else:
            keep_s.append(s)
            keep_e.append(e)
    rows = []
    vals = wm.to_numpy()
    for s, e in zip(keep_s, keep_e):
        if e - s < MIN_DURATION_MIN:
            continue
        seg = vals[s:e]
        rows.append({
            "start": wm.index[s],
            "end": wm.index[e - 1],
            "duration_min": e - s,
            "peak_w": float(np.nanmax(seg)),
            "mean_w": float(np.nanmean(seg)),
            "energy_kwh": float(np.nansum(seg)) / 60 / 1000,
            "has_missing": bool(np.isnan(seg).any()),
        })
    return pd.DataFrame(rows, columns=["start", "end", "duration_min", "peak_w",
                                       "mean_w", "energy_kwh", "has_missing"])


def cycle_mask(index: pd.DatetimeIndex, cycles: pd.DataFrame) -> pd.Series:
    """Boolean 1-min series: True inside any detected cycle."""
    m = pd.Series(False, index=index)
    for r in cycles.itertuples():
        m[r.start:r.end] = True
    return m
