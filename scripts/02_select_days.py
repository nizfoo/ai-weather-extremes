"""Pick extreme days at ETAR (Mar 2024 - Dec 2026, the window with AI archives) plus a control sample."""
import sys, pandas as pd, numpy as np
obs_csv, raw_csv, out = sys.argv[1:4]
w = pd.read_csv(obs_csv, index_col=0, parse_dates=True)
raw = pd.read_csv(raw_csv, na_values=["M"], parse_dates=["valid"])
raw = raw[(raw.valid.dt.minute == 55) & raw.metar.str.match(r"^ETAR \d{6}Z ")]  # routine hourlies, ETAR only
w["wmax_hourly"] = (raw.set_index("valid").sknt.astype(float) * 0.514444).resample("D").max().reindex(w.index)
w = w.loc["2024-03-02":"2026-12-26"]
N = 15
hot = w.nlargest(N, "tmax_all").index
cold = w.nsmallest(N, "tmin_all").index
windy = w.nlargest(N, "wmax4").index  # synoptic-time wind, which is what 6-hourly model output can be scored on
rng = np.random.default_rng(42)
pool = w.index.difference(hot.union(cold).union(windy))
ctrl = pd.DatetimeIndex(sorted(rng.choice(pool, 75, replace=False)))
rows = []
for cat, idx in [("hot", hot), ("cold", cold), ("windy", windy), ("control", ctrl)]:
    for d in idx: rows.append((d.date(), cat))
sel = pd.DataFrame(rows, columns=["date", "category"])
sel.to_csv(out, index=False)
for cat, idx in [("hot", hot), ("cold", cold), ("windy", windy)]:
    col = {"hot": "tmax_all", "cold": "tmin_all", "windy": "wmax4"}[cat]
    s = w.loc[idx, col].sort_index()
    # events: consecutive-ish days (gap <=2d) count as one event
    ev = (s.index.to_series().diff() > pd.Timedelta("2D")).cumsum()
    print(cat, "days", len(s), "events", ev.nunique())
    print(s.round(1).to_string())
print("control", len(ctrl), "total unique dates", sel.date.nunique())
