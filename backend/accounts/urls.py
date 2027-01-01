from django.urls import path

from .views import (
    InvitationActivateView,
    InvitationCreateView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    UserDetailView,
    UserListView,
)

urlpatterns = [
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
