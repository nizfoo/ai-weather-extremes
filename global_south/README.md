# AI weather models on extremes outside Europe and the US

Dec 28, 2026. Same question as the Europe and US rounds: when the weather is at its most
extreme, do AI forecast models (ECMWF AIFS, NOAA GraphCast-GFS, NOAA AIGFS) undersell it more than the physics models
they replace (ECMWF IFS, NOAA GFS)? This time at airports in Africa, South Asia, Southeast Asia and the Pacific islands,
South America, and Central America and the Caribbean. These are the places where free AI forecasts are most often
offered as the way to get good forecasts, and where they have been checked least against real observations.

## Short answer

- **No region where the AI models fall apart.** Across 460 airports in 83 countries, AI-minus-physics gaps on extreme
  days are about the same size as in Europe and the US, or smaller. None is larger than 0.4 °C or 0.65 m/s at day 3
  except GraphCast-GFS on South American heat, which is explained mostly by GFS (see below).
- **ECMWF's AIFS undersells heat slightly more than IFS everywhere outside Europe.** On each airport's 10 hottest days,
  AIFS runs 0.20 °C cooler than IFS beyond their normal-day gap at day 3 (90% range 0.12 to 0.27), 0.26 °C in Africa and
  0.29 °C in Southeast Asia, and 0.28 °C on each airport's 3 hottest days. Europe showed no gap (+0.07); the US showed
  −0.30. So "AIFS matches IFS on heat" is a European result, not a global one. Small, but consistent across regions and leads.
- **AIFS's warm cold-night problem from the US round does not appear here** (−0.06 °C, i.e. AIFS slightly colder and
  closer to observed on the coldest nights).
- **GraphCast-GFS's damping is a mid-latitude problem.** Its wind undersell vs GFS is −0.78 m/s at subtropical airports
  (|lat| ≥ 23.5°) but +0.03 m/s in the deep tropics. Heat: −0.35 °C overall.
- **South America's big GraphCast heat gap (−0.97 °C) is mostly GFS, not GraphCast.** At 42 airports between 20°S and
  40°S, IFS, AIFS and GraphCast all run 1.2 to 1.4 °C cooler on heat days than on normal days; GFS does not (+0.09).
  GraphCast is still the most muted of the four there, by about 0.2 °C against IFS.
- **NOAA's AIGFS shows no damping anywhere**: within 0.2 °C and 0.1 m/s of GFS in every region, matching Europe.
- **AI flags extremes at least as often as physics, in nearly every region.** Judged against each model's own 5% threshold,
  AI models catch 1.7 to 5.1 percentage points more of the observed extreme days than their physics partner
  (AIFS 40% vs IFS 38% of the hottest 5% of days at day 3). Physics models oversell more: on their own 10 most extreme
  forecasts per airport, GFS runs 1.8 °C and IFS 1.0 °C hotter than their usual bias; AIFS and GraphCast 0.1 °C.
- **Extremes are harder to see coming here, for every model.** At day 3 the models catch about 32 to 40% of the
  hottest 5% of days and 24 to 30% of the windiest, against 54 to 64% and 38 to 45% in Europe and the US.
  That gap between regions is far larger than any gap between AI and physics.
- **Every model undersells the extremes themselves.** On each airport's hottest days the models are 1.2 to 2.3 °C too
  cool (0.9 to 1.3 °C beyond their normal-day bias); coldest nights 1.5 to 2.4 °C too warm; windiest hours 2.5 to 5.5 m/s
  too calm (grid box vs a point sensor, plus picking days by what was observed). This is a bigger problem than any
  AI-vs-physics difference found so far, and is what the sibling "correction layer" work goes after.

Day-3 extreme-day gap beyond the normal-day gap (°C for heat/cold, m/s for wind; full table in
`results/gs_vs_europe_us_day3.csv`, figure `figures/gs_vs_europe_us_day3.png`):

