# Undoing the AI undersell on extremes: a simple, tested correction

Dec 28, 2026. Builds on the 406-airport stress test in this repository ([README](../README.md), [WRITEUP](../WRITEUP.md)).

## Bottom line

A one-step quantile stretch, learned from a small table per model, makes AI forecasts warn of each airport's
top 5% heat, cold and wind days much better, and it works at airports and on days it never saw. After the
stretch, AIFS and GraphCast-GFS warn better than IFS and GFS do as issued, and as well as or better than the
same physics models given the same correction. AIGFS ends up level with GFS on cold and wind, or slightly ahead, and a little
behind it on heat. The cost is more false alarms and ordinary-day errors about 0.1 °C (0.1 to 0.2 m/s for
wind) larger than a plain bias fix, though still smaller than the raw forecast's. A standard least-squares
correction (the usual MOS approach) does the opposite on extremes: it pulls forecasts toward normal and
loses most of the wind warnings.

![before and after](figures/ets_before_after.png)

## Why a correction can help

The stress test found the AI models spot extreme days as often as the physics models but undersell their
size, and GraphCast-GFS most of all. Part of that is shared by every gridded model: a 25 km grid box varies
less from day to day than a runway sensor. Within a month at one airport, observed day-to-day spread is larger
than the forecast's by about 9 to 12% (max temp), 13 to 18% (min temp) and 27 to 41% (wind) for AIFS,
IFS and GraphCast-GFS, against 10% for GFS wind. AI wind is the most squashed. A correction that restores the
observed spread should bring the extremes back.

## What was tested

Each method works per model, per variable (max temp, min temp, max wind, scored at 00/06/12/18 UTC as in the
stress test) and per lead day (1, 3, 5).

| Method | What it does | What a user needs at their site |
| --- | --- | --- |
| As issued | the raw forecast | nothing |
| Shift | removes the model's usual seasonal offset at the site | the site's observed normals and the model's own back runs there |
| Regression | least-squares fit of observed anomaly on forecast anomaly (classic MOS) | same, plus a pooled fit |
| Stretch (local) | quantile-maps the forecast's anomaly distribution onto the observed one at that site | same as Shift |
| Stretch (pooled) | the same map, learned once across other airports; one small table per model | same as Shift, plus `correction_table.csv` |

None of these need forecasts and observations matched day by day at the user's site, only each one's own history.

**Honest test design.**
- **Days:** trained on Mar 2024 to Dec 2025, scored on 2026 (AIFS, IFS, GFS). AIGFS has no 2025 operational
  runs, so its correction was trained on NOAA's 2025 AIGFS test runs and scored on the operational runs of
  Apr to Dec 2026, a realistic "train on test runs, apply to the live model" case. GraphCast-GFS exists only
  to Dec 18, 2025 (see the note below), so it was trained on Apr 2024 to Mar 2025 and scored on Apr to Dec 18, 2025,
  with GFS corrected the same way for that comparison.
- **Airports:** the 406 airports were split at random into two halves within Europe and the US. Pooled tables
  learned only from half A. Everything is scored on the 203 half-B airports.
- **Events:** a day beyond the airport's own 95th percentile of the training years (hot, windy) or below its 5th
  (cold), and the same at 99/1. The same fixed threshold applies to the observation and to every forecast, so
  an undersold forecast misses the event and an oversold one raises a false alarm.
- **Scores:** equitable threat score (ETS; 0 = no skill, 1 = perfect), hit rate, false alarm ratio, frequency
  bias, error on observed events, error on forecast events, and mean absolute error on ordinary days.
  Ranges are 90% bootstrap intervals that resample whole weeks.

## Results (held-out airports, held-out days, top 5% events, day 3)

| | Hot: ETS raw to stretched | Cold | Windy |
| --- | --- | --- | --- |
| AIFS (2026) | 0.43 to 0.57 | 0.59 to 0.63 | 0.11 to 0.27 |
| IFS, same days | 0.43 to 0.53 | 0.57 to 0.60 | 0.13 to 0.26 |
| GraphCast-GFS (Apr to Dec 2025) | 0.33 to 0.47 | 0.35 to 0.44 | 0.07 to 0.23 |
| GFS, same days | 0.36 to 0.45 | 0.28 to 0.39 | 0.15 to 0.20 |
| AIGFS (Apr to Dec 2026) | 0.40 to 0.47 | 0.32 to 0.46 | 0.16 to 0.20 |
| GFS, same days | 0.40 to 0.49 | 0.27 to 0.44 | 0.16 to 0.19 |

1. **Stretched AI beats raw physics everywhere.** Gains over the raw physics partner at day 3: AIFS +0.14 hot,
   +0.06 cold, +0.14 wind; GraphCast-GFS +0.12, +0.15, +0.08; AIGFS +0.07, +0.18, +0.04 (all 90% ranges above zero).
2. **The stretch helps AI more than physics, so the gap mostly closes or flips.** With both corrected, AIFS
   beats IFS on heat (+0.04 at day 3, +0.055 at day 5) and cold (+0.02), and ties or edges it on wind. GraphCast-GFS beats
   GFS on cold (+0.05) and wind (+0.03) and edges it on heat (+0.02). AIGFS ties or edges GFS on cold and wind but trails
   on heat (−0.05 at day 1, −0.03 at day 3), possibly because its correction came from earlier test runs.
