from django.urls import path

from .views import (
    BuildingDetailView,
    BuildingListView,
    InitialBuildingSetupView,
    UnitDetailView,
    UnitListView,
    ZoneDetailView,
    ZoneListView,
)

urlpatterns = [
    path(
        "setup/initial-building/",
        InitialBuildingSetupView.as_view(),
        name="initial-building-setup",
    ),
    path("buildings/", BuildingListView.as_view(), name="building-list"),
    path("buildings/<int:pk>/", BuildingDetailView.as_view(), name="building-detail"),
    path("zones/", ZoneListView.as_view(), name="zone-list"),
    path("zones/<int:pk>/", ZoneDetailView.as_view(), name="zone-detail"),
    path("units/", UnitListView.as_view(), name="unit-list"),
    path("units/<int:pk>/", UnitDetailView.as_view(), name="unit-detail"),
]
