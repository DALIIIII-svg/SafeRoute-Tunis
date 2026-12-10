# SafeRoute Tunis — Alerte inondation des routes

Page web en direct du projet **SafeRoute Tunis** (IDS EE02, SUP'COM).

- **Carte** des 10 590 tronçons routiers principaux de Tunis et Ariana.
- **Prévision de pluie** Open-Meteo (aujourd'hui, demain, après-demain) pour 4 points météo, ou **simulation** d'une pluie.
- Chaque tronçon a une **susceptibilité** aux inondations calculée par un modèle de régression logistique entraîné sur 54 tronçons réellement inondés (9 orages, 2018–2026 ; AUC 0,79 en validation orage par orage).
- **Règle de pluie** : < 20 mm → aucune route ; 20–40 mm → susceptibilité très élevée ; 40–70 mm → + élevée ; > 70 mm → + moyenne.
- **Signalements citoyens** (démo, stockés dans le navigateur).

Fichiers :
- `index.html` — la page (Leaflet + Open-Meteo, aucune clé API).
- `data/segments.geojson` — tronçons avec susceptibilité (`l` = niveau 0–3, `p` = percentile, `g` = point météo, `o` = inondation observée).

Sources : © OpenStreetMap, Copernicus GLO-30, Open-Meteo (CC BY 4.0).
