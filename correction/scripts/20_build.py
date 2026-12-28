"""Build corrected forecasts for the AI weather extremes test.
Usage: 20_build.py europe_pairs.parquet us_pairs.parquet out.parquet [split_date] [models,comma,separated]
Train = days before 2026-01-01, test = 2026. Airports are split at random into two halves (A, B) within each
region; corrections pooled across airports learn only from half A, and everything is scored on half B in 2026.
Methods (each per model, variable and lead day):
  raw    : the forecast as issued
  shift  : remove the model's usual offset at the airport: forecast - model's seasonal mean there + observed seasonal mean
           (needs only the airport's observed normals and the model's own back runs there)
  lin    : pooled least-squares regression of observed anomaly on forecast anomaly (both standardized); the
           classic MOS-style fit, shown because it shrinks forecasts toward normal
  qm     : quantile mapping of standardized anomalies at the airport itself (model's anomaly distribution mapped
           onto the observed one, so a model that squashes extremes gets stretched back out)
  qm_pool: the same quantile map, pooled across half-A airports, so one small table per model can be reused anywhere
AIGFS operational (2026) uses a correction trained on NOAA's 2025 AIGFS test runs (aigfs_hc)."""
import sys, numpy as np, pandas as pd
eu, us, out = sys.argv[1:4]
SPLIT = pd.Timestamp(sys.argv[4] if len(sys.argv) > 4 else "2026-01-01")
MODELS = sys.argv[5].split(",") if len(sys.argv) > 5 else ["ifs", "aifs", "gfs", "aigfs", "aigfs_hc"]
X = pd.concat([pd.read_parquet(eu).assign(region="europe"), pd.read_parquet(us).assign(region="us")], ignore_index=True)
X = X.drop(columns="err")
# NOAA's GraphCast-GFS bucket carries AIGFS development output from Dec 19, 2025 on (its registry page says so, and
# the files match AIGFS to within 0.02 C), so GraphCast-GFS is only GraphCast up to Dec 18, 2025.
X = X[~((X.model == "graphcast") & (X.date >= "2025-12-19"))]
need = set(MODELS) | {"aigfs_hc" for m in MODELS if m == "aigfs"}
X = X[X.model.isin(need)]
rng = np.random.default_rng(20261228)
st = X[["region", "sid"]].drop_duplicates().sort_values(["region", "sid"])
st["half"] = st.groupby("region").sid.transform(lambda s: rng.permutation(np.arange(len(s)) % 2)).map({0: "A", 1: "B"})
X = X.merge(st, on=["region", "sid"])
w = 2 * np.pi * X.date.dt.dayofyear.values / 365.25
H = np.column_stack([np.ones(len(X)), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)])
X["train"] = X.date < SPLIT
# training source: AIGFS operational borrows its training from the 2025 test runs
SRC = {"aigfs": "aigfs_hc"}

def harmonic_fit(keys, y, Hm, mask):
    """per-group least squares of y on harmonics Hm (rows where mask). returns coef table indexed by keys"""
    k = Hm.shape[1]
    d = {f"x{i}{j}": Hm[mask, i] * Hm[mask, j] for i in range(k) for j in range(i, k)}
    d.update({f"y{i}": Hm[mask, i] * y[mask] for i in range(k)})
    S = pd.DataFrame(d).groupby([kk[mask] for kk in keys]).sum()
    coefs = {}
    for idx, r in S.iterrows():
        A = np.zeros((k, k))
        for i in range(k):
            for j in range(i, k): A[i, j] = A[j, i] = r[f"x{i}{j}"]
        b = np.array([r[f"y{i}"] for i in range(k)])
        coefs[idx if isinstance(idx, tuple) else (idx,)] = np.linalg.lstsq(A + 1e-6 * np.eye(k), b, rcond=None)[0]
    return coefs

def clim(keys, y, mask, H):
    """mean (2 harmonics) and sd (1 harmonic on squared residual) per group; returns mu, sd arrays for all rows"""
    cm = harmonic_fit(keys, y, H, mask)
    kidx = list(zip(*[kk for kk in keys]))
    C = np.array([cm.get(t, np.full(5, np.nan)) for t in kidx])
    mu = (H * C).sum(1)
    r2 = (y - mu) ** 2
    cs = harmonic_fit(keys, r2, H[:, :3], mask & np.isfinite(r2))
    C2 = np.array([cs.get(t, np.full(3, np.nan)) for t in kidx])
    var = (H[:, :3] * C2).sum(1)
    floor = 0.2 * np.nanmean(r2[mask])
    return mu, np.sqrt(np.maximum(var, floor))

