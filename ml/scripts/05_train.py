"""SafeRoute Tunis - train and evaluate the flood-susceptibility model.
Unit: road segment. Positive = segment flooded/blocked in at least one documented storm.
Evaluation: leave-one-event-out. For each storm, train on the other storms' labels, then rank ALL segments
and check where that storm's flooded segments land (ROC-AUC, recall in the top 10 % / 20 %).
"""
import numpy as np, pandas as pd, geopandas as gpd, rasterio, json
from shapely.geometry import MultiLineString
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from xgboost import XGBClassifier

seg = gpd.read_file("out/segment_features.gpkg")

# Extra feature from the teammate's work: JRC river-flood depth (return period 50 years), max along the segment
with rasterio.open("raw/SafeRoute_Tunis_Ariana_hazard_depth_rp50_90m.tif") as r:
    vals = []
    for g in seg.geometry:
        lines = g.geoms if isinstance(g, MultiLineString) else [g]
        pts = [(p.x, p.y) for ln in lines for p in (ln.interpolate(d) for d in np.linspace(0, ln.length, max(int(ln.length // 30), 1) + 1))]
        v = np.array([a[0] for a in r.sample(pts)]); v[v == r.nodata] = 0
        vals.append(float(np.nanmax(v)) if len(v) else 0.0)
seg["rp50_depth"] = vals

FEATS = ["elev_min", "slope_mean", "twi_max", "sink_max", "rel_height",
         "dist_waterway", "dist_water_body", "dist_sea", "built_pct", "road_rank", "is_tunnel", "is_bridge", "rp50_depth"]
seg["has_terrain"] = seg.elev_min.notna().astype(int)
X_all = seg[FEATS].copy()
X_all = X_all.fillna(X_all.median())          # 341 segments in northern Ariana until the 3rd DEM tile arrives

lab = pd.read_csv("out/positive_labels.csv")
lab["event"] = lab.event_date.replace({"2026-01-19": "2026-01-20"})   # same storm, 2 days
events = sorted(lab.event.unique())
mid = seg.geometry.interpolate(0.5, normalized=True)

def buffer_mask(pos_ids, dist=300):
    """Segments within `dist` m of a positive: left out of the negatives (probably flooded too, just not reported)."""
    p = gpd.GeoSeries(mid[seg.seg_id.isin(pos_ids)].values, crs=seg.crs)
    if p.empty: return np.zeros(len(seg), bool)
    return mid.distance(p.union_all()).values <= dist

def models():
    return {
        "Random Forest": RandomForestClassifier(n_estimators=500, min_samples_leaf=15, max_depth=6, max_features="sqrt",
                                                class_weight="balanced_subsample", random_state=42, n_jobs=-1),
        "XGBoost": XGBClassifier(n_estimators=200, max_depth=2, min_child_weight=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                                 scale_pos_weight=100, eval_metric="logloss", random_state=42, verbosity=0),
        "Logistic regression": make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)),
    }

def train_set(pos_ids):
    y = seg.seg_id.isin(pos_ids).values.astype(int)
    keep = (y == 1) | ~buffer_mask(pos_ids)
    return X_all[keep], y[keep]

def score(p, pos_ids):
    y = seg.seg_id.isin(pos_ids).values
    near = buffer_mask(pos_ids) & ~y                       # ignore unreported neighbours of the flooded segments
    pp, yy = p[~near], y[~near]
    rank = pd.Series(pp).rank(ascending=False, pct=True).values
    return dict(auc=roc_auc_score(yy, pp), top10=(rank[yy] <= 0.10).mean(), top20=(rank[yy] <= 0.20).mean(), n=int(yy.sum()))

rows = []
for ev in events:
    test_ids = lab[lab.event == ev].seg_id.unique()
    train_ids = lab[(lab.event != ev) & ~lab.seg_id.isin(test_ids)].seg_id.unique()
    Xtr, ytr = train_set(train_ids)
    for name, m in models().items():
        m.fit(Xtr, ytr); p = m.predict_proba(X_all)[:, 1]
        rows.append(dict(event=ev, model=name, **score(p, test_ids)))
    # Baselines without ML: Yesmine's weighted risk_score and the river-flood depth alone
    rows.append(dict(event=ev, model="Baseline: risk_score (Phase 2 weights)", **score(seg.risk_score.values, test_ids)))
    rows.append(dict(event=ev, model="Baseline: JRC river depth only", **score(seg.rp50_depth.values + 1e-6 * np.random.RandomState(0).rand(len(seg)), test_ids)))
res = pd.DataFrame(rows)
res.to_csv("out/loeo_results.csv", index=False)

# Weighted by number of flooded segments per storm, and a simple mean over storms
summ = res.groupby("model").apply(lambda d: pd.Series({
    "AUC (mean over storms)": d.auc.mean(),
    "AUC (weighted)": np.average(d.auc, weights=d.n),
    "Recall top 10%": np.average(d.top10, weights=d.n),
    "Recall top 20%": np.average(d.top20, weights=d.n)}), include_groups=False).sort_values("AUC (weighted)", ascending=False)
print(summ.round(3).to_string())
print(res.pivot(index="event", columns="model", values="auc").round(2).to_string())
summ.round(3).to_csv("out/model_comparison.csv")

# Final model: chosen by the leave-one-event-out test = logistic regression; RF kept for feature importance
all_ids = lab.seg_id.unique()
Xtr, ytr = train_set(all_ids)
final = models()["Logistic regression"].fit(Xtr, ytr)
rf = models()["Random Forest"].fit(Xtr, ytr)
seg["p_flood"] = final.predict_proba(X_all)[:, 1]
coef = pd.Series(final[-1].coef_[0], index=FEATS).sort_values(key=abs, ascending=False)
print("\nlogistic coefficients (standardised):\n", coef.round(3).to_string()); coef.to_csv("out/logit_coefficients.csv")
imp = pd.Series(rf.feature_importances_, index=FEATS).sort_values(ascending=False)
print("\nRF feature importance:\n", imp.round(3).to_string())
imp.to_csv("out/feature_importance.csv")
corr = X_all.corr().abs(); hi = [(a, b, round(corr.loc[a, b], 2)) for i, a in enumerate(FEATS) for b in FEATS[i+1:] if corr.loc[a, b] > 0.9]
print("pairs with |r| > 0.9:", hi)
seg.to_file("out/segment_features_rp50.gpkg")
import joblib; joblib.dump(dict(model=final, feats=FEATS, medians=seg[FEATS].median().to_dict()), "out/rf_model.joblib")
print("training rows:", len(ytr), "positives:", int(ytr.sum()))
