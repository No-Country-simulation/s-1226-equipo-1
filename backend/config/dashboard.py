from datetime import datetime

from django.db.models import Q, QuerySet
from django.db.models.functions import Coalesce
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import HasAppPermission, Permission
from maintenance.models import MaintenanceTicket
from operations.models import BuildingEvent
from packages.models import Package
from structure.models import Building


class DashboardBuildingSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class DashboardActivitySerializer(serializers.Serializer):
    type = serializers.ChoiceField(
        choices=["package", "move", "common_area", "maintenance_ticket"]
    )
    id = serializers.IntegerField()
    title = serializers.CharField()
    status = serializers.CharField()
    occurred_at = serializers.DateTimeField()
    building = DashboardBuildingSerializer()
    unit = DashboardBuildingSerializer(allow_null=True)


class DashboardSummarySerializer(serializers.Serializer):
    pending_packages = serializers.IntegerField(allow_null=True)
    pending_common_area_requests = serializers.IntegerField(allow_null=True)
    upcoming_moves = serializers.IntegerField(allow_null=True)
    open_maintenance_tickets = serializers.IntegerField(allow_null=True)


class DashboardSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=User.Role.choices)
    initial_setup_required = serializers.BooleanField()
    buildings = DashboardBuildingSerializer(many=True)
    summary = DashboardSummarySerializer()
    recent_activity = DashboardActivitySerializer(many=True)


class DashboardSummaryView(APIView):
    permission_classes = (IsAuthenticated,)

    def get_permissions(self):
        return [IsAuthenticated(), HasAppPermission(Permission.VIEW_DASHBOARD)]

    @extend_schema(
        operation_id="dashboard_summary_retrieve",
        summary="Resumen del dashboard para el usuario autenticado",
        responses={200: DashboardSerializer},
        description=(
            "Devuelve contadores, edificios visibles y actividad reciente dentro del "
            "alcance del usuario. Los contadores no autorizados para el rol son null. "
            "Las visitas no se incluyen porque este backend todavía no tiene un modelo "
            "de visitas integrado."
        ),
    )
    def get(self, request):
        user = request.user
        package_scope, event_scope, ticket_scope = self._scopes(user)
        buildings = self._buildings(user, ticket_scope)

        if user.role == User.Role.MAINTENANCE:
            pending_packages = None
            pending_common_area_requests = None
            upcoming_moves = None
        else:
            pending_packages = package_scope.filter(delivered_at__isnull=True).count()
            pending_common_area_requests = event_scope.filter(
                event_type=BuildingEvent.EventType.COMMON_AREA,
                status=BuildingEvent.Status.REQUESTED,
            ).count()
            upcoming_moves = (
                event_scope.filter(
                    event_type=BuildingEvent.EventType.MOVE,
                    status=BuildingEvent.Status.SCHEDULED,
                    starts_at__gte=timezone.now(),
                ).count()
                if user.role in {User.Role.ADMIN, User.Role.SECURITY}
                else None
            )

        open_tickets = ticket_scope.filter(
            status__in=[
                MaintenanceTicket.Status.OPEN,
                MaintenanceTicket.Status.IN_PROGRESS,
            ]
        ).count()

        return Response(
            {
                "role": user.role,
                "initial_setup_required": (
                    user.role == User.Role.ADMIN and not Building.objects.exists()
                ),
                "buildings": [
                    {"id": building.pk, "name": building.name} for building in buildings
                ],
                "summary": {
                    "pending_packages": pending_packages,
                    "pending_common_area_requests": pending_common_area_requests,
                    "upcoming_moves": upcoming_moves,
                    "open_maintenance_tickets": open_tickets,
                },
                "recent_activity": self._recent_activity(
                    package_scope, event_scope, ticket_scope
                ),
            }
        )

    @staticmethod
    def _scopes(user):
        if user.role == User.Role.RESIDENT:
            return (
                Package.objects.filter(
                    recipient=user,
                    unit__resident_relationships__user=user,
                    unit__resident_relationships__is_active=True,
                ),
                BuildingEvent.objects.filter(
                    created_by=user,
                    unit__resident_relationships__user=user,
                    unit__resident_relationships__is_active=True,
                ),
                MaintenanceTicket.objects.filter(created_by=user)
                .filter(
                    Q(
                        unit__resident_relationships__user=user,
                        unit__resident_relationships__is_active=True,
                    )
                    | Q(
                        unit__isnull=True,
                        building__units__resident_relationships__user=user,
                        building__units__resident_relationships__is_active=True,
                    )
                )
                .distinct(),
            )
        if user.role == User.Role.MAINTENANCE:
            empty_packages = Package.objects.none()
            empty_events = BuildingEvent.objects.none()
            return (
                empty_packages,
                empty_events,
                MaintenanceTicket.objects.filter(assigned_to=user),
            )

        building_ids = user.buildings.values("pk")
        return (
            Package.objects.filter(building_id__in=building_ids),
            BuildingEvent.objects.filter(building_id__in=building_ids),
            MaintenanceTicket.objects.filter(building_id__in=building_ids),
        )

    @staticmethod
    def _buildings(user, ticket_scope: QuerySet):
        if user.role == User.Role.RESIDENT:
            queryset = Building.objects.filter(
                units__resident_relationships__user=user,
                units__resident_relationships__is_active=True,
            )
        elif user.role == User.Role.MAINTENANCE:
            queryset = Building.objects.filter(maintenance_tickets__assigned_to=user)
        else:
            queryset = user.buildings.all()
        return queryset.order_by("name", "pk").distinct()

    @classmethod
    def _recent_activity(cls, packages, events, tickets):
        items = []
        for package in packages.select_related("building", "unit").order_by(
            "-received_at", "-pk"
        )[:10]:
            items.append(
                cls._activity(
                    "package",
                    package.pk,
                    f"Paquete {package.carrier}",
                    package.status,
                    package.received_at,
                    package.building,
                    package.unit,
                )
            )
        for event in (
            events.select_related("building", "unit")
            .annotate(activity_at=Coalesce("updated_at", "created_at"))
            .order_by("-activity_at", "-pk")[:10]
        ):
            title = (
                event.common_area_name
                if event.event_type == BuildingEvent.EventType.COMMON_AREA
                else "Mudanza"
            )
            items.append(
                cls._activity(
                    event.event_type,
                    event.pk,
                    title,
                    event.status,
                    event.activity_at,
                    event.building,
                    event.unit,
                )
            )
        for ticket in tickets.select_related("building", "unit").order_by(
            "-updated_at", "-pk"
        )[:10]:
            items.append(
                cls._activity(
                    "maintenance_ticket",
                    ticket.pk,
                    ticket.title,
                    ticket.status,
                    ticket.updated_at,
                    ticket.building,
                    ticket.unit,
                )
            )
        return sorted(items, key=lambda item: item["occurred_at"], reverse=True)[:10]

    @staticmethod
    def _activity(
        activity_type: str,
        item_id: int,
        title: str,
        state: str,
        occurred_at: datetime,
        building: Building,
        unit,
    ):
        return {
            "type": activity_type,
            "id": item_id,
            "title": title,
            "status": state,
            "occurred_at": occurred_at,
            "building": {"id": building.pk, "name": building.name},
            "unit": {"id": unit.pk, "name": unit.name} if unit else None,
        }
