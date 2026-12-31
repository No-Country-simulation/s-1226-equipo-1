from django.urls import path

from .views import (
    MaintenanceTicketDetailView,
    MaintenanceTicketListCreateView,
    TicketAssignmentView,
    TicketCloseView,
    TicketUpdateView,
)

urlpatterns = [
    path(
        "maintenance/tickets/",
        MaintenanceTicketListCreateView.as_view(),
        name="ticket-list",
    ),
    path(
        "maintenance/tickets/<int:pk>/",
        MaintenanceTicketDetailView.as_view(),
        name="ticket-detail",
    ),
    path(
        "maintenance/tickets/<int:pk>/assign/",
        TicketAssignmentView.as_view(),
        name="ticket-assign",
    ),
    path(
        "maintenance/tickets/<int:pk>/updates/",
        TicketUpdateView.as_view(),
        name="ticket-update",
    ),
    path(
        "maintenance/tickets/<int:pk>/close/",
        TicketCloseView.as_view(),
        name="ticket-close",
    ),
]
