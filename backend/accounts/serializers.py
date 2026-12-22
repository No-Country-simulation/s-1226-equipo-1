from typing import ClassVar

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from structure.models import Building, Unit

from .models import Invitation, User


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"  # el POST pasa a esperar {"email": ..., "password": ...}


class UserAdminSerializer(serializers.ModelSerializer):
    buildings = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Building.objects.all(), required=False
    )
    units = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Unit.objects.all(), required=False
    )

    class Meta:
        model = User
        fields: ClassVar = ["id", "username", "email", "role", "buildings", "units"]
        read_only_fields: ClassVar = ["id", "username", "email"]


class InvitationCreateSerializer(serializers.ModelSerializer):
    buildings = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Building.objects.all(), required=False
    )
    units = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Unit.objects.all(), required=False
    )

    class Meta:
        model = Invitation
        fields: ClassVar = ["email", "role", "buildings", "units"]
