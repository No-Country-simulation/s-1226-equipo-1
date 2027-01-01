import secrets
from datetime import timedelta
from smtplib import SMTPException
from typing import ClassVar

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .models import AccessRequest, Invitation, User
from .permissions import HasAppPermission, Permission
from .serializers import (
    AccessRequestAdminSerializer,
    AccessRequestCreateSerializer,
    AccessRequestReviewSerializer,
    InvitationActivateSerializer,
    InvitationCreateSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetMessageSerializer,
    PasswordResetRequestSerializer,
    UserAdminSerializer,
)


class PublicAccessRequestThrottle(AnonRateThrottle):
    scope = "public_access_request"


class InvitationEmailUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "No se pudo confirmar el envío del correo de invitación."
    default_code = "invitation_email_unavailable"


def _requests_for_buildings(user):
    scope = Q(pk__isnull=True)
    for name in user.buildings.values_list("name", flat=True):
        scope |= Q(building_name__iexact=name)
    return AccessRequest.objects.filter(scope)


class AccessRequestCreateView(generics.CreateAPIView):
    serializer_class = AccessRequestCreateSerializer
    authentication_classes: ClassVar = []
    permission_classes: ClassVar = [AllowAny]
    throttle_classes: ClassVar = [PublicAccessRequestThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                self.perform_create(serializer)
        except IntegrityError:
            return Response(
                {
                    "detail": "Ya existe una solicitud pendiente para ese correo y edificio."
                },
                status=status.HTTP_409_CONFLICT,
            )
        headers = self.get_success_headers(serializer.data)
        return Response(
            {"detail": "Recibimos tu solicitud. Un administrador la revisará."},
            status=status.HTTP_201_CREATED,
            headers=headers,
        )


class AccessRequestListView(generics.ListAPIView):
    serializer_class = AccessRequestAdminSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

    def get_queryset(self):
        return _requests_for_buildings(self.request.user).select_related(
            "reviewed_by", "invitation"
        )


class AccessRequestDetailView(APIView):
    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

    @transaction.atomic
    def post(self, request, pk):
        access_request = (
            _requests_for_buildings(request.user)
            .select_for_update()
            .filter(pk=pk)
            .first()
        )
        if access_request is None:
            raise NotFound("No se encontró la solicitud en tus edificios asignados.")

        serializer = AccessRequestReviewSerializer(
            instance=access_request, data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        if access_request.status != AccessRequest.Status.PENDING:
            raise ValidationError({"status": "La solicitud ya fue revisada."})

        data = serializer.validated_data
        invitation = None
        if data["status"] == AccessRequest.Status.APPROVED:
            building = data["building"]
            if building.name.casefold() != access_request.building_name.casefold():
                raise ValidationError(
                    {
                        "building": "El edificio debe coincidir con el indicado en la solicitud."
                    }
                )
            if User.objects.filter(email__iexact=access_request.email).exists():
                raise ValidationError({"email": "Ya existe un usuario con ese correo."})

            raw_token = secrets.token_urlsafe(32)
            invitation = Invitation.objects.create(
                email=access_request.email,
                role=User.Role.RESIDENT,
                relationship_type="owner"
                if access_request.requested_role == "owner"
                else "resident",
                token_hash=Invitation.hash_token(raw_token),
                expires_at=timezone.now() + timedelta(hours=72),
                created_by=request.user,
            )
            invitation.buildings.add(building)
            if data.get("unit"):
                invitation.units.add(data["unit"])

            try:
                _send_invitation_email(invitation, raw_token)
            except InvitationEmailUnavailable as error:
                invitation.delete()
                return Response(
                    {"detail": f"{error.detail} La solicitud sigue pendiente."},
                    status=error.status_code,
                )

        access_request.status = data["status"]
        access_request.reviewed_by = request.user
        access_request.reviewed_at = timezone.now()
        access_request.invitation = invitation
        access_request.save(
            update_fields=["status", "reviewed_by", "reviewed_at", "invitation"]
        )
        return Response(AccessRequestAdminSerializer(access_request).data)


class UserListView(generics.ListAPIView):
    serializer_class = UserAdminSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

    def get_queryset(self):
        buildings = self.request.user.buildings.all()
        return (
            User.objects.filter(
                Q(buildings__in=buildings)
                | Q(unit_relationships__unit__building__in=buildings)
            )
            .order_by("id")
            .distinct()
        )


class UserDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = UserAdminSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

    def get_queryset(self):
        buildings = self.request.user.buildings.all()
        return (
            User.objects.filter(
                Q(buildings__in=buildings)
                | Q(unit_relationships__unit__building__in=buildings)
            )
            .order_by("id")
            .distinct()
        )


class InvitationCreateView(generics.CreateAPIView):
    serializer_class = InvitationCreateSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

    @transaction.atomic
    def perform_create(self, serializer):
        raw_token = secrets.token_urlsafe(32)
        invitation = serializer.save(
            token_hash=Invitation.hash_token(raw_token),
            expires_at=timezone.now() + timedelta(hours=72),
            created_by=self.request.user,
        )
        _send_invitation_email(invitation, raw_token)


class InvitationActivateView(generics.CreateAPIView):
    serializer_class = InvitationActivateSerializer
    authentication_classes: ClassVar = []
    permission_classes: ClassVar = [AllowAny]


class PasswordResetRequestView(APIView):
    authentication_classes: ClassVar = []
    permission_classes: ClassVar = [AllowAny]

    @extend_schema(
        request=PasswordResetRequestSerializer,
        responses={
            202: PasswordResetMessageSerializer,
            503: PasswordResetMessageSerializer,
        },
    )
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not _smtp_is_configured():
            return Response(
                {
                    "detail": (
                        "La recuperación por correo todavía no está configurada. "
                        "Contacta al administrador de Ediflow para recuperar el acceso."
                    )
                },
                status=503,
            )

        user = User.objects.filter(
            email__iexact=serializer.validated_data["email"], is_active=True
        ).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = (
                f"{settings.FRONTEND_URL.rstrip('/')}/reset-password"
                f"?uid={uid}&token={token}"
            )
            try:
                sent = send_mail(
                    subject="Recuperación de contraseña de Ediflow",
                    message=(
                        "Recibimos una solicitud para cambiar tu contraseña de "
                        "Ediflow. Abre este enlace para continuar:\n\n"
                        f"{reset_url}\n\n"
                        "Si no solicitaste el cambio, puedes ignorar este mensaje."
                    ),
                    from_email=None,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except (OSError, SMTPException, ValueError):
                return Response(
                    {
                        "detail": (
                            "No pudimos enviar el correo de recuperación. "
                            "Intenta más tarde o contacta al administrador."
                        )
                    },
                    status=503,
                )

            if sent != 1:
                return Response(
                    {
                        "detail": (
                            "No pudimos confirmar el envío del correo. "
                            "Intenta más tarde o contacta al administrador."
                        )
                    },
                    status=503,
                )

        return Response(
            {
                "detail": (
                    "Si hay una cuenta activa con ese correo, recibirás un enlace "
                    "para cambiar la contraseña."
                )
            },
            status=202,
        )


class PasswordResetConfirmView(APIView):
    authentication_classes: ClassVar = []
    permission_classes: ClassVar = [AllowAny]

    @extend_schema(
        request=PasswordResetConfirmSerializer,
        responses={200: PasswordResetMessageSerializer},
    )
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"detail": "La contraseña se cambió. Ya puedes iniciar sesión."},
            status=200,
        )


def _smtp_is_configured():
    return (
        settings.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend"
        and bool(settings.EMAIL_HOST.strip())
        and bool(settings.EMAIL_PORT)
        and bool(settings.DEFAULT_FROM_EMAIL.strip())
        and "@localhost" not in settings.DEFAULT_FROM_EMAIL.lower()
    )


def _send_invitation_email(invitation, raw_token):
    if not _smtp_is_configured():
        raise InvitationEmailUnavailable(
            "SMTP no está configurado; no se envió ningún correo."
        )

    activation_url = f"{settings.FRONTEND_URL.rstrip('/')}/activate?token={raw_token}"
    try:
        sent = send_mail(
            subject="Te invitaron a Ediflow",
            message=(
                "Te invitaron a Ediflow. Activa tu cuenta aquí:\n\n"
                f"{activation_url}\n\n"
                "El enlace vence en 72 horas y se puede usar una sola vez."
            ),
            from_email=None,
            recipient_list=[invitation.email],
            fail_silently=False,
        )
    except (OSError, SMTPException, ValueError) as error:
        raise InvitationEmailUnavailable(
            "No se pudo enviar el correo de invitación; revisa SMTP e inténtalo otra vez."
        ) from error
    if sent != 1:
        raise InvitationEmailUnavailable(
            "No se pudo confirmar el envío del correo de invitación."
        )
