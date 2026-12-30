"""Backfill copy of 41_fetch_ua.py reading the AWS copy of ECMWF open data, for AIFS runs missing from the Google mirror.
Fetch upper-air temperature and specific humidity at 200/250/300 hPa from 00Z runs, at radiosonde sites.
Models: ifs, aifs (ECMWF open data, Google Cloud mirror); gfs; graphcast (GraphCast-GFS, to Dec 18 2025);
aigfs_hc (NOAA AIGFS dev-2.5 test runs, Jan 2025 - Feb 2026); aigfs (operational AIGFS, Apr 2026 on).
Steps 24/36, 72/84, 120/132 h = day 1/3/5 forecasts valid at the 00 and 12 UTC sondes.
Each GRIB field is downloaded once and bilinearly interpolated to all sites.
Usage: 41_fetch_ua.py MODEL sites.csv out.csv first_init last_init [workers]
Output (wide): model,version,init,step,var,<id1>,<id2>,...  var = t200,q200,... (t in C, q in kg/kg)"""
import sys, os, csv, json, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd, requests, eccodes
model, st_csv, out, i0, i1 = sys.argv[1:6]; NW = int(sys.argv[6]) if len(sys.argv) > 6 else 8
st = pd.read_csv(st_csv); SIDS = list(st.id); LAT = st.lat.values; LON = st.lon.values
STEPS = [24, 36, 72, 84, 120, 132]; LEV = (200, 250, 300)
ECM = "https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com"  # AWS copy of ECMWF open data (backfill)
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

def merge(out):
    out.sort(key=lambda x: x[1]); m = []
    for u, a, b, v in out:
        if m and m[-1][2] != "" and m[-1][2] + 1 == a: m[-1][2] = b
        else: m.append([u, a, b, v])
    return m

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
                if j.get("levtype") == "pl" and j["param"] in ("t", "q") and int(j.get("levelist", 0)) in LEV:
                    out.append([base + ".grib2", j["_offset"], j["_offset"] + j["_length"] - 1, sub])
            return merge(out)
        return []
    if model == "gfs": url = f"{GFS}/gfs.{d}/00/atmos/gfs.t00z.pgrb2.0p25.f{step:03d}"
    elif model == "graphcast": url = f"{NAI}/graphcastgfs.{d}/00/forecasts_13_levels/graphcastgfs.t00z.pgrb2.0p25.f{step:03d}"
    elif model == "aigfs_hc": url = f"{NAI}/hindcast_aigfsdev2.5/graphcastgfs.{d}/00/forecasts_13_levels/graphcastgfs.t00z.pgrb2.0p25.f{step:03d}"
    else: url = f"{NAI}/aigfs.{d}/00/model/atmos/grib2/aigfs.t00z.pres.f{step:03d}.grib2"
    idx = get(url + ".idx")
    if idx is None: return []
    L = [l.split(":") for l in idx.decode().splitlines() if l]
    want = {(v, f"{p} mb") for v in ("TMP", "SPFH") for p in LEV}
    out = []
    for i, l in enumerate(L):
        if (l[3], l[4]) in want and l[5].strip() == f"{step} hour fcst":
            out.append([url, int(l[1]), int(L[i + 1][1]) - 1 if i + 1 < len(L) else "", model])
    return merge(out)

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
            sn = eccodes.codes_get(g, "shortName"); lev = eccodes.codes_get(g, "level")
            if sn in ("t", "q") and lev in LEV:
                vals = interp(g)
                if sn == "t": vals = vals - 273.15; r = [round(float(x), 3) for x in vals]
                else: r = [float(f"{x:.4g}") for x in vals]
                rows.append([model, ver, init.date(), step, f"{sn}{lev}"] + r)
            eccodes.codes_release(g); pos = i + ln
    return rows

inits = pd.date_range(i0, i1)
jobs = {(d.to_pydatetime(), s) for d in inits for s in STEPS}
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
