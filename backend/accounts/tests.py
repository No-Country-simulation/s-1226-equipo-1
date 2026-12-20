from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from structure.models import Building, Unit, Zone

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

    def test_admin_can_manage_users_and_edit_logbook(self):
        self.assertTrue(has_app_permission(self.admin, "view_buildings"))
        self.assertTrue(has_app_permission(self.admin, "manage_buildings"))
        self.assertTrue(has_app_permission(self.admin, "manage_users"))
        self.assertTrue(has_app_permission(self.admin, "view_logbook"))
        self.assertTrue(has_app_permission(self.admin, "edit_logbook"))
        self.assertFalse(has_app_permission(self.admin, "view_own_unit"))

    def test_security_can_work_on_logbook_but_not_manage_users(self):
        self.assertTrue(has_app_permission(self.security, "view_logbook"))
        self.assertTrue(has_app_permission(self.security, "edit_logbook"))
        self.assertFalse(has_app_permission(self.security, "manage_users"))

    def test_resident_can_only_view_own_unit(self):
        self.assertTrue(has_app_permission(self.resident, "view_own_unit"))
        self.assertFalse(has_app_permission(self.resident, "view_logbook"))

    def test_account_without_role_has_no_permissions(self):
        self.assertFalse(has_app_permission(self.technical, "manage_users"))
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


class UserUnitAssignmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="Centro")
        cls.tower = Building.objects.create(
            name="Torre A", address="Calle 1", floors=5, zone=cls.zone
        )
        cls.unit_a = Unit.objects.create(name="101", building=cls.tower)
        cls.unit_b = Unit.objects.create(name="102", building=cls.tower)
        cls.resident = User.objects.create_user(
            username="maria", role=User.Role.RESIDENT
        )

    def test_user_without_assignment_has_no_units(self):
        self.assertEqual(self.resident.units.count(), 0)

    def test_user_can_be_assigned_to_multiple_units(self):
        self.resident.units.add(self.unit_a, self.unit_b)

        self.assertEqual(
            set(self.resident.units.all()), {self.unit_a, self.unit_b}
        )

    def test_unit_sees_its_assigned_users_via_related_name(self):
        self.resident.units.add(self.unit_a)

        self.assertEqual(set(self.unit_a.users.all()), {self.resident})
        self.assertEqual(self.unit_b.users.count(), 0)


