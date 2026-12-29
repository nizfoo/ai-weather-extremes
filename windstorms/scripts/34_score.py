"""Score AI and physics models on European windstorm gusts, and test the quantile stretch out of sample.
Seasons (Jul-Jun): S1 = Mar 2024 - Jun 2025, S2 = Jul 2025 - Jun 2026, S3 = Jul - Dec 2026. Every correction is trained
on the other seasons and applied to the held-out one, so no storm is ever in its own training data.
Corrections per predictor, lead and airport:
  shift : add the airport's mean (observed peak gust - forecast) from the training seasons
  qm    : quantile map: the forecast's k-th percentile at the airport becomes the observed peak gust's k-th percentile;
          above the top training percentile the map continues with the slope of its top 10% (clipped to 1..2)
Outputs (data/):
  storm_paired.csv   AI minus physics 10 m wind on storm hits, minus the pair's usual gap at that airport and month
  storm_capture.csv  share of the observed storm excess (sustained wind at 00/06/12/18Z, and peak gust) each model shows
  storm_error.csv    error vs observed peak gust on storm hits, raw / shift / qm
  detection.csv      warning skill on all held-out days: events = peak >= airport p98 (all days) or >= 25 m/s
  corrected.parquet  the held-out corrected forecasts
Usage: 34_score.py pred_daily.parquet obs_gust_daily.csv storm_hits.csv events.csv outdir"""
import sys, numpy as np, pandas as pd
pf, oc, hc, ec, od = sys.argv[1:6]
rng = np.random.default_rng(20261229)
P = pd.read_parquet(pf); O = pd.read_csv(oc, parse_dates=["date"]); Hh = pd.read_csv(hc, parse_dates=["date"]); E = pd.read_csv(ec)
O["p98"] = O.groupby("sid").peak.transform(lambda s: s.quantile(.98))
def season(d): return np.where(d < "2025-07-01", "S1", np.where(d < "2026-07-01", "S2", "S3"))
X = P.merge(O[["sid", "date", "peak", "sust", "sust4", "p98"]], on=["sid", "date"])
X = X[X.sust4.notna()]
X["season"] = season(X.date); X["month"] = X.date.dt.month
X = X.merge(Hh[["sid", "date", "event"]], on=["sid", "date"], how="left")
X["hit"] = X.event.notna()
print("rows", len(X), X.pred.unique().tolist(), flush=True)

PQ = np.r_[np.arange(1, 100) / 100, 0.995, 0.998]
def qm_fit(f, o):
    qf, qo = np.quantile(f, PQ), np.quantile(o, PQ)
    k = np.searchsorted(PQ, 0.9)
    s = np.clip((qo[-1] - qo[k]) / max(qf[-1] - qf[k], 1e-6), 1, 2)
    return qf, qo, s
def qm_apply(x, qf, qo, s):
    y = np.interp(x, qf, qo)
    hi = x > qf[-1]; y[hi] = qo[-1] + (x[hi] - qf[-1]) * s
    lo = x < qf[0]; y[lo] = np.maximum(qo[0] + (x[lo] - qf[0]), 0)
    return y

C = []
for (pred, lead), D in X.groupby(["pred", "lead"]):
    D = D.copy(); D["shift"] = np.nan; D["qm"] = np.nan
    for s in ["S1", "S2", "S3"]:
        te = D.season == s
        if te.sum() == 0: continue
        tr = ~te
        for sid, g in D[tr].groupby("sid"):
            if len(g) < 150: continue
            t = te & (D.sid == sid)
            if not t.any(): continue
            D.loc[t, "shift"] = D.loc[t, "fc"] + (g.peak - g.fc).mean()
            qf, qo, sl = qm_fit(g.fc.values, g.peak.values)
            D.loc[t, "qm"] = qm_apply(D.loc[t, "fc"].values, qf, qo, sl)
    C.append(D)
    print(pred, lead, "held-out rows", D.qm.notna().sum(), flush=True)
