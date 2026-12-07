"""Washing-machine disaggregation from the 1-min aggregate (assignment section 3).

Split by household (no house appears in more than one set):
    train      : houses 3, 5, 7, 9, 10
    validation : house 2   (model choice, early stopping, on/off cut-off)
    test       : houses 8, 15 (touched once, at the end)

Models compared on validation:
    baselines  : always-off; hour-of-day mean profile (UK local time, from train houses)
    regressor  : one LightGBM regressor of washing-machine power
    two-part   : LightGBM classifier P(on) + LightGBM regressor of power when on;
                 prediction = regressor if P(on) > tau else 0 (tau tuned on validation)
each with and without time-of-day features.

Usage:
    .venv/bin/python src/train_model.py
"""

import time

import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from features import TZ, make_features
from refit import ON_W, PROCESSED_DIR, ROOT, cycle_mask, detect_cycles, load_house_1min

TRAIN, VAL, TEST = [3, 5, 7, 9, 10], [2], [8, 15]
SEED = 42
REPORTS = ROOT / "reports"
FIG = REPORTS / "figures"
C_AGG, C_WM, C_PRED, C_BASE = "#2a78d6", "#eb6834", "#1baf7a", "#898781"
INK, MUTED = "#0b0b0b", "#898781"
plt.rcParams.update({
    "axes.edgecolor": "#c3c2b7", "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.grid": True, "grid.color": "#e1e0d9", "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
    "axes.titlesize": 10, "axes.titleweight": "bold", "lines.linewidth": 1.2,
})
LGB_COMMON = dict(learning_rate=0.05, num_leaves=63, min_child_samples=100,
                  subsample=0.5, subsample_freq=1, colsample_bytree=0.8,
                  random_state=SEED, deterministic=True, force_row_wise=True,
                  n_jobs=4, verbose=-1)
MAX_ROUNDS, PATIENCE = 600, 50


# ---------------------------------------------------------------- data
def house_frame(h: int, time_features: bool) -> pd.DataFrame:
    d = load_house_1min(h)
    X = make_features(d["aggregate"], time_features=time_features)
    X["y"] = d["wm"]
    X["house"] = h
    # evaluate/train only where both the aggregate and the target exist
    return X[d["aggregate"].notna() & d["wm"].notna()]


def build(time_features: bool) -> dict:
    return {h: house_frame(h, time_features) for h in TRAIN + VAL + TEST}


def split(frames: dict, houses: list) -> tuple[pd.DataFrame, pd.Series]:
    df = pd.concat([frames[h] for h in houses])
    return df.drop(columns=["y", "house"]), df["y"]


# ---------------------------------------------------------------- metrics
def metrics(y: pd.Series, p: np.ndarray) -> dict:
    """y, p in W on a 1-min UTC index (one house)."""
    p = pd.Series(np.asarray(p, dtype=float), index=y.index)
    on, pon = y > ON_W, p > ON_W
    tp = int((on & pon).sum())
    prec = tp / pon.sum() if pon.sum() else 0.0
    rec = tp / on.sum() if on.sum() else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    day = y.index.floor("D")
    de = (p.groupby(day).sum() - y.groupby(day).sum()).abs() / 60 / 1000
    # cycles: detect with the Phase 3 rule on actual and predicted series
    yc = detect_cycles(y.asfreq("1min"))
    pc = detect_cycles(p.asfreq("1min"))
    ym, pm = cycle_mask(y.asfreq("1min").index, yc), cycle_mask(p.asfreq("1min").index, pc)
    hit = sum(pm[r.start:r.end].any() for r in yc.itertuples())
    true_pred = sum(ym[r.start:r.end].any() for r in pc.itertuples())
    return {
        "MAE_W": round(float((p - y).abs().mean()), 2),
        "SAE": round(abs(p.sum() - y.sum()) / y.sum(), 3),
        "daily_energy_MAE_kWh": round(float(de.mean()), 3),
        "precision": round(prec, 3), "recall": round(rec, 3), "F1": round(f1, 3),
        "cycles_actual": len(yc), "cycles_predicted": len(pc),
        "cycle_recall": round(hit / len(yc), 3) if len(yc) else np.nan,
        "cycle_precision": round(true_pred / len(pc), 3) if len(pc) else np.nan,
    }


# ---------------------------------------------------------------- models
def hour_profile(frames: dict) -> pd.Series:
    """Mean washing-machine power per UK-local hour, over the training houses."""
    y = pd.concat([frames[h]["y"] for h in TRAIN])
    hour = y.index.tz_localize("UTC").tz_convert(TZ).hour
    return y.groupby(hour).mean()


def predict_profile(prof: pd.Series, index: pd.DatetimeIndex) -> np.ndarray:
    return prof.reindex(index.tz_localize("UTC").tz_convert(TZ).hour).to_numpy()


def fit_regressor(Xtr, ytr, Xva, yva):
    m = lgb.LGBMRegressor(objective="l2", n_estimators=MAX_ROUNDS, **LGB_COMMON)
    m.fit(Xtr, ytr, eval_X=Xva, eval_y=yva, eval_metric="l1",
          callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
    return m


def fit_two_part(Xtr, ytr, Xva, yva):
    clf = lgb.LGBMClassifier(objective="binary", n_estimators=MAX_ROUNDS, **LGB_COMMON)
    clf.fit(Xtr, ytr > ON_W, eval_X=Xva, eval_y=yva > ON_W, eval_metric="binary_logloss",
            callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
    on_tr, on_va = ytr > ON_W, yva > ON_W
    reg = lgb.LGBMRegressor(objective="l2", n_estimators=MAX_ROUNDS, **LGB_COMMON)
    reg.fit(Xtr[on_tr], ytr[on_tr], eval_X=Xva[on_va], eval_y=yva[on_va], eval_metric="l1",
            callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
    return clf, reg


def predict_two_part(models, X, tau):
    clf, reg = models
    p_on = clf.predict_proba(X)[:, 1]
    return np.where(p_on > tau, np.clip(reg.predict(X), 0, None), 0.0), p_on


def tune_tau(models, Xva, yva) -> float:
    """Cut-off on P(on) that maximises on/off F1 on the validation house."""
    clf, reg = models
    p_on = clf.predict_proba(Xva)[:, 1]
    power = np.clip(reg.predict(Xva), 0, None)
    grid = np.r_[np.arange(0.02, 0.1, 0.02), np.arange(0.1, 0.95, 0.05)]
    best = max(grid,
               key=lambda t: metrics(yva, np.where(p_on > t, power, 0.0))["F1"])
    return round(float(best), 2)


# ---------------------------------------------------------------- figures
def _window_with_most_cycles(y: pd.Series, days: int = 3) -> pd.Timestamp:
    """Start (midnight UTC) of the `days`-day window with the most true on-minutes and no gaps."""
    full = y.asfreq("1min")
    on_per_day = (full > ON_W).groupby(full.index.floor("D")).sum()
    complete = full.notna().groupby(full.index.floor("D")).mean() > 0.99
    score = on_per_day.where(complete).rolling(days).sum().dropna()
    return score.idxmax() - pd.Timedelta(days=days - 1)


def fig_actual_vs_pred(test_pred: dict) -> None:
    fig, axes = plt.subplots(4, 1, figsize=(13, 10), sharex=False,
                             gridspec_kw={"height_ratios": [1, 1.3, 1, 1.3]})
    for i, h in enumerate(TEST):
        d = test_pred[h]
        s = _window_with_most_cycles(d["y"])
        w = d.asfreq("1min")[s:s + pd.Timedelta(days=3) - pd.Timedelta(minutes=1)]
        t = w.index.tz_localize("UTC").tz_convert(TZ)
        ax_a, ax_w = axes[2 * i], axes[2 * i + 1]
        ax_a.plot(t, w["agg"], color=C_AGG, lw=0.8)
        ax_a.set_ylabel("Aggregate (W)")
        ax_a.set_title(f"Test house {h}: aggregate input (top) and washing machine (bottom), "
                       f"{t[0]:%d %b %Y} + 3 days, UK local time")
        ax_w.plot(t, w["y"], color=C_WM, label="Actual (sub-meter)")
        ax_w.plot(t, w["pred"], color=C_PRED, label="Model prediction")
        ax_w.plot(t, w["profile"], color=C_BASE, ls="--", lw=1, label="Hour-of-day profile baseline")
        ax_w.set_ylabel("Washing machine (W)")
        ax_w.legend(loc="upper right", frameon=False, ncol=3)
        for ax in (ax_a, ax_w):
            ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%a %H:%M", tz=t.tz))
    fig.tight_layout()
    fig.savefig(FIG / "model_actual_vs_predicted.png", dpi=130)
    plt.close(fig)

    # daily energy, both test houses
    fig, ax = plt.subplots(figsize=(5.5, 5))
    for h, mk in zip(TEST, ["o", "s"]):
        d = test_pred[h]
        day = d.index.floor("D")
        cov = d["y"].groupby(day).size() / 1440
        e = d[["y", "pred"]].groupby(day).sum().div(60_000)[cov > 0.9]
        ax.scatter(e["y"], e["pred"], s=16, alpha=0.6, marker=mk,
                   color=C_WM if h == TEST[0] else C_AGG, label=f"House {h} (days >= 90 % data)")
    lim = ax.get_xlim()[1]
    ax.plot([0, lim], [0, lim], color=MUTED, ls="--", lw=1)
    ax.set_xlabel("Actual washing-machine energy (kWh/day)")
    ax.set_ylabel("Predicted (kWh/day)")
    ax.set_title("Daily energy on test houses")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "model_daily_energy_scatter.png", dpi=130)
    plt.close(fig)


def fig_failures(test_pred: dict) -> list:
    """(a) the worst false alarm and (b) the worst missed cycle on the test houses."""
    fa, miss = [], []
    for h in TEST:
        d = test_pred[h].asfreq("1min")
        for r in detect_cycles(d["pred"].fillna(0)).itertuples():   # predicted cycles
            actual = d["y"][r.start:r.end]
            if actual.notna().all() and (actual <= ON_W).all():
                fa.append((r.energy_kwh, h, r.start, r.end))
        for r in detect_cycles(d["y"]).itertuples():                 # true cycles
            pe = d["pred"][r.start:r.end].fillna(0).sum() / 60_000
            miss.append((r.energy_kwh - pe, h, r.start, r.end))
    cases = [("False alarm: predicted cycle while the washing machine was off", max(fa)),
             ("Missed cycle: largest under-estimated true cycle", max(miss))]
    fig, axes = plt.subplots(2, 1, figsize=(12, 7))
    out = []
    for ax, (title, (val, h, s, e)) in zip(axes, cases):
        d = test_pred[h].asfreq("1min")[s - pd.Timedelta(hours=2):e + pd.Timedelta(hours=2)]
        t = d.index.tz_localize("UTC").tz_convert(TZ)
        ax.plot(t, d["agg"], color=C_AGG, lw=0.9, label="Aggregate (input)")
        ax.plot(t, d["y"], color=C_WM, label="Washing machine actual")
        ax.plot(t, d["pred"], color=C_PRED, label="Prediction")
        ax.set_title(f"{title} - house {h}, {t[0]:%a %d %b %Y}")
        ax.set_ylabel("Power (W)")
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%H:%M", tz=t.tz))
        ax.legend(loc="upper right", frameon=False, ncol=3)
        out.append({"case": title, "house": h, "start_utc": s, "end_utc": e, "kwh": round(val, 2)})
    fig.tight_layout()
    fig.savefig(FIG / "model_failure_cases.png", dpi=130)
    plt.close(fig)
    return out


# ---------------------------------------------------------------- main
def main() -> None:
    np.random.seed(SEED)
    FIG.mkdir(parents=True, exist_ok=True)
    val_rows, fitted = [], {}

    for tf in [True, False]:
        t0 = time.time()
        frames = build(tf)
        Xtr, ytr = split(frames, TRAIN)
        Xva, yva = split(frames, VAL)
        tag = "with time" if tf else "no time"
        print(f"[{tag}] features: train {Xtr.shape}, val {Xva.shape} ({time.time() - t0:.0f}s)", flush=True)

        if tf:  # baselines do not depend on the feature set
            prof = hour_profile(frames)
            val_rows.append({"model": "always-off", **metrics(yva, np.zeros(len(yva)))})
            val_rows.append({"model": "hour-of-day profile", **metrics(yva, predict_profile(prof, yva.index))})

        t0 = time.time()
        reg = fit_regressor(Xtr, ytr, Xva, yva)
        p = np.clip(reg.predict(Xva), 0, None)
        val_rows.append({"model": f"regressor ({tag})", "rounds": reg.best_iteration_, **metrics(yva, p)})
        print(f"  regressor: {time.time() - t0:.0f}s, rounds {reg.best_iteration_}", flush=True)

        t0 = time.time()
        tp = fit_two_part(Xtr, ytr, Xva, yva)
        tau = tune_tau(tp, Xva, yva)
        p, _ = predict_two_part(tp, Xva, tau)
        val_rows.append({"model": f"two-part ({tag})", "tau": tau,
                         "rounds": f"{tp[0].best_iteration_}/{tp[1].best_iteration_}", **metrics(yva, p)})
        print(f"  two-part: {time.time() - t0:.0f}s, tau {tau}", flush=True)
        fitted[tf] = (frames, reg, tp, tau)

    val = pd.DataFrame(val_rows).set_index("model")
    val.to_csv(REPORTS / "model_validation.csv")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print("\nVALIDATION (house 2)\n", val)

    # Model choice, on validation only: among learned models whose F1 beats both
    # baselines, the lowest daily-energy error (MAE alone always favours always-off,
    # and F1 alone ignores how much energy is predicted). See RESULTS.md 2.4.
    base_f1 = val.loc[["always-off", "hour-of-day profile"], "F1"].max()
    learned = val[val.index.str.startswith(("regressor", "two-part")) & (val["F1"] > base_f1)]
    choice = learned["daily_energy_MAE_kWh"].idxmin()
    print(f"\nchosen on validation: {choice}")

    def predict(name, X):
        frames_, reg_, tp_, tau_ = fitted["with time" in name]
        if name.startswith("two-part"):
            return predict_two_part(tp_, X, tau_)[0]
        return np.clip(reg_.predict(X), 0, None)

    # -------- test: every candidate is reported; the choice above was fixed beforehand
    candidates = [m for m in val.index if m.startswith(("regressor", "two-part"))]
    rows, test_pred, pooled = [], {}, {}
    for h in TEST:
        X, y = {}, None
        for tf in [True, False]:
            X[tf], y = split(fitted[tf][0], [h])  # same rows and target for both feature sets
        preds = {"always-off": np.zeros(len(y)),
                 "hour-of-day profile": predict_profile(prof, y.index)}
        for name in candidates:
            preds[name] = predict(name, X["with time" in name])
        for name, p in preds.items():
            label = f"{name} [chosen]" if name == choice else name
            rows.append({"house": h, "model": label, **metrics(y, p)})
            pooled.setdefault(label, []).append(pd.DataFrame({"y": y, "p": p}))
        test_pred[h] = pd.DataFrame({"agg": X[True]["agg"], "y": y, "pred": preds[choice],
                                     "profile": preds["hour-of-day profile"]})
    # pooled over both test houses (MAE, P/R/F1 over all minutes; SAE on total energy)
    for name, parts in pooled.items():
        allp = pd.concat(parts)
        p = allp["p"].to_numpy()
        on, pon = allp["y"] > ON_W, p > ON_W
        tp_ = (on & pon).sum()
        prec = tp_ / pon.sum() if pon.sum() else 0.0
        rec = tp_ / on.sum()
        rows.append({"house": "8+15", "model": name,
                     "MAE_W": round(float(np.abs(p - allp["y"]).mean()), 2),
                     "SAE": round(abs(p.sum() - allp["y"].sum()) / allp["y"].sum(), 3),
                     "precision": round(prec, 3), "recall": round(rec, 3),
                     "F1": round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0})
    test = pd.DataFrame(rows)
    test.to_csv(REPORTS / "model_test_metrics.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print("\nTEST (houses 8, 15)\n", test.to_string(index=False))

    _, reg, tp, _ = fitted["with time" in choice]
    imp_model = tp[0] if choice.startswith("two-part") else reg
    imp = pd.Series(imp_model.booster_.feature_importance("gain"), index=imp_model.feature_name_)
    imp = (100 * imp / imp.sum()).sort_values(ascending=False).round(1)
    imp.to_csv(REPORTS / "model_feature_importance.csv", header=["gain_%"])
    print("\ntop features (gain %):", imp.head(10).to_dict())

    pd.concat(test_pred, names=["house"]).to_csv(PROCESSED_DIR / "test_predictions.csv", float_format="%.1f")
    fig_actual_vs_pred(test_pred)
    print("\nfailure cases:", fig_failures(test_pred))
    print("wrote reports/model_*.csv and reports/figures/model_*.png")


if __name__ == "__main__":
    main()
