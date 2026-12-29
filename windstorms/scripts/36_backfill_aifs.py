"""Backfill copy of ../../scripts/12_fetch_grid.py reading the AWS copy of ECMWF open data, for AIFS runs missing from
the Google Cloud mirror (Nov 2024, Jan-Feb 2025). AWS rate-limits, so run with few workers.
Models: ifs, aifs, gfs, graphcast, aigfs, aigfs_hc (NOAA AIGFS dev-2.5 hindcast, 2025-01 to 2026-02).
Fetch every day's 00Z forecasts (leads 1/3/5 d, 00/06/12/18Z valid) for many stations at once.
Each GRIB field is downloaded once and bilinearly interpolated to all stations.
Usage: 12_fetch_grid.py MODEL stations.csv out.csv first_valid last_valid [workers]
Output (wide): model,version,init,step,var,<sid1>,<sid2>,...  t2m in C, u10/v10 m/s."""
import sys, os, csv, json, time, threading, datetime as dt
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd, requests, eccodes
sys.path.insert(0, os.path.dirname(__file__))
model, st_csv, out, v0, v1 = sys.argv[1:6]; NW = int(sys.argv[6]) if len(sys.argv) > 6 else 8
st = pd.read_csv(st_csv); SIDS = list(st.sid); LAT = st.lat.values; LON = st.lon.values
LEADS = [1, 3, 5]; HOURS = [0, 6, 12, 18]
ECM = "https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com"  # AWS copy of ECMWF open data
NAI = "https://noaa-nws-graphcastgfs-pds.s3.amazonaws.com"
GFS = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
TL = threading.local()
def get(url, rng=None, tries=14):
    if not hasattr(TL, "s"): TL.s = requests.Session()
    for k in range(tries):
        try:
            h = {"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {}
            r = TL.s.get(url, headers=h, timeout=90)
            if r.status_code in (200, 206): return r.content
            if r.status_code in (403, 404): return None
        except requests.RequestException: pass
        time.sleep(3 * (k + 1))
    raise RuntimeError(url)

def targets(init, step):
    d = init.strftime("%Y%m%d")
    if model in ("ifs", "aifs"):
        for sub in (["ifs"] if model == "ifs" else ["aifs-single", "aifs"]):
            base = f"{ECM}/{d}/00z/{sub}/0p25/oper/{d}000000-{step}h-oper-fc"
            idx = get(base + ".index")
            if idx is None: continue
            out = []
            for line in idx.decode().splitlines():
                j = json.loads(line)
                if j.get("levtype") == "sfc" and j["param"] in ("2t", "10u", "10v"):
                    out.append((base + ".grib2", j["_offset"], j["_offset"] + j["_length"] - 1, sub))
            return out
        return []
    if model == "gfs": url = f"{GFS}/gfs.{d}/00/atmos/gfs.t00z.pgrb2.0p25.f{step:03d}"; ix = url + ".idx"
    elif model == "graphcast": url = f"{NAI}/graphcastgfs.{d}/00/forecasts_13_levels/graphcastgfs.t00z.pgrb2.0p25.f{step:03d}"; ix = url + ".idx"
    elif model == "aigfs_hc": url = f"{NAI}/hindcast_aigfsdev2.5/graphcastgfs.{d}/00/forecasts_13_levels/graphcastgfs.t00z.pgrb2.0p25.f{step:03d}"; ix = url + ".idx"
    else: url = f"{NAI}/aigfs.{d}/00/model/atmos/grib2/aigfs.t00z.sfc.f{step:03d}.grib2"; ix = url + ".idx"
    idx = get(ix)
    if idx is None: return []
    L = [l.split(":") for l in idx.decode().splitlines() if l]
    want = {("TMP", "2 m above ground"), ("UGRD", "10 m above ground"), ("VGRD", "10 m above ground")}
    out = []
    for i, l in enumerate(L):
        if (l[3], l[4]) in want and l[5].strip() == f"{step} hour fcst":
            out.append([url, int(l[1]), int(L[i + 1][1]) - 1 if i + 1 < len(L) else "", model])
    out.sort(key=lambda x: x[1]); m = []
    for u, a, b, v in out:
        if m and m[-1][2] != "" and m[-1][2] + 1 == a: m[-1][2] = b
        else: m.append([u, a, b, v])
    return m

def interp(g):
    Ni, Nj = eccodes.codes_get(g, "Ni"), eccodes.codes_get(g, "Nj")
    la0 = eccodes.codes_get(g, "latitudeOfFirstGridPointInDegrees"); lo0 = eccodes.codes_get(g, "longitudeOfFirstGridPointInDegrees")
    dl = eccodes.codes_get(g, "iDirectionIncrementInDegrees"); jpos = eccodes.codes_get(g, "jScansPositively")
    v = eccodes.codes_get_values(g).reshape(Nj, Ni)
    fy = (LAT - la0) / dl if jpos else (la0 - LAT) / dl
    fx = ((LON - lo0) % 360) / dl
    y0 = np.floor(fy).astype(int); x0 = np.floor(fx).astype(int); wy = fy - y0; wx = fx - x0
    x1 = (x0 + 1) % Ni; y1 = np.minimum(y0 + 1, Nj - 1)
    return (v[y0, x0] * (1 - wy) * (1 - wx) + v[y0, x1] * (1 - wy) * wx + v[y1, x0] * wy * (1 - wx) + v[y1, x1] * wy * wx)

NAME = {"2t": "t2m", "10u": "u10", "10v": "v10"}
def job(init, step):
    rows = []
    for url, a, b, ver in targets(init, step):
        buf = get(url, (a, b))
        if buf is None: continue
        pos = 0
        while True:
            i = buf.find(b"GRIB", pos)
            if i < 0: break
            ln = int.from_bytes(buf[i + 8:i + 16], "big")
            g = eccodes.codes_new_from_message(buf[i:i + ln])
            key = NAME.get(eccodes.codes_get(g, "shortName"))
            if key:
                vals = interp(g)
                if key == "t2m": vals = vals - 273.15
                rows.append([model, ver, init.date(), step, key] + [round(float(x), 2) for x in vals])
            eccodes.codes_release(g); pos = i + ln
    return rows

days = pd.date_range(v0, v1)
jobs = {((d - pd.Timedelta(days=L)).to_pydatetime(), 24 * L + h) for d in days for L in LEADS for h in HOURS}
done = set(); new = not os.path.exists(out)
if not new:
    for r in csv.reader(open(out)):
        if r and r[0] == model: done.add((r[2], int(r[3])))
todo = sorted(j for j in jobs if (str(j[0].date()), j[1]) not in done)
print(model, "jobs", len(jobs), "todo", len(todo), flush=True)
n = empty = 0
with open(out, "a", newline="") as f, ThreadPoolExecutor(NW) as ex:
    w = csv.writer(f)
    if new: w.writerow(["model", "version", "init", "step", "var"] + SIDS)
    futs = {ex.submit(job, i, s): (i, s) for i, s in todo}
    for fu in as_completed(futs):
        try: rows = fu.result()
        except Exception as e: print("ERR", futs[fu], e, flush=True); continue
        if rows: w.writerows(rows)
        else: empty += 1
        n += 1
        if n % 250 == 0: f.flush(); print(model, n, "/", len(todo), "empty", empty, time.strftime("%H:%M:%S"), flush=True)
print(model, "done", n, "empty", empty, flush=True)
