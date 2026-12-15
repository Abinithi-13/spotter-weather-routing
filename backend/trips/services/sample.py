"""SAMPLE DATA provider -- development/testing only (USE_SAMPLE_DATA=true).

Everything returned here is synthetic and is labelled data_source="sample" end to end.
Routes are smooth curves (not real roads); weather is a deterministic synthetic field.
"""
import math

from ..errors import ExternalAPIError
from .geometry import cumulative_miles, encode_polyline

PLACES = [
    ("sample-chicago", "Chicago, IL, USA", 41.8781, -87.6298),
    ("sample-denver", "Denver, CO, USA", 39.7392, -104.9903),
    ("sample-dallas", "Dallas, TX, USA", 32.7767, -96.7970),
    ("sample-atlanta", "Atlanta, GA, USA", 33.7490, -84.3880),
    ("sample-minneapolis", "Minneapolis, MN, USA", 44.9778, -93.2650),
    ("sample-seattle", "Seattle, WA, USA", 47.6062, -122.3321),
    ("sample-la", "Los Angeles, CA, USA", 34.0522, -118.2437),
    ("sample-nyc", "New York, NY, USA", 40.7128, -74.0060),
    ("sample-kc", "Kansas City, MO, USA", 39.0997, -94.5786),
    ("sample-nashville", "Nashville, TN, USA", 36.1627, -86.7816),
    ("sample-delhi", "New Delhi, India", 28.6139, 77.2090),
    ("sample-mumbai", "Mumbai, Maharashtra, India", 19.0760, 72.8777),
    ("sample-bengaluru", "Bengaluru, Karnataka, India", 12.9716, 77.5946),
    ("sample-chennai", "Chennai, Tamil Nadu, India", 13.0827, 80.2707),
    ("sample-hyderabad", "Hyderabad, Telangana, India", 17.3850, 78.4867),
    ("sample-pune", "Pune, Maharashtra, India", 18.5204, 73.8567),
]
_BY_ID = {p[0]: p for p in PLACES}


def autocomplete(query):
    q = query.lower()
    return [{"place_id": p[0], "description": p[1]} for p in PLACES if q in p[1].lower()][:6]


def geocode(place_id, description):
    p = _BY_ID.get(place_id) or next((x for x in PLACES if x[1] == description), None)
    if not p:
        raise ExternalAPIError("geocode_failed", "Unknown sample location. Pick one of the sample cities.", 422)
    return {"lat": p[2], "lng": p[3], "formatted": p[1]}


def routes(origin, dest, departure, wanted=3):
    (la, lo), (lb, lb2) = (origin["lat"], origin["lng"]), (dest["lat"], dest["lng"])
    dx, dy = lb2 - lo, lb - la
    out = []
    for offset, road_factor, mph in ((0.0, 1.15, 58), (0.14, 1.2, 55), (-0.14, 1.28, 52)):
        ctrl = ((la + lb) / 2 - dx * offset, (lo + lb2) / 2 + dy * offset)
        pts = []
        for i in range(61):
            t = i / 60
            pts.append((
                (1 - t) ** 2 * la + 2 * (1 - t) * t * ctrl[0] + t ** 2 * lb,
                (1 - t) ** 2 * lo + 2 * (1 - t) * t * ctrl[1] + t ** 2 * lb2,
            ))
        dist = cumulative_miles(pts)[-1] * road_factor
        out.append({"polyline": encode_polyline(pts), "distance_miles": dist, "duration_min": dist / mph * 60})
    return out


def hours(lat, lon, base):
    """Synthetic hourly series [(wind_mph, rain_in_hr, snow_in_hr)] x 49 -- NOT real weather."""
    series = []
    for h in range(49):
        wind = 6 + 36 * math.sin(lat * 0.7 + lon * 0.45 + h * 0.13) ** 2
        rain = max(0.0, math.sin(lon * 1.1 + h * 0.2 - lat) - 0.55) * 1.1
        snow = max(0.0, math.sin(lat * 0.9 - lon * 0.3 + h * 0.1) - 0.45) * 2.4 if lat > 37 else 0.0
        series.append((round(wind, 1), round(rain, 3), round(snow, 3)))
    return series
