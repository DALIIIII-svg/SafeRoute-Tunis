"""Prediction layer + rain scenarios for ArcGIS Online and the web page.
susc_pct   : segment's susceptibility percentile (0-100, 100 = most flood-prone road)
susc_class : Very high (top 10 %), High (10-25 %), Medium (25-50 %), Low
Scenario rule (rain in 24 h at the nearest weather point):
  < 20 mm  -> no road flagged      20-40 mm -> Very high flagged
  40-70 mm -> Very high + High      > 70 mm -> Very high + High + Medium
"""
import pandas as pd, geopandas as gpd, numpy as np, json

seg = gpd.read_file("out/segment_features_rp50.gpkg")
seg["susc_pct"] = (seg.p_flood.rank(pct=True) * 100).round(1)
seg["susc_class"] = pd.cut(seg.susc_pct, [-1, 50, 75, 90, 101], labels=["Low", "Medium", "High", "Very high"]).astype(str)
LEVEL = {"Low": 0, "Medium": 1, "High": 2, "Very high": 3}
seg["susc_level"] = seg.susc_class.map(LEVEL)

SCEN = [(0, 20, 4), (20, 40, 3), (40, 70, 2), (70, 9999, 1)]   # (min mm, max mm, lowest level flagged)
def status(level, rain):
    for lo, hi, need in SCEN:
        if lo <= rain < hi:
            return "Flood risk" if level >= need else "OK"
for mm in (30, 60, 100):
    seg[f"st_{mm}mm"] = [status(l, mm) for l in seg.susc_level]

# nearest weather point (for the live page)
wg = gpd.read_file("raw/SafeRoute_Tunis_Ariana_Flood_Roads.gpkg", layer="weather_grid").to_crs(seg.crs)
mid = gpd.GeoDataFrame(seg[["seg_id"]], geometry=seg.geometry.interpolate(0.5, normalized=True), crs=seg.crs)
seg["grid_id"] = gpd.sjoin_nearest(mid, wg[["grid_id", "geometry"]], how="left").groupby(level=0).grid_id.first().values

lab = pd.read_csv("out/positive_labels.csv")
seg["observed"] = seg.seg_id.isin(lab.seg_id).astype(int)

keep = ["seg_id", "name", "fclass", "susc_pct", "susc_class", "susc_level", "st_30mm", "st_60mm", "st_100mm",
        "grid_id", "observed", "elev_min", "dist_sea", "dist_water_body", "risk_score", "Status", "geometry"]
out = seg[keep].rename(columns={"Status": "old_status", "risk_score": "old_score"})
out.to_file("out/SafeRoute_flood_predictions.gpkg", layer="predictions")
out.to_crs(4326).to_file("out/shp/SafeRoute_flood_predictions.shp") if __import__("os").makedirs("out/shp", exist_ok=True) is None else None
out.drop(columns="geometry").to_csv("out/predictions.csv", index=False)

lookup = {"rule": [{"min_mm": lo, "max_mm": hi, "min_level": need} for lo, hi, need in SCEN],
          "levels": LEVEL,
          "segments": {int(r.seg_id): [int(r.susc_level), r.grid_id, round(float(r.susc_pct), 1)] for r in seg.itertuples()}}
json.dump(lookup, open("out/rain_lookup.json", "w"), ensure_ascii=False, separators=(",", ":"))

print(out.susc_class.value_counts().to_dict())
for mm in (30, 60, 100): print(mm, "mm ->", (out[f"st_{mm}mm"] == "Flood risk").sum(), "segments flagged")
print("observed flooded segments by class:", out[out.observed == 1].susc_class.value_counts().to_dict())
print("agreement with old Status (High risk vs Very high/High):",
      pd.crosstab(out.old_status, out.susc_class).to_string())
