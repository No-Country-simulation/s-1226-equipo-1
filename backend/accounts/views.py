# Create your views here.
from rest_framework import generics

from .models import User
from .permissions import HasAppPermission, Permission
from .serializers import UserAdminSerializer


class UserListView(generics.ListAPIView):
    queryset = User.objects.all().order_by("id")
    serializer_class = UserAdminSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]


class UserDetailView(generics.RetrieveUpdateAPIView):
    queryset = User.objects.all().order_by("id")
    serializer_class = UserAdminSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]
