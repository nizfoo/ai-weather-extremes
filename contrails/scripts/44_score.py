"""Score RHi and ice-supersaturation (ISSR, RHi >= 100 %) forecasts against radiosondes.
Usage: 44_score.py pairs.parquet out_dir
Writes scores_by_model.csv (each model on all its own cases), paired.csv (AI vs physics on shared cases,
with 90 % bootstrap intervals over forecast days), rhi_hist.csv."""
import sys, numpy as np, pandas as pd
P, D = sys.argv[1:3]
m = pd.read_parquet(P)
rng = np.random.default_rng(7)
# Calibrated ISSR call, tested out of sample: 2-fold cross-validation by calendar month (odd vs even months).
# For each model, lead and level, the RHi threshold is the one that makes the model call ISSR as often as the
# sondes report it in the OTHER fold; it is then applied to this fold.
m["fold"] = m.valid.dt.month % 2
def calibrate(m, thr_obs, col):
    m[col] = False; m[col + "_thr"] = np.nan
    for (mod, lead, p), g in m.groupby(["model", "lead", "p_hpa"]):
        for f in (0, 1):
            tr = g[g.fold != f]; te = g[g.fold == f]
            fo = (tr.rhi_obs >= thr_obs).mean()
            q = np.quantile(tr.rhi_fc, 1 - fo)
            m.loc[te.index, col] = te.rhi_fc >= q; m.loc[te.index, col + "_thr"] = q
calibrate(m, 100.0, "cal"); calibrate(m, 95.0, "cal95")

def cont(o, f):
    h = (o & f).sum(); fa = (~o & f).sum(); mi = (o & ~f).sum(); n = len(o)
    hr = (h + mi) * (h + fa) / n
    ets = (h - hr) / (h + fa + mi - hr) if (h + fa + mi - hr) > 0 else np.nan
    pod = h / (h + mi) if h + mi else np.nan; far = fa / (h + fa) if h + fa else np.nan
    pofd = fa / (n - h - mi) if n - h - mi else np.nan
    return ets, pod, far, pod - pofd

def metrics(g, thr=100.0, calcol="cal"):
    o = g.rhi_obs.values >= thr; f = g.rhi_fc.values >= 100.0
    ets, pod, far, pss = cont(o, f)
    ets_cal, pod_cal, far_cal, _ = cont(o, g[calcol].values)
    # frequency-matched: forecast threshold set so the model calls ISSR as often as the sondes report it
    fo = o.mean()
    if 0 < fo < 1:
        q = np.quantile(g.rhi_fc.values, 1 - fo); ets_fm, pod_fm, far_fm, _ = cont(o, g.rhi_fc.values >= q)
    else: q = ets_fm = pod_fm = far_fm = np.nan
    d = g.rhi_fc - g.rhi_obs
    return dict(n=len(g), t_bias=(g.t_fc - g.t_obs).mean(), rhi_bias=d.mean(), rhi_mae=d.abs().mean(),
                rhi_corr=np.corrcoef(g.rhi_fc, g.rhi_obs)[0, 1], obs_issr_pct=100 * fo, fc_issr_pct=100 * f.mean(),
                fc_ge120_pct=100 * (g.rhi_fc >= 120).mean(), obs_ge120_pct=100 * (g.rhi_obs >= 120).mean(),
                ets=ets, pod=pod, far=far, pss=pss, ets_cal=ets_cal, pod_cal=pod_cal, far_cal=far_cal,
                fc_cal_pct=100 * g[calcol].mean(), cal_threshold=g[calcol + "_thr"].mean(), fc_ge160_pct=100 * (g.rhi_fc >= 160).mean(), ets_fm=ets_fm, pod_fm=pod_fm, far_fm=far_fm, fm_threshold=q)

cold = m[m.t_obs <= -40]  # roughly where persistent contrails can form (Schmidt-Appleman for jets)
rows = []
for sub, name, kw in [(m, "all", {}), (cold, "T<=-40C", {}), (m, "sonde ISSR at RHi>=95% (dry-bias test)", dict(thr=95.0, calcol="cal95"))]:
    for (mod, lead), g in sub.groupby(["model", "lead"]):
        rows.append(dict(subset=name, model=mod, lead=lead, level="200-300", **metrics(g, **kw)))
        for p, gp in g.groupby("p_hpa"):
            rows.append(dict(subset=name, model=mod, lead=lead, level=str(p), **metrics(gp, **kw)))
S = pd.DataFrame(rows); S.to_csv(f"{D}/scores_by_model.csv", index=False)

PAIRS = [("aifs", "ifs"), ("aigfs", "gfs"), ("graphcast", "gfs"), ("gfs", "ifs")]
K = ["init", "step", "id", "p_hpa"]
out = []
for a, b in PAIRS:
    A = m[m.model == a]; B = m[m.model == b]
    j = A.merge(B[K + ["rhi_fc", "t_fc", "cal", "cal_thr"]], on=K, suffixes=("", "_b"))
    for lead, g in j.groupby("lead"):
        ga = g; gb = g.assign(rhi_fc=g.rhi_fc_b, t_fc=g.t_fc_b, cal=g.cal_b, cal_thr=g.cal_thr_b)
        ma, mb = metrics(ga), metrics(gb)
        days = g.init.unique(); idx = {d: np.where(g.init.values == d)[0] for d in days}
        bs = {"ets": [], "ets_cal": [], "ets_fm": [], "rhi_mae": [], "rhi_bias": []}
        for _ in range(200):
            s = np.concatenate([idx[d] for d in rng.choice(days, len(days))])
            xa, xb = metrics(ga.iloc[s]), metrics(gb.iloc[s])
            for k in bs: bs[k].append(xa[k] - xb[k])
        r = dict(ai=a, physics=b, lead=lead, n=len(g), first=g.init.min().date(), last=g.init.max().date())
        for k in ["rhi_bias", "rhi_mae", "rhi_corr", "t_bias", "obs_issr_pct", "fc_issr_pct", "ets", "pod", "far", "ets_cal", "pod_cal", "far_cal", "ets_fm"]:
            r[f"{k}_ai"] = ma[k]; r[f"{k}_phys"] = mb[k]
        for k, v in bs.items(): r[f"d_{k}_lo"], r[f"d_{k}_hi"] = np.percentile(v, [5, 95])
        out.append(r)
pd.DataFrame(out).to_csv(f"{D}/paired.csv", index=False)

bins = np.arange(0, 162, 5)
d3 = m[m.lead == 3]; H = {}
for mod, g in d3.groupby("model"): H[mod] = np.histogram(g.rhi_fc.clip(0, 159.9), bins)[0] / len(g)
g = d3[d3.model == "ifs"]; H["sondes"] = np.histogram(g.rhi_obs.clip(0, 159.9), bins)[0] / len(g)
pd.DataFrame(H, index=bins[:-1]).to_csv(f"{D}/rhi_hist_day3.csv")
pd.set_option("display.width", 250)
print(S[(S.level == "200-300")].round(3).to_string(index=False))
print(pd.DataFrame(out).round(3).to_string(index=False))
