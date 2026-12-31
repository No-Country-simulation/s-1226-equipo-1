from django.db import transaction
from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import HasAppPermission, Permission

from .models import MaintenanceTicket, TicketHistory
from .serializers import (
    MaintenanceTicketCreateSerializer,
    MaintenanceTicketSerializer,
    TicketAssignmentSerializer,
    TicketCloseSerializer,
    TicketUpdateSerializer,
)

TICKET_FILTERS = [
    OpenApiParameter("building", int, OpenApiParameter.QUERY),
    OpenApiParameter("unit", int, OpenApiParameter.QUERY),
    OpenApiParameter(
        "status", str, OpenApiParameter.QUERY, enum=["open", "in_progress", "closed"]
    ),
    OpenApiParameter(
        "search", str, OpenApiParameter.QUERY, description="Busca título o ubicación."
    ),
]


class TicketPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 100


def ticket_scope(user):
    queryset = MaintenanceTicket.objects.select_related(
        "building", "unit", "created_by", "assigned_to", "closed_by"
    )
    if user.role == User.Role.RESIDENT:
        return (
            queryset.filter(created_by=user)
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
            .distinct()
        )
    if user.role == User.Role.MAINTENANCE:
        return queryset.filter(assigned_to=user)
    return queryset.filter(building__in=user.buildings.all())


