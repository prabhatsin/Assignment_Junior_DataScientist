# INSTRUCTIONS

Running log of the project, one section per phase: what was done and why,
files touched, exact commands to re-run, where outputs go, key findings and
commit hashes. All commands are run from the repository root.

---

## Setup

### 1. Clone

```sh
git clone https://github.com/prabhatsin/Assignment_Junior_DataScientist.git
cd Assignment_Junior_DataScientist
```

### 2. Create the virtual environment and install dependencies

Developed and tested with Python 3.12.3.

```sh
python3 -m venv .venv
source .venv/bin/activate          # zsh / bash
pip install --upgrade pip
pip install -r requirements.txt
```

All scripts below are invoked with `.venv/bin/python` so they work even
without activating the venv.

### 3. Create the (git-ignored) data folders and add the archives

```sh
mkdir -p data/raw data/clean data/processed
```

The two REFIT archives must be downloaded in a browser (the server returns
HTTP 403 to scripts) and saved as `data/raw/REFIT_RAW_081116.7z` and
`data/raw/CLEAN_REFIT_081116.7z`. URLs are in the README and the Phase 1
section below. About 15 GB of free disk space is needed for extraction.

### 4. How to run each phase

| Phase | What it does | Command |
|---|---|---|
| 1 | Download readme + extract REFIT raw and cleaned archives (~6 min) | `.venv/bin/python src/download_data.py` |
| 1 | Measure date coverage + file layout (~2.5 min) | `.venv/bin/python src/data_coverage.py` |
| 2 | Inspect + clean raw House 1 (~1 min) | `.venv/bin/python src/clean_raw_house1.py` |
| 3 | Washing-machine EDA, 8 houses (~1.5 min; first run also builds `data/processed/`) | `.venv/bin/python src/wm_eda.py` |
| 4 | Disaggregation model + evaluation (~13-17 min on 4 cores, ~5 GB RAM) | `.venv/bin/python src/train_model.py` |
| 7 | Leave-one-house-out check of the chosen model, 8 folds (~24 min) | `.venv/bin/python src/evaluate_loho.py` |
| 7b | Recompute derived RESULTS.md numbers from saved outputs and check them against the text (~15 s) | `.venv/bin/python src/derived_stats.py` |
| All | End-to-end run of all the above (creates `.venv` if missing; ~26 min measured for Phases 1-4, ~50 min with Phase 7) | `./run_all.sh` |

---

## Phase 0 - Setup

**What and why.** Created the project skeleton so later phases have a fixed,
reproducible place for code, data and outputs.

- `python3 -m venv .venv` gives an isolated interpreter; every command uses
  `.venv/bin/python`.
