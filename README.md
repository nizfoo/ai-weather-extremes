# AI weather models on extremes: a station-based stress test

Open verification of ECMWF's AIFS and NOAA's GraphCast-GFS and AIGFS against their physics partners (IFS, GFS)
on record heat, cold and wind at 406 airports in Europe and the US and 460 more in Africa, Asia, Latin America and
the Pacific islands, scored against METAR observations,
Mar 2024 to Dec 2026. Code, result tables and figures are all here and rebuild from public archives.

**In short:** the AI models flag extreme days as often as the physics models, but undersell how extreme they are.
GraphCast-GFS runs consistently too cool on heat and too calm on wind; NOAA's newer AIGFS fixes most of that.
AIFS matches IFS in Europe but runs about 1 °C too warm on US cold outbreaks at day 5. The physics models
overshoot in the other direction, and GFS and IFS differ from each other about as much as AI differs from physics.

![Summary: AI minus physics error on extreme days, 3-day forecasts, Europe and US](figures/summary_day3.png)

How do today's operational AI weather models handle extreme heat, cold and wind compared with the physics
models they run beside? This repo scores five global models against airport observations (METARs) on each
airport's own most extreme days, Mar 2024 to Dec 2026.

| Pair | AI model | Physics partner |
|---|---|---|
| ECMWF | AIFS (experimental, then AIFS Single from Feb 2025) | IFS HRES |
| NOAA | GraphCast-GFS (Apr 2024 to Dec 18, 2025) | GFS |
| NOAA | AIGFS (operational from Apr 2026 in the archive; development test runs for Jan 2025 to Feb 2026) | GFS |

Stations: 178 European and 228 US airports (one per 2-degree box), 460 airports in 83 countries outside Europe and the US
([global_south/](global_south/README.md)), a windstorm gust test at 214 European airports
([windstorms/](windstorms/README.md)), a cruise-level humidity test for contrail avoidance against 81 European radiosonde
stations ([contrails/](contrails/README.md)), plus an initial single-station pilot (ETAR).

## Findings

Full write-up with tables: [WRITEUP.md](WRITEUP.md).

