from django.db import IntegrityError, transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import Permission, ViewManagePermissionMixin

from .filters import filter_access_queryset
from .models import AccessAuthorization, AccessRecord
from .permissions import BuildingScopeMixin
from .serializers import (
    AccessAuthorizationSerializer,
    AccessRecordSerializer,
    CheckInSerializer,
    authorization_is_current,
)

FILTER_PARAMETERS = [
    OpenApiParameter("building", int, OpenApiParameter.QUERY),
    OpenApiParameter("unit", int, OpenApiParameter.QUERY),
    OpenApiParameter("visitor", str, OpenApiParameter.QUERY),
    OpenApiParameter(
        "date_from", str, OpenApiParameter.QUERY, description="YYYY-MM-DD"
    ),
    OpenApiParameter("date_to", str, OpenApiParameter.QUERY, description="YYYY-MM-DD"),
    OpenApiParameter(
        "status",
        str,
        OpenApiParameter.QUERY,
        description="Record: checked_in or checked_out; authorization: available or used.",
    ),
]


class AccessPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 100


class AuthorizationListCreateView(
    ViewManagePermissionMixin, BuildingScopeMixin, generics.ListCreateAPIView
):
    view_permission = Permission.VIEW_LOGBOOK
    manage_permission = Permission.EDIT_LOGBOOK
    serializer_class = AccessAuthorizationSerializer
    pagination_class = AccessPagination

    def get_queryset(self):
        queryset = AccessAuthorization.objects.filter(
            building__in=self.accessible_buildings()
        ).select_related("building", "unit", "authorized_by")
        return filter_access_queryset(
            queryset, self.request.query_params, authorization=True
        )


class CheckInView(ViewManagePermissionMixin, BuildingScopeMixin, APIView):
    view_permission = Permission.VIEW_LOGBOOK
    manage_permission = Permission.EDIT_LOGBOOK

    @extend_schema(request=CheckInSerializer, responses={201: AccessRecordSerializer})
    def post(self, request):
        serializer = CheckInSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        now = timezone.now()

        try:
            with transaction.atomic():
                authorization = None
                if data.get("authorization_id"):
                    authorization = (
                        AccessAuthorization.objects.select_for_update()
                        .filter(
                            pk=data["authorization_id"],
                            building__in=self.accessible_buildings(),
                        )
                        .first()
                    )
                    if authorization is None:
                        raise NotFound(
                            "Authorization not found in your assigned buildings."
                        )
                    if authorization.used_at is not None:
                        return Response(
                            {"detail": "Authorization has already been used."},
                            status=status.HTTP_409_CONFLICT,
                        )
                    if not authorization_is_current(authorization):
                        raise ValidationError(
                            {
                                "authorization_id": "Authorization is not currently valid."
                            }
                        )
                    values = {
                        "visitor_name": authorization.visitor_name,
                        "visitor_document": authorization.visitor_document,
                        "visitor_phone": authorization.visitor_phone,
                        "purpose": authorization.purpose,
                        "building": authorization.building,
                        "unit": authorization.unit,
                    }
                else:
                    values = {
                        "visitor_name": data["visitor_name"],
                        "visitor_document": data.get("visitor_document", ""),
                        "visitor_phone": data.get("visitor_phone", ""),
                        "purpose": data.get("purpose", ""),
                        "building": data["building"],
                        "unit": data.get("unit"),
                    }

                record = AccessRecord.objects.create(
                    **values,
                    authorization=authorization,
                    checked_in_at=now,
                    checked_in_by=request.user,
                )
                if authorization:
                    authorization.used_at = now
                    authorization.save(update_fields=["used_at"])
        except IntegrityError:
            # The one-to-one constraint remains a database backstop if two
            # consumers race on a backend without effective row locking.
            return Response(
                {"detail": "Authorization has already been used."},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            AccessRecordSerializer(record).data, status=status.HTTP_201_CREATED
        )


class CheckOutView(ViewManagePermissionMixin, BuildingScopeMixin, APIView):
    view_permission = Permission.VIEW_LOGBOOK
    manage_permission = Permission.EDIT_LOGBOOK

    @extend_schema(request=None, responses={200: AccessRecordSerializer})
    def post(self, request, pk):
        try:
            with transaction.atomic():
                record = (
                    AccessRecord.objects.select_for_update()
                    .filter(pk=pk, building__in=self.accessible_buildings())
                    .first()
                )
                if record is None:
                    raise NotFound(
                        "Access record not found in your assigned buildings."
                    )
                if record.checked_out_at is not None:
                    return Response(
                        {"detail": "Access record has already been checked out."},
                        status=status.HTTP_409_CONFLICT,
                    )
                now = timezone.now()
                if now < record.checked_in_at:
                    raise ValidationError(
                        {"detail": "Check-out cannot precede check-in."}
                    )
                record.checked_out_at = now
                record.checked_out_by = request.user
                record.save(update_fields=["checked_out_at", "checked_out_by"])
        except IntegrityError:
            return Response(
                {"detail": "Check-out conflicts with the existing record."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(AccessRecordSerializer(record).data)


class AccessRecordListView(
    ViewManagePermissionMixin, BuildingScopeMixin, generics.ListAPIView
):
    view_permission = Permission.VIEW_LOGBOOK
    manage_permission = Permission.EDIT_LOGBOOK
    serializer_class = AccessRecordSerializer
    pagination_class = AccessPagination

    def get_queryset(self):
        queryset = AccessRecord.objects.filter(
            building__in=self.accessible_buildings()
        ).select_related(
            "authorization", "building", "unit", "checked_in_by", "checked_out_by"
        )
        return filter_access_queryset(queryset, self.request.query_params)

    @extend_schema(parameters=FILTER_PARAMETERS)
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class AccessRecordDetailView(
    ViewManagePermissionMixin, BuildingScopeMixin, generics.RetrieveAPIView
):
    view_permission = Permission.VIEW_LOGBOOK
    manage_permission = Permission.EDIT_LOGBOOK
    serializer_class = AccessRecordSerializer

    def get_queryset(self):
        return AccessRecord.objects.filter(
            building__in=self.accessible_buildings()
        ).select_related(
            "authorization", "building", "unit", "checked_in_by", "checked_out_by"
        )


class AuthorizationListCreateSchemaView(AuthorizationListCreateView):
    @extend_schema(parameters=FILTER_PARAMETERS)
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
