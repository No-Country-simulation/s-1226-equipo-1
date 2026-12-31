from typing import ClassVar

from django.utils import timezone
from rest_framework import serializers

from accounts.models import User
from structure.models import UnitResident

from .models import BuildingEvent


class BuildingEventSerializer(serializers.ModelSerializer):
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    created_by_name = serializers.CharField(
        source="created_by.get_full_name", read_only=True
    )
    updated_by_name = serializers.CharField(
        source="updated_by.get_full_name", read_only=True, allow_null=True
    )

    class Meta:
        model = BuildingEvent
        fields: ClassVar[list[str]] = [
            "id",
            "event_type",
            "common_area_name",
            "building",
            "unit",
            "unit_name",
            "starts_at",
            "ends_at",
            "status",
            "notes",
            "created_by",
            "created_by_name",
            "created_at",
            "updated_by",
            "updated_by_name",
            "updated_at",
            "completed_at",
        ]
        read_only_fields: ClassVar[list[str]] = [
            "id",
            "status",
            "created_by",
            "created_at",
            "updated_by",
            "updated_at",
            "completed_at",
        ]


class BuildingEventCreateSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(
        choices=BuildingEvent.Status.choices, required=False
    )

    class Meta:
        model = BuildingEvent
        fields: ClassVar[list[str]] = [
            "event_type",
            "common_area_name",
            "building",
            "unit",
            "starts_at",
            "ends_at",
            "status",
            "notes",
        ]
        extra_kwargs: ClassVar[dict] = {
            "common_area_name": {"required": False, "allow_blank": True},
            "notes": {"required": False, "allow_blank": True},
        }

    def validate(self, attrs):
        request = self.context["request"]
        building = attrs["building"]
        unit = attrs["unit"]
        event_type = attrs["event_type"]
        area_name = attrs.get("common_area_name", "").strip()
        if unit.building_id != building.pk:
            raise serializers.ValidationError(
                {"unit": "La unidad debe pertenecer al edificio seleccionado."}
            )
        if attrs["ends_at"] <= attrs["starts_at"]:
            raise serializers.ValidationError(
                {"ends_at": "Debe ser posterior a starts_at."}
            )
        if event_type == BuildingEvent.EventType.COMMON_AREA and not area_name:
            raise serializers.ValidationError(
                {"common_area_name": "Este campo es requerido para áreas comunes."}
            )
        if event_type == BuildingEvent.EventType.MOVE and area_name:
            raise serializers.ValidationError(
                {"common_area_name": "No corresponde para una mudanza."}
            )

        if request.user.role == User.Role.RESIDENT:
            if event_type != BuildingEvent.EventType.COMMON_AREA:
                raise serializers.ValidationError(
                    {
                        "event_type": "Los residentes solo pueden solicitar áreas comunes."
                    }
                )
            if not UnitResident.objects.filter(
                user=request.user, unit=unit, is_active=True
            ).exists():
                raise serializers.ValidationError(
                    {"unit": "La unidad no está asignada a tu cuenta."}
                )
            if "status" in attrs:
                raise serializers.ValidationError(
                    {"status": "El estado inicial de una solicitud es requested."}
                )
            attrs["status"] = BuildingEvent.Status.REQUESTED
        else:
            if not request.user.buildings.filter(pk=building.pk).exists():
                raise serializers.ValidationError(
                    {"building": "El edificio está fuera de tu alcance."}
                )
            attrs["status"] = attrs.get("status", BuildingEvent.Status.SCHEDULED)
            if attrs["status"] not in {
                BuildingEvent.Status.SCHEDULED,
                BuildingEvent.Status.COMPLETED,
            }:
                raise serializers.ValidationError(
                    {"status": "El personal registra eventos scheduled o completed."}
                )
        attrs["common_area_name"] = area_name
        return attrs

    def create(self, validated_data):
        actor = self.context["request"].user
        event = BuildingEvent.objects.create(created_by=actor, **validated_data)
        if event.status == BuildingEvent.Status.COMPLETED:
            event.complete(actor)
            event.save(
                update_fields=["status", "completed_at", "updated_by", "updated_at"]
            )
        return event


class BuildingEventUpdateSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(choices=BuildingEvent.Status.choices)

    class Meta:
        model = BuildingEvent
        fields: ClassVar[list[str]] = ["status", "notes"]
        extra_kwargs: ClassVar[dict] = {
            "notes": {"required": False, "allow_blank": True}
        }

    def validate(self, attrs):
        if "status" not in attrs:
            raise serializers.ValidationError(
                {"status": "Indica el nuevo estado del evento."}
            )
        return attrs

    def validate_status(self, value):
        current = self.instance.status
        valid_transitions = {
            BuildingEvent.Status.REQUESTED: {
                BuildingEvent.Status.SCHEDULED,
                BuildingEvent.Status.CANCELLED,
            },
            BuildingEvent.Status.SCHEDULED: {
                BuildingEvent.Status.COMPLETED,
                BuildingEvent.Status.CANCELLED,
            },
        }
        if value not in valid_transitions.get(current, set()):
            raise serializers.ValidationError(
                "La transición de estado solicitada no está permitida."
            )
        return value

    def update(self, instance, validated_data):
        status_value = validated_data.pop("status")
        instance.status = status_value
        instance.updated_by = self.context["request"].user
        instance.updated_at = timezone.now()
        if status_value == BuildingEvent.Status.COMPLETED:
            instance.completed_at = instance.updated_at
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance
