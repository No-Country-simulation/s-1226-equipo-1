import os
from io import StringIO
from typing import ClassVar
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import TestCase

from accounts.models import User


class BootstrapAdminCommandTests(TestCase):
    environment: ClassVar[dict[str, str]] = {
        "BOOTSTRAP_ADMIN_EMAIL": "first-admin@example.com",
        "BOOTSTRAP_ADMIN_USERNAME": "first-admin",
        "BOOTSTRAP_ADMIN_PASSWORD": "A-local-test-password-9!",
    }

    def test_missing_configuration_skips_without_creating_a_user(self):
        with patch.dict(os.environ, {}, clear=True):
            call_command("bootstrap_admin", verbosity=0)

        self.assertFalse(User.objects.exists())

    def test_partial_configuration_fails_without_printing_values(self):
        with (
            patch.dict(
                os.environ,
                {"BOOTSTRAP_ADMIN_EMAIL": self.environment["BOOTSTRAP_ADMIN_EMAIL"]},
                clear=True,
            ),
            self.assertRaises(CommandError) as error,
        ):
            call_command("bootstrap_admin", verbosity=0)

        self.assertNotIn(
            self.environment["BOOTSTRAP_ADMIN_EMAIL"], str(error.exception)
        )
        self.assertFalse(User.objects.exists())

    def test_creates_first_user_as_admin_superuser(self):
        output = StringIO()
        with patch.dict(os.environ, self.environment, clear=True):
            call_command("bootstrap_admin", stdout=output, verbosity=0)

        self.assertNotIn(
            self.environment["BOOTSTRAP_ADMIN_PASSWORD"], output.getvalue()
        )

        user = User.objects.get()
        self.assertEqual(user.email, self.environment["BOOTSTRAP_ADMIN_EMAIL"])
        self.assertEqual(user.username, self.environment["BOOTSTRAP_ADMIN_USERNAME"])
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(
            user.check_password(self.environment["BOOTSTRAP_ADMIN_PASSWORD"])
        )

    def test_repeated_run_does_not_create_or_change_an_existing_user(self):
        existing = User.objects.create_user(
            username="existing",
            email="existing@example.com",
            password="original",
            role=User.Role.RESIDENT,
        )

        with patch.dict(os.environ, self.environment, clear=True):
            call_command("bootstrap_admin", verbosity=0)

        self.assertEqual(User.objects.count(), 1)
        existing.refresh_from_db()
        self.assertEqual(existing.role, User.Role.RESIDENT)
        self.assertTrue(existing.check_password("original"))

    def test_existing_user_allows_bootstrap_credentials_to_be_removed(self):
        User.objects.create_user(
            username="existing",
            email="existing@example.com",
            password="original",
            role=User.Role.RESIDENT,
        )

        with patch.dict(
            os.environ,
            {"BOOTSTRAP_ADMIN_EMAIL": self.environment["BOOTSTRAP_ADMIN_EMAIL"]},
            clear=True,
        ):
            call_command("bootstrap_admin", verbosity=0)

        self.assertEqual(User.objects.count(), 1)
