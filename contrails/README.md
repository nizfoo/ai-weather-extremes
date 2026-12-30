# Contrail humidity: can AI weather models find ice-supersaturated air at cruise levels?

Round 6 of the AI weather extremes stress test, Dec 29 2026.

Persistent contrails form only in ice-supersaturated air (ice relative humidity, RHi, of 100 % or more) that is cold enough,
so contrail avoidance depends on forecasting humidity at 200-300 hPa. A 2026 review of contrail prediction
(Zhu et al., ACP 26, 18261-18299) says the coupling of AI weather models to contrail work still needs evaluation.
This round scores ECMWF AIFS, NOAA AIGFS and GraphCast-GFS against their physics counterparts, ECMWF IFS and NCEP GFS,
on that humidity, against two years of European radiosondes.

![summary](figures/contrail_humidity.png)

## Has this been done?

I found no published comparison of AI weather models' upper-tropospheric humidity or ice supersaturation against
observations (searched Dec 29 2026). Closest work:
- Zhu et al. 2026 (ACP review above) flags AI weather coupling as unevaluated.
- arXiv 2612.02723 (Dec 2026): observation-space checks of AIFS and NeuralGCM in JEDI, 30 forecasts in July 2026,
  including humidity-sensitive satellite channels; no ice supersaturation or contrail analysis.
- AIFS 1.1 paper (GMD 2026): specific humidity at 200-300 hPa is a trained variable, but no humidity scores are given in the text.
- Hofer et al. 2024: ERA5 reanalysis against IAGOS aircraft humidity (reanalysis, not AI forecasts).

## Data and method

- **Observations:** NOAA IGRA v2 radiosondes, 81 stations in 31 European countries and territories, Greenland to Cyprus (Russia, Belarus, Turkey and North Africa left out),
  00 and 12 UTC, standard levels 200, 250 and 300 hPa, Jan 2025 to Dec 2026. Humidity comes as dew point depression;
  RHi = e_w(Td) / e_i(T) with Murphy & Koop (2005) saturation pressures (dew point is defined over water by WMO convention).
- **Forecasts:** 00 UTC runs, day 1 (24/36 h), day 3 (72/84 h), day 5 (120/132 h), specific humidity and temperature at the
  three levels on the 0.25 degree grids, interpolated to each station. RHi computed the same way for every model.
  - IFS and AIFS: ECMWF open data (AIFS = "aifs" before Feb 25 2025, "aifs-single" after). All five models output humidity at these levels.
  - GFS: NOAA GFS 0.25 degree.
  - GraphCast-GFS: Jan 1 to Dec 18 2025 only (later files in NOAA's GraphCast-GFS folders are AIGFS output).
  - AIGFS: NOAA dev-2.5 test runs Jan 2025 to Feb 2026, operational AIGFS from Apr 22 2026 (no files Mar 1 to Apr 21).
- **Scores:** RHi bias, mean absolute error and correlation; for ice-supersaturated regions (ISSR, sonde RHi >= 100 %),
  hits, misses, false alarms and the equitable threat score (ETS).
  - "Face value": the model calls ISSR when its own RHi >= 100 %.
  - "Calibrated": each model's threshold (per lead and level) is set so it calls ISSR as often as the sondes report it,
    fitted on odd months and tested on even months and the other way round, so every score is out of sample.
- AI vs physics comparisons are paired on identical station, level and forecast cases, with 90 % ranges from 200 bootstrap
  resamples of forecast days.

## Findings

1. **GFS never forecasts ice supersaturation.** Its RHi at 200-300 hPa stops at 100 % (0.001 % of cases above), so taken
   at face value it catches none of the 8.4 % of sonde reports that are supersaturated.
2. **Taken at face value, only IFS is usable.** IFS calls ISSR 11 % of the time and catches 48 / 38 / 29 % of it at day 1 / 3 / 5
   (ETS 0.21 / 0.14 / 0.09), with two-thirds (day 1) to four-fifths (day 5) of its calls false.
3. **AIFS undercalls ISSR badly, and worse with lead time.** It calls ISSR 3.4 / 1.4 / 0.9 % of the time and catches
   16 / 5 / 3 % (ETS 0.10 / 0.04 / 0.02). This is the same "undersell" pattern found for heat, cold and wind in earlier rounds:
   the AI model smooths toward the middle and rarely pushes humidity over saturation. GraphCast-GFS does the same
   (ETS 0.07 / 0.04 / 0.02). AIGFS calls more (3.7-4.2 %) and holds up a little better (ETS 0.10 / 0.07 / 0.05).
4. **But AIFS knows where the humid air is.** Its RHi error is lower than IFS's at every lead (mean absolute error
   12.6 / 15.4 / 19.4 vs 12.8 / 17.4 / 22.8 points), and once each model's threshold is calibrated, AIFS is the best ISSR
   forecaster tested: ETS 0.21 / 0.17 / 0.12 vs IFS 0.19 / 0.13 / 0.08 (paired difference +0.02 / +0.04 / +0.04, 90 % ranges
   all above zero). Calibrated AIFS catches 40 / 35 / 28 % of sonde ISSR vs IFS 38 / 29 / 22 %, with fewer false calls.
   The calibrated AIFS threshold is RHi of about 97 / 94 / 92 % at day 1 / 3 / 5; for IFS it is about 102.5 %.
