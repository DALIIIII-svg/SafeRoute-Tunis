import numpy as np, pandas as pd, geopandas as gpd, rasterio, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, LinearSegmentedColormap
from rasterio.mask import mask

import pathlib
R = pathlib.Path(__file__).resolve().parents[2]  # repo root
O = str(R) + "/"; F = str(R / "docs" / "figures") + "/"
import os; os.makedirs(F, exist_ok=True)
BG = "#0f3657"; INK = "#e8f1f8"; MUTED = "#9fb7cc"; ACC = "#8fd3f7"; RED = "#ff5a4e"; ORANGE = "#f28c28"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": MUTED,
                     "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})

area = gpd.read_file(O + "data/raw/gadm41_TUN_1.shp"); area = area[area.NAME_1.isin(["Tunis", "Ariana"])].dissolve().to_crs(32632)
segs = gpd.read_file(O + "gis/predictions/SafeRoute_flood_predictions.shp").to_crs(32632)
pos = pd.read_csv(O + "ml/outputs/positive_labels.csv")
flooded = segs[segs.seg_id.isin(pos.seg_id)]
xmin, ymin, xmax, ymax = area.total_bounds

def frame(ax):
    ax.set_xlim(xmin - 500, xmax + 500); ax.set_ylim(ymin - 500, ymax + 500)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel(""); [s.set_visible(False) for s in ax.spines.values()]
    area.boundary.plot(ax=ax, color=MUTED, lw=0.8)

# 1. Terrain: elevation hillshade + flow accumulation
def clip(path):
    with rasterio.open(path) as r:
        a, t = mask(r, area.geometry, crop=True, nodata=np.nan, filled=True)
        a = a[0].astype(float)
        ext = (t.c, t.c + t.a * a.shape[1], t.f + t.e * a.shape[0], t.f)
    return a, ext
dem, ext = clip(O + "gis/rasters/dem_utm.tif")
acc, ext2 = clip(O + "gis/rasters/flow_acc.tif")
fig, axs = plt.subplots(1, 2, figsize=(16, 8.2))
ls = LightSource(315, 40)
d = np.where(np.isnan(dem), np.nanmin(dem), dem)
hs = ls.shade(d, cmap=plt.cm.terrain, vert_exag=6, blend_mode="soft", vmin=-20, vmax=350)
hs[np.isnan(dem)] = (0, 0, 0, 0)
axs[0].imshow(hs, extent=ext); frame(axs[0])
axs[0].set_title("Elevation + hillshade (Copernicus GLO-30)", fontsize=17, pad=10)
la = np.log10(acc + 1)
cm = LinearSegmentedColormap.from_list("w", [BG, "#1d5c8c", ACC, "#ffffff"])
axs[1].imshow(la, extent=ext2, cmap=cm, vmin=0.3, vmax=4.5); frame(axs[1])
axs[1].set_title("Flow accumulation (where water converges)", fontsize=17, pad=10)
plt.tight_layout(); plt.savefig(F + "fig_terrain.png", dpi=110); plt.close()

# 2. Labels map
fig, ax = plt.subplots(figsize=(11, 9))
segs.plot(ax=ax, color="#5d7f9c", lw=0.4)
flooded.plot(ax=ax, color=RED, lw=3.2)
frame(ax)
ax.set_title("54 road segments really flooded (9 storms, 2018–2026)", fontsize=18, pad=10)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], color="#5d7f9c", lw=2, label="Road network (10,590 segments)"),
                   Line2D([], [], color=RED, lw=4, label="Flooded segment (from press reports)")],
          loc="lower left", frameon=False, fontsize=13, labelcolor=INK)
plt.tight_layout(); plt.savefig(F + "fig_labels.png", dpi=110); plt.close()