- Installed only the packages used directly: pandas, numpy (data handling),
  matplotlib (figures), lightgbm (model), scikit-learn (required by
  LightGBM's scikit-learn-style `LGBMRegressor`/`LGBMClassifier` interface),
  py7zr (extract `.7z` archives from Python), requests (downloads).
  `jupyter` was also installed at first for optional notebooks, but it was
  removed from `requirements.txt` later because no code or notebook uses it.
- `requirements.txt` pins exactly those packages. It is hand-written, not
  produced by `pip freeze`, so it does not lock transitive dependencies.
- `.gitignore` keeps data (`data/`, `*.7z`, CSVs), the venv, caches,
  notebook checkpoints and the assignment PDF out of the public repo.
  `reports/figures/` is committed on purpose.

**Files created.**
`.gitignore`, `requirements.txt`, `README.md` (skeleton), `INSTRUCTIONS.md`,
`src/.gitkeep`, `notebooks/.gitkeep`, `reports/figures/.gitkeep`.
`data/raw`, `data/clean`, `data/processed` exist locally but are git-ignored.

**Re-run.** Steps 2-3 of Setup above.

**Outputs.** `.venv/` (local only).

**Key findings.**
- Python 3.12.3; pinned versions: pandas 3.1.2, numpy 2.5.5,
  matplotlib 3.11.2, scikit-learn 1.9.1, lightgbm 4.7.0, py7zr 1.1.4,
  requests 2.34.2 (jupyter 1.1.1 was listed at first and later removed as unused).
- The GitHub remote was empty, so this is the first commit on `main`.

**Commits.** `303103b` (setup), plus a follow-up docs commit recording this hash.

---

## Phase 1 - Data acquisition

**What and why.**
- `src/download_data.py` fetches the three files listed in the assignment
  brief into `data/raw/` and extracts the two `.7z` archives with py7zr,
  falling back to the `7z` CLI if needed (it was not needed: py7zr extracted
  both in 5.5 min).
- It is idempotent: it skips files already present and archives already
  extracted.
- `src/data_coverage.py` scans every extracted csv, reading only the Unix
  timestamp column in chunks, to measure row counts, first/last timestamps
  and out-of-order rows, and to record each header. This gives date coverage
  from the data rather than from the readme.
- Readme facts and measured findings are in `DATA.md` section 1.

**Manual download step.** The two archive URLs return **HTTP 403** to
scripted requests (the readme URL works). The script does not try to get
around this; it prints the URL and the expected file name.
1. Download each archive in a web browser.
2. Save it to `data/raw/` under exactly that name:
   - `data/raw/REFIT_RAW_081116.7z` (698 MB)
   - `data/raw/CLEAN_REFIT_081116.7z` (514 MB)
3. Re-run the script; it will only extract.

Extraction needs about 15 GB of free disk space.

**Files created/changed.** `src/download_data.py`, `src/data_coverage.py`,
`reports/data_coverage.csv`, `DATA.md`, `INSTRUCTIONS.md`.

**Re-run.**

```sh
.venv/bin/python src/download_data.py    # download (readme) + extract (~6 min)
.venv/bin/python src/data_coverage.py    # coverage table (~2 min)
```

**Outputs.**
- `data/raw/CLEAN_READ_ME_081116.txt`
- `data/raw/refit_raw/` (40 csv, 8.3 GB)
- `data/raw/refit_clean/` (20 csv, 6.9 GB)
- `reports/data_coverage.csv` (committed; small)

All of `data/` is git-ignored.

**Key findings.**
- 20 houses (1-21, no 14), each with an aggregate plus 9 appliance channels,
  active power in W. Logged roughly every 6-8 s, but only on load change and
  not synchronised. 19/20 houses list a washing-machine channel (not House 12);
  House 4 has two.
- Coverage runs from Sep 2013 - Mar 2014 (start, varies by house) to
  May - Jul 2015, not "2013 - 2014" as the readme says.
- Raw data is split into Part1 and Part2, which **overlap by ~95 days**
  (2014-06-27 to ~2014-10-01). Raw files have no `Issues` column.
- Raw Part1 timestamps are **1 h ahead** of the cleaned set for houses
  starting in British Summer Time (Houses 1-5, 11), consistent with the
  cleaned set's DST correction. Raw Part1 also has a few out-of-order rows.

**Commits.** `50b8f43` (download script + readme notes), `7853a16` (docs),
`19b450d` (coverage scan + measured coverage in DATA.md).

---

## Phase 2 - Raw House 1 inspection and cleaning (assignment section 1)

**What and why.** `src/clean_raw_house1.py` inspects both raw House 1 files
and turns them into one clean 1-min table. Each step was chosen from what the
inspection found:
- sort;
- Part1/Part2 overlap rule;
- UK local time → UTC;
- de-duplicate (last non-missing value per second);
- invalid values → NaN;
- 1-min mean;
- fill gaps ≤ 5 min;
- flag longer outages.

The rules and their justification are in `DATA.md` §2-3. The result was
cross-checked against the official cleaned House 1, with correlation 0.998-0.999.

**Files created/changed.** `src/clean_raw_house1.py`,
`reports/house1_quality_summary.csv`,
`reports/figures/house1_before_after_overview.png`,
`reports/figures/house1_before_after_zoom.png`, `DATA.md` (§2-4),
`INSTRUCTIONS.md`.

**Re-run** (requires Phase 1 output):

```sh
.venv/bin/python src/clean_raw_house1.py    # ~1 min, ~3 GB RAM
```

**Outputs.**
- `data/clean/house1_raw_cleaned_1min.csv` (git-ignored, 920,031 rows)
- `reports/house1_quality_summary.csv`
- `reports/figures/house1_before_after_*.png`

**Key findings.**
- Raw timestamps are **UK local time**. This shows in a backwards jump when
  the clocks go back and a 1-h hole when they go forward. They are converted
  to UTC, dropping the ambiguous clocks-back hour.
- Part1 and Part2 overlap for 95 days, and Part2's clock is 5-7 min off on
  ~1 day in 5, so Part1 is used for the overlap. Part1 repeats readings
  heavily: 1.0 M duplicate timestamps, 0.88 M of them identical rows.
- Appliance readings > 4 kW (3.9 k readings) are power-of-two glitch codes,
  and the aggregate is capped at 24 kW. Both are set to NaN using physical
  limits: a 13 A plug and a 100 A supply.
- After cleaning, 13.2 % of minutes are aggregate outages (409 runs > 5 min,
  including a 41.6-day gap in Jan-Mar 2014). The official cleaned data
  appears 1 h off in summer 2015. This was handled in Phase 3.

**Commits.** `338f4c5` (pipeline, summary, figures), `e5f0710` (DATA.md),
plus this docs commit.

---

## Phase 3 - Washing-machine EDA (assignment section 2)

**What and why.**
- `src/refit.py` holds the shared loader and the cycle rule, so that Phase 4
  uses exactly the same data and on/off definition. The loader does four
  things:
  - fixes the cleaned set's summer-2015 timestamps (still UK local time,
    moved back 1 h);
  - resamples to 1-min;
  - sets stuck, forward-filled values to missing;
  - fills gaps of ≤ 5 min.
