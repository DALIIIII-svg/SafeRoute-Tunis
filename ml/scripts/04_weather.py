"""Daily rain per weather point W01-W04, 2018-2026: teammate's Open-Meteo history + 2026 download."""
import pandas as pd, geopandas as gpd, io
GPKG = "raw/SafeRoute_Tunis_Ariana_Flood_Roads.gpkg"
old = gpd.read_file(GPKG, layer="weather_daily")[["grid_id", "date", "precipitation_mm", "precipitation_hours"]]
txt = open("./raw/open-meteo-36.80N10.17E14m.csv").read().split("\n\n")[1]
new = pd.read_csv(io.StringIO(txt))
new.columns = ["loc", "date", "precipitation_mm", "precipitation_hours"]
new["grid_id"] = new["loc"].map({0: "W01", 1: "W02", 2: "W03", 3: "W04"})
w = pd.concat([old, new.drop(columns="loc")]).drop_duplicates(["grid_id", "date"], keep="last")
w["date"] = pd.to_datetime(w.date); w = w.sort_values(["grid_id", "date"])
g = w.groupby("grid_id")["precipitation_mm"]
w["rain_day"] = w.precipitation_mm
w["rain_prev3"] = g.transform(lambda s: s.shift(1).rolling(3, min_periods=1).sum())
w["rain_2day"] = g.transform(lambda s: s.rolling(2, min_periods=1).sum())   # day + day before
w = w.rename(columns={"precipitation_hours": "rain_hours"})
w[["grid_id", "date", "rain_day", "rain_2day", "rain_prev3", "rain_hours"]].to_csv("out/weather_daily_2018_2026.csv", index=False)
print(w.date.min().date(), w.date.max().date(), len(w))
ev = ["2018-09-18","2019-09-10","2019-10-28","2025-03-07","2026-01-19","2026-01-20","2026-02-03","2026-09-10","2026-09-17","2026-09-19"]
print(w[w.date.isin(pd.to_datetime(ev))].pivot(index="date", columns="grid_id", values="rain_2day").round(1))
print("share of days with >30 mm (2-day):", round((w.rain_2day > 30).mean() * 100, 2), "%")
