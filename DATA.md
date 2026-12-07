# DATA

Dataset documentation, raw-data coverage and quality findings, cleaning steps,
gap/outlier decisions and remaining concerns.

## 1. Source and documentation

- **Dataset:** REFIT Electrical Load Measurements, University of Strathclyde.
  Licence CC BY 4.0. Dataset page:
  https://pureportal.strath.ac.uk/en/datasets/refit-electrical-load-measurements/
- **Files** (URLs from the assignment brief; fetched by `src/download_data.py`
  into `data/raw/`):
  - `REFIT_RAW_081116.7z`: raw data (used for House 1 cleaning, section 1)
  - `CLEAN_REFIT_081116.7z`: official cleaned data (used for EDA and model)
  - `CLEAN_READ_ME_081116.txt`: cleaned-data readme (quoted below)
- **Citation requested by the readme:** Murray, D., Liao, J., Stankovic, L.,
  Stankovic, V., Hauxwell-Baldwin, R., Wilson, C., Coleman, M., Kane, T. and
  Firth, S. (2015). *A data management platform for personalised real-time
  energy feedback.* Proc. 8th Int. Conf. on Energy Efficiency in Domestic
  Appliances and Lighting (EEDAL).

### 1.1 Facts taken from `CLEAN_READ_ME_081116.txt` (quoted)

| Topic | Readme text |
|---|---|
| Houses | "Each of the houses is labelled, House 1 - House 21 (skipping House 14)" (20 houses) |
| Sensors | "each house has 10 power sensors comprising a current clamp for the household aggregate and 9 Individual Appliance Monitors (IAMs)" |
| Units / interval | "Only active power in Watts is collected at 8-second interval." |
| Sampling detail | "data was only recorded when there was a change in load ... The sensors are also not synchronised as our collection script polled every 6-8 seconds" |
| Column layout | "DATETIME, UNIX TIMESTAMP (UCT), Aggregate, Appliance1, Appliance2, Appliance3, ... , Appliance9, Issues" |
| Location / period | "20 households from the Loughborough area over the period 2013 - 2014" |
| Missing data | "a few periods of missing data (notably February 2014). Outages were due to ... household internet failure, hardware failures, network routing issues" |
| Cleaning applied (clean set only) | "correcting the time for UK daylight savings, moving sections of ... IAM columns to correctly match the appliance ..., NaN values have been forward filled ... and spikes of greater than 4000 Watts have been removed from the IAM values and replaced with zeros" |
| `Issues` column | "set to 1 if the sum of the sub-metering (IAMs) is greater than that of the household aggregate. In these cases the data should be discarded or noted" |
| Part1 / Part2 files | "_Part1 ... sensors that were not available were set to 0"; "_Part2 ... set to NaN to distinguish from 0" |
| Appliance caveat | "occupants were asked not to remove or switch appliances monitored by the IAMs, we cannot guarantee this to be the case" |

### 1.2 Washing-machine channels (from the readme APPLIANCE LIST)

Channel numbers count from the aggregate: `0` = Aggregate, `1..9` =
Appliance1..Appliance9.

| House | Washing machine channel(s) | Notes from readme |
|---|---|---|
| 1 | 5 (Beko WMC6140) | also 4 = Washer Dryer |
| 2 | 2 (LG F1289TD) | |
| 3 | 6 | |
| 4 | 4 = Washing Machine(1), 5 = Washing Machine(2) | two machines |
| 5 | 3 (AEG L99695HWD) | |
| 6 | 2 (Bosch Classixx 1200 Express) | |
| 7 | 5 (Bosch) | |
| 8 | 4 (no make given) | also 3 = Washer Dryer |
| 9 | 3 (Bosch Classixx 6) | also 2 = Washer Dryer |
| 10 | 5 (Beko WI1382) | |
| 11 | 3 | |
| 12 | none | channels 2, 3, 9 listed as "???" |
| 13 | 3 | "(Changes 25 Mar 2015)" |
| 15 | 3 (Beko WMB91242LB) | |
| 16 | 5 (Bosch WAB24262GB/01) | |
| 17 | 4 (Bosch Exxcel 8) | |
| 18 | 5 | also 4 = Washer Dryer (garage) |
| 19 | 2 (Bosch WAE24060GB/03) | |
| 20 | 4 | |
| 21 | 3 (Beko WMB81241LW) | |

