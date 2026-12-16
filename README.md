# Weather-Aware Truck Routing

React + Django app that compares three driving routes, samples weather at the truck's **estimated arrival time** at every 10/25/50-mile checkpoint, scores risk with the assessment's thresholds and load rules, recommends a route, and shows a 0–48 h weather heatmap.

| Layer | Tech |
|---|---|
| Frontend | React 18, Vite, Tailwind, Recharts, Google Maps JS API |
| Backend | Django 5, DRF, PostgreSQL |
| External | Google Routes / Geocoding / Places (New), OpenWeather (One Call 3.0, auto-fallback to 2.5 forecast) |

## Structure
```
backend/risk/      pure-Python risk engine + recommendation (no I/O), unit tests
backend/trips/     models, DRF views, services/{google,weather,sample,planner,geometry}, integration tests
frontend/src/      components (map, heatmap, comparison, forms), lib (api, maps, risk display helpers)
```
All risk classification and recommendation logic lives in Django/Python. React only displays it.

## Run locally
Prereqs: Python 3.12, Node 20+, PostgreSQL.
```bash
createuser -P spotter    # password: spotter (or edit DATABASE_URL)
createdb -O spotter spotter

cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # fill in keys
python manage.py migrate
python manage.py runserver        # http://localhost:8000

cd ../frontend && cp .env.example .env
npm install && npm run dev        # http://localhost:5173 (proxies /api to :8000)
```
### API keys
* **Google server key** (`backend/.env` `GOOGLE_MAPS_SERVER_API_KEY`): enable Routes API, Geocoding API, Places API (New).
* **Google browser key** (`frontend/.env` `VITE_GOOGLE_MAPS_API_KEY`): enable Maps JavaScript API only; restrict by HTTP referrer. Browser keys are public by design, so server APIs use a separate secret key.
* **OpenWeather** (`OPENWEATHER_API_KEY`): One Call 3.0 needs the free "One Call by Call" subscription. Without it the backend falls back to the 2.5 5-day/3-hour forecast (3-hour resolution).

### Sample-data mode (development/testing only)
`USE_SAMPLE_DATA=true` runs with placeholder keys: synthetic route curves, a deterministic synthetic weather field, 10 sample US cities for autocomplete. Responses carry `data_source: "sample"` and the UI shows a **SAMPLE DATA** banner. Default is `false`. The map still needs a real browser key to render.

### Tests
```bash
cd backend && python manage.py test                  # needs a Postgres role with CREATEDB
DATABASE_URL=sqlite:///t.db python manage.py test    # or without Postgres
```
Covers every threshold boundary, the three load rules, recommendation priority, No Travel never "safe", missing-data handling, geometry, OpenWeather parsing/units, Google error mapping, and API workflows (create/list/detail/heatmap/delete, validation, client isolation, forecast-window and weather-outage behaviour).

## Risk engine decisions (where the PDF is silent)
* **Shared boundaries** (rain "0.10–0.25" / "0.25–0.50"): a value on a shared edge goes to the higher level (rain 0.25 is High). No Travel is `wind >= 55`, `rain > 1.00`, `snow > 3.0` as written, so rain 1.00 is Severe.
* **Checkpoint risk** = worst of wind/rain/snow. Load rules only escalate wind.
* **Miles per level**: each checkpoint owns the miles halfway to its neighbours, so totals equal route distance.
* **Average risk**: mile-weighted mean of levels 0–4 over miles with forecast data.
* **Recommendation order**: routes without No Travel first, then fewest Severe miles, fewest High miles, lowest average risk, shortest time. If every route has No Travel (or no forecast) the result is flagged **not safe**.
* **ETA** at a checkpoint = departure + route duration x (mile / total miles).

## Weather availability (never fabricated)
Slots cover hour 0–48 from the current hour. A checkpoint is *unavailable* (reason shown in the UI) if its ETA is in the past or beyond 48 h, the provider omitted the data, or the weather API failed. Unavailable miles are excluded from average risk and reported. OpenWeather omits `rain`/`snow` when there is none; that is treated as 0.

## Performance
One weather call per unique ~3.5-mile grid cell (shared across routes, cached 15 min, 8 parallel workers). Heatmap hourly data is fetched once per route (gzip); the slider recolours existing circles locally with no network calls. Checkpoints are capped at 150 per route.

## API
`GET /api/health/` · `GET /api/places/autocomplete/?q=` · `POST|GET /api/trips/` · `GET|DELETE /api/trips/<id>/` · `GET /api/trips/<id>/heatmap/?route=<id>`. Clients send an `X-Client-Id` UUID (localStorage) that scopes history; there are no accounts. Errors: `{"error": {"code", "message"}}`. Planning is throttled to 30/hour per client.

## Deployment
**Backend (Render):** push to GitHub, New > Blueprint, select the repo (`render.yaml` creates the web service and Postgres). Set `GOOGLE_MAPS_SERVER_API_KEY`, `OPENWEATHER_API_KEY`, `CORS_ALLOWED_ORIGINS` (Vercel URL), `DJANGO_ALLOWED_HOSTS`.
**Frontend (Vercel):** import repo, root `frontend`, Vite; env `VITE_API_BASE_URL=https://<render-service>.onrender.com`, `VITE_GOOGLE_MAPS_API_KEY=<browser key>`.

## Known limitations
* Google Routes is not truck-specific. Google often returns fewer than three alternatives, so avoid-highways/tolls variants are requested and de-duplicated; if fewer than three distinct routes exist the UI says so.
* Duration is scaled linearly per mile; no rest breaks or hours-of-service.
* OpenWeather precipitation is liquid-water equivalent, so snow rates may understate snowfall depth rates; thresholds are applied to the value as provided.
* The heatmap uses risk-coloured circles along the corridor (Google's `HeatmapLayer` was removed from Maps JS in 2026).
* Times display in the browser's timezone. Render's free tier sleeps when idle.

## Live Link : https://spotter-weather-routing-lbz7.vercel.app/
