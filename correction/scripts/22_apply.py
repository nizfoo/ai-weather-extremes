"""Apply the pooled extremes correction (correction_table.csv) at any site.
You need three CSVs with columns date,value:
  obs_history   : the site's observed values for the variable (2+ years is best), e.g. daily max temperature
  model_history : the model's past forecasts for the same site, variable and lead day (2+ years), no need to match obs days
  new           : the forecasts you want corrected
Usage: 22_apply.py correction_table.csv MODEL VAR LEAD obs_history.csv model_history.csv new.csv out.csv
  MODEL: ifs | aifs | gfs | graphcast | aigfs   VAR: max_temp | min_temp | max_wind   LEAD: 1 | 3 | 5
Same scoring times as the study: max temp = highest of 06/12/18 UTC, min temp = lowest of 00/06 UTC, wind = highest
10 m speed (m/s) of 00/06/12/18 UTC.
Method: express the forecast as a standardized anomaly against the model's own seasonal normal at the site, map it
through the table onto the observed anomaly distribution, and convert back with the site's observed seasonal normal."""
import sys, numpy as np, pandas as pd
tab, model, var, lead, fo, fm, fn, out = sys.argv[1:9]
T = pd.read_csv(tab); T = T[(T.model == model) & (T["var"] == var) & (T["lead"] == int(lead))].sort_values("p")
qf, qo = T.z_model.values, T.z_obs.values
def harm(d):
    w = 2 * np.pi * d.dt.dayofyear.values / 365.25
    return np.column_stack([np.ones(len(d)), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)])
def normals(df):
    H = harm(df.date); c = np.linalg.lstsq(H, df.value.values, rcond=None)[0]
    r2 = (df.value.values - H @ c) ** 2; c2 = np.linalg.lstsq(H[:, :3], r2, rcond=None)[0]
    floor = 0.2 * r2.mean()
    return lambda d: (harm(d) @ c, np.sqrt(np.maximum(harm(d)[:, :3] @ c2, floor)))
O = pd.read_csv(fo, parse_dates=["date"]).dropna(); M = pd.read_csv(fm, parse_dates=["date"]).dropna(); N = pd.read_csv(fn, parse_dates=["date"])
no, nm = normals(O), normals(M)
mo, so = no(N.date); mf, sf = nm(N.date)
z = (N.value.values - mf) / sf
y = np.interp(z, qf, qo); y[z < qf[0]] = qo[0] + z[z < qf[0]] - qf[0]; y[z > qf[-1]] = qo[-1] + z[z > qf[-1]] - qf[-1]
N["corrected"] = mo + so * y
if var == "max_wind": N["corrected"] = N.corrected.clip(lower=0)
N.to_csv(out, index=False); print(N.tail())
