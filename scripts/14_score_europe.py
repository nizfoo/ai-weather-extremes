"""Europe-wide scoring. Usage: 14_score_europe.py obs_daily.csv stations.csv fc_dir out_dir fig_dir
For each station, extreme days are its own 10 hottest (daily max), 10 coldest (daily min) and 10 windiest
(synoptic-hour wind) days inside each AI/physics pair's common period. Each pair is compared on the same
station-days, minus the pair's gap on that station's normal days in the same calendar months.
Uncertainty: bootstrap over ISO weeks (all stations in a week resampled together), since one heatwave
hits many stations at once."""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
obs_csv, st_csv, fcd, od, fd = sys.argv[1:6]; REGION = sys.argv[6] if len(sys.argv) > 6 else "European airports"; TAG = REGION.split()[0].lower()
import os
K = 10; MINFRAC = 0.85
S = pd.read_csv(st_csv).set_index("sid"); keep = S[S.complete_frac >= MINFRAC].index
O = pd.read_csv(obs_csv, parse_dates=["date"]); O = O[O.sid.isin(keep)]
MODELS = [m for m in ["ifs", "aifs", "gfs", "graphcast", "aigfs", "aigfs_hc"] if os.path.exists(f"{fcd}/fc_{m}.csv")]
VAR = {"hot": "tmax4", "cold": "tmin4", "windy": "wmax4"}
SEL = {"hot": ("tmax_all", False), "cold": ("tmin_all", True), "windy": ("wmax4", False)}

def daily_fc(m):
    f = pd.read_csv(f"{fcd}/fc_{m}.csv", parse_dates=["init"])
    f = f.drop_duplicates(["init", "step", "var"])
    if m == "graphcast":  # NOAA replaced these GraphCast-GFS files with AIGFS development output in Mar 2026
        f = f[~f.init.between("2025-12-19", "2026-02-28")]
    sids = [c for c in f.columns[5:] if c in keep]
    f = f.copy(); f["valid"] = f.init + pd.to_timedelta(f.step, "h"); f["lead"] = f.step // 24
    f["date"] = f.valid.dt.floor("D"); f["hh"] = f.valid.dt.hour
    out = []
    for ld, g in f.groupby("lead"):
        t = g[g["var"] == "t2m"].set_index(["date", "hh"])[sids]
        u = g[g["var"] == "u10"].set_index(["date", "hh"])[sids]; v = g[g["var"] == "v10"].set_index(["date", "hh"])[sids]
        ws = np.hypot(u, v)
        n = t.groupby(level=0).size(); full = n[n == 4].index
        tmax = t[t.index.get_level_values(1).isin([6, 12, 18])].groupby(level=0).max().reindex(full)
        tmin = t[t.index.get_level_values(1).isin([0, 6])].groupby(level=0).min().reindex(full)
        wmax = ws.groupby(level=0).max().reindex(full)
        for name, M in (("tmax4", tmax), ("tmin4", tmin), ("wmax4", wmax)):
            x = M.stack().rename("fc").reset_index(); x.columns = ["date", "sid", "fc"]
            x["var"] = name; x["lead"] = ld; out.append(x)
    r = pd.concat(out); r["model"] = m; return r

F = pd.concat([daily_fc(m) for m in MODELS])
OL = O.melt(id_vars=["sid", "date"], value_vars=["tmax4", "tmin4", "wmax4"], var_name="var", value_name="obs").dropna()
X = F.merge(OL, on=["sid", "date", "var"]); X["err"] = X.fc - X.obs
X.to_parquet(f"{od}/{TAG}_pairs.parquet")
print("stations used:", X.sid.nunique(), "rows:", len(X))

rng = np.random.default_rng(1)
def week_boot(df, col, n=2000):
    df = df.assign(wk=df.date.dt.strftime("%G-%V"))
    g = df.groupby("wk")[col].agg(["sum", "count"]); s, k = g["sum"].values, g["count"].values
    idx = rng.integers(0, len(g), (n, len(g))); return s[idx].sum(1) / k[idx].sum(1), len(g)

