from typing import ClassVar

from rest_framework import serializers

from .models import Building, Unit, Zone


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields: ClassVar = ["id", "name"]


class BuildingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Building
        fields: ClassVar = ["id", "name", "address", "floors", "zone"]


class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields: ClassVar = ["id", "name", "building"]
