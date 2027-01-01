from typing import ClassVar

from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from structure.models import Building, Unit

from .assignment_validation import validate_assignment_scope
from .models import EMAIL_TAKEN_MESSAGE, Invitation, User

USERNAME_TAKEN_MESSAGE = "Ya existe un usuario con ese nombre."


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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            allowed_buildings = request.user.buildings.all()
            self.fields["buildings"].queryset = allowed_buildings
            self.fields["units"].queryset = Unit.objects.filter(
                building__in=allowed_buildings
            )

    def validate(self, attrs):
        if "buildings" not in attrs and "units" not in attrs:
            return attrs

        buildings = attrs.get(
            "buildings", list(self.instance.buildings.all()) if self.instance else []
        )
        units = attrs.get(
            "units", list(self.instance.units.all()) if self.instance else []
        )
        request = self.context["request"]
        validate_assignment_scope(
            buildings,
            units,
            request.user.buildings.values_list("pk", flat=True),
        )
        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        return super().update(instance, validated_data)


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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            allowed_buildings = request.user.buildings.all()
            self.fields["buildings"].queryset = allowed_buildings
            self.fields["units"].queryset = Unit.objects.filter(
                building__in=allowed_buildings
            )

    def validate(self, attrs):
        if "buildings" in attrs or "units" in attrs:
            validate_assignment_scope(
                attrs.get("buildings", []),
                attrs.get("units", []),
                self.context["request"].user.buildings.values_list("pk", flat=True),
            )
        return attrs

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(EMAIL_TAKEN_MESSAGE)
        return value


class UsernameField(serializers.CharField):
    """Normalizes like `create_user`, so validators see the stored username."""

    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        # Too long is rejected anyway: don't normalize input of unbounded size.
        if len(value) > self.max_length:
            return value
        return User.normalize_username(value)


class InvitationActivateSerializer(serializers.ModelSerializer):
    token = serializers.CharField(write_only=True)
    # Uniqueness is checked in `validate`, after the token: this endpoint is
    # public and must not tell strangers which usernames exist.
    username = UsernameField(max_length=150, validators=[UnicodeUsernameValidator()])

    class Meta:
        model = User
        fields: ClassVar = [
            "token",
            "username",
            "first_name",
            "last_name",
            "password",
        ]
        extra_kwargs: ClassVar = {"password": {"write_only": True}}

    def validate(self, attrs):
        token_hash = Invitation.hash_token(attrs.pop("token"))
        invitation = Invitation.objects.filter(token_hash=token_hash).first()

        if invitation is None:
            raise serializers.ValidationError({"token": "La invitación no es válida."})
        if invitation.used_at is not None:
            raise serializers.ValidationError({"token": "La invitación ya fue usada."})
        if invitation.expires_at <= timezone.now():
            raise serializers.ValidationError({"token": "La invitación venció."})

        if Invitation.objects.filter(
            email__iexact=invitation.email, pk__gt=invitation.pk
        ).exists():
            raise serializers.ValidationError(
                {"token": "La invitación fue reemplazada por una más nueva."}
            )

        if User.objects.filter(email__iexact=invitation.email).exists():
            raise serializers.ValidationError({"email": EMAIL_TAKEN_MESSAGE})
        if User.objects.filter(username=attrs["username"]).exists():
            raise serializers.ValidationError({"username": USERNAME_TAKEN_MESSAGE})

        candidate = User(email=invitation.email, **attrs)
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error

        attrs["invitation"] = invitation
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        invitation = validated_data.pop("invitation")

        claimed = Invitation.objects.filter(
            pk=invitation.pk, used_at__isnull=True
        ).update(used_at=timezone.now())
        if not claimed:
            raise serializers.ValidationError(
                {"token": ["La invitación ya fue usada."]}
            )

        user = User.objects.create_user(
            email=invitation.email, role=invitation.role, **validated_data
        )
        user.buildings.set(invitation.buildings.all())
        user.units.set(invitation.units.all())
        return user
