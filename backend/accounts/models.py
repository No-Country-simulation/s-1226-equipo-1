from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        RESIDENT = "resident", "Resident"
        SECURITY = "security", "Security / Reception"

    # Blank for technical accounts created with createsuperuser.
    role = models.CharField(max_length=20, choices=Role.choices, blank=True)

    buildings = models.ManyToManyField(
        "structure.Building",
        blank=True,
        related_name="users",
    )

    units = models.ManyToManyField(
        "structure.Unit",
        blank=True,
        related_name="users",
    )
