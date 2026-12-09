# RESULTS

Washing-machine EDA (assignment section 2) and the disaggregation model
(section 3), including a leave-one-house-out check (§2.8).

---

## 1. Washing-machine EDA

Script: `src/wm_eda.py` (shared loader and cycle rule in `src/refit.py`).
Tables: [`reports/wm_house_summary.csv`](reports/wm_house_summary.csv),
[`reports/wm_cycles.csv`](reports/wm_cycles.csv) (one row per detected cycle).

### 1.1 Houses and periods

Data: official cleaned REFIT files `CLEAN_House{N}.csv`, washing-machine
channel taken from the readme, resampled to 1 minute. The whole available
period of each house is used.

| House | WM channel (readme) | Period (UTC) | Days in span | Days usable |
|---|---|---|---|---|
| 2 | Appliance2 (LG F1289TD) | 2013-09-17 → 2015-05-28 | 617 | 461 |
| 3 | Appliance6 | 2013-09-25 → 2015-06-02 | 615 | 452 |
| 5 | Appliance3 (AEG L99695HWD) | 2013-09-26 → 2015-07-06 | 648 | 570 |
| 7 | Appliance5 (Bosch) | 2013-11-01 → 2015-07-08 | 613 | 533 |
| 8 | Appliance4 | 2013-11-01 → 2015-05-10 | 555 | 491 |
| 9 | Appliance3 (Bosch Classixx 6) | 2013-12-17 → 2015-07-08 | 568 | 455 |
| 10 | Appliance5 (Beko WI1382) | 2013-11-20 → 2015-06-30 | 587 | 473 |
| 15 | Appliance3 (Beko WMB91242LB) | 2013-12-17 → 2015-07-08 | 567 | 486 |

**Why these 8 houses.** All 19 houses with a washing-machine channel were
first scanned for coverage, missing data, the `Issues` rate and how often
the channel is active. These 8 were chosen because:
- each has one clearly active washing-machine channel (4,100-12,000 minutes
  above 500 W);
- each has 1.5+ years of coverage;
- the `Issues` rate is below 8 %;
- eight houses leave enough for a split by household in Phase 4.

Houses left out:
- **House 4:** has two machines, and its main channel is rarely used.
- **Why House 8 was kept but House 4 was not:** House 8's washing machine
  has its own plug (Appliance4), so the target is unambiguous, and its
  washer-dryer (Appliance3) is just another load hidden in the aggregate. It
  is rarely used: above 500 W on 105 days, 2,336 minutes, against 8,557 for
  the washing machine. House 4 has two washing machines on two plugs, so
  there is no single "washing machine" target.
- **House 12:** has no washing-machine channel.
- The rest were not needed. Including them is listed as a possible improvement.

### 1.2 Preprocessing of the cleaned data

Steps (`load_house_1min` in `src/refit.py`):

1. **Summer-2015 time fix.** Phase 2 found the cleaned files are still UK
   local time from the 2015 clocks-forward change onwards.
   - Evidence: every one of the 19 houses has a 1-hour hole at
     2015-03-29 01:00.
   - Evidence: in summer 2015, House 1 matches the raw data converted to UTC
     only after a 60-minute shift.
   - Fix: timestamps on or after 2015-03-29 02:00 are moved back 1 hour.
     This is exact because all files end before the October 2015
     clocks-back change.
2. **1-minute mean** of the aggregate and the washing machine; the maximum of
   `Issues` within each minute.
3. **Stuck values → missing.** The readme says "NaN values have been forward
   filled", so sensor drop-outs show up as perfectly flat lines.
   - Examples:
     - House 10's aggregate sits at exactly 2,169 W for 21 days in March 2014.
     - Every house is flat for ~44.5 h from 2014-08-30 12:05, matching a raw
       outage found in Phase 2.
     - House 5's washing machine reads exactly 64 W for 2 days.
   - Rule: a 1-min value repeated to the watt for **≥ 10 consecutive minutes**
     is treated as missing (for the washing machine, only above 20 W, since a
     steady 0 W when off is genuine).
   - Why 10 minutes: while the machine is on, 99.7 % of identical-value runs
     last under 5 minutes.
   - Without this rule, detection found "cycles" lasting up to 2 days.
4. **Gaps ≤ 5 minutes** are filled by holding the last value. Longer gaps are
   left missing (`outage`), as in Phase 2.

The processed tables are saved to `data/processed/house{N}_1min.csv` and
reused in Phase 4.

### 1.3 Availability and data quality

