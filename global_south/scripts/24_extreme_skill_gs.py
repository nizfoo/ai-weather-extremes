"""Bias-free extreme-event skill. For each station, an observed event is a day in the station's top 5%
(hot max T, windy hours) or bottom 5% (cold min T) over the pair's common days. A forecast event is a day in
the model's OWN top/bottom 5% at that station, so station offsets and overall bias don't matter. Reports the
hit rate (share of observed events the model flagged) and SEDI, AI minus physics, bootstrap over weeks.
Usage: 24_extreme_skill_gs.py pairs.parquet out.csv
Same as 15_extreme_skill.py, repeated for all stations and for each region (column region in the pairs file)."""
import sys, numpy as np, pandas as pd
X0 = pd.read_parquet(sys.argv[1]); out = sys.argv[2]
PAIRS = [("aifs","ifs"),("graphcast","gfs"),("aigfs","gfs"),("aigfs_hc","gfs"),("aigfs_hc","graphcast"),("gfs","ifs")]
CAT = {"hot": ("tmax4", 0.95, 1), "cold": ("tmin4", 0.05, -1), "windy": ("wmax4", 0.95, 1)}
rng = np.random.default_rng(2)
def sedi(H, F):
    H = np.clip(H, 1e-6, 1-1e-6); F = np.clip(F, 1e-6, 1-1e-6)
    return (np.log(F)-np.log(H)-np.log(1-F)+np.log(1-H)) / (np.log(F)+np.log(H)+np.log(1-F)+np.log(1-H))
rows = []
for grp in ["all"] + sorted(X0.region.unique()):
  X = X0 if grp == "all" else X0[X0.region == grp]
  models = set(X.model)
  for a, b in PAIRS:
      if a not in models or b not in models: continue
      A = X[X.model==a]; B = X[X.model==b]
      J = A.merge(B[["sid","date","var","lead","fc"]], on=["sid","date","var","lead"], suffixes=("","_b"))
      for c, (v, q, sgn) in CAT.items():
          for ld in (1, 3, 5):
              g = J[(J["var"]==v)&(J.lead==ld)].copy()
              if g.empty: continue
              g = g[g.groupby("sid").obs.transform("size") >= 100]
              qo = g.groupby("sid").obs.transform(lambda s: s.quantile(q)); qa = g.groupby("sid").fc.transform(lambda s: s.quantile(q)); qb = g.groupby("sid").fc_b.transform(lambda s: s.quantile(q))
              g["o"] = (sgn*(g.obs-qo) >= 0); g["fa"] = (sgn*(g.fc-qa) >= 0); g["fb"] = (sgn*(g.fc_b-qb) >= 0)
              g["wk"] = g.date.dt.strftime("%G-%V")
              W = g.groupby("wk").apply(lambda d: pd.Series({"o": d.o.sum(), "ha": (d.o&d.fa).sum(), "hb": (d.o&d.fb).sum(),
                       "n": len(d), "fa_": (~d.o&d.fa).sum(), "fb_": (~d.o&d.fb).sum()}), include_groups=False)
              def stats(w):
                  Ha, Hb = w.ha.sum()/w.o.sum(), w.hb.sum()/w.o.sum()
                  Fa, Fb = w.fa_.sum()/(w.n.sum()-w.o.sum()), w.fb_.sum()/(w.n.sum()-w.o.sum())
                  return Ha, Hb, sedi(Ha, Fa), sedi(Hb, Fb)
              Ha, Hb, Sa, Sb = stats(W)
              idx = rng.integers(0, len(W), (1000, len(W))); bs = np.array([stats(W.iloc[i]) for i in idx])
              dH = bs[:,0]-bs[:,1]; dS = bs[:,2]-bs[:,3]
              rows.append(dict(group=grp, ai=a, base=b, category=c, lead=ld, stations=g.sid.nunique(), events=int(W.o.sum()), weeks=len(W),
                               hit_ai=Ha, hit_base=Hb, d_hit=Ha-Hb, d_hit_lo=np.percentile(dH,5), d_hit_hi=np.percentile(dH,95),
                               sedi_ai=Sa, sedi_base=Sb, d_sedi=Sa-Sb, d_sedi_lo=np.percentile(dS,5), d_sedi_hi=np.percentile(dS,95)))
R = pd.DataFrame(rows); R.round(3).to_csv(out, index=False)
pd.set_option("display.width", 220); print(R.round(2).to_string())
