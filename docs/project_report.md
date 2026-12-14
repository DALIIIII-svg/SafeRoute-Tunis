# SafeRoute Tunis — Project report

SafeRoute Tunis team — SUP'COM, TER IDS EE02, December 2026

## Summary

SafeRoute Tunis is finished and online: every one of the 10,590 road segments of Tunis and Ariana has a flood-risk score learned from real past floods, and that risk is published in ArcGIS Online and on a live alert page. The model is a logistic regression that scores AUC 0.79 on storms it never saw during training.

What exists today:

- **A risk model** (Python, scikit-learn) trained on 54 road segments that really flooded during 9 storms between 2018 and 2026.
- **A web map** in ArcGIS Online with every road coloured by risk class, plus the citizen reports.
- **A dashboard** for civil protection and municipalities.
- **A Survey123 form** so anyone can report a flooded road from a phone.
- **An Experience Builder app** that groups everything in one place.
- **A live alert page** on GitHub that reads tomorrow's rain forecast and flags the roads at risk, with a route checker.
- **A hot-spot analysis**: 53 of the 54 real flooded roads fall inside the statistically significant hot zones.
- **The final presentation** in Canva (22 slides, about 15 minutes, with speaker notes) for the 20-minute slot, including 5 minutes of live demo.

All ArcGIS Online items live in Yesmine's account (supcom12) and are shared with the **SafeRoute Tunis** group, so every team member can open them with their own SUP'COM login.

## Links and access

Sign in at supcom.maps.arcgis.com with your own SUP'COM account first; the ArcGIS items are shared with the SafeRoute Tunis group. You can view them but not edit them (only the owner account can).