So 19 of the 20 houses list a washing-machine channel (all except House 12).
Washer-dryers are kept separate because their heating/drying signature differs.

### 1.3 Archive contents and file layout (measured)

| Archive | Compressed | Extracted | Files |
|---|---|---|---|
| `REFIT_RAW_081116.7z` | 698 MB | 8.31 GB | 40: `RAW_House{N}_Part1.csv`, `RAW_House{N}_Part2.csv` (Houses 13+ are named `RAW_House_{N}_...`) |
| `CLEAN_REFIT_081116.7z` | 514 MB | 6.94 GB | 20: `CLEAN_House{N}.csv` |

The raw archive contains **no readme of its own**; the cleaned readme is the
only documentation.

Headers (identical across all files of each set):

```
raw:   Time,Unix,Aggregate,Appliance1,...,Appliance9
clean: Time,Unix,Aggregate,Appliance1,...,Appliance9,Issues
```

- Raw files have **no `Issues` column**; it exists only in the cleaned set.
- Raw Part2 rows are sparse: each row only fills the sensors that reported at
  that poll, and the rest are `NaN`. For example, from `RAW_House1_Part2.csv`:
  `2014-06-27 21:57:51,1403906271,NaN,NaN,...,30,1`.
- First row of House 1, same readings in both sets but shifted by 1 h:
  - raw: `2013-10-09 14:06:17,1381327577,523,74,0,69,...`
  - clean: `2013-10-09 13:06:17,1381323977,523,74,0,69,...`
  In both files `Time` equals `Unix` read as UTC.

### 1.4 Date coverage (measured by `src/data_coverage.py`)

Full table: [`reports/data_coverage.csv`](reports/data_coverage.csv).
Times are `Unix` read as UTC.

| House | Clean first | Clean last | Clean days | Clean rows |
|---|---|---|---|---|
| 1 | 2013-10-09 | 2015-07-10 | 639 | 6.96 M |
| 2 | 2013-09-17 | 2015-05-28 | 617 | 5.73 M |
| 3 | 2013-09-25 | 2015-06-02 | 615 | 6.99 M |
| 4 | 2013-10-11 | 2015-07-07 | 634 | 6.76 M |
| 5 | 2013-09-26 | 2015-07-06 | 648 | 7.43 M |
| 6 | 2013-11-28 | 2015-06-28 | 577 | 6.24 M |
| 7 | 2013-11-01 | 2015-07-08 | 613 | 6.76 M |
| 8 | 2013-11-01 | 2015-05-10 | 555 | 6.12 M |
| 9 | 2013-12-17 | 2015-07-08 | 568 | 6.17 M |
| 10 | 2013-11-20 | 2015-06-30 | 587 | 6.74 M |
| 11 | 2014-06-03 | 2015-06-30 | 392 | 4.43 M |
| 12 | 2014-03-07 | 2015-07-08 | 488 | 5.86 M |
| 13 | 2014-01-17 | 2015-05-31 | 499 | 4.74 M |
| 15 | 2013-12-17 | 2015-07-08 | 567 | 6.23 M |
| 16 | 2014-01-10 | 2015-07-08 | 544 | 5.72 M |
| 17 | 2014-03-06 | 2015-06-19 | 470 | 5.43 M |
| 18 | 2014-03-07 | 2015-05-24 | 443 | 5.01 M |
| 19 | 2014-03-06 | 2015-06-20 | 471 | 5.62 M |
| 20 | 2014-03-20 | 2015-06-23 | 460 | 5.17 M |
| 21 | 2014-03-07 | 2015-07-10 | 490 | 5.38 M |

These are first/last timestamps only. Outages inside the span (e.g. the
February 2014 gap mentioned in the readme) are measured per house in Phases 2 and 3.

### 1.5 Findings that matter for later phases

- **Coverage runs to mid-2015, not "2013 - 2014".** The readme's period is
  out of date: every house has data into May-July 2015.