- `src/wm_eda.py` analyses 8 houses (2, 3, 5, 7, 8, 9, 10, 15) over their
  full periods:
  - availability and quality per house;
  - cycle detection;
  - hour-of-day and day-of-week patterns (UK local time);
  - a cross-house comparison of duration, peak power and energy.
- The cycle thresholds were chosen from the pooled distributions (see
  RESULTS.md §1.4).

**Files created/changed.** `src/refit.py`, `src/wm_eda.py`,
`reports/wm_house_summary.csv`, `reports/wm_cycles.csv`,
`reports/figures/wm_24h_trace.png`, `reports/figures/wm_detected_cycles.png`,
`reports/figures/wm_cross_house_comparison.png`,
`reports/figures/wm_usage_patterns.png`, `RESULTS.md` (§1), `DATA.md` (§4),
`INSTRUCTIONS.md`.

**Re-run** (requires Phase 1 output):

```sh
.venv/bin/python src/wm_eda.py                          # ~1.5 min
rm data/processed/house*_1min.csv                       # only to force a rebuild of the cache
```

**Outputs.**
- `data/processed/house{N}_1min.csv` (git-ignored, reused by Phase 4)
- `reports/wm_house_summary.csv`
- `reports/wm_cycles.csv`
- `reports/figures/wm_*.png`

**Key findings.**
- Cycle rule: power > 20 W, pauses < 10 min bridged, ≥ 20 min long. It
  detects 3,843 cycles, 3.5-11.3 per house per week.
- The official cleaned data has forward-filled outages that look like
  flat lines (up to 21 days). Without removing them, "cycles" of up to 2 days
  were detected. Missing data is 12-27 % of minutes per house.
- Peak power is a stable ~2 kW heating step in every house. Duration
  (median 41-120 min) and energy (0.28-0.82 kWh) vary widely between houses.
- Timing routines differ by house: most start between 07:00 and 11:00,
  House 10 at 19:00, House 8 at night (01:00-06:00), and Houses 5 and 9
  mostly at weekends.