| House | Missing % | Gaps > 5 min | Gaps > 1 day | Longest gap (days) | Stuck % | `Issues` % | WM exactly 0 W % | WM off (≤ 20 W) % | Cycles | Cycles/week |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 25.4 | 502 | 12 | 62.0 | 0.8 | 1.5 | 94.3 | 95.3 | 338 | 5.1 |
| 3 | 26.5 | 1,760 | 14 | 42.5 | 15.2 | 6.9 | 93.1 | 94.4 | 551 | 8.5 |
| 5 | 12.1 | 1,149 | 11 | 8.6 | 2.9 | 7.6 | 53.7 | 95.1 | 639 | 7.9 |
| 7 | 13.2 | 224 | 12 | 41.6 | 0.7 | 4.1 | 74.7 | 91.6 | 857 | 11.3 |
| 8 | 11.5 | 279 | 10 | 39.1 | 1.3 | 1.5 | 84.1 | 96.7 | 356 | 5.1 |
| 9 | 20.0 | 142 | 14 | 41.6 | 4.7 | 2.0 | 90.2 | 97.2 | 247 | 3.8 |
| 10 | 19.4 | 1,134 | 18 | 22.8 | 8.6 | 1.7 | 89.6 | 90.4 | 612 | 9.1 |
| 15 | 14.3 | 712 | 12 | 8.6 | 0.8 | 1.4 | 96.2 | 97.1 | 243 | 3.5 |

Columns:
- *Missing %* counts minutes still missing after the 5-minute fill,
  including stuck minutes.
- *Stuck %* counts minutes removed by the stuck-value rule.
- *`Issues` %* counts minutes where the sum of sub-meters exceeds the
  aggregate (kept, but noted).
- *WM off* is computed over usable minutes only.

Findings:
- **Missing data is substantial: 12-27 % of minutes.** Most of it comes
  from 10-18 multi-day outages per house; the Jan-Mar 2014 outage appears in
  most houses.
- **House 3 is the worst.** 15 % of its minutes are stuck values spread over
  1,760 gaps.
- **The machine is off 90-97 % of the time.** Standby differs by house: House 5
  idles at 2-5 W (only 54 % exactly 0 W), Houses 7-9 partly read 0.5-2 W, and
  the others mostly read 0 W.
- **Usage ranges from 3.5 to 11.3 cycles per week.** The washing machine
  accounts for 2.7-6.7 % of household electricity.

### 1.4 Cycle rule

A cycle is detected as follows:

> **The washing machine is "on" when its power is above 20 W. On-periods
> separated by pauses shorter than 10 minutes are joined into one cycle, and a
> cycle must last at least 20 minutes.**

Each threshold was chosen from the pooled 1-min data of the 8 houses:

**X = 20 W (on/off threshold).**
- In every house, standby sits at or below 5 W (0-0.5 W, or 2-5 W in House 5).
  About 1 % or fewer of minutes fall between 10 and 30 W.
- Washing activity starts at about 50 W, when the drum turns. Heating draws
  about 2 kW.
- 20 W therefore sits in the empty band, 4× above the highest standby.

**Y = 10 min (bridge pauses shorter than this).** Off-gap counts between
on-minutes:

| Gap length (min) | 1 | 2 | 3 | 4 | 5 | 6-7 | 8-9 | 10-14 | 15-19 | 20-29 | 30-59 | 60+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Count | 3,783 | 1,334 | 517 | 224 | 131 | 139 | 115 | 361 | 198 | 294 | 456 | 4,212 |

- Short gaps (fill/drain/soak pauses inside a cycle) fall away quickly.
- 83 % of gaps under an hour are shorter than 10 minutes.
- Gaps longer than an hour are separate loads.

**Z = 20 min (minimum cycle length).** Event durations after merging:

| Duration (min) | 1 | 2 | 3-4 | 5-9 | 10-19 | 20-29 | 30-44 | 45-59 | 60-89 | 90-119 | 120-179 | 180+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Events | 764 | 171 | 173 | 288 | 290 | 170 | 362 | 789 | 1,239 | 699 | 532 | 52 |

- Per minute of bin width, the distribution is lowest at 20-29 min (17
  events per minute, against 29 at 10-19 and 24 at 30-44).
- Real washes form the bulk at 30-180 min; the largest bin is 60-89 min.
- The 1,108 events under 5 minutes are blips: door lock, display,
  single-sample spikes.
- The events of 20 minutes or more add up to exactly the 3,843 cycles below.

*Both tables were computed with the final pipeline, after the stuck-value
rule (`data/processed/house{N}_1min.csv`). The 20 W / 10 min / 20 min
choices still hold:*
- *Short gaps still fall away steeply between 1 and 5 minutes, and 83 % of
  sub-hour gaps are under 10 minutes.*
- *The duration trough is still at 20-29 minutes.*

**Result.** 3,843 cycles in total; only 18 overlap a missing minute. 26
cycles last over 4 hours:
- 21 of them are House 5 evening runs: 1-2 heating bursts followed by hours
  at 130-480 W.