| What | Who can see it | Link |
| --- | --- | --- |
| Experience Builder app (start here: 4 pages in one) | Group | [Open the app](https://experience.arcgis.com/experience/f39b40f8e44a4bf6a23edbf6fb4bddf4) |
| Dashboard | Group | [Open the dashboard](https://supcom.maps.arcgis.com/apps/dashboards/c294e35b375a47b79ff41835a8671c53) |
| Web map “Carte du risque d'inondation des routes” | Group | [Open in Map Viewer](https://supcom.maps.arcgis.com/apps/mapviewer/index.html?webmap=bd187b9a28d445a0a449e998dedba453) |
| Survey123 form | Group + SUP'COM organisation | [Open the form](https://arcg.is/1miOXb0) |
| Group with all items | Group members | [SafeRoute Tunis group](https://supcom.maps.arcgis.com/home/group.html?id=7172bffdd5944e48a56e4650f8169b8a#content) |
| Live alert page | Public | [daliiiii-svg.github.io/SafeRoute-Tunis](https://daliiiii-svg.github.io/SafeRoute-Tunis/) |
| Code of the live page | Public | [GitHub repository](https://github.com/DALIIIII-svg/SafeRoute-Tunis) |
| Final presentation | Shared on request | [Canva deck](https://www.canva.com/d/BTTf4laa8JpdqOp) |

The teacher is not in the group yet: before the defense, either add the teacher to the group or share the app, dashboard and web map with the whole organisation.

## Data used

All data is open; the most valuable part is the list of real flooded roads, built from the team's incidents spreadsheet.

| Data | Source | Used for |
| --- | --- | --- |
| Road network, 10,590 segments | OpenStreetMap, exported in ArcGIS Pro (EPSG:32632) | The units we score |
| Elevation, 30 m | Copernicus GLO-30 DEM, tiles N36E009, N36E010, N37E010 | Slope, flow accumulation, wetness index, depressions |
| Oueds, lakes, sebkhas, buildings | OpenStreetMap | Distances to water, built-up share |
| River flood depth | JRC flood hazard map, 50-year return period | One feature, also tested alone as a baseline |
| Boundaries | GADM level 1 (Tunis + Ariana) | Study area, distance to the sea |
| Past flooded roads | 31 press reports, 2018–2026 (team incidents sheet, with coordinates added) | Training labels: 54 segments, 9 storms |
| Rainfall | Open-Meteo: ERA5 history + 3-day forecast | The rain rule on the live page |

How the labels were built: each report was given coordinates (Google Maps), then snapped to the matching road segments. A report about a whole road section (for example “RN8 between A and B”) marks every segment of that road between the two points. Five reports were left out because they were in the port, on a private street, or only implied flooding. The biggest storm, 28 October 2019, gives 39 of the 54 flooded segments.

## Machine-learning pipeline

The model learns **where** floods happen from the terrain and the city; the rain forecast decides **when** to raise the alert. Seven Python scripts run in order.

1. **Terrain (`01_terrain.py`)**: merges the 3 DEM tiles, reprojects to UTM 32N at 30 m, then computes with pysheds: filled DEM, flow direction, flow accumulation, slope, topographic wetness index (TWI) and depression (sink) depth.
2. **Road profiles (`02_features.py`)**: samples the rasters every 10 m along each road and computes 16 features. Three near-duplicates (correlation above 0.9) were dropped, leaving 13: lowest elevation, mean slope, max TWI, max sink depth, height relative to the lowest point within 1 km, distance to oued, to lake or sebkha, to the sea, built-up share within 100 m, road importance, tunnel, bridge, JRC river flood depth.
3. **Labels (`03_snap.py`)**: snaps the reports to roads (see Data used). Unreported roads within 300 m of a flooded one are left out of the “not flooded” examples, because they may have flooded unnoticed.
4. **Rain (`04_weather.py`)**: joins historical rain to each storm. This showed that ERA5 rain is unreliable for storms (about 10 mm on 28 Oct 2019, when 50–95 mm really fell), so rain is **not** a model feature.
5. **Training and evaluation (`05_train.py`)**: compares 3 models and 2 baselines with leave-one-storm-out: hide one storm, train on the other 8, check whether the hidden storm's flooded roads rank high, repeat for each storm.
6. **Predictions (`06_predict.py`)**: scores all roads, converts the score to a percentile and a class, and adds the rain rule.
7. **Hot spots (`07_hotspots.py`)**: Getis-Ord Gi\* on 500 m hexagons of predicted risk (distance band 1,500 m, 999 permutations).

### Model results (leave-one-storm-out)

| Model | AUC on unseen storms | Flooded roads found in the top 20 % |
| --- | --- | --- |
| **Logistic regression (chosen)** | **0.79** | **54 %** |
| Random Forest | 0.75 | 43 % |
| XGBoost | 0.71 | 37 % |
| Hand-weighted risk score | 0.68 | 44 % |
| JRC river flood map only | 0.43 | 6 % |

Why logistic regression: with only 54 positive examples, Random Forest and XGBoost overfit, while the simple model generalises to new storms and can be explained. The strongest factor by far is the **lowest elevation** of the road (low roads flood). Bridges flood less. The river flood map barely helps, because Tunis floods come from rain that cannot drain, not from rivers. Road importance has a positive weight, partly because big roads are reported more often in the press.

### From score to alert

| Risk class | Share of roads | Roads | Flagged from |
| --- | --- | --- | --- |
| Very high | top 10 % | 1,054 | 20 mm of rain |
| High | next 15 % | 1,589 | 40 mm |
| Medium | next 25 % | 2,647 | 70 mm |
| Low | the rest | 5,300 | never |

Below 20 mm nothing is flagged. At 30 mm 1,054 roads are flagged, at 60 mm 2,643, at 100 mm 5,290. The thresholds are expert rules, not learned.

### Hot spots

The Gi\* analysis finds 478 significant hot hexagons (391 at 99 %, 55 at 95 %, 32 at 90 % confidence) and 404 cold ones. **53 of the 54 real flooded roads fall inside hot spots**, which confirms that the risk map matches reality.

## ArcGIS Online products

Five ArcGIS Online products show the predictions and collect reports; all are in Yesmine's account and shared with the group.

- **Hosted layer `SafeRoute_flood_predictions`**: the 10,590 roads with their risk percentile (`susc_pct`), class (`susc_class`), flags at 30, 60 and 100 mm (`st_30mm`, `st_60mm`, `st_100mm`) and whether they flooded in the past (`observed`). Exported as a shapefile from Python and published from ArcGIS Pro (Share as Web Layer).
- **Web map “SafeRoute Tunis – Carte du risque d'inondation des routes”**: roads styled by class (very high dark red, high orange, medium yellow, low grey), a pop-up with 10 fields, the citizen-reports layer on top, initial view on Tunis.
- **Dashboard**: the map, an indicator “Routes à risque très élevé” (1,054), an indicator “Signalements citoyens” (live count from Survey123), a list of the 25 most exposed roads (click zooms the map), and a second tab that embeds the live alert page.
- **Survey123 form “SafeRoute Tunis – Signalements citoyens”**: location (defaults to the phone's GPS position; the user can tap any place in Tunis or Ariana or search an address), a question saying which of the two was used, what is happening, estimated water depth, whether cars can pass, a photo, date and time, and a comment. Reports appear at once on the web map and in the dashboard.
- **Experience Builder app**: four pages in one menu — Carte du risque, Tableau de bord, Alerte en direct (the GitHub page embedded), Signaler une inondation (the Survey123 form).

ArcGIS Notebooks are disabled on the student accounts, so the Python work ran outside ArcGIS Online and only the results were published.

## Live alert page and route checker

The live page turns the rain forecast into a list of roads at risk, in the browser, with no server; it is a single `index.html` with two data files, hosted on GitHub Pages.

- **Rain**: reads the Open-Meteo forecast for today, tomorrow and the day after at four points (Tunis, Ariana, Manouba, Ben Arous); each road uses its nearest point. A **Simuler** button with a 0–150 mm slider shows any scenario (at 60 mm, 2,643 roads are flagged).
- **Map**: Leaflet + OpenStreetMap; roads coloured only when the rain rule flags them; past flooded roads in purple; a key, a counter and the 10 most exposed roads.
- **Hot spots**: a checkbox shows the 478 hot hexagons.
- **Vérifier un trajet**: click a start and an end; the free OSRM router returns up to 3 routes; the page counts the flagged roads within 20 m of each route and recommends the one with the lowest weighted risk (very high ×3, high ×2, medium ×1), then the fastest. Each route shows how many roads of each level it crosses.
- **Reports**: a demo report button (kept in the browser) and a link to the real Survey123 form.

Files: `index.html`, `data/segments.geojson` (the 10,590 roads with level and percentile, 2 MB), `data/hotspots.geojson` (the hot cells), `README.md`.

## Architecture and how updates work

The risk is computed once, offline; only the alert changes every day, because only the rain changes.

```
Sources (OSM, Copernicus DEM, JRC, Open-Meteo, press reports)
        │
        ▼
Python pipeline (ml/scripts 01→07): terrain → 13 features → labels → model → predictions → hot spots
        │
        ▼
ArcGIS Pro (SafeRoute_Tunis.aprx) ──publish──► ArcGIS Online hosted layer
                                                   │      ▲
                                                   │      └── Survey123 citizen reports
                                                   ▼
                     Web map · Dashboard · Experience Builder app
                                                   │
Live alert page (GitHub Pages, index.html) ◄── Open-Meteo forecast read daily in the browser
```

Road susceptibility depends on terrain and the city, which do not change, so the Python model runs once and its results are published to ArcGIS Online through ArcGIS Pro. Every day, the live alert page reads the Open-Meteo forecast in the visitor's browser and applies the rain rule to the stored risk classes; no server is needed. Survey123 reports reach the web map and the dashboard in real time. The model must be retrained by hand when new flood reports arrive.

## First plan vs. delivered, limits, next steps

The main goal of the first proposal (machine-learning flood risk per road, shown in ArcGIS Online) is delivered; three methods changed and two features were dropped.

|  | Item | Reason |
| --- | --- | --- |
| Kept | Risk per road, Survey123, web map, dashboard, Experience Builder, hot spots | — |
| Changed | Logistic regression instead of Random Forest | It scores better on unseen storms (0.79 vs 0.75) |
| Changed | Rain applied as a rule, not a model feature | Historical rain data misses storms |
| Changed | OSRM route check instead of Network Analyst | Network Analyst needs credits; OSRM is free |
| Dropped | Congestion prediction | No traffic data available for Tunis |
| Dropped | Affected hospitals and schools | Not done in time; future work |

**Limits to state honestly**

- Only 54 labelled flooded segments: a good first version, not a precise forecaster.
- Labels come from the press, which mostly covers major roads.
- The 20 / 40 / 70 mm thresholds are expert rules.
- The model is retrained by hand; only the daily alert updates itself.

**Next steps**

- Official civil-protection flood records and rain-gauge data.
- Retrain with the Survey123 reports after each storm.
- Hospitals and schools near very-high-risk roads.
- Extend to the rest of Greater Tunis and other cities.

## Files, presentation and demo

Everything is in this repository — see the main `README.md` for the full folder map (`ml/`, `gis/`, `arcgis_pro/`, `data/`, `docs/`).

**Presentation**: 21 Canva slides, about 15 minutes plus a 5-minute live demo; the speaker split and scripts are in `docs/speaker_scripts.md`.

**Live demo (5 minutes)**

1. Open the Experience Builder app; click a dark-red road to show its pop-up.
2. Open the Tableau de bord page: the 1,054 very-high roads, the report counter, the top-25 list.
3. Open Alerte en direct: show tomorrow's forecast, then Simuler at 60 mm (2,643 roads), then a route check.
4. Submit a Survey123 report and show it appear on the map and in the counter.

Before the demo: sign in on the demo laptop, open the app once so it loads fast, and add the teacher to the group.
