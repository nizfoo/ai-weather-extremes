"""Fetch point forecasts at ETAR from open GRIB archives using byte-range reads.
Models: ifs, aifs (ECMWF open data, Google Cloud mirror); gfs, graphcast (GraphCast-GFS), aigfs (NOAA AWS open data).
Usage: python3 03_fetch.py MODEL selected_days.csv out.csv [workers]
Output rows: model,version,init,step,valid,var,value  (t2m in C, u10/v10 in m/s)."""
import sys, os, csv, json, time, threading, datetime as dt
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests, eccodes, pandas as pd

LAT, LON = 49.4369, 7.6003  # ETAR
LEADS = [1, 3, 5]; HOURS = [0, 6, 12, 18]
ECM = "https://storage.googleapis.com/ecmwf-open-data"
NAI = "https://noaa-nws-graphcastgfs-pds.s3.amazonaws.com"
GFS = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
S = threading.local()
def sess():
    if not hasattr(S, "s"): S.s = requests.Session()
    return S.s

def get(url, rng=None, tries=6):
    for k in range(tries):
        try:
            h = {"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {}
            r = sess().get(url, headers=h, timeout=60)
            if r.status_code in (200, 206): return r.content
            if r.status_code in (403, 404): return None
        except requests.RequestException: pass
        time.sleep(2 * (k + 1))
    raise RuntimeError(f"failed {url}")

def ecmwf_targets(model, init, step):
    d = init.strftime("%Y%m%d")
    dirs = ["ifs"] if model == "ifs" else ["aifs-single", "aifs"]
    for sub in dirs:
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

def noaa_targets(model, init, step):
    d = init.strftime("%Y%m%d")
    if model == "gfs": url = f"{GFS}/gfs.{d}/00/atmos/gfs.t00z.pgrb2.0p25.f{step:03d}"; idxu = url + ".idx"
    elif model == "graphcast": url = f"{NAI}/graphcastgfs.{d}/00/forecasts_13_levels/graphcastgfs.t00z.pgrb2.0p25.f{step:03d}"; idxu = url + ".idx"
    else: url = f"{NAI}/aigfs.{d}/00/model/atmos/grib2/aigfs.t00z.sfc.f{step:03d}.grib2"; idxu = url + ".idx"
    idx = get(idxu)
    if idx is None: return []
    lines = [l.split(":") for l in idx.decode().splitlines() if l]
    want = {("TMP", "2 m above ground"), ("UGRD", "10 m above ground"), ("VGRD", "10 m above ground")}
    out = []
    for i, l in enumerate(lines):
        if (l[3], l[4]) in want and l[5].strip() == f"{step} hour fcst" or ((l[3], l[4]) in want and step == 0 and l[5] == "anl"):
            start = int(l[1]); end = int(lines[i + 1][1]) - 1 if i + 1 < len(lines) else ""
            out.append((url, start, end, model))
    # merge contiguous ranges into one request
    out.sort(key=lambda x: x[1]); merged = []
    for u, a, b, v in out:
        if merged and merged[-1][2] != "" and merged[-1][2] + 1 == a: merged[-1] = (u, merged[-1][1], b, v)
        else: merged.append((u, a, b, v))
    return merged

NAME = {"2t": "t2m", "10u": "u10", "10v": "v10", "TMP": "t2m", "UGRD": "u10", "VGRD": "v10", "2u": "u10"}
def decode(buf):
    res = {}
    pos = 0
    while pos < len(buf):
        i = buf.find(b"GRIB", pos)
        if i < 0: break
        ln = int.from_bytes(buf[i + 8:i + 16], "big")
        g = eccodes.codes_new_from_message(buf[i:i + ln])
        sn = eccodes.codes_get(g, "shortName")
        pts = eccodes.codes_grib_find_nearest(g, LAT, LON, is_lsm=False, npoints=4)
        w = [1 / max(p["distance"], 0.01) for p in pts]
        val = sum(p["value"] * wi for p, wi in zip(pts, w)) / sum(w)
        key = {"2t": "t2m", "10u": "u10", "10v": "v10"}.get(sn, sn)
        if key == "t2m": val -= 273.15
        res[key] = val
        eccodes.codes_release(g); pos = i + ln
    return res

def job(model, init, step):
    tg = ecmwf_targets(model, init, step) if model in ("ifs", "aifs") else noaa_targets(model, init, step)
    rows = []
    for url, a, b, ver in tg:
        buf = get(url, (a, b))
        if buf is None: continue
        for k, v in decode(buf).items():
            rows.append([model, ver, init.date(), step, (init + dt.timedelta(hours=step)).isoformat(), k, round(v, 3)])
    return rows

def main():
    model, days_csv, out = sys.argv[1:4]; nw = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    days = pd.to_datetime(pd.read_csv(days_csv).date.unique())
    jobs = set()
    for d in days:
        for L in LEADS:
            init = (d - pd.Timedelta(days=L)).to_pydatetime()
            for h in HOURS: jobs.add((init, 24 * L + h))
    done = set()
    if os.path.exists(out):
        for r in csv.reader(open(out)):
            if r and r[0] == model: done.add((r[2], int(r[3])))
    todo = sorted(j for j in jobs if (str(j[0].date()), j[1]) not in done)
    print(model, "jobs", len(jobs), "todo", len(todo), flush=True)
    lock = threading.Lock(); n = 0; empty = 0
    with open(out, "a", newline="") as f, ThreadPoolExecutor(nw) as ex:
        wr = csv.writer(f)
        futs = {ex.submit(job, model, i, s): (i, s) for i, s in todo}
        for fu in as_completed(futs):
            try: rows = fu.result()
            except Exception as e: print("ERR", futs[fu], e, flush=True); continue
            with lock:
                if rows: wr.writerows(rows)
                else: empty += 1
                n += 1
                if n % 100 == 0: f.flush(); print(model, n, "/", len(todo), "empty", empty, flush=True)
    print(model, "done", n, "empty", empty, flush=True)
main()
