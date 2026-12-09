# REFIT Data Cleaning and Washing-Machine Disaggregation

Take-home assignment (Junior Data Scientist, Flock Energy). A reproducible
pipeline that:

1. **cleans raw REFIT House 1** to 1-minute resolution;
2. **explores washing-machine use** in 8 households of the official cleaned
   REFIT data;
3. **estimates washing-machine power from the household aggregate** with a
   model evaluated on houses it never saw.

| Document | Content |
|---|---|
| [DATA.md](DATA.md) | Dataset facts, raw-data quality findings, cleaning steps, gap/outlier decisions, remaining concerns |
| [RESULTS.md](RESULTS.md) | Washing-machine EDA, model, validation, test results, failure analysis |
| [Recommendation.md](Recommendation.md) | One-page utility-facing summary, including the Section 4 answers |
| [INSTRUCTIONS.md](INSTRUCTIONS.md) | Per-phase log: what was done, commands, outputs, commits |

## What was built

| Step | Script | Output |
|---|---|---|
| Download + extract REFIT | `src/download_data.py` | `data/raw/` |
| Coverage of all files | `src/data_coverage.py` | `reports/data_coverage.csv` |
| Raw House 1 inspection + cleaning | `src/clean_raw_house1.py` | `data/clean/house1_raw_cleaned_1min.csv`, `reports/house1_quality_summary.csv`, before/after figures |
| Washing-machine EDA (8 houses) | `src/wm_eda.py` (+ `src/refit.py`) | `data/processed/house{N}_1min.csv`, `reports/wm_*.csv`, 4 figures |
| Disaggregation model | `src/train_model.py` (+ `src/features.py`) | `reports/model_*.csv`, 3 figures |
| Leave-one-house-out check (8 folds) | `src/evaluate_loho.py` | `reports/loho_*.csv`, 1 figure |
| Derived numbers quoted in RESULTS.md, recomputed from saved outputs (no retraining) and checked against the text | `src/derived_stats.py` | `reports/derived_*.csv` |

All figures are in [`reports/figures/`](reports/figures/).

## Setup and run

Tested with Python 3.12 on Linux. Needs ~15 GB of disk space for the
extracted data and ~5 GB of RAM for model training.

