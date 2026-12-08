# Recommendation: washing-machine insight from whole-home meter data

*For a distribution utility. Evidence: 8 UK homes from the REFIT study
(2013-2015), 1-minute data. Details in [RESULTS.md](RESULTS.md).*

## What the model does

It estimates washing-machine power from the whole-home reading alone,
minute by minute. On two homes it had never seen:

- **It finds when washes happen.**
  - One home: 82 % of washes found, and 78 % of detected washes were real.
  - The other home: every wash found, but with many false alarms.
- **Daily washing energy is more accurate than the alternatives:**
  - errors of 0.22 and 0.45 kWh/day;
  - against 0.38-0.68 kWh/day for "assume it's off";
  - and 0.58-0.62 kWh/day for an average hourly usage profile.
- **A wider check agrees.** Each of the 8 homes was predicted by a model
  trained on the other 7. The model had the lowest daily-energy error in all
  8, about 40 % below the simple alternatives on average. In 7 of the 8 it
  also reported 2-6× more washes than really happened.
- **It under-estimates heavy days,** and in homes with other large heating
  loads it reports washes that did not happen.

## Suitable uses, and limits

**Suitable:**
- **Aggregate insight across many homes:** what share of washing happens in
  the evening peak, typical number of washes per week, and seasonal changes.
- **Ranking or targeting homes** for a programme, for example finding likely
  evening washers.
- **Rough monthly washing-machine energy** in customer reports, with a clear
  "estimate" label.

**Not suitable:**
- Billing, or any decision about an individual based on a single day.
- Exact kWh figures.
- Homes with electric showers, immersion heaters or storage heaters, unless
  they are validated first.
- Real-time alerts: the model uses data from after each minute.

## Opportunity: shift evening washing out of the peak

- **The pattern:** 18 % of washes start between 17:00 and 20:00, the local
  network peak. In one home it is 38 %.
- **Why washing machines are a good target:**
  - Each wash draws about 2 kW for 10-30 minutes. That heating block is 78 %
    of a wash's energy.
  - Most machines have a delay timer.
- **The offer:** identify likely evening washers and offer a time-of-use
  tariff or a simple "use the delay timer" nudge.
- **Expected outcome:** load is shifted, not saved. The washing machine is
  only 3-7 % of household electricity, so the value is in peak reduction.

**How to measure it.** Run a randomised trial: randomly assign targeted
homes to *nudge* or *control*.
- **Primary outcome:** each home's average 17:00-20:00 consumption on
  weekdays. This comes straight from the meter, so it does not depend on the
  model being right.
- **Secondary outcome:** the model's estimated share of washes starting in
  the peak, checked against a small sub-metered sample of homes.
- **Analysis:** difference-in-differences against the 3 months before the
  nudge.
- **Success:** a statistically significant drop in peak-window load in the
  nudge group, with no rise in total consumption.

## Limitations

- **Overlapping signatures.**
  - Any heating element (shower, oven, immersion heater, dishwasher, tumble
    dryer) can look like a washing machine. This caused most false alarms.
  - A wash that runs alongside a big load gets missed.
  - Eco and cold washes, which have no heating block, are hard to see at all.
- **Missing data.** 12-27 % of minutes were missing per home, including a
  6-week outage. The official "cleaned" data also hid outages as flat lines
  and still had a 1-hour clock error in 2015. Both are fixed here, but they
  show that meter data needs checks before modelling.
- **Household differences.**
  - Routines differ (morning, evening, night, weekends), and so do cycle
    length (41-120 min) and energy (0.3-0.8 kWh).
  - Accuracy varies strongly between homes: on/off F1 ranged from 0.31 to
    0.76 across 8 held-out homes. Eight homes is still a small evidence base.
- **UK → India.** These are 20 UK homes. Indian homes differ:
  - many washing machines have no internal heater, especially top-loaders
    and semi-automatics, which removes the clearest signature;
  - electric water heaters (geysers), air-conditioners and pumps add 1-3 kW
    loads that look like it;
  - voltage fluctuations and backup inverters distort the readings.
  - The model would need retraining and validation on sub-metered Indian
    homes before use.

## With only 15- or 30-minute smart-meter data

A 15- or 30-minute meter reports average power over each interval.
- **The signature disappears.** A wash's 10-30 minute heating block falls
  inside one or two readings and gets averaged with everything else on in
  that interval. The features this model relies on (switch-on steps, how
  long the high load lasts, the low-power tail) cannot be seen at all.
- **A wash looks like any other ~1 kWh of use,** such as a shower, cooking or
  a heater.
- **Timing becomes uncertain** by up to half an hour.
- **Two loads in the same interval** cannot be separated.
- **What is realistic:**
  - statistical estimates over weeks or months, e.g. "this home probably
    uses a washing machine 4-6 times a week";
  - group-level shares across many homes, ideally combined with surveys or a
    small sub-metered panel for calibration.
- **What is not realistic:** wash-by-wash or day-by-day detection. The peak
  analysis above would have to work at the level of the whole home.