3. **The stretch is what does it, not just the bias fix.** Beyond the Shift alone, it adds +0.05 to +0.10 ETS on
   AIFS and GraphCast-GFS wind and 0 to +0.07 on temperature. GraphCast-GFS wind at day 3 goes from 0.07 as issued
   to 0.15 with the Shift and 0.23 with the stretch. AIGFS, already the least squashed, gains little on wind (+0.02 or less).
4. **One pooled table works anywhere.** The pooled stretch, learned on other airports, usually scores within 0.01 to 0.02
   of the airport's own local fit.
5. **Same story for rarer events.** At each airport's top 1%, stretched AIFS beats raw IFS by +0.10 (hot and wind)
   and +0.04 (cold) at day 3, and stretched GraphCast-GFS beats raw GFS by +0.16 on heat.
6. **Least squares is the wrong tool for extremes.** The regression has about the smallest all-day errors but shrinks forecasts
   toward normal: at day 3 it catches 17% of AIFS windy events against 45% for the stretch, and it is worse than
   the Shift alone at every top-1% wind cell.

**What it costs.**
- **More false alarms:** for AIFS at day 3, compared with the Shift alone, the false alarm ratio rises from 0.17 to
  0.22 on heat and 0.37 to 0.54 on wind, while the hit rate rises from 0.65 to 0.71 and 0.24 to 0.45. Forecast events
  now come out about right in number (0.9 to 1.0 forecast events per observed one; raw AIFS: 0.65 on heat, 0.22 on wind).
- **Overshoot when it calls an extreme:** on days the stretched AIFS forecasts a top-5% heat day, it averages 0.7 °C
  too hot (the Shift alone: 0.1 °C).
- **Ordinary days:** mean absolute error rises by 0.07 to 0.13 °C over the Shift alone (0.10 to 0.17 m/s for wind),
  but stays 0.06 to 0.4 below the raw forecast's.

So the stretch suits warnings and thresholds, where missing an extreme costs more than a false alarm. For a
best single number on an ordinary day, the Shift is enough.

## Caveats

- One to two years of training data per model. AIFS training spans its switch from the experimental model to
  AIFS Single (Feb 2025), and AIGFS's correction comes from a development version.
- The GraphCast-GFS test covers Apr to Dec 2025 only, with few cold events (598 at the 5% level).
- Scored at synoptic hours, not true daily max/min, and on airports only.
- The thresholds and corrections assume the station record is homogeneous; a moved or replaced sensor breaks that.

## Note: GraphCast-GFS files after Dec 18, 2025

NOAA's registry page says its GraphCast-GFS bucket carries AIGFS output from Dec 19, 2025 on. This check found
the Mar to May 2026 files in that bucket match operational AIGFS to within 0.02 °C and 0.002 m/s, so they are
AIGFS too, not only the Dec 19 to Feb 28 span the stress test first dropped. The stress test's results in this repo
now cut GraphCast-GFS at Dec 18, 2025. That makes its damping slightly larger, not smaller: wind on the windiest days
−1.27 m/s at day 1 in Europe (was −1.13) and −0.93 in the US (was −0.77); heat −0.44 °C at day 3 in Europe (was
−0.42). The conclusions stand.

## How to use it

```
python3 correction/scripts/22_apply.py correction/correction_table.csv aifs max_temp 3 obs_history.csv model_history.csv new.csv out.csv
```

Each CSV has columns `date,value`. `obs_history` is the site's observed record of that quantity, `model_history`
the model's past forecasts for the site at that lead (two years or more each), `new` the forecasts to correct.
The script fits seasonal normals for both, turns the forecast into a standardized anomaly, maps it through the
table and converts back. It reproduces the tested numbers to within 0.001 °C.

## Files

- `correction_table.csv`: pooled quantile maps (standardized anomaly, model to observed) per model, variable and lead,
  learned on half-A airports before the test periods. Also the regression coefficients, for comparison.
- `scripts/20_build.py` builds every method; `21_score.py` scores them; `22_apply.py` applies the table at any site;
  `23_figure.py` draws the figure.
- `results/scores_all.csv`: every score by region (all, Europe, US), pair, variable, threshold, lead, model and method.
- `results/comparisons_all.csv`: differences with 90% week-bootstrap ranges.

To rebuild: run the stress test's `scripts/14_score_europe.py` for both regions to get the paired forecast files, then
```
python3 correction/scripts/20_build.py europe_pairs.parquet us_pairs.parquet out/test_corrected.parquet 2026-01-01 ifs,aifs,gfs,aigfs
python3 correction/scripts/20_build.py europe_pairs.parquet us_pairs.parquet out/test_corrected_graphcast.parquet 2025-04-01 gfs,graphcast
python3 correction/scripts/21_score.py out/test_corrected.parquet europe_pairs.parquet us_pairs.parquet out main
python3 correction/scripts/21_score.py out/test_corrected_graphcast.parquet europe_pairs.parquet us_pairs.parquet out graphcast
```
