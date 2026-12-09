"""Recompute the derived numbers quoted in RESULTS.md from saved outputs only.

No model is retrained. Inputs:
    data/processed/house{N}_1min.csv     (Phase 3 tables, after the stuck-value rule)
    data/processed/test_predictions.csv  (Phase 4, used only to count test days)
    reports/wm_cycles.csv                (Phase 3 cycles)
    reports/model_test_metrics.csv       (Phase 4 per-house test metrics)

Outputs (reports/):
    derived_cycle_rule_tables.csv  RESULTS 1.4 gap-length and duration tables
    derived_evening_share.csv      RESULTS 1.5 share of cycles starting 17:00-19:59 local
    derived_heating_share.csv      RESULTS 1.6 share of cycle energy above 1 kW
    derived_pooled_test.csv        RESULTS 2.5 pooled 8+15 daily-energy and cycle values

Each value is then checked against the text of RESULTS.md; the script exits
with an error if any of them no longer matches.

Usage:
    .venv/bin/python src/derived_stats.py
"""

import sys

import numpy as np
import pandas as pd

from refit import MERGE_GAP_MIN, ON_W, PROCESSED_DIR, ROOT, WM_CHANNEL, load_house_1min

REPORTS = ROOT / "reports"
TZ = "Europe/London"
HEAT_W = 1000
GAP_EDGES = [1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 60, np.inf]
GAP_LABELS = ["1", "2", "3", "4", "5", "6-7", "8-9", "10-14", "15-19", "20-29", "30-59", "60+"]
DUR_EDGES = [1, 2, 3, 5, 10, 20, 30, 45, 60, 90, 120, 180, np.inf]
DUR_LABELS = ["1", "2", "3-4", "5-9", "10-19", "20-29", "30-44", "45-59", "60-89", "90-119", "120-179", "180+"]
# model name in model_test_metrics.csv -> row label in the RESULTS 2.5 table
POOLED_LABELS = {
    "always-off": "Always-off",
    "hour-of-day profile": "Hour-of-day profile",
    "regressor (no time) [chosen]": "**Regressor, no time (chosen)**",
    "two-part (no time)": "*Two-part, no time (first-run choice)*",
}


def fmt_int(n) -> str:
    return f"{int(n):,}"


# ---------------------------------------------------------------- 1.4
def cycle_rule_tables(data: dict) -> tuple[pd.DataFrame, dict]:
    """Off-gaps between on-minutes, and event durations after bridging gaps < MERGE_GAP_MIN."""
    gaps, durs = [], []
    for wm in (d["wm"] for d in data.values()):
        on = ((wm > ON_W) & wm.notna()).to_numpy().astype(np.int8)
        idx = np.flatnonzero(np.diff(np.r_[0, on, 0]))
        starts, ends = idx[::2], idx[1::2]
        gaps.append(starts[1:] - ends[:-1])
        ks, ke = [], []
        for s, e in zip(starts, ends):
            if ke and s - ke[-1] < MERGE_GAP_MIN:
                ke[-1] = e
            else:
                ks.append(s)
                ke.append(e)
        durs.append(np.array(ke) - np.array(ks))
    g, d = np.concatenate(gaps), np.concatenate(durs)
    gc = np.histogram(g, GAP_EDGES)[0]
    dc = np.histogram(d, DUR_EDGES)[0]
    table = pd.concat([
        pd.DataFrame({"table": "off_gap_minutes", "bin": GAP_LABELS, "count": gc}),
        pd.DataFrame({"table": "event_duration_minutes", "bin": DUR_LABELS, "count": dc}),
    ])
    width = np.diff(DUR_EDGES[:-1])
    per_min = dict(zip(DUR_LABELS[:-1], dc[:-1] / width))
    stats = {
        "share_subhour_gaps_lt10_%": 100 * (g < 10).sum() / (g < 60).sum(),
        "events_lt5": int((d < 5).sum()),
        "events_ge20": int((d >= 20).sum()),
        "per_min_10_19": per_min["10-19"], "per_min_20_29": per_min["20-29"],
        "per_min_30_44": per_min["30-44"],
    }
    return table, stats