- That looks like a drying phase. The model name ends in "HWD", possibly a
  washer-dryer, but this is unverified.
- They are kept as real usage.

### 1.5 Usage patterns

Starts are counted in UK local time, since behaviour follows the wall clock.
Shares are computed from the cycle start times in `reports/wm_cycles.csv`.
The heating share in §1.6 comes from the same cycles and the 1-minute tables
in `data/processed/`.

| Pooled share of cycle starts | |
|---|---|
| 07:00-10:59 | 32.4 % (peak 08:00, 9.4 %) |
| 18:00-19:59 | 14.2 % |
| 17:00-19:59 (evening network peak) | 18.3 % (705 of 3,843 cycles); by house 0.6 % (House 8) to 37.7 % (House 10) |
| 22:00-05:59 | 8.3 % |
| Saturday / Friday / Mon-Thu average | 18.3 % / 16.0 % / 13.0 % |

![Usage patterns](reports/figures/wm_usage_patterns.png)

*Share of each house's cycles starting in each hour (left) and weekday
(right).*
- **Morning starters (most houses).** Houses 2, 3, 5, 7 and 9 start mostly
  between 07:00 and 11:00. House 7 peaks at 07:00, probably before work.
- **House 10** concentrates on 19:00, an evening routine.
- **House 8** runs at 01:00-03:00 and 06:00. Night-time starts this regular
  suggest a delay timer, possibly on a cheaper overnight (Economy 7-style)
  tariff. This is an inference from the data, not something in the
  documentation.
- **Weekends:** Houses 5 (60 %) and 9 (51 %) do most of their washing at the
  weekend. Houses 3 (15 %) and 8 (22 %) wash mostly on weekdays.
- **Takeaway:** household routines differ much more than the pooled profile
  suggests. This matters for any usage-profile baseline (Phase 4).

### 1.6 Cross-house comparison

![Cross-house comparison](reports/figures/wm_cross_house_comparison.png)

| House | Median duration (min) | Median peak (W) | Median energy (kWh) | WM kWh / week | WM share of home % |
|---|---|---|---|---|---|
| 2 | 97 | 2,090 | 0.61 | 3.1 | 4.0 |
| 3 | 65 | 1,921 | 0.54 | 4.8 | 4.3 |
| 5 | 41 | 2,072 | 0.28 | 3.5 | 2.8 |
| 7 | 60 | 2,083 | 0.54 | 6.4 | 6.7 |
| 8 | 61 | 2,339 | 0.82 | 5.0 | 4.3 |
| 9 | 73 | 2,210 | 0.64 | 2.7 | 2.7 |
| 10 | 120 | 2,053 | 0.71 | 6.0 | 5.2 |
| 15 | 91 | 2,182 | 0.70 | 2.9 | 6.7 |

*Interpretation:*
- **Peak power is similar everywhere** (medians 1.9-2.3 kW, middle 50 %
  within ±100 W). It is set by each machine's heating element, so it is a
  stable machine signature.
- **Duration and energy vary much more.**
  - Median duration ranges from 41 min (House 5) to 120 min (House 10).
  - House 10's box is very narrow: it runs almost the same 2-hour programme
    every time.
  - Houses 7, 8 and 15 have wide boxes, meaning a mix of quick and long
    programmes.
- **Energy per cycle (0.28-0.82 kWh median)** depends mostly on how long the
  heater runs, i.e. wash temperature, rather than on total duration.
  - Example: House 10's 2-hour cycles use less energy than House 8's 1-hour
    ones.
- **Heating dominates energy.** Across all 3,843 cycles, **77.8 %** of
  washing-machine energy is drawn in minutes above 1 kW, i.e. the heating
  block. By house it ranges from 63.7 % (House 5) to 89.9 % (House 8).
- **Consequence for modelling:** a model can rely on the ~2 kW heating step
  across houses, but should not expect a fixed cycle length.

### 1.7 Required plots

**(i) Representative 24-hour trace**

![24-hour trace](reports/figures/wm_24h_trace.png)

The script chose House 2 on Tue 25 Nov 2014, the complete cycle closest to
the overall median length on a day with no missing data.
- **Two washes**, at ~09:15 and ~15:50. Each begins with a ~2 kW heating
  block that shows up clearly as a step in the aggregate. That step is what a
  disaggregation model can key on.
- **The rest of each cycle is hard to see.** The 100-300 W tumbling phase is
  easily confused with lighting or other small loads.
- **Other appliances overlap the washes.**
  - A ~10 kW spike at 09:50, likely an electric shower or similar, lands
    inside the first cycle.
  - A 2.5 kW load runs right after the second.
  - This is the overlapping-signature problem in practice.

**(ii) Detected cycles**

