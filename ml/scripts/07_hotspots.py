"""Hot spot analysis (Getis-Ord Gi*) of predicted flood susceptibility.
Grid: 500 m hexagons over Tunis + Ariana; value = mean susceptibility percentile of the road segments in the hexagon.
Neighbours: hexagons within 1.5 km. Output classes like ArcGIS 'Hot Spot Analysis': Hot/Cold spot 99/95/90 %.
"""
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Polygon
from libpysal.weights import DistanceBand
from esda.getisord import G_Local

seg = gpd.read_file("out/SafeRoute_flood_predictions.gpkg").to_crs(32632)
study = gpd.read_file("out/study_area.gpkg").to_crs(32632)
xmin, ymin, xmax, ymax = study.total_bounds
r = 500 / np.sqrt(3)                     # hexagon "radius" for 500 m flat-to-flat width
w, h = 1.5 * r, np.sqrt(3) * r
hexes = []
for i, x in enumerate(np.arange(xmin, xmax + w, w)):
    for y in np.arange(ymin - (h / 2 if i % 2 else 0), ymax + h, h):
        hexes.append(Polygon([(x + r * np.cos(a), y + r * np.sin(a)) for a in np.radians(np.arange(0, 360, 60))]))
grid = gpd.GeoDataFrame(geometry=hexes, crs=32632)
grid = grid[grid.intersects(study.union_all())].reset_index(drop=True)

mid = gpd.GeoDataFrame(seg[["susc_pct", "observed"]], geometry=seg.geometry.interpolate(0.5, normalized=True), crs=32632)
j = gpd.sjoin(mid, grid, predicate="within")
agg = j.groupby("index_right").agg(mean_pct=("susc_pct", "mean"), n_seg=("susc_pct", "size"), n_obs=("observed", "sum"))
grid = grid.join(agg, how="inner").reset_index(drop=True)
grid = grid[grid.n_seg >= 2].reset_index(drop=True)          # ignore cells with a single segment

wts = DistanceBand.from_dataframe(grid.set_geometry(grid.centroid), threshold=1500, binary=True, silence_warnings=True)
g = G_Local(grid.mean_pct.values, wts, star=True, permutations=999, seed=42)
grid["gi_z"] = g.Zs.round(2)
grid["gi_p"] = g.p_sim
def cls(z, p):
    for lvl, a in ((99, 0.01), (95, 0.05), (90, 0.10)):
        if p <= a: return f"{'Hot' if z > 0 else 'Cold'} spot {lvl}%"
    return "Not significant"
grid["hotspot"] = [cls(z, p) for z, p in zip(grid.gi_z, grid.gi_p)]
grid["mean_pct"] = grid.mean_pct.round(1)
grid.to_crs(4326).to_file("out/hotspots/SafeRoute_flood_hotspots.shp") if __import__("os").makedirs("out/hotspots", exist_ok=True) is None else None
print(len(grid), "hexagons"); print(grid.hotspot.value_counts().to_string())
print("observed flooded segments in hot-spot cells:", int(grid[grid.hotspot.str.startswith("Hot")].n_obs.sum()), "of", int(grid.n_obs.sum()))
