from django.db.models import ProtectedError
from rest_framework import generics, status
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response

from accounts.permissions import Permission, ViewManagePermissionMixin

from .models import Building, Unit, Zone
from .serializers import BuildingSerializer, UnitSerializer, ZoneSerializer


class ZoneListView(ViewManagePermissionMixin, generics.ListCreateAPIView):
    view_permission = Permission.VIEW_ZONES
    manage_permission = Permission.MANAGE_ZONES
    queryset = Zone.objects.all()
    serializer_class = ZoneSerializer

    def get_queryset(self):
        return Zone.objects.filter(buildings__users=self.request.user).distinct()


class ZoneDetailView(ViewManagePermissionMixin, generics.RetrieveUpdateDestroyAPIView):
    view_permission = Permission.VIEW_ZONES
    manage_permission = Permission.MANAGE_ZONES
    queryset = Zone.objects.all()
    serializer_class = ZoneSerializer

    def get_queryset(self):
        return Zone.objects.filter(buildings__users=self.request.user).distinct()

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete a zone that has buildings."},
                status=status.HTTP_409_CONFLICT,
            )


class BuildingListView(generics.ListCreateAPIView):
    view_permission = Permission.VIEW_BUILDINGS
    manage_permission = Permission.MANAGE_BUILDINGS
    queryset = Building.objects.all()
    serializer_class = BuildingSerializer

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [HasAppPermission(self.view_permission)]
        return [HasAppPermission(self.manage_permission)]

    def get_queryset(self):
        return Building.objects.filter(users=self.request.user)


class BuildingDetailView(generics.RetrieveUpdateDestroyAPIView):
    view_permission = Permission.VIEW_BUILDINGS
    manage_permission = Permission.MANAGE_BUILDINGS
    queryset = Building.objects.all()
    serializer_class = BuildingSerializer

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [HasAppPermission(self.view_permission)]
        return [HasAppPermission(self.manage_permission)]

    def get_queryset(self):
        return Building.objects.filter(users=self.request.user)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete a building that has units."},
                status=status.HTTP_409_CONFLICT,
            )


class UnitListView(generics.ListCreateAPIView):
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer


class UnitDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer
