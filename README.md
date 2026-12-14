# SafeRoute Tunis — Flood risk on the roads of Tunis and Ariana

**TER IDS EE02 (Part 3) — SUP'COM, AIM specialty, 2026**
Team: Aziz Karray · Bader Guesmi · Mahdi Fakhfakh · Mohamed Ali Elfilali · Yesmine Haddar

SafeRoute Tunis predicts which roads of Greater Tunis are most likely to flood during heavy rain, publishes the result in ArcGIS Online, and turns the daily rain forecast into a road alert with a route checker.

🌐 **Live alert page:** https://daliiiii-svg.github.io/SafeRoute-Tunis/

| ArcGIS Online product (SUP'COM login, SafeRoute Tunis group) | Link |
| --- | --- |
| Experience Builder app (4 pages in one) | https://experience.arcgis.com/experience/f39b40f8e44a4bf6a23edbf6fb4bddf4 |
| Dashboard | https://supcom.maps.arcgis.com/apps/dashboards/c294e35b375a47b79ff41835a8671c53 |
| Web map | https://supcom.maps.arcgis.com/apps/mapviewer/index.html?webmap=bd187b9a28d445a0a449e998dedba453 |
| Survey123 citizen report form | https://arcg.is/1miOXb0 |
| Presentation (Canva) | https://www.canva.com/d/BTTf4laa8JpdqOp |

---

## What was built

1. **Machine-learning model** — a flood-susceptibility score for each of the **10,590 road segments** of Tunis and Ariana, trained on **54 really flooded segments from 9 storms (2018–2026)**, built from 31 press reports.
2. **Web map** of the risk classes, together with the citizen reports.
3. **Dashboard** for civil protection and municipalities: 1,054 very-high-risk roads, a live report counter, and the 25 most exposed roads.
4. **Survey123 form** to report a flooded road from a phone (GPS, depth, passable or not, photo).
5. **Experience Builder app** and a **live alert page** (this repository's `index.html`). The page reads the Open-Meteo forecast, applies the rain rule and compares up to 3 routes.

## Results (leave-one-storm-out validation)

Each storm is hidden in turn: the model trains on the other 8 storms and is tested on the hidden one.

| Model | AUC (weighted) | Flooded roads found in the top 20 % |
| --- | --- | --- |
| **Logistic regression (chosen)** | **0.79** (0.82 mean per storm) | **54 %** |
| Random Forest | 0.75 | 43 % |
| XGBoost | 0.71 | 37 % |
| Hand-weighted risk score | 0.68 | 44 % |
| JRC river flood depth only | 0.43 | 6 % |

![Model comparison](docs/figures/fig_models.png)

**13 features per road:** elev_min, slope_mean, twi_max, sink_max, rel_height, dist_waterway, dist_water_body, dist_sea, built_pct, road_rank, is_tunnel, is_bridge, rp50_depth.
The strongest one is the road's lowest elevation, because low roads flood first.

![Coefficients](docs/figures/fig_coefs.png)

**Risk classes:**

| Class | Share of roads | Segments |
| --- | --- | --- |
| Very high | top 10 % | 1,054 |
| High | next 15 % | 1,589 |
| Medium | next 25 % | 2,647 |
| Low | remaining 50 % | 5,300 |

**Rain rule (daily alert):**

| Forecast rain | Roads flagged |
| --- | --- |
| Under 20 mm | None |
| 20–40 mm | Very high |
| 40–70 mm | Very high and high |
| Over 70 mm | Very high, high and medium |

At 60 mm, 2,643 roads are flagged.

**Hot spots (Getis-Ord Gi\*, 500 m hexagons):** there are 478 hot cells, and 53 of the 54 flooded roads fall inside them.

![Hot spots](docs/figures/fig_hotspots.png)

| Terrain | Labels |
| --- | --- |
| ![Terrain](docs/figures/fig_terrain.png) | ![Labels](docs/figures/fig_labels.png) |

## Repository structure

```
├── index.html                  Live alert page (GitHub Pages), Leaflet + Open-Meteo + OSRM
├── data/
│   ├── segments.geojson        10,590 roads with risk level / percentile (used by the page)
│   ├── hotspots.geojson        Hot-spot hexagons (used by the page)
│   ├── incidents/flood_incidents.csv   78 press-reported flood incidents with sources (the labels' origin)
│   └── raw/                    GADM level-1 boundaries, Open-Meteo history CSV, OSM licence note
├── ml/
│   ├── scripts/                Python pipeline
│   │   ├── 01_terrain.py       DEM mosaic, reprojection, flow accumulation, TWI, sinks (pysheds)
│   │   ├── 02_features.py      13 features per road segment
│   │   ├── incident_coords.py  Coordinates given to each press report
│   │   ├── 03_snap.py          Snap incidents to road segments → positive labels
│   │   ├── 04_weather.py       Open-Meteo history per storm (shows why rain is not a model input)
│   │   ├── 05_train.py         LR / RF / XGBoost, leave-one-storm-out, final model
│   │   ├── 06_predict.py       Scores, risk classes, rain-rule flags, exports
│   │   ├── 07_hotspots.py      Getis-Ord Gi* on 500 m hexagons
│   │   └── 08_figures.py       Figures in docs/figures
│   └── outputs/                model_comparison, loeo_results, logit_coefficients, feature_importance,
│                               positive_labels, predictions (CSV) and rain_lookup.json
├── gis/
│   ├── predictions/            SafeRoute_flood_predictions shapefile (layer published to ArcGIS Online)
│   ├── hotspots/               SafeRoute_flood_hotspots shapefile
│   └── rasters/                dem_utm.tif, flow_acc.tif (UTM 32N)
├── arcgis_pro/
│   ├── SafeRoute_Tunis.aprx    ArcGIS Pro project
│   ├── SafeRoute_Tunis.atbx    Project toolbox
│   ├── SafeRoute_Tunis_gdb.zip The project file geodatabase (unzip next to the .aprx)
│   └── road_segments/          Road network split into segments, exported from ArcGIS Pro
└── docs/
    ├── project_report.md       Full project report (data, method, products, limits)
    ├── speaker_scripts.md      Presentation split (5 speakers) and scripts
    ├── figures/                Figures used in the presentation
    ├── TER_IDS_EE02_brief.pdf  Assignment brief
    ├── SafeRoute_Tunis_initial_proposal.pdf
    └── SafeRoute_Avancement_Prototype.docx
```

## Large source data (not in the repo, over GitHub's size limits)

| Data | Where to get it | Put it in |
| --- | --- | --- |
| Copernicus GLO-30 DEM tiles N36E009, N36E010, N37E010 | https://registry.opendata.aws/copernicus-dem/ | `raw/` |
| OpenStreetMap Tunisia shapefiles (roads, waterways, water, buildings) | https://download.geofabrik.de/africa/tunisia.html | `raw/osm/` |
| JRC river flood hazard, 50-year return period | https://data.jrc.ec.europa.eu/collection/id-0054 | `raw/` |

## How to run the pipeline

Run from the ArcGIS Pro project folder, with raw inputs in `raw/`. Intermediate files go to `out/`.

```bash
pip install rasterio pysheds geopandas scikit-learn xgboost esda libpysal matplotlib
python ml/scripts/01_terrain.py raw out           # args: <raw folder> <output folder>
python ml/scripts/02_features.py raw out
python ml/scripts/incident_coords.py              # coordinates of the press-reported incidents
python ml/scripts/03_snap.py                      # incidents -> flooded road segments
python ml/scripts/04_weather.py                   # rain history per storm (diagnostic)
python ml/scripts/05_train.py                     # model comparison + final logistic regression
python ml/scripts/06_predict.py                   # scores, classes, rain-rule flags
python ml/scripts/07_hotspots.py                  # Getis-Ord Gi* hot spots
python ml/scripts/08_figures.py                   # figures (uses this repo's folders)
```

The live page needs no build step and no API key. To run it locally, serve the repository root (`python -m http.server`) and open `index.html`.

## Design choice: model offline, rain rule online

Flood susceptibility depends on terrain and the city, and those do not change. So the model runs once, offline, and its scores are stored. Only the rain changes, so every day the page reads the Open-Meteo forecast in the browser and applies the rain rule. No server is needed.

The rain thresholds are expert rules, not learned, for one reason: the historical rain data available misses the storms. For example, it shows about 10 mm on 28 Oct 2019, when 50–95 mm really fell.

## Limits

- Only 54 labelled flooded segments.
- The labels come from the press, which mostly covers major roads.
- The rain thresholds are expert rules.
- The model is retrained by hand after new storms.

Data: © OpenStreetMap contributors (ODbL), Copernicus GLO-30, Open-Meteo (CC BY 4.0), GADM, JRC.