class JwtAuthenticationTests(TestCase):
    """Standard SimpleJWT token endpoints under `/api/token/`."""

    PASSWORD = "secret123"

    @classmethod
    def setUpTestData(cls):
        cls.users = {
            role: User.objects.create_user(
                username=f"user-{role}",
                email=f"{role}@example.com",
                password=cls.PASSWORD,
                role=role,
            )
            for role in (User.Role.ADMIN, User.Role.RESIDENT, User.Role.SECURITY)
        }
        cls.zone = Zone.objects.create(name="Centro")
        cls.tower = Building.objects.create(
            name="Torre A", address="Calle 1", floors=5, zone=cls.zone
        )
        cls.users[User.Role.ADMIN].buildings.add(cls.tower)

    def setUp(self):
        self.client = APIClient()

    def obtain_tokens(self, email, password=None):
        return self.client.post(
            "/api/token/",
            {"email": email, "password": password or self.PASSWORD},
            format="json",
        )

    def test_login_returns_token_pair_for_every_role(self):
        for role, user in self.users.items():
            with self.subTest(role=role):
                response = self.obtain_tokens(user.email)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertIn("access", response.json())
                self.assertIn("refresh", response.json())

    def test_login_with_wrong_password_is_unauthorized(self):
        response = self.obtain_tokens("admin@example.com", password="wrong-password")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_cannot_login(self):
        User.objects.create_user(
            username="inactive",
            email="inactive@example.com",
            password=self.PASSWORD,
            role=User.Role.RESIDENT,
            is_active=False,
        )

        response = self.obtain_tokens("inactive@example.com")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_returns_new_access_and_rotates_refresh(self):
        tokens = self.obtain_tokens("admin@example.com").json()

        response = self.client.post(
            "/api/token/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.json())
        self.assertIn("refresh", response.json())
        self.assertNotEqual(response.json()["refresh"], tokens["refresh"])

    def test_rotated_refresh_token_cannot_be_reused(self):
        tokens = self.obtain_tokens("admin@example.com").json()
        self.client.post(
            "/api/token/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )

        response = self.client.post(
            "/api/token/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_verify_accepts_valid_and_rejects_invalid_token(self):
        tokens = self.obtain_tokens("admin@example.com").json()

        valid = self.client.post(
            "/api/token/verify/", {"token": tokens["access"]}, format="json"
        )
        invalid = self.client.post(
            "/api/token/verify/", {"token": "invalid"}, format="json"
        )

        self.assertEqual(valid.status_code, status.HTTP_200_OK)
        self.assertEqual(invalid.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_blacklisted_refresh_token_cannot_be_used_again(self):
        tokens = self.obtain_tokens("admin@example.com").json()

        logout = self.client.post(
            "/api/token/blacklist/", {"refresh": tokens["refresh"]}, format="json"
        )
        response = self.client.post(
            "/api/token/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(logout.status_code, status.HTTP_200_OK)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_access_token_authenticates_protected_building_list(self):
        tokens = self.obtain_tokens("admin@example.com").json()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        response = self.client.get("/api/buildings/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.json()], [self.tower.pk])

    def test_protected_building_list_without_token_is_unauthorized(self):
        response = self.client.get("/api/buildings/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_deactivated_after_token_issue_is_rejected(self):
        tokens = self.obtain_tokens("admin@example.com").json()
        self.users[User.Role.ADMIN].is_active = False
        self.users[User.Role.ADMIN].save()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        self.assertEqual(
            self.client.get("/api/buildings/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        refresh = self.client.post(
            "/api/token/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(refresh.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_resident_token_without_permission_is_forbidden(self):
        tokens = self.obtain_tokens("resident@example.com").json()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        self.assertEqual(
            self.client.get("/api/buildings/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_token_types_are_not_interchangeable(self):
        tokens = self.obtain_tokens("admin@example.com").json()

        as_refresh = self.client.post(
            "/api/token/refresh/", {"refresh": tokens["access"]}, format="json"
        )
        self.assertEqual(as_refresh.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['refresh']}")
        self.assertEqual(
            self.client.get("/api/buildings/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class UserAdminEndpointTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="Centro")
        cls.tower_a = Building.objects.create(
            name="Torre A", address="Calle 1", floors=5, zone=cls.zone
        )
        cls.tower_b = Building.objects.create(
            name="Torre B", address="Calle 2", floors=8, zone=cls.zone
        )
        cls.unit_a = Unit.objects.create(name="101", building=cls.tower_a)
        cls.admin = User.objects.create_user(
            username="boss", email="boss@example.com", role=User.Role.ADMIN
        )
        cls.resident = User.objects.create_user(
            username="vecina", email="vecina@example.com", role=User.Role.RESIDENT
        )
        cls.security = User.objects.create_user(
            username="guardia",
            email="guardia@example.com",
            role=User.Role.SECURITY,
        )
        cls.target = User.objects.create_user(
            username="maria",
            email="maria@example.com",
            role=User.Role.RESIDENT,
        )
        cls.target.buildings.add(cls.tower_a)
        cls.target.units.add(cls.unit_a)

    def setUp(self):
        self.client = APIClient()

    def detail_url(self, pk):
        return reverse("user-detail", kwargs={"pk": pk})

    def test_anonymous_cannot_list_users(self):
        response = self.client.get(reverse("user-list"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_anonymous_cannot_retrieve_a_user(self):
        response = self.client.get(self.detail_url(self.target.pk))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_resident_without_manage_users_cannot_list_users(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.get(reverse("user-list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_security_without_manage_users_cannot_update_a_user(self):
        self.client.force_authenticate(user=self.security)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"role": "security"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.target.refresh_from_db()
        self.assertEqual(self.target.role, User.Role.RESIDENT)

    def test_admin_lists_users_without_password(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("user-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.json()]
        self.assertIn(self.target.pk, ids)
        for item in response.json():
            self.assertNotIn("password", item)

    def test_admin_retrieves_a_user_detail(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.detail_url(self.target.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payload = response.json()
        self.assertEqual(payload["username"], "maria")
        self.assertEqual(payload["email"], "maria@example.com")
        self.assertEqual(payload["role"], "resident")
        self.assertEqual(payload["buildings"], [self.tower_a.pk])
        self.assertEqual(payload["units"], [self.unit_a.pk])
        self.assertNotIn("password", payload)

    def test_admin_gets_404_for_a_missing_user(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.detail_url(999))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_can_change_role(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"role": "security"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.target.refresh_from_db()
        self.assertEqual(self.target.role, User.Role.SECURITY)

    def test_admin_can_assign_buildings_and_units(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {
                "buildings": [self.tower_a.pk, self.tower_b.pk],
                "units": [self.unit_a.pk],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(self.target.buildings.all()), {self.tower_a, self.tower_b}
        )
        self.assertEqual(set(self.target.units.all()), {self.unit_a})

    def test_admin_can_clear_assignments(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"buildings": [], "units": []},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.target.buildings.count(), 0)
        self.assertEqual(self.target.units.count(), 0)

    def test_patch_with_unknown_building_id_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"buildings": [999]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(self.target.buildings.all()), {self.tower_a})

    def test_patch_with_unknown_unit_id_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"units": [999]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(self.target.units.all()), {self.unit_a})

    def test_admin_cannot_change_username_or_email(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"username": "otra", "email": "otra@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.target.refresh_from_db()
        self.assertEqual(self.target.username, "maria")
        self.assertEqual(self.target.email, "maria@example.com")
