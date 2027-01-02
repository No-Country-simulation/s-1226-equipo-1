from typing import ClassVar

from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from structure.models import Building, Unit, UnitResident

from .assignment_validation import validate_assignment_scope
from .models import EMAIL_TAKEN_MESSAGE, AccessRequest, Invitation, User

USERNAME_TAKEN_MESSAGE = "Ya existe un usuario con ese nombre."


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"  # el POST pasa a esperar {"email": ..., "password": ...}


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetMessageSerializer(serializers.Serializer):
    detail = serializers.CharField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        try:
            user_id = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=user_id, is_active=True)
        except (
            ValueError,
            TypeError,
            OverflowError,
            UnicodeDecodeError,
            User.DoesNotExist,
        ):
            raise serializers.ValidationError(
                {"token": "El enlace de recuperación no es válido o venció."}
            ) from None

        if not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError(
                {"token": "El enlace de recuperación no es válido o venció."}
            )

        try:
            validate_password(attrs["new_password"], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {"new_password": error.messages}
            ) from error

        attrs["user"] = user
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        try:
            user = User.objects.select_for_update().get(pk=validated_data["user"].pk)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"token": "El enlace de recuperación no es válido o venció."}
            ) from None

        if not user.is_active or not default_token_generator.check_token(
            user, validated_data["token"]
        ):
            raise serializers.ValidationError(
                {"token": "El enlace de recuperación no es válido o venció."}
            )

        user.set_password(validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class UnitResidentAssignmentSerializer(serializers.ModelSerializer):
    unit = serializers.PrimaryKeyRelatedField(queryset=Unit.objects.all())
    relationship_type = serializers.ChoiceField(
        choices=UnitResident.RelationshipType.choices
    )

    class Meta:
        model = UnitResident
        fields: ClassVar = ["unit", "relationship_type", "is_primary", "is_active"]
        extra_kwargs: ClassVar = {
            "is_primary": {"required": False},
            "is_active": {"required": False},
        }


class UserAdminSerializer(serializers.ModelSerializer):
    buildings = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Building.objects.all(), required=False
    )
    units = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Unit.objects.all(), required=False
    )
    unit_relationships = UnitResidentAssignmentSerializer(many=True, required=False)

    class Meta:
        model = User
        fields: ClassVar = [
            "id",
            "username",
            "email",
            "role",
            "buildings",
            "units",
            "unit_relationships",
        ]
        read_only_fields: ClassVar = ["id", "username", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            allowed_buildings = request.user.buildings.all()
            self.fields["buildings"].child_relation.queryset = allowed_buildings
            allowed_units = Unit.objects.filter(building__in=allowed_buildings)
            self.fields["units"].child_relation.queryset = allowed_units
            self.fields["unit_relationships"].child.fields[
                "unit"
            ].queryset = allowed_units

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return representation

        allowed_buildings = request.user.buildings.all()
        representation["buildings"] = list(
            instance.buildings.filter(pk__in=allowed_buildings)
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        representation["units"] = list(
            instance.units.filter(building__in=allowed_buildings)
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        relationships = (
            instance.unit_relationships.filter(unit__building__in=allowed_buildings)
            .select_related("unit")
            .order_by("unit_id")
        )
        representation["unit_relationships"] = UnitResidentAssignmentSerializer(
            relationships, many=True, context=self.context
        ).data
        return representation

    def validate(self, attrs):
        if not {"buildings", "units", "unit_relationships"}.intersection(attrs):
            return attrs

        request = self.context["request"]
        allowed_building_ids = set(request.user.buildings.values_list("pk", flat=True))

        if "buildings" in attrs:
            validate_assignment_scope(attrs["buildings"], [], allowed_building_ids)

        if "units" in attrs and "unit_relationships" in attrs:
            raise serializers.ValidationError(
                {"units": "Usa units o unit_relationships, no ambos campos."}
            )

        current_building_ids = (
            set(self.instance.buildings.values_list("pk", flat=True))
            if self.instance
            else set()
        )
        if "buildings" in attrs:
            target_building_ids = (current_building_ids - allowed_building_ids) | {
                building.pk for building in attrs["buildings"]
            }
        else:
            target_building_ids = current_building_ids

        if "unit_relationships" in attrs:
            relationships = attrs["unit_relationships"]
            units = [relationship["unit"] for relationship in relationships]
            if len({unit.pk for unit in units}) != len(units):
                raise serializers.ValidationError(
                    {"unit_relationships": "No repitas una unidad."}
                )
        elif "units" in attrs:
            units = attrs["units"]
            if len({unit.pk for unit in units}) != len(units):
                raise serializers.ValidationError({"units": "No repitas una unidad."})
        elif self.instance:
            units = list(
                self.instance.units.filter(building_id__in=allowed_building_ids)
            )
        else:
            units = []

        target_scoped_buildings = Building.objects.filter(
            pk__in=target_building_ids & allowed_building_ids
        )
        validate_assignment_scope(
            list(target_scoped_buildings),
            units,
            allowed_building_ids,
        )
        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        request = self.context["request"]
        allowed_building_ids = set(request.user.buildings.values_list("pk", flat=True))
        buildings = validated_data.pop("buildings", serializers.empty)
        units = validated_data.pop("units", serializers.empty)
        relationships = validated_data.pop("unit_relationships", serializers.empty)

        instance = super().update(instance, validated_data)

        if buildings is not serializers.empty:
            out_of_scope_buildings = instance.buildings.exclude(
                pk__in=allowed_building_ids
            )
            instance.buildings.set([*out_of_scope_buildings, *buildings])

        if relationships is not serializers.empty:
            scoped_relations = instance.unit_relationships.filter(
                unit__building_id__in=allowed_building_ids
            )
            scoped_relations.delete()
            UnitResident.objects.bulk_create(
                [
                    UnitResident(user=instance, **relationship)
                    for relationship in relationships
                ]
            )
        elif units is not serializers.empty:
            scoped_relations = instance.unit_relationships.filter(
                unit__building_id__in=allowed_building_ids
            )
            target_unit_ids = {unit.pk for unit in units}
            scoped_relations.exclude(unit_id__in=target_unit_ids).delete()
            existing_unit_ids = set(
                scoped_relations.filter(unit_id__in=target_unit_ids).values_list(
                    "unit_id", flat=True
                )
            )
            UnitResident.objects.bulk_create(
                [
                    UnitResident(user=instance, unit=unit)
                    for unit in units
                    if unit.pk not in existing_unit_ids
                ]
            )

        return instance


class InvitationCreateSerializer(serializers.ModelSerializer):
    buildings = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Building.objects.all(), required=False
    )
    units = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Unit.objects.all(), required=False
    )

    class Meta:
        model = Invitation
        fields: ClassVar = ["email", "role", "relationship_type", "buildings", "units"]

    def validate_role(self, value):
        if value not in {
            User.Role.RESIDENT,
            User.Role.SECURITY,
            User.Role.MAINTENANCE,
        }:
            raise serializers.ValidationError(
                "Solo se puede invitar a residentes, seguridad o mantenimiento."
            )
        return value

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
        buildings = attrs.get("buildings", [])
        units = attrs.get("units", [])
        if not buildings:
            raise serializers.ValidationError(
                {"buildings": "Asigna al menos un edificio a la invitación."}
            )
        if attrs["role"] == User.Role.RESIDENT and not units:
            raise serializers.ValidationError(
                {"units": "Asigna al menos una unidad a la persona residente."}
            )
        if attrs["role"] != User.Role.RESIDENT and units:
            raise serializers.ValidationError(
                {"units": "Solo las invitaciones de residentes admiten unidades."}
            )
        if "buildings" in attrs or "units" in attrs:
            validate_assignment_scope(
                buildings,
                units,
                self.context["request"].user.buildings.values_list("pk", flat=True),
            )
        return attrs

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(EMAIL_TAKEN_MESSAGE)
        if Invitation.objects.filter(
            email__iexact=value,
            used_at__isnull=True,
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
        ).exists():
            raise serializers.ValidationError(
                "Ya existe una invitación vigente para ese correo."
            )
        return value


class InvitationAdminSerializer(serializers.ModelSerializer):
    buildings = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    units = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = Invitation
        fields: ClassVar = [
            "id",
            "email",
            "role",
            "buildings",
            "units",
            "status",
            "created_at",
            "expires_at",
            "used_at",
            "revoked_at",
        ]

    def get_status(self, invitation) -> str:
        if invitation.revoked_at is not None:
            return "revoked"
        if invitation.used_at is not None:
            return "used"
        if invitation.expires_at <= timezone.now():
            return "expired"
        if getattr(invitation, "has_newer_invitation", False):
            return "replaced"
        return "pending"

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return representation
        allowed_buildings = request.user.buildings.all()
        representation["buildings"] = list(
            instance.buildings.filter(pk__in=allowed_buildings)
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        representation["units"] = list(
            instance.units.filter(building__in=allowed_buildings)
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        return representation


class InvitationLinkResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=User.Role.choices)
    activation_url = serializers.URLField()
    expires_at = serializers.DateTimeField()
    email_sent = serializers.BooleanField()
    detail = serializers.CharField()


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
        if invitation.revoked_at is not None:
            raise serializers.ValidationError({"token": "La invitación fue revocada."})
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

        try:
            # Keep the savepoint so a uniqueness race can be converted into a
            # validation response while the outer transaction rolls back the claim.
            with transaction.atomic():
                user = User.objects.create_user(
                    email=invitation.email, role=invitation.role, **validated_data
                )
                user.buildings.set(invitation.buildings.all())
                UnitResident.objects.bulk_create(
                    [
                        UnitResident(
                            user=user,
                            unit=unit,
                            relationship_type=invitation.relationship_type,
                            is_primary=invitation.relationship_type == "owner",
                        )
                        for unit in invitation.units.all()
                    ]
                )
        except IntegrityError as error:
            # Validation above is useful feedback, but only the database unique
            # constraints can arbitrate two requests that passed it together.
            if User.objects.filter(username=validated_data["username"]).exists():
                raise serializers.ValidationError(
                    {"username": USERNAME_TAKEN_MESSAGE}
                ) from error
            if User.objects.filter(email__iexact=invitation.email).exists():
                raise serializers.ValidationError(
                    {"email": EMAIL_TAKEN_MESSAGE}
                ) from error
            raise
        return user


class AccessRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccessRequest
        fields: ClassVar = [
            "full_name",
            "email",
            "phone",
            "building_name",
            "unit_label",
            "requested_role",
            "message",
        ]

    def validate_email(self, value):
        return value.strip().lower()

    def validate_full_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Ingresa tu nombre completo.")
        return value

    def validate_building_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Ingresa el nombre del edificio.")
        return value

    def validate_requested_role(self, value):
        if value not in {
            AccessRequest.RequestedRole.RESIDENT,
            AccessRequest.RequestedRole.OWNER,
        }:
            raise serializers.ValidationError(
                "Solo se puede solicitar acceso como residente o propietario."
            )
        return value

    def validate(self, attrs):
        if AccessRequest.objects.filter(
            email__iexact=attrs["email"],
            building_name__iexact=attrs["building_name"],
            status=AccessRequest.Status.PENDING,
        ).exists():
            raise serializers.ValidationError(
                {
                    "email": "Ya existe una solicitud pendiente para ese correo y edificio."
                }
            )
        return attrs


class AccessRequestAdminSerializer(serializers.ModelSerializer):
    reviewed_by_email = serializers.EmailField(
        source="reviewed_by.email", read_only=True
    )

    class Meta:
        model = AccessRequest
        fields: ClassVar = [
            "id",
            "full_name",
            "email",
            "phone",
            "building_name",
            "unit_label",
            "requested_role",
            "message",
            "status",
            "created_at",
            "reviewed_at",
            "reviewed_by_email",
            "invitation_id",
        ]


class AccessRequestReviewResultSerializer(AccessRequestAdminSerializer):
    activation_url = serializers.URLField(required=False)
    email_sent = serializers.BooleanField(required=False)
    detail = serializers.CharField(required=False)

    class Meta(AccessRequestAdminSerializer.Meta):
        fields: ClassVar = [
            *AccessRequestAdminSerializer.Meta.fields,
            "activation_url",
            "email_sent",
            "detail",
        ]


class AccessRequestReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[AccessRequest.Status.APPROVED, AccessRequest.Status.REJECTED]
    )
    building = serializers.PrimaryKeyRelatedField(
        queryset=Building.objects.none(), required=False
    )
    unit = serializers.PrimaryKeyRelatedField(
        queryset=Unit.objects.none(), required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            buildings = request.user.buildings.all()
            self.fields["building"].queryset = buildings
            self.fields["unit"].queryset = Unit.objects.filter(building__in=buildings)

    def validate(self, attrs):
        if attrs["status"] == AccessRequest.Status.APPROVED:
            if "building" not in attrs:
                raise serializers.ValidationError(
                    {"building": "Selecciona un edificio asignado antes de aprobar."}
                )
            unit = attrs.get("unit")
            if self.instance and self.instance.unit_label.strip() and unit is None:
                raise serializers.ValidationError(
                    {"unit": "Selecciona y valida la unidad indicada en la solicitud."}
                )
            if unit and unit.building_id != attrs["building"].pk:
                raise serializers.ValidationError(
                    {"unit": "La unidad debe pertenecer al edificio seleccionado."}
                )
            if (
                unit
                and self.instance
                and self.instance.unit_label.strip()
                and unit.name.casefold() != self.instance.unit_label.strip().casefold()
            ):
                raise serializers.ValidationError(
                    {
                        "unit": "La unidad debe coincidir con la indicada en la solicitud."
                    }
                )
        return attrs
