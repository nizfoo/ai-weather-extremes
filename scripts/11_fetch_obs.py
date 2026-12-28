"""Download routine METARs (Feb 2024 - Dec 2026) from IEM for each candidate station, one at a time.
Usage: 11_fetch_obs.py candidates.csv out_dir"""
import sys, os, time, requests, pandas as pd
c = pd.read_csv(sys.argv[1]); out = sys.argv[2]
U = ("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station={s}&data=tmpc&data=sknt&data=metar"
     "&year1=2024&month1=2&day1=20&year2=2026&month2=12&day2=29&tz=Etc%2FUTC&format=onlycomma&latlon=no"
     "&missing=M&trace=T&direct=no&report_type=3&report_type=4")
for s in c.sid:
    f = f"{out}/{s}.csv"
    if os.path.exists(f) and os.path.getsize(f) > 1000: continue
    for k in range(4):
        try:
            r = requests.get(U.format(s=s), timeout=300)
            if r.status_code == 200: open(f, "wb").write(r.content); break
        except requests.RequestException: pass
        time.sleep(10 * (k + 1))
    print(s, os.path.getsize(f) if os.path.exists(f) else "FAIL", flush=True); time.sleep(1)
