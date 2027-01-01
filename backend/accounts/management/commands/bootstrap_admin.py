import os

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from accounts.models import User

ENVIRONMENT_VARIABLES = (
    "BOOTSTRAP_ADMIN_EMAIL",
    "BOOTSTRAP_ADMIN_USERNAME",
    "BOOTSTRAP_ADMIN_PASSWORD",
)
BOOTSTRAP_LOCK_ID = 782_314_091_226


class Command(BaseCommand):
    help = "Create the initial administrator when the database has no users."

    def handle(self, *args, **options):
        values = {name: os.environ.get(name, "") for name in ENVIRONMENT_VARIABLES}
        values["BOOTSTRAP_ADMIN_EMAIL"] = values["BOOTSTRAP_ADMIN_EMAIL"].strip()
        values["BOOTSTRAP_ADMIN_USERNAME"] = values["BOOTSTRAP_ADMIN_USERNAME"].strip()

        if not any(values.values()):
            self.stdout.write("Bootstrap administrator not configured; skipped.")
            return

        with transaction.atomic():
            # Prevent two instances from both passing the empty-table check at once.
            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_xact_lock(%s)", [BOOTSTRAP_LOCK_ID]
                    )

            if User.objects.exists():
                self.stdout.write(
                    "A user already exists; bootstrap administrator skipped."
                )
                return

            missing = [name for name, value in values.items() if not value.strip()]
            if missing:
                raise CommandError(
                    "Bootstrap administrator configuration is incomplete: "
                    + ", ".join(missing)
                )

            User.objects.create_superuser(
                username=values["BOOTSTRAP_ADMIN_USERNAME"],
                email=values["BOOTSTRAP_ADMIN_EMAIL"],
                password=values["BOOTSTRAP_ADMIN_PASSWORD"],
                role=User.Role.ADMIN,
            )

        self.stdout.write(self.style.SUCCESS("Initial administrator created."))