**Commits.** `f02fafd` (EDA code, tables, figures), `345c28d` (RESULTS.md,
DATA.md), plus this docs commit.

---

## Phase 4 - Disaggregation model (assignment section 3)

**What and why.**
- **Goal:** estimate washing-machine power for each minute from the aggregate
  alone.
- **`src/features.py`** builds 55 window features of the aggregate, plus 3
  optional time features. They are Seq2Point-style centred windows plus
  one-sided "sustained load" windows, which capture the low-power tail after
  a heating block.
- **`src/train_model.py`:**
  - splits **by household:** train 3, 5, 7, 9, 10; validation 2; test 8, 15;
  - fits two baselines (always-off, hour-of-day profile);
  - fits a LightGBM regressor and a two-part LightGBM model, each with and
    without time features;
  - chooses one on validation (lowest daily-energy error among models whose
    F1 beats the baselines);
  - reports every candidate on the test houses;
  - draws the actual-vs-predicted, daily-energy and failure-case figures.
- Seed 42 and deterministic LightGBM.
- Papers used and the ideas adopted are in RESULTS.md §2.1.

**Files created/changed.** `src/features.py`, `src/train_model.py`,
`reports/model_validation.csv`, `reports/model_test_metrics.csv`,
`reports/model_feature_importance.csv`,
`reports/figures/model_actual_vs_predicted.png`,
`reports/figures/model_daily_energy_scatter.png`,
`reports/figures/model_failure_cases.png`, `RESULTS.md` (§2),
`INSTRUCTIONS.md`.