# ---------------------------------------------------------------- 1.5 / 1.6
def evening_share(cycles: pd.DataFrame) -> pd.DataFrame:
    hour = cycles["start"].dt.tz_localize("UTC").dt.tz_convert(TZ).dt.hour
    ev = cycles.assign(evening=hour.isin([17, 18, 19]))
    out = ev.groupby("house").agg(cycles=("evening", "size"), evening_cycles=("evening", "sum"))
    out.loc["pooled"] = out.sum()
    out["share_%"] = (100 * out["evening_cycles"] / out["cycles"]).round(1)
    return out


def heating_share(cycles: pd.DataFrame, data: dict) -> pd.DataFrame:
    rows = {}
    for h, g in cycles.groupby("house"):
        wm = data[h]["wm"]
        tot = heat = 0.0
        for r in g.itertuples():
            s = wm[r.start:r.end]
            tot += s.sum()
            heat += s[s > HEAT_W].sum()
        rows[h] = {"cycle_energy_kwh": tot / 60_000, "heating_energy_kwh": heat / 60_000}
    out = pd.DataFrame(rows).T
    out.loc["pooled"] = out.sum()
    out["heating_share_%"] = (100 * out["heating_energy_kwh"] / out["cycle_energy_kwh"]).round(1)
    return out.round({"cycle_energy_kwh": 1, "heating_energy_kwh": 1})


# ---------------------------------------------------------------- 2.5
def matched_range(rate: float, n: int) -> tuple[int, int]:
    """Integer counts k with round(k / n, 3) == rate (the CSV stores rates to 3 decimals)."""
    ks = [k for k in range(n + 1) if round(k / n, 3) == rate]
    return min(ks), max(ks)


def pooled_test() -> pd.DataFrame:
    tp = pd.read_csv(PROCESSED_DIR / "test_predictions.csv", index_col=[0, 1], parse_dates=[1])
    days = {int(h): g.index.get_level_values(1).floor("D").nunique() for h, g in tp.groupby(level=0)}
    t = pd.read_csv(REPORTS / "model_test_metrics.csv")
    t = t[t["house"].isin(["8", "15"])].copy()
    t["house"] = t["house"].astype(int)
    rows = []
    for model, g in t.groupby("model", sort=False):
        n_days = g["house"].map(days)
        actual, pred = int(g["cycles_actual"].sum()), int(g["cycles_predicted"].sum())
        hit_lo = hit_hi = true_lo = true_hi = 0
        for r in g.itertuples():
            if r.cycles_predicted > 0:
                lo, hi = matched_range(r.cycle_recall, int(r.cycles_actual))
                hit_lo, hit_hi = hit_lo + lo, hit_hi + hi
                lo, hi = matched_range(r.cycle_precision, int(r.cycles_predicted))
                true_lo, true_hi = true_lo + lo, true_hi + hi
        rows.append({
            "model": model,
            "test_days": int(n_days.sum()),
            "daily_energy_MAE_kWh": round(float((g["daily_energy_MAE_kWh"] * n_days).sum() / n_days.sum()), 3),
            "cycles_predicted": pred, "cycles_actual": actual,
            "matched_true_min": hit_lo, "matched_true_max": hit_hi,
            "matched_pred_min": true_lo, "matched_pred_max": true_hi,
            "cycle_recall": round(hit_lo / actual, 2) if hit_lo == hit_hi else np.nan,
            "cycle_precision_min": round(true_lo / pred, 2) if pred else np.nan,
            "cycle_precision_max": round(true_hi / pred, 2) if pred else np.nan,
        })
    return pd.DataFrame(rows).set_index("model")


