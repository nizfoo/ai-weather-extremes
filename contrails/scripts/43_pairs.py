"""Join model forecasts to radiosonde observations at 200/250/300 hPa and compute ice relative humidity (RHi).
Usage: 43_pairs.py sondes_raw.csv fc_dir out.parquet
RHi from q and T with Murphy & Koop (2005) saturation vapour pressures; sonde dew point is taken over water
(WMO convention), so sonde RHi = e_w(Td) / e_i(T)."""
import sys, glob, numpy as np, pandas as pd
son, fdir, out = sys.argv[1:4]
def ei(T): return np.exp(9.550426 - 5723.265 / T + 3.53068 * np.log(T) - 0.00728332 * T)
def ew(T): return np.exp(54.842763 - 6763.22 / T - 4.210 * np.log(T) + 0.000367 * T
                         + np.tanh(0.0415 * (T - 218.8)) * (53.878 - 1331.22 / T - 9.44523 * np.log(T) + 0.014025 * T))
o = pd.read_csv(son)
o = o.dropna(subset=["t_c", "dpd_c"])
o = o[(o.t_c.between(-90, -5)) & (o.dpd_c.between(0, 60))]
o = o.drop_duplicates(["id", "date", "hour", "p_hpa"])
T = o.t_c + 273.15; Td = T - o.dpd_c
o["rhi_obs"] = 100 * ew(Td) / ei(T); o["rhw_obs"] = 100 * ew(Td) / ew(T); o["t_obs"] = o.t_c
o["valid"] = pd.to_datetime(o.date) + pd.to_timedelta(o.hour, unit="h")
o = o[["id", "valid", "p_hpa", "t_obs", "rhi_obs", "rhw_obs", "dpd_c"]]
fs = []
for f in sorted(glob.glob(f"{fdir}/fc_*.csv")):
    w = pd.read_csv(f)
    l = w.melt(id_vars=["model", "version", "init", "step", "var"], var_name="id", value_name="v")
    l["p_hpa"] = l["var"].str[1:].astype(int); l["k"] = l["var"].str[0]
    p = l.pivot_table(index=["model", "version", "init", "step", "id", "p_hpa"], columns="k", values="v").reset_index()
    fs.append(p)
fc = pd.concat(fs, ignore_index=True)
fc["model"] = fc.model.replace({"aigfs_hc": "aigfs"})  # dev-2.5 test runs + operational = one AIGFS series, version kept
fc["init"] = pd.to_datetime(fc.init); fc["valid"] = fc.init + pd.to_timedelta(fc.step, unit="h")
fc = fc[~((fc.model == "graphcast") & (fc.init > "2025-12-18"))]  # later GraphCast-GFS files are AIGFS output
fc = fc.dropna(subset=["t", "q"]); fc = fc[fc.q > 0]
P = fc.p_hpa * 100.0; e = fc.q * P / (0.622 + 0.378 * fc.q); Tk = fc.t + 273.15
fc["rhi_fc"] = 100 * e / ei(Tk); fc["rhw_fc"] = 100 * e / ew(Tk); fc["t_fc"] = fc.t
fc["lead"] = (fc.step // 24).astype(int)
m = fc.merge(o, on=["id", "valid", "p_hpa"], how="inner")
m = m[["model", "version", "init", "step", "lead", "valid", "id", "p_hpa", "t_fc", "q", "rhi_fc", "rhw_fc", "t_obs", "rhi_obs", "rhw_obs", "dpd_c"]]
m.to_parquet(out, index=False)
print(m.groupby(["model", "lead"]).size().unstack())
print(m.groupby("model")[["rhi_fc", "rhi_obs"]].describe().round(1).T)