![Detected cycles](reports/figures/wm_detected_cycles.png)

One typical cycle per house (the complete cycle with median duration),
with the 20 W threshold (dashed) and the detected extent (shaded).
- **Common structure:** a 10-30 minute heating block at ~2 kW, then
  agitation at 50-300 W, with spin bursts near the end.
- **The rule captures the whole cycle,** including the low-power tail and the
  short pauses.
- **Differences between houses:**
  - House 10 has a ~20-minute low-power pre-wash before heating.
  - House 15's heater switches on again mid-cycle.

### 1.8 Summary

- **Sample:** 8 households and about 3,900 usable house-days of
  washing-machine data, with 3,843 cycles detected by a simple rule (> 20 W, pauses < 10 min
  bridged, ≥ 20 min) whose thresholds come from the data.
- **Main data-quality findings in the official cleaned set:**
  - summer-2015 timestamps are 1 h off (fixed);
  - forward-filled outages appear as flat lines (removed; 1-15 % of minutes);
  - 12-27 % of minutes are missing overall.
- **What stays the same across houses:** the ~2 kW heating step.
- **What differs:** duration, energy and timing routines (morning vs evening
  vs night; weekday vs weekend).

---

## 2. Disaggregation model

Script: `src/train_model.py` (features in `src/features.py`). Tables:
[`reports/model_validation.csv`](reports/model_validation.csv),
[`reports/model_test_metrics.csv`](reports/model_test_metrics.csv),
[`reports/model_feature_importance.csv`](reports/model_feature_importance.csv).

**Task.** Estimate washing-machine power (W) for each minute from the
household aggregate alone, at 1-minute resolution. Data: the 8 houses and
full periods of §1.1, preprocessed as in §1.2. Only minutes where both the
aggregate and the washing machine are present are used for training and
evaluation.

### 2.1 Research ideas adopted

| Source | Idea used here |
|---|---|
| Zhang, C., Zhong, M., Wang, Z., Goddard, N. and Sutton, C. (2018). *Sequence-to-point learning with neural networks for non-intrusive load monitoring.* AAAI | Predict the appliance value at the **midpoint of a window** of aggregate readings, so each minute sees context before and after it. Here the window is summarised by hand-made features for a tree model rather than fed to a neural network. Also: test on **houses not seen in training**, and report MAE plus a total-energy error (SAE). |
| Kelly, J. and Knottenbelt, W. (2015). *Neural NILM: Deep neural networks applied to energy disaggregation.* ACM BuildSys | Evaluate **on/off state** with precision / recall / F1 at a power threshold, alongside energy metrics. Also evaluate on unseen houses. |
| Murray, D., Stankovic, L. and Stankovic, V. (2017). *An electrical load measurements dataset of United Kingdom households from a two-year longitudinal study.* Scientific Data 4, 160122 | The REFIT dataset description (households, sensors, sampling). |

Everything else was implemented and evaluated here: the features, model,
split, metrics and failure analysis.

### 2.2 Split and leakage

| Set | Houses | Use |
|---|---|---|
| Train | 3, 5, 7, 9, 10 | Fit the models (3.57 M minutes) |
| Validation | 2 | Early stopping, on/off cut-off τ, feature-set and model choice (0.66 M minutes) |
| Test | 8, 15 | Final evaluation only (0.71 M + 0.70 M minutes) |

The split was fixed before any model was trained.
- **Test houses:** 8 and 15 have good data and contrasting routines. House 8
  washes at night and has the highest heating peak; House 15 mixes short and
  long programmes.
- **Validation house:** House 2 is an ordinary morning user.

**How this avoids leakage:**
- **Overlapping windows stay within one house.** Every feature at minute *t*
  uses aggregate readings up to 2 hours (one-sided windows) or 12 hours (the
  daily baseline) either side of *t*, so neighbouring minutes share almost
  all their inputs. A random minute-level split would put near-identical rows
  in both train and test and overstate accuracy. Splitting **by household**
  means no test house contributes a single reading to training, so there is
  no shared window, no shared appliance and no shared routine.
- **The test houses were not used for any choice:** not for thresholds, not
  for early stopping, not for model selection.
- **The baseline's hour-of-day profile** is computed on training houses only.
- **The cycle thresholds** (§1.4) were set on pooled data that included the
  test houses. They define the target event and are not fitted model
  parameters, so they cannot leak the test answers. They are still a mild
  form of tuning: re-deriving them on the training houses alone would remove
  even this.

Using future context (windows centred on *t*) suits **offline**
disaggregation, such as monthly bills or reports. A real-time version would
need backward-only windows.

### 2.3 Models

- **Baseline 1, always-off:** predicts 0 W. This is the floor any model must
  beat. Because the machine is off ~95 % of the time, it is hard to beat on MAE.
