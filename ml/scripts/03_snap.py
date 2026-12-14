"""Turn the placed incidents into segment labels.
- Point incidents: nearest segment matching the snap hint, kept if <= 300 m (<= 1500 m when the road name/ref matches exactly).
- Road sections ("between A and B"): every segment of that road within 300 m of the line A-B.
Output: out/positive_labels.csv  (event_date, seg_id, sheet_row, how)
"""
import pandas as pd, geopandas as gpd
from shapely.geometry import LineString
from incident_coords import C

seg = gpd.read_file("out/segment_features.gpkg")
raw = gpd.read_file("./road_segments.shp")[["seg_id", "ref"]]
seg = seg.merge(raw, on="seg_id")
DATES = {2:"2019-10-28",3:"2019-10-28",4:"2019-10-28",5:"2019-10-28",6:"2019-10-28",7:"2019-10-28",8:"2019-10-28",
 9:"2019-10-28",10:"2019-10-28",12:"2019-10-28",13:"2019-10-28",14:"2019-10-28",15:"2025-03-07",16:"2025-03-07",
 19:"2025-03-07",20:"2025-03-07",31:"2026-01-19",33:"2026-01-20",34:"2026-01-20",35:"2026-01-20",36:"2026-01-20",
 37:"2026-01-20",55:"2026-02-03",56:"2026-09-10",57:"2026-09-10",61:"2026-09-17",65:"2026-09-19",66:"2018-09-18",
 68:"2019-09-10",77:"2019-10-28",78:"2019-10-28"}
P = lambda lat, lon: gpd.GeoSeries.from_xy([lon], [lat], crs=4326).to_crs(seg.crs).iloc[0]
KHADHRA, AOUINA, CHARGUIA = (36.8260, 10.1941), (36.8557, 10.2558), (36.8408, 10.2053)
RIADH, MAHRAJENE, CUN = (36.8806, 10.1717), (36.8294, 10.1783), (36.8491, 10.1969)
SOUKRA, DARFADHAL, MARSA_RD = (36.8791, 10.2656), (36.8680, 10.2404), (36.8530, 10.2200)
SECTIONS = {2: (KHADHRA, AOUINA, "ref", "RN9"), 3: (KHADHRA, CHARGUIA, "ref", "RN8"),
            4: (RIADH, KHADHRA, "ref", "RN8"), 6: (MAHRAJENE, KHADHRA, "ref", "X2"),
            7: (CUN, MARSA_RD, "name", "ياسر عرفات"), 13: (SOUKRA, DARFADHAL, "ref", "RN10")}
NAME_MATCH = {66: "محمد الخامس", 36: "حلق الوادي"}

def match(col, key):
    s = seg[col].fillna("").str.replace(" ", "")
    return seg[s.str.contains(key.replace(" ", ""))]

out, dropped = [], []
for r, (lat, lon, hint) in C.items():
    if r in SECTIONS:
        a, b, col, key = SECTIONS[r]
        line = LineString([P(*a), P(*b)])
        cand = match(col, key); sel = cand[cand.distance(line) <= 300]
        for sid in sel.seg_id: out.append((DATES[r], sid, r, f"section {key}"))
        if sel.empty: dropped.append((r, "no section match"))
        continue
    p = P(lat, lon)
    if r in NAME_MATCH:
        cand = match("name", NAME_MATCH[r]); lim = 1500
    elif hint.startswith("ref:"):
        cand = pd.concat([match("ref", k) for k in hint[4:].split("|")]); cand = cand[~cand.index.duplicated()]; lim = 350
    elif hint.startswith("name:"):
        cand = match("name", hint[5:]); lim = 1500
    elif hint == "tunnel":
        cand = seg[seg.is_tunnel == 1]; lim = 300
    else:
        cand = seg; lim = 300
    if cand.empty: cand, lim = seg, 300
    d = cand.distance(p)
    if d.min() <= lim:
        out.append((DATES[r], int(cand.loc[d.idxmin(), "seg_id"]), r, f"point {hint} {round(d.min())} m"))
    else:
        dropped.append((r, f"nearest {round(d.min())} m > {lim} m"))

lab = pd.DataFrame(out, columns=["event_date", "seg_id", "sheet_row", "how"]).drop_duplicates(["event_date", "seg_id"])
lab.to_csv("out/positive_labels.csv", index=False)
print(lab.groupby("sheet_row").agg(n=("seg_id", "size"), how=("how", "first")).to_string())
print("dropped:", dropped)
print("positives per event:", lab.event_date.value_counts().sort_index().to_dict(), "total", len(lab))
