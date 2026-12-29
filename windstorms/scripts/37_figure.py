"""Summary figure: (left) AI minus physics 10 m wind on storm hits, beyond the pair's usual gap;
(right) warning skill (ETS) for gusts >= 25 m/s, ECMWF models, held-out seasons.
Usage: 37_figure.py datadir out.png"""
import sys, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
dd, out = sys.argv[1:3]
A = pd.read_csv(f"{dd}/storm_paired.csv"); D = pd.read_csv(f"{dd}/detection.csv"); C = pd.read_csv(f"{dd}/compare_ets.csv")
TXT, TXT2, GRID = "#191919", "#666666", "#e5e5e5"
S = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2})
fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
pairs = [("aifs_w10", "ifs_w10", "AIFS vs IFS"), ("aigfs_w10", "gfs_w10", "AIGFS vs GFS"), ("graphcast_w10", "gfs_w10", "GraphCast-GFS vs GFS")]
for i, (a, b, lab) in enumerate(pairs):
    q = A[(A.ai == a) & (A.physics == b)].sort_values("lead")
    x = q.lead + (i - 1) * 0.18
    ax[0].errorbar(x, q.storm_extra, yerr=[q.storm_extra - q.lo90, q.hi90 - q.storm_extra], fmt="o", ms=8, color=S[i], ecolor=S[i], elinewidth=2, capsize=0,
                   markeredgecolor="white", markeredgewidth=2, label=lab)
ax[0].axhline(0, color=TXT2, lw=1)
ax[0].set_xticks([1, 3, 5], ["day 1", "day 3", "day 5"]); ax[0].set_ylabel("m/s (AI weaker below 0)")
ax[0].set_title("10 m wind on airport storm hits (AIFS: 1,494 in 48 storms):\nAI minus physics, beyond their usual gap (90% range)", color=TXT, fontsize=10, loc="left")
ax[0].legend(frameon=False, fontsize=9, loc="lower right", labelcolor=TXT)
ax[0].grid(axis="y", color=GRID); ax[0].set_axisbelow(True)
for s in ("top", "right"): ax[0].spines[s].set_visible(False)
E = D[(D.group == "ecmwf") & (D.event == "25ms")]
lines = [("aifs_w10", "raw", "AIFS 10 m wind, raw", S[0], "--"), ("aifs_w10", "qm", "AIFS stretched", S[0], "-"),
         ("ifs_fg", "raw", "IFS gust field, raw", S[1], "--"), ("ifs_fg", "qm", "IFS gust stretched", S[1], "-")]
for p, m, lab, c, ls in lines:
    q = E[(E.pred == p) & (E.method == m)].sort_values("lead")
    ax[1].plot(q.lead, q.ets, ls, color=c, lw=2, marker="o", ms=8, markeredgecolor="white", markeredgewidth=2)
    ax[1].annotate(lab, (5, q.ets.iloc[-1]), xytext=(8, 0), textcoords="offset points", va="center", color=TXT, fontsize=9)
ax[1].set_xticks([1, 3, 5], ["day 1", "day 3", "day 5"]); ax[1].set_xlim(0.7, 7.3); ax[1].set_ylim(-0.02, 0.5)
ax[1].set_ylabel("equitable threat score")
ax[1].set_title("Warnings for gusts of 25 m/s (50 kt) or more, seasons held out\n(each correction trained on the other storm seasons)", color=TXT, fontsize=10, loc="left")
ax[1].grid(axis="y", color=GRID); ax[1].set_axisbelow(True)
for s in ("top", "right"): ax[1].spines[s].set_visible(False)
fig.text(0.01, 0.01, "Obs: METAR peak gusts, 214 European airports, Mar 2024-Dec 2026. AI models have no gust field; 'stretched' = per-airport quantile map onto observed peak gusts.",
         color=TXT2, fontsize=8)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(out, dpi=150, facecolor="white")