**Re-run** (requires Phase 3's `data/processed/` cache, or Phase 1 output):

```sh
.venv/bin/python src/train_model.py    # ~13-17 min on 4 cores, ~5 GB RAM
```

**Outputs.**
- `reports/model_*.csv`
- `reports/figures/model_*.png`
- `data/processed/test_predictions.csv` (git-ignored)

**Key findings.**
- **Chosen model:** the regressor without time features. Time features did
  not help on unseen houses, because routines differ by household.
- **On test it beats both baselines on daily energy error:**
  - House 8: 0.45 vs 0.68 kWh/day;
  - House 15: 0.22 vs 0.38 kWh/day.
- **On/off detection:** pooled F1 0.42, against 0.05 for the hour-of-day
  profile. Always-off still wins pooled MAE (23.4 vs 26.2 W), because the
  machine is off 95 % of the time.
- **Works well in House 15:** F1 0.74, with 82 % of cycles found and 78 % of
  predicted cycles real.
- **Many false alarms in House 8:** 1,926 predicted cycles against 356 real
  ones, because large unmetered heating loads look like a washing machine's
  heating block.
- **Heating power is under-estimated:** ~1-1.5 kW against 2.2 kW.
- **Selection-rule change:** the first run selected on F1 alone (the
  two-part model). It was changed to the daily-energy rule using validation
  numbers only, but after test numbers had been seen. Both results are
  reported.

**Commits.** `986a9ad` (model code, metrics, figures), `f737e9d`
(RESULTS.md §2), plus this docs commit.

---

## Phase 5 - Documentation (assignment section 4 + deliverables)

**What and why.**
- **`Recommendation.md`:** the one-page, utility-facing summary. It covers:
  - suitable uses and limits;
  - the opportunity: shift evening washing out of the 17:00-20:00 peak
    (18 % of washes start then, and the heating block is 78 % of a wash's
    energy), measured with a randomised trial on peak-window meter load;
  - limitations: overlapping signatures, missing data, household differences,
    UK → India;
  - what changes with 15/30-min data.
- **`README.md`:** completed with what was built, setup and run steps, data
  used, assumptions, preprocessing, validation design, trade-offs, AI tools
  used and possible improvements.
- Two numbers were computed fresh for the recommendation: the share of washes
  starting in the 17:00-20:00 peak (18.3 % pooled, 0.6-37.7 % per house) and
  the heating (> 1 kW) share of cycle energy (77.8 %). Both come from
  `reports/wm_cycles.csv` and the processed tables.

**Files created/changed.** `Recommendation.md`, `README.md`, `INSTRUCTIONS.md`.

**Re-run.** Documentation only; nothing to run.

**Outputs.** `Recommendation.md`, `README.md`.

**Key findings.**
- The model is fit for aggregate insight and targeting, not for billing or
  individual daily figures.
- The realistic opportunity is shifting load out of the peak, not saving
  energy: the washing machine is 3-7 % of household electricity.
- With 15/30-min data, wash-level detection is not realistic. Only
  statistical estimates over weeks or months, or across groups of homes,
  remain.

**Commits.** `36cc775` (Recommendation.md), `f72c728` (README.md), plus this docs commit.

---

## Phase 6 - Reproducibility check

**What and why.**
- **`run_all.sh`** runs every phase end to end:
  - creates `.venv` from `requirements.txt` if it is missing;
  - creates the data folders;
  - stops with a clear message if the two archives are missing;
  - runs the five scripts in order with timings;
  - stops at the first error (`set -euo pipefail`).
- **Test from scratch:**
  - a **fresh clone** of the GitHub repository in a temporary folder;
  - a **fresh venv** created by the script itself;
  - only the two `.7z` archives added (symlinked);
  - then `./run_all.sh` was run.

**Result of the fresh-clone run** (exit code 0, 25.6 min in total):

| Step | Time |
|---|---|
| Create venv + install requirements | 107 s |
| Download readme + extract archives | 333 s |
| Coverage scan | 154 s |
| Raw House 1 cleaning | 59 s |
| Washing-machine EDA (incl. building `data/processed/`) | 78 s |
| Disaggregation model | 806 s |

- `git status` in the fresh clone afterwards showed **no changes** to any
  committed file. Every regenerated table in `reports/` and every figure in
  `reports/figures/` was **byte-identical** to the committed version.
- The full pipeline is reproducible from a clean checkout, with fixed seeds,
  deterministic LightGBM and relative paths.

**Fixes made.**
- The run printed 6 LightGBM deprecation warnings (`eval_set` → `eval_X` /
  `eval_y`). The calls were updated, and `train_model.py` was re-run: no
  warnings, and every output file unchanged.
- **Final documentation pass:**
  - Setup now says where to put the archives and how much disk space is
    needed;
  - run times were corrected to the measured ones (the model takes
    13-17 min, not ~12);
  - the reason for scikit-learn is stated correctly: LightGBM's sklearn-style
    interface needs it, and the code does not import it directly.
- No other breaks were found.

**Files created/changed.** `run_all.sh`, `src/train_model.py` (LightGBM
argument names only), `README.md`, `INSTRUCTIONS.md`.

**Re-run.**

```sh
./run_all.sh     # needs data/raw/REFIT_RAW_081116.7z and data/raw/CLEAN_REFIT_081116.7z
```

**Outputs.** Same as Phases 1-4.

**Key findings.**
- The repository runs end to end from a clean clone with one command.
- The committed results are exactly reproducible.
- The one manual step left is the browser download of the two archives,
  because the data host blocks scripted downloads.

**Commits.** `85708e4` (run_all.sh), `d6a4f11` (LightGBM argument fix),
`83e5421` (README reproducibility note), `319568c` (final docs pass), plus this
docs commit.

---

## Phase 7 - Leave-one-house-out check (optional extra)

**What and why.**
- **The gap:** the Phase 4 test result rests on two houses (8 and 15).
- **What the script does:** `src/evaluate_loho.py` holds out each of the 8
  houses in turn and trains the chosen model (LightGBM regressor, no time
  features) on the other 7. It compares the model with the two baselines on
  the same metrics as Phase 4.
- **Leakage controls:**
  - boosting rounds are fixed at 260, the value chosen on validation House 2
    in Phase 4, so no fold uses its held-out house for any choice;
  - the hour-of-day profile is recomputed from each fold's training houses.
- `run_all.sh` now runs this step after Phase 4.
- A Seq2Point CNN comparison was considered but not done. It needs PyTorch
  and hours of CPU training, and the assignment does not assess model
  complexity. It stays under "Possible improvements".

**Files created/changed.** `src/evaluate_loho.py`, `run_all.sh`,
`reports/loho_metrics.csv`, `reports/loho_summary.csv`,
`reports/figures/loho_per_house.png`, `RESULTS.md` (§2.8),
`README.md`, `Recommendation.md`, `INSTRUCTIONS.md`.

**Re-run** (needs `data/processed/` from Phase 3):

```sh
.venv/bin/python src/evaluate_loho.py    # ~24 min on 4 cores
```

**Outputs.**
- `reports/loho_metrics.csv` (per house)
- `reports/loho_summary.csv` (mean, median, min and max across houses)
- `reports/figures/loho_per_house.png`

**Key findings.**
- **Daily energy:** the model has the lowest daily washing-machine energy
  error in **8 of 8** held-out houses. Mean 0.33 kWh/day, against 0.56 for
  always-off and 0.53 for the hour profile, about 40 % lower.
- **On/off detection:** mean F1 0.45 (0.31-0.76). It finds 78-100 % of real
  cycles, but in 7 of 8 houses it predicts 2-6× too many. False alarms are
  the general weakness; House 15 is the exception.
- **MAE:** minute-level MAE is worse than always-off in 6 of 8 houses (a tie
  in House 7, a win in House 15). This is the same trade-off as in Phase 4.
- **The two Phase 4 test houses** turn out to be the best (House 15) and the
  worst on daily energy (House 8) of the 8. The typical house lies in between.

**Commits.** `85fbdaa` (LOHO script, outputs, run_all.sh), `de053a6` (docs),
plus this docs commit.

---

## Phase 7b - Derived statistics, traceable and checked

**What and why.**
- **The problem:** several numbers in RESULTS.md and Recommendation.md were
  first computed ad hoc:
  - the §1.4 gap-length and duration tables;
  - the 17:00-19:59 evening-start share;
  - the heating share of wash energy;
  - the pooled 8+15 daily-energy and cycle values in §2.5.
- **The fix:** `src/derived_stats.py` recomputes them **from saved outputs
  only** (`data/processed/` tables, `reports/wm_cycles.csv`,
  `reports/model_test_metrics.csv`, and `test_predictions.csv` to count
  test days). There is no retraining.
- **What it writes:** `reports/derived_*.csv`.
- **The check:** it compares every value with the text of RESULTS.md (17
  checks) and exits with an error if any no longer matches, so documentation
  drift is caught by `run_all.sh`.
- **Pooled 2.5 cycle counts:**
  - recovered from the per-house rates in `model_test_metrics.csv`, which
    are stored to 3 decimals;
  - when two counts are consistent with the stored rate, the script keeps the
    range;
  - for the chosen model this happens once: in House 8, 346 or 347 of the
    1,926 predicted cycles are real, so the pooled 8+15 count is 546 or 547 of
    2,182, and the pooled precision rounds to 0.25 either way;
  - the two with-time models, which are only in the CSV and not in the
    RESULTS table, have a similar one-count range (pooled 565-566 and
    570-571).

**Files created/changed.** `src/derived_stats.py`,
`reports/derived_cycle_rule_tables.csv`, `reports/derived_evening_share.csv`,
`reports/derived_heating_share.csv`, `reports/derived_pooled_test.csv`,
`run_all.sh` (new last step), `README.md`, `INSTRUCTIONS.md`.

**Re-run** (needs Phase 3 and Phase 4 outputs):

```sh
.venv/bin/python src/derived_stats.py    # ~15 s
```

**Outputs.** `reports/derived_*.csv`, plus a PASS/FAIL list printed to
the console.

**Key findings.**
- All 17 checks pass: every recomputed value matches RESULTS.md.
- A deliberate one-digit change to RESULTS.md made the script report FAIL and
  exit with code 1. RESULTS.md was then restored.

**Commits.** `e43d582` (script, outputs, run_all.sh, README), plus this docs commit.
