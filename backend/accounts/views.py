import secrets
from datetime import timedelta
from smtplib import SMTPException
from typing import ClassVar

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Invitation, User
from .permissions import HasAppPermission, Permission
from .serializers import (
    InvitationActivateSerializer,
    InvitationCreateSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetMessageSerializer,
    PasswordResetRequestSerializer,
    UserAdminSerializer,
)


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
        activation_url = (
            f"{settings.FRONTEND_URL.rstrip('/')}/activate?token={raw_token}"
        )
        send_mail(
            subject="Te invitaron a Ediflow",
            message=(
                "Te invitaron a Ediflow. Activá tu cuenta acá:\n\n"
                f"{activation_url}\n\n"
                "El link vence en 72 horas y se puede usar una sola vez."
            ),
            from_email=None,
            recipient_list=[invitation.email],
        )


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
