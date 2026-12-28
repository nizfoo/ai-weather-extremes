"""Same IEM request as 11_fetch_obs.py, with a few polite parallel workers. Usage: 21_fetch_obs_par.py candidates.csv out_dir [workers]"""
import sys, os, time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
c = pd.read_csv(sys.argv[1]); out = sys.argv[2]; NW = int(sys.argv[3]) if len(sys.argv) > 3 else 3
U = ("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station={s}&data=tmpc&data=sknt&data=metar"
     "&year1=2024&month1=2&day1=20&year2=2026&month2=12&day2=29&tz=Etc%2FUTC&format=onlycomma&latlon=no"
     "&missing=M&trace=T&direct=no&report_type=3&report_type=4")
def one(s):
    f = f"{out}/{s}.csv"
    if os.path.exists(f) and os.path.getsize(f) > 100: return s, "have"
    for k in range(5):
        try:
            r = requests.get(U.format(s=s), timeout=300)
            if r.status_code == 200: open(f, "wb").write(r.content); return s, len(r.content)
        except requests.RequestException: pass
        time.sleep(10 * (k + 1))
    return s, "FAIL"
order = list(c.sort_values("box_rank").sid)
with ThreadPoolExecutor(NW) as ex:
    for i, (s, r) in enumerate(ex.map(one, order)):
        if i % 50 == 0 or r == "FAIL": print(i, s, r, time.strftime("%H:%M:%S"), flush=True)
print("done")
