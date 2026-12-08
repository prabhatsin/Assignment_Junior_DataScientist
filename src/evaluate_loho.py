"""Leave-one-house-out (LOHO) evaluation of the chosen model.

The main evaluation (src/train_model.py) tests on only two houses. Here each of
the 8 houses is held out in turn and the chosen model (LightGBM regressor, no
time features) is trained on the other 7, giving 8 unseen-house results and
their spread. The number of boosting rounds is fixed at the value chosen on
the validation house in train_model.py, so no fold uses its held-out house for
early stopping or any other choice.

Usage:
    .venv/bin/python src/evaluate_loho.py
"""

import time

import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from features import TZ
from refit import WM_CHANNEL
from train_model import (C_AGG, C_BASE, C_WM, FIG, LGB_COMMON, REPORTS,
                         build, metrics, split)

HOUSES = list(WM_CHANNEL)
N_ROUNDS = 260  # best iteration of "regressor (no time)" on validation house 2 (reports/model_validation.csv)
KEY = ["MAE_W", "SAE", "daily_energy_MAE_kWh", "precision", "recall", "F1",
       "cycle_recall", "cycle_precision"]


def hour_profile(frames: dict, houses: list) -> pd.Series:
    y = pd.concat([frames[h]["y"] for h in houses])
    return y.groupby(y.index.tz_localize("UTC").tz_convert(TZ).hour).mean()


def main() -> None:
    t0 = time.time()
    frames = build(time_features=False)
    print(f"features built for {len(frames)} houses ({time.time() - t0:.0f}s)", flush=True)

    rows = []
    for h in HOUSES:
        t0 = time.time()
        train = [x for x in HOUSES if x != h]
        Xtr, ytr = split(frames, train)
        X, y = split(frames, [h])
        model = lgb.LGBMRegressor(objective="l2", n_estimators=N_ROUNDS, **LGB_COMMON).fit(Xtr, ytr)
        prof = hour_profile(frames, train)
        preds = {
            "always-off": np.zeros(len(y)),
            "hour-of-day profile": prof.reindex(y.index.tz_localize("UTC").tz_convert(TZ).hour).to_numpy(),
            "model": np.clip(model.predict(X), 0, None),
        }
        for name, p in preds.items():
            rows.append({"held_out_house": h, "model": name, **metrics(y, p)})
        m = rows[-1]
        print(f"house {h}: F1 {m['F1']:.2f}, daily energy MAE {m['daily_energy_MAE_kWh']:.3f} kWh "
              f"(always-off {rows[-3]['daily_energy_MAE_kWh']:.3f}), {time.time() - t0:.0f}s", flush=True)
        del Xtr, ytr

    res = pd.DataFrame(rows)
    res.to_csv(REPORTS / "loho_metrics.csv", index=False)

    summary = res.groupby("model")[KEY].agg(["mean", "median", "min", "max"]).round(3)
    summary = summary.reindex(["always-off", "hour-of-day profile", "model"])
    summary.to_csv(REPORTS / "loho_summary.csv")
    wide = res.pivot(index="held_out_house", columns="model", values="daily_energy_MAE_kWh")
    wins_off = int((wide["model"] < wide["always-off"]).sum())
    wins_prof = int((wide["model"] < wide["hour-of-day profile"]).sum())
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print("\nPER HOUSE\n", res.to_string(index=False))
        print("\nSUMMARY ACROSS HOUSES\n", summary.T)
    print(f"\nmodel has lower daily-energy error than always-off in {wins_off}/{len(HOUSES)} houses, "
          f"than the hour profile in {wins_prof}/{len(HOUSES)}")

    # figure: per-house daily energy error and F1
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    x = np.arange(len(HOUSES))
    for ax, col, label in [(axes[0], "daily_energy_MAE_kWh", "Daily energy error (kWh/day, lower is better)"),
                           (axes[1], "F1", "On/off F1 at 20 W (higher is better)")]:
        for k, (name, color, mk) in enumerate([("always-off", C_BASE, "s"),
                                               ("hour-of-day profile", C_AGG, "^"),
                                               ("model", C_WM, "o")]):
            v = res[res["model"] == name].set_index("held_out_house").loc[HOUSES, col]
            ax.scatter(x + (k - 1) * 0.18, v, color=color, marker=mk, s=40, label=name, zorder=3)
        ax.set_xticks(x, [str(h) for h in HOUSES])
        ax.set_xlabel("Held-out house")
        ax.set_title(label)
    axes[0].legend(frameon=False, loc="upper left")
    fig.suptitle("Leave-one-house-out: each house predicted by a model trained on the other 7", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "loho_per_house.png", dpi=130)
    plt.close(fig)
    print("wrote reports/loho_metrics.csv, reports/loho_summary.csv, reports/figures/loho_per_house.png")


if __name__ == "__main__":
    main()
