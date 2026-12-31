from django.urls import path

from .views import BuildingEventDetailView, BuildingEventListCreateView

urlpatterns = [
    path(
        "building-events/",
        BuildingEventListCreateView.as_view(),
        name="building-event-list",
    ),
    path(
        "building-events/<int:pk>/",
        BuildingEventDetailView.as_view(),
        name="building-event-detail",
    ),
]
