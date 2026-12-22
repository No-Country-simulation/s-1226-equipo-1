from django.urls import path

from .views import InvitationCreateView, UserDetailView, UserListView

urlpatterns = [
    path("users/", UserListView.as_view(), name="user-list"),
    path("users/<int:pk>/", UserDetailView.as_view(), name="user-detail"),
    path("invitations/", InvitationCreateView.as_view(), name="invitation-create"),
]
