import hashlib
from typing import ClassVar

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

EMAIL_TAKEN_MESSAGE = "Ya existe un usuario con ese email."


class Role(models.TextChoices):
    ADMIN = "admin", "Administrator"
    RESIDENT = "resident", "Resident"
    SECURITY = "security", "Security / Reception"
    MAINTENANCE = "maintenance", "Maintenance staff"


class User(AbstractUser):
    # Defined at module level so Meta can build the constraint from it.
    Role = Role

    first_name = models.CharField("first name", max_length=150)
    last_name = models.CharField("last name", max_length=150)
    email = models.EmailField(
        "email address",
        unique=True,
        error_messages={"unique": EMAIL_TAKEN_MESSAGE},
    )
    role = models.CharField(max_length=20, choices=Role.choices)

    buildings = models.ManyToManyField(
        "structure.Building",
        blank=True,
        related_name="users",
    )

    units = models.ManyToManyField(
        "structure.Unit",
        blank=True,
        related_name="users",
        through="structure.UnitResident",
        through_fields=("user", "unit"),
    )

    # Asked by createsuperuser: technical accounts also need an explicit role.
    REQUIRED_FIELDS: ClassVar[list[str]] = ["email", "role"]

    class Meta(AbstractUser.Meta):
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values),
                name="accounts_user_role_valid",
            ),
            # unique=True alone would accept "Ana@x.com" next to "ana@x.com",
            # but login looks up the email ignoring case.
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
                violation_error_message=EMAIL_TAKEN_MESSAGE,
            ),
        ]


class Invitation(models.Model):
    email = models.EmailField()
    role = models.CharField(max_length=20, choices=User.Role.choices)
    relationship_type = models.CharField(
        max_length=20,
        choices=[("resident", "Resident"), ("owner", "Owner")],
        default="resident",
    )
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
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="created_invitations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email

    @staticmethod
    def hash_token(raw_token):
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class AccessRequest(models.Model):
    class RequestedRole(models.TextChoices):
        RESIDENT = "resident", "Resident"
        OWNER = "owner", "Owner"
        SECURITY = "security", "Reception / security"
        MAINTENANCE = "maintenance", "Maintenance"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    building_name = models.CharField(max_length=150)
    unit_label = models.CharField(max_length=80, blank=True)
    requested_role = models.CharField(max_length=20, choices=RequestedRole.choices)
    message = models.TextField(blank=True, max_length=2000)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    reviewed_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_access_requests",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    invitation = models.OneToOneField(
        Invitation,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="access_request",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar = ["-created_at", "-pk"]
        constraints: ClassVar = [
            models.UniqueConstraint(
                Lower("email"),
                Lower("building_name"),
                condition=models.Q(status="pending"),
                name="accounts_pending_access_request_unique",
            )
        ]

    def __str__(self):
        return f"{self.full_name} ({self.email})"