- **Baseline 2, hour-of-day profile:** the mean washing-machine power for
  each UK-local hour, from the training houses. This is what a utility could
  do with no disaggregation at all.
- **LightGBM regressor:** squared-error loss on washing-machine power,
  predictions clipped at 0. The settings are fixed:
  - learning rate 0.05, 63 leaves, ≥ 100 samples per leaf;
  - 50 % row / 80 % column subsampling;
  - seed 42, deterministic mode;
  - early stopping on the validation house's MAE, up to 600 rounds.
- **Two-part LightGBM:** a classifier for P(on) at 20 W, plus a regressor
  trained only on "on" minutes. The output is the regressor's value when
  P(on) > τ, and 0 otherwise. τ is chosen on validation to maximise F1.
- **Features (55, plus 3 optional time features).** All come from the
  aggregate only:
  - **Point values:** the value at *t*, lags and leads of 1-30 min, and
    backward/forward differences.
  - **Centred windows** of 5-121 min: mean, std, max, min, height above the
    window minimum, and a count of steps larger than 1 kW.
  - **Daily context:** height above the 24-h minimum (the base load).
  - **Sustained load:** the minimum above-base power over 10 min, which is
    high for a heater but not for a kettle. Its maximum over the past and next
    30/60/120 min, plus mean above-base power over the past and next
    60/120 min, capture "a heater ran recently / will run soon". That is what
    identifies the low-power tail of a cycle.
  - **Optional time features:** sin/cos of local hour, and weekend.

**Development notes** (all on validation House 2):
- The first regressor, with centred features only, reached F1 0.29. On its
  own training houses it already struggled with the low-power tail (F1 at
  20 W of 0.34-0.57), which motivated the one-sided "sustained load"
  features: validation F1 rose to 0.33-0.34.
- Huber and L1 losses were also tried. They predict near-zero more often,
  giving lower MAE (19-20 W) but worse F1 (0.15-0.27) and much worse total
  energy (SAE 0.8). Squared-error loss was kept.

### 2.4 Validation results and model choice (House 2)

| Model | MAE (W) | SAE | Daily energy MAE (kWh/day) | Precision | Recall | F1 | Cycles predicted (actual 338) |
|---|---|---|---|---|---|---|---|
| Always-off | **18.3** | 1.00 | 0.413 | - | 0 | 0 | 0 |
| Hour-of-day profile | 42.3 | 0.52 | 0.435 | 0.07 | 0.96 | 0.14 | 645 |
| Regressor, with time | 25.0 | 0.29 | 0.354 | 0.25 | 0.48 | 0.33 | 1,186 |
| Two-part, with time (τ 0.06) | 55.0 | 2.16 | 0.917 | 0.24 | 0.57 | 0.34 | 1,269 |
| **Regressor, no time** | 25.1 | **0.25** | **0.343** | 0.25 | 0.49 | 0.33 | 1,198 |
| Two-part, no time (τ 0.08) | 48.3 | 1.68 | 0.747 | 0.26 | 0.51 | **0.35** | 1,117 |

**Selection rule:** among the learned models whose validation F1 beats both
baselines, choose the one with the **lowest validation daily-energy error**.
→ **Regressor without time features.**

How this rule came about:
- The first run selected on validation F1 alone. That picked the two-part
  model, whose F1 lead is just 0.01 while its validation energy errors are
  2-8× worse (daily energy 2.2-2.6×, SAE 6.8-7.6×).
- Its classifier early-stopped after ~35 rounds and is under-confident (τ
  ends up at 0.06-0.08), so it over-predicts.
- The rule was changed to the one above, **using validation numbers only**.
- In fairness, the change was made *after* the first run's test numbers had
  been printed. To keep this transparent, **every candidate's test result is
  reported below**, including the originally selected model.

Time features did not help on an unseen house (F1 0.33 either way). This is
consistent with §1.5: each household's routine is different, so routines
learned on training houses do not transfer.

### 2.5 Test results (unseen Houses 8 and 15)