# 3. Model comparison (two small multiples, one scale each)
mc = pd.read_csv(O + "ml/outputs/model_comparison.csv")
mc["model"] = ["Logistic regression", "Random Forest", "XGBoost", "Hand-weighted risk score", "River flood map only"]
fig, axs = plt.subplots(1, 2, figsize=(16, 6.2), sharey=True)
y = np.arange(len(mc))[::-1]
for ax, col, title, ref in [(axs[0], "AUC (weighted)", "AUC on unseen storms", 0.5),
                            (axs[1], "Recall top 20%", "Flooded roads found in the top 20 %", None)]:
    vals = mc[col].values
    colors = [ACC if i == 0 else "#4f7ea6" for i in range(len(mc))]
    ax.barh(y, vals, color=colors, height=0.62)
    for yi, v in zip(y, vals):
        ax.text(v + 0.015, yi, f"{v:.2f}" if ref else f"{v*100:.0f} %", va="center", fontsize=14, color=INK)
    if ref: ax.axvline(ref, color=MUTED, ls="--", lw=1); ax.text(ref, -0.9, "random = 0.5", color=MUTED, fontsize=11, ha="center")
    ax.set_xlim(0, 1); ax.set_title(title, fontsize=17, pad=10)
    ax.set_yticks(y); ax.set_yticklabels(mc.model, fontsize=14, color=INK)
    ax.tick_params(axis="x", labelsize=11); ax.grid(axis="x", color="#2b5476", lw=0.6); ax.set_axisbelow(True)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
plt.suptitle("Leave-one-storm-out evaluation (train on 8 storms, test on the 9th)", fontsize=14, color=MUTED, y=0.035)
plt.tight_layout(rect=(0, 0.09, 1, 1)); plt.savefig(F + "fig_models.png", dpi=110); plt.close()

# 4. Coefficients
co = pd.read_csv(O + "ml/outputs/logit_coefficients.csv").rename(columns={"Unnamed: 0": "f", "0": "c"})
nice = {"elev_min": "Lowest elevation", "is_bridge": "Is a bridge", "rp50_depth": "River flood depth (JRC)",
        "road_rank": "Road importance", "rel_height": "Height vs 1 km surroundings", "dist_sea": "Distance to sea",
        "slope_mean": "Mean slope", "sink_max": "Depression depth", "twi_max": "Wetness index (TWI)",
        "dist_waterway": "Distance to oued", "is_tunnel": "Is a tunnel", "built_pct": "Built-up %",
        "dist_water_body": "Distance to lake / sebkha"}
co["n"] = co.f.map(nice); co = co.reindex(co.c.abs().sort_values().index)
fig, ax = plt.subplots(figsize=(12, 8))
ax.barh(co.n, co.c, color=[RED if v > 0 else ACC for v in co.c], height=0.62)
for i, v in enumerate(co.c):
    ax.text(v + (0.08 if v > 0 else -0.08), i, f"{v:+.2f}", va="center", ha="left" if v > 0 else "right", fontsize=12, color=INK)
ax.axvline(0, color=MUTED, lw=1); ax.set_xlim(-5.2, 2)
ax.tick_params(axis="y", labelsize=13, colors=INK); ax.tick_params(axis="x", labelsize=11)
for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
ax.set_title("What the model learned (standardised coefficients)", fontsize=17, pad=10)
ax.text(-5.1, -1.3, "← lowers flood risk", color=ACC, fontsize=13); ax.text(0.15, -1.3, "raises flood risk →", color=RED, fontsize=13)
ax.set_ylim(-1.8, len(co) - 0.4)
plt.tight_layout(); plt.savefig(F + "fig_coefs.png", dpi=110); plt.close()

# 5. Hot spots
hx = gpd.read_file(O + "gis/hotspots/SafeRoute_flood_hotspots.shp").to_crs(32632)
print(hx.hotspot.value_counts())
cmap = {"Hot spot 99%": "#b30000", "Hot spot 95%": "#e34a33", "Hot spot 90%": "#fc8d59",
        "Cold spot 99%": "#2c7bb6", "Cold spot 95%": "#5fa2d0", "Cold spot 90%": "#9ccbe8",
        "Not significant": "#3a5c7a"}
fig, ax = plt.subplots(figsize=(11, 9))
hx["col"] = hx.hotspot.map(cmap).fillna("#3a5c7a")
hx.plot(ax=ax, color=hx.col, edgecolor=BG, lw=0.4)
flooded.plot(ax=ax, color="#ffffff", lw=2.6)
frame(ax)
from matplotlib.patches import Patch
h = [Patch(color=cmap[k], label=k) for k in ["Hot spot 99%", "Hot spot 95%", "Hot spot 90%", "Not significant", "Cold spot 99%"]]
h.append(Line2D([], [], color="white", lw=3, label="Really flooded segment"))
ax.legend(handles=h, loc="lower left", frameon=False, fontsize=12, labelcolor=INK)
ax.set_title("Getis-Ord Gi* hot spots of predicted risk (500 m hexagons)", fontsize=17, pad=10)
plt.tight_layout(); plt.savefig(F + "fig_hotspots.png", dpi=110); plt.close()
print("ok")
