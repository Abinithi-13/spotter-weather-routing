"""Google Places (New) autocomplete, Geocoding and Routes API clients (server-side key)."""
from datetime import timezone as dt_timezone
import requests
from django.conf import settings

from ..errors import ExternalAPIError

PLACES_URL = "https://places.googleapis.com/v1/places:autocomplete"
GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
TIMEOUT = 15
MODIFIER_FALLBACKS = [
    {"avoidHighways": True},
    {"avoidTolls": True},
    {"avoidHighways": True, "avoidTolls": True},
]


def configured():
    key = settings.GOOGLE_MAPS_SERVER_API_KEY
    return bool(key) and not key.startswith("your_")


def _key():
    if not configured():
        raise ExternalAPIError(
            "not_configured", "GOOGLE_MAPS_SERVER_API_KEY is not set. Add a key or enable USE_SAMPLE_DATA.", 503
        )
    return settings.GOOGLE_MAPS_SERVER_API_KEY


def _request(method, url, **kwargs):
    try:
        resp = requests.request(method, url, timeout=TIMEOUT, **kwargs)
    except requests.Timeout:
        raise ExternalAPIError("upstream_timeout", "Google API timed out. Please retry.", 504)
    except requests.RequestException:
        raise ExternalAPIError("upstream_unreachable", "Could not reach Google APIs.", 502)
    if resp.status_code == 429:
        raise ExternalAPIError("rate_limited", "Google API rate limit reached. Please retry shortly.", 429)
    if resp.status_code >= 400:
        try:
            msg = resp.json().get("error", {}).get("message", "")
        except ValueError:
            msg = ""
        raise ExternalAPIError("upstream_error", f"Google API error ({resp.status_code}): {msg or 'request failed'}", 502)
    return resp.json()


def autocomplete(query):
    body = {"input": query}
    if settings.PLACES_REGION_CODES:
        body["includedRegionCodes"] = settings.PLACES_REGION_CODES
    data = _request(
        "POST", PLACES_URL,
        headers={"X-Goog-Api-Key": _key(), "Content-Type": "application/json"},
        json=body,
    )
    out = []
    for s in data.get("suggestions", []):
        p = s.get("placePrediction")
        if p:
            out.append({"place_id": p["placeId"], "description": p.get("text", {}).get("text", "")})
    return out[:6]


def geocode(place_id, description):
    params = {"key": _key()}
    params["place_id" if place_id else "address"] = place_id or description
    data = _request("GET", GEOCODE_URL, params=params)
    status = data.get("status")
    if status == "OVER_QUERY_LIMIT":
        raise ExternalAPIError("rate_limited", "Google Geocoding rate limit reached.", 429)
    if status == "ZERO_RESULTS" or not data.get("results"):
        raise ExternalAPIError("geocode_failed", f"Could not locate '{description}'.", 422)
    if status != "OK":
        raise ExternalAPIError("upstream_error", f"Geocoding failed: {data.get('error_message', status)}", 502)
    top = data["results"][0]
    loc = top["geometry"]["location"]
    return {"lat": loc["lat"], "lng": loc["lng"], "formatted": top.get("formatted_address", description)}


def _compute(origin, dest, departure, modifiers=None):
    from django.utils import timezone

    body = {
        "origin": {"location": {"latLng": {"latitude": origin["lat"], "longitude": origin["lng"]}}},
        "destination": {"location": {"latLng": {"latitude": dest["lat"], "longitude": dest["lng"]}}},
        "travelMode": "DRIVE",
        "computeAlternativeRoutes": True,
        "polylineQuality": "HIGH_QUALITY",
        "units": "IMPERIAL",
    }
    if modifiers:
        body["routeModifiers"] = modifiers
    if departure and departure > timezone.now():
        body["routingPreference"] = "TRAFFIC_AWARE"
        body["departureTime"] = departure.astimezone(dt_timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    data = _request(
        "POST", ROUTES_URL,
        headers={
            "X-Goog-Api-Key": _key(),
            "X-Goog-FieldMask": "routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline",
            "Content-Type": "application/json",
        },
        json=body,
    )
    return [
        {
            "polyline": r["polyline"]["encodedPolyline"],
            "distance_miles": r["distanceMeters"] / 1609.344,
            "duration_min": int(str(r["duration"]).rstrip("s")) / 60,
        }
        for r in data.get("routes", [])
        if r.get("polyline") and r.get("distanceMeters")
    ]


def routes(origin, dest, departure, wanted=3):
    """Alternatives from Google; if fewer than `wanted`, request avoid-highway/toll variants.
    De-duplication happens in the planner."""
    from .geometry import decode_polyline, routes_similar

    found = _compute(origin, dest, departure)
    if not found:
        raise ExternalAPIError("no_route", "No drivable route found between these locations.", 422)
    pts = [decode_polyline(r["polyline"]) for r in found]
    for mods in MODIFIER_FALLBACKS:
        if len(found) >= wanted:
            break
        try:
            extra = _compute(origin, dest, departure, mods)
        except ExternalAPIError:
            continue
        for r in extra:
            p = decode_polyline(r["polyline"])
            if len(found) < wanted and not any(routes_similar(p, q) for q in pts):
                found.append(r)
                pts.append(p)
    return found
