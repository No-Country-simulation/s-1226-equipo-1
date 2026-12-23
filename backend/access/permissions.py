from rest_framework.permissions import SAFE_METHODS

from accounts.permissions import HasAppPermission, Permission
from structure.models import Unit


class LogbookPermissionMixin:
    """Use existing role permissions; record scope is applied in each queryset."""

    def get_permissions(self):
        required = (
            Permission.VIEW_LOGBOOK
            if self.request.method in SAFE_METHODS
            else Permission.EDIT_LOGBOOK
        )
        return [HasAppPermission(required)]


class BuildingScopeMixin:
    """Building access is the current scope; unit membership is a future hook."""

    def accessible_buildings(self):
        return self.request.user.buildings.all()

    def accessible_units(self, building=None):
        # UnitResident.relationship_type is not present yet. Keep the hook isolated
        # so resident/unit scope can be added without changing access record models.
        units = Unit.objects.filter(building__in=self.accessible_buildings())
        if building is not None:
            units = units.filter(building=building)
        return units
