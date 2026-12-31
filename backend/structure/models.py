from typing import ClassVar

from django.conf import settings
from django.db import models


class Zone(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Building(models.Model):
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=200)
    floors = models.PositiveSmallIntegerField()
    zone = models.ForeignKey(Zone, on_delete=models.PROTECT, related_name="buildings")

    def __str__(self):
        return self.name


class Unit(models.Model):
    name = models.CharField(max_length=20)
    building = models.ForeignKey(
        Building, on_delete=models.PROTECT, related_name="units"
    )

    def __str__(self):
        return self.name


class UnitResident(models.Model):
    class RelationshipType(models.TextChoices):
        OWNER = "owner", "Owner"
        RESIDENT = "resident", "Resident"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="unit_relationships",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name="resident_relationships",
    )
    relationship_type = models.CharField(
        max_length=20,
        choices=RelationshipType.choices,
        default=RelationshipType.RESIDENT,
    )
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints: ClassVar = [
            models.UniqueConstraint(
                fields=["user", "unit"], name="structure_unitresident_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(relationship_type__in=["owner", "resident"]),
                name="structure_unitresident_relationship_valid",
            ),
        ]

    def __str__(self):
        return f"{self.user} · {self.unit} ({self.relationship_type})"
