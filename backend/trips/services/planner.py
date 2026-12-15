"""Orchestrates a trip plan: geocode -> routes -> checkpoints/ETAs -> weather -> risk -> recommendation."""
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from risk.engine import RISK_LABELS, Risk, apply_load_rules, classify_checkpoint, rain_level, snow_level, wind_level
from risk.recommend import recommend, summarize_route

from ..errors import ApiError, ExternalAPIError, PlanningError
from ..models import Checkpoint, Route, Trip
from . import google, sample, weather
from .geometry import checkpoint_miles, cumulative_miles, decode_polyline, point_at, routes_similar

log = logging.getLogger(__name__)


def routing_provider():
    return sample if settings.USE_SAMPLE_DATA else google


def grid(value):
    g = settings.WEATHER_GRID_DEGREES
    return round(round(value / g) * g, 2)


def _fetch_series(coord, base):
    try:
        return weather.hourly_series(coord[0], coord[1], base), None
    except ApiError as e:
        log.warning("weather fetch failed %s: %s", coord, e.message)
        return None, e


def _hourly_row(slot, load):
    wind, rain, snow = slot
    overall, _ = classify_checkpoint(wind, rain, snow, load)
    return [round(wind, 1), round(rain, 3), round(snow, 3), int(overall),
            int(apply_load_rules(wind, load, wind_level(wind))), int(rain_level(rain)), int(snow_level(snow))]


def _unavailable_reason(idx, eta_ts, base, err, series):
    if err is not None:
        return f"Weather service error: {err.message}"
    if eta_ts < base - 1800:
        return "Estimated arrival is in the past; no forecast available."
    if idx > 48:
        return "Estimated arrival is beyond the 48-hour forecast window."
    return "Forecast data not provided for this hour."


def select_routes(candidates, wanted=3):
    chosen, pts = [], []
    for c in candidates:
        p = decode_polyline(c["polyline"])
        if len(p) >= 2 and not any(routes_similar(p, q) for q in pts):
            chosen.append(c)
            pts.append(p)
        if len(chosen) == wanted:
            break
    return chosen


