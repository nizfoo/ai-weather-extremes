"""Pick candidate METAR stations outside Europe/US from IEM country network listings: online, archive starting
before 2023, ranked within each 2-degree box (longest archive first). Rank 1 is the first pick; rank 2 is a
fallback used if the first fails the coverage rule. Usage: 20_pick_stations_gs.py net_dir out.csv"""
import sys, glob, json, pandas as pd
REG = {}
for c in "AO BF BI BJ BW CD CF CG CI CM CV DJ DZ EG ET GA GH GM GN GQ GW KE KM LR LS LY MA MG ML MR MU MW MZ NA NE NG RW SC SD SL SN SO ST SZ TD TG TN TZ UG ZA ZM ZW".split(): REG[c] = "Africa"
for c in "AF BD BT IN LK MV NP PK".split(): REG[c] = "South Asia"
for c in "ID KH LA MM MY PH SG TH VN FJ PG SB VU WS TO KI FM MH".split(): REG[c] = "Southeast Asia & Pacific"
for c in "AR BO BR CL CO EC GY PE PY SR UY VE".split(): REG[c] = "South America"
for c in "MX BZ CR GT HN NI PA SV CU DO HT JM TT BB BS AG AW DM GD GP KN KY LC TC VC VG".split(): REG[c] = "Central America & Caribbean"
rows = []
for f in glob.glob(f"{sys.argv[1]}/net_*.json"):
    for ft in json.load(open(f))["features"]:
        p = ft["properties"]; lon, lat = ft["geometry"]["coordinates"]; sid = p["sid"]; cc = p["network"][:2]
        if len(sid) != 4 or not sid.isalpha() or not p.get("online"): continue
        if not p.get("archive_begin") or p["archive_begin"] > "2022-12-31": continue
        if cc not in REG: continue
        rows.append(dict(sid=sid, name=p["sname"], lat=lat, lon=lon, elev=p["elevation"], country=cc, region=REG[cc], begin=p["archive_begin"]))
df = pd.DataFrame(rows).drop_duplicates("sid")
df["box"] = (df.lat // 2.0).astype(int).astype(str) + "_" + (df.lon // 2.0).astype(int).astype(str)
df = df.sort_values(["box", "begin", "sid"]); df["box_rank"] = df.groupby("box").cumcount() + 1
df[df.box_rank <= 2].to_csv(sys.argv[2], index=False)
print(len(df), "eligible;", (df.box_rank == 1).sum(), "boxes");
print(df[df.box_rank == 1].region.value_counts().to_dict())
