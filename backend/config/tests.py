import os
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.db import OperationalError
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from .env import get_env_bool, get_env_list


class EnvironmentVariableTests(SimpleTestCase):
    def test_boolean_values_are_parsed_case_insensitively(self):
        with patch.dict(os.environ, {"TEST_FLAG": " YeS "}):
            self.assertTrue(get_env_bool("TEST_FLAG"))
        with patch.dict(os.environ, {"TEST_FLAG": "off"}):
            self.assertFalse(get_env_bool("TEST_FLAG", default=True))

    def test_invalid_boolean_value_fails_closed(self):
        with (
            patch.dict(os.environ, {"TEST_FLAG": "sometimes"}),
            self.assertRaises(ImproperlyConfigured),
        ):
            get_env_bool("TEST_FLAG")

    def test_comma_separated_values_are_trimmed(self):
        with patch.dict(os.environ, {"TEST_LIST": " one, two ,,three "}):
            self.assertEqual(get_env_list("TEST_LIST"), ["one", "two", "three"])

    def test_required_empty_list_raises_configuration_error(self):
        with (
            patch.dict(os.environ, {"TEST_LIST": "  "}),
            self.assertRaises(ImproperlyConfigured),
        ):
            get_env_list("TEST_LIST", required=True)


class HealthCheckTests(SimpleTestCase):
    def test_health_check_reports_application_and_database_healthy(self):
        with patch("config.health.check_database") as check_database:
            response = self.client.get(reverse("health-check"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})
        check_database.assert_called_once_with()

    def test_health_check_reports_database_failure_without_details(self):
        with patch("config.health.check_database", side_effect=OperationalError):
            response = self.client.get(reverse("health-check"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(), {"status": "degraded", "database": "unavailable"}
        )

    def test_health_check_accepts_get_only(self):
        response = self.client.post(reverse("health-check"))

        self.assertEqual(response.status_code, 405)

    def test_api_cors_allows_only_configured_origin(self):
        with (
            override_settings(
                CORS_ALLOWED_ORIGINS=["https://frontend.example.invalid"]
            ),
            patch("config.health.check_database"),
        ):
            response = self.client.options(
                reverse("health-check"),
                HTTP_ORIGIN="https://frontend.example.invalid",
                HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            )

            rejected = self.client.get(
                reverse("health-check"), HTTP_ORIGIN="https://other.example.invalid"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Access-Control-Allow-Origin"],
            "https://frontend.example.invalid",
        )

        self.assertNotIn("Access-Control-Allow-Origin", rejected)
