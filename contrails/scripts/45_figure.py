"""Summary figure for the contrail humidity round.
(left) how often each model forecasts each ice relative humidity at 200-300 hPa, day 3, vs the sondes;
(middle) ice-supersaturation (ISSR) skill when RHi >= 100 % is taken at face value;
(right) the same after each model's ISSR threshold is calibrated, tested out of sample.
Usage: 45_figure.py datadir out.png"""
import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
dd, out = sys.argv[1:3]
H = pd.read_csv(f"{dd}/rhi_hist_day3.csv", index_col=0); S = pd.read_csv(f"{dd}/scores_by_model.csv")
S = S[(S.subset == "all") & (S.level == "200-300")]
TXT, TXT2, GRID = "#191919", "#666666", "#e5e5e5"
C = {"sondes": TXT, "ifs": "#f47230", "aifs": "#257de0", "gfs": "#00b894", "aigfs": "#6a4ce2", "graphcast": "#e0457b"}
LAB = {"sondes": "radiosondes", "ifs": "IFS", "aifs": "AIFS", "gfs": "GFS", "aigfs": "AIGFS", "graphcast": "GraphCast-GFS"}
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2})
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
x = H.index.values + 2.5
for k in ["sondes", "ifs", "aifs", "gfs", "aigfs", "graphcast"]:
    y = H[k].values * 100; y = np.where(y > 0, y, np.nan)
    ax[0].plot(x, y, color=C[k], lw=2.5 if k == "sondes" else 1.8, label=LAB[k])
ax[0].set_yscale("log"); ax[0].set_xlim(40, 160); ax[0].axvline(100, color=TXT2, lw=1, ls=":")
ax[0].set_xlabel("ice relative humidity, % (5% bins)"); ax[0].set_ylabel("share of cases, % (log scale)")
ax[0].set_title("What each model forecasts at 200-300 hPa, day 3\n(right of the dotted line = ice-supersaturated)", color=TXT, fontsize=10, loc="left")
ax[0].legend(frameon=False, fontsize=9, labelcolor=TXT, loc="lower left")
for i, (col, title) in enumerate([("ets", "Ice supersaturation calls taken at face value\n(model RHi >= 100%)"),
                                  ("ets_cal", "After calibrating each model's threshold\n(fit on other months, tested on held-out months)")]):
    a = ax[i + 1]
    ends = []
    for k in ["ifs", "aifs", "gfs", "aigfs", "graphcast"]:
        q = S[S.model == k].sort_values("lead")
        a.plot(q.lead, q[col], "-", color=C[k], lw=2, marker="o", ms=8, markeredgecolor="white", markeredgewidth=2)
        ends.append([q[col].iloc[-1], k])
    ends.sort(); y_prev = -1
    for y, k in ends:  # spread end labels so they don't overlap
        y_lab = max(y, y_prev + 0.012); y_prev = y_lab
        a.annotate(LAB[k], (5, y), xytext=(5.15, y_lab), textcoords="data", va="center", color=C[k], fontsize=9, fontweight="bold")
    a.set_xticks([1, 3, 5], ["day 1", "day 3", "day 5"]); a.set_xlim(0.7, 7.0); a.set_ylim(-0.01, 0.25)
    a.set_ylabel("equitable threat score"); a.set_title(title, color=TXT, fontsize=10, loc="left")
for a in ax:
    a.grid(axis="y", color=GRID); a.set_axisbelow(True)
    for s in ("top", "right"): a.spines[s].set_visible(False)
fig.text(0.01, 0.01, "Obs: 81 European radiosonde stations (NOAA IGRA), 00/12 UTC, 200/250/300 hPa, Jan 2025-Dec 2026. GraphCast-GFS through Dec 18 2025 only; "
         "AIGFS = NOAA test runs Jan 2025-Feb 2026 + operational from Apr 2026. Each model scored on all of its own cases.\nSonde dips near 70-80% come from the coarse coding of dew point depression in TEMP messages (whole degrees above 5 C).", color=TXT2, fontsize=8)
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(out, dpi=150, facecolor="white")
