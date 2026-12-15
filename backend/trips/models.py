from django.db import models


class Trip(models.Model):
    class Source(models.TextChoices):
        LIVE = "live"
        SAMPLE = "sample"

    client_id = models.CharField(max_length=64, db_index=True)
    origin_text = models.CharField(max_length=300)
    origin_place_id = models.CharField(max_length=300)
    origin_lat = models.FloatField()
    origin_lng = models.FloatField()
    destination_text = models.CharField(max_length=300)
    destination_place_id = models.CharField(max_length=300)
    destination_lat = models.FloatField()
    destination_lng = models.FloatField()
    departure_time = models.DateTimeField()
    load_lbs = models.PositiveIntegerField()
    interval_miles = models.PositiveSmallIntegerField()
    data_source = models.CharField(max_length=10, choices=Source.choices)
    forecast_base = models.DateTimeField(help_text="Forecast hour 0 for the heatmap slider.")
    recommended_route = models.ForeignKey("Route", null=True, on_delete=models.SET_NULL, related_name="+")
    recommendation = models.JSONField(default=dict)
    notes = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Route(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="routes")
    index = models.PositiveSmallIntegerField()
    label = models.CharField(max_length=20)
    distance_miles = models.FloatField()
    duration_min = models.FloatField()
    polyline = models.TextField()
    low_miles = models.FloatField(default=0)
    moderate_miles = models.FloatField(default=0)
    high_miles = models.FloatField(default=0)
    severe_miles = models.FloatField(default=0)
    no_travel_miles = models.FloatField(default=0)
    unknown_miles = models.FloatField(default=0)
    average_risk = models.FloatField(null=True)
    has_no_travel = models.BooleanField(default=False)
    rank = models.PositiveSmallIntegerField(default=0)
    is_recommended = models.BooleanField(default=False)

    class Meta:
        ordering = ["index"]
        constraints = [models.UniqueConstraint(fields=["trip", "index"], name="uniq_route_index")]


class Checkpoint(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="checkpoints")
    seq = models.PositiveSmallIntegerField()
    mile = models.FloatField()
    lat = models.FloatField()
    lng = models.FloatField()
    eta = models.DateTimeField()
    weather_available = models.BooleanField(default=False)
    wind_mph = models.FloatField(null=True)
    rain_in_hr = models.FloatField(null=True)
    snow_in_hr = models.FloatField(null=True)
    risk = models.PositiveSmallIntegerField(null=True)
    risk_label = models.CharField(max_length=12, blank=True)
    factors = models.JSONField(default=dict)
    unavailable_reason = models.CharField(max_length=200, blank=True)
    # Hourly forecast 0..48 for the heatmap: [wind, rain, snow, risk, wind_lvl, rain_lvl, snow_lvl] | null
    hourly = models.JSONField(null=True)

    class Meta:
        ordering = ["seq"]
        constraints = [models.UniqueConstraint(fields=["route", "seq"], name="uniq_checkpoint_seq")]
