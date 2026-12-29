# AI weather models on European windstorm gusts

Question (from a Met Office preprint, EGUsphere egusphere-2026-8059, Dec 24 2026, which found GraphCast, Pangu and
FastNet get 50 strong Atlantic storms' structure right but make them too weak): do the AI models running now undersell
windstorm winds at real airports, and does yesterday's quantile stretch fix it for gust warnings?

## Data
- **Observations:** METARs from Iowa Environmental Mesonet for 214 European airports (same set as the Europe round),
  Mar 2024 - Dec 27 2026. Daily *peak gust* = highest of (sustained, gust) over all reports; also sustained wind at
  00/06/12/18Z. Faults removed: sustained > 45 m/s, gusts > 2.5x and > 15 m/s above the mean wind, isolated spikes,
  other stations' reports. (`scripts/31_obs_gust.py`)
- **Storms:** a *storm hit* is an airport-day at or above that airport's 98th-percentile peak gust and >= 18 m/s; a storm
  day has hits at 12+ airports; consecutive days form one event. 49 events, 1,584 hits at 201 airports. 26 events carry
  national-service names (Nelson, Kathleen, Kirk, Ashley, Bert/Conall, Darragh, Enol, Floriane, Éowyn, Floris, Amy,
  Benjamin, Bram, Johannes, Goretti, Chandra/Kristin, Dave, Austen/Boelo and others); the rest are real storms that
  only FU Berlin names. Claudia, Davide, Ingrid and Pierrick did not reach the 12-airport bar. (`scripts/33_events.py`,
  `results/events.csv`; `results/storm_names.csv` holds the name list and its sources)
- **Forecasts (00Z runs, leads 1, 3, 5 days):**
  - AIFS, AIGFS (NOAA dev-2.5 test runs Jan 2025 - Feb 2026, operational from Apr 2026), GraphCast-GFS (to Dec 18 2025):
    **none has a gust field.** Their predictor is the highest 10 m wind at 00/06/12/18Z. AIFS 100 m wind was tried too.
  - IFS: 10 m wind, and its gust field (ECMWF open data, from Nov 2024: hourly max at 3-hourly steps to day 3.75,
    3-hourly max after). GFS: 10 m wind and surface gust (instantaneous, 3-hourly).
  - AIFS runs missing from the Google Cloud mirror (Nov 2024, Jan-Feb 2025, including Éowyn) were filled from the
    AWS copy (`scripts/36_backfill_aifs.py`).

## Method
- **Weakness test (raw, like for like):** on storm hits, AI 10 m wind minus physics 10 m wind, minus the same pair's
  average gap at that airport in that month on non-storm days. Bootstrap resamples whole storms.
- **Correction:** per airport, lead and model, the forecast's k-th percentile is mapped onto the observed peak gust's
  k-th percentile (above the top training percentile it continues at the slope of its top 10%, clipped to 1-2).
  **Seasons are held out in turn** (S1 Mar 2024-Jun 2025, S2 Jul 2025-Jun 2026, S3 Jul-Dec 2026): every storm is
  scored with a correction that never saw it. Also a plain mean-offset "shift" for reference. (`scripts/34_score.py`)
- **Warning skill:** event = peak gust >= the airport's 98th percentile, or >= 25 m/s (50 kt). Equitable threat score
  (ETS), hits, false alarms. Head-to-head comparisons use identical airport-days with week-block bootstrap.
  (`scripts/35_compare.py`)

## Findings
1. **Only GraphCast-GFS runs weak on storms.** Beyond its usual gap, GraphCast-GFS's 10 m wind on storm hits was
   1.7 / 1.2 / 0.9 m/s below GFS at day 1 / 3 / 5 (90% ranges exclude zero; 2.2 m/s on the strongest quarter).
   AIFS was 0.25 m/s below IFS at day 1 (range -0.34 to -0.16) and level at days 3 and 5. AIGFS was level with GFS at
   days 1 and 3 and 0.5 m/s *stronger* at day 5. So the preprint's warning reproduces for GraphCast, not for the two
   AI models in operational use now.
2. **Every model undersells storms, physics included.** Of the observed jump in sustained wind on storm days, models
   show 57-94% (IFS 78% at day 1, AIFS 74%, GFS 93%, AIGFS 94%, GraphCast 70%). IFS's 10 m wind is itself ~1 m/s weaker
   than GFS's on storm hits. The physics gust fields also run low: IFS's raw gust field catches 32% of >= 25 m/s gusts
   at day 3 and GFS's 27%, issuing about half as many warnings as there are events.
3. **Raw AI output is useless for gust warnings** (ETS ~0: a 10 m mean wind almost never reaches gust thresholds).
   That is a missing product, not a weak model.
4. **Stretched AI beats the physics models' own gust fields** (held-out seasons, same airport-days):
   - AIFS stretched vs IFS gust field, >= 25 m/s: ETS 0.44 vs 0.36 (day 1), 0.37 vs 0.27 (day 3), 0.26 vs 0.18 (day 5);
     all 90% ranges exclude zero. At the airport 98th percentile: +0.01, +0.03, +0.04.
   - Against IFS's gust field *also* stretched, AIFS is behind at day 1 (-0.02 to -0.03), level at day 3, ahead at day 5
     (+0.03 to +0.05).
   - AIGFS stretched vs GFS gust field, >= 25 m/s: 0.40 vs 0.29, 0.33 vs 0.22, 0.25 vs 0.14 (day 1/3/5); vs GFS gust
     stretched still +0.04 to +0.06.
   - GraphCast-GFS stretched is level with or slightly ahead of GFS gust: its storm weakness is mostly a constant scale
     error that the stretch removes, because it still ranks storm days well.
   - AIFS 100 m wind does no better than its 10 m wind.
5. **What it costs: more false alarms.** Day 3, >= 25 m/s, 150k airport-days: AIFS stretched gets 666 hits and 539 false
   alarms; IFS's raw gust field gets 395 hits and 213 false alarms. That is 271 more storms caught for 326 more false
   alarms (false-alarm share 45% vs 35%). Against IFS gust stretched the costs are equal (659 hits, 617 false alarms).
6. **Gust size on storm hits is still low after the stretch:** mean error -1.7 / -2.3 / -4.4 m/s at day 1/3/5 for AIFS
   (IFS gust field raw -2.3 / -3.4 / -4.8). Mean absolute error at day 3: AIFS stretched 3.9 m/s vs IFS gust 4.3.
   The stretch fixes calibration on average; the very biggest storms remain undersold by every model.

## Caveats
- METAR gusts are 10-minute snapshots at report times (hourly or half-hourly), so true daily peaks are missed;
  every model is scored against the same snapshots.
- AI models are sampled 6-hourly, physics gust fields 3-hourly; IFS gust windows differ before/after day 3.75.
- Leads 1, 3 and 5 only; days 2 and 4 were not fetched.
- IFS gust in open data only from Nov 2024; AIGFS mixes test runs and operational versions (26 storms); GraphCast ends
  Dec 18 2025. Deterministic runs only. No Pangu or FastNet (no public operational archive).
- Thresholds use each airport's percentiles over the whole period (not only training seasons).
- Storm names are labels only; selection is objective. Some name dates come from Wikipedia season pages.

## Files
- `scripts/30_fetch_gust.py` gust / 100 m fields; `31_obs_gust.py` METAR gusts; `32_daily_predictors.py`;
  `33_events.py`; `34_score.py`; `35_compare.py`; `36_backfill_aifs.py`; `37_figure.py`
- `results/storm_paired.csv` (finding 1), `storm_capture.csv` (2), `detection.csv` and `compare_ets.csv` (3-5),
  `storm_error.csv` and `compare_storm.csv` (6), `per_storm_day3.csv` (per storm, day 3), `events.csv`, `storm_hits.csv`
- `figures/windstorm_summary.png`
- Not in the repo (rebuilt by the scripts): daily METAR gusts, gust-field extracts (~1 GB) and the held-out corrected
  forecasts.

## Reproduce
```
pip install eccodes pandas numpy requests matplotlib pyarrow
# airports and METARs as in the Europe round (scripts/10, 11): europe/obs/<ICAO>.csv, europe/candidates.csv
python3 windstorms/scripts/31_obs_gust.py europe/obs windstorms/results/stations.csv ws/obs_gust_daily.csv
python3 windstorms/scripts/33_events.py ws/obs_gust_daily.csv windstorms/results/storm_names.csv windstorms/results/stations.csv ws/events.csv ws/storm_hits.csv
python3 windstorms/scripts/30_fetch_gust.py ifs  windstorms/results/stations.csv ws/fc/fg_ifs.csv    2024-11-12 2026-12-27 16
python3 windstorms/scripts/30_fetch_gust.py gfs  windstorms/results/stations.csv ws/fc/gust_gfs.csv  2024-03-01 2026-12-27 16
python3 windstorms/scripts/30_fetch_gust.py aifs windstorms/results/stations.csv ws/fc/w100_aifs.csv 2024-03-15 2026-12-27 16
python3 windstorms/scripts/36_backfill_aifs.py aifs windstorms/results/stations.csv ws/fc/aifs_backfill.csv 2025-01-08 2025-02-28 4   # and 2024-11-14..2024-12-01
python3 windstorms/scripts/32_daily_predictors.py europe/fc ws/fc windstorms/results/stations.csv ws/pred_daily.parquet
python3 windstorms/scripts/34_score.py ws/pred_daily.parquet ws/obs_gust_daily.csv ws/storm_hits.csv ws/events.csv ws
python3 windstorms/scripts/35_compare.py ws/corrected.parquet ws/events.csv ws
python3 windstorms/scripts/37_figure.py ws windstorms/figures/windstorm_summary.png
```
`europe/fc` holds the 10 m wind extracts from the Europe round (`scripts/12_fetch_grid.py`).
