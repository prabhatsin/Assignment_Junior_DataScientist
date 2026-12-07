"""Window features of the household aggregate for washing-machine disaggregation.

Idea adopted from Seq2Point (Zhang et al., 2018): predict the appliance power
at the midpoint of a window of aggregate readings, so each estimate can use
context both before and after the minute (offline disaggregation, not
forecasting). Instead of a neural network, the window is summarised by
hand-made features fed to a gradient-boosted tree model.
"""

import numpy as np
import pandas as pd

TZ = "Europe/London"
SHIFTS = [1, 2, 5, 10, 20, 30]      # minutes before/after
WINDOWS = [5, 15, 31, 61, 121]      # centred rolling windows (minutes)
STEP_W = 1000                       # a "big step": heater switching is ~2 kW
BACK_FWD = [30, 60, 120]            # one-sided windows (minutes)


def _forward(s: pd.Series, w: int, how: str) -> pd.Series:
    """Rolling statistic over the next w minutes (including t)."""
    r = s[::-1].rolling(w, min_periods=w // 3)
    return getattr(r, how)()[::-1]


def make_features(agg: pd.Series, time_features: bool = True) -> pd.DataFrame:
    """agg: 1-min aggregate (W) on a regular UTC index, NaN where missing."""
    f = {"agg": agg}
    for k in SHIFTS:
        f[f"lag_{k}"] = agg.shift(k)
        f[f"lead_{k}"] = agg.shift(-k)
    d = agg.diff()
    f["diff_back"] = d
    f["diff_fwd"] = agg.shift(-1) - agg
    big = (d.abs() > STEP_W).astype("float32").where(d.notna())
    for w in WINDOWS:
        r = agg.rolling(w, center=True, min_periods=w // 2 + 1)
        f[f"mean_{w}"] = r.mean()
        f[f"std_{w}"] = r.std()
        f[f"max_{w}"] = r.max()
        f[f"min_{w}"] = r.min()
        f[f"above_min_{w}"] = agg - f[f"min_{w}"]
        if w >= 31:
            f[f"big_steps_{w}"] = big.rolling(w, center=True, min_periods=w // 2 + 1).sum()
    base = agg.rolling(1441, center=True, min_periods=360).min()  # daily base load
    above = agg - base
    f["above_base_24h"] = above
    # Sustained load: the lowest above-baseline power over 10 min. High for a
    # heating element (10-30 min at ~2 kW), low for a kettle or a spike.
    sustained = above.rolling(10, center=True, min_periods=6).min()
    f["sustained_10"] = sustained
    # A cycle's low-power tail follows its heating block (and a pre-wash comes
    # before it), so also look only backwards / only forwards in time.
    for w in BACK_FWD:
        f[f"sustained_max_back_{w}"] = sustained.rolling(w, min_periods=w // 3).max()
        f[f"sustained_max_fwd_{w}"] = _forward(sustained, w, "max")
        if w >= 60:
            f[f"above_mean_back_{w}"] = above.rolling(w, min_periods=w // 3).mean()
            f[f"above_mean_fwd_{w}"] = _forward(above, w, "mean")
    X = pd.DataFrame(f).astype("float32")
    if time_features:
        loc = agg.index.tz_localize("UTC").tz_convert(TZ)
        hour = loc.hour + loc.minute / 60
        X["hour_sin"] = np.sin(2 * np.pi * hour / 24).astype("float32")
        X["hour_cos"] = np.cos(2 * np.pi * hour / 24).astype("float32")
        X["weekend"] = (loc.dayofweek >= 5).astype("float32")
    return X