def plan_trip(*, client_id, origin, destination, departure_time, load_lbs, interval_miles):
    routing = routing_provider()
    now = timezone.now()
    base_dt = now.replace(minute=0, second=0, microsecond=0)
    base = int(base_dt.timestamp())
    notes = []

    o = routing.geocode(origin["place_id"], origin["description"])
    d = routing.geocode(destination["place_id"], destination["description"])
    routes = select_routes(routing.routes(o, d, departure_time))
    if not routes:
        raise PlanningError("no_route", "No usable routes were returned.")
    if len(routes) < 3:
        notes.append(f"Only {len(routes)} distinct route(s) were available for this origin/destination.")

    built = []
    for i, rt in enumerate(routes):
        pts = decode_polyline(rt["polyline"])
        cum = cumulative_miles(pts)
        total = rt["distance_miles"]
        marks = checkpoint_miles(total, interval_miles)
        if len(marks) > settings.MAX_CHECKPOINTS_PER_ROUTE:
            raise PlanningError(
                "too_many_checkpoints",
                f"Route is {total:.0f} mi: a {interval_miles}-mile interval would need {len(marks)} checkpoints "
                f"(max {settings.MAX_CHECKPOINTS_PER_ROUTE}). Choose a larger interval.",
            )
        scale = cum[-1] / total if total else 1.0
        cps = []
        for seq, m in enumerate(marks):
            lat, lng = point_at(pts, cum, m * scale)
            eta = departure_time + timedelta(minutes=rt["duration_min"] * (m / total if total else 0))
            cps.append({"seq": seq, "mile": m, "lat": lat, "lng": lng, "eta": eta})
        built.append((rt, cps))

    coords = sorted({(grid(c["lat"]), grid(c["lng"])) for _, cps in built for c in cps})
    with ThreadPoolExecutor(max_workers=settings.WEATHER_WORKERS) as pool:
        results = dict(zip(coords, pool.map(lambda c: _fetch_series(c, base), coords)))
    failures = [e for _, e in results.values() if e is not None]
    if failures:
        notes.append(f"Weather unavailable for {len(failures)} of {len(coords)} locations ({failures[0].message})")

    summaries, rows = [], []
    for ridx, (rt, cps) in enumerate(built):
        rows_for_route = []
        for c in cps:
            series, err = results[(grid(c["lat"]), grid(c["lng"]))]
            eta_ts = c["eta"].timestamp()
            idx = round((eta_ts - base) / 3600)
            slot = series[idx] if series and 0 <= idx < len(series) and eta_ts >= base - 1800 else None
            row = {**c, "hourly": None, "factors": {}, "reason": ""}
            if series:
                row["hourly"] = [_hourly_row(s, load_lbs) if s else None for s in series]
            if slot:
                wind, rain, snow = slot
                risk, factors = classify_checkpoint(wind, rain, snow, load_lbs)
                row.update(available=True, wind=round(wind, 1), rain=round(rain, 3), snow=round(snow, 3),
                           risk=int(risk), factors={k: int(v) for k, v in factors.items()})
            else:
                row.update(available=False, wind=None, rain=None, snow=None, risk=None,
                           reason=_unavailable_reason(idx, eta_ts, base, err, series))
            rows_for_route.append(row)
        rows.append(rows_for_route)
        summaries.append(summarize_route(
            str(ridx), rt["distance_miles"], rt["duration_min"],
            [{"mile": r["mile"], "risk": Risk(r["risk"]) if r["risk"] is not None else None} for r in rows_for_route],
        ))

    rec = recommend(summaries)
    if all(s["average_risk"] is None for s in summaries):
        rec.update(safe=False, reason="No forecast data was available for any route, so this pick uses travel "
                                      "time only and cannot be treated as weather-safe.")
    rank_of = {rid: n + 1 for n, rid in enumerate(rec["ranking"])}

    with transaction.atomic():
        trip = Trip.objects.create(
            client_id=client_id,
            origin_text=origin["description"], origin_place_id=origin["place_id"], origin_lat=o["lat"], origin_lng=o["lng"],
            destination_text=destination["description"], destination_place_id=destination["place_id"],
            destination_lat=d["lat"], destination_lng=d["lng"],
            departure_time=departure_time, load_lbs=load_lbs, interval_miles=interval_miles,
            data_source="sample" if settings.USE_SAMPLE_DATA else "live",
            forecast_base=base_dt, notes=notes,
        )
        recommended = None
        for ridx, ((rt, _), s) in enumerate(zip(built, summaries)):
            route = Route.objects.create(
                trip=trip, index=ridx, label=f"Route {chr(65 + ridx)}",
                distance_miles=rt["distance_miles"], duration_min=rt["duration_min"], polyline=rt["polyline"],
                low_miles=s["low_miles"], moderate_miles=s["moderate_miles"], high_miles=s["high_miles"],
                severe_miles=s["severe_miles"], no_travel_miles=s["no_travel_miles"], unknown_miles=s["unknown_miles"],
                average_risk=s["average_risk"], has_no_travel=s["has_no_travel"],
                rank=rank_of[s["route_id"]], is_recommended=(s["route_id"] == rec["recommended"]),
            )
            if route.is_recommended:
                recommended = route
            Checkpoint.objects.bulk_create([
                Checkpoint(
                    route=route, seq=r["seq"], mile=r["mile"], lat=r["lat"], lng=r["lng"], eta=r["eta"],
                    weather_available=r["available"], wind_mph=r["wind"], rain_in_hr=r["rain"], snow_in_hr=r["snow"],
                    risk=r["risk"], risk_label=RISK_LABELS[r["risk"]] if r["risk"] is not None else "",
                    factors=r["factors"], unavailable_reason=r["reason"], hourly=r["hourly"],
                ) for r in rows[ridx]
            ])
        trip.recommended_route = recommended
        trip.recommendation = {k: rec[k] for k in ("safe", "reason", "warnings")}
        trip.recommendation["recommended_label"] = recommended.label
        trip.save(update_fields=["recommended_route", "recommendation"])
    return trip