- **Raw Part1 and Part2 overlap in time.** Every Part2 starts at
  2014-06-27 ~21:57:50 UTC, while Part1 runs to ~2014-10-01, an overlap of
  about 95 days (77 days for House 13, 16 days for House 16). Combining the
  parts for raw House 1 therefore needs an explicit de-duplication rule (Phase 2).
- **Raw Part1 is 1 h ahead of the cleaned data when it starts in summer
  time.** The Part1 start is exactly +1.0 h vs the clean start for Houses 1-5
  and 11, which all begin during British Summer Time. For houses starting in
  GMT (6-10, 12, 13, 15-21) it is 0. Part2 end times (July 2015, also BST)
  match the cleaned data exactly. This fits the readme's "correcting the time
  for UK daylight savings" being needed for raw Part1. Phase 2 confirmed that the raw
  timestamps are UK local time (see §2, finding 1).
- **Raw Part1 has a few out-of-order rows** (0-26 per file; House 1 Part1: 1).
  The cleaned files have none.
- **Row counts:** raw 144.9 M rows (including the Part1/Part2 overlap) vs
  clean 119.5 M.
- **Sampling interval:** the readme says both "8-second interval" and
  "polled every 6-8 seconds", with rows written "only ... when there was a
  change in load". The first rows above are 14-15 s apart. The interval
  distribution is measured in Phase 2.

## 2. Raw House 1: quality findings

Files: `RAW_House1_Part1.csv`, `RAW_House1_Part2.csv`. Script:
`src/clean_raw_house1.py`. Full table:
[`reports/house1_quality_summary.csv`](reports/house1_quality_summary.csv).
Channel names come from the readme (1 fridge, 2 freezer 1, 3 freezer 2,
4 washer-dryer, 5 washing machine, 6 dishwasher, 7 computer, 8 TV site,
9 electric heater).

| Check | Part1 | Part2 |
|---|---|---|
| Rows | 4,377,877 | 4,140,886 |
| Span (raw clock) | 2013-10-09 → 2014-10-01 | 2014-06-27 → 2015-07-10 |
| Unparsable timestamps | 0 | 0 |
| `Time` vs `Unix` (read as UTC) | ≤ 1 s apart (rounding) | ≤ 1 s apart |
| Rows going backwards in time | 1 (clocks going back, 2013-10-27) | 0 |
| Duplicate timestamps | 1,004,404 | 14,755 |
| … identical rows | 884,307 | 393 |
| … conflicting values | 120,097 | 14,362 |
| Median / p99 interval between distinct timestamps | 7 s / 16 s | 7 s / 9 s |
| Gaps > 5 min / > 1 h / > 1 day | 380 / 14 / 3 | 72 / 19 / 10 |
| Hours inside gaps > 5 min | 1,280 h | 889 h |
| Missing (NaN) aggregate / appliance cells | 0 % / 0 % | 4.6 % / 13.7 % |
| Negative values | 0 | 0 |
| Aggregate ≤ 0 W | 12 | 0 |
| Aggregate > 23 kW (max) | 26 (24,000) | 51 (29,159) |
| Appliance > 4,000 W (max) | 3,038 (98,301) | 911 (98,301) |
| Rows where some appliance > aggregate | 38,832 | 11,396 |
| Rows where sum of appliances > aggregate | 52,022 | 13,327 |

What the findings mean:

1. **Timestamps are UK local time, not UTC.**
   - Evidence in the raw data:
     - Part1 jumps back from 01:59:59 to 01:00:01 on 2013-10-27, exactly
       when the clocks went back.
     - Both parts have a 1-hour hole when the clocks went forward:
       Part1 at 00:59:58 → 02:00:02 on 2014-03-30, and Part2 on 2015-03-29.
   - Evidence against the official cleaned data: when the raw `Unix` is
     treated as `Europe/London` and converted to UTC, the 1-min aggregate
     matches the official cleaned data with correlation 0.999 in both winter
     and summer 2014.
   - The readme's "UNIX TIMESTAMP (UCT)" is therefore misleading for the raw
     files.
