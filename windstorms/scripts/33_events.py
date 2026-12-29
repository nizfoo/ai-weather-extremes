"""Find European windstorm days from the airports themselves and attach storm names.
A storm hit = an airport-day whose observed peak gust is at or above that airport's 98th percentile (all days) and
at least 18 m/s (35 kt). A storm day = a day with storm hits at 12 or more airports. Consecutive storm days form
one event. Events are labelled with any named storm (data/storm_names.csv) whose dates overlap; FU Berlin names
every low, so unlabelled events are still real storms, just not named by the national services listed.
Usage: 33_events.py obs_gust_daily.csv storm_names.csv stations.csv out_events.csv out_hits.csv"""
import sys, numpy as np, pandas as pd
oc, nc, stc, oe, oh = sys.argv[1:6]
O = pd.read_csv(oc, parse_dates=["date"]); N = pd.read_csv(nc, parse_dates=["start", "end"]); S = pd.read_csv(stc)
O["p98"] = O.groupby("sid").peak.transform(lambda s: s.quantile(.98))
H = O[(O.peak >= O.p98) & (O.peak >= 18)]
c = H.groupby("date").size()
days = c[c >= 12].index.sort_values()
ev, k, prev = {}, 0, None
for d in days:
    if prev is None or (d - prev).days > 1: k += 1
    ev[d] = k; prev = d
H = H[H.date.isin(days)].copy(); H["event"] = H.date.map(ev)
H = H.merge(S, on="sid")
rows = []
for e, g in H.groupby("event"):
    d0, d1 = g.date.min(), g.date.max()
    nm = N[(N.start <= d1 + pd.Timedelta(days=1)) & (N.end >= d0 - pd.Timedelta(days=1))].name.tolist()
    top = g.loc[g.peak.idxmax()]
    rows.append(dict(event=e, start=d0.date(), end=d1.date(), names="/".join(nm), airports=g.sid.nunique(),
                     hits=len(g), max_peak=top.peak, max_at=top.sid, lat=round(g.lat.mean(), 1), lon=round(g.lon.mean(), 1)))
E = pd.DataFrame(rows)
E["season"] = [f"{y-1}-{str(y)[2:]}" if m < 7 else f"{y}-{str(y+1)[2:]}" for y, m in zip(pd.to_datetime(E.start).dt.year, pd.to_datetime(E.start).dt.month)]
E.to_csv(oe, index=False)
H[["event", "sid", "date", "peak", "sust", "p98"]].to_csv(oh, index=False)
print(E.to_string())
print("events", len(E), "named", (E.names != "").sum(), "hits", len(H))
used = set(E.names.str.split("/").explode()) - {""}
print("named storms with no event:", [n for n in N.name if n not in used])
