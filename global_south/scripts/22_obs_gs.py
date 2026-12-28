"""Daily obs for stations anywhere, on each station's LOCAL SOLAR day (UTC + lon/15 h).
Same QC as 13_obs_europe.py. Uses the 4 synoptic hours (00/06/12/18Z) that the AI models output:
  Each daily value needs only the synoptic hours it uses (tmax4, tmin4) or all four (wmax4).
  tmax4 = max over synoptic hours whose local solar time is 06:00-19:59
  tmin4 = min over synoptic hours whose local solar time is 22:00-09:59
  wmax4 = max 10 m wind over all 4 synoptic hours of the local day
For European longitudes this reproduces exactly the Europe round's choice (06/12/18Z max, 00/06Z min).
tmax_all / tmin_all (used only to pick extreme days): extremes of all reports in the local day, needing >= 8 reports.
The hour rule depends only on s = lon/15 through floor(s/2), so forecasts can use the same classes (see 23_score_gs.py).
Usage: 22_obs_gs.py obs_dir candidates.csv out.csv"""
import sys, glob, os, numpy as np, pandas as pd
od, cand, out = sys.argv[1:4]
cs = pd.read_csv(cand).set_index("sid")
days = pd.date_range("2024-03-01", "2026-12-26")
def rep_shift(lon): return 2 * np.floor(lon / 15 / 2) + 1  # class representative, hours
def hour_roles(s):
    lst = (np.array([0, 6, 12, 18]) + s) % 24
    return [h for h, l in zip((0, 6, 12, 18), lst) if 6 <= l < 20], [h for h, l in zip((0, 6, 12, 18), lst) if l >= 22 or l < 10]
res = []; summ = []
for f in sorted(glob.glob(f"{od}/*.csv")):
    sid = os.path.basename(f)[:-4]
    if sid not in cs.index: continue
    lon = cs.loc[sid, "lon"]; s = rep_shift(lon); hmax, hmin = hour_roles(s)
    try: df = pd.read_csv(f, na_values=["M"], parse_dates=["valid"], low_memory=False)
    except Exception: summ.append((sid, 0, 0, 0, 0, 0, 0, 0)); continue
    n0 = len(df)
    df = df.dropna(subset=["tmpc"])
    df = df[df.metar.astype(str).str.match(rf"^(METAR |SPECI )?{sid} \d{{6}}Z ")].sort_values("valid")
    if len(df) < 1000: summ.append((sid, n0, len(df), 0, 0, 0, 0, 0)); continue
    med = df.set_index("valid").tmpc.rolling("6h", center=True).median().values
    df = df[(df.tmpc - med).abs() <= 6].copy()
    df["sknt"] = pd.to_numeric(df.sknt, errors="coerce")
    hrs = pd.date_range("2024-02-28", "2026-12-28", freq="6h")
    m = pd.merge_asof(pd.DataFrame({"t": hrs}), df.rename(columns={"valid": "t"})[["t", "tmpc", "sknt"]], on="t",
                      direction="nearest", tolerance=pd.Timedelta("15min"))
    m["date"] = (m.t + pd.to_timedelta(s, "h")).dt.floor("D"); m["hh"] = m.t.dt.hour; m["wspd"] = m.sknt * 0.514444
    w = m.pivot_table(index="date", columns="hh", values=["tmpc", "wspd"])
    w.columns = [f"{a}_{b:02d}" for a, b in w.columns]
    w = w.reindex(index=days, columns=[f"{a}_{h:02d}" for a in ("tmpc", "wspd") for h in (0, 6, 12, 18)])
    tc = [f"tmpc_{h:02d}" for h in (0, 6, 12, 18)]; wc = [f"wspd_{h:02d}" for h in (0, 6, 12, 18)]
    ok = w[tc].notna().all(axis=1)
    cx = [f"tmpc_{h:02d}" for h in hmax]; cn = [f"tmpc_{h:02d}" for h in hmin]
    okx = w[cx].notna().all(axis=1); okn = w[cn].notna().all(axis=1); okw = w[wc].notna().all(axis=1)
    d = pd.DataFrame(index=days)
    d["tmax4"] = w[cx].max(axis=1).where(okx)   # needs only the hours it uses (many airports close at night)
    d["tmin4"] = w[cn].min(axis=1).where(okn)
    d["wmax4"] = w[wc].max(axis=1).where(okw)
    sl = df.set_index(df.valid + pd.to_timedelta(s, "h")).tmpc
    cnt = sl.resample("D").count().reindex(days)
    d["tmax_all"] = sl.resample("D").max().reindex(days).where(cnt >= 8)
    d["tmin_all"] = sl.resample("D").min().reindex(days).where(cnt >= 8)
    d["sid"] = sid; d.index.name = "date"
    res.append(d.reset_index()); summ.append((sid, n0, len(df), ok.mean(), okx.mean(), okn.mean(), okw.mean(), (cnt >= 20).mean()))
D = pd.concat(res); D.to_csv(out, index=False)
S = pd.DataFrame(summ, columns=["sid", "raw_reports", "clean_reports", "complete_frac", "frac_tmax", "frac_tmin", "frac_wind", "hourly_frac"]).set_index("sid").join(cs)
S.to_csv(out.replace(".csv", "_stations.csv"))
for q in (0.85, 0.7, 0.5): print(f">= {q:.0%} of days usable: tmax", (S.frac_tmax >= q).sum(), "tmin", (S.frac_tmin >= q).sum(), "wind", (S.frac_wind >= q).sum(), "all-4-hours", (S.complete_frac >= q).sum(), "of", len(S))
