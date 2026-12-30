# AI weather models on extremes: stress test

Dec 28, 2026

## Bottom line

Across 406 airports in Europe and the US, the AI models flag extreme days as often as the physics models, or more often. Where they fall short is the size of the extreme. NOAA’s GraphCast-GFS consistently undersells it, running 0.4 to 0.7 °C too cool on the hottest days and 0.7 to 1.3 m/s too calm on the windiest, beyond its usual gap with GFS. NOAA’s newer AIGFS removes most of that. ECMWF’s AIFS matches IFS in Europe, but in the US it runs about 0.3 °C cool on heat and about 1 °C too warm on the coldest outbreaks at 5 days out. Physics models fail the other way: when they forecast an extreme themselves, they overshoot more often. The two physics models differ from each other about as much as AI differs from physics.

## The question

A 2026 Science Advances study (Zhang et al., doi:10.1126/sciadv.aec1433) found that older AI models (GraphCast, Pangu, FuXi) did worse than ECMWF’s physics model on record heat, cold and wind in 2018 and 2020, scored against the ERA5 reanalysis. This test asks whether that holds for the AI models running operationally now, scored against a real runway sensor.

## What was compared

| Pair | AI model | Physics partner | Period |
| --- | --- | --- | --- |
| ECMWF | AIFS (experimental, then AIFS Single from Feb 2025) | IFS | Mar 2024 to Dec 2026 |
| NOAA | GraphCast-GFS | GFS | Apr 2024 to Dec 18, 2025 |
| NOAA | AIGFS | GFS | Apr 2026 to Dec 2026 |

- **Forecasts:** 00Z runs at 1, 3 and 5 day leads, 0.25° grids, interpolated to each airport from the four nearest grid points. All from public archives (ECMWF open data, NOAA open data on AWS).
- **Stations:** 178 European and 228 US airports, one per 2° box, plus a single-station pilot at ETAR.
- **Observations:** METARs from the Iowa Environmental Mesonet, cleaned of other stations’ reports that leak into the public feed.
- **Scoring times:** the AI models only output every 6 hours, so models and obs are both scored at 00, 06, 12 and 18Z. Max T is the highest of 06/12/18Z, min T the lowest of 00/06Z, wind the highest 10 m speed.
- **Days:** each airport’s own 10 hottest days, 10 coldest nights and 10 windiest hours from Mar 2024 to Dec 2026, compared with its normal days in the same months.

## How to read the numbers

Every model has a fixed offset at a single station, because a 25 km grid box is not a runway. So the headline number is: AI error minus physics error on extreme days, minus the same gap on normal days. That cancels the station offset and the built-in tendency for any forecast to look too mild on days picked because they were extreme. Ranges are 90% bootstrap intervals over events.

## Europe-wide check: 178 airports

The same method, run on 178 airports from Portugal to Finland (36°N to 66°N) with at least 85% complete METARs, using each airport’s own 10 hottest days, 10 coldest nights and 10 windiest hours from Mar 2024 to Dec 2026. That is 1,780 airport-days per category. Ranges are 90% bootstrap intervals that resample whole weeks, because one heatwave hits many airports at once.

