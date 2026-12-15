from .models import User

# Single place that maps each role to what it can do.
ROLE_PERMISSIONS = {
    User.Role.ADMIN: frozenset({"manage_residents", "view_logbook", "edit_logbook"}),
    User.Role.SECURITY: frozenset({"view_logbook", "edit_logbook"}),
    User.Role.RESIDENT: frozenset({"view_own_unit"}),
}


def has_app_permission(user, permission):
    return permission in ROLE_PERMISSIONS.get(getattr(user, "role", None), frozenset())