```sh
git clone https://github.com/prabhatsin/Assignment_Junior_DataScientist.git
cd Assignment_Junior_DataScientist
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Data.** The two REFIT archives return HTTP 403 to scripted downloads.
1. Download them in a browser and save them as:
   - `data/raw/REFIT_RAW_081116.7z`, from
     https://pureportal.strath.ac.uk/files/62090177/REFIT_RAW_081116.7z
   - `data/raw/CLEAN_REFIT_081116.7z`, from
     https://pureportal.strath.ac.uk/files/62090184/CLEAN_REFIT_081116.7z
2. Then run:

```sh
.venv/bin/python src/download_data.py     # fetches the readme, extracts both archives (~6 min)
.venv/bin/python src/data_coverage.py     # ~2.5 min
.venv/bin/python src/clean_raw_house1.py  # section 1, ~1 min
.venv/bin/python src/wm_eda.py            # section 2, ~1.5 min
.venv/bin/python src/train_model.py       # section 3, ~13-17 min
.venv/bin/python src/evaluate_loho.py     # leave-one-house-out check, ~24 min
.venv/bin/python src/derived_stats.py     # derived numbers + RESULTS.md check, ~15 s
```

Or run everything in one go (it also creates `.venv` if it is missing):

```sh
./run_all.sh      # ~50 min end to end on 4 cores
```

Each step is explained in [INSTRUCTIONS.md](INSTRUCTIONS.md).

**Reproducibility check.**
- `run_all.sh` was run from a fresh clone of this repository, with a new
  venv and only the two archives added.
- Every report table and figure it regenerated (Phases 1-4) was
  byte-identical to the committed versions.
- The leave-one-house-out step was added to `run_all.sh` afterwards. It was
  run on its own, not yet as part of a fresh-clone run.
- Seeds are fixed, LightGBM runs in deterministic mode, and all paths are
  relative.

## Data used

- **Raw REFIT, House 1** (`RAW_House1_Part1/Part2.csv`): 2013-10-09 to
  2015-07-10, used for cleaning (section 1).
- **Official cleaned REFIT, Houses 2, 3, 5, 7, 8, 9, 10, 15:** the full
  period of each house (Sep-Dec 2013 to May-Jul 2015), used for the EDA and
  the model.
- **Units and sampling:** active power in watts. Logged roughly every 6-8 s,
  but only on load change, and the sensors are not synchronised. Everything
  is resampled to 1-minute means.
- **Licence:** CC BY 4.0. Dataset paper: Murray, Stankovic & Stankovic (2017),
  *Scientific Data* 4, 160122.

## Assumptions

- Appliance channels hold the appliance named in the readme. The readme warns
  that occupants may have moved monitors, and some House 1 readings suggest
  they did.
- Raw timestamps are UK local wall-clock time (shown from the data in DATA.md
  §2). All outputs use UTC. Usage patterns are reported in UK local time.
- A whole-home reading repeated to the watt for 10 or more minutes is a
  forward-filled sensor drop-out, not real consumption.
- Gaps of up to 5 minutes mean the value didn't change, since REFIT logs only
  on change. Longer gaps are real outages.
- The washing machine is "on" above 20 W.

## Preprocessing decisions

**Raw House 1** (DATA.md §3):
1. Stable sort by timestamp.
2. Use Part1 for the 95-day Part1/Part2 overlap, because Part2's clock is
   5-7 minutes off on about 1 day in 5.
3. Convert UK local time to UTC, dropping the ambiguous hour when the clocks
   go back.
4. De-duplicate: one row per second, keeping the last non-missing value of
   each column.
5. Mark readings as missing when the aggregate is at or below 0 W or above
   23 kW, or an appliance is above 4 kW. These are physical limits: a 100 A
   supply and a 13 A plug.
6. Average to 1 minute.
7. Fill gaps of up to 5 minutes; flag longer outages instead of filling them.
8. The result was checked against the official cleaned House 1: correlation
   0.998-0.999.

**Official cleaned data** (RESULTS.md §1.2):
1. Move summer-2015 timestamps back 1 hour. The cleaned files never applied
   the 2015 daylight-saving correction; all 19 houses have the clocks-forward
   gap.
2. Mark stuck, forward-filled values as missing. They affect 1-15 % of
   minutes per house; without this, "washes" lasting 2 days appeared.
3. Average to 1 minute.
4. Fill gaps of up to 5 minutes.

**Wash (cycle) rule:** power above 20 W, pauses shorter than 10 minutes
joined, lasting at least 20 minutes. Each threshold was read off the data's
distributions.

## Validation design

- **Split by household:**
  - train on Houses 3, 5, 7, 9, 10;
  - tune on House 2 (early stopping, on/off cut-off, model choice);
  - test on Houses 8 and 15, used once at the end.
- **Why this avoids leakage:** features use windows of up to ±2 hours (±12 h
  for the daily baseline). A random minute-level split would put almost
  identical overlapping windows in both training and test. With a split by
  house, no test house contributes any reading to training.
- **Baselines:** always-off, and an hour-of-day mean profile from the
  training houses.
- **Metrics:**
  - MAE (W);
  - total-energy error (SAE);
  - daily energy error (kWh/day), which is the selection metric;
  - on/off precision, recall and F1 at 20 W;
  - cycle-level recall and precision.
- **Model selection was changed once.** It went from best F1 to lowest daily
  energy error, using validation numbers only. The change was made after test
  numbers had been seen, so every candidate's test result is reported
  (RESULTS.md §2.4).

**Headline result** (test houses):

| House | Daily energy error, model / always-off | On/off F1 |
|---|---|---|
| 8 | 0.45 / 0.68 kWh/day | 0.33 |
| 15 | 0.22 / 0.38 kWh/day | 0.74 |

- Pooled F1 is 0.42, against 0.05 for the hour-of-day profile.
- Always-off still wins minute-level MAE, because the machine is off 95 % of
  the time.

**Leave-one-house-out check** (RESULTS.md §2.8): each of the 8 houses is
held out in turn, and the model is trained on the other 7.
- **Daily energy:** the model has the lowest daily energy error in **8/8**
  houses. Mean 0.33 kWh/day, against 0.56 for always-off and 0.53 for the
  hour profile, about 40 % lower.
- **On/off detection:** mean F1 0.45 (range 0.31-0.76).
- **Main weakness:** in 7 of 8 houses it predicts 2-6× more washes than
  actually happened.

## Trade-offs

- **Gradient-boosted trees on hand-made window features, not a neural
  network.** Fast on 4 CPU cores, easy to inspect and good enough to compare
  against baselines. A Seq2Point CNN might learn better signatures but is
  harder to train and validate in the time available.
- **One train/validation/test split for model choice.** Simpler and cheaper.
  A leave-one-house-out check over the 8 houses was added afterwards, so the
  result does not rest on two test houses only. The model choice itself was
  still made on one validation house.
- **8 of 19 available houses.** This kept run times short; more training
  houses would probably help most.
- **Squared-error loss.** Best energy totals and F1 on validation, but it
  under-predicts heating peaks. Absolute-error and Huber losses lowered MAE,
  but they mostly predicted "off" and missed washes.
- **Dropping instead of repairing** the clocks-back hour, the stuck values
  and long gaps. Honest, but it removes data.
- **CSV instead of Parquet.** One dependency fewer; slower I/O.

## AI tools used

This project was built with **Claude Code** (Anthropic's coding agent,
running in the terminal), working phase by phase under my direction.

- **What it did:**
  - wrote the scripts and ran them;
  - inspected intermediate outputs and figures;
  - drafted the Markdown documents;
  - made the commits.
- **How it was checked:**
  - Every number in the documents comes from script output.
  - Dataset facts were checked against the official readme and the data,
    not taken from the model's memory.
- **Choices it got wrong at first and corrected:**
  - preferring Part2 in the raw overlap, until a comparison with the official
    data showed Part2's clock drift;
  - picking cycle thresholds before the forward-filled outages were found;
  - selecting the model on F1 alone.
- **What I reviewed:** I set the phases and rules, and reviewed the outputs
  at the end of each phase.

## Possible improvements

1. **Train on all 19 houses with a washing machine,** and repeat the
   leave-one-house-out check (done for the 8 houses) on all of them.
2. **Add features describing the heating block:** its length, flatness and
   the low-power tail that follows. These would separate a washing machine
   from showers and ovens, the main source of false alarms.
3. **Fix the under-estimated heating power,** for example with a better
   trained two-part model or a different loss.
4. **Compare with a small Seq2Point CNN** on the same split.
5. **Re-derive the cycle thresholds on the training houses only,** and test
   how sensitive the results are to 20 W / 10 min / 20 min.
6. **Repair the clocks-back hour in raw Part1** using file order, instead of
   dropping it.
7. **Store the processed data as Parquet** and cache features to speed up
   re-runs.
