from django.urls import path

from .views import (
    AccessRecordDetailView,
    AccessRecordListView,
    AuthorizationListCreateSchemaView,
    CheckInView,
    CheckOutView,
)

urlpatterns = [
    path(
        "access/authorizations/",
        AuthorizationListCreateSchemaView.as_view(),
        name="access-authorization-list",
    ),
    path(
        "access/records/check-in/", CheckInView.as_view(), name="access-record-check-in"
    ),
    path(
        "access/records/<int:pk>/check-out/",
        CheckOutView.as_view(),
        name="access-record-check-out",
    ),
    path("access/records/", AccessRecordListView.as_view(), name="access-record-list"),
    path(
        "access/records/<int:pk>/",
        AccessRecordDetailView.as_view(),
        name="access-record-detail",
    ),
]