2. **Part1 and Part2 overlap for ~95 days** (2014-06-27 to 2014-10-01) and
   do not fully agree.
   - The median per-minute difference is small (1.3 W).
   - But on 19 of 89 overlap days the daily correlation is < 0.6, because
     Part2's clock is 5-7 min behind Part1 on those days. On 2014-08-03 the
     correlation is 0.10 at lag 0 and 0.96 after a 5-min shift, steady
     through the day.
3. **Duplicates come in two kinds.**
   - Part1 mostly writes the same reading several times (884 k identical rows).
   - Part2 splits one poll across two rows with the same `Unix` second, each
     row filling different sensors and leaving the rest as NaN.
4. **Irregular sampling.** Logging is change-driven and the sensors are not
   synchronised. The typical step is ~7 s, but many readings share a second,
   and there are hundreds of gaps over 5 minutes.
5. **Impossible values.**
   - **Appliance readings above 4,000 W are glitch codes, not loads.** The
     most common values are 8192, 4096, 4160, 16384, 98301 and 32767, which
     are powers of two or near them.
     - The ceiling is physical: a UK 13 A plug delivers at most
       13 A × 240 V ≈ 3.1 kW.
     - The official cleaning uses the same 4,000 W limit.
   - **Aggregate readings top out at a repeated 24,000 W** (62 times), which
     looks like a sensor cap.
     - A UK home's 100 A main fuse allows about 100 A × 230 V ≈ 23 kW.
   - **Aggregate = 0 W** (12 rows, Part1) matches the readme's Part1
     convention that unavailable sensors were "set to 0". A whole house
     never truly draws 0 W.
6. **Appliances exceeding the aggregate.**
   - This happens at sample level, which is expected from unsynchronised
     sensors.
   - After 1-min averaging the sum of appliances exceeds the aggregate in
     only 0.77 % of minutes.

## 3. Raw House 1: cleaning pipeline

Run: `.venv/bin/python src/clean_raw_house1.py` (~1 min).
Output: `data/clean/house1_raw_cleaned_1min.csv` (920,031 rows, 1-min, UTC).

| Step | Rule | Why | Effect |
|---|---|---|---|
| a. Sort | Stable sort by `Unix` | Fixes the out-of-order row; stability keeps file order among equal timestamps, so "last" means "latest written" | 1 row reordered |
| b. Overlap | Use Part1 up to its last timestamp, then Part2 | Part2's clock is off by 5-7 min on ~1 day in 5 of the overlap; Part1 agrees with the official cleaned data | 945,403 Part2 rows not used |
| c. Time zone | `Unix` → `Europe/London` local → UTC; drop ambiguous (clocks-back) times | Puts every house and every season on one clock; the repeated clocks-back hour cannot be split reliably | 2,185 rows dropped (2013-10-27 and 2014-10-26, 01:00-02:00) |
| d. De-duplicate | One row per second: **last non-missing value per column** | Merges Part2's split rows without losing sensors; for Part1 conflicts, the latest write wins | 1,015,931 rows merged |
| e. Invalid values → NaN | Aggregate ≤ 0 or > 23,000 W; appliance < 0 or > 4,000 W | Physical limits (see §2.5); marked missing rather than zero so they are not mistaken for "off" | 67 aggregate, 3,228 appliance readings |
| f. Resample | 1-min mean of readings, labelled by the minute's start (UTC) | Required resolution; with ~7 s sampling a simple mean is close to a time-weighted mean | 920,031 minutes |
| g. Short gaps | NaN runs of **≤ 5 min** filled by holding the last value | REFIT logs on change, so a few missing minutes most likely mean "unchanged" | 802 aggregate, 13,328 appliance minutes filled |
| h. Long gaps | Runs > 5 min left NaN; `outage` = aggregate missing; `aggregate_filled` marks filled minutes; `sub_gt_agg` = sum of appliances > aggregate | Filling hours or days would invent consumption | 409 outages, 2,026 h (13.2 % of minutes) |

Output columns: `timestamp_utc`, `aggregate`, the nine named appliance
channels, `aggregate_filled`, `outage`, `sub_gt_agg`.

**Outages longer than one day** (aggregate missing, UTC):

