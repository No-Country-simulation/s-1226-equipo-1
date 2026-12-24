from typing import ClassVar

from django.utils import timezone
from rest_framework import serializers

from structure.models import Building, Unit

from .models import AccessAuthorization, AccessRecord


class AccessAuthorizationSerializer(serializers.ModelSerializer):
    authorized_by = serializers.PrimaryKeyRelatedField(read_only=True)
    used = serializers.SerializerMethodField()

    class Meta:
        model = AccessAuthorization
        fields: ClassVar[list[str]] = [
            "id",
            "visitor_name",
            "visitor_document",
            "visitor_phone",
            "purpose",
            "building",
            "unit",
            "authorized_by",
            "valid_from",
            "valid_until",
            "used",
            "used_at",
            "created_at",
        ]
        read_only_fields: ClassVar[list[str]] = ["id", "used_at", "created_at"]

    def validate_building(self, building):
        request = self.context["request"]
        if not request.user.buildings.filter(pk=building.pk).exists():
            raise serializers.ValidationError(
                "Building is outside your assigned scope."
            )
        return building

    def get_used(self, authorization) -> bool:
        return authorization.used_at is not None

    def validate(self, attrs):
        building = attrs.get("building", getattr(self.instance, "building", None))
        unit = attrs.get("unit", getattr(self.instance, "unit", None))
        valid_from = attrs.get("valid_from", getattr(self.instance, "valid_from", None))
        valid_until = attrs.get(
            "valid_until", getattr(self.instance, "valid_until", None)
        )
        if unit and unit.building_id != building.pk:
            raise serializers.ValidationError(
                {"unit": "Unit must belong to the selected building."}
            )
        if valid_from and valid_until and valid_until <= valid_from:
            raise serializers.ValidationError(
                {"valid_until": "Must be later than valid_from."}
            )
        if self.instance and self.instance.used_at:
            raise serializers.ValidationError(
                "A consumed authorization cannot be changed."
            )
        return attrs

    def create(self, validated_data):
        validated_data["authorized_by"] = self.context["request"].user
        return super().create(validated_data)


class AccessRecordSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True)
    checked_in_by_name = serializers.CharField(
        source="checked_in_by.get_full_name", read_only=True
    )
    checked_out_by_name = serializers.CharField(
        source="checked_out_by.get_full_name", read_only=True, allow_null=True
    )

    class Meta:
        model = AccessRecord
        fields: ClassVar[list[str]] = [
            "id",
            "authorization",
            "visitor_name",
            "visitor_document",
            "visitor_phone",
            "purpose",
            "building",
            "unit",
            "checked_in_at",
            "checked_in_by",
            "checked_in_by_name",
            "checked_out_at",
            "checked_out_by",
            "checked_out_by_name",
            "status",
        ]
        read_only_fields: ClassVar[list[str]] = fields


class CheckInSerializer(serializers.Serializer):
    authorization_id = serializers.IntegerField(required=False, min_value=1)
    visitor_name = serializers.CharField(max_length=150, required=False)
    visitor_document = serializers.CharField(
        max_length=100, required=False, allow_blank=True
    )
    visitor_phone = serializers.CharField(
        max_length=30, required=False, allow_blank=True
    )
    purpose = serializers.CharField(max_length=250, required=False, allow_blank=True)
    building = serializers.PrimaryKeyRelatedField(
        queryset=Building.objects.all(), required=False
    )
    unit = serializers.PrimaryKeyRelatedField(
        queryset=Unit.objects.all(), required=False, allow_null=True
    )

    def validate(self, attrs):
        request = self.context["request"]
        authorization_id = attrs.get("authorization_id")
        if authorization_id:
            if set(attrs) != {"authorization_id"}:
                raise serializers.ValidationError(
                    "Provide either authorization_id or manual visitor details, not both."
                )
            return attrs

        name = attrs.get("visitor_name", "").strip()
        if not name:
            raise serializers.ValidationError(
                {"visitor_name": "Required for manual check-in."}
            )
        building = attrs.get("building")
        if not building:
            raise serializers.ValidationError(
                {"building": "Required for manual check-in."}
            )
        if not request.user.buildings.filter(pk=building.pk).exists():
            raise serializers.ValidationError(
                {"building": "Building is outside your assigned scope."}
            )
        unit = attrs.get("unit")
        if unit and unit.building_id != building.pk:
            raise serializers.ValidationError(
                {"unit": "Unit must belong to the selected building."}
            )
        attrs["visitor_name"] = name
        return attrs


def authorization_is_current(authorization):
    now = timezone.now()
    return authorization.valid_from <= now <= authorization.valid_until