| Extreme | Lead | AIFS minus IFS | GraphCast-GFS minus GFS | AIGFS minus GFS | GFS minus IFS (physics vs physics) |
| --- | --- | --- | --- | --- | --- |
| Hottest days, max T | day 1 | +0.08 °C (−0.03 to +0.17) | −0.52 °C (−0.67 to −0.37) | +0.02 °C (−0.27 to +0.30) | +0.22 °C (+0.01 to +0.45) |
| Hottest days, max T | day 3 | +0.07 °C (−0.08 to +0.21) | −0.44 °C (−0.64 to −0.24) | +0.04 °C (−0.41 to +0.46) | −0.01 °C (−0.30 to +0.32) |
| Hottest days, max T | day 5 | +0.14 °C (−0.05 to +0.33) | −0.36 °C (−0.52 to −0.18) | +0.15 °C (−0.40 to +0.68) | −0.39 °C (−0.74 to −0.01) |
| Coldest nights, min T | day 1 | +0.12 °C (−0.02 to +0.23) | −0.47 °C (−0.65 to −0.27) | −0.11 °C (−0.20 to −0.01) | +0.76 °C (+0.61 to +0.88) |
| Coldest nights, min T | day 3 | +0.23 °C (+0.03 to +0.45) | −0.54 °C (−0.71 to −0.33) | −0.22 °C (−0.30 to −0.09) | +0.90 °C (+0.73 to +1.06) |
| Windiest hours | day 1 | −0.32 m/s (−0.38 to −0.26) | −1.27 m/s (−1.38 to −1.16) | −0.01 m/s (−0.07 to +0.04) | +0.97 m/s (+0.88 to +1.06) |
| Windiest hours | day 3 | −0.15 m/s (−0.24 to −0.05) | −0.89 m/s (−1.01 to −0.75) | −0.05 m/s (−0.15 to +0.07) | +0.70 m/s (+0.56 to +0.83) |

Below zero means the first model ran colder or calmer than the second on extreme days, beyond their usual gap at that airport in the same months. On cold nights, colder is better, because every model runs too warm.

1. **AIFS holds up.** On heat it is within 0.15 °C of IFS at every lead. It is slightly warmer than IFS on cold nights (+0.1 to +0.2 °C) and slightly calmer on windy hours (−0.1 to −0.3 m/s). Those gaps are small next to the errors both share.
2. **GraphCast-GFS shows the warning pattern.** It runs about 0.4 to 0.5 °C cooler than GFS on the hottest days, and the gap is larger on each airport’s top three days (−0.5 to −0.7 °C). It is 0.9 to 1.3 m/s calmer on the windiest hours at days 1 to 3. It does better than GFS on cold nights.
3. **AIGFS does not repeat it.** Across Europe AIGFS matches GFS on heat and wind and is slightly better on cold nights. The pilot station’s heat result for AIGFS was local. AIGFS has only May to Dec 2026 to judge it on (21 weeks of heat days).
4. **Physics models differ more than AI vs physics.** GFS runs 0.8 to 0.9 °C warmer than IFS on cold nights and 0.7 to 1.0 m/s windier on windy hours. That is larger than any AI-versus-physics gap here.
5. **The errors every model shares are much bigger.** All five run about 2 to 3 °C too cool on each airport’s hottest days, 1.6 to 3.8 °C too warm on its coldest nights and 2 to 6 m/s too calm on its windiest hours. Part of that is picking days because they were extreme, and part is a 25 km grid box against a single sensor.
6. **When models forecast an extreme themselves**, at a 3-day lead: on its own 10 hottest forecasts per airport, GraphCast-GFS still came out 0.7 °C cooler than what happened, beyond its usual bias, so its heat forecasts are squashed toward normal. GFS went the other way, running 0.8 °C hot on its hottest forecasts. AIFS and IFS were close to their usual bias.
7. **On all days**, AIFS has the smallest temperature errors of the five (3-day mean absolute error 1.53 °C for max T, 1.49 °C for min T); IFS has the smallest wind error.

The single-station pilot’s finding that AIFS beat IFS on cold nights did not hold across Europe either.

## US check: 228 airports

The same test on 228 US airports (one per 2° box across the lower 48, ASOS METARs, Mar 2024 to Dec 2026) mostly repeats the Europe result, with one new weakness for AIFS.

