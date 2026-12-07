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

### 1.3 Things to verify once the archives are extracted

- **Date coverage per house:** the readme says "2013 - 2014", but some
  appliance-change notes are dated 2015 (e.g. House 13 "Changes 25 Mar 2015",
  House 16 "Change 7 Apr 2015"). Actual coverage will be measured from the
  files, not assumed.
- **Sampling interval:** "8-second interval" vs "polled every 6-8 seconds" and
  "only recorded when there was a change in load". The real interval
  distribution will be measured in Phase 2.
- **Raw-data readme / column layout:** the raw archive's own documentation
  (if any) and whether the raw House 1 channels match the clean channel order.
- **Timestamp time zone:** the readme says "UNIX TIMESTAMP (UCT)" and that the
  clean set was corrected for daylight saving; the raw set presumably was not.

_Sections 2+ (raw House 1 quality findings and cleaning) are added in Phase 2._