| House | Model | MAE (W) | SAE | Daily energy MAE (kWh/day) | Precision | Recall | F1 | Cycles predicted / actual | Cycle recall | Cycle precision |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 | Always-off | **29.5** | 1.00 | 0.681 | - | 0 | 0 | 0 / 356 | 0 | - |
| 8 | Hour-of-day profile | 55.6 | 0.06 | 0.621 | 0.02 | 0.39 | 0.04 | 597 / 356 | 0.45 | 0.25 |
| 8 | **Regressor, no time (chosen)** | 41.4 | 0.05 | **0.446** | 0.20 | 0.92 | 0.33 | 1,926 / 356 | 1.00 | 0.18 |
| 8 | *Two-part, no time (first-run choice)* | 69.2 | 1.43 | 1.001 | 0.26 | 0.97 | 0.41 | 1,649 / 356 | 1.00 | 0.21 |
| 15 | Always-off | 17.1 | 1.00 | 0.379 | - | 0 | 0 | 0 / 243 | 0 | - |
| 15 | Hour-of-day profile | 43.1 | 0.62 | 0.580 | 0.04 | 0.79 | 0.07 | 598 / 243 | 0.87 | 0.26 |
| 15 | **Regressor, no time (chosen)** | **10.9** | 0.53 | 0.216 | 0.75 | 0.74 | 0.74 | 256 / 243 | 0.82 | 0.78 |
| 15 | *Two-part, no time (first-run choice)* | 8.8 | 0.15 | 0.116 | 0.75 | 0.79 | 0.77 | 256 / 243 | 0.82 | 0.83 |
| 8+15 | Always-off | **23.4** | 1.00 | 0.528 | - | 0 | 0 | 0 / 599 | 0 | - |
| 8+15 | Hour-of-day profile | 49.4 | **0.19** | 0.600 | 0.03 | 0.57 | 0.05 | 1,195 / 599 | 0.62 | 0.26 |
| 8+15 | **Regressor, no time (chosen)** | 26.2 | 0.23 | **0.329** | 0.28 | 0.84 | 0.42 | 2,182 / 599 | 0.92 | 0.25 |
| 8+15 | *Two-part, no time (first-run choice)* | 39.1 | 0.86 | 0.551 | 0.35 | 0.88 | 0.51 | 1,905 / 599 | 0.92 | 0.29 |

Pooled daily energy MAE is the mean over all 1,039 test days (511 in House 8, 528 in House 15). It is computed as the day-weighted average of the per-house values; recomputing it directly from the saved predictions gives the same values within 0.001.

Pooled cycle columns come from the per-house counts in `reports/model_test_metrics.csv`:
- *Cycles predicted / actual* are the two houses' totals.
- *Cycle recall* = true cycles matched by a predicted cycle ÷ all true cycles.
- *Cycle precision* = predicted cycles that overlap a true cycle ÷ all predicted cycles.
- The CSV stores recall and precision to 3 decimals. Matched counts were recovered from them and are unique, except the chosen model in House 8: 346 or 347 of 1,926 predicted cycles are real. The pooled 8+15 count is therefore 546 or 547 of 2,182, and pooled precision is 0.25 either way.

The models with time features are in `reports/model_test_metrics.csv`. They
behave very similarly.

**Why each metric is useful:**
- **MAE (W), minute by minute.** Shows whether the power curve is right. It
  is dominated by the ~95 % of minutes when the machine is off, so it
  rewards always predicting 0. That is why always-off is hard to beat on MAE
  even though it is useless.
- **SAE = |predicted total − actual total| / actual total.** Measures the
  question a bill or report asks: how much energy did the washing machine
  use? It lets over- and under-estimates cancel over the whole period, so a
  model can score well while being wrong on individual days.
- **Daily energy MAE (kWh/day).** A per-day energy error that does not cancel
  across days. Closest to customer-facing use such as "your washing machine
  used X kWh yesterday", and therefore the selection metric.
- **Precision / recall / F1 of on/off at 20 W** (the Phase 3 threshold).
  Measures whether the model knows *when* the machine runs, independent of
  power level:
  - precision: how many predicted "on" minutes were real;
  - recall: how many real "on" minutes were found.
  - This is what timing insights (time-of-use advice) depend on.
- **Cycle recall / precision.** Apply the Phase 3 cycle rule to the predicted
  series and check overlap with true cycles. This is closest to "how many
  washes did you run".

**Interpretation:**
- **House 15: the model works.**
  - It finds 82 % of cycles, and 78 % of predicted cycles are real.
  - Minute-level F1 is 0.74.
  - MAE is 10.9 W, against 17.1 W for always-off.
  - The daily energy error is 0.22 kWh/day, against an average actual use of
    ~0.41 kWh/day.
  - It under-estimates total energy by about half (SAE 0.53), mostly because
    it predicts heating blocks at 1-1.5 kW instead of 2.2 kW.
- **House 8: the model finds every wash but raises many false alarms.**
  - Recall is 0.92 by minute and 1.00 by cycle.
  - But it predicts 1,926 cycles against 356, and only 18 % of predicted
    cycles are real.
  - The total energy happens to come out right (SAE 0.05), because false
    alarms cancel under-estimated heating. The daily error (0.45 kWh/day)
    exposes this.
  - It is still the best of the three on daily energy.
- **Baselines:**
  - The hour-of-day profile has a decent SAE (0.06-0.62). Its pooled SAE of
    0.19 is lucky: it predicts average usage, not real usage. It knows nothing
    about individual days (F1 ≤ 0.07, daily error worse than always-off in
    House 15).
  - Always-off wins MAE but carries no information.
