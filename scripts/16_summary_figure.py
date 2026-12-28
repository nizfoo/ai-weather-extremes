"""One-glance summary figure for the README: day-3 lead, Europe and US, three kinds of extreme.

Usage: python3 scripts/16_summary_figure.py results figures/summary_day3.png
"""
import sys

import matplotlib.pyplot as plt
import pandas as pd

res_dir, out = sys.argv[1], sys.argv[2]
LEAD = 3
PAIRS = [  # (ai, base, label, color)
    ("aifs", "ifs", "AIFS − IFS (ECMWF)", "#4C9BE8"),
    ("graphcast", "gfs", "GraphCast-GFS − GFS (NOAA)", "#F0A030"),
    ("aigfs", "gfs", "AIGFS − GFS (NOAA)", "#D2475A"),
    ("gfs", "ifs", "GFS − IFS (physics vs physics)", "#7A4A1E"),
]
CATS = [("hot", "Hottest days (max T)", "°C"),
        ("cold", "Coldest nights (min T)", "°C"),
        ("windy", "Windiest hours (10 m wind)", "m/s")]
REGIONS = [("europe", "Europe, 178 airports"), ("us", "US, 228 airports")]

fig, axes = plt.subplots(2, 3, figsize=(12, 5.6), sharey=True)
for r, (reg, reg_label) in enumerate(REGIONS):
    d = pd.read_csv(f"{res_dir}/{reg}/headline.csv")
    d = d[d["lead"] == LEAD]
    for c, (cat, cat_label, unit) in enumerate(CATS):
        ax = axes[r, c]
        for i, (ai, base, label, color) in enumerate(PAIRS):
            row = d[(d.ai == ai) & (d.base == base) & (d.category == cat)]
            if row.empty:
                continue
            row = row.iloc[0]
            y = len(PAIRS) - 1 - i
            ax.errorbar(row.excess_gap, y,
                        xerr=[[row.excess_gap - row.lo], [row.hi - row.excess_gap]],
                        fmt="o", color=color, ecolor=color, capsize=3, ms=6)
        ax.axvline(0, color="black", lw=0.8)
        ax.set_yticks(range(len(PAIRS)))
        ax.set_yticklabels([p[2] for p in PAIRS][::-1])
        ax.grid(axis="x", alpha=0.3)
        if r == 0:
            ax.set_title(cat_label)
        if r == 1:
            ax.set_xlabel(f"extra gap on extreme days ({unit})")
        if c == 0:
            ax.text(-1.05, 1.04, reg_label, transform=ax.transAxes,
                    fontsize=11, fontweight="bold", ha="left")
fig.suptitle("AI vs physics weather models on each airport's 10 most extreme days, 3-day forecasts, "
             "Mar 2024 – Dec 2026", fontsize=11)
fig.text(0.5, 0.005,
         "Dot: first model's error minus second model's error on extreme days, minus the same gap on normal days. "
         "Bars: 90% bootstrap over weeks.\nBelow zero = first model ran colder (heat and cold panels) or calmer "
         "(wind) than the second. Every model runs too warm on cold nights, so below zero is better there.",
         ha="center", va="bottom", fontsize=8)
fig.tight_layout(rect=(0, 0.07, 1, 0.95))
fig.savefig(out, dpi=150)
print("wrote", out)
