"""Washing-machine EDA on the official cleaned REFIT data (assignment section 2).

For each selected house: availability and data quality, detected cycles
(rule in src/refit.py), usage by hour of day / day of week (UK local time),
and cycle characteristics compared across houses. Also writes the per-house
1-min tables to data/processed/ that Phase 4 reuses.

Usage:
    .venv/bin/python src/wm_eda.py
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from refit import (MERGE_GAP_MIN, MIN_DURATION_MIN, ON_W, ROOT, WM_CHANNEL,
                   cycle_mask, detect_cycles, load_house_1min)

REPORTS = ROOT / "reports"
FIG = REPORTS / "figures"
TZ = "Europe/London"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Palette (validated with the dataviz skill's checker: all checks pass on light surface)
C_AGG, C_WM = "#2a78d6", "#eb6834"
INK, MUTED, GRID = "#0b0b0b", "#898781", "#e1e0d9"
plt.rcParams.update({
    "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
    "axes.titlesize": 10, "axes.titleweight": "bold", "lines.linewidth": 1.2,
})


def gap_runs(mask: pd.Series) -> pd.Series:
    """Lengths (minutes) of consecutive True runs."""
    r = (mask != mask.shift()).cumsum()
    return mask[mask].groupby(r[mask]).size()


def house_summary(h: int, df: pd.DataFrame, cyc: pd.DataFrame) -> dict:
    ok = ~df["outage"]
    gaps = gap_runs(df["outage"])
    avail_days = ok.sum() / 1440
    wm = df.loc[ok, "wm"]
    return {
        "house": h,
        "wm_channel": f"Appliance{WM_CHANNEL[h]}",
        "first_utc": df.index[0].strftime("%Y-%m-%d"),
        "last_utc": df.index[-1].strftime("%Y-%m-%d"),
        "span_days": round(len(df) / 1440, 1),
        "available_days": round(avail_days, 1),
        "missing_%": round(100 * df["outage"].mean(), 1),
        "missing_intervals_>5min": len(gaps),
        "missing_intervals_>1day": int((gaps > 1440).sum()),
        "longest_gap_days": round(gaps.max() / 1440, 1) if len(gaps) else 0.0,
        "filled_minutes_%": round(100 * df["filled"].mean(), 2),
        "issues_minutes_%": round(100 * df["issues"].mean(), 2),
        "wm_exactly_0W_%": round(100 * (wm == 0).mean(), 1),
        "wm_off_%(<=20W)": round(100 * (wm <= ON_W).mean(), 1),
        "cycles": len(cyc),
        "cycles_with_missing": int(cyc["has_missing"].sum()),
        "cycles_per_week": round(len(cyc) / avail_days * 7, 2),
        "median_duration_min": cyc["duration_min"].median(),
        "median_peak_w": round(cyc["peak_w"].median()),
        "median_energy_kwh": round(cyc["energy_kwh"].median(), 3),
        "wm_kwh_per_week": round(df.loc[ok, "wm"].sum() / 60 / 1000 / avail_days * 7, 2),
        "wm_share_of_aggregate_%": round(100 * df.loc[ok, "wm"].sum() / df.loc[ok, "aggregate"].sum(), 1),
    }


# ---------------------------------------------------------------- figures
def fig_day_trace(data: dict, cycles: pd.DataFrame) -> tuple:
    """Representative 24 h: the complete cycle whose duration is closest to the
    overall median, on a day with no missing data (deterministic choice)."""
    med = cycles["duration_min"].median()
    cand = cycles[~cycles["has_missing"]].copy()
    cand["dist"] = (cand["duration_min"] - med).abs()
    for r in cand.sort_values(["dist", "house", "start"]).itertuples():
        day_local = r.start.tz_localize("UTC").tz_convert(TZ).normalize()
        s = day_local.tz_convert("UTC").tz_localize(None)
        e = s + pd.Timedelta(days=1)
        d = data[r.house][s:e - pd.Timedelta(minutes=1)]
        if len(d) == 1440 and not d["outage"].any():
            break
    t = d.index.tz_localize("UTC").tz_convert(TZ)
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(t, d["aggregate"], color=C_AGG, label="Aggregate (whole home)")
    ax.plot(t, d["wm"], color=C_WM, label="Washing machine (sub-meter)")
    cm = cycle_mask(d.index, cycles[cycles["house"] == r.house])
    ax.fill_between(t, 0, d["aggregate"].max() * 1.05, where=cm.to_numpy(), color=C_WM,
                    alpha=0.12, lw=0, label="Detected cycle")
    ax.set_ylim(0, d["aggregate"].max() * 1.05)
    ax.set_ylabel("Power (W)")
    ax.set_xlabel(f"UK local time, {day_local:%a %d %b %Y}")
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%H:%M", tz=t.tz))
    ax.legend(loc="upper left", frameon=False)
    ax.set_title(f"House {r.house}: 24-hour aggregate and washing-machine power")
    fig.tight_layout()
    path = FIG / "wm_24h_trace.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path, r.house, day_local.date(), r


def fig_cycles(data: dict, cycles: pd.DataFrame):
    """One example cycle per house (the complete cycle with median duration),
    with the on-threshold and detected start/end."""
    houses = sorted(data)
    fig, axes = plt.subplots(2, 4, figsize=(13, 5.5), sharey=False)
    for ax, h in zip(axes.flat, houses):
        c = cycles[(cycles["house"] == h) & ~cycles["has_missing"]].reset_index(drop=True)
        r = c.iloc[(c["duration_min"] - c["duration_min"].median()).abs().argmin()]
        pad = pd.Timedelta(minutes=20)
        d = data[h]["wm"][r.start - pad:r.end + pad]
        mins = (d.index - r.start).total_seconds() / 60
        ax.plot(mins, d, color=C_WM, lw=1)
        ax.axhline(ON_W, color=MUTED, ls="--", lw=0.8)
        ax.axvspan(0, r.duration_min, color=C_WM, alpha=0.10, lw=0)
        ax.set_title(f"House {h}: {r.duration_min} min, {r.energy_kwh:.2f} kWh")
        ax.set_xlabel("Minutes from cycle start")
    for ax in axes[:, 0]:
        ax.set_ylabel("Washing machine (W)")
    fig.suptitle(f"Typical detected cycle per house (shaded). Rule: power > {ON_W} W (dashed), "
                 f"pauses < {MERGE_GAP_MIN} min bridged, duration >= {MIN_DURATION_MIN} min",
                 fontsize=10)
    fig.tight_layout()
    path = FIG / "wm_detected_cycles.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def fig_compare(cycles: pd.DataFrame):
    houses = sorted(cycles["house"].unique())
    metrics = [("duration_min", "Duration (min)"), ("peak_w", "Peak power (W)"),
               ("energy_kwh", "Energy per cycle (kWh)")]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, (col, label) in zip(axes, metrics):
        vals = [cycles.loc[cycles["house"] == h, col].to_numpy() for h in houses]
        bp = ax.boxplot(vals, tick_labels=[str(h) for h in houses], showfliers=False,
                        patch_artist=True, widths=0.55, medianprops={"color": INK, "lw": 1.5},
                        whiskerprops={"color": MUTED}, capprops={"color": MUTED})
        for b in bp["boxes"]:
            b.set(facecolor=C_WM, alpha=0.35, edgecolor=C_WM)
        ax.set_xlabel("House")
        ax.set_title(label)
    fig.suptitle("Cycle characteristics by house (box = middle 50 %, line = median, "
                 "whiskers = 1.5 IQR; outliers hidden)", fontsize=10)
    fig.tight_layout()
    path = FIG / "wm_cross_house_comparison.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def fig_patterns(cycles: pd.DataFrame):
    """Share of each house's cycles starting in each hour / weekday (UK local time)."""
    loc = cycles["start"].dt.tz_localize("UTC").dt.tz_convert(TZ)
    c = cycles.assign(hour=loc.dt.hour, dow=loc.dt.day_of_week)
    hour = pd.crosstab(c["house"], c["hour"], normalize="index").reindex(columns=range(24), fill_value=0)
    dow = pd.crosstab(c["house"], c["dow"], normalize="index").reindex(columns=range(7), fill_value=0)
    fig, axes = plt.subplots(1, 2, figsize=(13, 3.8), gridspec_kw={"width_ratios": [24, 9]})
    for ax, tab, labels, title in [(axes[0], hour, [f"{h:02d}" for h in range(24)], "Hour of day (cycle start)"),
                                   (axes[1], dow, DAYS, "Day of week")]:
        im = ax.imshow(100 * tab.to_numpy(), aspect="auto", cmap="Blues", vmin=0)
        ax.set_xticks(range(len(labels)), labels)
        ax.set_yticks(range(len(tab)), [f"House {h}" for h in tab.index])
        ax.grid(False)
        ax.set_title(title)
        fig.colorbar(im, ax=ax, label="% of house's cycles", fraction=0.05)
    fig.suptitle("When cycles start (UK local time); each row sums to 100 %", fontsize=10)
    fig.tight_layout()
    path = FIG / "wm_usage_patterns.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    pooled_hour = (100 * c["hour"].value_counts(normalize=True).sort_index()).round(1)
    pooled_dow = (100 * c["dow"].value_counts(normalize=True).sort_index()).round(1)
    pooled_dow.index = DAYS
    return path, pooled_hour, pooled_dow, hour, dow


