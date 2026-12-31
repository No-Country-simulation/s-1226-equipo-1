from typing import ClassVar

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import HasAppPermission, Permission

from .models import BuildingEvent
from .serializers import (
    BuildingEventCreateSerializer,
    BuildingEventSerializer,
    BuildingEventUpdateSerializer,
)

EVENT_FILTERS = [
    OpenApiParameter("building", int, OpenApiParameter.QUERY),
    OpenApiParameter("unit", int, OpenApiParameter.QUERY),
    OpenApiParameter(
        "event_type", str, OpenApiParameter.QUERY, enum=["move", "common_area"]
    ),
    OpenApiParameter(
        "status",
        str,
        OpenApiParameter.QUERY,
        enum=["requested", "scheduled", "completed", "cancelled"],
    ),
]


class EventPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 100


class BuildingEventListCreateView(generics.ListCreateAPIView):
    serializer_class = BuildingEventSerializer
    pagination_class = EventPagination

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            permission = Permission.VIEW_BUILDING_EVENTS
        elif self.request.user.is_authenticated and (
            self.request.user.role == User.Role.RESIDENT
        ):
            permission = Permission.REQUEST_COMMON_AREAS
        else:
            permission = Permission.MANAGE_BUILDING_EVENTS
        return [HasAppPermission(permission)]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return BuildingEventCreateSerializer
        return BuildingEventSerializer

    def get_queryset(self):
        queryset = BuildingEvent.objects.select_related(
            "building", "unit", "created_by", "updated_by"
        )
        if self.request.user.role == User.Role.RESIDENT:
            queryset = queryset.filter(
                created_by=self.request.user,
                unit__resident_relationships__user=self.request.user,
                unit__resident_relationships__is_active=True,
            )
        else:
            queryset = queryset.filter(building__in=self.request.user.buildings.all())
        params = self.request.query_params
        self._validate_filters(params)
        if params.get("building"):
            queryset = queryset.filter(building_id=int(params["building"]))
        if params.get("unit"):
            queryset = queryset.filter(unit_id=int(params["unit"]))
        if params.get("event_type"):
            queryset = queryset.filter(event_type=params["event_type"])
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        return queryset

    @extend_schema(parameters=EVENT_FILTERS)
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @staticmethod
    def _validate_filters(params):
        for name in ("building", "unit"):
            value = params.get(name)
            if value:
                try:
                    int_value = int(value)
                except ValueError as error:
                    raise ValidationError(
                        {name: "Usa un identificador numérico positivo."}
                    ) from error
                if int_value < 1:
                    raise ValidationError(
                        {name: "Usa un identificador numérico positivo."}
                    )
        if (
            params.get("event_type")
            and params["event_type"] not in BuildingEvent.EventType.values
        ):
            raise ValidationError({"event_type": "Usa move o common_area."})
        if params.get("status") and params["status"] not in BuildingEvent.Status.values:
            raise ValidationError({"status": "El estado no es válido."})

    @extend_schema(
        request=BuildingEventCreateSerializer,
        responses={201: BuildingEventSerializer},
        description=(
            "Los residentes pueden solicitar un área común. Seguridad y "
            "administración pueden registrar mudanzas o usos sin solicitud previa."
        ),
    )
    def post(self, request, *args, **kwargs):
        serializer = BuildingEventCreateSerializer(
            data=request.data, context=self.get_serializer_context()
        )
        serializer.is_valid(raise_exception=True)
        event = serializer.save()
        return Response(
            BuildingEventSerializer(event).data, status=status.HTTP_201_CREATED
        )


class BuildingEventDetailView(generics.RetrieveUpdateAPIView):
    http_method_names: ClassVar[list[str]] = ["get", "patch", "head", "options"]
    serializer_class = BuildingEventSerializer
    queryset = BuildingEvent.objects.select_related(
        "building", "unit", "created_by", "updated_by"
    )

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            permission = Permission.VIEW_BUILDING_EVENTS
        else:
            permission = Permission.MANAGE_BUILDING_EVENTS
        return [HasAppPermission(permission)]

    def get_queryset(self):
        if self.request.user.role == User.Role.RESIDENT:
            return self.queryset.filter(created_by=self.request.user)
        return self.queryset.filter(building__in=self.request.user.buildings.all())

    def get_serializer_class(self):
        if self.request.method in SAFE_METHODS:
            return BuildingEventSerializer
        return BuildingEventUpdateSerializer

    @extend_schema(
        request=BuildingEventUpdateSerializer,
        responses={200: BuildingEventSerializer},
        description="Actualiza el estado y las observaciones con una transición permitida.",
    )
    def patch(self, request, *args, **kwargs):
        event = self.get_object()
        serializer = BuildingEventUpdateSerializer(
            event,
            data=request.data,
            partial=True,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)
        event = serializer.save()
        return Response(BuildingEventSerializer(event).data)
