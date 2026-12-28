"""Build ETAR daily synoptic-time observations (00/06/12/18Z) from IEM METAR download.
Each synoptic hour HH uses the routine METAR from HH-1:55 (ETAR's routine time) or
the nearest report within 15 min of HH:00."""
import sys, pandas as pd, numpy as np
src, out = sys.argv[1], sys.argv[2]
df = pd.read_csv(src, na_values=["M"], parse_dates=["valid"])
df = df.dropna(subset=["tmpc"]).sort_values("valid")
# QC 1: IEM's ETAR feed contains reports from other stations (e.g. "ETAR HEBA ...", "ETAR KNUC ...").
n0 = len(df)
df = df[df.metar.str.match(r"^ETAR \d{6}Z ")]
# QC 2: drop spikes >6 C away from the median of reports within +-3 h
med = df.set_index("valid").tmpc.rolling("6h", center=True).median().values
df = df[(df.tmpc - med).abs() <= 6]
print("QC removed", n0 - len(df), "of", n0, "reports")
df["sknt"] = df["sknt"].astype(float)
# nearest report to each synoptic hour
hours = pd.date_range(df.valid.min().ceil("6h"), df.valid.max().floor("6h"), freq="6h")
t = pd.DataFrame({"t": hours})
m = pd.merge_asof(t, df.rename(columns={"valid": "t"}), on="t", direction="nearest", tolerance=pd.Timedelta("15min"))
m["wspd_ms"] = m["sknt"] * 0.514444
m["date"] = m.t.dt.floor("D"); m["hh"] = m.t.dt.hour
w = m.pivot_table(index="date", columns="hh", values=["tmpc", "wspd_ms"])
w.columns = [f"{a}_{b:02d}" for a, b in w.columns]
w["n_t"] = w[[c for c in w if c.startswith("tmpc_")]].notna().sum(axis=1)
w = w[w.n_t == 4]
w["tmax4"] = w[["tmpc_06", "tmpc_12", "tmpc_18"]].max(axis=1)
w["tmin4"] = w[["tmpc_00", "tmpc_06"]].min(axis=1)
w["wmax4"] = w[[c for c in w if c.startswith("wspd_ms_")]].max(axis=1)
# true daily extremes from all reports, for context
d = df.set_index("valid")
w["tmax_all"] = d.tmpc.resample("D").max().reindex(w.index)
w["tmin_all"] = d.tmpc.resample("D").min().reindex(w.index)
w.to_csv(out)
print(len(w), w.index.min(), w.index.max())
print(w[["tmax4","tmin4","wmax4","tmax_all","tmin_all"]].describe().round(1))
