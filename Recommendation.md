# Recommendation: washing-machine insight from whole-home meter data

*For a distribution utility. Evidence: 8 UK homes from the REFIT study
(2013-2015), 1-minute data. Details in [RESULTS.md](RESULTS.md).*

## What the model does

It estimates washing-machine power from the whole-home reading alone,
minute by minute.

- **On two homes it had never seen:**
  - one home: 82 % of washes found, and 78 % of detected washes were real;
  - the other home: every wash found, but with many false alarms;
  - daily washing energy was off by 0.22 and 0.45 kWh/day, against
    0.38-0.68 for "assume it's off" and 0.58-0.62 for an average hourly
    usage profile.
- **Across all 8 homes,** each predicted by a model trained on the other 7:
  - the model had the lowest daily-energy error in every home, about 40 %
    below the simple alternatives on average;
  - in 7 of the 8 it also reported 2-6× more washes than really happened.
- **It under-estimates heavy days.**

## Suitable uses, and limits

- **Suitable:**
  - group-level insight, such as the share of washing in the evening peak or
    washes per week;
  - targeting homes for a programme;
  - rough monthly washing-machine energy, labelled as an estimate.
- **Not suitable:**
  - billing, or single-day figures for one home;
  - homes with electric showers, immersion or storage heaters, unless
    validated first;
  - real-time alerts, because the model uses data from after each minute.

## Opportunity: shift evening washing out of the peak

- **The pattern:** 18 % of washes start between 17:00 and 20:00, the network
  peak. In House 10 it is 38 %.
- **Why it is a good target:** a wash draws about 2 kW for 10-30 minutes.
  That heating block is 78 % of its energy, and most machines have a delay
  timer.
- **The offer:** identify likely evening washers and offer a time-of-use
  tariff or a "use the delay timer" nudge.
- **Expected outcome:** load is shifted, not saved. The washing machine is
  only 3-7 % of household electricity.
- **How to measure it:** a randomised trial, with targeted homes split into
  nudge and control groups.
  - **Primary outcome:** each home's weekday 17:00-20:00 consumption, read
    straight from the meter, so it does not depend on the model being right.
  - **Analysis:** difference-in-differences against the 3 months before the
    nudge.
  - **Success:** a significant drop in peak-window load, with no rise in
    total use.
  - **Secondary check:** the model's estimated peak share of washes, checked
    against a few sub-metered homes.

## Limitations

- **Overlapping signatures.** Any heating element (shower, oven, immersion
  heater, dishwasher) can look like a washing machine; this caused most false
  alarms. A wash that runs alongside a big load gets missed, and cold washes
  with no heating block are hard to see.
- **Missing data.** 12-27 % of minutes were missing per home, including a
  62-day (~9-week) outage in House 2. The official cleaned data also hid
  outages as flat lines and had a 1-hour clock error in 2015. Both are fixed
  here.
- **Household differences.** Routines differ, and so do wash length
  (41-120 min) and energy per wash (0.3-0.8 kWh). On/off accuracy (F1)
  ranged from 0.31 to 0.76 across the 8 homes, which is still a small sample.
- **UK → India.** REFIT covers 20 UK homes; the model was tested on 8.
  - Many Indian washing machines have no internal heater, which removes the
    clearest signature.
  - Water heaters (geysers), air-conditioners and pumps add look-alike
    1-3 kW loads.
  - Voltage fluctuations and backup inverters distort the readings.
  - The model would need retraining and validation on sub-metered Indian
    homes.

## With only 15- or 30-minute smart-meter data

A 15- or 30-minute meter reports only the average power in each interval.
- **The signature disappears.** A wash's 10-30 minute heating block falls
  inside one or two readings and is averaged with everything else on at the
  time. The switch-on steps, the length of the high load and the low-power
  tail can no longer be seen.
- **A wash looks like any other ~1 kWh of use,** such as a shower or cooking.
- **Timing becomes uncertain** by up to half an hour, and two loads in the
  same interval cannot be separated.
- **What remains realistic:** statistical estimates over weeks or months, or
  shares across groups of homes, ideally calibrated with surveys or a small
  sub-metered panel.
- **What is lost:** wash-by-wash and day-by-day detection.