PAIRS = [p_ for p_ in [("aifs", "ifs"), ("graphcast", "gfs"), ("aigfs", "gfs"), ("gfs", "ifs"), ("aigfs_hc", "gfs"), ("aigfs_hc", "graphcast")] if p_[0] in MODELS and p_[1] in MODELS]
H = []; perstation = []; rankrows = []
for a, b in PAIRS:
    A = X[X.model == a]; B = X[X.model == b]
    J = A.merge(B[["sid", "date", "var", "lead", "err", "fc"]], on=["sid", "date", "var", "lead"], suffixes=("", "_b"))
    J["d"] = J.err - J.err_b
    for c, v in VAR.items():
        sc, asc = SEL[c]
        common = J[(J["var"] == v) & (J.lead == 1)][["sid", "date"]]  # pair's common station-days
        cand = O.merge(common, on=["sid", "date"])
        ext = (cand.dropna(subset=[sc]).sort_values(sc, ascending=asc).groupby("sid").head(K))
        ext = ext.assign(rank=ext.groupby("sid")[sc].rank(ascending=asc, method="first"))[["sid", "date", "rank"]]
        Jv = J[J["var"] == v]
        E = Jv.merge(ext, on=["sid", "date"])
        months = ext.assign(mo=ext.date.dt.month)[["sid", "mo"]].drop_duplicates()
        N = Jv.assign(mo=Jv.date.dt.month).merge(months, on=["sid", "mo"])
        N = N[~N.set_index(["sid", "date"]).index.isin(ext.set_index(["sid", "date"]).index)]
        gap = N.groupby(["sid", "lead"]).d.mean().rename("gap")
        gap_a = N.groupby(["sid", "lead"]).err.mean().rename("bias_norm_a"); gap_b = N.groupby(["sid", "lead"]).err_b.mean().rename("bias_norm_b")
        E = E.join(gap, on=["sid", "lead"]).join(gap_a, on=["sid", "lead"]).join(gap_b, on=["sid", "lead"])
        E["x"] = E.d - E.gap
        for ld, g in E.groupby("lead"):
            bs, nwk = week_boot(g, "x")
            H.append(dict(ai=a, base=b, category=c, lead=ld, n_stations=g.sid.nunique(), n_days=len(g), n_weeks=nwk,
                          excess_gap=g.x.mean(), lo=np.percentile(bs, 5), hi=np.percentile(bs, 95),
                          raw_bias_ai=g.err.mean(), raw_bias_base=g.err_b.mean(), mae_ai=g.err.abs().mean(), mae_base=g.err_b.abs().mean(),
                          excess_bias_ai=(g.err - g.bias_norm_a).mean(), excess_bias_base=(g.err_b - g.bias_norm_b).mean(),
                          frac_ai_closer=(g.err.abs() < g.err_b.abs()).mean()))
            for top, gg in (("rank1-3", g[g["rank"] <= 3]), ("rank4-10", g[g["rank"] > 3])):
                rankrows.append(dict(ai=a, base=b, category=c, lead=ld, ranks=top, excess_gap=gg.x.mean(), n=len(gg)))
        ps = E[E.lead == 3].groupby("sid").x.mean().rename("x").reset_index().assign(ai=a, base=b, category=c)
        perstation.append(ps)
H = pd.DataFrame(H); H.round(3).to_csv(f"{od}/{TAG}_headline.csv", index=False)
R = pd.DataFrame(rankrows); R.round(3).to_csv(f"{od}/{TAG}_by_rank.csv", index=False)
P = pd.concat(perstation).merge(S[["lat", "lon", "name"]], left_on="sid", right_index=True); P.round(3).to_csv(f"{od}/{TAG}_per_station_lead3.csv", index=False)

# reverse view: days each model itself forecast as its 10 most extreme per station (lead 3)
rev = []
for m in MODELS:
    for c, v in VAR.items():
        g = X[(X.model == m) & (X["var"] == v) & (X.lead == 3)]
        asc = c == "cold"
        top = g.sort_values("fc", ascending=asc).groupby("sid").head(K)
        rev.append(dict(model=m, category=c, n=len(top), mean_fc_minus_obs=top.err.mean(), all_days_bias=g.err.mean()))