1. **AI models spot extremes as often as physics models, or more often.** Judged against each model's own
   top/bottom 5% at each airport (so bias doesn't matter), every AI model flags as many extreme days as its
   physics partner, typically 1 to 7 percentage points more.
2. **They undersell the size.** Beyond its usual gap with GFS, GraphCast-GFS runs 0.4 to 0.7 °C too cool on each
   airport's 10 hottest days and 0.7 to 1.3 m/s too calm on its windiest hours, in both Europe and the US.
3. **NOAA's AIGFS removes most of that.** On the same 2025 days its development runs are 0.4 to 0.8 °C warmer than
   GraphCast-GFS on the hottest days and 0.7 to 1.0 m/s windier on the windiest hours, and close to GFS.
4. **ECMWF's AIFS matches IFS in Europe.** In the US it runs about 0.3 °C cool on heat and 0.5 to 1.1 °C too warm
   on the coldest outbreaks at 3 to 5 days out, relative to IFS.
5. **Physics models fail the other way.** On their own most extreme forecasts they overshoot more: in the US,
   IFS ran 1.8 °C and GFS 2.6 °C hotter than observed on their hottest forecasts (beyond normal bias), against
   0.4 to 0.5 °C for AIFS and GraphCast-GFS.
6. **The two physics models differ about as much as AI differs from physics.** GFS runs 0.8 to 0.9 °C warmer than
   IFS on Europe's coldest nights.
7. **A simple correction undoes the undersell.** A quantile stretch, learned from one small table per model and
   tested on airports and days it never saw, lifts AI warning skill for each airport's top 5% heat, cold and wind
   days well past the raw physics models, at the cost of more false alarms. See [correction/](correction/README.md).
8. **The same holds outside Europe and the US.** At 460 airports in Africa, South Asia, Southeast Asia and the
   Pacific, South America, and Central America and the Caribbean, no region shows AI models falling apart: AI-minus-physics
   gaps are about as large as in Europe and the US or smaller. AIFS runs 0.2 °C cooler than IFS on heat there
   (0.3 °C in Africa and Southeast Asia), so "AIFS matches IFS on heat" is a European result. GraphCast-GFS damping is
   mostly a mid-latitude problem. Every model catches far fewer of the extremes there than in Europe and the US, and
   many airports' records are too gappy to use. See [global_south/](global_south/README.md).
9. **On European windstorms, only GraphCast-GFS runs weak, and stretched AI beats the physics gust forecasts.**
   Across 49 storms since Mar 2024 (1,584 airport storm hits, including Darragh, Éowyn, Amy, Goretti and Austen),
   GraphCast-GFS's 10 m wind ran 1.7 / 1.2 / 0.9 m/s below GFS at day 1 / 3 / 5 beyond their usual gap; AIFS matched IFS
   (0.25 m/s weaker at day 1 only) and AIGFS matched GFS. No AI model outputs a gust field, so raw AI output cannot warn
   of gusts at all; stretched onto each airport's observed peak gusts, with every storm season held out in turn, AIFS
   beats IFS's own gust field for gusts of 25 m/s (50 kt) or more (ETS 0.37 vs 0.27 at day 3) and AIGFS beats GFS's
   (0.33 vs 0.22), at the cost of more false alarms. The biggest storms stay too weak in every model.
   See [windstorms/](windstorms/README.md).
10. **For contrail avoidance, AI humidity at cruise level is unusable as is but the best of the five once calibrated.**
   Against 81 European radiosonde stations at 200-300 hPa (Jan 2025 to Dec 2026), the sondes report ice-supersaturated
   air in 8.4% of cases. GFS never forecasts it (its humidity stops at 100% over ice). AIFS calls it only 3.4 / 1.4 / 0.9%
   of the time at day 1 / 3 / 5 and catches 16 / 5 / 3% of it, the same undersell as on heat, cold and wind; GraphCast-GFS
   does the same. IFS, the only model usable as is, catches 48 / 38 / 29% (ETS 0.21 / 0.14 / 0.09). With each model's
   supersaturation threshold calibrated out of sample (AIFS about 97 / 94 / 92% ice humidity), AIFS beats IFS
   (ETS 0.21 / 0.17 / 0.12 vs 0.19 / 0.13 / 0.08). AIGFS sometimes outputs impossible humidity (above 160% over ice in
   about 0.05% of cases). This appears to be the first published check of AI weather models on cruise-level humidity.
   See [contrails/](contrails/README.md).

![Europe](figures/europe/headline.png)
![US](figures/us/headline.png)
![Outside Europe and the US, by region](global_south/figures/gs_vs_europe_us_day3.png)
![European windstorms: AI vs physics on storm winds, and gust warning skill](windstorms/figures/windstorm_summary.png)
![Contrail humidity: what each model forecasts at cruise level, and ice-supersaturation skill](contrails/figures/contrail_humidity.png)

## Note on NOAA's GraphCast-GFS archive

From Dec 19, 2025 on, the files under the GraphCast-GFS paths in `s3://noaa-nws-graphcastgfs-pds` hold AIGFS output,
not GraphCast-GFS, although the paths still say graphcastgfs. The bucket's
[AWS registry page](https://registry.opendata.aws/noaa-nws-graphcastgfs-pds) does say that the GraphCastGFS-based
EAGLE SOLO v1.0 ended on Dec 18, 2025 and that AIGFSdev2.1 forecasts began on Dec 19, 2025. What it doesn't say:
the files for Dec 19, 2025 to Feb 28, 2026 were written in March 2026, are about 85 MB instead of about 272 MB, and
the 00Z files have the same checksums as `hindcast_aigfsdev2.5/`. Files from Mar 1, 2026 are GraphCast-sized again,
but their values match the operational AIGFS (`aigfs.YYYYMMDD/`) to within 0.02 °C and 0.002 m/s. Anyone pulling a
continuous GraphCast-GFS series by path gets AIGFS after Dec 18, 2025.

**Correction, Dec 28, 2026:** the first version of this repo dropped only Dec 19, 2025 to Feb 28, 2026 and kept
Mar 1 to May 10, 2026 as GraphCast-GFS. All results now stop GraphCast-GFS at Dec 18, 2025. The damping gets
slightly larger, and no conclusion changes: on the windiest hours at day 1, GraphCast-GFS minus GFS moved from
−1.13 to −1.27 m/s in Europe and from −0.77 to −0.93 m/s in the US; heat moved by 0.05 °C or less.

## Method

- **Forecasts:** 00Z runs, 0.25° grids, leads of 1, 3 and 5 days, valid at 00/06/12/18Z, bilinearly interpolated
  to each airport. Read with HTTP byte-range requests from public GRIB2 archives, one download per field for all
  stations (`scripts/03_fetch.py`, `scripts/12_fetch_grid.py`).
- **Observations:** routine and special METARs from the Iowa Environmental Mesonet, with reports from other
  stations removed and >6 °C spikes dropped (`scripts/01_obs.py`, `scripts/13_obs_europe.py`).
- **Daily values:** the AI models output every 6 hours, so models and observations are both sampled at
  00/06/12/18Z. Max T = highest of 06/12/18Z, min T = lowest of 00/06Z, wind = highest 10 m speed.
- **Extremes:** each airport's 10 hottest days (daily max), 10 coldest nights (daily min) and 10 windiest synoptic
  hours, within each AI/physics pair's common period.
- **Headline statistic:** AI error minus physics error on extreme days, minus the same gap on that airport's
  normal days in the same months. This cancels station offsets and the regression-to-the-mean effect of picking
  days because they were extreme. Uncertainty: 90% bootstrap that resamples whole weeks.
- **Detection:** `scripts/15_extreme_skill.py` (hit rate and SEDI on top/bottom-5% days, each model against its own
  quantile).

## Caveats

- 6-hourly sampling misses true peaks (at the pilot station, the true daily max averaged about 2.5 °C above the 6-hourly max).
- A 25 km grid box against one sensor: only differences beyond each airport's normal gap are interpreted.
- Heatwaves and storms hit many airports at once, so each category rests on roughly 20 to 150 independent weeks.
- Deterministic runs only; no ensembles.
- The AIGFS 2025 runs are a development version made after the fact and may overlap its training data.
- Model versions change within the period (AIFS experimental to AIFS Single v1; AIGFS v1.0 to v1.1 on Jul 27, 2026).

## Reproduce

```
pip install eccodes pandas numpy requests matplotlib pyarrow
# Europe example (US: use scripts/10 with US networks, see stations/us_stations.csv)
python3 scripts/10_pick_stations.py <dir with IEM network geojson> europe/candidates.csv
python3 scripts/11_fetch_obs.py europe/candidates.csv europe/obs
python3 scripts/13_obs_europe.py europe/obs europe/candidates.csv europe/obs_daily.csv
for m in ifs aifs gfs graphcast aigfs aigfs_hc; do
  python3 scripts/12_fetch_grid.py $m europe/candidates.csv europe/fc/fc_$m.csv 2024-03-01 2026-12-26 8
done
python3 scripts/14_score_europe.py europe/obs_daily.csv europe/obs_daily_stations.csv europe/fc europe/out europe/fig "European airports"
python3 scripts/15_extreme_skill.py europe/out/european_pairs.parquet europe/out/extreme_skill.csv
python3 scripts/16_summary_figure.py results figures/summary_day3.png   # the summary figure above
```
Raw forecast extracts (about 1 GB per region) are not in the repo; the scripts rebuild them from the public archives.

## Data sources

- ECMWF open data (IFS, AIFS), via the Google Cloud mirror `ecmwf-open-data`. Licensed CC BY 4.0, © ECMWF.
- ECMWF open data's AWS copy `ecmwf-forecasts` for AIFS runs missing from the Google mirror (windstorm test).
- NOAA open data on AWS: `noaa-gfs-bdp-pds` (GFS) and `noaa-nws-graphcastgfs-pds` (GraphCast-GFS, AIGFS).
- METARs from the Iowa Environmental Mesonet ASOS/METAR archive, Iowa State University.
- Radiosondes from NOAA NCEI's Integrated Global Radiosonde Archive (IGRA) v2 (contrail humidity test).
- Background: Zhang et al. (2026), Science Advances, doi:10.1126/sciadv.aec1433, which found older AI models
  (GraphCast, Pangu, FuXi) did worse than ECMWF HRES on record-breaking extremes in 2018 and 2020.

## Citing

If you use the results or code, please cite this repository (GitHub's "Cite this repository" button reads
[CITATION.cff](CITATION.cff)) and the data providers listed above.

## License

Code in `scripts/`, `correction/scripts/`, `global_south/scripts/` and `windstorms/scripts/` is under the [MIT License](LICENSE). The write-up, figures, result tables and station lists are
under [CC BY 4.0](LICENSE-CONTENT.md): free to use and adapt with credit. Results derived from ECMWF open data
carry ECMWF's CC BY 4.0 attribution ("Contains modified ECMWF data"); please also credit NOAA and the Iowa
Environmental Mesonet as listed above.
