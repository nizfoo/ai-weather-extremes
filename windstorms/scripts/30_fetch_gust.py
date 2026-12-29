"""Fetch physics-model gust fields for the European airports, every day's 00Z run, leads 1/3/5 days.
  ifs : 10 m gust (ECMWF open data, from Nov 2024): to step 90 '10fg' = max over the hour ending at the step;
        from step 93 '10fg3' = max over the 3 h ending at the step
  gfs : GUST:surface (instantaneous surface gust)
  aifs: 100 m wind (100u/100v) for AIFS, which has no gust field (optional)
Steps every 3 h through each valid day (00..21Z), so a day has 8 samples; synoptic 00/06/12/18Z are a subset.
Usage: 30_fetch_gust.py MODEL stations.csv out.csv first_valid last_valid [workers]"""
import sys, os, csv, json, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd, requests, eccodes
model, st_csv, out, v0, v1 = sys.argv[1:6]; NW = int(sys.argv[6]) if len(sys.argv) > 6 else 12
st = pd.read_csv(st_csv); SIDS = list(st.sid); LAT = st.lat.values; LON = st.lon.values
LEADS = [1, 3, 5]; HOURS = [0, 3, 6, 9, 12, 15, 18, 21]
if model == "aifs": HOURS = [0, 6, 12, 18]
ECM = "https://storage.googleapis.com/ecmwf-open-data"
GFS = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
TL = threading.local()
def get(url, rng=None, tries=6):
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
        subs = ["ifs"] if model == "ifs" else ["aifs-single", "aifs"]
        want = ("10fg", "10fg3") if model == "ifs" else ("100u", "100v")
        for sub in subs:
            base = f"{ECM}/{d}/00z/{sub}/0p25/oper/{d}000000-{step}h-oper-fc"
            idx = get(base + ".index")
            if idx is None: continue
            return [(base + ".grib2", j["_offset"], j["_offset"] + j["_length"] - 1, sub)
                    for j in map(json.loads, idx.decode().splitlines()) if j.get("levtype") == "sfc" and j["param"] in want]
        return []
    url = f"{GFS}/gfs.{d}/00/atmos/gfs.t00z.pgrb2.0p25.f{step:03d}"
    idx = get(url + ".idx")
    if idx is None: return []
    L = [l.split(":") for l in idx.decode().splitlines() if l]
    for i, l in enumerate(L):
        if l[3] == "GUST" and l[4] == "surface":
            return [(url, int(l[1]), int(L[i + 1][1]) - 1, "gfs")]
    return []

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

NAME = {"max_i10fg": "fg", "10fg": "fg", "gust": "gust", "100u": "u100", "100v": "v100"}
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
            sn = eccodes.codes_get(g, "shortName"); key = "fg" if "fg" in sn else NAME.get(sn)
            if key: rows.append([model, ver, init.date(), step, key] + [round(float(x), 2) for x in interp(g)])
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
        if n % 500 == 0: f.flush(); print(model, n, "/", len(todo), "empty", empty, time.strftime("%H:%M:%S"), flush=True)
print(model, "done", n, "empty", empty, flush=True)
