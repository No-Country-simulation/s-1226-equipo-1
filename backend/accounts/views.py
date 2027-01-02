import secrets
from datetime import timedelta
from typing import ClassVar

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Invitation, User
from .permissions import HasAppPermission, Permission
from .serializers import (
    EmailTokenObtainPairSerializer,
    ErrorResponseSerializer,
    InvitationActivateSerializer,
    InvitationCreateSerializer,
    LoginValidationErrorSerializer,
    UserAdminSerializer,
)


class LoginView(TokenObtainPairView):
    @extend_schema(
        responses={
            200: EmailTokenObtainPairSerializer,
            400: LoginValidationErrorSerializer,
            401: ErrorResponseSerializer,
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class UserListView(generics.ListAPIView):
    queryset = User.objects.all().order_by("id")
    serializer_class = UserAdminSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]


class UserDetailView(generics.RetrieveUpdateAPIView):
    queryset = User.objects.all().order_by("id")
    serializer_class = UserAdminSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]


class InvitationCreateView(generics.CreateAPIView):
    serializer_class = InvitationCreateSerializer

    def get_permissions(self):
        return [HasAppPermission(Permission.MANAGE_USERS)]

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
