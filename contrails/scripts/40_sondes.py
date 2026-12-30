"""Download IGRA v2 period-of-record files for European stations and keep 200/250/300 hPa
standard-level data from START onwards (00 and 12 UTC nominal soundings).
Usage: 40_sondes.py eu_candidates.csv out.csv workdir START
Output: id,lat,lon,date,hour,p_hpa,t_c,rh_pct,dpd_c,gph_m,src"""
import sys, os, io, zipfile, time, subprocess, pandas as pd
from concurrent.futures import ThreadPoolExecutor
cand, out, wd, START = sys.argv[1:5]
B = "https://www.ncei.noaa.gov/data/integrated-global-radiosonde-archive/access/data-por/"
st = pd.read_csv(cand)
drop = ("RSM", "BOM", "TUM", "AGM", "TSM")  # keep European national networks only
st = st[~st.id.str[:3].isin(drop)]
y0 = int(START[:4])
def one(sid):
    z = f"{wd}/{sid}.zip"
    for k in range(4):
        if os.path.exists(z) and os.path.getsize(z) > 1000: break
        subprocess.run(["curl", "-s", "-f", "-o", z, B + f"{sid}-data.txt.zip"]); time.sleep(1)
    rows = []
    try: zf = zipfile.ZipFile(z)
    except Exception as e: print("bad", sid, e, flush=True); return rows
    keep = False
    with zf.open(zf.namelist()[0]) as f:
        for raw in io.TextIOWrapper(f, "ascii", errors="replace"):
            if raw[0] == "#":
                yr = int(raw[13:17]); hr = int(raw[24:26])
                d = f"{yr}-{raw[18:20]}-{raw[21:23]}"
                keep = yr >= y0 and d >= START and hr in (0, 12)
                lat = int(raw[55:62]) / 1e4; lon = int(raw[63:71]) / 1e4; src = raw[37:45].strip()
                continue
            if not keep or raw[0] != "1": continue
            p = int(raw[9:15])
            if p not in (20000, 25000, 30000): continue
            def v(a, b, s=10.):
                x = int(raw[a:b]); return None if x in (-9999, -8888) else x / s
            rows.append((sid, lat, lon, d, hr, p // 100, v(22, 27), v(28, 33), v(34, 39), v(16, 21, 1), src))
    print(sid, len(rows), flush=True)
    return rows
with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, st.id))
df = pd.DataFrame([r for rr in res for r in rr], columns="id lat lon date hour p_hpa t_c rh_pct dpd_c gph_m src".split())
df.to_csv(out, index=False); print(len(df), df.id.nunique())
