from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from structure.models import Building, Zone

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
        self.assertTrue(has_app_permission(self.admin, "view_buildings"))
        self.assertTrue(has_app_permission(self.admin, "manage_buildings"))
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


class UserBuildingAssignmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="Centro")
        cls.tower_a = Building.objects.create(
            name="Torre A", address="Calle 1", floors=5, zone=cls.zone
        )
        cls.tower_b = Building.objects.create(
            name="Torre B", address="Calle 2", floors=8, zone=cls.zone
        )
        cls.resident = User.objects.create_user(
            username="maria", role=User.Role.RESIDENT
        )

    def test_user_without_assignment_has_no_buildings(self):
        self.assertEqual(self.resident.buildings.count(), 0)

    def test_user_can_be_assigned_to_multiple_buildings(self):
        self.resident.buildings.add(self.tower_a, self.tower_b)

        self.assertEqual(
            set(self.resident.buildings.all()), {self.tower_a, self.tower_b}
        )

    def test_building_sees_its_assigned_users_via_related_name(self):
        self.resident.buildings.add(self.tower_a)

        self.assertEqual(set(self.tower_a.users.all()), {self.resident})
        self.assertEqual(self.tower_b.users.count(), 0)