| Extreme | Lead | AIFS minus IFS | GraphCast-GFS minus GFS | AIGFS minus GFS | AIGFS 2025 test runs minus GFS |
| --- | --- | --- | --- | --- | --- |
| Hottest days, max T | day 1 | −0.24 °C (−0.35 to −0.12) | −0.61 °C (−0.81 to −0.45) | −0.22 °C (−0.36 to −0.09) | −0.02 °C (−0.14 to +0.10) |
| Hottest days, max T | day 3 | −0.30 °C (−0.47 to −0.12) | −0.63 °C (−0.95 to −0.36) | −0.23 °C (−0.39 to −0.08) | +0.01 °C (−0.15 to +0.17) |
| Hottest days, max T | day 5 | −0.29 °C (−0.48 to −0.10) | −0.74 °C (−1.09 to −0.43) | −0.21 °C (−0.57 to +0.10) | −0.05 °C (−0.30 to +0.22) |
| Coldest nights, min T | day 3 | +0.53 °C (+0.06 to +0.97) | −0.26 °C (−0.61 to +0.30) | −0.49 °C (−0.57 to −0.34) | −0.44 °C (−0.86 to +0.09) |
| Coldest nights, min T | day 5 | +1.14 °C (+0.35 to +1.68) | −0.10 °C (−0.66 to +0.64) | −0.59 °C (−0.77 to −0.38) | −0.32 °C (−1.10 to +0.64) |
| Windiest hours | day 1 | −0.29 m/s (−0.34 to −0.23) | −0.93 m/s (−1.03 to −0.82) | +0.04 m/s (−0.03 to +0.09) | +0.04 m/s (−0.02 to +0.11) |
| Windiest hours | day 3 | −0.24 m/s (−0.30 to −0.17) | −0.74 m/s (−0.87 to −0.60) | +0.09 m/s (0.00 to +0.17) | +0.15 m/s (+0.06 to +0.26) |

1. **GraphCast-GFS** shows the same damping as in Europe: 0.6 to 0.7 °C too cool on heat and 0.7 to 0.9 m/s too calm on wind, beyond its usual gap with GFS.
2. **AIFS** runs about 0.3 °C cooler than IFS on US heat days. Its bigger miss is US cold outbreaks: 0.5 °C too warm at day 3 and 1.1 °C at day 5 relative to IFS, rising to 1.5 °C on each airport’s three coldest nights. Europe showed no such gap.
3. **AIGFS** (both the operational runs and the 2025 test runs) stays within about 0.2 °C of GFS on heat, matches it on wind, and is closer than GFS on cold nights.

## NOAA’s AIGFS across 2025