| Pair | Category | Europe | US | All five | Africa | S Asia | SE Asia & Pac | S America | C Am & Carib |
|---|---|---|---|---|---|---|---|---|---|
| AIFS − IFS | heat | +0.07 | −0.30 | **−0.20** | −0.26 | −0.08 | −0.29 | −0.12 | −0.23 |
| AIFS − IFS | cold | +0.22 | +0.53 | −0.06 | +0.02 | +0.06 | −0.06 | −0.21 | −0.03 |
| AIFS − IFS | wind | −0.15 | −0.24 | −0.01 | −0.07 | +0.07 | +0.12 | −0.06 | −0.08 |
| GraphCast − GFS | heat | −0.42 | −0.59 | **−0.35** | −0.06 | +0.13 | −0.32 | −0.97 | −0.01 |
| GraphCast − GFS | cold | −0.58 | −0.26 | −0.16 | −0.36 | −0.04 | +0.03 | −0.17 | +0.04 |
| GraphCast − GFS | wind | −0.83 | −0.59 | −0.23 | −0.64 | −0.19 | +0.08 | −0.19 | +0.09 |
| AIGFS − GFS | heat | +0.04 | −0.24 | −0.00 | +0.01 | +0.18 | −0.09 | −0.09 | +0.18 |
| AIGFS − GFS | cold | −0.22 | −0.49 | −0.04 | −0.04 | −0.16 | +0.00 | −0.04 | −0.00 |
| AIGFS − GFS | wind | −0.05 | +0.09 | +0.02 | +0.04 | +0.06 | −0.02 | −0.02 | +0.11 |
| GFS − IFS | cold | +0.90 | +0.45 | +0.18 | +0.48 | +0.21 | −0.00 | +0.04 | −0.08 |
| GFS − IFS | wind | +0.70 | +0.36 | +0.16 | +0.60 | +0.08 | +0.03 | −0.03 | −0.21 |

Heat/cold: negative = first model colder (on hot days that means it undersells; on cold nights it means closer to the
observation, since every model is too warm). Wind: negative = first model calmer (undersells).

## Coverage: the data gap is itself a finding

1,017 airports checked (the longest-running METAR station in each 2°×2° box, plus one fallback per box), Mar 2024 to
Dec 2026, from the Iowa Environmental Mesonet archive.

**Coverage rule:** an airport counts for a category if at least 70% of its days have every synoptic-hour report that
category needs (Europe used 85% of days with all four hours). Rerunning at 85% (`results/gs_headline_coverage85.csv`,
367/286/246 airports) changes no headline number by more than 0.05.

| Region | 2° boxes checked | Median share of usable days (heat / cold / wind) | Airports used (heat / cold / wind) |
|---|---|---|---|
| Africa | 257 | 70% / 54% / 36% | 139 / 113 / 90 |
| South Asia | 84 | 78% / 1% / 1% | 50 / 35 / 32 |
| Southeast Asia & Pacific | 106 | 90% / 91% / 85% | 84 / 73 / 73 |
| South America | 207 | 83% / 54% / 45% | 128 / 94 / 87 |
| Central America & Caribbean | 92 | 22% / 0% / 0% | 35 / 28 / 28 |
| All | 746 | 79% / 48% / 37% | 436 / 343 / 310 |

Many airports close at night, so they have daytime reports (enough for heat) but no night reports (needed for cold
nights and for the four-times-a-day wind check). Most South Asian airports in the archive stop reporting around local
midnight; many Caribbean and Central American ones report only part of the day. So:
- Heat results rest on 436 airports and are the most reliable.
- South Asia's cold and wind results rest on 32 to 35 airports, Central America & Caribbean's on 28: treat those two
  regions' cold and wind numbers as indicative only.
- Southeast Asia & Pacific has the best records of the five regions.
- Large parts of Central Africa, the Sahel and the Amazon have few or no qualifying airports.

## Method (same as Europe/US, with three changes)

