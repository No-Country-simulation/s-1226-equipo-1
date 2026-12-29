from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self):
        # Registers the OpenAPI extension for the email login serializer.
        from . import schema  # noqa: F401
