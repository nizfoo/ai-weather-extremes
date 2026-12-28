"""Day-3 AI-minus-physics extreme-day gap by region, next to the Europe and US rounds.
Usage: 25_compare_regions.py gs_headline.csv europe_headline.csv us_headline.csv out.csv fig.png"""
import sys, pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
g, e, u, oc, of = sys.argv[1:6]
G = pd.read_csv(g); E = pd.read_csv(e).assign(group="Europe"); U = pd.read_csv(u).assign(group="United States")
A = pd.concat([E, U, G[G.group.isin(["Africa", "South Asia", "Southeast Asia & Pacific", "South America", "Central America & Caribbean", "all"])]])
A["group"] = A.group.replace({"all": "All five regions"})
A = A[A.lead == 3]
A[["group", "ai", "base", "category", "n_stations", "excess_gap", "lo", "hi"]].round(3).to_csv(oc, index=False)
ORDER = ["Europe", "United States", "All five regions", "Africa", "South Asia", "Southeast Asia & Pacific", "South America", "Central America & Caribbean"]
PAIRS = [("aifs", "ifs", "AIFS − IFS"), ("graphcast", "gfs", "GraphCast-GFS − GFS"), ("aigfs", "gfs", "AIGFS − GFS"), ("gfs", "ifs", "GFS − IFS (physics vs physics)")]
CAT = [("hot", "Hottest days (°C)"), ("cold", "Coldest nights (°C)"), ("windy", "Windiest hours (m/s)")]
COL = ["#444", "#888", "#1b6ca8", "#d1495b", "#edae49", "#00798c", "#66a182", "#8e5bd1"]
fig, ax = plt.subplots(len(PAIRS), 3, figsize=(14, 11), sharey="col")
for i, (a, b, lab) in enumerate(PAIRS):
    for j, (c, ct) in enumerate(CAT):
        s = A[(A.ai == a) & (A.base == b) & (A.category == c)].set_index("group").reindex(ORDER)
        x = np.arange(len(ORDER))
        ax[i, j].bar(x, s.excess_gap, color=COL, yerr=[s.excess_gap - s.lo, s.hi - s.excess_gap], capsize=2)
        ax[i, j].axhline(0, c="k", lw=.7); ax[i, j].set_xticks(x); ax[i, j].set_xticklabels([])
        if i == 0: ax[i, j].set_title(ct)
        if j == 0: ax[i, j].set_ylabel(lab, fontsize=9)
for j in range(3): ax[-1, j].set_xticks(np.arange(len(ORDER))); ax[-1, j].set_xticklabels(ORDER, rotation=40, ha="right", fontsize=8)
fig.suptitle("Extreme-day gap beyond the normal-day gap, 3-day forecasts. Bars: 90% bootstrap over weeks.\n"
             "Heat/cold: below zero = first model colder. Wind: below zero = first model calmer.", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(of, dpi=150)
print(A.pivot_table(index=["ai", "base", "category"], columns="group", values="excess_gap")[ORDER].round(2).to_string())
