from typing import ClassVar

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Building, Unit, Zone


@extend_schema_field(OpenApiTypes.INT32)
class BuildingFloorsField(serializers.IntegerField):
    def __init__(self, **kwargs):
        super().__init__(min_value=0, max_value=32767, **kwargs)


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields: ClassVar = ["id", "name"]


class BuildingSerializer(serializers.ModelSerializer):
    floors = BuildingFloorsField()

    class Meta:
        model = Building
        fields: ClassVar = ["id", "name", "address", "floors", "zone"]


class InitialBuildingSetupSerializer(serializers.Serializer):
    zone_name = serializers.CharField(max_length=100, trim_whitespace=True)
    building_name = serializers.CharField(max_length=120, trim_whitespace=True)
    address = serializers.CharField(max_length=200, trim_whitespace=True)
    floors = BuildingFloorsField()


class InitialBuildingSetupResponseSerializer(serializers.Serializer):
    zone = ZoneSerializer()
    building = BuildingSerializer()


class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields: ClassVar = ["id", "name", "building"]
