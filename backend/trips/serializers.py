import re
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from risk.engine import RISK_LABELS


class PlaceSerializer(serializers.Serializer):
    place_id = serializers.CharField(max_length=300)
    description = serializers.CharField(max_length=300)


class TripInputSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure_time = serializers.DateTimeField()
    load_lbs = serializers.IntegerField(min_value=1, max_value=150_000)
    interval_miles = serializers.ChoiceField(choices=[10, 25, 50])

    def validate_departure_time(self, value):
        if value < timezone.now() - timedelta(hours=2):
            raise serializers.ValidationError("Departure time cannot be more than 2 hours in the past.")
        if value > timezone.now() + timedelta(days=90):
            raise serializers.ValidationError("Departure time must be within 90 days.")
        return value

    def validate(self, attrs):
        if attrs["origin"]["place_id"] == attrs["destination"]["place_id"]:
            raise serializers.ValidationError({"destination": "Destination must differ from origin."})
        return attrs


CLIENT_ID_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")


def route_summary(r):
    return {
        "id": r.id, "index": r.index, "label": r.label, "rank": r.rank, "is_recommended": r.is_recommended,
        "distance_miles": round(r.distance_miles, 1), "duration_min": round(r.duration_min, 1),
        "low_miles": round(r.low_miles, 1), "moderate_miles": round(r.moderate_miles, 1),
        "high_miles": round(r.high_miles, 1), "severe_miles": round(r.severe_miles, 1),
        "no_travel_miles": round(r.no_travel_miles, 1), "unknown_miles": round(r.unknown_miles, 1),
        "average_risk": None if r.average_risk is None else round(r.average_risk, 2),
        "has_no_travel": r.has_no_travel,
    }


def checkpoint_dict(c):
    return {
        "seq": c.seq, "mile": round(c.mile, 1), "lat": round(c.lat, 5), "lng": round(c.lng, 5),
        "eta": c.eta.isoformat(), "weather_available": c.weather_available,
        "wind_mph": c.wind_mph, "rain_in_hr": c.rain_in_hr, "snow_in_hr": c.snow_in_hr,
        "risk": c.risk, "risk_label": c.risk_label, "factors": c.factors,
        "unavailable_reason": c.unavailable_reason,
    }


def trip_base(t):
    return {
        "id": t.id, "created_at": t.created_at.isoformat(), "data_source": t.data_source,
        "origin": {"description": t.origin_text, "lat": t.origin_lat, "lng": t.origin_lng},
        "destination": {"description": t.destination_text, "lat": t.destination_lat, "lng": t.destination_lng},
        "departure_time": t.departure_time.isoformat(), "load_lbs": t.load_lbs, "interval_miles": t.interval_miles,
        "forecast_base": t.forecast_base.isoformat(), "recommendation": t.recommendation, "notes": t.notes,
    }


def trip_list_item(t):
    rec = next((r for r in t.routes.all() if r.is_recommended), None)
    return {**trip_base(t), "recommended": route_summary(rec) if rec else None}


def trip_detail(t):
    routes = []
    for r in t.routes.all():
        routes.append({**route_summary(r), "polyline": r.polyline,
                       "checkpoints": [checkpoint_dict(c) for c in r.checkpoints.all()]})
    return {**trip_base(t), "routes": routes, "risk_labels": RISK_LABELS}
