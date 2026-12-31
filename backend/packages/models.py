from typing import ClassVar

from django.conf import settings
from django.db import models


class Package(models.Model):
    carrier = models.CharField(max_length=100)
    tracking_reference = models.CharField(max_length=120, blank=True)
    description = models.CharField(max_length=250, blank=True)
    building = models.ForeignKey(
        "structure.Building", on_delete=models.PROTECT, related_name="packages"
    )
    unit = models.ForeignKey(
        "structure.Unit", on_delete=models.PROTECT, related_name="packages"
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="packages",
    )
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="received_packages",
    )
    received_at = models.DateTimeField(auto_now_add=True)
    delivered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="delivered_packages",
        null=True,
        blank=True,
    )
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["-received_at", "-pk"]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["building", "received_at"], name="packages_bldg_received_idx"
            ),
            models.Index(
                fields=["delivered_at", "received_at"], name="packages_status_date_idx"
            ),
        ]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=(
                    models.Q(delivered_at__isnull=True, delivered_by__isnull=True)
                    | models.Q(delivered_at__isnull=False, delivered_by__isnull=False)
                ),
                name="packages_delivery_actor_with_time",
            ),
        ]

    def __str__(self):
        return f"{self.carrier} package for {self.recipient} ({self.pk})"

    @property
    def status(self) -> str:
        return "delivered" if self.delivered_at else "pending"
