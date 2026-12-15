from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .errors import ExternalAPIError
from .services import geometry, google, weather

CID = "test-client-0001"
CHI = {"place_id": "sample-chicago", "description": "Chicago, IL, USA"}
DEN = {"place_id": "sample-denver", "description": "Denver, CO, USA"}


class GeometryTests(SimpleTestCase):
    def test_polyline_roundtrip(self):
        pts = [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]
        out = geometry.decode_polyline(geometry.encode_polyline(pts))
        for a, b in zip(pts, out):
            self.assertAlmostEqual(a[0], b[0], 4)
            self.assertAlmostEqual(a[1], b[1], 4)

    def test_checkpoint_miles(self):
        self.assertEqual(geometry.checkpoint_miles(100, 25), [0, 25, 50, 75, 100])
        self.assertEqual(geometry.checkpoint_miles(105, 25), [0, 25, 50, 75, 100, 105])
        self.assertEqual(geometry.checkpoint_miles(100.2, 25)[-2:], [75, 100.2])  # no near-duplicate end
        self.assertEqual(geometry.checkpoint_miles(5, 10), [0, 5])

    def test_point_at_interpolates(self):
        pts = [(0.0, 0.0), (0.0, 1.0)]
        cum = geometry.cumulative_miles(pts)
        self.assertAlmostEqual(geometry.point_at(pts, cum, cum[-1] / 2)[1], 0.5, 4)


class WeatherParsingTests(SimpleTestCase):
    BASE = 1_700_000_000 // 3600 * 3600

    def test_onecall_units_and_missing(self):
        data = {"hourly": [
            {"dt": self.BASE, "wind_speed": 30.0, "rain": {"1h": 2.54}},
            {"dt": self.BASE + 3600, "wind_speed": 5.0, "snow": {"1h": 25.4}},
            {"dt": self.BASE + 7200},  # no wind => unavailable, never guessed
        ]}
        s = weather._parse_onecall(data, self.BASE)
        self.assertEqual(s[0], (30.0, 0.1, 0.0))
        self.assertAlmostEqual(s[1][2], 1.0)
        self.assertIsNone(s[2])
        self.assertIsNone(s[10])

    def test_forecast_three_hour_buckets(self):
        data = {"list": [{"dt": self.BASE + 3 * 3600, "wind": {"speed": 12}, "rain": {"3h": 7.62}}]}
        s = weather._parse_forecast(data, self.BASE)
        self.assertAlmostEqual(s[1][1], 0.1, 3)   # 7.62mm/3h = 0.1 in/hr
        self.assertIsNone(s[5])                    # beyond the last period


def fake_response(status=200, payload=None):
    r = mock.Mock(status_code=status)
    r.json.return_value = payload or {}
    return r


class GoogleClientTests(SimpleTestCase):
    @override_settings(GOOGLE_MAPS_SERVER_API_KEY="k")
    def test_routes_parse_and_fallback(self):
        a = geometry.encode_polyline([(41.0, -87.0), (40.0, -95.0), (39.7, -105.0)])
        b = geometry.encode_polyline([(41.0, -87.0), (44.0, -95.0), (39.7, -105.0)])
        first = {"routes": [{"duration": "36000s", "distanceMeters": 1609344, "polyline": {"encodedPolyline": a}}]}
        extra = {"routes": [{"duration": "40000s", "distanceMeters": 1700000, "polyline": {"encodedPolyline": b}}]}
        with mock.patch("trips.services.google.requests.request",
                        side_effect=[fake_response(payload=first)] + [fake_response(payload=extra)] * 5):
            out = google.routes({"lat": 41, "lng": -87}, {"lat": 39.7, "lng": -105}, timezone.now())
        self.assertEqual(len(out), 2)
        self.assertAlmostEqual(out[0]["distance_miles"], 1000.0, 1)
        self.assertEqual(out[0]["duration_min"], 600)

    @override_settings(GOOGLE_MAPS_SERVER_API_KEY="k")
    def test_rate_limit_and_errors_mapped(self):
        with mock.patch("trips.services.google.requests.request", return_value=fake_response(429)):
            with self.assertRaises(ExternalAPIError) as cm:
                google.autocomplete("chi")
        self.assertEqual((cm.exception.code, cm.exception.status), ("rate_limited", 429))

    @override_settings(GOOGLE_MAPS_SERVER_API_KEY="your_google_server_key_here")
    def test_placeholder_key_rejected(self):
        with self.assertRaises(ExternalAPIError) as cm:
            google.autocomplete("chi")
        self.assertEqual(cm.exception.code, "not_configured")


