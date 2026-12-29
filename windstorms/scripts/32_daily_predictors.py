"""Turn the 6-hourly / 3-hourly forecast fields into one daily wind predictor per model, airport, valid day and lead.
  <model>_w10  : highest 10 m wind speed at 00/06/12/18Z of the valid day (all models; AI models only output 6-hourly)
  ifs_fg       : highest IFS 10 m gust field over 00..21Z every 3 h (8 samples; see 30_fetch_gust.py)
  ifs_fg4, gfs_gust4 : the same at 00/06/12/18Z only (like-for-like sampling with the AI models)
  gfs_gust     : highest GFS surface gust over 00..21Z every 3 h
  aifs_w100    : highest AIFS 100 m wind speed at 00/06/12/18Z
GraphCast-GFS is kept only for runs up to Dec 18, 2025 (later files in that bucket are AIGFS development output).
AIFS runs missing from the Google Cloud mirror come from the AWS copy (forecasts/aifs_backfill.csv).
AIGFS = NOAA's AIGFS dev-2.5 test runs (Jan 2025 - Feb 2026) plus operational AIGFS (from Apr 2026).
Usage: 32_daily_predictors.py europe_forecast_dir gust_dir stations.csv out.parquet"""
import sys, os, numpy as np, pandas as pd
fdir, gdir, stc, out = sys.argv[1:5]
SIDS = list(pd.read_csv(stc).sid)

def load(fn, model_filter=None):
    hdr = pd.read_csv(fn, nrows=0).columns
    cols = ["model", "version", "init", "step", "var"] + [s for s in SIDS if s in hdr]
    d = pd.read_csv(fn, usecols=cols)
    d = d.drop_duplicates(["model", "init", "step", "var"])
    return d

def speed(d, uv, name):
    u = d[d["var"] == uv[0]].set_index(["init", "step"]).drop(columns=["model", "version", "var"])
    v = d[d["var"] == uv[1]].set_index(["init", "step"]).drop(columns=["model", "version", "var"])
    u, v = u.align(v, join="inner")
    return np.sqrt(u ** 2 + v ** 2).assign(var=name).reset_index()

def daily(w, name, hours):
    w = w[(w.step % 24).isin(hours)].copy()
    w["lead"] = w.step // 24
    w["date"] = pd.to_datetime(w.init) + pd.to_timedelta(w.lead, unit="D")
    L = w.drop(columns=["var", "init", "step"]).melt(["date", "lead"], var_name="sid", value_name="v").dropna()
    g = L.groupby(["sid", "date", "lead"]).v.agg(["max", "count"]).reset_index()
    g = g[g["count"] == len(hours)].drop(columns="count").rename(columns={"max": "fc"})
    g["pred"] = name
    print(name, len(g), g.date.min().date(), g.date.max().date(), flush=True)
    return g

H4, H8 = [0, 6, 12, 18], [0, 3, 6, 9, 12, 15, 18, 21]
parts = []
for m in ["aifs", "ifs", "gfs", "graphcast", "aigfs_hc", "aigfs"]:
    d = load(os.path.join(fdir, f"fc_{m}.csv"))
    if m == "graphcast": d = d[d.init <= "2025-12-18"]
    bf = os.path.join(gdir, "aifs_backfill.csv")
    if m == "aifs" and os.path.exists(bf):  # AIFS runs missing from the Google mirror, taken from the AWS copy
        d = pd.concat([d, load(bf)], ignore_index=True).drop_duplicates(["init", "step", "var"])
    w = speed(d, ("u10", "v10"), "w10")
    parts.append(daily(w, f"{m}_w10", H4))
fg = load(os.path.join(gdir, "fg_ifs.csv")).drop(columns=["model", "version"])
parts += [daily(fg, "ifs_fg", H8), daily(fg, "ifs_fg4", H4)]
gg = load(os.path.join(gdir, "gust_gfs.csv")).drop(columns=["model", "version"])
parts += [daily(gg, "gfs_gust", H8), daily(gg, "gfs_gust4", H4)]
fa = os.path.join(gdir, "w100_aifs.csv")
if os.path.exists(fa):
    a = load(fa)
    parts.append(daily(speed(a, ("u100", "v100"), "w100"), "aifs_w100", H4))
P = pd.concat(parts, ignore_index=True)
# one AIGFS series: test runs then operational (operational wins where both exist)
a = P.pred.isin(["aigfs_hc_w10", "aigfs_w10"])
A = P[a].copy(); A["src"] = np.where(A.pred == "aigfs_w10", "oper", "hc")
A = A.sort_values("src", ascending=False).drop_duplicates(["sid", "date", "lead"]); A["pred"] = "aigfs_w10"
P = pd.concat([P[~a].assign(src=""), A], ignore_index=True)
P["fc"] = P.fc.astype("float32")
P.to_parquet(out)
print(P.groupby("pred").size())
