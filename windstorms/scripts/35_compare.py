"""Head-to-head comparisons on identical airport-days, with week-block bootstrap 90% ranges.
  compare_ets.csv   : ETS difference (A minus B) for warning pairs that matter, events p98 and >= 25 m/s
  compare_storm.csv : error vs observed peak gust on storm hits, both forecasts on the same hits
  per_storm_day3.csv: per storm (day-3 forecasts): mean observed peak gust at the airports it hit, and each model's
                      corrected / gust-field forecast for the same airports
Usage: 35_compare.py corrected.parquet events.csv outdir"""
import sys, numpy as np, pandas as pd
cf, ec, od = sys.argv[1:4]
C = pd.read_parquet(cf); E = pd.read_csv(ec)
rng = np.random.default_rng(7)
CMP = [("aifs_w10", "qm", "ifs_fg", "fc"), ("aifs_w10", "qm", "ifs_fg", "qm"), ("aifs_w10", "qm", "ifs_w10", "qm"),
       ("aigfs_w10", "qm", "gfs_gust", "fc"), ("aigfs_w10", "qm", "gfs_gust", "qm"), ("aigfs_w10", "qm", "gfs_w10", "qm"),
       ("graphcast_w10", "qm", "gfs_gust", "fc"), ("graphcast_w10", "qm", "gfs_gust", "qm"), ("graphcast_w10", "qm", "gfs_w10", "qm"),
       ("ifs_fg", "qm", "ifs_fg", "fc"), ("gfs_gust", "qm", "gfs_gust", "fc"), ("aifs_w100", "qm", "aifs_w10", "qm")]
def cnt(f, o): return np.c_[f & o, f & ~o, ~f & o].astype(int)
def ets_from(c, n):
    h, fa, mi = c; r = (h + fa) * (h + mi) / n
    return (h - r) / max(h + fa + mi - r, 1e-9)
rows = []
for a, am, b, bm in CMP:
    for ld in (1, 3, 5):
        A = C[(C.pred == a) & (C.lead == ld)].set_index(["sid", "date"]); B = C[(C.pred == b) & (C.lead == ld)].set_index(["sid", "date"])
        J = A[[am, "peak", "p98", "hit"]].join(B[[bm]].rename(columns={bm: "b"}), how="inner").dropna()
        J = J.rename(columns={am: "a"}).reset_index()
        J["wk"] = J.date.dt.to_period("W").astype(str)
        wid = pd.factorize(J.wk)[0]; nw = wid.max() + 1; nn = np.bincount(wid, minlength=nw)
        for evn, T in [("p98", J.p98.values), ("25ms", np.full(len(J), 25.0))]:
            o = J.peak.values >= T
            ca = np.zeros((nw, 3)); cb = np.zeros((nw, 3))
            np.add.at(ca, wid, cnt(J.a.values >= T, o)); np.add.at(cb, wid, cnt(J.b.values >= T, o))
            ea, eb = ets_from(ca.sum(0), len(J)), ets_from(cb.sum(0), len(J))
            bs = []
            for _ in range(1000):
                s = rng.integers(0, nw, nw); n = nn[s].sum()
                bs.append(ets_from(ca[s].sum(0), n) - ets_from(cb[s].sum(0), n))
            ha, fa_a, _ = ca.sum(0); hb, fa_b, _ = cb.sum(0)
            rows.append(dict(a=f"{a} {am}".replace(" fc", " raw"), b=f"{b} {bm}".replace(" fc", " raw"), lead=ld, event=evn, days=len(J), events=o.sum(),
                             ets_a=round(ea, 3), ets_b=round(eb, 3), diff=round(ea - eb, 3), lo90=round(np.quantile(bs, .05), 3), hi90=round(np.quantile(bs, .95), 3),
                             hits_a=ha, hits_b=hb, false_alarms_a=fa_a, false_alarms_b=fa_b))
STORM = []
# second pass for storm errors (kept simple and separate)
for a, am, b, bm in CMP:
    for ld in (1, 3, 5):
        A = C[(C.pred == a) & (C.lead == ld) & C.hit].set_index(["sid", "date"]); B = C[(C.pred == b) & (C.lead == ld) & C.hit].set_index(["sid", "date"])
        S = A[[am, "peak", "event"]].rename(columns={am: "a"}).join(B[[bm]].rename(columns={bm: "b"}), how="inner").dropna()
        if not len(S): continue
        ev = S.groupby("event").apply(lambda g: pd.Series({"da": (g.a - g.peak).abs().sum(), "db": (g.b - g.peak).abs().sum(), "n": len(g)}))
        bs = []
        for _ in range(1000):
            s = rng.integers(0, len(ev), len(ev)); x = ev.iloc[s].sum()
            bs.append((x.da - x.db) / x.n)
        STORM.append(dict(a=f"{a} {am}".replace(" fc", " raw"), b=f"{b} {bm}".replace(" fc", " raw"), lead=ld, storm_hits=len(S), events=len(ev),
                          bias_a=round((S.a - S.peak).mean(), 2), bias_b=round((S.b - S.peak).mean(), 2), mae_a=round((S.a - S.peak).abs().mean(), 2),
                          mae_b=round((S.b - S.peak).abs().mean(), 2), mae_diff=round((S.a - S.peak).abs().mean() - (S.b - S.peak).abs().mean(), 2),
                          lo90=round(np.quantile(bs, .05), 2), hi90=round(np.quantile(bs, .95), 2)))
pd.DataFrame(rows).to_csv(f"{od}/compare_ets.csv", index=False)
pd.DataFrame(STORM).to_csv(f"{od}/compare_storm.csv", index=False)
# per storm, day 3
cols = {("aifs_w10", "qm"): "AIFS stretched", ("ifs_fg", "fc"): "IFS gust", ("aigfs_w10", "qm"): "AIGFS stretched",
        ("gfs_gust", "fc"): "GFS gust", ("graphcast_w10", "qm"): "GraphCast stretched", ("aifs_w10", "fc"): "AIFS 10 m raw", ("ifs_w10", "fc"): "IFS 10 m raw"}
H = C[C.hit & (C.lead == 3)]
out = []
for e, g in H.groupby("event"):
    r = dict(event=int(e))
    sids = g.sid.unique()
    for (p, m), name in cols.items():
        q = g[g.pred == p]
        r[name] = round((q[m] - q.peak).mean(), 1) if len(q) >= 0.8 * len(sids) and len(q) else np.nan
    r["observed peak gust"] = round(g.drop_duplicates(["sid", "date"]).peak.mean(), 1); r["hits_scored"] = len(g.drop_duplicates(["sid", "date"]))
    out.append(r)
N = E.merge(pd.DataFrame(out), on="event")
N = N[["event", "start", "end", "names", "hits_scored", "observed peak gust"] + list(cols.values())]
N.to_csv(f"{od}/per_storm_day3.csv", index=False)
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).query("event=='p98'").to_string()); print(pd.DataFrame(rows).query("event=='25ms'").to_string())
print(pd.DataFrame(STORM).to_string()); print(N.to_string())