out_rows = []
OBSKEY = X[["sid", "var", "date", "obs", "train"]].drop_duplicates(["sid", "var", "date"])
Ho_w = 2 * np.pi * OBSKEY.date.dt.dayofyear.values / 365.25
# observed normals per airport and variable (training period only)
Ho = np.column_stack([np.ones(len(OBSKEY)), np.cos(Ho_w), np.sin(Ho_w), np.cos(2 * Ho_w), np.sin(2 * Ho_w)])
mo, so = clim([OBSKEY.sid.values, OBSKEY["var"].values], OBSKEY.obs.values, OBSKEY.train.values, Ho)
OBSKEY = OBSKEY.assign(mu_o=mo, sd_o=so)[["sid", "var", "date", "mu_o", "sd_o"]]
X = X.merge(OBSKEY, on=["sid", "var", "date"], how="left")
w = 2 * np.pi * X.date.dt.dayofyear.values / 365.25
H = np.column_stack([np.ones(len(X)), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)])

P = np.r_[0.001, 0.0025, 0.005, np.arange(0.01, 0.991, 0.01), 0.995, 0.9975, 0.999]
def qmap(z, qf, qo):
    y = np.interp(z, qf, qo)
    lo, hi = z < qf[0], z > qf[-1]
    y[lo] = qo[0] + (z[lo] - qf[0]); y[hi] = qo[-1] + (z[hi] - qf[-1])
    return y

tables = []
for m in MODELS:
    src = SRC.get(m, m)
    for v in ["tmax4", "tmin4", "wmax4"]:
        for ld in (1, 3, 5):
            sel_src = ((X.model == src) & (X["var"] == v) & (X.lead == ld)).values
            sel_m = ((X.model == m) & (X["var"] == v) & (X.lead == ld)).values
            rows = np.where(sel_src & X.train.values | sel_m & ~X.train.values)[0]
            D = X.iloc[rows].copy(); Hd = H[rows]
            tr = D.train.values
            # model's own normals at the airport (from training back runs)
            mf, sf = clim([D.sid.values], D.fc.values, tr, Hd)
            D["mu_f"], D["sd_f"] = mf, sf
            D["zf"] = (D.fc - D.mu_f) / D.sd_f; D["zo"] = (D.obs - D.mu_o) / D.sd_o
            D["shift"] = D.fc - D.mu_f + D.mu_o
            A = tr & (D.half.values == "A")
            b, a = np.polyfit(D.zf.values[A], D.zo.values[A], 1)
            D["lin"] = D.mu_o + D.sd_o * (a + b * D.zf)
            qf, qo = np.quantile(D.zf.values[A], P), np.quantile(D.zo.values[A], P)
            D["qm_pool"] = D.mu_o + D.sd_o * qmap(D.zf.values, qf, qo)
            tables.append(pd.DataFrame({"model": m, "var": v, "lead": ld, "p": P, "z_model": qf, "z_obs": qo, "lin_a": a, "lin_b": b}))
            D["qm"] = np.nan
            Te = D[~D.train]
            for sid, g in D[D.train].groupby("sid"):
                t = Te.index[Te.sid.values == sid]
                if len(t) == 0 or len(g) < 200: continue
                qfs, qos = np.quantile(g.zf.values, P[3:-3]), np.quantile(g.zo.values, P[3:-3])
                D.loc[t, "qm"] = D.loc[t, "mu_o"] + D.loc[t, "sd_o"] * qmap(D.loc[t, "zf"].values, qfs, qos)
            T = D[~D.train & (D.model == m)]
            out_rows.append(T[["region", "sid", "half", "date", "var", "lead", "model", "obs", "fc", "shift", "lin", "qm", "qm_pool", "mu_o", "sd_o"]])
            print(m, v, ld, "train", tr.sum(), "test", len(T), f"lin b={b:.2f}", "pool tail z", np.round(qf[[0, -1]], 2), "->", np.round(qo[[0, -1]], 2), flush=True)
R = pd.concat(out_rows, ignore_index=True).rename(columns={"fc": "raw"})
for c in ["shift", "lin", "qm", "qm_pool", "raw"]:
    R.loc[R["var"] == "wmax4", c] = R.loc[R["var"] == "wmax4", c].clip(lower=0)
R.to_parquet(out)
pd.concat(tables).round(4).to_csv(out.replace(".parquet", "_tables.csv"), index=False)
st.to_csv(out.replace(".parquet", "_station_halves.csv"), index=False)
print(R.shape, R.qm.isna().mean())
