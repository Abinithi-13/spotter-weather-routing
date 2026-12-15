# Loom walkthrough script (target 7–8 min)

1. (0:00) Goal and stack: React/Vite/Tailwind, Django/DRF, PostgreSQL, Google Maps/Routes/Geocoding, OpenWeather.
2. (0:45) Plan a trip live: autocomplete origin/destination, departure time, load (try 42,000 lb), 25-mile interval.
3. (1:45) Map: three coloured routes, recommended one thicker with a star, risk-coloured checkpoint markers, click a marker (ETA, wind/rain/snow), distance/ETA chips.
4. (3:00) Recommendation banner: severe miles, then high miles, then average risk, then time. Show a No Travel route being flagged, never "safe".
5. (4:00) Heatmap tab: drag the 0–48 h slider (no refetch), switch Wind/Rain/Snow layers, click a circle.
6. (5:00) Code: backend/risk/engine.py (thresholds, boundary convention, load rules), recommend.py (aggregation), run `python manage.py test`.
7. (6:15) Architecture: trips/services/ (google, weather, planner), models (Trip/Route/Checkpoint), history page, env-only secrets.
8. (7:15) Limitations from the README, then wrap up.
