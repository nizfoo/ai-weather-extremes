"""Scoring outside Europe/US. Same method as 14_score_europe.py (each station's own 10 most extreme days per
category, AI-minus-physics gap on those days minus the pair's gap on that station's normal days in the same months,
bootstrap over ISO weeks), with two changes:
  1. Daily values are built on each station's local solar day with the hour rule of 22_obs_gs.py.
  2. Results are also split by region and by tropics (|lat| < 23.5) vs subtropics.
Coverage rule: a station is used if >= MINFRAC of its days have all four synoptic-hour reports; one station per
2-degree box (first pick, else the fallback in the same box).
Usage: 23_score_gs.py obs_daily.csv stations.csv fc_dir out_dir fig_dir [MINFRAC]"""
import sys, os, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
obs_csv, st_csv, fcd, od, fd = sys.argv[1:6]; MINFRAC = float(sys.argv[6]) if len(sys.argv) > 6 else 0.7
TAG = "gs"; K = 10
S = pd.read_csv(st_csv).set_index("sid")
# per category: one airport per 2-degree box that meets the rule for that variable
FRAC = {"tmax4": "frac_tmax", "tmin4": "frac_tmin", "wmax4": "frac_wind"}
USE = {v: set(S[S[fc_] >= MINFRAC].sort_values("box_rank").groupby("box").head(1).index) for v, fc_ in FRAC.items()}
keep = sorted(set().union(*USE.values()))
for v in USE: S["use_" + v] = S.index.isin(USE[v])
S["used"] = S.index.isin(keep); S.to_csv(f"{od}/{TAG}_stations_used.csv")
print("used per variable:", {v: len(u) for v, u in USE.items()}, "any:", len(keep))
S["tropics"] = np.where(S.lat.abs() < 23.5, "tropics", "subtropics")
O = pd.read_csv(obs_csv, parse_dates=["date"]); O = O[O.sid.isin(keep)]
MODELS = [m for m in ["ifs", "aifs", "gfs", "graphcast", "aigfs", "aigfs_hc"] if os.path.exists(f"{fcd}/fc_{m}.csv")]
VAR = {"hot": "tmax4", "cold": "tmin4", "windy": "wmax4"}
SEL = {"hot": ("tmax_all", False), "cold": ("tmin_all", True), "windy": ("wmax4", False)}
def cls(lon): return np.floor(lon / 15 / 2).astype(int)
S["cls"] = cls(S.lon)

def daily_fc(m):
    f = pd.read_csv(f"{fcd}/fc_{m}.csv", parse_dates=["init"])
    f = f.drop_duplicates(["init", "step", "var"])
    if m == "graphcast":  # NOAA ended GraphCast-GFS on Dec 18, 2025; files under that name after it hold AIGFS output
        f = f[f.init <= "2025-12-18"]
    sids = [c for c in f.columns[5:] if c in keep]
    f = f[["init", "step", "var"] + sids].copy(); f["valid"] = f.init + pd.to_timedelta(f.step, "h"); f["lead"] = f.step // 24
    f["hh"] = f.valid.dt.hour
    out = []
    for k, grp in S.loc[sids].groupby("cls"):
        s = 2 * k + 1; ss = list(grp.index)
        lst = (np.array([0, 6, 12, 18]) + s) % 24
        hmax = [h for h, l in zip((0, 6, 12, 18), lst) if 6 <= l < 20]; hmin = [h for h, l in zip((0, 6, 12, 18), lst) if l >= 22 or l < 10]
        g0 = f[["valid", "lead", "hh", "var"] + ss].copy(); g0["date"] = (g0.valid + pd.to_timedelta(s, "h")).dt.floor("D")
        for ld, g in g0.groupby("lead"):
            t = g[g["var"] == "t2m"].set_index(["date", "hh"])[ss]
            u = g[g["var"] == "u10"].set_index(["date", "hh"])[ss]; v = g[g["var"] == "v10"].set_index(["date", "hh"])[ss]
            ws = np.hypot(u, v)
            n = t.groupby(level=0).size(); full = n[n == 4].index
            tmax = t[t.index.get_level_values(1).isin(hmax)].groupby(level=0).max().reindex(full)
            tmin = t[t.index.get_level_values(1).isin(hmin)].groupby(level=0).min().reindex(full)
            nw = ws.groupby(level=0).size(); fullw = nw[nw == 4].index
            wmax = ws.groupby(level=0).max().reindex(fullw)
            for name, M in (("tmax4", tmax), ("tmin4", tmin), ("wmax4", wmax)):
                x = M.stack().rename("fc").reset_index(); x.columns = ["date", "sid", "fc"]
                x["var"] = name; x["lead"] = ld; out.append(x)
    r = pd.concat(out); r["model"] = m; return r