| Start | Days |
|---|---|
| 2013-11-07 10:04 | 1.1 |
| 2014-01-24 01:57 | **41.6** (the "February 2014" gap in the readme) |
| 2014-08-30 11:01 | 5.0 |
| 2014-10-27 00:06 | 1.6 |
| 2014-12-18 10:29 | 1.0 |
| 2015-03-15 10:03 | 1.3 |
| 2015-03-22 08:16 | 2.3 |
| 2015-03-31 03:23 | 1.5 |
| 2015-04-03 00:44 | 4.4 |
| 2015-05-10 22:37 | 8.6 |
| 2015-05-24 09:10 | 2.1 |
| 2015-06-10 12:20 | 7.5 |

**Validation against the official cleaned House 1.** Correlation of
1-min aggregates at lag 0:

| Period | Correlation |
|---|---|
| Dec 2013 - Jan 2014 | 0.999 |
| Apr - Jun 2014 | 0.999 |
| Jul - Sep 2014 (overlap) | 0.999 |
| Nov 2014 - Jan 2015 | 0.998 |

For Apr - Jun 2015 the correlation is 0.04 at lag 0 and **1.00 at a
60-minute shift**: the official cleaned data appears not to have applied the
daylight-saving correction in summer 2015. This matters for Phase 3 (see §4).

### Figures

![Before/after overview](reports/figures/house1_before_after_overview.png)

*Daily mean of the aggregate, fridge and washing machine, before (raw
readings averaged per minute, no cleaning) and after cleaning.*
- The aggregate barely changes, because only 67 readings were invalid.
- The fridge's raw daily means spike up to ~115 W because of glitch codes;
  the cleaned series stays at a steady 15-25 W.
- Red bands are aggregate outages of at least 1 hour, left unfilled. The
  largest is Jan - Mar 2014.

![Before/after zoom](reports/figures/house1_before_after_zoom.png)

*One day (2014-09-30, chosen by the script as the washing-machine day with the
most glitch readings): raw readings (grey dots, shifted to UTC) vs the
cleaned 1-min series (blue).*
- The fridge's ~70 W compressor cycles survive unchanged.
- A ~10-minute block of washing-machine readings at ~4.1 kW (codes 4096 and
  4160) lies above the 4,000 W limit and is removed. Because that run is
  longer than 5 minutes, it is left as a gap rather than filled.

## 4. Remaining concerns

- **The clocks-back hour is dropped, not repaired.** Two hours of data are
  lost (2013-10-27 and 2014-10-26, 01:00-02:00). In Part1 the two copies
  could be separated by file order, but this was not worth the complexity.
  Part2 does not even contain a second copy of that hour.
- **Official cleaned data: summer 2015 and forward-filled outages.**
  Phase 3 confirmed two issues with the cleaned set and handled both
  (RESULTS.md §1.2):
  - It is still UK local time from 2015-03-29 onwards: all 19 houses have a
    1-h hole at the 2015 clocks-forward change. Timestamps are moved back 1 h.
  - Its forward-filling turns sensor drop-outs into flat lines lasting up to
    21 days. Values repeated to the watt for ≥ 10 min are set to missing,
    which affects 1-15 % of minutes per house.
- **Appliance channels may not hold the stated appliance.** On some days the
  "fridge" channel draws 1-2 kW for minutes at a time, which a fridge cannot
  do. The readme warns that occupants may have moved the monitors. This was
  not corrected.
- **Isolated single-sample spikes below the limits** (e.g. a lone 2 kW
  washing-machine reading with no matching rise in the aggregate) are kept.
  They are averaged into the 1-min means.
- **Sub-metering exceeding the aggregate** is flagged (`sub_gt_agg`, 0.77 %
  of minutes) but not removed. This follows the readme's advice that such data
  "should be discarded or noted".
- **Gap filling assumes "unchanged".** The 5-min hold could miss short
  events such as a kettle boil that fell into a gap. Only 0.09 % of aggregate
  minutes were filled.
- **The 1-min mean blurs spikes.** Sub-minute peaks such as appliance switch-on
  surges are smoothed. This is fine for washing-machine cycles lasting tens
  of minutes.
