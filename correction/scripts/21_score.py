"""Score corrected forecasts on held-out airports (half B) in the held-out year (2026).
Usage: 21_score.py test_corrected.parquet europe_pairs.parquet us_pairs.parquet out_dir [tag]
Events: a day beyond the airport's own 95th (or 99th) percentile of the training years (hot max T, windy hours),
or below its 5th (1st) percentile (cold min T). The same fixed threshold is used for the observation and for
every forecast, so a forecast that undersells the extreme misses the event and one that oversells raises a false alarm.
Scores: ETS (equitable threat score, 0 = no skill, 1 = perfect), hit rate, false alarm ratio, frequency bias
(forecast events / observed events, 1 = right number), mean error on observed events (undersell) and on
forecast events (oversell), and mean absolute error on all days and on ordinary days.
Uncertainty: 90% bootstrap over ISO weeks, all airports in a week resampled together."""
import sys, numpy as np, pandas as pd
tc, eu, us, od = sys.argv[1:5]; TAG = sys.argv[5] if len(sys.argv) > 5 else "main"
METH = ["raw", "shift", "lin", "qm", "qm_pool"]
T = pd.read_parquet(tc); T = T[T.half == "B"].dropna(subset=METH)
O = pd.concat([pd.read_parquet(f, columns=["sid", "date", "var", "obs"]) for f in (eu, us)])
O = O[O.date < pd.Timestamp(T.date.min()).replace(day=1)].drop_duplicates(["sid", "var", "date"])
CAT = {"hot": ("tmax4", 1), "cold": ("tmin4", -1), "windy": ("wmax4", 1)}
TH = []
for c, (v, sgn) in CAT.items():
    for q in (0.95, 0.99):
        qq = q if sgn > 0 else 1 - q
        t = O[O["var"] == v].groupby("sid").obs.quantile(qq).rename("thr").reset_index().assign(category=c, level=int(q * 100))
        TH.append(t)
TH = pd.concat(TH)
T["wk"] = T.date.dt.strftime("%G-%V")
rng = np.random.default_rng(3)

def weekly(g, sgn, fcols):
    """per-week sums for events and errors, per method column"""
    o = (sgn * (g.obs - g.thr) >= 0).values
    d = {"n": np.ones(len(g)), "o": o.astype(float)}
    for m in fcols:
        f = (sgn * (g[m] - g.thr) >= 0).values; e = (g[m] - g.obs).values
        d[f"h_{m}"] = (o & f); d[f"f_{m}"] = (~o & f)
        d[f"ae_{m}"] = np.abs(e); d[f"aen_{m}"] = np.abs(e) * ~o
        d[f"eo_{m}"] = e * o; d[f"ef_{m}"] = e * f
    return pd.DataFrame(d).groupby(g.wk.values).sum()

def scores(W, m):
    n, o, h, fa = W.n.sum(), W.o.sum(), W[f"h_{m}"].sum(), W[f"f_{m}"].sum()
    fy = h + fa; miss = o - h; hr = (o * fy) / n
    ets = (h - hr) / (h + miss + fa - hr) if (h + miss + fa - hr) > 0 else np.nan
    return dict(ets=ets, hit=h / o if o else np.nan, far=fa / fy if fy else np.nan, fbias=fy / o if o else np.nan,
                mae=W[f"ae_{m}"].sum() / n, mae_normal=W[f"aen_{m}"].sum() / (n - o),
                err_obs_events=W[f"eo_{m}"].sum() / o if o else np.nan, err_fc_events=W[f"ef_{m}"].sum() / fy if fy else np.nan)

PAIRS = [p for p in [("aifs", "ifs"), ("graphcast", "gfs"), ("aigfs", "gfs")] if p[0] in set(T.model) and p[1] in set(T.model)]
SPLIT = T.date.min().strftime("%Y-%m-01")
rows, diffs = [], []
for reg in ["all", "europe", "us"]:
    TR = T if reg == "all" else T[T.region == reg]
    for a, b in PAIRS:
        A = TR[TR.model == a]; B = TR[TR.model == b]
        J = A.merge(B[["sid", "date", "var", "lead"] + METH], on=["sid", "date", "var", "lead"], suffixes=("", "_p"))
        cols = METH + [m + "_p" for m in METH]
        for c, (v, sgn) in CAT.items():
            for lvl in (95, 99):
                G = J[J["var"] == v].merge(TH[(TH.category == c) & (TH.level == lvl)][["sid", "thr"]], on="sid")
                for ld, g in G.groupby("lead"):
                    W = weekly(g, sgn, cols)
                    base = dict(region=reg, ai=a, physics=b, category=c, level=lvl, lead=ld, airports=g.sid.nunique(), days=len(g), events=int(W.o.sum()), weeks=len(W))
                    for m in cols:
                        rows.append({**base, "model": a if not m.endswith("_p") else b, "method": m[:-2] if m.endswith("_p") else m, **scores(W, m)})
                    if reg != "all": continue
                    idx = rng.integers(0, len(W), (1000, len(W)))
                    comps = [(f"{a}:{m} vs {b}:raw", m, "raw_p") for m in METH] + [(f"{a}:{m} vs {b}:{m}", m, m + "_p") for m in METH[1:]] + [(f"{a}:{m} vs {a}:shift", m, "shift") for m in ["qm", "qm_pool", "lin"]] + [(f"{b}:{m} vs {b}:shift", m + "_p", "shift_p") for m in ["qm", "qm_pool"]]
                    bs = {k: [] for k, _, _ in comps}
                    for i in idx:
                        Wi = W.iloc[i]
                        for k, x, y in comps:
                            sx, sy = scores(Wi, x), scores(Wi, y); bs[k].append((sx["ets"] - sy["ets"], sx["mae"] - sy["mae"], sx["mae_normal"] - sy["mae_normal"]))
                    for k, x, y in comps:
                        s = np.array(bs[k]); sx, sy = scores(W, x), scores(W, y)
                        diffs.append({**base, "comparison": k, "d_ets": sx["ets"] - sy["ets"], "d_ets_lo": np.nanpercentile(s[:, 0], 5), "d_ets_hi": np.nanpercentile(s[:, 0], 95),
                                      "d_mae": sx["mae"] - sy["mae"], "d_mae_lo": np.percentile(s[:, 1], 5), "d_mae_hi": np.percentile(s[:, 1], 95),
                                      "d_mae_normal": sx["mae_normal"] - sy["mae_normal"], "d_mae_normal_lo": np.percentile(s[:, 2], 5), "d_mae_normal_hi": np.percentile(s[:, 2], 95)})
                print(reg, a, b, c, lvl, flush=True)
S = pd.DataFrame(rows).drop_duplicates(["region", "ai", "physics", "category", "level", "lead", "model", "method"])
S.round(4).to_csv(f"{od}/scores_{TAG}.csv", index=False)
D = pd.DataFrame(diffs); D.round(4).to_csv(f"{od}/comparisons_{TAG}.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
print(S[(S.region == "all") & (S.level == 95) & (S["lead"] == 3)].round(3).to_string())