@override_settings(USE_SAMPLE_DATA=True)
class TripWorkflowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.api = APIClient(HTTP_X_CLIENT_ID=CID)

    def payload(self, **kw):
        body = {"origin": CHI, "destination": DEN, "load_lbs": 42000, "interval_miles": 50,
                "departure_time": (timezone.now() + timedelta(hours=1)).isoformat()}
        body.update(kw)
        return body

    def create(self, **kw):
        resp = self.api.post("/api/trips/", self.payload(**kw), format="json")
        self.assertEqual(resp.status_code, 201, resp.content)
        return resp.json()

    def test_create_trip_full_pipeline(self):
        t = self.create()
        self.assertEqual(t["data_source"], "sample")
        self.assertEqual(len(t["routes"]), 3)
        for r in t["routes"]:
            cps = r["checkpoints"]
            self.assertEqual(cps[0]["mile"], 0)
            self.assertAlmostEqual(cps[-1]["mile"], r["distance_miles"], 0)
            etas = [c["eta"] for c in cps]
            self.assertEqual(etas, sorted(etas))                      # ETAs increase along the route
            self.assertAlmostEqual(r["low_miles"] + r["moderate_miles"] + r["high_miles"] + r["severe_miles"]
                                   + r["no_travel_miles"] + r["unknown_miles"], r["distance_miles"], delta=1.0)
            for c in cps:
                if c["risk"] is not None:
                    self.assertEqual(c["risk"], max(c["factors"].values()))

    def test_recommendation_follows_priority_order(self):
        t = self.create()
        routes = t["routes"]
        key = lambda r: (r["has_no_travel"], r["severe_miles"], r["high_miles"],
                         r["average_risk"] if r["average_risk"] is not None else 9, r["duration_min"])
        best = min(routes, key=key)
        rec = [r for r in routes if r["is_recommended"]]
        self.assertEqual(len(rec), 1)
        self.assertEqual(rec[0]["id"], best["id"])
        self.assertEqual(sorted(r["rank"] for r in routes), [1, 2, 3])
        self.assertEqual(t["recommendation"]["safe"], not best["has_no_travel"])
        self.assertTrue(t["recommendation"]["reason"])

    def test_heatmap_endpoint(self):
        t = self.create()
        rid = t["routes"][0]["id"]
        h = self.api.get(f"/api/trips/{t['id']}/heatmap/?route={rid}").json()
        self.assertEqual(len(h["points"]), len(t["routes"][0]["checkpoints"]))
        self.assertEqual(len(h["points"][0]["hours"]), 49)
        self.assertEqual(len(h["points"][0]["hours"][0]), 7)

    def test_history_detail_delete_and_isolation(self):
        t = self.create()
        self.assertEqual(len(self.api.get("/api/trips/").json()["results"]), 1)
        self.assertEqual(self.api.get(f"/api/trips/{t['id']}/").status_code, 200)
        other = APIClient(HTTP_X_CLIENT_ID="someone-else-99")
        self.assertEqual(other.get(f"/api/trips/{t['id']}/").status_code, 404)
        self.assertEqual(other.get("/api/trips/").json()["results"], [])
        self.assertEqual(self.api.delete(f"/api/trips/{t['id']}/").status_code, 204)
        self.assertEqual(self.api.get("/api/trips/").json()["results"], [])

    def test_validation(self):
        for bad in ({"interval_miles": 15}, {"load_lbs": 0}, {"load_lbs": 999999},
                    {"destination": CHI}, {"departure_time": "nonsense"},
                    {"departure_time": (timezone.now() - timedelta(days=2)).isoformat()}):
            r = self.api.post("/api/trips/", self.payload(**bad), format="json")
            self.assertEqual(r.status_code, 400, bad)
            self.assertEqual(r.json()["error"]["code"], "validation_error")
        self.assertEqual(APIClient().post("/api/trips/", self.payload(), format="json").status_code, 400)

    def test_too_many_checkpoints_rejected(self):
        r = self.api.post("/api/trips/", self.payload(interval_miles=10,
                          origin={"place_id": "sample-nyc", "description": "New York, NY, USA"},
                          destination={"place_id": "sample-la", "description": "Los Angeles, CA, USA"}), format="json")
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["error"]["code"], "too_many_checkpoints")

    def test_eta_beyond_forecast_window_is_unavailable_not_fabricated(self):
        t = self.create(departure_time=(timezone.now() + timedelta(hours=70)).isoformat())
        for r in t["routes"]:
            for c in r["checkpoints"]:
                self.assertFalse(c["weather_available"])
                self.assertIsNone(c["wind_mph"])
                self.assertIsNone(c["risk"])
                self.assertIn("48-hour", c["unavailable_reason"])
            self.assertIsNone(r["average_risk"])
        self.assertFalse(t["recommendation"]["safe"])

    def test_weather_outage_degrades_gracefully(self):
        err = ExternalAPIError("rate_limited", "OpenWeather rate limit reached.", 429)
        with mock.patch("trips.services.weather.hourly_series", side_effect=err):
            t = self.create()
        self.assertTrue(any("Weather unavailable" in n for n in t["notes"]))
        self.assertFalse(t["recommendation"]["safe"])
        self.assertTrue(all(not c["weather_available"] for r in t["routes"] for c in r["checkpoints"]))

    def test_autocomplete(self):
        self.assertEqual(self.api.get("/api/places/autocomplete/?q=chi").json()["results"][0]["place_id"], "sample-chicago")
        self.assertEqual(self.api.get("/api/places/autocomplete/?q=c").json()["results"], [])

    def test_health(self):
        h = self.api.get("/api/health/").json()
        self.assertEqual((h["status"], h["data_source"]), ("ok", "sample"))


@override_settings(USE_SAMPLE_DATA=False, GOOGLE_MAPS_SERVER_API_KEY="your_google_server_key_here")
class LiveModeWithoutKeysTests(TestCase):
    def test_clear_error_when_keys_missing(self):
        api = APIClient(HTTP_X_CLIENT_ID=CID)
        r = api.post("/api/trips/", {"origin": CHI, "destination": DEN, "load_lbs": 1000, "interval_miles": 25,
                                     "departure_time": (timezone.now() + timedelta(hours=1)).isoformat()}, format="json")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["error"]["code"], "not_configured")
