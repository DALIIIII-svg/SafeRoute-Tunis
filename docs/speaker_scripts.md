# SafeRoute Tunis — Speaker scripts

SafeRoute Tunis team — SUP'COM, TER IDS EE02, December 2026

## Who presents what

Five speakers of about 3 minutes each (15 minutes), then 5 minutes of live demo. Names are a suggestion: swap them freely, the scripts don't depend on who reads them.

| Speaker | Slides | Part | Time |
| --- | --- | --- | --- |
| 1 — Aziz Karray | 1–6 | Problem, users, what we built | 3:00 |
| 2 — Bader Guesmi | 7–10 | Data, architecture, terrain, labels | 3:10 |
| 3 — Mahdi Fakhfakh | 11–14 | Model, results, rain rule, GIS tools | 3:10 |
| 4 — Yesmine Haddar | 15–19 | Hot spots and ArcGIS Online products | 3:10 |
| 5 — Mohamed Ali Filali | 20–21 + demo | Conclusion, live demo | 1:00 + 5:00 |

Each script is written to be spoken at a calm pace (about 130 words a minute). **Bold lines** are the handover to the next speaker.

## Speaker 1 — Aziz Karray (slides 1–6, about 3:00)

**Slide 1 — Title.** Good morning. We are the SafeRoute Tunis team: Aziz, Bader, Mahdi, Yesmine and Mohamed Ali. Every heavy storm, the same roads of Greater Tunis go under water and drivers get trapped. Our project predicts which roads are most likely to flood, shows it in ArcGIS Online, and turns the rain forecast into a road alert.

**Slide 2 — Outline.** We will go in five parts: the problem and what we built, the data and architecture, the machine-learning model, the ArcGIS Online products, and finally the conclusion, the limits, and a live demo.

**Slide 3 — Business need.** The problem is simple. In October 2019, in January 2026 and again in September 2026, heavy rain flooded the same roads of Tunis and Ariana. On 28 October 2019 alone, 39 road segments were reported under water. Today, no map tells anyone in advance which roads are at risk, so civil protection, municipalities and drivers react only once the water is already there. What is needed is to know before the storm which roads are likely to flood, and to collect reports from citizens while it happens.

**Slide 4 — Problem and users.** So our question is: which roads will flood during the next heavy rain, and how do we warn people in time? We have three users. Citizens want to see tomorrow's roads at risk, check their route, and report a flooded street. Municipalities want the recurring hot spots to plan drain cleaning. And civil protection wants to know where to place its teams when heavy rain is forecast.

**Slide 5 — Why geospatial.** This is a geospatial problem by nature. Every report is a location that we attach to a road segment. Flooding is driven by terrain: water runs downhill and collects in low, flat places. We cross the roads with the terrain, the oueds, the lakes, the sea and the buildings to describe each road. And risk clusters in space, which we measure with a hot-spot analysis.

**Slide 6 — What we built.** In short, we delivered five things. A machine-learning model that gives each of the 10,590 road segments a flood-risk score. A web map of that risk with the citizen reports. A dashboard for decision makers. A Survey123 form to report a flooded road from a phone. And an Experience Builder app with a live alert page that turns tomorrow's rain into a list of roads at risk.

**→ Bader will now explain the data we used and how everything fits together.**

## Speaker 2 — Bader Guesmi (slides 7–10, about 3:10)

**Slide 7 — Data.** Thank you Aziz. All our data is open. The road network comes from OpenStreetMap, cut into 10,590 segments in ArcGIS Pro. Elevation is the 30-metre Copernicus model. OpenStreetMap also gives us the oueds, lakes, sebkhas and buildings, and we tested the European JRC river-flood map as well. Rain comes from Open-Meteo. But the most important data is the last-but-one row: 31 press reports of flooded roads between 2018 and 2026, which became our training labels.

**Slide 8 — Architecture.** Here is how the pieces fit. On the left, the data sources. In the middle, a Python pipeline computes the terrain and 13 features for each road and trains the model. ArcGIS Pro publishes the results as a hosted layer in ArcGIS Online, where they meet the Survey123 reports in one web map. On the right, what people open: a dashboard and an Experience Builder app. One design choice is key: the model runs once, offline, because flood susceptibility depends on terrain, which does not change. Only the rain changes, so the alert page reads the forecast every day, directly in the browser, with no server.

**Slide 9 — Terrain.** The first step is reading the terrain. On the left, the elevation: the city sits on low, flat ground between the hills, the lakes and the sea. On the right, flow accumulation, which shows where rainwater converges. From this we computed the slope, the topographic wetness index, the depth of closed hollows where water cannot escape, and the height of each road compared with its surroundings.

**Slide 10 — Labels.** A model needs examples of roads that really flooded. We gave coordinates to each press report and matched it to the road segments it describes. That gives 54 flooded segments over 9 storms, shown in red. Every other road is a “not flooded” example, except roads within 300 metres of a flooded one, because they may have flooded without being reported. So for each road we have 13 features from the maps, and a yes or no from the reports.

**→ Mahdi will now show how the model learned from these examples.**

## Speaker 3 — Mahdi Fakhfakh (slides 11–14, about 3:10)

