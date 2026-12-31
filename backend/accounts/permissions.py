from django.db import models
from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import User


class Permission(models.TextChoices):
    VIEW_DASHBOARD = "view_dashboard", "View dashboard"
    VIEW_ZONES = "view_zones", "View zones"
    MANAGE_ZONES = "manage_zones", "Manage zones"
    VIEW_BUILDINGS = "view_buildings", "View buildings"
    MANAGE_BUILDINGS = "manage_buildings", "Manage buildings"
    MANAGE_USERS = "manage_users", "Manage users"
    VIEW_LOGBOOK = "view_logbook", "View logbook"
    EDIT_LOGBOOK = "edit_logbook", "Edit logbook"
    VIEW_UNITS = "view_units", "View units"
    MANAGE_UNITS = "manage_units", "Manage units"
    VIEW_PACKAGES = "view_packages", "View packages"
    MANAGE_PACKAGES = "manage_packages", "Manage packages"
    VIEW_BUILDING_EVENTS = "view_building_events", "View building events"
    MANAGE_BUILDING_EVENTS = "manage_building_events", "Manage building events"
    REQUEST_COMMON_AREAS = "request_common_areas", "Request common areas"
    VIEW_TICKETS = "view_tickets", "View maintenance tickets"
    CREATE_TICKETS = "create_tickets", "Create maintenance tickets"
    MANAGE_TICKETS = "manage_tickets", "Manage assigned maintenance tickets"
    ASSIGN_TICKETS = "assign_tickets", "Assign maintenance tickets"
    CLOSE_TICKETS = "close_tickets", "Close maintenance tickets"


# Single place that maps each role to what it can do.
ROLE_PERMISSIONS = {
    User.Role.ADMIN: frozenset(
        {
            Permission.VIEW_DASHBOARD,
            Permission.VIEW_ZONES,
            Permission.MANAGE_ZONES,
            Permission.VIEW_BUILDINGS,
            Permission.MANAGE_BUILDINGS,
            Permission.MANAGE_USERS,
            Permission.VIEW_LOGBOOK,
            Permission.EDIT_LOGBOOK,
            Permission.VIEW_UNITS,
            Permission.MANAGE_UNITS,
            Permission.VIEW_PACKAGES,
            Permission.MANAGE_PACKAGES,
            Permission.VIEW_BUILDING_EVENTS,
            Permission.MANAGE_BUILDING_EVENTS,
            Permission.VIEW_TICKETS,
            Permission.CREATE_TICKETS,
            Permission.MANAGE_TICKETS,
            Permission.ASSIGN_TICKETS,
            Permission.CLOSE_TICKETS,
        }
    ),
    User.Role.SECURITY: frozenset(
        {
            Permission.VIEW_DASHBOARD,
            Permission.VIEW_LOGBOOK,
            Permission.EDIT_LOGBOOK,
            Permission.VIEW_PACKAGES,
            Permission.MANAGE_PACKAGES,
            Permission.VIEW_BUILDING_EVENTS,
            Permission.MANAGE_BUILDING_EVENTS,
            Permission.VIEW_TICKETS,
            Permission.CREATE_TICKETS,
        }
    ),
    User.Role.RESIDENT: frozenset(
        {
            Permission.VIEW_DASHBOARD,
            Permission.VIEW_UNITS,
            Permission.VIEW_PACKAGES,
            Permission.VIEW_BUILDING_EVENTS,
            Permission.REQUEST_COMMON_AREAS,
            Permission.VIEW_TICKETS,
            Permission.CREATE_TICKETS,
        }
    ),
    User.Role.MAINTENANCE: frozenset(
        {
            Permission.VIEW_DASHBOARD,
            Permission.VIEW_TICKETS,
            Permission.MANAGE_TICKETS,
        }
    ),
}


def has_app_permission(user, permission):
    return permission in ROLE_PERMISSIONS.get(getattr(user, "role", None), frozenset())


class HasAppPermission(BasePermission):
    """Allows access when the user's role grants the permission given to this instance."""

    def __init__(self, required_permission):
        self.required_permission = required_permission

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        return has_app_permission(user, self.required_permission)


class ViewManagePermissionMixin:
    # Views declare ``view_permission`` and ``manage_permission``.
    # Safe methods require ``view_permission``; every other method requires
    # ``manage_permission``.
    # A plain comment, not a docstring: drf-spectacular would publish a
    # docstring inherited from this mixin as the description of every
    # operation of the views that use it.

    view_permission = None
    manage_permission = None

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [HasAppPermission(self.view_permission)]
        return [HasAppPermission(self.manage_permission)]
