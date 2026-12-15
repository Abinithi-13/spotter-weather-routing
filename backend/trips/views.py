from django.conf import settings
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .errors import ApiError
from .models import Checkpoint, Route, Trip
from .serializers import CLIENT_ID_RE, TripInputSerializer, trip_detail, trip_list_item
from .services import google, planner, weather


def client_id(request):
    cid = request.headers.get("X-Client-Id", "")
    if not CLIENT_ID_RE.match(cid):
        raise ApiError("missing_client_id", "A valid X-Client-Id header is required.", 400)
    return cid


def _trip_qs(request):
    return (Trip.objects.filter(client_id=client_id(request))
            .prefetch_related(Prefetch("routes", queryset=Route.objects.prefetch_related(
                Prefetch("checkpoints", queryset=Checkpoint.objects.defer("hourly")))))
            .select_related("recommended_route"))


class HealthView(APIView):
    throttle_classes = []

    def get(self, request):
        sample = settings.USE_SAMPLE_DATA
        return Response({
            "status": "ok", "data_source": "sample" if sample else "live",
            "routing_configured": sample or google.configured(),
            "weather_configured": sample or weather.configured(),
        })


class AutocompleteView(APIView):
    throttle_scope = "places"

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if len(q) < 2:
            return Response({"results": []})
        return Response({"results": planner.routing_provider().autocomplete(q[:200])})


class TripListCreateView(APIView):
    throttle_scope = "plan"

    def get_throttles(self):
        return super().get_throttles() if self.request.method == "POST" else []

    def get(self, request):
        return Response({"results": [trip_list_item(t) for t in _trip_qs(request)[:50]]})

    def post(self, request):
        cid = client_id(request)
        ser = TripInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        trip = planner.plan_trip(
            client_id=cid, origin=v["origin"], destination=v["destination"],
            departure_time=v["departure_time"], load_lbs=v["load_lbs"], interval_miles=v["interval_miles"],
        )
        trip = _trip_qs(request).get(pk=trip.pk)
        return Response(trip_detail(trip), status=status.HTTP_201_CREATED)


class TripDetailView(APIView):
    throttle_classes = []

    def get(self, request, pk):
        return Response(trip_detail(get_object_or_404(_trip_qs(request), pk=pk)))

    def delete(self, request, pk):
        get_object_or_404(Trip.objects.filter(client_id=client_id(request)), pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class HeatmapView(APIView):
    """Hourly 0-48h forecast risk for each checkpoint of one route (fetched once, scrubbed client-side)."""
    throttle_classes = []

    def get(self, request, pk):
        trip = get_object_or_404(Trip.objects.filter(client_id=client_id(request)), pk=pk)
        route = get_object_or_404(Route, trip=trip, pk=request.query_params.get("route") or 0)
        points = [
            {"mile": round(c.mile, 1), "lat": round(c.lat, 5), "lng": round(c.lng, 5), "hours": c.hourly}
            for c in route.checkpoints.all()
        ]
        return Response({
            "trip_id": trip.id, "route_id": route.id, "data_source": trip.data_source,
            "forecast_base": trip.forecast_base.isoformat(), "interval_miles": trip.interval_miles,
            "columns": ["wind_mph", "rain_in_hr", "snow_in_hr", "risk", "wind_level", "rain_level", "snow_level"],
            "points": points,
        })
