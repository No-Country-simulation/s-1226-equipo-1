from typing import ClassVar

from django.db.models import Q
from rest_framework import serializers

from accounts.models import User
from structure.models import Building, Unit, UnitResident

from .models import Package


class PackageSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True)
    building_name = serializers.CharField(source="building.name", read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    recipient_name = serializers.CharField(
        source="recipient.get_full_name", read_only=True
    )
    recipient_email = serializers.EmailField(source="recipient.email", read_only=True)
    received_by_name = serializers.CharField(
        source="received_by.get_full_name", read_only=True
    )
    delivered_by_name = serializers.CharField(
        source="delivered_by.get_full_name", read_only=True, allow_null=True
    )

    class Meta:
        model = Package
        fields: ClassVar[list[str]] = [
            "id",
            "carrier",
            "tracking_reference",
            "description",
            "building",
            "building_name",
            "unit",
            "unit_name",
            "recipient",
            "recipient_name",
            "recipient_email",
            "received_by",
            "received_by_name",
            "received_at",
            "delivered_by",
            "delivered_by_name",
            "delivered_at",
            "status",
        ]
        read_only_fields: ClassVar[list[str]] = fields


class PackageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Package
        fields: ClassVar[list[str]] = [
            "id",
            "carrier",
            "tracking_reference",
            "description",
            "building",
            "unit",
            "recipient",
            "received_by",
            "received_at",
            "delivered_by",
            "delivered_at",
            "status",
        ]
        read_only_fields: ClassVar[list[str]] = [
            "id",
            "received_by",
            "received_at",
            "delivered_by",
            "delivered_at",
            "status",
        ]

    def validate(self, attrs):
        request = self.context["request"]
        building = attrs["building"]
        unit = attrs["unit"]
        recipient = attrs["recipient"]

        if not request.user.buildings.filter(pk=building.pk).exists():
            raise serializers.ValidationError(
                {"building": "El edificio está fuera de tu alcance."}
            )
        if unit.building_id != building.pk:
            raise serializers.ValidationError(
                {"unit": "La unidad debe pertenecer al edificio seleccionado."}
            )
        if recipient.role != User.Role.RESIDENT:
            raise serializers.ValidationError(
                {"recipient": "El destinatario debe ser un residente."}
            )
        if not UnitResident.objects.filter(
            user=recipient, unit=unit, is_active=True
        ).exists():
            raise serializers.ValidationError(
                {"recipient": "El residente no está asignado a esta unidad."}
            )
        return attrs

    def create(self, validated_data):
        validated_data["received_by"] = self.context["request"].user
        return super().create(validated_data)


class PackageUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Package
        fields: ClassVar[list[str]] = ["carrier", "tracking_reference", "description"]
        extra_kwargs: ClassVar[dict] = {
            "carrier": {"required": False},
            "tracking_reference": {"required": False},
            "description": {"required": False},
        }

    def validate(self, attrs):
        if self.instance.delivered_at is not None:
            raise serializers.ValidationError(
                "No se puede modificar un paquete después de su entrega."
            )
        if not attrs:
            raise serializers.ValidationError(
                "Indica al menos un campo para actualizar."
            )
        return attrs

    def to_internal_value(self, data):
        unknown_fields = set(data) - set(self.fields)
        if unknown_fields:
            raise serializers.ValidationError(
                {
                    field: "Este campo no se puede modificar."
                    for field in sorted(unknown_fields)
                }
            )
        return super().to_internal_value(data)


def package_search(queryset, search):
    return queryset.filter(
        Q(tracking_reference__icontains=search)
        | Q(carrier__icontains=search)
        | Q(description__icontains=search)
        | Q(unit__name__icontains=search)
        | Q(recipient__first_name__icontains=search)
        | Q(recipient__last_name__icontains=search)
        | Q(recipient__email__icontains=search)
    ).distinct()


def scoped_package_fields(request):
    return {
        "building": Building.objects.filter(users=request.user),
        "unit": Unit.objects.filter(building__users=request.user),
        "recipient": User.objects.filter(
            Q(role=User.Role.RESIDENT)
            & Q(
                unit_relationships__unit__building__users=request.user,
                unit_relationships__is_active=True,
            )
        ).distinct(),
    }
