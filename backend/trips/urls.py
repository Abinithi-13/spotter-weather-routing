from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.HealthView.as_view()),
    path("places/autocomplete/", views.AutocompleteView.as_view()),
    path("trips/", views.TripListCreateView.as_view()),
    path("trips/<int:pk>/", views.TripDetailView.as_view()),
    path("trips/<int:pk>/heatmap/", views.HeatmapView.as_view()),
]