- **The first-run choice** (two-part) would have been better on House 15 and
  much worse on House 8. That matches its validation behaviour: higher recall,
  more energy predicted.

![Actual vs predicted](reports/figures/model_actual_vs_predicted.png)

*Three days on each test house* (the 3 complete days with the most
washing-machine use), showing the aggregate input, actual washing-machine
power, the model and the profile baseline.
- **Timing is right:** in both houses the model fires at every true cycle.
- **Heating is too low:** the 2.2-2.4 kW block is predicted at ~1-1.5 kW.
  This is regression to the mean, the cost of squared-error loss when the
  model is uncertain.
- **The low-power tail** is caught only partly.
- **House 8 false alarm:** on Wednesday ~06:00 the model predicts a 1.8 kW
  spike that is really a ~4 kW load from another appliance.
- **The profile baseline** is a flat ~50 W smear and identifies nothing.

![Daily energy](reports/figures/model_daily_energy_scatter.png)

*Predicted vs actual washing-machine energy per day*, test days with
≥ 90 % data; the diagonal is perfect.
- **Days with washing** follow the diagonal but are compressed: heavy days
  (> 1.5 kWh) are under-estimated.
- **House 8 days with no washing** (the vertical column at 0) get up to
  1.3 kWh of false energy.
- **Usable for:** estimates of monthly or average washing-machine energy for
  a household, with a wide error band.
- **Not usable for:** accurate per-day figures.

### 2.6 Failure cases

![Failure cases](reports/figures/model_failure_cases.png)

The script picks both cases automatically from the test houses: the
predicted cycle with the most energy while the machine was really off, and
the true cycle with the most energy missed.

1. **False alarm (House 8, Tue 18 Nov 2014, ~05:00-05:45 local).**
   - A different appliance draws a steady ~4 kW for 45 minutes. The model
     reads the sustained high load as a heating block and predicts ~1 kW of
     washing.
   - House 8's separate washer-dryer channel reads 0 W at that time, so it is
     another unmetered heating load. Possible causes include an immersion
     heater, an electric shower or an oven. House 8 is a heavy user of such
     loads in the early morning.
   - **Lesson:** any appliance with a resistive heater (dishwasher, tumble
     dryer, oven, immersion heater) can look like a washing machine in the
     aggregate. The model has no way to tell them apart from power alone.
2. **Missed cycle (House 8, Thu 17 Apr 2014, ~05:50-08:00 local).**
   - The washing machine's 2.2 kW heating starts on top of an existing
     ~3.2 kW load, while an 18 kW spike happens at the same time.
   - The washing machine's step is small next to the background, so the
     model predicts only ~0.5 kW.
   - The second heating block at 07:30 is clearly visible but still predicted
     at ~0.5-1 kW, the same hedging as above.
   - **Lesson:** overlapping loads mask the signature, and the model
     under-predicts power whenever it is unsure.

**Other situations where the model is likely to struggle:**
- **Homes with an electric shower, immersion heater or night-storage
  heating,** like House 8, produce many 2-10 kW blocks.
- **Low-temperature or eco washes** have little or no heating block. Only the
  50-300 W tumble remains, which is hard to separate from lighting or IT
  loads. Short cycles in House 5 are an example.
- **Washer-dryers,** like House 5's long runs, have a drying phase of hours at
  a few hundred watts.
- **Long outages:** windows that touch missing data lose context.

### 2.7 Summary and next steps

*This summary covers the two-house test of §2.5. The leave-one-house-out
check in §2.8 confirms it over all 8 houses: lowest daily-energy error in
8/8 houses (mean 0.33 vs 0.53-0.56 kWh/day), mean F1 0.45, and false alarms
in most houses.*

- **On unseen houses,** a LightGBM regressor on window features of the
  aggregate:
  - beats both baselines on daily energy error in both test houses (0.45 vs
    0.68, and 0.22 vs 0.38 kWh/day);
  - detects washing-machine timing far better than an hour-of-day profile
    (pooled F1 0.42 vs 0.05).
- **It does not beat always-off on pooled MAE.** That is expected for a load
  that is off 95 % of the time.
- **It is reliable in a house with few other heating loads** (House 15) and
  produces many false alarms in a house with large night-time heating loads
  (House 8).
- **What I would do next, in order of expected value:**
  1. **Use more training houses.** All 19 houses with a washing machine are
     available, which should reduce the house-to-house gap. (The
     leave-one-house-out error bar over the 8 houses is now done; see §2.8.)
  2. **Add signature features for the heating block:** the plateau's length
     and flatness, and whether it is followed by a 50-300 W tail. These would
     separate a washing machine from a 45-minute shower or oven.
  3. **Fix the under-estimated heating power,** for example by having the
     two-part model's regressor predict power when on with the classifier
     trained for longer (not early-stopped on one house), or by using a loss
     that does not shrink peaks.
  4. **Try a small Seq2Point CNN** on the same split for comparison.

