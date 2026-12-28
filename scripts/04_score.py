"""Score point forecasts at ETAR against synoptic-time METARs.
Usage: python3 04_score.py data_dir figures_dir"""
import sys, glob, json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D, F = sys.argv[1], sys.argv[2]
obs = pd.read_csv(f"{D}/etar_daily_synoptic.csv", index_col=0, parse_dates=True)
sel = pd.read_csv(f"{D}/selected_days.csv", parse_dates=["date"])
fc = pd.concat([pd.read_csv(f, header=None, names=["model","version","init","step","valid","var","value"])
                for f in glob.glob(f"{D}/forecasts/fc_*.csv")])
fc["valid"] = pd.to_datetime(fc.valid); fc["init"] = pd.to_datetime(fc.init)
fc = fc.drop_duplicates(["model","init","step","var"])
# NOAA's GraphCast-GFS bucket holds AIGFS output from 2025-12-19 on (announced on its AWS registry page; the
# Mar-May 2026 files match operational AIGFS to 0.02 C), so GraphCast-GFS is scored only up to 2025-12-18.
fc = fc[~((fc.model == "graphcast") & (fc.init >= "2025-12-19"))]
p = fc.pivot_table(index=["model","version","init","step","valid"], columns="var", values="value").reset_index()
p["wspd"] = np.hypot(p.u10, p.v10)
p["lead"] = p.step // 24; p["date"] = p.valid.dt.floor("D"); p["hh"] = p.valid.dt.hour
def daily(g):
    if len(g) < 4: return None
    t = g.set_index("hh")
    return pd.Series({"tmax4": t.loc[[6,12,18],"t2m"].max(), "tmin4": t.loc[[0,6],"t2m"].min(), "wmax4": t.wspd.max()})
rows = []
for k, g in p.groupby(["model","lead","date"]):
    r = daily(g)
    if r is not None: rows.append({"model":k[0],"lead":k[1],"date":k[2], **r})
dly = pd.DataFrame(rows)
cat = sel.drop_duplicates("date").set_index("date").category  # a date in two lists keeps its first category
VAR = {"hot":"tmax4","cold":"tmin4","windy":"wmax4"}
long = []
for c, v in VAR.items():
    days = set(sel[sel.category.isin([c])].date) | set(sel[sel.category=="control"].date)
    sub = dly[dly.date.isin(days)].copy()
    sub["category"] = np.where(sub.date.isin(sel[sel.category==c].date), c, "control")
    sub["var"] = v; sub["fc"] = sub[v]; sub["obs"] = obs.reindex(sub.date)[v].values
    long.append(sub[["model","lead","date","category","var","fc","obs"]])
L = pd.concat(long).dropna(); L["err"] = L.fc - L.obs
L.to_csv(f"{D}/scored_pairs.csv", index=False)
# event ids for block bootstrap
ev = {}
for c in VAR:
    ds = sorted(sel[sel.category==c].date)
    eid = 0
    for i, d in enumerate(ds):
        if i and (d - ds[i-1]).days > 2: eid += 1
        ev[(c, d)] = f"{c}{eid}"
L["event"] = [ev.get((c, d), f"ctl{d:%Y%m%d}") for c, d in zip(L.category, L.date)]
rng = np.random.default_rng(0)
def boot_mean(df, col, n=4000):
    g = df.groupby("event")[col].agg(["sum","count"]); s, k = g["sum"].values, g["count"].values
    if len(g) < 2: return (np.nan, np.nan)
    idx = rng.integers(0, len(g), (n, len(g)))
    m = s[idx].sum(1) / k[idx].sum(1)
    return tuple(np.percentile(m, [5, 95]))
# 1) bias and MAE per model/lead/category, and excess bias vs control
out = []
for (m, ld, c, v), g in L.groupby(["model","lead","category","var"]):
    lo, hi = boot_mean(g, "err")
    out.append(dict(model=m, lead=ld, category=c, var=v, n_days=len(g), n_events=g.event.nunique(),
                    bias=g.err.mean(), bias_lo=lo, bias_hi=hi, mae=g.err.abs().mean()))