NOAA’s open archive includes development test runs of AIGFS for Jan 2025 to Feb 2026, the year before it went operational. On the same days, these runs fix most of GraphCast-GFS’s damping: 0.5 to 0.8 °C warmer on Europe’s hottest days and 0.4 °C warmer on US ones, and 0.7 to 1.0 m/s windier on the windiest hours in both regions, beyond the two models’ usual gap. Against GFS they show no damping on heat or wind. NOAA’s Dec 17, 2025 [launch notice](https://www.noaa.gov/news-release/noaa-deploys-new-generation-of-ai-driven-global-weather-models) says AIGFS started from GraphCast and was fine-tuned on NOAA’s own analyses; the [v1.1 notice](https://www.weather.gov/media/notification/pdf_2026/scn26-68_AIGFS_v1.1.pdf) for Jul 27, 2026 changed its training loss to reduce blurring at longer leads.

## Spotting an extreme vs getting its size right

Two further checks separate whether a model sees an extreme coming from whether it gets the size right.

**Spotting it.** Here each airport’s top 5% days (bottom 5% for cold) count as events, and a model “flags” a day when its forecast is in its own top 5% at that airport, so bias doesn’t matter. Hit rates at a 3-day lead:

| Region | Extreme | AIFS | IFS | GraphCast-GFS | GFS |
| --- | --- | --- | --- | --- | --- |
| Europe | Hottest days | 64% | 63% | 61% | 58% |
| Europe | Coldest nights | 67% | 65% | 63% | 56% |
| Europe | Windiest hours | 45% | 43% | 43% | 40% |
| US | Hottest days | 62% | 58% | 59% | 54% |
| US | Coldest nights | 77% | 73% | 75% | 70% |
| US | Windiest hours | 43% | 40% | 41% | 38% |

Each AI model flags as many extreme days as its physics partner or more, and most of the 1 to 7 point leads are outside the bootstrap noise. (GraphCast-GFS and GFS cover a shorter period than AIFS and IFS, so compare within a pair.)

**Overshooting when an extreme is forecast.** On each model’s own 10 most extreme forecasts per airport at a 3-day lead, physics models overshoot more. In the US, IFS forecasts ran 1.8 °C hotter than what happened, beyond its usual bias, and GFS 2.6 °C; AIFS and GraphCast-GFS ran 0.4 to 0.5 °C hot. On cold, IFS ran 1.4 °C too cold on its coldest US forecasts; AIFS 0.1 °C.

Taken together: AI guidance is at least as good at saying an extreme day is coming, but more conservative about how extreme. Older GraphCast-style models are too conservative; physics models more often oversell.

## Outside Europe and the US: 460 airports

The same test at airports in Africa, South Asia, Southeast Asia and the Pacific islands, South America, and Central America and the Caribbean, where free AI forecasts are most often offered as the way to get good forecasts and have been checked least. Of 1,017 airports checked, 460 in 83 countries had usable records (436 for heat, 343 for cold nights, 310 for wind; an airport counts for a category if at least 70% of its days have the reports that category needs). Each airport’s day runs on local solar time, which reproduces the European choice of hours exactly.

Extreme-day gap beyond the normal-day gap, 3-day lead:

| Pair | Extreme | Europe | US | Outside Europe and the US |
| --- | --- | --- | --- | --- |
| AIFS − IFS | Hottest days | +0.07 °C | −0.30 °C | −0.20 °C |
| AIFS − IFS | Coldest nights | +0.22 °C | +0.53 °C | −0.06 °C |
| GraphCast-GFS − GFS | Hottest days | −0.42 °C | −0.59 °C | −0.35 °C |
| GraphCast-GFS − GFS | Windiest hours | −0.83 m/s | −0.59 m/s | −0.23 m/s |
| AIGFS − GFS | Hottest days | +0.04 °C | −0.24 °C | 0.00 °C |

- No region shows the AI models falling apart; gaps are about as large as in Europe and the US or smaller.
- AIFS runs a little cooler than IFS on heat in every region outside Europe (−0.26 °C in Africa, −0.29 °C in Southeast Asia).
- GraphCast-GFS damping is a mid-latitude problem: −0.78 m/s on wind at subtropical airports, none in the deep tropics. Its large heat gap in South America (−0.97 °C) comes mostly from GFS, which has no heat undersell there; against IFS, GraphCast is only about 0.2 °C more muted.
- AI models still flag more of the extreme days than physics (1.7 to 5.1 points), but every model catches far fewer of them than in Europe and the US: about a third of the hottest 5% of days at day 3, against well over half.
- Night closures limit what can be checked: most South Asian airports in the archive stop reporting at night, so its cold and wind results rest on about 30 airports, and Central America and the Caribbean is thinner still.

Regional tables, coverage and caveats: [global_south/](global_south/README.md).

## European windstorms: peak gusts

Prompted by a Met Office preprint (EGUsphere egusphere-2026-8059, Dec 2026) that found GraphCast, Pangu and FastNet make 50 strong Atlantic storms too weak, this round scores storm winds against METAR peak gusts at 214 European airports. A storm hit is an airport-day at or above that airport’s 98th-percentile peak gust and at least 18 m/s; days with hits at 12 or more airports form 49 storm events (1,584 hits), 26 of them named by national services.

10 m wind on storm hits, AI minus physics beyond the pair’s usual gap at that airport and month (90% range, resampling storms):

| Pair | Day 1 | Day 3 | Day 5 |
| --- | --- | --- | --- |
| AIFS − IFS | −0.25 m/s (−0.34 to −0.16) | +0.01 (−0.15 to +0.16) | +0.06 (−0.20 to +0.30) |
| AIGFS − GFS | +0.10 (−0.05 to +0.22) | +0.06 (−0.18 to +0.30) | +0.55 (+0.10 to +1.11) |
| GraphCast-GFS − GFS | −1.69 (−1.89 to −1.46) | −1.25 (−1.48 to −0.99) | −0.89 (−1.36 to −0.34) |

None of the AI models outputs a gust field (IFS and GFS do), so the correction maps each model’s daily highest 10 m wind onto the airport’s observed peak gusts, trained on the other storm seasons. Warning skill for gusts of 25 m/s (50 kt) or more, equitable threat score on the same airport-days:

| | Day 1 | Day 3 | Day 5 |
| --- | --- | --- | --- |
| AIFS, stretched | 0.44 | 0.37 | 0.26 |
| IFS gust field, raw | 0.36 | 0.27 | 0.18 |
| IFS gust field, stretched | 0.46 | 0.35 | 0.21 |
| AIGFS, stretched | 0.40 | 0.33 | 0.25 |
| GFS gust field, raw | 0.29 | 0.22 | 0.14 |
| GFS gust field, stretched | 0.36 | 0.28 | 0.20 |

- Only GraphCast-GFS shows the preprint’s weakness; the AI models running operationally now do not.
- Every model undersells storms: models show 57 to 94% of the observed jump in sustained wind, and the raw physics gust fields catch only about a third of 50 kt gusts at day 3.
- Stretched AIFS catches 271 more 50 kt gust events than IFS’s raw gust field at day 3 and gives 326 more false alarms. Against IFS’s gust field also stretched, AIFS is behind at day 1, level at day 3 and ahead at day 5.
- After stretching, storm gusts are still too low on average (AIFS −1.7, −2.3, −4.4 m/s at days 1, 3, 5); the biggest storms remain undersold by every model.
- METAR gusts are snapshots at report times, AI models are sampled 6-hourly, days 2 and 4 were not tested, and IFS gusts are only in open data from Nov 2024.

Details, per-storm table and scripts: [windstorms/](windstorms/README.md).

## Contrail humidity at cruise level

Persistent contrails form only in air that is supersaturated with respect to ice (ice relative humidity, RHi, of 100% or more) and cold enough. A 2026 review of contrail prediction (Zhu et al., ACP 26, 18261-18299) says the coupling of AI weather models to contrail work still needs evaluation, and I found no published check of AI models on this. This round scores humidity at 200, 250 and 300 hPa against 81 European radiosonde stations (NOAA IGRA v2, 00 and 12 UTC, Jan 2025 to Dec 2026). RHi is computed the same way from each model's specific humidity and temperature. The sondes report ice-supersaturated air in 8.4% of cases.

Ice-supersaturation skill, equitable threat score, each model on all of its own cases:

| | Calls ISSR (day 1 / 3 / 5) | Face value, RHi ≥ 100% | Calibrated threshold, held-out months |
| --- | --- | --- | --- |
| IFS | 11.1 / 11.2 / 11.3% | 0.21 / 0.14 / 0.09 | 0.19 / 0.13 / 0.08 |
| AIFS | 3.4 / 1.4 / 0.9% | 0.10 / 0.04 / 0.02 | 0.21 / 0.17 / 0.12 |
| GFS | 0.001% | 0.00 / 0.00 / 0.00 | 0.19 / 0.13 / 0.08 |
| AIGFS | 4.2 / 3.8 / 3.7% | 0.10 / 0.07 / 0.05 | 0.17 / 0.12 / 0.09 |
| GraphCast-GFS (2025) | 3.0 / 1.9 / 1.7% | 0.07 / 0.04 / 0.02 | 0.19 / 0.16 / 0.11 |

- GFS humidity at these levels stops at saturation over ice, so it never forecasts ice supersaturation.
- AIFS smooths humidity toward the middle and rarely goes over saturation, worse with lead time: the same undersell as on heat, cold and wind. It still places humid air better than IFS (mean absolute RHi error 12.6 / 15.4 / 19.4 vs 12.8 / 17.4 / 22.8 points), so with its threshold lowered to about 97 / 94 / 92% it is the best ISSR forecaster tested; on paired cases it beats IFS by 0.02 / 0.04 / 0.04 (90% ranges above zero).
- Calibrated GraphCast-GFS beats GFS at days 3 and 5; calibrated AIGFS is slightly behind GFS at day 1 and level after.
- AIGFS sometimes outputs impossible humidity: above 160% RHi in about 0.05% of cases, up to 781%, mostly in the 2025 test runs.
- Radiosondes read dry at cruise-level temperatures and code dew point coarsely, so the calibrated thresholds would need re-fitting against aircraft humidity. The ranking holds with the sonde threshold dropped to 95%, for air at −40 °C or colder, and for both AIFS versions.

Details and scripts: [contrails/](contrails/README.md).

## Correcting the undersell

A follow-up tests a simple fix: a quantile stretch that maps each model’s forecast anomalies onto the observed ones, learned from one small table per model. Scored on 203 airports and on days it never saw, it lifts the AI models’ warning skill for each airport’s top 5% heat, cold and wind days well past the raw physics models (AIFS at day 3: 0.43 to 0.57 on heat, 0.11 to 0.27 on wind, equitable threat score), at the cost of more false alarms and slightly larger errors on ordinary days. With both corrected, AIFS and GraphCast-GFS match or beat IFS and GFS; AIGFS trails GFS a little on heat. Details, the table and a script to apply it: [correction/](correction/README.md).

## A note on NOAA’s archive

From Dec 19, 2025 on, the files under the GraphCast-GFS paths hold AIGFS output. The bucket’s AWS registry page does note that the GraphCastGFS-based EAGLE SOLO v1.0 ended on Dec 18, 2025 and that AIGFSdev2.1 forecasts began on Dec 19, 2025. It doesn’t say that the Dec 19, 2025 to Feb 28, 2026 files now there were written in Mar 2026 and match the later `hindcast_aigfsdev2.5` runs. Files from Mar 1, 2026 are GraphCast-sized again, but their values match the operational AIGFS to within 0.02 °C. The paths and file names still say GraphCast, so anyone scoring GraphCast-GFS by path after Dec 18, 2025 is scoring AIGFS.

**Correction, Dec 28, 2026:** the first version of this write-up dropped only Dec 19, 2025 to Feb 28, 2026 and kept Mar 1 to May 10, 2026 as GraphCast-GFS. All numbers here now stop GraphCast-GFS at Dec 18, 2025. Its damping came out slightly larger and no conclusion changed.

## Appendix: single-station pilot (ETAR)

The test started at one station, ETAR, with its 15 hottest days (7 heat events), 15 coldest nights (8 cold spells), 15 windiest days (14 events) and 75 random normal days. The hottest was Jun 27 2026, 39.7 °C. Two of its results did not hold across the 406 airports, so treat this section as the record of how the test began.


| Extreme | Lead | AIFS minus IFS | GraphCast-GFS minus GFS | AIGFS minus GFS |
| --- | --- | --- | --- | --- |
| Hottest days, max T | day 1 | +0.2 °C (−0.3 to +0.6) | too few days | −0.1 °C (−0.6 to +0.4) |
| Hottest days, max T | day 3 | +0.2 °C (−0.6 to +0.8) | too few days | −0.9 °C (−1.9 to −0.0) |
| Hottest days, max T | day 5 | +0.3 °C (−0.5 to +1.3) | too few days | −1.8 °C (−3.8 to −0.6) |
| Coldest nights, min T | day 1 | −0.5 °C (−0.9 to 0.0) | −2.6 °C (−3.1 to −2.2) | 2 days only |
| Coldest nights, min T | day 3 | −0.8 °C (−1.3 to −0.0) | −2.4 °C (−3.4 to −1.5) | 2 days only |
| Windiest hours | day 1 | 0.0 m/s (−0.1 to +0.2) | −0.8 m/s (−1.7 to −0.1) | −1.1 m/s (−2.3 to −0.2) |
| Windiest hours | day 5 | −0.6 m/s (−1.6 to +0.3) | −1.0 m/s (−2.1 to +0.3) | −0.3 m/s (−1.8 to +1.3) |

Below zero means the AI model ran colder or calmer than its physics partner, beyond their usual gap.

1. **Heat, ECMWF:** AIFS and IFS miss the hottest days by the same amount. Both run 1.5 to 2 °C too cool on hot days, but they run about as cool on normal days too, so most of that is the station offset.
2. **Heat, NOAA:** AIGFS ran cooler than GFS on the 2026 heatwaves, by about 1 °C at day 3 and 2 °C at day 5. The range excludes zero, but it rests on 5 events in one summer. GFS itself handled the heat well.
3. **Cold nights:** every model is too warm on ETAR’s coldest nights, by 1 to 3.5 °C. The AI models are less wrong: AIFS beats IFS by about 0.5 to 0.8 °C, and GraphCast-GFS beats GFS by about 2.5 °C. GFS is the worst model on cold nights here.
4. **Wind:** all models underforecast the windiest hours by 3.5 to 6 m/s. The AI models are calmer than physics, but mostly by the same amount every day. The extra miss on windy days is small and mostly within noise.
5. **Normal days:** the AI models match or beat physics. AIFS has the lowest max T error of the five.

## Caveats

- The single-station pilot rests on one station and about 30 events. The Europe check is the stronger evidence, though heatwaves and storms hit many airports at once, so it covers about 40 to 140 separate weeks per category, not 1,780 independent cases.
- Scoring every 6 hours misses true peaks: the real daily max runs about 2.5 °C above the 6-hourly max. Both sides are sampled the same way, so comparisons hold, but absolute errors understate the true daily extremes.
- Model versions changed mid-period (AIFS experimental to AIFS Single v1; GraphCast-GFS to AIGFS).
- Deterministic runs only, no ensembles. Thunderstorm gusts are out of scope for 6-hourly global output.
- GraphCast-GFS had only 3 hot days in its archive window, so there is no heat verdict for it.
- Each airport’s 10 most extreme days in under three years are roughly its top 1%, not necessarily all-time records like those in the Science Advances study.

* The AIGFS 2025 test runs are a development version run after the fact. If NOAA’s fine-tuning data included 2025, those scores are optimistic. The operational AIGFS record also spans a version change (v1.0 to v1.1 on Jul 27, 2026).

## What I’d do next

1. Add ensembles (AIFS ENS, IFS ENS, NOAA’s AIGEFS) and probabilistic scores. That is where the forecasting value of AI models is moving.
2. Look into the AIFS warm miss on US cold outbreaks at day 5, case by case, to see which events drive it.
3. Ask NOAA to label which model each date in the GraphCast-GFS bucket holds.
4. Done: a correction for the undersell, tested out of sample. See [correction/](correction/README.md).
5. Done: the same test outside Europe and the US. See [global_south/](global_south/README.md).
6. Done: European windstorm gusts and a gust correction. See [windstorms/](windstorms/README.md).
7. Done: cruise-level humidity for contrail avoidance. See [contrails/](contrails/README.md). Next there: calibrate against IAGOS aircraft humidity instead of radiosondes.

## Files

Scripts are in `scripts/`, result tables in `results/`, figures in `figures/` and station lists in `stations/`. See README.md to reproduce. Observations come from the Iowa Environmental Mesonet METAR archive (and NOAA IGRA radiosondes for the contrail test); forecasts from ECMWF open data and NOAA open data on AWS.
