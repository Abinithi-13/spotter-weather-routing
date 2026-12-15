"""OpenWeather client: normalises forecasts to hourly slots 0..48 from `base` (a unix hour).

Units: wind in mph (units=imperial); precipitation mm -> in/hr (/25.4). OpenWeather omits the
rain/snow keys when there is none, which genuinely means 0; a missing wind value or a slot
outside the provider's forecast window is returned as None (never guessed).
OpenWeather reports precipitation as liquid-water equivalent; thresholds are applied as given.
"""
import logging
import time

import requests
from django.conf import settings
from django.core.cache import cache

from ..errors import ExternalAPIError
from . import sample

log = logging.getLogger(__name__)
ONECALL_URL = "https://api.openweathermap.org/data/3.0/onecall"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
MM_PER_IN = 25.4
SLOTS = 49
_use_forecast_api = False  # flips on if the key has no One Call 3.0 subscription


def configured():
    key = settings.OPENWEATHER_API_KEY
    return bool(key) and not key.startswith("your_")


def _get(url, params):
    for attempt in range(3):
        try:
            resp = requests.get(url, params=params, timeout=12)
        except requests.Timeout:
            raise ExternalAPIError("weather_timeout", "OpenWeather timed out.", 504)
        except requests.RequestException:
            raise ExternalAPIError("weather_unreachable", "Could not reach OpenWeather.", 502)
        if resp.status_code == 429 and attempt < 2:
            time.sleep(1.0 + attempt)
            continue
        if resp.status_code == 429:
            raise ExternalAPIError("rate_limited", "OpenWeather rate limit reached.", 429)
        if resp.status_code in (401, 403):
            raise ExternalAPIError("weather_auth", "OpenWeather rejected the API key / subscription.", 401)
        if resp.status_code >= 400:
            raise ExternalAPIError("weather_error", f"OpenWeather error ({resp.status_code}).", 502)
        return resp.json()


def _parse_onecall(data, base):
    slots = [None] * SLOTS
    for it in data.get("hourly", []):
        h = round((it["dt"] - base) / 3600)
        if 0 <= h < SLOTS and it.get("wind_speed") is not None:
            slots[h] = (
                float(it["wind_speed"]),
                float((it.get("rain") or {}).get("1h", 0.0)) / MM_PER_IN,
                float((it.get("snow") or {}).get("1h", 0.0)) / MM_PER_IN,
            )
    return slots


def _parse_forecast(data, base):
    """2.5 forecast has 3-hour periods ending at dt: each hour uses the first period ending at/after it."""
    items = sorted(data.get("list", []), key=lambda i: i["dt"])
    slots = [None] * SLOTS
    for h in range(SLOTS):
        t = base + h * 3600
        it = next((i for i in items if i["dt"] >= t), None)
        if it and (it["dt"] - t) < 3 * 3600 and (it.get("wind") or {}).get("speed") is not None:
            slots[h] = (
                float(it["wind"]["speed"]),
                float((it.get("rain") or {}).get("3h", 0.0)) / 3 / MM_PER_IN,
                float((it.get("snow") or {}).get("3h", 0.0)) / 3 / MM_PER_IN,
            )
    return slots


def _fetch_live(lat, lon, base):
    global _use_forecast_api
    if not configured():
        raise ExternalAPIError("not_configured", "OPENWEATHER_API_KEY is not set.", 503)
    common = {"lat": lat, "lon": lon, "units": "imperial", "appid": settings.OPENWEATHER_API_KEY}
    if not _use_forecast_api:
        try:
            return _parse_onecall(_get(ONECALL_URL, {**common, "exclude": "minutely,daily,alerts,current"}), base)
        except ExternalAPIError as e:
            if e.code != "weather_auth":
                raise
            log.warning("One Call 3.0 unavailable for this key; falling back to 2.5 forecast (3-hour resolution).")
            _use_forecast_api = True
    return _parse_forecast(_get(FORECAST_URL, common), base)


def hourly_series(lat, lon, base):
    key = f"wx:{settings.USE_SAMPLE_DATA}:{base}:{lat:.2f}:{lon:.2f}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    series = sample.hours(lat, lon, base) if settings.USE_SAMPLE_DATA else _fetch_live(lat, lon, base)
    cache.set(key, series, settings.WEATHER_CACHE_SECONDS)
    return series
