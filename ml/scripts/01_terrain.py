"""SafeRoute Tunis - Phase 2 in Python: terrain rasters from Copernicus GLO-30.
Outputs (UTM 32N, 30 m) in out/: dem_utm, dem_fill, flow_acc, slope_deg, twi, sink_depth, study_area.gpkg
"""
import sys, numpy as np, geopandas as gpd, rasterio
if not hasattr(np, "in1d"): np.in1d = np.isin
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.mask import mask
from pysheds.grid import Grid
from pysheds.sview import Raster, ViewFinder

RAW = sys.argv[1]  # folder with raw inputs
OUT = sys.argv[2]
DST = "EPSG:32632"

# Study area: Tunis + Ariana governorates (GADM level 1)
adm = gpd.read_file(f"{RAW}/raw/gadm41_TUN_1.shp")
study = adm[adm.NAME_1.isin(["Tunis", "Ariana"])].to_crs(DST)
study = gpd.GeoDataFrame(geometry=[study.union_all()], crs=DST)
study.to_file(f"{OUT}/study_area.gpkg")
margin = study.buffer(3000)  # keep 3 km of margin so upstream flow is counted

# Reproject DEM to UTM 32N at 30 m, then clip to the margin area
import glob
from rasterio.merge import merge
tiles = sorted(glob.glob(f"{RAW}/raw/Copernicus_DSM_COG_10_*_DEM.tif"))
print("tiles:", [t.split("/")[-1] for t in tiles])
srcs = [rasterio.open(t) for t in tiles]
mos, mtr = merge(srcs)
mprof = srcs[0].profile.copy(); mprof.update(height=mos.shape[1], width=mos.shape[2], transform=mtr, driver="GTiff")
for x in ("blockxsize", "blockysize", "tiled", "compress", "interleave"): mprof.pop(x, None)
with rasterio.open(f"{OUT}/dem_mosaic_wgs84.tif", "w", **mprof) as d:
    d.write(mos)
src_path = f"{OUT}/dem_mosaic_wgs84.tif"
with rasterio.open(src_path) as src:
    tr, w, h = calculate_default_transform(src.crs, DST, src.width, src.height, *src.bounds, resolution=30)
    prof = src.profile.copy()
    prof.update(crs=DST, transform=tr, width=w, height=h, dtype="float32", nodata=-9999, driver="GTiff", compress="deflate", tiled=False)
    prof.pop("blockxsize", None); prof.pop("blockysize", None)
    arr = np.full((h, w), -9999, "float32")
    reproject(rasterio.band(src, 1), arr, src_transform=src.transform, src_crs=src.crs,
              dst_transform=tr, dst_crs=DST, resampling=Resampling.bilinear, dst_nodata=-9999)
with rasterio.open(f"{OUT}/dem_full_utm.tif", "w", **prof) as d:
    d.write(arr, 1)
with rasterio.open(f"{OUT}/dem_full_utm.tif") as d:
    dem, ctr = mask(d, margin.geometry, crop=True, nodata=-9999)
    prof = d.profile.copy()
dem = dem[0]
prof.update(height=dem.shape[0], width=dem.shape[1], transform=ctr)

def save(name, a):
    p = prof.copy(); p.update(dtype="float32")
    with rasterio.open(f"{OUT}/{name}.tif", "w", **p) as d:
        d.write(a.astype("float32"), 1)

save("dem_utm", dem)
valid = dem != -9999

# Hydrology with pysheds: fill pits + depressions, resolve flats, D8 flow direction, accumulation
grid = Grid.from_raster(f"{OUT}/dem_utm.tif")
r = grid.read_raster(f"{OUT}/dem_utm.tif")
pit = grid.fill_pits(r)
filled = grid.fill_depressions(pit)
flat = grid.resolve_flats(filled)
fdir = grid.flowdir(flat)
acc = grid.accumulation(fdir)
filled_a = np.asarray(filled, dtype="float32")
acc_a = np.asarray(acc, dtype="float32")
filled_a[~valid] = -9999; acc_a[~valid] = -9999
save("dem_fill", filled_a)
save("flow_acc", acc_a)

# Slope (degrees) from the original DEM
z = np.where(valid, dem, np.nan)
gy, gx = np.gradient(z, 30.0)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
slope = np.where(np.isnan(slope), -9999, slope)
save("slope_deg", slope)

# TWI = ln(a / tan(b)), a = specific catchment area, slope floored at 0.5 deg
s = np.clip(np.where(valid, slope, 0.5), 0.5, None)
twi = np.log((np.where(valid, acc_a, 0) + 1) * 30 / np.tan(np.radians(s)))
twi[~valid] = -9999
save("twi", twi)

# Sink depth: how deep water can pond = filled DEM - original DEM
sink = np.where(valid, filled_a - dem, -9999)
save("sink_depth", sink)

print("shape", dem.shape, "elev", np.nanmin(z), np.nanmax(z))
print("acc max", acc_a[valid].max(), "twi range", twi[valid].min(), twi[valid].max())
print("sink>0.5m pixels", int((sink[valid] > 0.5).sum()), "max sink", sink[valid].max())