T = pd.DataFrame(out)
ctl = T[T.category=="control"].set_index(["model","lead","var"]).bias
T["excess_bias"] = [r.bias - ctl.get((r.model, r.lead, r["var"]), np.nan) if r.category != "control" else 0 for _, r in T.iterrows()]
T.round(2).to_csv(f"{D}/summary_by_model.csv", index=False)
# 2) paired AI-minus-physics on the same days
PAIRS = [("aifs","ifs"),("graphcast","gfs"),("aigfs","gfs"),("aifs","gfs"),("graphcast","ifs"),("gfs","ifs")]
pr = []
for a, b in PAIRS:
    A = L[L.model==a].set_index(["lead","date","var"]); B = L[L.model==b].set_index(["lead","date","var"])
    j = A.join(B[["err"]], rsuffix="_b", how="inner")
    for (ld, c), g in j.reset_index().groupby(["lead","category"]):
        g = g.assign(d_abs=g.err.abs() - g.err_b.abs(), d_err=g.err - g.err_b)
        if c != "control":  # excess (extreme minus control) for both models, same control days
            pass
        lo, hi = boot_mean(g, "d_abs"); lo2, hi2 = boot_mean(g, "d_err")
        pr.append(dict(ai=a, baseline=b, lead=ld, category=c, n_days=len(g), n_events=g.event.nunique(),
                       mae_ai=g.err.abs().mean(), mae_base=g.err_b.abs().mean(), d_mae=g.d_abs.mean(), d_mae_lo=lo, d_mae_hi=hi,
                       bias_ai=g.err.mean(), bias_base=g.err_b.mean(), d_bias=g.d_err.mean(), d_bias_lo=lo2, d_bias_hi=hi2))
P = pd.DataFrame(pr); P.round(2).to_csv(f"{D}/paired_ai_vs_physics.csv", index=False)
# 3) figures: bias by lead per category, all models
COL = {"ifs":"#1f4e79","aifs":"#5aa9e6","gfs":"#7a3b00","graphcast":"#f2a541","aigfs":"#d1495b"}
LAB = {"ifs":"ECMWF IFS (physics)","aifs":"ECMWF AIFS (AI)","gfs":"NOAA GFS (physics)","graphcast":"NOAA GraphCast-GFS (AI)","aigfs":"NOAA AIGFS (AI)"}
fig, ax = plt.subplots(1, 3, figsize=(13, 4), sharex=True)
for i, (c, v) in enumerate(VAR.items()):
    for m in COL:
        s = T[(T.model==m)&(T.category==c)].sort_values("lead")
        if s.empty: continue
        off = list(COL).index(m)*0.08 - 0.16
        ax[i].errorbar(s.lead+off, s.excess_bias, yerr=[s.bias-s.bias_lo, s.bias_hi-s.bias], fmt="o-", color=COL[m], label=LAB[m], capsize=2, ms=4)
    ax[i].axhline(0, color="k", lw=.8)
    unit = "m/s" if c=="windy" else "°C"
    ax[i].set_title({"hot":"Hottest days: daytime max T","cold":"Coldest days: overnight min T","windy":"Windiest days: max wind"}[c])
    ax[i].set_xlabel("lead time (days)"); ax[i].set_ylabel(f"forecast − obs, minus normal-day bias ({unit})"); ax[i].set_xticks([1,3,5])
ax[0].legend(fontsize=7, loc="lower left")
fig.suptitle("ETAR: how far each model misses on extreme days, beyond its usual bias (bars: 90% event bootstrap)", fontsize=10)
fig.tight_layout(); fig.savefig(f"{F}/excess_bias_by_lead.png", dpi=150)
# scatter: error vs obs on hot and cold days at lead 1 and 3
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for i, c in enumerate(["hot","cold"]):
    for m in COL:
        s = L[(L.model==m)&(L.category==c)&(L.lead==3)]
        ax[i].scatter(s.obs, s.fc, color=COL[m], label=LAB[m], s=18, alpha=.8)
    lim = [L[L.category==c].obs.min()-2, L[L.category==c].obs.max()+2]
    ax[i].plot(lim, lim, "k--", lw=.8); ax[i].set_xlabel("observed (°C)"); ax[i].set_ylabel("forecast at 3-day lead (°C)")
    ax[i].set_title({"hot":"Hottest days, max T (06/12/18Z)","cold":"Coldest days, min T (00/06Z)"}[c])