pd.DataFrame(rev).round(3).to_csv(f"{od}/{TAG}_forecast_selected.csv", index=False)

# overall skill on all days
ov = X.groupby(["model", "var", "lead"]).err.agg(bias="mean", mae=lambda e: e.abs().mean(), n="size").reset_index()
ov.round(3).to_csv(f"{od}/{TAG}_all_days.csv", index=False)

# figures
COL = {("aifs", "ifs"): "#5aa9e6", ("graphcast", "gfs"): "#f2a541", ("aigfs", "gfs"): "#d1495b", ("gfs", "ifs"): "#7a3b00", ("aigfs_hc", "gfs"): "#8e5bd1"}
LAB = {("aifs", "ifs"): "AIFS − IFS", ("graphcast", "gfs"): "GraphCast-GFS − GFS", ("aigfs", "gfs"): "AIGFS − GFS", ("gfs", "ifs"): "GFS − IFS (physics vs physics)", ("aigfs_hc", "gfs"): "AIGFS 2025 test runs − GFS"}
fig, ax = plt.subplots(1, 3, figsize=(13, 4.2))
for i, c in enumerate(VAR):
    for n_, pk in enumerate(COL):
        if pk not in PAIRS: continue
        s = H[(H.ai == pk[0]) & (H.base == pk[1]) & (H.category == c)]
        ax[i].errorbar(s["lead"] + (n_ - 2) * 0.12, s.excess_gap, yerr=[s.excess_gap - s.lo, s.hi - s.excess_gap], fmt="o", color=COL[pk], capsize=3, label=LAB[pk])
    ax[i].axhline(0, color="k", lw=.8); ax[i].set_xticks([1, 3, 5]); ax[i].set_xlabel("lead time (days)")
    ax[i].set_title({"hot": "Hottest days (max T)", "cold": "Coldest nights (min T)", "windy": "Windiest hours (wind)"}[c])
    ax[i].set_ylabel("extreme-day gap minus normal-day gap (" + ("m/s" if c == "windy" else "°C") + ")")
h_, l_ = ax[0].get_legend_handles_labels(); fig.legend(h_, l_, fontsize=8, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.03))
fig.suptitle(f"{REGION} ({X.sid.nunique()} stations): each station's 10 most extreme days, Mar 2024 – Dec 2026. Bars: 90% bootstrap over weeks", fontsize=9.5)
fig.text(0.5, 0.005, "Below zero: the first model runs colder (hot/cold panels) or calmer (wind) than the second on extreme days, beyond their usual gap at that station.", ha="center", fontsize=7.5)
fig.tight_layout(rect=(0, 0.1, 1, 0.95)); fig.savefig(f"{fd}/{TAG}_headline.png", dpi=150)
fig, ax = plt.subplots(1, 3, figsize=(14, 4.6))
for i, c in enumerate(VAR):
    s = P[(P.ai == "aifs") & (P.category == c)]
    lim = np.nanpercentile(np.abs(s.x), 95)
    sc = ax[i].scatter(s.lon, s.lat, c=s.x, cmap="RdBu_r", vmin=-lim, vmax=lim, s=28, edgecolor="k", lw=.3)
    plt.colorbar(sc, ax=ax[i], shrink=.8, label="°C" if c != "windy" else "m/s")
    ax[i].set_title(f"AIFS − IFS, {c}, 3-day lead"); ax[i].set_xlabel("lon"); ax[i].set_ylabel("lat"); ax[i].set_aspect(1.4)
fig.tight_layout(); fig.savefig(f"{fd}/{TAG}_map_aifs_ifs.png", dpi=150)
pd.set_option("display.width", 220)
print(H.round(2).to_string())
print(R.pivot_table(index=["ai", "category", "ranks"], columns="lead", values="excess_gap").round(2))
print(pd.DataFrame(rev).round(2).to_string())
print(ov[ov.lead == 3].pivot_table(index="model", columns="var", values="mae").round(2))
