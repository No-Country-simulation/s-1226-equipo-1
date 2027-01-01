from unittest.mock import patch

from django.contrib.auth.tokens import default_token_generator
from django.test import TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APIClient

from accounts.models import User

SMTP_SETTINGS = {
    "EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
    "EMAIL_HOST": "smtp.example.test",
    "EMAIL_PORT": 587,
    "DEFAULT_FROM_EMAIL": "Ediflow <no-reply@example.test>",
    "FRONTEND_URL": "https://ediflow.example.test",
}


class PasswordResetEndpointTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="resident",
            email="resident@example.test",
            password="OldPassword-Unique-5092!",
            role=User.Role.RESIDENT,
        )

    def setUp(self):
        self.client = APIClient()

    def test_request_explains_when_smtp_is_not_configured(self):
        with override_settings(
            EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend"
        ):
            response = self.client.post(
                "/api/auth/password-reset/",
                {"email": self.user.email},
                format="json",
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn("Contacta al administrador", response.json()["detail"])

    def test_request_sends_reset_link_for_active_user_with_smtp_configured(self):
        with (
            override_settings(**SMTP_SETTINGS),
            patch("accounts.views.send_mail", return_value=1) as send_email,
        ):
            response = self.client.post(
                "/api/auth/password-reset/",
                {"email": self.user.email},
                format="json",
            )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(send_email.call_count, 1)
        message = send_email.call_args.kwargs["message"]
        self.assertIn("https://ediflow.example.test/reset-password?uid=", message)
        self.assertIn("&token=", message)
        self.assertNotIn("OldPassword-Unique-5092!", message)

    def test_request_does_not_disclose_unknown_email(self):
        with (
            override_settings(**SMTP_SETTINGS),
            patch("accounts.views.send_mail") as send_email,
        ):
            response = self.client.post(
                "/api/auth/password-reset/",
                {"email": "not-registered@example.test"},
                format="json",
            )

        self.assertEqual(response.status_code, 202)
        self.assertIn("Si hay una cuenta activa", response.json()["detail"])
        send_email.assert_not_called()

    def test_smtp_failure_is_reported_without_claiming_success(self):
        with (
            override_settings(**SMTP_SETTINGS),
            patch("accounts.views.send_mail", side_effect=OSError("smtp down")),
        ):
            response = self.client.post(
                "/api/auth/password-reset/",
                {"email": self.user.email},
                format="json",
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn("No pudimos enviar", response.json()["detail"])

    def test_valid_token_changes_password_and_cannot_be_reused(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        payload = {
            "uid": uid,
            "token": token,
            "new_password": "New-Ediflow-Password-9047!",
        }

        response = self.client.post(
            "/api/auth/password-reset/confirm/", payload, format="json"
        )

        self.assertEqual(response.status_code, 200, response.json())
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(payload["new_password"]))

        replay = self.client.post(
            "/api/auth/password-reset/confirm/", payload, format="json"
        )
        self.assertEqual(replay.status_code, 400)

    def test_invalid_token_does_not_change_password(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        response = self.client.post(
            "/api/auth/password-reset/confirm/",
            {
                "uid": uid,
                "token": "not-a-valid-token",
                "new_password": "New-Ediflow-Password-9047!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("OldPassword-Unique-5092!"))
