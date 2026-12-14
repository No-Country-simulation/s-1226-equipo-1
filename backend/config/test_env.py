import os
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.env import get_env_var

VAR = "EDIFLOW_TEST_VAR"


class GetEnvVarTests(SimpleTestCase):
    def test_returns_value_when_set(self):
        with mock.patch.dict(os.environ, {VAR: "value"}):
            self.assertEqual(get_env_var(VAR), "value")
            self.assertEqual(get_env_var(VAR, required=True), "value")
            self.assertEqual(get_env_var(VAR, default="other"), "value")

    def test_required_and_missing_raises(self):
        with (
            mock.patch.dict(os.environ, clear=True),
            self.assertRaisesMessage(
                ImproperlyConfigured,
                f"Missing environment variable {VAR}. "
                "Copy backend/.env.example to backend/.env and fill it in.",
            ),
        ):
            get_env_var(VAR, required=True)

    def test_optional_and_missing_returns_default(self):
        with mock.patch.dict(os.environ, clear=True):
            self.assertEqual(get_env_var(VAR, default="fallback"), "fallback")
            self.assertIsNone(get_env_var(VAR))

    def test_empty_value_counts_as_missing(self):
        with mock.patch.dict(os.environ, {VAR: ""}):
            self.assertEqual(get_env_var(VAR, default="fallback"), "fallback")
            with self.assertRaises(ImproperlyConfigured):
                get_env_var(VAR, required=True)