F = pd.concat([daily_fc(m) for m in MODELS])
OL = O.melt(id_vars=["sid", "date"], value_vars=["tmax4", "tmin4", "wmax4"], var_name="var", value_name="obs").dropna()
OL = OL[[s_ in USE[v_] for s_, v_ in zip(OL.sid, OL["var"])]]
X = F.merge(OL, on=["sid", "date", "var"]); X["err"] = X.fc - X.obs
X = X.merge(S[["region", "tropics"]], left_on="sid", right_index=True)
X.to_parquet(f"{od}/{TAG}_pairs.parquet")
print("stations used:", X.sid.nunique(), "rows:", len(X), X.groupby("region").sid.nunique().to_dict(), flush=True)

rng = np.random.default_rng(1)
def week_boot(df, col, n=2000):
    df = df.assign(wk=df.date.dt.strftime("%G-%V"))
    g = df.groupby("wk")[col].agg(["sum", "count"]); s, k = g["sum"].values, g["count"].values
    idx = rng.integers(0, len(g), (n, len(g))); return s[idx].sum(1) / k[idx].sum(1), len(g)

PAIRS = [p_ for p_ in [("aifs", "ifs"), ("graphcast", "gfs"), ("aigfs", "gfs"), ("gfs", "ifs"), ("aigfs_hc", "gfs"), ("aigfs_hc", "graphcast")] if p_[0] in MODELS and p_[1] in MODELS]
GROUPS = [("all", None)] + [("region", r) for r in sorted(S.loc[keep, "region"].unique())] + [("tropics", t) for t in ("tropics", "subtropics")]
H = []; perstation = []; rankrows = []
for a, b in PAIRS:
    A = X[X.model == a]; B = X[X.model == b]
    J = A.merge(B[["sid", "date", "var", "lead", "err", "fc"]], on=["sid", "date", "var", "lead"], suffixes=("", "_b"))
    J["d"] = J.err - J.err_b
    for c, v in VAR.items():
        sc, asc = SEL[c]
        common = J[(J["var"] == v) & (J.lead == 1)][["sid", "date"]]
        cand = O[O.sid.isin(USE[v])].merge(common, on=["sid", "date"])
        ext = (cand.dropna(subset=[sc]).sort_values(sc, ascending=asc).groupby("sid").head(K))
        ext = ext[ext.groupby("sid").sid.transform("size") == K]  # stations with a full set of 10 days only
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
        for gk, gv in GROUPS:
            Eg = E if gk == "all" else E[E[gk] == gv]
            for ld, g in Eg.groupby("lead"):
                if g.sid.nunique() < 5: continue
                bs, nwk = week_boot(g, "x")
                H.append(dict(group=gk if gk == "all" else gv, ai=a, base=b, category=c, lead=ld, n_stations=g.sid.nunique(), n_days=len(g), n_weeks=nwk,
                              excess_gap=g.x.mean(), lo=np.percentile(bs, 5), hi=np.percentile(bs, 95),
                              raw_bias_ai=g.err.mean(), raw_bias_base=g.err_b.mean(), mae_ai=g.err.abs().mean(), mae_base=g.err_b.abs().mean(),
                              excess_bias_ai=(g.err - g.bias_norm_a).mean(), excess_bias_base=(g.err_b - g.bias_norm_b).mean(),
                              frac_ai_closer=(g.err.abs() < g.err_b.abs()).mean()))
                if gk == "all":
                    for top, gg in (("rank1-3", g[g["rank"] <= 3]), ("rank4-10", g[g["rank"] > 3])):
                        rankrows.append(dict(ai=a, base=b, category=c, lead=ld, ranks=top, excess_gap=gg.x.mean(), n=len(gg)))
        ps = E[E.lead == 3].groupby("sid").x.mean().rename("x").reset_index().assign(ai=a, base=b, category=c)
        perstation.append(ps)
H = pd.DataFrame(H); H.round(3).to_csv(f"{od}/{TAG}_headline.csv", index=False)
R = pd.DataFrame(rankrows); R.round(3).to_csv(f"{od}/{TAG}_by_rank.csv", index=False)
P = pd.concat(perstation).merge(S[["lat", "lon", "name", "region"]], left_on="sid", right_index=True); P.round(3).to_csv(f"{od}/{TAG}_per_station_lead3.csv", index=False)

