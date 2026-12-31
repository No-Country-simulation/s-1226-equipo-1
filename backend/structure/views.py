from django.db.models import ProtectedError
from rest_framework import generics, status
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import (
    HasAppPermission,
    Permission,
    ViewManagePermissionMixin,
)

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


class BuildingListView(ViewManagePermissionMixin, generics.ListCreateAPIView):
    view_permission = Permission.VIEW_BUILDINGS
    manage_permission = Permission.MANAGE_BUILDINGS
    queryset = Building.objects.all()
    serializer_class = BuildingSerializer

    def get_queryset(self):
        return Building.objects.filter(users=self.request.user)

    def perform_create(self, serializer):
        building = serializer.save()
        building.users.add(self.request.user)


class BuildingDetailView(
    ViewManagePermissionMixin, generics.RetrieveUpdateDestroyAPIView
):
    view_permission = Permission.VIEW_BUILDINGS
    manage_permission = Permission.MANAGE_BUILDINGS
    queryset = Building.objects.all()
    serializer_class = BuildingSerializer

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


class ScopedUnitMixin:
    view_permission = Permission.VIEW_UNITS
    manage_permission = Permission.MANAGE_UNITS
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [HasAppPermission(self.view_permission)]
        return [HasAppPermission(self.manage_permission)]

    def get_queryset(self):
        if getattr(self.request.user, "role", None) == User.Role.RESIDENT:
            return Unit.objects.filter(
                resident_relationships__user=self.request.user,
                resident_relationships__is_active=True,
            ).distinct()
        return Unit.objects.filter(building__users=self.request.user)

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)
        # The API docs are generated without a logged-in user.
        if getattr(self, "swagger_fake_view", False):
            return serializer
        target = getattr(serializer, "child", serializer)
        target.fields["building"].queryset = Building.objects.filter(
            users=self.request.user
        )
        return serializer


class UnitListView(ScopedUnitMixin, generics.ListCreateAPIView):
    pass


class UnitDetailView(ScopedUnitMixin, generics.RetrieveUpdateDestroyAPIView):
    pass
