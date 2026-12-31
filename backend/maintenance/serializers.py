from typing import ClassVar

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from accounts.models import User
from structure.models import UnitResident

from .models import MaintenanceTicket, TicketHistory
from .validators import validate_maintenance_photo


class TicketHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.get_full_name", read_only=True)

    class Meta:
        model = TicketHistory
        fields: ClassVar[list[str]] = [
            "id",
            "actor",
            "actor_name",
            "status_from",
            "status_to",
            "comment",
            "visibility",
            "created_at",
        ]
        read_only_fields: ClassVar[list[str]] = fields


class MaintenanceTicketSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(
        source="created_by.get_full_name", read_only=True
    )
    assigned_to_name = serializers.CharField(
        source="assigned_to.get_full_name", read_only=True, allow_null=True
    )
    closed_by_name = serializers.CharField(
        source="closed_by.get_full_name", read_only=True, allow_null=True
    )
    history = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceTicket
        fields: ClassVar[list[str]] = [
            "id",
            "title",
            "description",
            "building",
            "unit",
            "location",
            "photo",
            "created_by",
            "created_by_name",
            "status",
            "assigned_to",
            "assigned_to_name",
            "assignee_name",
            "solution",
            "created_at",
            "updated_at",
            "closed_at",
            "closed_by",
            "closed_by_name",
            "history",
        ]
        read_only_fields: ClassVar[list[str]] = fields

    @extend_schema_field(TicketHistorySerializer(many=True))
    def get_history(self, ticket):
        history = ticket.history.select_related("actor")
        request = self.context.get("request")
        user = request.user if request else None
        if not user or user.role not in {User.Role.ADMIN, User.Role.MAINTENANCE}:
            history = history.filter(visibility=TicketHistory.Visibility.PUBLIC)
        return TicketHistorySerializer(history, many=True, context=self.context).data


class MaintenanceTicketCreateSerializer(serializers.ModelSerializer):
    photo = serializers.ImageField(
        required=False,
        allow_null=True,
        validators=[validate_maintenance_photo],
    )

    class Meta:
        model = MaintenanceTicket
        fields: ClassVar[list[str]] = [
            "title",
            "description",
            "building",
            "unit",
            "location",
            "photo",
        ]
        extra_kwargs: ClassVar[dict] = {
            "unit": {"required": False, "allow_null": True},
            "location": {"required": False, "allow_blank": True},
            "photo": {"required": False, "allow_null": True},
        }

    def validate(self, attrs):
        request = self.context["request"]
        building = attrs["building"]
        unit = attrs.get("unit")
        location = attrs.get("location", "").strip()
        if bool(unit) == bool(location):
            raise serializers.ValidationError(
                "Indica una unidad o una ubicación de área común, pero no ambas."
            )
        if unit and unit.building_id != building.pk:
            raise serializers.ValidationError(
                {"unit": "La unidad debe pertenecer al edificio seleccionado."}
            )
        if request.user.role == User.Role.RESIDENT:
            resident_units = UnitResident.objects.filter(
                user=request.user, unit__building=building, is_active=True
            )
            if unit:
                resident_units = resident_units.filter(unit=unit)
            if not resident_units.exists():
                raise serializers.ValidationError(
                    {
                        "building": "El edificio o la unidad no están asignados a tu cuenta."
                    }
                )
        elif not request.user.buildings.filter(pk=building.pk).exists():
            raise serializers.ValidationError(
                {"building": "El edificio está fuera de tu alcance."}
            )
        attrs["location"] = location
        return attrs

    def create(self, validated_data):
        ticket = MaintenanceTicket.objects.create(
            created_by=self.context["request"].user, **validated_data
        )
        TicketHistory.objects.create(
            ticket=ticket,
            actor=ticket.created_by,
            status_to=ticket.status,
            comment="Incidencia registrada.",
        )
        return ticket


class TicketAssignmentSerializer(serializers.Serializer):
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.MAINTENANCE), required=False
    )
    assignee_name = serializers.CharField(max_length=150, required=False)

    def validate(self, attrs):
        has_user = bool(attrs.get("assigned_to"))
        has_name = bool(attrs.get("assignee_name", "").strip())
        if has_user == has_name:
            raise serializers.ValidationError(
                "Asigna una cuenta interna o escribe el nombre de un proveedor externo."
            )
        if attrs.get("assignee_name"):
            attrs["assignee_name"] = attrs["assignee_name"].strip()
        return attrs


class TicketUpdateSerializer(serializers.Serializer):
    comment = serializers.CharField(max_length=4000)
    visibility = serializers.ChoiceField(
        choices=TicketHistory.Visibility.choices,
        default=TicketHistory.Visibility.PUBLIC,
    )

    def validate(self, attrs):
        if self.context["request"].user.role == User.Role.MAINTENANCE:
            attrs["visibility"] = TicketHistory.Visibility.INTERNAL
        return attrs


class TicketCloseSerializer(serializers.Serializer):
    solution = serializers.CharField(
        max_length=4000, allow_blank=False, trim_whitespace=True
    )