# ---------------------------------------------------------------- main
def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    data, cyc_list, summ = {}, [], []
    for h in WM_CHANNEL:
        df = load_house_1min(h)
        cyc = detect_cycles(df["wm"]).assign(house=h)
        data[h] = df
        cyc_list.append(cyc)
        summ.append(house_summary(h, df, cyc))
        print(f"house {h}: {len(df):,} min, {len(cyc)} cycles", flush=True)
    cycles = pd.concat(cyc_list, ignore_index=True)
    summary = pd.DataFrame(summ).set_index("house")

    cycles.to_csv(REPORTS / "wm_cycles.csv", index=False)
    summary.to_csv(REPORTS / "wm_house_summary.csv")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print("\n", summary.T)

    print("\nwrote", fig_day_trace(data, cycles)[1:3])
    fig_cycles(data, cycles)
    fig_compare(cycles)
    _, ph, pdw, hour, dow = fig_patterns(cycles)
    print("\npooled % of cycle starts by local hour:\n", ph.to_dict())
    print("pooled % by weekday:\n", pdw.to_dict())
    print("peak start hour per house:", hour.idxmax(axis=1).to_dict())
    print("weekend share per house (%):", (100 * dow[[5, 6]].sum(axis=1)).round(1).to_dict())
    agg = cycles.groupby("house")[["duration_min", "peak_w", "energy_kwh"]].describe(percentiles=[.25, .5, .75])
    print("\ncycle stats:\n", agg.round(2).to_string())
    print("cycles > 240 min:", int((cycles["duration_min"] > 240).sum()))
    print("wrote reports/wm_cycles.csv, reports/wm_house_summary.csv and 4 figures")


if __name__ == "__main__":
    main()
