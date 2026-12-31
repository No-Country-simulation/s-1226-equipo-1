import secrets
from datetime import timedelta
from typing import ClassVar

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Invitation, User
from .permissions import HasAppPermission, Permission
from .serializers import (
    InvitationActivateSerializer,
    InvitationCreateSerializer,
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
