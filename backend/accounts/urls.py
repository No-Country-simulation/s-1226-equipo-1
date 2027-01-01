from django.urls import path

from .views import (
    AccessRequestCreateView,
    AccessRequestDetailView,
    AccessRequestListView,
    InvitationActivateView,
    InvitationCreateView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    UserDetailView,
    UserListView,
)

urlpatterns = [
    path("access-requests/", AccessRequestCreateView.as_view(), name="access-request-create"),
    path("admin/access-requests/", AccessRequestListView.as_view(), name="access-request-list"),
    path("admin/access-requests/<int:pk>/review/", AccessRequestDetailView.as_view(), name="access-request-review"),
    path("users/", UserListView.as_view(), name="user-list"),
    path("users/<int:pk>/", UserDetailView.as_view(), name="user-detail"),
    path(
        "auth/password-reset/",
        PasswordResetRequestView.as_view(),
        name="password-reset-request",
    ),
    path(
        "auth/password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path("invitations/", InvitationCreateView.as_view(), name="invitation-create"),
    path(
        "invitations/activate/",
        InvitationActivateView.as_view(),
        name="invitation-activate",
    ),
]
