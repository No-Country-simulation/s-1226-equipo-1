from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from .models import User
from .permissions import ROLE_PERMISSIONS, has_app_permission


class UserModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin", role=User.Role.ADMIN
        )

    def test_create_user_has_no_role_by_default(self):
        user = User.objects.create_user(username="plain")

        self.assertEqual(user.role, "")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_create_superuser_forces_staff_and_superuser_without_role(self):
        technical = User.objects.create_superuser(username="tech")

        self.assertEqual(technical.role, "")
        self.assertTrue(technical.is_staff)
        self.assertTrue(technical.is_superuser)

    def test_role_choices_are_the_mvp_roles(self):
        self.assertEqual(
            dict(User.Role.choices),
            {
                "admin": "Administrator",
                "resident": "Resident",
                "security": "Security / Reception",
            },
        )


class HasAppPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin", role=User.Role.ADMIN
        )
        cls.security = User.objects.create_user(
            username="guard", role=User.Role.SECURITY
        )
        cls.resident = User.objects.create_user(
            username="resident", role=User.Role.RESIDENT
        )
        cls.technical = User.objects.create_superuser(username="tech")

    def test_admin_can_manage_residents_and_edit_logbook(self):
        self.assertTrue(has_app_permission(self.admin, "manage_residents"))
        self.assertTrue(has_app_permission(self.admin, "view_logbook"))
        self.assertTrue(has_app_permission(self.admin, "edit_logbook"))
        self.assertFalse(has_app_permission(self.admin, "view_own_unit"))

    def test_security_can_work_on_logbook_but_not_manage_residents(self):
        self.assertTrue(has_app_permission(self.security, "view_logbook"))
        self.assertTrue(has_app_permission(self.security, "edit_logbook"))
        self.assertFalse(has_app_permission(self.security, "manage_residents"))

    def test_resident_can_only_view_own_unit(self):
        self.assertTrue(has_app_permission(self.resident, "view_own_unit"))
        self.assertFalse(has_app_permission(self.resident, "view_logbook"))

    def test_account_without_role_has_no_permissions(self):
        self.assertFalse(has_app_permission(self.technical, "manage_residents"))
        self.assertFalse(has_app_permission(self.technical, "view_logbook"))
        self.assertFalse(has_app_permission(self.technical, "view_own_unit"))

    def test_anonymous_user_has_no_permissions(self):
        # AnonymousUser has no "role" attribute: getattr must keep this safe.
        self.assertFalse(has_app_permission(AnonymousUser(), "view_logbook"))

    def test_role_permissions_cover_exactly_the_mvp_roles(self):
        self.assertEqual(
            set(ROLE_PERMISSIONS),
            {User.Role.ADMIN, User.Role.RESIDENT, User.Role.SECURITY},
        )
