from django.urls import path

from .views import BuildingDetailView, BuildingListView, ZoneDetailView, ZoneListView

urlpatterns = [
    path("buildings/", BuildingListView.as_view(), name="building-list"),
    path("buildings/<int:pk>/", BuildingDetailView.as_view(), name="building-detail"),
    path("zones/", ZoneListView.as_view(), name="zone-list"),
    path("zones/<int:pk>/", ZoneDetailView.as_view(), name="zone-detail"),
]