**Slide 11 — Model comparison.** Thank you Bader. We compared three models — logistic regression, Random Forest and XGBoost — with two simple baselines. To test them fairly, we hid one storm, trained on the other eight, and checked whether the model found the hidden storm's flooded roads; then we repeated this for each storm. That is exactly the real situation: a storm the model has never seen. The simplest model wins: logistic regression reaches an AUC of 0.79, and the 20 percent riskiest roads contain 54 percent of the real flooded ones. With only 54 examples, the more complex models overfit. And the river flood map alone is worse than random, which tells us Tunis floods come from rain that cannot drain, not from rivers.

**Slide 12 — What the model learned.** Because it is a logistic regression, we can read what it learned. The strongest factor by far is the lowest elevation of the road: low roads flood first. Bridges flood less, which makes sense. Road importance has a positive weight, but we stay careful: big roads are reported more often in the press, so part of this is reporting bias.

**Slide 13 — From the model to the alert.** Here is the full chain. The model gives each road a score, which we turn into four classes: the top 10 percent is very high, then high, medium and low. Then a rain rule decides when to raise the alert: under 20 millimetres nothing; from 20, very-high roads; from 40, high roads too; above 70, medium roads too. Why a rule and not a model? Because the historical rain data we could get misses storms: it shows about 10 millimetres on 28 October 2019, when 50 to 95 really fell. So the model learns where floods happen, and the forecast decides when.

**Slide 14 — GIS tools and automation.** A word on the tools. ArcGIS Pro exported the road network and published the prediction layer. For routes, instead of Network Analyst, which needs credits, we use the free OSRM router and count the risky roads along each route. The hot spots use Getis-Ord Gi-star. And the alert updates itself every day from the forecast; only the model needs retraining after new storms.

**→ Yesmine will now show the results on the map and the ArcGIS Online products.**

## Speaker 4 — Yesmine Haddar (slides 15–19, about 3:10)

**Slide 15 — Hot spots.** Thank you Mahdi. To check that the risk map makes sense, we ran a hot-spot analysis on 500-metre hexagons. The red cells are statistically significant clusters of high-risk roads: the city centre, the coast towards La Marsa, and the roads around Ariana. The white lines are the roads that really flooded: 53 of the 54 fall inside hot spots. These are the zones where municipalities should clean drains first.

**Slide 16 — Web map.** The predictions are published in ArcGIS Online as a hosted layer and styled in a web map: dark red is very high, orange high, yellow medium, grey low. Clicking a road opens a pop-up with its name, its class, its percentile and whether it is flagged at 30, 60 or 100 millimetres of rain. The citizen reports appear on the same map.

**Slide 17 — Dashboard.** For civil protection and municipalities we built a dashboard. On the left, the risk map. On the right, 1,054 roads at very high risk, which are flagged from 20 millimetres of rain, and the number of citizen reports, updated live. Below, the 25 most exposed roads; clicking one zooms the map to it.

**Slide 18 — Survey123.** Citizens report a flooded road with this Survey123 form. To make it fast, the location is the phone's GPS position, but the user can also tap any place in Tunis or Ariana. Then they say what is happening, the water depth, whether cars can pass, and can add a photo. Each report appears at once on the web map and in the dashboard.

**Slide 19 — App and live alert.** Everything is gathered in one Experience Builder app with four pages. On the right, the live alert page: it reads the real Open-Meteo forecast for today, tomorrow and the day after, and applies the rain rule. At 60 millimetres, for example, 2,643 roads are flagged. You can also choose a start and an end: the page compares up to three routes and recommends the safest.

**→ Mohamed Ali will conclude and show the live demo.**

## Speaker 5 — Mohamed Ali Filali (slides 20–21 + demo, about 1:00 + 5:00)

**Slide 20 — Conclusion and limits.** Thank you Yesmine. To conclude: SafeRoute Tunis ranks all 10,590 roads of Tunis and Ariana by flood risk, learned from real floods, with an AUC of 0.79 on storms the model never saw, and turns the daily forecast into a road alert anyone can open. We are honest about the limits: only 54 labelled roads, labels from the press that favour big roads, and rain thresholds that are expert rules. Next, we would add civil-protection records and rain gauges, retrain with citizen reports, and extend to other cities.

**Slide 21 — Thank you.** Thank you for your attention. Let us now show it live.

### Live demo (5:00)

1. **Open the Experience Builder app (1:00).** “This is the risk map.” Click a dark-red road: “Here is its class, its percentile, and the rain thresholds that flag it.”
2. **Tableau de bord page (1:00).** “1,054 very-high-risk roads, the live report counter, and the 25 most exposed roads.” Click one in the list: the map zooms to it.
3. **Alerte en direct page (1:30).** “This is tomorrow's real forecast.” Click **Simuler**, set 60 mm: “2,643 roads flagged.” Then **Départ** and **Arrivée** on the map: “Three routes compared, the safest recommended.”
4. **Signaler une inondation page (1:30).** Fill the form quickly and submit. Go back to the dashboard: “The counter just went up by one, and the report is on the map.”

Before the session: sign in on the demo laptop, open the app once so it loads fast, keep a backup tab with the live page (https://daliiiii-svg.github.io/SafeRoute-Tunis/) in case the embedded view is slow, and make sure the teacher is in the SafeRoute Tunis group.
