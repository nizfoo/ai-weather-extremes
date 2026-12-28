"""Pick candidate European METAR stations from IEM network listings: one per 2-degree box,
online, archive starting before 2023. Usage: 10_pick_stations.py net_dir out.csv"""
import sys, glob, json, pandas as pd
rows = []
for f in glob.glob(f"{sys.argv[1]}/net_*.json"):
    for ft in json.load(open(f))["features"]:
        p = ft["properties"]; lon, lat = ft["geometry"]["coordinates"]
        sid = p["sid"]
        if len(sid) != 4 or not sid.isalpha() or not p.get("online"): continue
        if not p.get("archive_begin") or p["archive_begin"] > "2022-12-31": continue
        if not (-11 <= lon <= 31 and 36 <= lat <= 66): continue
        rows.append(dict(sid=sid, name=p["sname"], lat=lat, lon=lon, elev=p["elevation"], country=p["country"], begin=p["archive_begin"]))
df = pd.DataFrame(rows).drop_duplicates("sid")
df["box"] = (df.lat // 2.0).astype(int).astype(str) + "_" + (df.lon // 2.0).astype(int).astype(str)
# prefer the station with the longest archive in each box (usually the main airport); keep ETAR
pick = df.sort_values("begin").groupby("box").head(1)
pick = pd.concat([pick, df[df.sid == "ETAR"]]).drop_duplicates("sid")
pick.to_csv(sys.argv[2], index=False)
print(len(df), "eligible;", len(pick), "candidates;", pick.country.value_counts().head(12).to_dict())
