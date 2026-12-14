"""SafeRoute Tunis - static (terrain + context) features for every road segment.
Output: out/segment_features.gpkg and out/segment_features.csv (one row per seg_id)
"""
import sys, numpy as np, pandas as pd, geopandas as gpd, rasterio
from shapely.geometry import MultiLineString

UP = sys.argv[1]; OUT = sys.argv[2]
DST = "EPSG:32632"

seg = gpd.read_file(f"{UP}/road_segments.shp").to_crs(DST)
seg = seg[["seg_id", "osm_id", "name", "fclass", "bridge", "tunnel", "layer", "risk_score", "Status", "geometry"]].copy()
seg["length_m"] = seg.length

# ---- 1. Terrain statistics sampled every 10 m along each segment ----
def sample_points(geom, step=10.0):
    lines = geom.geoms if isinstance(geom, MultiLineString) else [geom]
    pts = []
    for ln in lines:
        n = max(int(ln.length // step), 1)
        pts += [ln.interpolate(d) for d in np.linspace(0, ln.length, n + 1)]
    return [(p.x, p.y) for p in pts]

pts = [sample_points(g) for g in seg.geometry]
idx = np.repeat(np.arange(len(seg)), [len(p) for p in pts])
xy = [c for p in pts for c in p]

def sample(name):
    with rasterio.open(f"{OUT}/{name}.tif") as r:
        v = np.array([a[0] for a in r.sample(xy)], dtype="float64")
        v[v == r.nodata] = np.nan
    return pd.Series(v).groupby(idx)

e = sample("dem_utm");      seg["elev_min"] = e.min().values; seg["elev_mean"] = e.mean().values
s = sample("slope_deg");    seg["slope_mean"] = s.mean().values
a = sample("flow_acc");     seg["flow_acc_log"] = np.log1p(a.max().values)
t = sample("twi");          seg["twi_max"] = t.max().values; seg["twi_mean"] = t.mean().values
k = sample("sink_depth");   seg["sink_max"] = k.max().values

# Relative height: segment's lowest point vs the lowest ground within 500 m (low spots collect water)
with rasterio.open(f"{OUT}/dem_utm.tif") as r:
    dem = r.read(1).astype("float64"); dem[dem == r.nodata] = np.nan
    from scipy.ndimage import minimum_filter
    loc_min = minimum_filter(np.where(np.isnan(dem), 9999, dem), size=33)  # 33 px ~ 1 km window
    rows, cols = rasterio.transform.rowcol(r.transform, [p[0] for p in xy], [p[1] for p in xy])
    lm = pd.Series(loc_min[np.clip(rows, 0, dem.shape[0]-1), np.clip(cols, 0, dem.shape[1]-1)]).groupby(idx).min().values
seg["rel_height"] = seg["elev_min"] - lm

# ---- 2. Distances to water ----
mid = seg.geometry.interpolate(0.5, normalized=True)
mid = gpd.GeoDataFrame(seg[["seg_id"]], geometry=mid, crs=DST)
study = gpd.read_file(f"{OUT}/study_area.gpkg")
box = study.buffer(10000).total_bounds

ww = gpd.read_file(f"{UP}/raw/osm/gis_osm_waterways_free_1.shp", bbox=tuple(gpd.GeoSeries.from_xy([box[0], box[2]], [box[1], box[3]], crs=DST).to_crs(4326).total_bounds)).to_crs(DST)
wa = gpd.read_file(f"{UP}/raw/osm/gis_osm_water_a_free_1.shp", bbox=tuple(gpd.GeoSeries.from_xy([box[0], box[2]], [box[1], box[3]], crs=DST).to_crs(4326).total_bounds)).to_crs(DST)
print("waterways", ww.fclass.value_counts().to_dict()); print("water areas", wa.fclass.value_counts().to_dict())

def nearest_dist(points, layer):
    j = gpd.sjoin_nearest(points, layer[["geometry"]], how="left", distance_col="d")
    return j.groupby(level=0)["d"].min().reindex(points.index).values

seg["dist_waterway"] = nearest_dist(mid, ww)
seg["dist_water_body"] = nearest_dist(mid, wa)  # lakes, Lac de Tunis, sebkhas, wetlands, reservoirs

# Sea: everything outside the Tunisia land polygon
adm = gpd.read_file(f"{UP}/raw/gadm41_TUN_1.shp").to_crs(DST)
land = adm.union_all()
coast = gpd.GeoDataFrame(geometry=[land.boundary], crs=DST).clip(study.buffer(30000))
seg["dist_sea"] = nearest_dist(mid, coast.explode(index_parts=False))

# ---- 3. Built-up share within 100 m (impervious surface proxy) ----
bld = gpd.read_file(f"{UP}/raw/osm/gis_osm_buildings_a_free_1.shp",
                    bbox=tuple(study.buffer(1000).to_crs(4326).total_bounds)).to_crs(DST)[["geometry"]]
buf = gpd.GeoDataFrame(seg[["seg_id"]], geometry=seg.buffer(100), crs=DST)
inter = gpd.overlay(buf, bld, how="intersection", keep_geom_type=True)
built = inter.assign(a=inter.area).groupby("seg_id")["a"].sum()
seg["built_pct"] = (seg.seg_id.map(built).fillna(0) / buf.area.values * 100).clip(0, 100)

# ---- 4. Road attributes ----
seg["is_tunnel"] = (seg.tunnel == "T").astype(int)
seg["is_bridge"] = (seg.bridge == "T").astype(int)
road_rank = {"motorway": 5, "motorway_link": 5, "trunk": 4, "trunk_link": 4, "primary": 3, "primary_link": 3,
             "secondary": 2, "secondary_link": 2, "tertiary": 1, "tertiary_link": 1}
seg["road_rank"] = seg.fclass.map(road_rank).fillna(0).astype(int)
seg["inside_study"] = mid.within(study.union_all()).astype(int)

seg.to_file(f"{OUT}/segment_features.gpkg")
seg.drop(columns="geometry").to_csv(f"{OUT}/segment_features.csv", index=False)
cols = ["elev_min", "slope_mean", "flow_acc_log", "twi_max", "sink_max", "rel_height", "dist_waterway",
        "dist_water_body", "dist_sea", "built_pct", "road_rank", "is_tunnel", "is_bridge", "length_m"]
print(seg[cols].describe().T[["mean", "min", "50%", "max"]].round(2))
print("NaN per column:", seg[cols].isna().sum()[lambda x: x > 0].to_dict())