C = pd.concat(C, ignore_index=True)
C.to_parquet(f"{od}/corrected.parquet")

# ---------- A: AI vs physics 10 m wind on storm hits (like for like, raw) ----------
PAIRS = [("aifs_w10", "ifs_w10"), ("aigfs_w10", "gfs_w10"), ("graphcast_w10", "gfs_w10"), ("aifs_w100", "ifs_w10"), ("ifs_w10", "gfs_w10")]
W = C.pivot_table(index=["sid", "date", "lead", "month", "hit", "event", "sust4", "peak"], columns="pred", values="fc", dropna=False).reset_index() \
    if False else None
base = C[["sid", "date", "lead", "month", "hit", "sust4", "peak"]].drop_duplicates(["sid", "date", "lead"])
ev = C[["sid", "date", "event"]].drop_duplicates(["sid", "date"])
W = C.pivot_table(index=["sid", "date", "lead"], columns="pred", values="fc").reset_index().merge(base, on=["sid", "date", "lead"]).merge(ev, on=["sid", "date"], how="left")
def boot_events(df, col, n=2000):
    g = df.groupby("event")[col].agg(["sum", "count"])
    if len(g) < 3: return np.nan, np.nan
    idx = rng.integers(0, len(g), (n, len(g)))
    m = g["sum"].values[idx].sum(1) / g["count"].values[idx].sum(1)
    return np.quantile(m, .05), np.quantile(m, .95)
rows = []
for a, b in PAIRS:
    if a not in W or b not in W: continue
    for ld in (1, 3, 5):
        D = W[(W.lead == ld) & W[a].notna() & W[b].notna()].copy()
        D["d"] = D[a] - D[b]
        norm = D[~D.hit].groupby(["sid", "month"]).d.mean().rename("dn")
        D = D.join(norm, on=["sid", "month"])
        S = D[D.hit & D.dn.notna()].copy(); S["x"] = S.d - S.dn
        lo, hi = boot_events(S, "x")
        rows.append(dict(ai=a, physics=b, lead=ld, storm_hits=len(S), events=S.event.nunique(), raw_gap=S.d.mean(),
                         usual_gap=S.dn.mean(), storm_extra=S.x.mean(), lo90=lo, hi90=hi,
                         top_quarter_extra=S[S.peak >= S.peak.quantile(.75)].x.mean()))
A = pd.DataFrame(rows).round(3); A.to_csv(f"{od}/storm_paired.csv", index=False); print(A.to_string(), flush=True)

# ---------- B: share of the observed storm excess each model shows ----------
rows = []
for pred, D in C.groupby("pred"):
    for ld in (1, 3, 5):
        g = D[D.lead == ld].copy()
        nf = g[~g.hit].groupby(["sid", "month"]).fc.mean().rename("fn")
        no = g[~g.hit].groupby(["sid", "month"])[["sust4", "peak"]].mean().rename(columns={"sust4": "on", "peak": "pn"})
        g = g.join(nf, on=["sid", "month"]).join(no, on=["sid", "month"])
        S = g[g.hit & g.fn.notna()]
        if len(S) < 50: continue
        fe, oe, pe = (S.fc - S.fn), (S.sust4 - S.on), (S.peak - S.pn)
        rows.append(dict(pred=pred, lead=ld, storm_hits=len(S), events=S.event.nunique(), fc_excess=fe.mean(), obs_sust_excess=oe.mean(),
                         obs_peak_excess=pe.mean(), share_of_sust=fe.sum() / oe.sum(), share_of_peak=fe.sum() / pe.sum()))
B = pd.DataFrame(rows).round(3); B.to_csv(f"{od}/storm_capture.csv", index=False); print(B.to_string(), flush=True)

# ---------- C: error vs observed peak gust on storm hits (held-out) ----------
rows = []
for (pred, ld), D in C[C.hit & C.qm.notna()].groupby(["pred", "lead"]):
    for m in ["fc", "shift", "qm"]:
        e = D[m] - D.peak
        rows.append(dict(pred=pred, lead=ld, method={"fc": "raw"}.get(m, m), storm_hits=len(D), events=D.event.nunique(),
                         bias=e.mean(), mae=e.abs().mean(), median_err=e.median(), share_within_5=(e.abs() <= 5).mean()))