ax[0].legend(fontsize=7)
fig.tight_layout(); fig.savefig(f"{F}/scatter_lead3.png", dpi=150)
pd.set_option("display.width", 200)
print(T[T.category!="control"].pivot_table(index=["category","model"], columns="lead", values="excess_bias").round(2))
print(T[T.category=="control"].pivot_table(index=["var","model"], columns="lead", values="bias").round(2))
print(P[P.ai.isin(["aifs","graphcast","aigfs"]) & P.baseline.isin(["ifs","gfs"])].round(2).to_string())
# 4) headline: AI-minus-physics bias on extreme days, minus the same difference on normal days.
#    Selecting days by what was observed makes every model look too mild (regression to the mean);
#    differencing two models on the same days cancels that, and subtracting the normal-day gap
#    removes each model's usual station offset.
def bvals(df, col, n=4000):
    g = df.groupby("event")[col].agg(["sum","count"]); s, k = g["sum"].values, g["count"].values
    idx = rng.integers(0, len(g), (n, len(g))); return s[idx].sum(1) / k[idx].sum(1)
H = []
for a, b in PAIRS:
    A = L[L.model==a].set_index(["lead","date","var"]); B = L[L.model==b].set_index(["lead","date","var"])
    j = A.join(B[["err"]], rsuffix="_b", how="inner").reset_index(); j["d"] = j.err - j.err_b; j["dabs"] = j.err.abs() - j.err_b.abs()
    for c, v in VAR.items():
        for ld in [1,3,5]:
            e = j[(j.lead==ld)&(j.category==c)]; k = j[(j.lead==ld)&(j.category=="control")&(j["var"]==v)]
            if e.event.nunique() < 3: continue
            bs = bvals(e,"d") - bvals(k,"d")
            H.append(dict(ai=a, baseline=b, category=c, lead=ld, n_days=len(e), n_events=e.event.nunique(),
                          excess_gap=e.d.mean()-k.d.mean(), lo=np.percentile(bs,5), hi=np.percentile(bs,95),
                          mae_ai=e.err.abs().mean(), mae_base=e.err_b.abs().mean()))
H = pd.DataFrame(H); H.round(2).to_csv(f"{D}/headline_paired_excess.csv", index=False)
print(H.round(2).to_string())
fig, ax = plt.subplots(1, 3, figsize=(13, 4))
PC = {("aifs","ifs"):"#5aa9e6", ("graphcast","gfs"):"#f2a541", ("aigfs","gfs"):"#d1495b"}
PL = {("aifs","ifs"):"AIFS minus IFS", ("graphcast","gfs"):"GraphCast-GFS minus GFS", ("aigfs","gfs"):"AIGFS minus GFS"}
for i, c in enumerate(VAR):
    for n, (pk, col) in enumerate(PC.items()):
        s = H[(H.ai==pk[0])&(H.baseline==pk[1])&(H.category==c)]
        if s.empty: continue
        x = s.lead + (n-1)*0.15
        ax[i].errorbar(x, s.excess_gap, yerr=[s.excess_gap-s.lo, s.hi-s.excess_gap], fmt="o", color=col, capsize=3, label=PL[pk])
    ax[i].axhline(0, color="k", lw=.8); ax[i].set_xticks([1,3,5]); ax[i].set_xlabel("lead time (days)")
    u = "m/s" if c=="windy" else "°C"
    ax[i].set_title({"hot":"Hottest days (max T)","cold":"Coldest nights (min T)","windy":"Windiest hours (wind speed)"}[c])
    ax[i].set_ylabel(f"AI − physics, extreme minus normal days ({u})")
hl = {}
for a_ in ax:
    for h_, l_ in zip(*a_.get_legend_handles_labels()): hl[l_] = h_
ax[0].legend(hl.values(), hl.keys(), fontsize=7, loc="lower left")
fig.text(0.5, 0.005, "Below zero = the AI model runs colder (hot, cold panels) or calmer (wind panel) than its physics partner on extreme days, beyond their usual gap. Bars: 90% bootstrap over events.", ha="center", fontsize=7.5)
fig.tight_layout(rect=(0,0.04,1,1)); fig.savefig(f"{F}/headline_ai_minus_physics.png", dpi=150)
