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
  for UK daylight savings" being needed for raw Part1. The exact extent of the
  shift inside raw House 1 is checked in Phase 2.
- **Raw Part1 has a few out-of-order rows** (0-26 per file; House 1 Part1: 1).
  The cleaned files have none.
- **Row counts:** raw 144.9 M rows (including the Part1/Part2 overlap) vs
  clean 119.5 M.
- **Sampling interval:** the readme says both "8-second interval" and
  "polled every 6-8 seconds", with rows written "only ... when there was a
  change in load". The first rows above are 14-15 s apart. The interval
  distribution is measured in Phase 2.

_Sections 2+ (raw House 1 quality findings and cleaning) are added in Phase 2._
