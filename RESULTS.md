# RESULTS

Washing-machine EDA (assignment section 2) and the disaggregation model
(section 3, added in Phase 4).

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
| Count | 4,056 | 1,403 | 544 | 249 | 144 | 156 | 126 | 248 | 147 | 225 | 399 | 4,198 |

- Short gaps (fill/drain/soak pauses inside a cycle) fall away quickly.
- 87 % of gaps under an hour are shorter than 10 minutes.
- Gaps longer than an hour are separate loads.

**Z = 20 min (minimum cycle length).** Event durations after merging:

| Duration (min) | 1 | 2 | 3-4 | 5-9 | 10-19 | 20-29 | 30-44 | 45-59 | 60-89 | 90-119 | 120-179 | 180+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Events | 484 | 137 | 125 | 190 | 216 | 138 | 345 | 802 | 1,403 | 734 | 571 | 81 |

- Per minute of bin width, the distribution is lowest at 20-29 min.
- Real washes form the bulk at 30-180 min, peaking at 60-90 min.
- The ~750 events under 5 minutes are blips: door lock, display, single-sample
  spikes.

*(Both tables were computed before the stuck-value rule was added. Re-running
it shifts the counts only slightly; the 20 W / 10 min / 20 min choices are
unchanged.)*

**Result.** 3,843 cycles in total; only 18 overlap a missing minute. 26
cycles last over 4 hours:
- 21 of them are House 5 evening runs: 1-2 heating bursts followed by hours
  at 130-480 W.
- That looks like a drying phase. The model name ends in "HWD", possibly a
  washer-dryer, but this is unverified.
- They are kept as real usage.

### 1.5 Usage patterns

Starts are counted in UK local time, since behaviour follows the wall clock.

| Pooled share of cycle starts | |
|---|---|
| 07:00-10:59 | 32.4 % (peak 08:00, 9.4 %) |
| 18:00-19:59 | 14.2 % |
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

_Section 2 (disaggregation model) is added in Phase 4._
