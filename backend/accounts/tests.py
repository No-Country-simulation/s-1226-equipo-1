from io import StringIO

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APIRequestFactory

from structure.models import Building, Zone

from .models import User
from .permissions import (
    ROLE_PERMISSIONS,
    Permission,
    ViewManagePermissionMixin,
    has_app_permission,
)


class UserModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            role=User.Role.ADMIN,
        )

    def test_create_user_is_not_staff_nor_superuser(self):
        self.assertEqual(self.admin.role, User.Role.ADMIN)
        self.assertFalse(self.admin.is_staff)
        self.assertFalse(self.admin.is_superuser)

    def test_create_superuser_keeps_its_explicit_role(self):
        technical = User.objects.create_superuser(
            username="tech", email="tech@example.com", role=User.Role.ADMIN
        )

        self.assertEqual(technical.role, User.Role.ADMIN)
        self.assertTrue(technical.is_staff)
        self.assertTrue(technical.is_superuser)

    def test_createsuperuser_command_requires_email_and_role(self):
        for options in (
            {"email": "tech@example.com"},
            {"role": User.Role.ADMIN},
        ):
            with self.subTest(options=options), self.assertRaises(CommandError):
                call_command(
                    "createsuperuser",
                    interactive=False,
                    username="tech",
                    stdout=StringIO(),
                    **options,
                )

        self.assertFalse(User.objects.filter(username="tech").exists())

    def test_duplicate_email_is_rejected_by_the_database(self):
        with (
            self.assertRaisesMessage(IntegrityError, "email"),
            transaction.atomic(),
        ):
            User.objects.create_user(
                username="other", email=self.admin.email, role=User.Role.RESIDENT
            )

    def test_email_differing_only_in_case_is_rejected_by_the_database(self):
        with (
            self.assertRaisesMessage(IntegrityError, "accounts_user_email_ci_unique"),
            transaction.atomic(),
        ):
            User.objects.create_user(
                username="other",
                email=self.admin.email.capitalize(),
                role=User.Role.RESIDENT,
            )

    def test_invalid_role_is_rejected_by_the_database(self):
        for role in ("banana", ""):
            with (
                self.subTest(role=role),
                self.assertRaisesMessage(IntegrityError, "accounts_user_role_valid"),
                transaction.atomic(),
            ):
                User.objects.create_user(
                    username="other", email="other@example.com", role=role
                )

    def test_user_without_role_is_rejected_by_the_database(self):
        with (
            self.assertRaisesMessage(IntegrityError, "accounts_user_role_valid"),
            transaction.atomic(),
        ):
            User.objects.create_user(username="other", email="other@example.com")

    def test_blank_required_fields_fail_validation(self):
        for field in ("first_name", "last_name", "email", "role"):
            with self.subTest(field=field):
                values = {
                    "username": "other",
                    "password": "unused",
                    "first_name": "Ana",
                    "last_name": "Lopez",
                    "email": "other@example.com",
                    "role": User.Role.RESIDENT,
                    field: "",
                }

                with self.assertRaises(ValidationError) as context:
                    User(**values).full_clean()

                self.assertEqual(set(context.exception.error_dict), {field})

    def test_role_choices_are_the_mvp_roles(self):
        self.assertEqual(
            dict(User.Role.choices),
            {
                "admin": "Administrator",
                "resident": "Resident",
                "security": "Security / Reception",
            },
        )


class UserAdminAddFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.technical = User.objects.create_superuser(
            username="tech", email="tech@example.com", role=User.Role.ADMIN
        )

    def setUp(self):
        self.client.force_login(self.technical)

    def add_user(self, **overrides):
        data = {
            "username": "maria",
            "first_name": "Maria",
            "last_name": "Lopez",
            "email": "maria@example.com",
            "role": User.Role.RESIDENT,
            "usable_password": "true",
            "password1": "a-Long-test-pass-81",
            "password2": "a-Long-test-pass-81",
        }
        return self.client.post(
            reverse("admin:accounts_user_add"), {**data, **overrides}
        )

    def test_add_form_saves_email_and_names(self):
        response = self.add_user()

        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="maria")
        self.assertEqual(user.email, "maria@example.com")
        self.assertEqual(user.get_full_name(), "Maria Lopez")

    def test_add_form_reports_duplicate_email(self):
        response = self.add_user(email=self.technical.email)

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["adminform"].form,
            "email",
            "Ya existe un usuario con ese email.",
        )

    def test_add_form_reports_email_differing_only_in_case(self):
        response = self.add_user(email=self.technical.email.capitalize())

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["adminform"].form,
            None,
            "Ya existe un usuario con ese email.",
        )


class HasAppPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            role=User.Role.ADMIN,
        )
        cls.security = User.objects.create_user(
            username="guard",
            email="guard@example.com",
            role=User.Role.SECURITY,
        )
        cls.resident = User.objects.create_user(
            username="resident",
            email="resident@example.com",
            role=User.Role.RESIDENT,
        )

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

    def test_superuser_only_gets_the_permissions_of_its_role(self):
        technical = User.objects.create_superuser(
            username="tech", email="tech@example.com", role=User.Role.SECURITY
        )

        self.assertTrue(has_app_permission(technical, "view_logbook"))
        self.assertFalse(has_app_permission(technical, "manage_residents"))

    def test_unknown_role_has_no_permissions(self):
        self.assertFalse(has_app_permission(User(role="banana"), "view_logbook"))
        self.assertFalse(has_app_permission(User(role=""), "view_logbook"))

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
            username="maria",
            email="maria@example.com",
            role=User.Role.RESIDENT,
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


class ViewManagePermissionMixinTests(TestCase):
    class DummyView(ViewManagePermissionMixin):
        view_permission = Permission.VIEW_BUILDINGS
        manage_permission = Permission.MANAGE_BUILDINGS

    def permission_for(self, method):
        view = self.DummyView()
        view.request = APIRequestFactory().generic(method, "/")

        permissions = view.get_permissions()
        permission = permissions[0]

        return permission.required_permission

    def test_safe_methods_require_view_permission(self):
        for method in ("GET", "HEAD", "OPTIONS"):
            with self.subTest(method=method):
                self.assertEqual(self.permission_for(method), Permission.VIEW_BUILDINGS)

    def test_other_methods_require_manage_permission(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            with self.subTest(method=method):
                self.assertEqual(
                    self.permission_for(method), Permission.MANAGE_BUILDINGS
                )


class JwtAuthenticationTests(TestCase):
    """Standard SimpleJWT endpoints under `/api/auth/` (login, refresh, verify, logout)."""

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
            "/api/auth/login/",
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
            "/api/auth/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.json())
        self.assertIn("refresh", response.json())
        self.assertNotEqual(response.json()["refresh"], tokens["refresh"])

    def test_rotated_refresh_token_cannot_be_reused(self):
        tokens = self.obtain_tokens("admin@example.com").json()
        self.client.post(
            "/api/auth/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )

        response = self.client.post(
            "/api/auth/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_verify_accepts_valid_and_rejects_invalid_token(self):
        tokens = self.obtain_tokens("admin@example.com").json()

        valid = self.client.post(
            "/api/auth/verify/", {"token": tokens["access"]}, format="json"
        )
        invalid = self.client.post(
            "/api/auth/verify/", {"token": "invalid"}, format="json"
        )

        self.assertEqual(valid.status_code, status.HTTP_200_OK)
        self.assertEqual(invalid.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_blacklisted_refresh_token_cannot_be_used_again(self):
        tokens = self.obtain_tokens("admin@example.com").json()

        logout = self.client.post(
            "/api/auth/logout/", {"refresh": tokens["refresh"]}, format="json"
        )
        response = self.client.post(
            "/api/auth/refresh/", {"refresh": tokens["refresh"]}, format="json"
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
            "/api/auth/refresh/", {"refresh": tokens["refresh"]}, format="json"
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
            "/api/auth/refresh/", {"refresh": tokens["access"]}, format="json"
        )
        self.assertEqual(as_refresh.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['refresh']}")
        self.assertEqual(
            self.client.get("/api/buildings/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
