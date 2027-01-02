import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError, close_old_connections, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.test import APIClient, APIRequestFactory

from structure.models import Building, Unit, UnitResident, Zone

from . import serializers as account_serializers
from .models import AccessRequest, Invitation, User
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
                "maintenance": "Maintenance staff",
            },
        )


class PromoteBootstrapAdminCommandTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="ediflowadmin",
            email="admin@ediflow.test",
            password="unchanged-test-password",
            role=User.Role.SECURITY,
        )

    def test_promotes_only_role_and_preserves_account_and_building(self):
        zone = Zone.objects.create(name="Cap Cana Zone")
        building = Building.objects.create(
            name="Cap Cana", address="Cap Cana", floors=3, zone=zone
        )
        self.admin.buildings.add(building)

        call_command(
            "promote_bootstrap_admin",
            username="ediflowadmin",
            email="admin@ediflow.test",
            stdout=StringIO(),
        )

        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.Role.ADMIN)
        self.assertTrue(self.admin.is_staff)
        self.assertTrue(self.admin.is_superuser)
        self.assertTrue(self.admin.check_password("unchanged-test-password"))
        self.assertEqual(
            list(self.admin.buildings.values_list("pk", flat=True)), [building.pk]
        )
        self.assertTrue(has_app_permission(self.admin, Permission.MANAGE_USERS))
        self.assertTrue(has_app_permission(self.admin, Permission.MANAGE_BUILDINGS))

    def test_mismatched_identity_is_rejected_without_changes(self):
        with self.assertRaises(CommandError):
            call_command(
                "promote_bootstrap_admin",
                username="ediflowadmin",
                email="someone-else@example.com",
                stdout=StringIO(),
            )

        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.Role.SECURITY)

    def test_command_is_safe_to_repeat(self):
        options = {
            "username": "ediflowadmin",
            "email": "admin@ediflow.test",
            "stdout": StringIO(),
        }
        call_command("promote_bootstrap_admin", **options)
        call_command("promote_bootstrap_admin", **options)

        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.Role.ADMIN)

    def test_non_superuser_is_rejected_without_changes(self):
        self.admin.is_superuser = False
        self.admin.save(update_fields=["is_superuser"])

        with self.assertRaises(CommandError):
            call_command(
                "promote_bootstrap_admin",
                username="ediflowadmin",
                email="admin@ediflow.test",
                stdout=StringIO(),
            )

        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.Role.SECURITY)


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

    def test_admin_can_manage_users_and_edit_logbook(self):
        self.assertTrue(has_app_permission(self.admin, "view_buildings"))
        self.assertTrue(has_app_permission(self.admin, "manage_buildings"))
        self.assertTrue(has_app_permission(self.admin, "manage_users"))
        self.assertTrue(has_app_permission(self.admin, "view_logbook"))
        self.assertTrue(has_app_permission(self.admin, "edit_logbook"))
        self.assertTrue(has_app_permission(self.admin, "view_units"))
        self.assertTrue(has_app_permission(self.admin, "manage_units"))
        self.assertTrue(has_app_permission(self.admin, "view_packages"))
        self.assertTrue(has_app_permission(self.admin, "manage_packages"))
        self.assertTrue(has_app_permission(self.admin, "view_building_events"))
        self.assertTrue(has_app_permission(self.admin, "manage_building_events"))
        self.assertTrue(has_app_permission(self.admin, "view_tickets"))
        self.assertTrue(has_app_permission(self.admin, "create_tickets"))
        self.assertTrue(has_app_permission(self.admin, "assign_tickets"))
        self.assertTrue(has_app_permission(self.admin, "close_tickets"))

    def test_security_can_work_on_logbook_but_not_manage_users(self):
        self.assertTrue(has_app_permission(self.security, "view_logbook"))
        self.assertTrue(has_app_permission(self.security, "edit_logbook"))
        self.assertFalse(has_app_permission(self.security, "manage_users"))
        self.assertFalse(has_app_permission(self.security, "view_units"))
        self.assertFalse(has_app_permission(self.security, "manage_units"))
        self.assertTrue(has_app_permission(self.security, "view_packages"))
        self.assertTrue(has_app_permission(self.security, "manage_packages"))
        self.assertTrue(has_app_permission(self.security, "view_building_events"))
        self.assertTrue(has_app_permission(self.security, "manage_building_events"))
        self.assertTrue(has_app_permission(self.security, "create_tickets"))
        self.assertFalse(has_app_permission(self.security, "assign_tickets"))

    def test_resident_can_only_view_units(self):
        self.assertTrue(has_app_permission(self.resident, "view_units"))
        self.assertFalse(has_app_permission(self.resident, "manage_units"))
        self.assertFalse(has_app_permission(self.resident, "view_logbook"))
        self.assertTrue(has_app_permission(self.resident, "view_packages"))
        self.assertFalse(has_app_permission(self.resident, "manage_packages"))
        self.assertTrue(has_app_permission(self.resident, "view_building_events"))
        self.assertTrue(has_app_permission(self.resident, "request_common_areas"))
        self.assertFalse(has_app_permission(self.resident, "manage_building_events"))
        self.assertTrue(has_app_permission(self.resident, "create_tickets"))
        self.assertFalse(has_app_permission(self.resident, "manage_tickets"))

    def test_maintenance_staff_can_manage_assigned_tickets_only(self):
        maintenance = User.objects.create_user(
            username="technician",
            email="technician@example.com",
            role=User.Role.MAINTENANCE,
        )

        self.assertTrue(has_app_permission(maintenance, "view_tickets"))
        self.assertTrue(has_app_permission(maintenance, "manage_tickets"))
        self.assertFalse(has_app_permission(maintenance, "assign_tickets"))
        self.assertFalse(has_app_permission(maintenance, "close_tickets"))

    def test_superuser_only_gets_the_permissions_of_its_role(self):
        technical = User.objects.create_superuser(
            username="tech", email="tech@example.com", role=User.Role.SECURITY
        )

        self.assertTrue(has_app_permission(technical, "view_logbook"))
        self.assertFalse(has_app_permission(technical, "manage_users"))
        self.assertFalse(has_app_permission(technical, "view_units"))
        self.assertFalse(has_app_permission(technical, "manage_units"))

    def test_unknown_role_has_no_permissions(self):
        self.assertFalse(has_app_permission(User(role="banana"), "view_logbook"))
        self.assertFalse(has_app_permission(User(role=""), "view_logbook"))

    def test_anonymous_user_has_no_permissions(self):
        # AnonymousUser has no "role" attribute: getattr must keep this safe.
        self.assertFalse(has_app_permission(AnonymousUser(), "view_logbook"))

    def test_role_permissions_cover_exactly_the_mvp_roles(self):
        self.assertEqual(
            set(ROLE_PERMISSIONS),
            {
                User.Role.ADMIN,
                User.Role.RESIDENT,
                User.Role.SECURITY,
                User.Role.MAINTENANCE,
            },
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
            username="maria",
            email="maria@example.com",
            role=User.Role.RESIDENT,
        )

    def test_user_without_assignment_has_no_units(self):
        self.assertEqual(self.resident.units.count(), 0)

    def test_user_can_be_assigned_to_multiple_units(self):
        self.resident.units.add(self.unit_a, self.unit_b)

        self.assertEqual(set(self.resident.units.all()), {self.unit_a, self.unit_b})

    def test_unit_sees_its_assigned_users_via_related_name(self):
        self.resident.units.add(self.unit_a)

        self.assertEqual(set(self.unit_a.users.all()), {self.resident})
        self.assertEqual(self.unit_b.users.count(), 0)

    def test_one_user_can_have_different_relationship_types_by_unit(self):
        owner_link = UnitResident.objects.create(
            user=self.resident,
            unit=self.unit_a,
            relationship_type=UnitResident.RelationshipType.OWNER,
        )
        resident_link = UnitResident.objects.create(
            user=self.resident,
            unit=self.unit_b,
            relationship_type=UnitResident.RelationshipType.RESIDENT,
        )

        self.assertEqual(self.resident.units.count(), 2)
        self.assertEqual(owner_link.user, resident_link.user)
        self.assertEqual(owner_link.relationship_type, "owner")
        self.assertEqual(resident_link.relationship_type, "resident")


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
        cls.tower_c = Building.objects.create(
            name="Torre C", address="Calle 3", floors=6, zone=cls.zone
        )
        cls.unit_a = Unit.objects.create(name="101", building=cls.tower_a)
        cls.unit_a2 = Unit.objects.create(name="102", building=cls.tower_a)
        cls.unit_b = Unit.objects.create(name="201", building=cls.tower_b)
        cls.unit_c = Unit.objects.create(name="301", building=cls.tower_c)
        cls.admin = User.objects.create_user(
            username="boss", email="boss@example.com", role=User.Role.ADMIN
        )
        cls.admin.buildings.add(cls.tower_a, cls.tower_b)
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

    def test_anonymous_cannot_update_a_user(self):
        response = self.client.patch(
            self.detail_url(self.target.pk), {"role": "admin"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.target.refresh_from_db()
        self.assertEqual(self.target.role, User.Role.RESIDENT)

    def test_users_cannot_promote_themselves(self):
        for user in (self.resident, self.security):
            with self.subTest(role=user.role):
                original_role = user.role
                self.client.force_authenticate(user=user)

                response = self.client.patch(
                    self.detail_url(user.pk), {"role": "admin"}, format="json"
                )

                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
                user.refresh_from_db()
                self.assertEqual(user.role, original_role)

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

    def test_unknown_role_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk), {"role": "superadmin"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.json()), {"role"})
        self.target.refresh_from_db()
        self.assertEqual(self.target.role, User.Role.RESIDENT)

    def test_accounts_are_not_created_or_deleted_here(self):
        self.client.force_authenticate(user=self.admin)

        created = self.client.post(reverse("user-list"), {}, format="json")
        deleted = self.client.delete(self.detail_url(self.target.pk))

        self.assertEqual(created.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(deleted.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(User.objects.filter(pk=self.target.pk).exists())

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
        self.assertEqual(set(self.target.buildings.all()), {self.tower_a, self.tower_b})
        self.assertEqual(set(self.target.units.all()), {self.unit_a})

    def test_admin_can_set_different_relationship_types_for_one_user(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {
                "buildings": [self.tower_a.pk, self.tower_b.pk],
                "unit_relationships": [
                    {"unit": self.unit_a.pk, "relationship_type": "owner"},
                    {"unit": self.unit_b.pk, "relationship_type": "resident"},
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.target.refresh_from_db()
        self.assertEqual(self.target.unit_relationships.count(), 2)
        self.assertEqual(
            self.target.unit_relationships.get(unit=self.unit_a).relationship_type,
            UnitResident.RelationshipType.OWNER,
        )
        self.assertEqual(
            self.target.unit_relationships.get(unit=self.unit_b).relationship_type,
            UnitResident.RelationshipType.RESIDENT,
        )
        self.assertEqual(response.data["units"], [self.unit_a.pk, self.unit_b.pk])
        self.assertEqual(
            [item["relationship_type"] for item in response.data["unit_relationships"]],
            ["owner", "resident"],
        )

    def test_legacy_units_patch_preserves_existing_type_and_defaults_new_links(self):
        UnitResident.objects.filter(user=self.target, unit=self.unit_a).update(
            relationship_type=UnitResident.RelationshipType.OWNER
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"units": [self.unit_a.pk, self.unit_a2.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(
            self.target.unit_relationships.get(unit=self.unit_a).relationship_type,
            UnitResident.RelationshipType.OWNER,
        )
        self.assertEqual(
            self.target.unit_relationships.get(unit=self.unit_a2).relationship_type,
            UnitResident.RelationshipType.RESIDENT,
        )

    def test_admin_cannot_assign_a_relationship_outside_scope(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {
                "unit_relationships": [
                    {"unit": self.unit_c.pk, "relationship_type": "owner"}
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.target.units.count(), 1)

    def test_admin_does_not_see_or_remove_relationships_outside_scope(self):
        self.target.buildings.add(self.tower_c)
        self.target.units.add(self.unit_c)
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {
                "unit_relationships": [
                    {"unit": self.unit_a.pk, "relationship_type": "owner"}
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["units"], [self.unit_a.pk])
        self.assertEqual(
            [item["unit"] for item in response.data["unit_relationships"]],
            [self.unit_a.pk],
        )
        self.assertTrue(
            self.target.unit_relationships.filter(
                unit=self.unit_c, is_active=True
            ).exists()
        )

    def test_admin_cannot_list_or_retrieve_a_user_only_in_other_buildings(self):
        outside_user = User.objects.create_user(
            username="outside",
            email="outside@example.com",
            role=User.Role.RESIDENT,
        )
        outside_user.buildings.add(self.tower_c)
        outside_user.units.add(self.unit_c)
        self.client.force_authenticate(user=self.admin)

        listing = self.client.get(reverse("user-list"))
        detail = self.client.get(self.detail_url(outside_user.pk))

        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertNotIn(outside_user.pk, [item["id"] for item in listing.data])
        self.assertEqual(detail.status_code, status.HTTP_404_NOT_FOUND)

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

    def test_admin_cannot_assign_a_building_outside_own_scope(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"buildings": [self.tower_a.pk, self.tower_c.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.target.refresh_from_db()
        self.assertEqual(set(self.target.buildings.all()), {self.tower_a})
        self.assertEqual(set(self.target.units.all()), {self.unit_a})

    def test_admin_cannot_assign_a_unit_outside_own_scope(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"units": [self.unit_c.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.target.refresh_from_db()
        self.assertEqual(set(self.target.buildings.all()), {self.tower_a})
        self.assertEqual(set(self.target.units.all()), {self.unit_a})

    def test_unit_must_belong_to_a_building_assigned_to_the_user(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"units": [self.unit_b.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.target.refresh_from_db()
        self.assertEqual(set(self.target.buildings.all()), {self.tower_a})
        self.assertEqual(set(self.target.units.all()), {self.unit_a})

    def test_removing_a_building_with_its_unit_still_assigned_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk), {"buildings": []}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.target.refresh_from_db()
        self.assertEqual(set(self.target.buildings.all()), {self.tower_a})
        self.assertEqual(set(self.target.units.all()), {self.unit_a})

    def test_patching_units_from_an_already_assigned_building_succeeds(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk), {"units": [self.unit_a2.pk]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.target.refresh_from_db()
        self.assertEqual(set(self.target.units.all()), {self.unit_a2})

    def test_invalid_assignment_does_not_partially_change_role_or_assignments(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"role": User.Role.SECURITY, "buildings": [], "units": [self.unit_a.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.target.refresh_from_db()
        self.assertEqual(self.target.role, User.Role.RESIDENT)
        self.assertEqual(set(self.target.buildings.all()), {self.tower_a})
        self.assertEqual(set(self.target.units.all()), {self.unit_a})

    def test_role_only_patch_does_not_reject_existing_legacy_assignments(self):
        self.target.units.set([self.unit_b])
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.target.pk),
            {"role": User.Role.SECURITY},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.target.refresh_from_db()
        self.assertEqual(self.target.role, User.Role.SECURITY)
        self.assertEqual(set(self.target.units.all()), {self.unit_b})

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


class InvitationCreateEndpointTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="Centro")
        cls.tower_a = Building.objects.create(
            name="Torre A", address="Calle 1", floors=5, zone=cls.zone
        )
        cls.tower_b = Building.objects.create(
            name="Torre B", address="Calle 2", floors=8, zone=cls.zone
        )
        cls.tower_c = Building.objects.create(
            name="Torre C", address="Calle 3", floors=6, zone=cls.zone
        )
        cls.unit_a = Unit.objects.create(name="101", building=cls.tower_a)
        cls.unit_b = Unit.objects.create(name="201", building=cls.tower_b)
        cls.unit_c = Unit.objects.create(name="301", building=cls.tower_c)
        cls.admin = User.objects.create_user(
            username="boss", email="boss@example.com", role=User.Role.ADMIN
        )
        cls.admin.buildings.add(cls.tower_a, cls.tower_b)
        cls.resident = User.objects.create_user(
            username="vecina", email="vecina@example.com", role=User.Role.RESIDENT
        )
        cls.security = User.objects.create_user(
            username="guardia",
            email="guardia@example.com",
            role=User.Role.SECURITY,
        )

    def setUp(self):
        self.client = APIClient()
        smtp_configured = patch("accounts.views._smtp_is_configured", return_value=True)
        smtp_configured.start()
        self.addCleanup(smtp_configured.stop)

    def invite(self, **payload):
        data = {
            "email": "nuevo@example.com",
            "role": User.Role.RESIDENT,
            "buildings": [self.tower_a.pk],
            "units": [self.unit_a.pk],
        }
        data.update(payload)
        return self.client.post(reverse("invitation-create"), data, format="json")

    def token_from_last_email(self):
        match = re.search(r"[?&]token=([A-Za-z0-9_\-]+)", mail.outbox[-1].body)
        self.assertIsNotNone(match, "el mail no contiene el link con token")
        return match.group(1)

    def test_anonymous_cannot_create_an_invitation(self):
        response = self.invite()

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_resident_cannot_create_an_invitation(self):
        self.client.force_authenticate(user=self.resident)

        response = self.invite()

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_security_cannot_create_an_invitation(self):
        self.client.force_authenticate(user=self.security)

        response = self.invite()

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_admin_creates_an_invitation_and_emails_the_link(self):
        self.client.force_authenticate(user=self.admin)
        before = timezone.now()

        response = self.invite(buildings=[self.tower_a.pk], units=[self.unit_a.pk])
        after = timezone.now()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        invitation = Invitation.objects.get()
        self.assertEqual(invitation.email, "nuevo@example.com")
        self.assertEqual(invitation.role, User.Role.RESIDENT)
        self.assertEqual(list(invitation.buildings.all()), [self.tower_a])
        self.assertEqual(list(invitation.units.all()), [self.unit_a])
        self.assertEqual(invitation.created_by, self.admin)
        self.assertIsNone(invitation.used_at)
        self.assertGreaterEqual(invitation.expires_at, before + timedelta(hours=72))
        self.assertLessEqual(invitation.expires_at, after + timedelta(hours=72))

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["nuevo@example.com"])
        self.assertEqual(message.from_email, settings.DEFAULT_FROM_EMAIL)
        token = self.token_from_last_email()
        self.assertNotEqual(invitation.token_hash, token)
        self.assertEqual(
            invitation.token_hash,
            hashlib.sha256(token.encode("utf-8")).hexdigest(),
        )
        self.assertIn(f"{settings.FRONTEND_URL}/activate?token={token}", message.body)

    def test_admin_can_invite_internal_maintenance_staff(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(
            email="technician@example.com",
            role=User.Role.MAINTENANCE,
            buildings=[self.tower_a.pk],
            units=[],
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        invitation = Invitation.objects.get(email="technician@example.com")
        self.assertEqual(invitation.role, User.Role.MAINTENANCE)
        self.assertEqual(list(invitation.buildings.all()), [self.tower_a])
        self.assertEqual(invitation.units.count(), 0)
        self.assertEqual(len(invitation.token_hash), 64)

    def test_admin_can_invite_resident_reception_and_maintenance(self):
        self.client.force_authenticate(user=self.admin)

        for role in (
            User.Role.RESIDENT,
            User.Role.SECURITY,
            User.Role.MAINTENANCE,
        ):
            with self.subTest(role=role):
                response = self.invite(
                    email=f"{role}@example.com",
                    role=role,
                    buildings=[self.tower_a.pk],
                    units=[self.unit_a.pk] if role == User.Role.RESIDENT else [],
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                    response.data,
                )
                invitation = Invitation.objects.get(email=f"{role}@example.com")
                self.assertEqual(invitation.role, role)
                self.assertEqual(list(invitation.buildings.all()), [self.tower_a])

    def test_authenticated_admin_receives_manual_activation_link_without_token_storage(
        self,
    ):
        self.client.force_authenticate(user=self.admin)

        response = self.invite()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.json()),
            {
                "id",
                "email",
                "role",
                "activation_url",
                "expires_at",
                "email_sent",
                "detail",
            },
        )
        self.assertTrue(response.json()["email_sent"])
        self.assertIn("token=", response.json()["activation_url"])
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertNotIn(
            response.json()["activation_url"].split("token=")[1],
            Invitation.objects.get().token_hash,
        )

    def test_each_invitation_gets_a_distinct_token(self):
        self.client.force_authenticate(user=self.admin)

        self.invite(email="uno@example.com")
        first_token = self.token_from_last_email()
        self.invite(email="dos@example.com")
        second_token = self.token_from_last_email()

        self.assertNotEqual(first_token, second_token)
        self.assertEqual(Invitation.objects.count(), 2)
        self.assertEqual(Invitation.objects.values("token_hash").distinct().count(), 2)

    def test_failed_email_send_keeps_invitation_and_returns_manual_link(self):
        self.client.force_authenticate(user=self.admin)
        self.client.raise_request_exception = False

        with patch("accounts.views.send_mail", side_effect=OSError("SMTP unavailable")):
            response = self.invite(email="nuevo@example.com")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertFalse(response.json()["email_sent"])
        self.assertIn("Comparte manualmente", response.json()["detail"])
        invitation = Invitation.objects.get(email="nuevo@example.com")
        token = response.json()["activation_url"].split("token=")[1]
        self.assertEqual(invitation.token_hash, Invitation.hash_token(token))

        activation = self.client.post(
            "/api/invitations/activate/",
            {
                "token": token,
                "username": "nuevo",
                "first_name": "Ana",
                "last_name": "Lopez",
                "password": "a-Long-test-pass-81",
            },
            format="json",
        )
        self.assertEqual(activation.status_code, status.HTTP_201_CREATED)

    def test_administrator_cannot_be_invited_through_normal_flow(self):
        self.client.force_authenticate(user=self.admin)
        response = self.invite(role=User.Role.ADMIN)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())

    def test_security_invitation_can_have_buildings_without_units(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(
            role=User.Role.SECURITY, buildings=[self.tower_a.pk], units=[]
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        invitation = Invitation.objects.get()
        self.assertEqual(invitation.role, User.Role.SECURITY)
        self.assertEqual(list(invitation.buildings.all()), [self.tower_a])
        self.assertEqual(invitation.units.count(), 0)

    def test_building_and_resident_unit_assignments_are_required(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(buildings=[], units=[])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())

    def test_invalid_email_is_rejected_without_saving_or_emailing(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(email="no-es-un-email")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_email_with_an_account_is_rejected_ignoring_case(self):
        self.client.force_authenticate(self.admin)

        for email in ("vecina@example.com", "Vecina@Example.com"):
            with self.subTest(email=email):
                response = self.invite(email=email)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(
                    response.json(),
                    {"email": ["Ya existe un usuario con ese email."]},
                )

        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_role_is_required(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("invitation-create"),
            {"email": "nuevo@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_unknown_building_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(buildings=[999])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_unknown_unit_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(units=[999])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_unit_without_assigned_building_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(buildings=[], units=[self.unit_a.pk])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_invitation_unit_must_belong_to_an_included_building(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(buildings=[self.tower_b.pk], units=[self.unit_a.pk])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_admin_cannot_invite_with_building_outside_own_scope(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(buildings=[self.tower_c.pk])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_admin_cannot_invite_with_unit_outside_own_scope(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite(buildings=[self.tower_c.pk], units=[self.unit_c.pk])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_invitation_list_is_admin_only_and_limited_to_assigned_buildings(self):
        self.client.force_authenticate(user=self.admin)
        own = self.invite(email="own@example.com")
        self.assertEqual(own.status_code, status.HTTP_201_CREATED)
        outsider = Invitation.objects.create(
            email="outside@example.com",
            role=User.Role.SECURITY,
            token_hash=Invitation.hash_token("outside-token"),
            expires_at=timezone.now() + timedelta(hours=72),
            created_by=self.admin,
        )
        outsider.buildings.add(self.tower_c)

        response = self.client.get(reverse("invitation-create"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["email"] for item in response.data], ["own@example.com"])
        self.assertEqual(response.data[0]["status"], "pending")
        self.client.force_authenticate(user=self.resident)
        self.assertEqual(
            self.client.get(reverse("invitation-create")).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_revoke_and_resend_only_in_scope_invitation(self):
        self.client.force_authenticate(user=self.admin)
        created = self.invite()
        invitation_id = created.data["id"]
        original_token = created.data["activation_url"].split("token=")[1]

        resent = self.client.post(
            reverse("invitation-resend", args=[invitation_id]), format="json"
        )
        self.assertEqual(resent.status_code, status.HTTP_200_OK)
        resent_token = resent.data["activation_url"].split("token=")[1]
        self.assertNotEqual(original_token, resent_token)
        self.assertEqual(
            Invitation.objects.get(pk=invitation_id).token_hash,
            Invitation.hash_token(resent_token),
        )
        self.assertEqual(
            self.client.delete(
                reverse("invitation-detail", args=[invitation_id])
            ).status_code,
            status.HTTP_204_NO_CONTENT,
        )
        invitation = Invitation.objects.get(pk=invitation_id)
        self.assertIsNotNone(invitation.revoked_at)

        rejected = self.client.post(
            reverse("invitation-resend", args=[invitation_id]), format="json"
        )
        self.assertEqual(rejected.status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_cannot_manage_invitation_outside_scope(self):
        invitation = Invitation.objects.create(
            email="outside@example.com",
            role=User.Role.SECURITY,
            token_hash=Invitation.hash_token("outside-token"),
            expires_at=timezone.now() + timedelta(hours=72),
            created_by=self.admin,
        )
        invitation.buildings.add(self.tower_c)
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(
            reverse("invitation-detail", args=[invitation.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        invitation.refresh_from_db()
        self.assertIsNone(invitation.revoked_at)

    @override_settings(FRONTEND_URL="https://app.example.com/")
    def test_activation_link_handles_trailing_slash_in_frontend_url(self):
        self.client.force_authenticate(user=self.admin)

        response = self.invite()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("https://app.example.com/activate?token=", mail.outbox[0].body)
        self.assertNotIn("//activate", mail.outbox[0].body)


class InvitationActivateSerializerTests(TestCase):
    RAW_TOKEN = "raw-activation-token"

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="boss", email="boss@example.com", role=User.Role.ADMIN
        )
        cls.invitation = Invitation.objects.create(
            email="nuevo@example.com",
            role=User.Role.RESIDENT,
            token_hash=hashlib.sha256(cls.RAW_TOKEN.encode("utf-8")).hexdigest(),
            expires_at=timezone.now() + timedelta(hours=72),
            created_by=cls.admin,
        )

    def serializer(self, **overrides):
        data = {
            "token": self.RAW_TOKEN,
            "username": "nuevo",
            "first_name": "Ana",
            "last_name": "Lopez",
            "password": "a-Long-test-pass-81",
        }
        return account_serializers.InvitationActivateSerializer(
            data={**data, **overrides}
        )

    def assert_token_error(self, message, **overrides):
        serializer = self.serializer(**overrides)

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors, {"token": [message]})

    def test_valid_token_resolves_its_invitation(self):
        serializer = self.serializer()

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["invitation"], self.invitation)
        self.assertNotIn("token", serializer.validated_data)

    def test_unknown_token_is_rejected(self):
        self.assert_token_error("La invitación no es válida.", token="otro-token")

    def test_used_invitation_is_rejected(self):
        self.invitation.used_at = timezone.now()
        self.invitation.save()

        self.assert_token_error("La invitación ya fue usada.")

    def test_expired_invitation_is_rejected(self):
        self.invitation.expires_at = timezone.now() - timedelta(seconds=1)
        self.invitation.save()

        self.assert_token_error("La invitación venció.")

    def test_every_field_is_required_and_not_blank(self):
        for field in ("token", "username", "first_name", "last_name", "password"):
            with self.subTest(field=field):
                serializer = self.serializer(**{field: ""})

                self.assertFalse(serializer.is_valid())
                self.assertEqual(set(serializer.errors), {field})

    def test_taken_username_is_rejected(self):
        serializer = self.serializer(username="boss")

        self.assertFalse(serializer.is_valid())
        self.assertEqual(set(serializer.errors), {"username"})

    def test_weak_password_is_rejected(self):
        for password in ("aB3$x", "password123", "83920174652"):
            with self.subTest(password=password):
                serializer = self.serializer(password=password)

                self.assertFalse(serializer.is_valid())
                self.assertEqual(set(serializer.errors), {"password"})

    def test_password_similar_to_personal_data_is_rejected(self):
        for data in (
            {"username": "marianela", "password": "marianela-81"},
            {"first_name": "Maximiliano", "password": "maximiliano-81"},
            {"last_name": "Etcheverry", "password": "etcheverry-81"},
            {"password": "nuevo@example.com-81"},  # email of the invitation
        ):
            with self.subTest(data=data):
                serializer = self.serializer(**data)

                self.assertFalse(serializer.is_valid())
                self.assertEqual(set(serializer.errors), {"password"})

    def test_email_registered_after_the_invitation_is_rejected(self):
        User.objects.create_user(
            username="otra", email="Nuevo@Example.com", role=User.Role.RESIDENT
        )
        serializer = self.serializer()

        self.assertFalse(serializer.is_valid())
        self.assertEqual(
            serializer.errors, {"email": ["Ya existe un usuario con ese email."]}
        )

    def test_save_creates_the_account_from_the_form_and_the_invitation(self):
        zone = Zone.objects.create(name="Centro")
        tower = Building.objects.create(
            name="Torre A", address="Calle 1", floors=5, zone=zone
        )
        unit = Unit.objects.create(name="101", building=tower)
        self.invitation.buildings.add(tower)
        self.invitation.units.add(unit)
        # The role comes from the invitation, never from the request.
        serializer = self.serializer(role=User.Role.ADMIN)
        serializer.is_valid(raise_exception=True)

        serializer.save()

        user = User.objects.get(username="nuevo")
        self.assertEqual(user.email, "nuevo@example.com")
        self.assertEqual(user.get_full_name(), "Ana Lopez")
        self.assertEqual(user.role, User.Role.RESIDENT)
        self.assertTrue(user.check_password("a-Long-test-pass-81"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(set(user.buildings.all()), {tower})
        self.assertEqual(set(user.units.all()), {unit})
        self.invitation.refresh_from_db()
        self.assertIsNotNone(self.invitation.used_at)

    def test_two_requests_validated_at_once_create_a_single_account(self):
        first = self.serializer()
        second = self.serializer(username="otra")
        first.is_valid(raise_exception=True)
        second.is_valid(raise_exception=True)

        first.save()
        with self.assertRaises(DRFValidationError) as context:
            second.save()

        # Same shape as the errors raised by validate(): a list per field.
        self.assertEqual(
            context.exception.detail, {"token": ["La invitación ya fue usada."]}
        )
        self.assertFalse(User.objects.filter(username="otra").exists())

    def test_failed_creation_leaves_the_invitation_unused(self):
        serializer = self.serializer()
        serializer.is_valid(raise_exception=True)

        with (
            patch.object(User.objects, "create_user", side_effect=RuntimeError),
            self.assertRaises(RuntimeError),
        ):
            serializer.save()

        self.invitation.refresh_from_db()
        self.assertIsNone(self.invitation.used_at)


class InvitationActivateEndpointTests(TestCase):
    PASSWORD = "a-Long-test-pass-81"

    @classmethod
    def setUpTestData(cls):
        zone = Zone.objects.create(name="Centro")
        cls.building = Building.objects.create(
            name="Torre A", address="Calle 1", floors=5, zone=zone
        )
        cls.unit = Unit.objects.create(name="101", building=cls.building)
        cls.admin = User.objects.create_user(
            username="boss", email="boss@example.com", role=User.Role.ADMIN
        )
        cls.admin.buildings.add(cls.building)

    def setUp(self):
        self.client = APIClient()

    def invite(self, email="nuevo@example.com", role=User.Role.RESIDENT):
        admin_client = APIClient()
        admin_client.force_authenticate(user=self.admin)
        response = admin_client.post(
            reverse("invitation-create"),
            {
                "email": email,
                "role": role,
                "buildings": [self.building.pk],
                "units": [self.unit.pk] if role == User.Role.RESIDENT else [],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return response.json()["activation_url"].split("token=")[1]

    def activate(self, token, **overrides):
        data = {
            "token": token,
            "username": "nuevo",
            "first_name": "Ana",
            "last_name": "Lopez",
            "password": self.PASSWORD,
        }
        return self.client.post(
            "/api/invitations/activate/", {**data, **overrides}, format="json"
        )

    def test_invited_person_activates_the_account_and_logs_in(self):
        response = self.activate(self.invite())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            response.json(),
            {"username": "nuevo", "first_name": "Ana", "last_name": "Lopez"},
        )
        login = self.client.post(
            "/api/auth/login/",
            {"email": "nuevo@example.com", "password": self.PASSWORD},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertIn("access", login.json())

    def test_link_works_only_once(self):
        token = self.invite()
        self.activate(token)

        response = self.activate(token, username="otra")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json(), {"token": ["La invitación ya fue usada."]})
        self.assertFalse(User.objects.filter(username="otra").exists())

    def test_a_new_invitation_replaces_the_previous_one(self):
        old_token = self.invite()
        old_invitation = Invitation.objects.get()
        old_invitation.expires_at = timezone.now() - timedelta(seconds=1)
        old_invitation.save(update_fields=["expires_at"])
        new_token = self.invite(email="Nuevo@Example.com", role=User.Role.RESIDENT)

        rejected = self.activate(old_token)
        accepted = self.activate(new_token)

        self.assertEqual(rejected.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            rejected.json(),
            {"token": ["La invitación venció."]},
        )
        self.assertEqual(accepted.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.get(username="nuevo").role, User.Role.RESIDENT)

    def test_inviting_someone_else_does_not_replace_the_invitation(self):
        token = self.invite()
        self.invite(email="otra@example.com")

        response = self.activate(token)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_revoked_invitation_cannot_be_activated(self):
        token = self.invite()
        invitation = Invitation.objects.get()
        invitation.revoked_at = timezone.now()
        invitation.save(update_fields=["revoked_at"])

        response = self.activate(token)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json(), {"token": ["La invitación fue revocada."]})

    def test_invalid_data_does_not_use_up_the_invitation(self):
        token = self.invite()

        rejected = self.activate(token, password="12345")
        accepted = self.activate(token)

        self.assertEqual(rejected.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(rejected.json()), {"password"})
        self.assertEqual(accepted.status_code, status.HTTP_201_CREATED)

    def test_username_is_validated_as_it_will_be_stored(self):
        token = self.invite()
        # Django stores usernames NFKC-normalized: same letters, more characters.
        for username in ("\uff42\uff4f\uff53\uff53", "\ufb01" * 150, "\ufdfa"):
            with self.subTest(username=username):
                response = self.activate(token, username=username)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(set(response.json()), {"username"})

        accepted = self.activate(token, username="\uff41\uff4e\uff41")

        self.assertEqual(accepted.status_code, status.HTTP_201_CREATED)
        self.assertEqual(accepted.json()["username"], "ana")

    def test_invalid_token_does_not_reveal_whether_a_username_exists(self):
        taken = self.activate("otro-token", username="boss")
        free = self.activate("otro-token", username="libre")

        self.assertEqual(taken.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(taken.json(), {"token": ["La invitación no es válida."]})
        self.assertEqual(taken.json(), free.json())

    def test_expired_session_in_the_browser_does_not_block_activation(self):
        token = self.invite()
        self.client.credentials(HTTP_AUTHORIZATION="Bearer expired-or-invalid")

        response = self.activate(token)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_only_post_is_allowed(self):
        response = self.client.get("/api/invitations/activate/")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class InvitationActivationConcurrencyTests(TransactionTestCase):
    PASSWORD = "a-Long-test-pass-81"

    def setUp(self):
        self.admin = User.objects.create_user(
            username="boss", email="boss@example.com", role=User.Role.ADMIN
        )

    def make_invitation(self, email, token):
        invitation = Invitation.objects.create(
            email=email,
            role=User.Role.RESIDENT,
            token_hash=Invitation.hash_token(token),
            expires_at=timezone.now() + timedelta(hours=72),
            created_by=self.admin,
        )
        return invitation

    def activate_in_thread(self, token, username):
        close_old_connections()
        try:
            return (
                APIClient()
                .post(
                    "/api/invitations/activate/",
                    {
                        "token": token,
                        "username": username,
                        "first_name": "Ana",
                        "last_name": "Lopez",
                        "password": self.PASSWORD,
                    },
                    format="json",
                )
                .status_code
            )
        finally:
            close_old_connections()

    def activate_both_after_validation(self, requests):
        barrier = Barrier(2)
        original_validate = account_serializers.InvitationActivateSerializer.validate

        def synchronized_validate(serializer, attrs):
            result = original_validate(serializer, attrs)
            barrier.wait(timeout=15)
            return result

        with (
            patch.object(
                account_serializers.InvitationActivateSerializer,
                "validate",
                synchronized_validate,
            ),
            ThreadPoolExecutor(max_workers=2) as executor,
        ):
            futures = [
                executor.submit(self.activate_in_thread, token, username)
                for token, username in requests
            ]
            return [future.result(timeout=30) for future in futures]

    def test_two_simultaneous_activations_of_same_token_create_one_user(self):
        self.make_invitation("same@example.com", "shared-token")

        statuses = self.activate_both_after_validation(
            [("shared-token", "first"), ("shared-token", "second")]
        )

        self.assertCountEqual(
            statuses, [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST]
        )
        self.assertEqual(User.objects.filter(email="same@example.com").count(), 1)
        self.assertIsNotNone(Invitation.objects.get().used_at)

    def test_different_invitations_racing_for_same_username_return_controlled_conflict(
        self,
    ):
        self.make_invitation("first@example.com", "first-token")
        self.make_invitation("second@example.com", "second-token")

        statuses = self.activate_both_after_validation(
            [("first-token", "shared-name"), ("second-token", "shared-name")]
        )

        self.assertCountEqual(
            statuses, [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST]
        )
        self.assertEqual(User.objects.filter(username="shared-name").count(), 1)
        self.assertEqual(Invitation.objects.filter(used_at__isnull=False).count(), 1)
        self.assertEqual(Invitation.objects.filter(used_at__isnull=True).count(), 1)


class AccessRequestEndpointTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="Centro")
        cls.building = Building.objects.create(
            name="Torre A", address="Calle 1", floors=5, zone=cls.zone
        )
        cls.admin = User.objects.create_user(
            username="admin-access",
            email="admin-access@example.com",
            role=User.Role.ADMIN,
        )
        cls.admin.buildings.add(cls.building)
        cls.resident = User.objects.create_user(
            username="resident-access",
            email="resident-access@example.com",
            role=User.Role.RESIDENT,
        )

    def setUp(self):
        self.client = APIClient()
        self.payload = {
            "full_name": "Ana Pérez",
            "email": "ana@example.com",
            "phone": "70000000",
            "building_name": "Torre A",
            "unit_label": "101",
            "requested_role": "resident",
            "message": "Soy residente.",
        }

    def test_public_post_stores_pending_request_without_creating_user(self):
        response = self.client.post(
            reverse("access-request-create"), self.payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        request = AccessRequest.objects.get()
        self.assertEqual(request.status, AccessRequest.Status.PENDING)
        self.assertFalse(User.objects.filter(email="ana@example.com").exists())
        self.assertEqual(
            self.client.get(reverse("access-request-create")).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_admin_can_review_and_reject_but_resident_cannot_list(self):
        access_request = AccessRequest.objects.create(**self.payload)
        self.client.force_authenticate(user=self.resident)
        self.assertEqual(
            self.client.get(reverse("access-request-list")).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("access-request-review", args=[access_request.pk]),
            {"status": AccessRequest.Status.REJECTED},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access_request.refresh_from_db()
        self.assertEqual(access_request.status, AccessRequest.Status.REJECTED)
        self.assertEqual(access_request.reviewed_by, self.admin)

    @patch("accounts.views._smtp_is_configured", return_value=False)
    def test_approval_without_smtp_keeps_invitation_and_returns_manual_link(
        self, _smtp_configured
    ):
        access_request = AccessRequest.objects.create(**self.payload)
        unit = Unit.objects.create(name="101", building=self.building)
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("access-request-review", args=[access_request.pk]),
            {
                "status": AccessRequest.Status.APPROVED,
                "building": self.building.pk,
                "unit": unit.pk,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access_request.refresh_from_db()
        self.assertEqual(access_request.status, AccessRequest.Status.APPROVED)
        invitation = Invitation.objects.get()
        self.assertFalse(response.data["email_sent"])
        token = response.data["activation_url"].split("token=")[1]
        self.assertEqual(invitation.token_hash, Invitation.hash_token(token))

    @patch("accounts.views._send_invitation_email")
    def test_approval_uses_invitation_flow_and_assigns_only_requested_scope(
        self, send_invitation_email
    ):
        access_request = AccessRequest.objects.create(**self.payload)
        unit = Unit.objects.create(name="101", building=self.building)
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("access-request-review", args=[access_request.pk]),
            {
                "status": AccessRequest.Status.APPROVED,
                "building": self.building.pk,
                "unit": unit.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        send_invitation_email.assert_called_once()
        access_request.refresh_from_db()
        invitation = access_request.invitation
        self.assertEqual(access_request.status, AccessRequest.Status.APPROVED)
        self.assertEqual(invitation.role, User.Role.RESIDENT)
        self.assertEqual(invitation.relationship_type, "resident")
        self.assertEqual(list(invitation.buildings.all()), [self.building])
        self.assertEqual(list(invitation.units.all()), [unit])
        self.assertFalse(User.objects.filter(email="ana@example.com").exists())

    def test_admin_request_scope_matches_building_name_case_insensitively(self):
        payload = {**self.payload, "building_name": "TORRE A"}
        access_request = AccessRequest.objects.create(**payload)
        self.client.force_authenticate(user=self.admin)

        listed = self.client.get(reverse("access-request-list"))

        self.assertEqual([row["id"] for row in listed.data], [access_request.pk])
