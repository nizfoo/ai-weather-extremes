"""Daily synoptic-time obs for many stations. Same QC and sampling as 01_obs.py.
Usage: 13_obs_europe.py obs_dir candidates.csv out.csv"""
import sys, glob, os, numpy as np, pandas as pd
od, cand, out = sys.argv[1:4]
cs = pd.read_csv(cand).set_index("sid")
days = pd.date_range("2024-03-01", "2026-12-26")
res = []; summ = []
for f in sorted(glob.glob(f"{od}/*.csv")):
    sid = os.path.basename(f)[:-4]
    try: df = pd.read_csv(f, na_values=["M"], parse_dates=["valid"], low_memory=False)
    except Exception: continue
    n0 = len(df)
    df = df.dropna(subset=["tmpc"])
    df = df[df.metar.astype(str).str.match(rf"^(METAR |SPECI )?(K|P)?{sid} \d{{6}}Z ")].sort_values("valid")
    if len(df) < 1000: summ.append((sid, n0, 0)); continue
    med = df.set_index("valid").tmpc.rolling("6h", center=True).median().values
    df = df[(df.tmpc - med).abs() <= 6]
    df["sknt"] = pd.to_numeric(df.sknt, errors="coerce")
    hrs = pd.date_range("2024-03-01", "2026-12-27", freq="6h")
    m = pd.merge_asof(pd.DataFrame({"t": hrs}), df.rename(columns={"valid": "t"})[["t", "tmpc", "sknt"]], on="t",
                      direction="nearest", tolerance=pd.Timedelta("15min"))
    m["date"] = m.t.dt.floor("D"); m["hh"] = m.t.dt.hour; m["wspd"] = m.sknt * 0.514444
    w = m.pivot_table(index="date", columns="hh", values=["tmpc", "wspd"])
    w.columns = [f"{a}_{b:02d}" for a, b in w.columns]
    w = w.reindex(index=days, columns=[f"{a}_{h:02d}" for a in ("tmpc", "wspd") for h in (0, 6, 12, 18)])
    tc = [f"tmpc_{h:02d}" for h in (0, 6, 12, 18)]; wc = [f"wspd_{h:02d}" for h in (0, 6, 12, 18)]
    ok = w[tc].notna().all(axis=1)
    d = pd.DataFrame(index=days)
    d["tmax4"] = w[["tmpc_06", "tmpc_12", "tmpc_18"]].max(axis=1).where(ok)
    d["tmin4"] = w[["tmpc_00", "tmpc_06"]].min(axis=1).where(ok)
    d["wmax4"] = w[wc].max(axis=1).where(w[wc].notna().all(axis=1))
    s = df.set_index("valid").tmpc
    cnt = s.resample("D").count().reindex(days)
    d["tmax_all"] = s.resample("D").max().reindex(days).where(cnt >= 20)
    d["tmin_all"] = s.resample("D").min().reindex(days).where(cnt >= 20)
    d["sid"] = sid; d.index.name = "date"
    res.append(d.reset_index()); summ.append((sid, n0, ok.mean()))
D = pd.concat(res); D.to_csv(out, index=False)
S = pd.DataFrame(summ, columns=["sid", "raw_reports", "complete_frac"]).set_index("sid").join(cs)
S.to_csv(out.replace(".csv", "_stations.csv"))
print(len(S), "stations;", (S.complete_frac >= 0.85).sum(), "with >=85% complete days")
