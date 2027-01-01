from django.db import connection, transaction
from django.db.models import ProtectedError
from drf_spectacular.utils import extend_schema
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
from .serializers import (
    BuildingSerializer,
    InitialBuildingSetupResponseSerializer,
    InitialBuildingSetupSerializer,
    UnitSerializer,
    ZoneSerializer,
)

INITIAL_SETUP_LOCK_ID = 731204611


class InitialBuildingSetupView(generics.GenericAPIView):
    permission_classes = (HasAppPermission,)
    required_permission = Permission.MANAGE_BUILDINGS
    serializer_class = InitialBuildingSetupSerializer

    def get_permissions(self):
        return [HasAppPermission(self.required_permission)]

    @extend_schema(
        request=InitialBuildingSetupSerializer,
        responses={201: InitialBuildingSetupResponseSerializer, 409: None},
        operation_id="initial_building_setup_create",
        summary="Configura el primer edificio de la instalación",
    )
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_xact_lock(%s)", [INITIAL_SETUP_LOCK_ID]
                    )
            if Building.objects.exists():
                return Response(
                    {"detail": "La configuración inicial ya fue completada."},
                    status=status.HTTP_409_CONFLICT,
                )

            zone = Zone.objects.create(name=serializer.validated_data["zone_name"])
            building = Building.objects.create(
                name=serializer.validated_data["building_name"],
                address=serializer.validated_data["address"],
                floors=serializer.validated_data["floors"],
                zone=zone,
            )
            building.users.add(request.user)

        response_serializer = InitialBuildingSetupResponseSerializer(
            {"zone": zone, "building": building}
        )
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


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
