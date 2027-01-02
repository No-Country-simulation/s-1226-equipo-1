import secrets
from datetime import timedelta
from smtplib import SMTPException
from typing import ClassVar

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef, Q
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
    AccessRequestReviewResultSerializer,
    AccessRequestReviewSerializer,
    InvitationActivateSerializer,
    InvitationAdminSerializer,
    InvitationCreateSerializer,
    InvitationLinkResponseSerializer,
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


def _invitations_for_buildings(user):
    allowed_buildings = user.buildings.all()
    through = Invitation.buildings.through
    out_of_scope_buildings = through.objects.filter(
        invitation_id=OuterRef("pk")
    ).exclude(building_id__in=allowed_buildings)
    newer_invitations = Invitation.objects.filter(
        email__iexact=OuterRef("email"), pk__gt=OuterRef("pk")
    )
    return (
        Invitation.objects.filter(buildings__in=allowed_buildings)
        .annotate(
            has_out_of_scope_building=Exists(out_of_scope_buildings),
            has_newer_invitation=Exists(newer_invitations),
        )
        .filter(has_out_of_scope_building=False)
        .select_related("created_by")
        .prefetch_related("buildings", "units")
        .distinct()
        .order_by("-created_at", "-pk")
    )


def _activation_url(raw_token):
    return f"{settings.FRONTEND_URL.rstrip('/')}/activate?token={raw_token}"


def _send_invitation_if_possible(invitation, raw_token):
    try:
        _send_invitation_email(invitation, raw_token)
    except InvitationEmailUnavailable as error:
        return False, str(error.detail)
    return True, "El correo de invitación se envió correctamente."


def _invitation_link_payload(invitation, raw_token):
    email_sent, email_detail = _send_invitation_if_possible(invitation, raw_token)
    if email_sent:
        detail = email_detail
    else:
        detail = (
            "La invitación quedó creada, pero el correo no se envió. "
            "Comparte manualmente el enlace de activación. " + email_detail
        )
    return {
        "id": invitation.pk,
        "email": invitation.email,
        "role": invitation.role,
        "activation_url": _activation_url(raw_token),
        "expires_at": invitation.expires_at,
        "email_sent": email_sent,
        "detail": detail,
    }


def _no_store(response):
    response["Cache-Control"] = "no-store"
    response["Pragma"] = "no-cache"
    return response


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

    @extend_schema(
        request=AccessRequestReviewSerializer,
        responses={200: AccessRequestReviewResultSerializer},
    )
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
        raw_token = None
        email_sent = None
        email_detail = None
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
            email_sent, email_detail = _send_invitation_if_possible(
                invitation, raw_token
            )

        access_request.status = data["status"]
        access_request.reviewed_by = request.user
        access_request.reviewed_at = timezone.now()
        access_request.invitation = invitation
        access_request.save(
            update_fields=["status", "reviewed_by", "reviewed_at", "invitation"]
        )
        response_data = AccessRequestAdminSerializer(access_request).data
        if invitation is not None and raw_token is not None:
            response_data.update(
                {
                    "activation_url": _activation_url(raw_token),
                    "email_sent": email_sent,
                    "detail": email_detail,
                }
            )
            if not email_sent:
                response_data["detail"] = (
                    "La solicitud quedó aprobada y la invitación es válida, "
                    "pero el correo no se envió. Comparte manualmente el enlace. "
                    + str(email_detail)
                )
            return _no_store(Response(response_data))
        return Response(response_data)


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


class InvitationCollectionView(APIView):
    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

    @extend_schema(responses={200: InvitationAdminSerializer(many=True)})
    def get(self, request):
        invitations = _invitations_for_buildings(request.user)
        return Response(
            InvitationAdminSerializer(
                invitations, many=True, context={"request": request}
            ).data
        )

    @extend_schema(
        request=InvitationCreateSerializer,
        responses={201: InvitationLinkResponseSerializer},
    )
    @transaction.atomic
    def post(self, request):
        serializer = InvitationCreateSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        raw_token = secrets.token_urlsafe(32)
        invitation = serializer.save(
            token_hash=Invitation.hash_token(raw_token),
            expires_at=timezone.now() + timedelta(hours=72),
            created_by=request.user,
        )
        response = Response(
            _invitation_link_payload(invitation, raw_token),
            status=status.HTTP_201_CREATED,
        )
        return _no_store(response)


class InvitationResendView(APIView):
    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

    @extend_schema(request=None, responses={200: InvitationLinkResponseSerializer})
    @transaction.atomic
    def post(self, request, pk):
        invitation = (
            _invitations_for_buildings(request.user)
            .select_for_update()
            .filter(pk=pk)
            .first()
        )
        if invitation is None:
            raise NotFound("No se encontró la invitación en tus edificios asignados.")
        if invitation.used_at is not None or invitation.revoked_at is not None:
            raise ValidationError(
                {
                    "status": "Solo se puede renovar una invitación sin usar y no revocada."
                }
            )
        if invitation.has_newer_invitation:
            raise ValidationError(
                {"status": "La invitación fue reemplazada por una más reciente."}
            )

        raw_token = secrets.token_urlsafe(32)
        invitation.token_hash = Invitation.hash_token(raw_token)
        invitation.expires_at = timezone.now() + timedelta(hours=72)
        invitation.save(update_fields=["token_hash", "expires_at"])
        response = Response(_invitation_link_payload(invitation, raw_token))
        return _no_store(response)


class InvitationDetailView(APIView):
    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

    @extend_schema(responses={204: None})
    @transaction.atomic
    def delete(self, request, pk):
        invitation = (
            _invitations_for_buildings(request.user)
            .select_for_update()
            .filter(pk=pk)
            .first()
        )
        if invitation is None:
            raise NotFound("No se encontró la invitación en tus edificios asignados.")
        if invitation.used_at is not None or invitation.revoked_at is not None:
            raise ValidationError(
                {"status": "Solo se puede revocar una invitación sin usar."}
            )
        invitation.revoked_at = timezone.now()
        invitation.save(update_fields=["revoked_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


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

    activation_url = _activation_url(raw_token)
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