Cc = pd.DataFrame(rows).round(3); Cc.to_csv(f"{od}/storm_error.csv", index=False); print(Cc.to_string(), flush=True)

# ---------- D: warning skill on all held-out days ----------
def ets(f, o):
    h = (f & o).sum(); fa = (f & ~o).sum(); mi = (~f & o).sum(); n = len(f)
    r = (h + fa) * (h + mi) / n
    return dict(hits=h, false_alarms=fa, misses=mi, pod=h / max(h + mi, 1), far=fa / max(h + fa, 1), freq_bias=(h + fa) / max(h + mi, 1),
                ets=(h - r) / max(h + fa + mi - r, 1e-9))
rows = []
GROUPS = {"ecmwf": ["aifs_w10", "ifs_w10", "ifs_fg"], "ecmwf_100m": ["aifs_w100", "aifs_w10", "ifs_w10", "ifs_fg"],
          "noaa_aigfs": ["aigfs_w10", "gfs_w10", "gfs_gust"], "noaa_graphcast": ["graphcast_w10", "gfs_w10", "gfs_gust"]}
for gname, preds in GROUPS.items():
    if not all(p in set(C.pred) for p in preds): continue
    for ld in (1, 3, 5):
        Q = C[(C.lead == ld) & C.pred.isin(preds) & C.qm.notna()]
        keys = Q.groupby(["sid", "date"]).pred.nunique(); keys = keys[keys == len(preds)].index
        Q = Q.set_index(["sid", "date"]).loc[keys].reset_index()
        Q["wk"] = Q.date.dt.to_period("W").astype(str)
        for evname, thr in [("p98", None), ("25ms", 25.0)]:
            for pred in preds:
                q = Q[Q.pred == pred]
                T = q.p98.values if thr is None else np.full(len(q), thr)
                o = q.peak.values >= T
                for m in ["fc", "shift", "qm"]:
                    f = q[m].values >= T
                    r = ets(f, o)
                    # bootstrap over weeks for ETS
                    wk = q.wk.values; uw = np.unique(wk); wi = {w: i for i, w in enumerate(uw)}; wid = np.array([wi[w] for w in wk])
                    cnt = np.zeros((len(uw), 3))
                    np.add.at(cnt, wid, np.c_[f & o, f & ~o, ~f & o])
                    nn = np.bincount(wid, minlength=len(uw))
                    bs = []
                    for _ in range(300):
                        s = rng.integers(0, len(uw), len(uw)); h, fa, mi = cnt[s].sum(0); n = nn[s].sum()
                        rr = (h + fa) * (h + mi) / n; bs.append((h - rr) / max(h + fa + mi - rr, 1e-9))
                    rows.append(dict(group=gname, lead=ld, event=evname, pred=pred, method={"fc": "raw"}.get(m, m), days=len(q), events=o.sum(), **r,
                                     ets_lo90=np.quantile(bs, .05), ets_hi90=np.quantile(bs, .95)))
                # ranking skill: ETS when the forecast threshold is set so warnings are as frequent as events
                x = q.qm.values if thr is None else q.qm.values
                if thr is None:
                    z = (q.qm.values - q.p98.values)
                else:
                    z = q.qm.values - thr
                k = o.sum(); cut = np.sort(z)[::-1][k - 1] if k > 0 else np.inf
                r = ets(z >= cut, o)
                rows.append(dict(group=gname, lead=ld, event=evname, pred=pred, method="matched_freq", days=len(q), events=k, **r, ets_lo90=np.nan, ets_hi90=np.nan))
Dd = pd.DataFrame(rows).round(3); Dd.to_csv(f"{od}/detection.csv", index=False)
print(Dd[Dd.event == "p98"].to_string(), flush=True)
