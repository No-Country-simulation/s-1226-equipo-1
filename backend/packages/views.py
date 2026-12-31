from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import Permission, ViewManagePermissionMixin

from .models import Package
from .serializers import (
    PackageCreateSerializer,
    PackageSerializer,
    PackageUpdateSerializer,
    package_search,
    scoped_package_fields,
)

PACKAGE_FILTERS = [
    OpenApiParameter("building", int, OpenApiParameter.QUERY),
    OpenApiParameter("unit", int, OpenApiParameter.QUERY),
    OpenApiParameter("recipient", int, OpenApiParameter.QUERY),
    OpenApiParameter(
        "status", str, OpenApiParameter.QUERY, enum=["pending", "delivered"]
    ),
    OpenApiParameter(
        "search",
        str,
        OpenApiParameter.QUERY,
        description="Busca guía, paquetería, descripción, destinatario o unidad.",
    ),
]


class PackagePagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 100


class PackageListCreateView(ViewManagePermissionMixin, generics.ListCreateAPIView):
    view_permission = Permission.VIEW_PACKAGES
    manage_permission = Permission.MANAGE_PACKAGES
    serializer_class = PackageSerializer
    pagination_class = PackagePagination

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PackageCreateSerializer
        return PackageSerializer

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)
        if self.request.method == "POST" and not getattr(
            self, "swagger_fake_view", False
        ):
            for field_name, queryset in scoped_package_fields(self.request).items():
                serializer.fields[field_name].queryset = queryset
        return serializer

    def get_queryset(self):
        queryset = Package.objects.select_related(
            "building", "unit", "recipient", "received_by", "delivered_by"
        )
        if self.request.user.role == User.Role.RESIDENT:
            queryset = queryset.filter(
                recipient=self.request.user,
                unit__resident_relationships__user=self.request.user,
                unit__resident_relationships__is_active=True,
            )
        else:
            queryset = queryset.filter(building__in=self.request.user.buildings.all())

        params = self.request.query_params
        if params.get("building"):
            building_id = serializers.IntegerField(min_value=1).run_validation(
                params["building"]
            )
            queryset = queryset.filter(building_id=building_id)
        if params.get("unit"):
            unit_id = serializers.IntegerField(min_value=1).run_validation(
                params["unit"]
            )
            queryset = queryset.filter(unit_id=unit_id)
        if params.get("recipient"):
            recipient_id = serializers.IntegerField(min_value=1).run_validation(
                params["recipient"]
            )
            queryset = queryset.filter(recipient_id=recipient_id)
        state = params.get("status")
        if state == "pending":
            queryset = queryset.filter(delivered_at__isnull=True)
        elif state == "delivered":
            queryset = queryset.filter(delivered_at__isnull=False)
        elif state:
            raise ValidationError({"status": "Usa pending o delivered."})
        search = params.get("search", "").strip()
        if search:
            queryset = package_search(queryset, search)
        return queryset

    @extend_schema(parameters=PACKAGE_FILTERS)
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        request=PackageCreateSerializer,
        responses={201: PackageSerializer},
        description=(
            "Registra la recepción. El backend asigna received_by y received_at; "
            "el paquete queda pending hasta que se registre la entrega."
        ),
    )
    def post(self, request, *args, **kwargs):
        input_serializer = PackageCreateSerializer(
            data=request.data, context=self.get_serializer_context()
        )
        for field_name, queryset in scoped_package_fields(request).items():
            input_serializer.fields[field_name].queryset = queryset
        input_serializer.is_valid(raise_exception=True)
        package = input_serializer.save()
        return Response(PackageSerializer(package).data, status=status.HTTP_201_CREATED)


class PackageDetailView(ViewManagePermissionMixin, APIView):
    view_permission = Permission.VIEW_PACKAGES
    manage_permission = Permission.MANAGE_PACKAGES

    def get_package(self, request, pk):
        queryset = Package.objects.select_related(
            "building", "unit", "recipient", "received_by", "delivered_by"
        )
        if request.user.role == User.Role.RESIDENT:
            queryset = queryset.filter(recipient=request.user)
        else:
            queryset = queryset.filter(building__in=request.user.buildings.all())
        package = queryset.filter(pk=pk).first()
        if package is None:
            raise NotFound("El paquete no existe o está fuera de tu alcance.")
        return package

    @extend_schema(responses={200: PackageSerializer})
    def get(self, request, pk):
        return Response(PackageSerializer(self.get_package(request, pk)).data)

    @extend_schema(
        request=PackageUpdateSerializer,
        responses={200: PackageSerializer},
        description="Solo permite corregir paquetería, guía y descripción antes de la entrega.",
    )
    def patch(self, request, pk):
        package = self.get_package(request, pk)
        serializer = PackageUpdateSerializer(package, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        package = serializer.save()
        return Response(PackageSerializer(package).data)


class PackageDeliveryView(ViewManagePermissionMixin, APIView):
    view_permission = Permission.VIEW_PACKAGES
    manage_permission = Permission.MANAGE_PACKAGES

    @extend_schema(
        request=None,
        responses={200: PackageSerializer, 404: None, 409: None},
        description=(
            "Confirma la entrega al destinatario. Solo se puede completar una vez; "
            "el usuario autenticado y la hora quedan registrados."
        ),
    )
    def post(self, request, pk):
        with transaction.atomic():
            package = (
                Package.objects.select_for_update()
                .filter(pk=pk, building__in=request.user.buildings.all())
                .first()
            )
            if package is None:
                raise NotFound("El paquete no existe o está fuera de tu alcance.")
            if package.delivered_at is not None:
                return Response(
                    {"detail": "El paquete ya fue entregado."},
                    status=status.HTTP_409_CONFLICT,
                )
            package.delivered_by = request.user
            package.delivered_at = timezone.now()
            package.save(update_fields=["delivered_by", "delivered_at"])
        return Response(PackageSerializer(package).data)
