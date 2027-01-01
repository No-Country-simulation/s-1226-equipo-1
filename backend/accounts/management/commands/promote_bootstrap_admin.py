from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User


class Command(BaseCommand):
    help = "Promote a confirmed staff superuser account to the admin application role."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--email", required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        username = options["username"].strip()
        email = options["email"].strip().casefold()
        if not username or not email:
            raise CommandError("Both --username and --email must be provided.")

        user = User.objects.select_for_update().filter(username=username).first()
        if user is None or user.email.casefold() != email:
            raise CommandError("No user matches the supplied username and email.")
        if not user.is_staff or not user.is_superuser:
            raise CommandError("The target account is not a staff superuser.")
        if user.role not in {User.Role.SECURITY, User.Role.ADMIN}:
            raise CommandError("The target account has an unexpected application role.")

        if user.role == User.Role.ADMIN:
            self.stdout.write(
                "The confirmed bootstrap administrator already has role admin."
            )
            return

        user.role = User.Role.ADMIN
        user.save(update_fields=["role"])
        self.stdout.write(
            self.style.SUCCESS(
                "The confirmed bootstrap administrator now has role admin."
            )
        )