rev = []
for gk, gv in [("all", None)] + [("region", r) for r in sorted(X.region.unique())]:
    Xg = X if gk == "all" else X[X.region == gv]
    for m in MODELS:
        for c, v in VAR.items():
            g = Xg[(Xg.model == m) & (Xg["var"] == v) & (Xg.lead == 3)]
            if g.empty: continue
            top = g.sort_values("fc", ascending=(c == "cold")).groupby("sid").head(K)
            nb = g.groupby("sid").err.mean()
            rev.append(dict(group=gk if gk == "all" else gv, model=m, category=c, n=len(top), mean_fc_minus_obs=top.err.mean(),
                            excess_over_station_bias=(top.err - top.sid.map(nb)).mean(), all_days_bias=g.err.mean()))
pd.DataFrame(rev).round(3).to_csv(f"{od}/{TAG}_forecast_selected.csv", index=False)
ov = X.groupby(["region", "model", "var", "lead"]).err.agg(bias="mean", mae=lambda e: e.abs().mean(), n="size").reset_index()
ov.round(3).to_csv(f"{od}/{TAG}_all_days.csv", index=False)

COL = {("aifs", "ifs"): "#5aa9e6", ("graphcast", "gfs"): "#f2a541", ("aigfs", "gfs"): "#d1495b", ("gfs", "ifs"): "#7a3b00", ("aigfs_hc", "gfs"): "#8e5bd1"}
LAB = {("aifs", "ifs"): "AIFS − IFS", ("graphcast", "gfs"): "GraphCast-GFS − GFS", ("aigfs", "gfs"): "AIGFS − GFS", ("gfs", "ifs"): "GFS − IFS (physics vs physics)", ("aigfs_hc", "gfs"): "AIGFS 2025 test runs − GFS"}
Hall = H[H.group == "all"]
fig, ax = plt.subplots(1, 3, figsize=(13, 4.2))
for i, c in enumerate(VAR):
    for n_, pk in enumerate(COL):
        if pk not in PAIRS: continue
        s = Hall[(Hall.ai == pk[0]) & (Hall.base == pk[1]) & (Hall.category == c)]
        ax[i].errorbar(s["lead"] + (n_ - 2) * 0.12, s.excess_gap, yerr=[s.excess_gap - s.lo, s.hi - s.excess_gap], fmt="o", color=COL[pk], capsize=3, label=LAB[pk])
    ax[i].axhline(0, color="k", lw=.8); ax[i].set_xticks([1, 3, 5]); ax[i].set_xlabel("lead time (days)")
    ax[i].set_title({"hot": "Hottest days (max T)", "cold": "Coldest nights (min T)", "windy": "Windiest hours (wind)"}[c])
    ax[i].set_ylabel("extreme-day gap minus normal-day gap (" + ("m/s" if c == "windy" else "°C") + ")")
h_, l_ = ax[0].get_legend_handles_labels(); fig.legend(h_, l_, fontsize=8, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.03))
fig.suptitle(f"Africa, Asia, Latin America & Pacific ({X.sid.nunique()} airports): each airport's 10 most extreme days, Mar 2024 – Dec 2026. Bars: 90% bootstrap over weeks", fontsize=9.5)
fig.text(0.5, 0.005, "Below zero: the first model runs colder (hot/cold panels) or calmer (wind) than the second on extreme days, beyond their usual gap at that airport.", ha="center", fontsize=7.5)
fig.tight_layout(rect=(0, 0.1, 1, 0.95)); fig.savefig(f"{fd}/{TAG}_headline.png", dpi=150)
# map of stations used, coloured by region
fig, ax = plt.subplots(figsize=(12, 5.5))
for r, g in S[S.used].groupby("region"): ax.scatter(g.lon, g.lat, s=12, label=f"{r} ({len(g)})")
ax.scatter(S[~S.used].lon, S[~S.used].lat, s=4, c="lightgray", label="checked, not used")
ax.axhline(23.5, lw=.5, ls="--", c="gray"); ax.axhline(-23.5, lw=.5, ls="--", c="gray")
ax.set_xlim(-120, 180); ax.set_ylim(-56, 40); ax.set_aspect(1); ax.legend(fontsize=7, loc="lower left"); ax.set_title("Airports checked and used")
fig.tight_layout(); fig.savefig(f"{fd}/{TAG}_stations_map.png", dpi=150)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
print(H[["group", "ai", "base", "category", "lead", "n_stations", "n_weeks", "excess_gap", "lo", "hi", "raw_bias_ai", "raw_bias_base"]].round(2).to_string())
print(R.pivot_table(index=["ai", "category", "ranks"], columns="lead", values="excess_gap").round(2))
print(pd.DataFrame(rev)[lambda d: d.group == "all"].round(2).to_string())