class MaintenanceTicketListCreateView(generics.ListCreateAPIView):
    serializer_class = MaintenanceTicketSerializer
    pagination_class = TicketPagination

    def get_permissions(self):
        permission = (
            Permission.CREATE_TICKETS
            if self.request.method == "POST"
            else Permission.VIEW_TICKETS
        )
        return [HasAppPermission(permission)]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return MaintenanceTicketCreateSerializer
        return MaintenanceTicketSerializer

    def get_queryset(self):
        queryset = ticket_scope(self.request.user)
        params = self.request.query_params
        for field in ("building", "unit"):
            value = params.get(field)
            if value:
                try:
                    number = int(value)
                except ValueError as error:
                    raise ValidationError(
                        {field: "Usa un identificador numérico positivo."}
                    ) from error
                if number < 1:
                    raise ValidationError(
                        {field: "Usa un identificador numérico positivo."}
                    )
                queryset = queryset.filter(**{f"{field}_id": number})
        if params.get("status"):
            if params["status"] not in MaintenanceTicket.Status.values:
                raise ValidationError({"status": "El estado no es válido."})
            queryset = queryset.filter(status=params["status"])
        if params.get("search"):
            queryset = queryset.filter(
                Q(title__icontains=params["search"])
                | Q(location__icontains=params["search"])
            )
        return queryset

    @extend_schema(parameters=TICKET_FILTERS)
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        request=MaintenanceTicketCreateSerializer,
        responses={201: MaintenanceTicketSerializer},
        description=(
            "Crea un ticket abierto. Residentes y seguridad pueden reportar; "
            "la ubicación es una unidad o un área común."
        ),
    )
    def post(self, request, *args, **kwargs):
        serializer = MaintenanceTicketCreateSerializer(
            data=request.data, context=self.get_serializer_context()
        )
        serializer.is_valid(raise_exception=True)
        ticket = serializer.save()
        return Response(
            MaintenanceTicketSerializer(
                ticket, context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED,
        )


class MaintenanceTicketDetailView(APIView):
    def get_permissions(self):
        return [HasAppPermission(Permission.VIEW_TICKETS)]

    @extend_schema(responses={200: MaintenanceTicketSerializer})
    def get(self, request, pk):
        ticket = ticket_scope(request.user).filter(pk=pk).first()
        if ticket is None:
            raise NotFound("El ticket no existe o está fuera de tu alcance.")
        return Response(
            MaintenanceTicketSerializer(ticket, context={"request": request}).data
        )


class TicketAssignmentView(APIView):
    def get_permissions(self):
        return [HasAppPermission(Permission.ASSIGN_TICKETS)]

    @extend_schema(
        request=TicketAssignmentSerializer,
        responses={200: MaintenanceTicketSerializer},
        description=(
            "Asigna una cuenta interna de mantenimiento o escribe el nombre de un "
            "proveedor externo. La asignación inicia el trabajo."
        ),
    )
    def post(self, request, pk):
        with transaction.atomic():
            ticket = (
                ticket_scope(request.user)
                .select_for_update(of=("self",))
                .filter(pk=pk)
                .first()
            )
            if ticket is None:
                raise NotFound("El ticket no existe o está fuera de tu alcance.")
            if ticket.status == MaintenanceTicket.Status.CLOSED:
                raise ValidationError(
                    {"status": "No se puede asignar un ticket cerrado."}
                )
            serializer = TicketAssignmentSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            assigned_to = serializer.validated_data.get("assigned_to")
            assignee_name = serializer.validated_data.get("assignee_name", "")
            if (
                assigned_to
                and not assigned_to.buildings.filter(pk=ticket.building_id).exists()
            ):
                raise ValidationError(
                    {
                        "assigned_to": "El usuario de mantenimiento no está asignado al edificio."
                    }
                )
            old_status = ticket.status
            ticket.assigned_to = assigned_to
            ticket.assignee_name = assignee_name or assigned_to.get_full_name()
            ticket.status = MaintenanceTicket.Status.IN_PROGRESS
            ticket.save(
                update_fields=["assigned_to", "assignee_name", "status", "updated_at"]
            )
            TicketHistory.objects.create(
                ticket=ticket,
                actor=request.user,
                status_from=old_status,
                status_to=ticket.status,
                comment=f"Asignado a {ticket.assignee_name}.",
            )
        return Response(
            MaintenanceTicketSerializer(ticket, context={"request": request}).data
        )


class TicketUpdateView(APIView):
    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_TICKETS)]

    @extend_schema(
        request=TicketUpdateSerializer,
        responses={201: MaintenanceTicketSerializer},
        description="Agrega una nota al historial. El personal de mantenimiento solo puede publicar notas internas.",
    )
    def post(self, request, pk):
        with transaction.atomic():
            ticket = (
                ticket_scope(request.user)
                .select_for_update(of=("self",))
                .filter(pk=pk)
                .first()
            )
            if ticket is None:
                raise NotFound("El ticket no existe o no está asignado a tu cuenta.")
            if ticket.status == MaintenanceTicket.Status.CLOSED:
                raise ValidationError(
                    {"status": "No se puede actualizar un ticket cerrado."}
                )
            serializer = TicketUpdateSerializer(
                data=request.data, context={"request": request}
            )
            serializer.is_valid(raise_exception=True)
            TicketHistory.objects.create(
                ticket=ticket, actor=request.user, **serializer.validated_data
            )
            ticket.save(update_fields=["updated_at"])
        return Response(
            MaintenanceTicketSerializer(ticket, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class TicketCloseView(APIView):
    def get_permissions(self):
        return [HasAppPermission(Permission.CLOSE_TICKETS)]

    @extend_schema(
        request=TicketCloseSerializer,
        responses={200: MaintenanceTicketSerializer},
        description="Cierra un ticket en progreso y exige documentar la solución.",
    )
    def post(self, request, pk):
        with transaction.atomic():
            ticket = (
                ticket_scope(request.user)
                .select_for_update(of=("self",))
                .filter(pk=pk)
                .first()
            )
            if ticket is None:
                raise NotFound("El ticket no existe o está fuera de tu alcance.")
            if ticket.status != MaintenanceTicket.Status.IN_PROGRESS:
                raise ValidationError(
                    {"status": "Solo se puede cerrar un ticket en progreso."}
                )
            serializer = TicketCloseSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            old_status = ticket.status
            ticket.close(request.user, serializer.validated_data["solution"])
            ticket.save(
                update_fields=[
                    "status",
                    "solution",
                    "closed_by",
                    "closed_at",
                    "updated_at",
                ]
            )
            TicketHistory.objects.create(
                ticket=ticket,
                actor=request.user,
                status_from=old_status,
                status_to=ticket.status,
                comment=ticket.solution,
                visibility=TicketHistory.Visibility.PUBLIC,
            )
        return Response(
            MaintenanceTicketSerializer(ticket, context={"request": request}).data
        )