5. **NOAA side:** calibrated GraphCast-GFS beats GFS at day 3 and 5 (0.16 vs 0.13, 0.11 vs 0.08), level at day 1.
   Calibrated AIGFS is slightly behind GFS at day 1 (0.17 vs 0.19), level at day 3 and 5.
6. **AIGFS produces impossible humidity now and then.** About 0.05-0.08 % of AIGFS values exceed 160 % RHi (above the
   level where ice forms on its own; highest 781 %), mostly in the 2025 test runs (0.07-0.08 %) and less in the operational
   version (0.01-0.02 %). No other model does this. Operational AIGFS also calls ISSR less often than the test runs
   (1.4-2.0 % vs 4.9-5.4 %) but ranks humid air better at day 1.
7. **Results hold up** when the sonde ISSR line is dropped to 95 % RHi (a test for sonde dry bias), when only air at
   -40 C or colder is scored (roughly where jet contrails can persist), and across the 2025 and 2026 AIFS versions.
   By level, AIFS's face-value undercall is worst at 300 hPa (calls 0.9 % vs sondes 13.4 % at day 3).

**In plain words:** for contrail avoidance, raw AIFS, GraphCast-GFS and GFS humidity can't be used as is; they would
miss most ice-supersaturated air, and GFS would miss all of it. IFS works as is. AIFS becomes the best of the five,
if a contrail system lowers its supersaturation threshold to the low-to-mid 90s and recalibrates by lead time.

## Caveats

- **Sonde humidity at cruise levels is imperfect.** Radiosonde sensors read dry at very cold temperatures, and TEMP messages
  code dew point depression in whole degrees above 5 C. Only 8.4 % of sonde reports are supersaturated, likely an
  undercount compared with aircraft (IAGOS) climatologies. Calibrated thresholds inherit the sondes' calibration; a
  contrail system should calibrate against aircraft humidity instead. The 95 % test above shows the ranking does not depend on this.
- A sonde is one point, a model value a 0.25 degree box; sonde drift (often 20-50 km by 250 hPa) is ignored.
- 200 hPa is often in the stratosphere over northern Europe, where ISSR is rare (2.9 % of reports).
- Only 00 UTC runs, deterministic forecasts, Europe, 00/12 UTC sondes. ETS values of 0.1-0.2 are low for every model:
  ISSR is hard to forecast at points, as known from physics models.
- AIGFS mixes test runs and operational versions; GraphCast-GFS covers 2025 only.

## Files

- `scripts/40_sondes.py` radiosonde download and extraction (IGRA v2); `41_fetch_ua.py` forecast extraction;
  `42_backfill_aifs.py` AIFS runs missing from the Google mirror (Jan 8 - Feb 28 2025), from ECMWF's AWS copy;
  `43_pairs.py` matching and RHi; `44_score.py` scores; `45_figure.py` figure.
- `results/scores_by_model.csv` every model on its own cases, by subset, lead and level; `results/paired.csv` AI vs physics on
  shared cases with bootstrap ranges; `results/rhi_hist_day3.csv`; `results/sites.csv` (radiosonde stations).
- Large rebuildable files (sonde extract, forecast extracts, matched pairs) stay out of the repo.

## Reproduce

```
pip install eccodes pandas numpy requests matplotlib pyarrow
# station candidates: IGRA station list (doc/igra2-station-list.txt), lat 34-72, lon -25 to 42, active 2024-2026
python3 scripts/40_sondes.py eu_candidates.csv sondes_raw.csv work/ 2024-12-25
for m in ifs aifs gfs; do python3 scripts/41_fetch_ua.py $m results/sites.csv fc/fc_$m.csv 2025-01-01 2026-12-26 6; done
python3 scripts/41_fetch_ua.py graphcast results/sites.csv fc/fc_graphcast.csv 2025-01-01 2025-12-18 6
python3 scripts/41_fetch_ua.py aigfs_hc results/sites.csv fc/fc_aigfs_hc.csv 2025-01-01 2026-02-28 6
python3 scripts/41_fetch_ua.py aigfs results/sites.csv fc/fc_aigfs.csv 2026-03-01 2026-12-26 6
python3 scripts/42_backfill_aifs.py aifs results/sites.csv fc/fc_aifs.csv 2025-01-01 2026-12-26 3
python3 scripts/43_pairs.py sondes_raw.csv fc pairs.parquet
python3 scripts/44_score.py pairs.parquet results
python3 scripts/45_figure.py results figures/contrail_humidity.png
```