# ---------------------------------------------------------------- check vs RESULTS.md
def check_results(tables, stats, ev, heat, pooled) -> list[tuple[str, bool]]:
    text = (ROOT / "RESULTS.md").read_text()
    lines = text.splitlines()
    gc = tables[tables["table"] == "off_gap_minutes"]["count"]
    dc = tables[tables["table"] == "event_duration_minutes"]["count"]
    per_house = ev.drop(index="pooled")["share_%"]
    lo_h, hi_h = per_house.idxmin(), per_house.idxmax()
    hs = heat.drop(index="pooled")["heating_share_%"]
    checks = [
        ("1.4 gap table", "| Count | " + " | ".join(fmt_int(c) for c in gc) + " |"),
        ("1.4 duration table", "| Events | " + " | ".join(fmt_int(c) for c in dc) + " |"),
        ("1.4 sub-hour gaps < 10 min", f"{stats['share_subhour_gaps_lt10_%']:.0f} % of gaps under an hour"),
        ("1.4 events under 5 min", f"The {fmt_int(stats['events_lt5'])} events under 5 minutes"),
        ("1.4 events >= 20 min = cycles", f"exactly the {fmt_int(stats['events_ge20'])} cycles"),
        ("1.4 trough per minute", f"({stats['per_min_20_29']:.0f}\n  events per minute, against "
                                  f"{stats['per_min_10_19']:.0f} at 10-19 and {stats['per_min_30_44']:.0f} at 30-44)"),
        ("1.5 evening share", f"{ev.loc['pooled', 'share_%']:.1f} % ({fmt_int(ev.loc['pooled', 'evening_cycles'])} of "
                              f"{fmt_int(ev.loc['pooled', 'cycles'])} cycles); by house "
                              f"{per_house[lo_h]:.1f} % (House {lo_h}) to {per_house[hi_h]:.1f} % (House {hi_h})"),
        ("1.6 heating share pooled", f"**{heat.loc['pooled', 'heating_share_%']:.1f} %**"),
        ("1.6 heating share by house", f"{hs.min():.1f} % (House {hs.idxmin()}) to {hs.max():.1f} % (House {hs.idxmax()})"),
    ]
    results = [(name, s in text) for name, s in checks]
    for model, label in POOLED_LABELS.items():
        r = pooled.loc[model]
        row = next((ln for ln in lines if ln.startswith(f"| 8+15 | {label} |")), "")
        if r["cycles_predicted"] == 0:
            cyc = f"| 0 / {fmt_int(r['cycles_actual'])} | 0 | - |"
        else:
            p_lo, p_hi = r["cycle_precision_min"], r["cycle_precision_max"]
            prec = f"{p_lo:.2f}" if p_lo == p_hi else f"{p_lo:.2f}-{p_hi:.2f}"
            cyc = f"| {fmt_int(r['cycles_predicted'])} / {fmt_int(r['cycles_actual'])} | {r['cycle_recall']:.2f} | {prec} |"
        results.append((f"2.5 pooled daily energy: {model}", f"{r['daily_energy_MAE_kWh']:.3f}" in row))
        results.append((f"2.5 pooled cycles: {model}", row.endswith(cyc)))
    return results


def main() -> None:
    data = {h: load_house_1min(h) for h in WM_CHANNEL}
    cycles = pd.read_csv(REPORTS / "wm_cycles.csv", parse_dates=["start", "end"])

    tables, stats = cycle_rule_tables(data)
    ev = evening_share(cycles)
    heat = heating_share(cycles, data)
    pooled = pooled_test()

    tables.to_csv(REPORTS / "derived_cycle_rule_tables.csv", index=False)
    ev.to_csv(REPORTS / "derived_evening_share.csv", index_label="house")
    heat.to_csv(REPORTS / "derived_heating_share.csv", index_label="house")
    pooled.to_csv(REPORTS / "derived_pooled_test.csv")

    with pd.option_context("display.width", 200, "display.max_columns", 20):
        for name, g in tables.groupby("table", sort=False):
            print(f"1.4 {name}:", dict(zip(g["bin"], g["count"])))
        print("1.4 stats:", {k: round(float(v), 1) for k, v in stats.items()})
        print("\n1.5 evening share\n", ev)
        print("\n1.6 heating share\n", heat)
        print("\n2.5 pooled 8+15\n", pooled)

    results = check_results(tables, stats, ev, heat, pooled)
    print("\nCheck against RESULTS.md:")
    for name, ok in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print("wrote reports/derived_*.csv")
    if not all(ok for _, ok in results):
        sys.exit("RESULTS.md does not match the recomputed values (see FAIL lines above)")


if __name__ == "__main__":
    main()
