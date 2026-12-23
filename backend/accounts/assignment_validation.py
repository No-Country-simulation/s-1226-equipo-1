from rest_framework import serializers


def validate_assignment_scope(buildings, units, allowed_building_ids):
    """Validate a resolved set of buildings and units against one actor's scope."""
    allowed_ids = set(allowed_building_ids)
    outside_buildings = [
        building for building in buildings if building.pk not in allowed_ids
    ]
    if outside_buildings:
        raise serializers.ValidationError(
            {"buildings": ["No puedes asignar edificios fuera de tu alcance."]}
        )

    assigned_building_ids = {building.pk for building in buildings}
    if any(unit.building_id not in assigned_building_ids for unit in units):
        raise serializers.ValidationError(
            {"units": ["Cada unidad debe pertenecer a un edificio asignado."]}
        )
