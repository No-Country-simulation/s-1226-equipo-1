from django.urls import path

from .views import (
    InvitationActivateView,
    InvitationCreateView,
    UserDetailView,
    UserListView,
)

urlpatterns = [
    path("users/", UserListView.as_view(), name="user-list"),
    path("users/<int:pk>/", UserDetailView.as_view(), name="user-detail"),
    path("invitations/", InvitationCreateView.as_view(), name="invitation-create"),
    path(
        "invitations/activate/",
        InvitationActivateView.as_view(),
        name="invitation-activate",
    ),
]
