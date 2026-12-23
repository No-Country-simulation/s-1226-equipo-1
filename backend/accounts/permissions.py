from django.db import models
from rest_framework.permissions import BasePermission

from .models import User


class Permission(models.TextChoices):
    VIEW_BUILDINGS = "view_buildings", "View buildings"
    MANAGE_BUILDINGS = "manage_buildings", "Manage buildings"
    MANAGE_USERS = "manage_users", "Manage users"
    VIEW_LOGBOOK = "view_logbook", "View logbook"
    EDIT_LOGBOOK = "edit_logbook", "Edit logbook"
    VIEW_UNITS = "view_units", "View units"
    MANAGE_UNITS = "manage_units", "Manage units"


# Single place that maps each role to what it can do.
ROLE_PERMISSIONS = {
    User.Role.ADMIN: frozenset(
        {
            Permission.VIEW_BUILDINGS,
            Permission.MANAGE_BUILDINGS,
            Permission.MANAGE_USERS,
            Permission.VIEW_LOGBOOK,
            Permission.EDIT_LOGBOOK,
            Permission.VIEW_UNITS,
            Permission.MANAGE_UNITS,
        }
    ),
    User.Role.SECURITY: frozenset(
        {
            Permission.VIEW_LOGBOOK,
            Permission.EDIT_LOGBOOK,
        }
    ),
    User.Role.RESIDENT: frozenset(
        {
            Permission.VIEW_UNITS,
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
