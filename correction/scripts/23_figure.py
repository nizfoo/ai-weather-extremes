"""Figure: event skill (ETS) for each AI/physics pair, raw vs corrected (pooled quantile stretch), 95th-percentile events,
held-out airports. Usage: 23_figure.py scores_all.csv out.png"""
import sys, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
S = pd.read_csv(sys.argv[1]); S["method"] = S.method.replace("qmool", "qm_pool")
S = S[(S.region == "all") & (S.level == 95)]
AI, PH = "#257de0", "#f47230"
NAME = {"aifs": "AIFS", "ifs": "IFS", "graphcast": "GraphCast-GFS", "gfs": "GFS", "aigfs": "AIGFS"}
PER = {"aifs": "test year 2026", "aigfs": "test Apr to Dec 2026", "graphcast": "test Apr to Dec 18, 2025"}
CAT = {"hot": "Hot days (max temp)", "cold": "Cold nights (min temp)", "windy": "Windy days (max wind)"}
fig, ax = plt.subplots(3, 3, figsize=(14, 10), sharex=True)
for i, (a, b) in enumerate([("aifs", "ifs"), ("graphcast", "gfs"), ("aigfs", "gfs")]):
    for j, c in enumerate(CAT):
        x = ax[i, j]; g = S[(S.ai == a) & (S.category == c)]
        for mdl, col in ((a, AI), (b, PH)):
            for meth, ls, lab in (("raw", "--", "as issued"), ("qm_pool", "-", "corrected")):
                s = g[(g.model == mdl) & (g.method == meth)].sort_values("lead")
                x.plot(s["lead"], s.ets, ls=ls, color=col, lw=2, marker="o", ms=8, label=f"{NAME[mdl]} {lab}")
        x.set_xticks([1, 3, 5]); x.grid(axis="y", color="#e6e6e6", lw=.8); x.set_axisbelow(True)
        for sp in ("top", "right"): x.spines[sp].set_visible(False)
        if i == 0: x.set_title(CAT[c], fontsize=11)
        if j == 0: x.set_ylabel(f"{NAME[a]} vs {NAME[b]}\n({PER[a]})\nevent skill (ETS)", fontsize=9.5)
        if j == 2: x.legend(fontsize=8.5, frameon=False, loc="center left", bbox_to_anchor=(1.02, 0.5))
        x.set_ylim(bottom=0)
for x in ax[2]: x.set_xlabel("lead time (days)")
fig.suptitle("Warning skill for each airport's top 5% extremes, before and after the quantile stretch\n"
             "203 airports never used to build the correction, days never used to build it. Higher is better.", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(sys.argv[2], dpi=150)