Same models, archives, 0.25° grids, bilinear interpolation, 00Z runs, leads 1/3/5 days, each airport's own 10 hottest
days / 10 coldest nights / 10 windiest synoptic hours, AI-minus-physics gap on those days minus the same pair's gap on that
airport's normal days in the same calendar months, bootstrap over whole ISO weeks. GraphCast-GFS runs initialised
after 2025-12-18 are dropped: NOAA ended GraphCast-GFS that day, and later files under its name hold AIGFS output.
(An earlier draft of this round dropped only 2025-12-19 to 2026-02-28; moving the cutoff moved the all-region GraphCast
headlines by 0.03 or less and regional ones by up to 0.14, and raised its detection lead from +1.4..+3.3 to +3.3..+5.1 points.) Early AIFS files
(Feb to Mar 2024, a different grid) are skipped.

Changes:
1. **Local solar day.** Each airport's day runs on local solar time (UTC + longitude/15). Daily max uses the synoptic
   hours (00/06/12/18Z) falling 06:00 to 19:59 local; daily min uses those falling 22:00 to 09:59; wind uses all four.
   At European longitudes this is exactly the Europe round's choice; the US round used fixed UTC hours.
2. **Per-category coverage**, as above, so an airport that closes at night still counts for heat.
3. **Results split by region and by tropics vs subtropics** (|lat| < 23.5°).
Picking extreme days uses every report in the local day when at least 8 exist (Europe needed 20, which excludes
3-hourly stations).

## Caveats

- Same as before: 6-hourly sampling misses true peaks; grid box vs point; deterministic runs only; model versions
  changed during the period; AIGFS has only ~36 weeks of operational runs (Apr to Dec 2026).
- In the deep tropics an airport's "hottest 10 days" may be only a degree or two above normal; the method still works
  (it uses each airport's own extremes and normal-day baseline), but these are not disaster-level events.
- Convective storms and tropical cyclones, the main wind hazards in much of the tropics, are poorly sampled by four
  10-minute winds a day; this test says little about them.
- METAR quality varies; the same spike filter as Europe was used, and airports reporting on another station's ID
  were filtered by matching the station ID in each report.

## Files

- `scripts/20_pick_stations_gs.py` candidates; `21_fetch_obs_par.py` IEM download; `22_obs_gs.py` daily obs on local
  solar days; `23_score_gs.py` scoring (arg 6 = coverage rule); `24_extreme_skill_gs.py` detection skill by region;
  `25_compare_regions.py` comparison with Europe/US. Forecasts are fetched with `../scripts/12_fetch_grid.py`.
- `results/gs_headline.csv` main table (group = all, region, tropics/subtropics); `gs_vs_europe_us_day3.csv`;
  `gs_extreme_skill.csv`; `gs_forecast_selected.csv`; `gs_by_rank.csv`; `gs_per_station_lead3.csv`;
  `gs_coverage_by_region.csv`; `gs_headline_coverage85.csv`.
- `stations_checked.csv`: all 1,017 airports checked, their coverage, and which categories each was used for.
- `figures/gs_vs_europe_us_day3.png`, `gs_headline.png`, `gs_stations_map.png`.

## Reproduce

```
python3 global_south/scripts/20_pick_stations_gs.py <dir with IEM country network geojson> gs/candidates.csv
python3 global_south/scripts/21_fetch_obs_par.py gs/candidates.csv gs/obs 3
python3 global_south/scripts/22_obs_gs.py gs/obs gs/candidates.csv gs/obs_daily.csv
for m in ifs aifs gfs graphcast aigfs aigfs_hc; do
  python3 scripts/12_fetch_grid.py $m gs/candidates.csv gs/fc/fc_$m.csv 2024-03-01 2026-12-27 8
done
python3 global_south/scripts/23_score_gs.py gs/obs_daily.csv gs/obs_daily_stations.csv gs/fc gs/out gs/fig 0.7
python3 global_south/scripts/24_extreme_skill_gs.py gs/out/gs_pairs.parquet gs/out/gs_extreme_skill.csv
```
Raw METARs and forecast extracts (about 2.5 GB) are not in the repo; the scripts rebuild them from the public archives.
