"""Daily observed wind at the European airports from METARs (UTC days).
Per report the wind group (dddffGggKT / MPS / KMH) gives sustained speed ff and, when reported, gust gg (METAR gusts
are the 3-s peak in the 10 min before the report and are only coded when they beat the mean by >=10 kt).
Daily values (m/s):
  peak   : highest of max(ff, gg) over all reports of the day  -> 'observed peak gust'
  sust   : highest sustained ff over all reports
  sust4  : highest sustained ff at 00/06/12/18Z (+-10 min), the same times the AI models output
  nrep   : distinct clock hours with a report; days with < 20 are dropped
Sustained speeds above 45 m/s and gusts above 2.5x and 15 m/s over the mean wind are dropped as faults.
Reports whose text names another station are removed (IEM feeds carry a few), as are gusts > 70 m/s and isolated
spikes (a report above 15 m/s with no report within 2 h reaching 60% of it).
Usage: 31_obs_gust.py obs_dir stations.csv out.csv"""
import sys, re, glob, os, numpy as np, pandas as pd
od, stc, out = sys.argv[1:4]
st = pd.read_csv(stc)
W = re.compile(r"\b(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?(KT|MPS|KMH)\b")
F = {"KT": 0.514444, "MPS": 1.0, "KMH": 1 / 3.6}
res = []
NSP = [0, 0]
for sid in st.sid:
    fn = os.path.join(od, f"{sid}.csv")
    if not os.path.exists(fn): continue
    d = pd.read_csv(fn, usecols=["station", "valid", "metar"])
    d = d[d.metar.astype(str).str.contains(rf"(?:^|\s){sid}\s\d{{6}}Z", regex=True)]
    m = d.metar.astype(str).str.extract(W)
    f = m[3].map(F)
    d["ff"] = pd.to_numeric(m[1], errors="coerce") * f
    d["gg"] = pd.to_numeric(m[2], errors="coerce") * f
    d = d[d.ff.notna() & (d.ff <= 45)]
    # gust factor check: a gust above 2.5x the mean wind and 15 m/s above it is a sensor fault (e.g. 4 kt gusting 95 kt)
    d.loc[(d.gg > 2.5 * d.ff) & (d.gg > d.ff + 15), "gg"] = np.nan
    d.loc[d.gg > 70, "gg"] = np.nan
    t = pd.to_datetime(d.valid)
    d = d.assign(t=t).sort_values("t").drop_duplicates("t")
    # spike check: a speed (sustained, or gust) above 15 m/s counts only if another report within 2 h, before or
    # after, reaches at least 60% of it; isolated typos (e.g. 51 m/s gust beside 7 m/s winds) are removed
    pk0 = np.fmax(d.ff, d.gg).values; tt = d.t.values.astype("datetime64[m]").astype(np.int64)
    ok = np.ones(len(d), bool)
    for i in np.where(pk0 > 15)[0]:
        j = np.where((np.abs(tt - tt[i]) <= 120) & (np.arange(len(d)) != i))[0]
        if len(j) == 0 or np.nanmax(pk0[j]) < 0.6 * pk0[i]: ok[i] = False
    NSP[0] += (~ok).sum(); NSP[1] += len(d)
    d = d[ok]; t = d.t
    d["date"] = t.dt.floor("D"); d["hr"] = t.dt.hour
    mins = t.dt.hour * 60 + t.dt.minute
    syn = np.min(np.abs(mins.values[:, None] - np.array([0, 360, 720, 1080, 1440])[None, :]), axis=1) <= 10
    d["pk"] = np.fmax(d.ff, d.gg)
    # a report at 23:50+ is the 00Z synoptic report of the next day
    ds = d[syn].copy(); ds.loc[t[syn].dt.hour == 23, "date"] += pd.Timedelta(days=1)
    g = d.groupby("date").agg(peak=("pk", "max"), sust=("ff", "max"), nrep=("hr", "nunique"), ngust=("gg", "count"))
    g["sust4"] = ds.groupby("date").ff.max()
    g["n4"] = ds.groupby("date").ff.count()
    g = g[g.nrep >= 20].reset_index(); g["sid"] = sid
    res.append(g)
    print(sid, len(g), flush=True)
R = pd.concat(res).round(2)
R.to_csv(out, index=False)
print('spike reports removed', NSP)
print(R.describe())