### 2.8 Leave-one-house-out check (8 folds)

The test in §2.5 rests on two houses. To see how much the result depends on
which house is held out, `src/evaluate_loho.py` holds out each of the 8
houses in turn and trains the chosen model (regressor, no time features) on
the other 7.

**Leakage controls:**
- **Fixed number of rounds:** 260, the number already chosen on validation
  House 2 in §2.4. No fold uses its held-out house for early stopping or any
  other choice.
- **Baseline profile:** recomputed from the 7 training houses of each fold.
- **Caveat:** the model type, feature set and round count were chosen on
  House 2, so House 2's own fold is slightly optimistic. All other folds are
  clean.

Full tables: [`reports/loho_metrics.csv`](reports/loho_metrics.csv) (per
house), [`reports/loho_summary.csv`](reports/loho_summary.csv) (across
houses).

![Leave-one-house-out](reports/figures/loho_per_house.png)

| Held-out house | Daily energy error, model (kWh/day) | always-off | hour profile | F1 model | MAE model / always-off (W) | Cycles predicted / actual |
|---|---|---|---|---|---|---|
| 2 | **0.335** | 0.413 | 0.427 | 0.36 | 26.1 / 18.3 | 1,293 / 338 |
| 3 | **0.359** | 0.550 | 0.484 | 0.43 | 42.3 / 28.4 | 1,664 / 551 |
| 5 | **0.361** | 0.451 | 0.565 | 0.31 | 29.2 / 20.6 | 1,425 / 639 |
| 7 | **0.284** | 0.880 | 0.512 | 0.55 | 38.0 / 38.1 | 2,102 / 857 |
| 8 | **0.457** | 0.681 | 0.618 | 0.32 | 42.0 / 29.5 | 2,133 / 356 |
| 9 | **0.350** | 0.363 | 0.567 | 0.33 | 26.9 / 15.9 | 1,379 / 247 |
| 10 | **0.324** | 0.768 | 0.518 | 0.58 | 37.5 / 35.6 | 1,955 / 612 |
| 15 | **0.179** | 0.379 | 0.569 | 0.76 | 9.7 / 17.1 | 257 / 243 |
| **Mean (range)** | **0.331 (0.18-0.46)** | 0.561 | 0.532 | **0.45 (0.31-0.76)** | 31.5 / 25.4 | |

Summary across the 8 held-out houses, model vs always-off / hour-of-day
profile (mean):

| Metric | Model | Always-off | Hour profile |
|---|---|---|---|
| Daily energy error (kWh/day) | **0.331** | 0.561 | 0.532 |
| SAE (total energy) | **0.23** | 1.00 | 0.37 |
| On/off F1 | **0.45** | 0 | 0.12 |
| Cycle recall | **0.93** | 0 | 0.89 |
| Cycle precision | **0.34** | - | 0.27 |
| MAE (W) | 31.5 | **25.4** | 47.4 |

**What this adds to §2.5:**
- **The daily-energy result holds in every house.** The model has the lowest
  daily-energy error in **8 out of 8** held-out houses, against both
  baselines. The margin is large in heavy-use houses (House 7: 0.28 vs
  0.88 kWh/day) and almost zero in the lightest user (House 9: 0.35 vs 0.36).
- **The two test houses of §2.5 happen to be the two extremes,** so neither
  result alone is typical:
  - House 15 is the best of the 8 held-out houses (F1 0.76).
  - House 8 is the worst on daily energy (0.46), as seen before.
  - The typical house sits in between: F1 0.31-0.58, median 0.39.
- **False alarms are the general weakness, not a House 8 quirk.**
  - In 7 of 8 houses the model predicts 2-6× more cycles than actually
    happened (cycle precision 0.17-0.39).
  - It still finds 78-100 % of the real cycles.
  - House 15 is the exception (257 predicted against 243 actual).
  - This confirms §2.6: other heating loads in most homes look like a
    washing machine to this model.
- **Minute-level MAE stays worse than always-off** in 6 of 8 houses. It ties
  in House 7 and wins only in House 15. This is the same trade-off as before:
  the model spends error on false alarms to catch real use.
- **Bottom line:** with 8 held-out houses, the honest claim is that the model
  cuts the daily washing-machine energy error of the simple baselines by
  **about 40 %** (0.33 against 0.53-0.56 kWh/day on average) and detects when
  washes happen. It is not yet good enough to count individual washes,
  because it raises too many false alarms.

