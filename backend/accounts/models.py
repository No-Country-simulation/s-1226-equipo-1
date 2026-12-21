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


class Invitation(models.Model):
    email = models.EmailField()
    role = models.CharField(max_length=20, choices=User.Role.choices)
    buildings = models.ManyToManyField(
        "structure.Building",
        blank=True,
        related_name="invitations",
    )
    units = models.ManyToManyField(
        "structure.Unit",
        blank=True,
        related_name="invitations",
    )
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="created_invitations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email
