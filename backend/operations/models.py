from typing import ClassVar

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class BuildingEvent(models.Model):
    class EventType(models.TextChoices):
        MOVE = "move", "Move"
        COMMON_AREA = "common_area", "Common area"

    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    event_type = models.CharField(max_length=20, choices=EventType.choices)
    common_area_name = models.CharField(max_length=120, blank=True)
    building = models.ForeignKey(
        "structure.Building", on_delete=models.PROTECT, related_name="operations"
    )
    unit = models.ForeignKey(
        "structure.Unit", on_delete=models.PROTECT, related_name="operations"
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.REQUESTED
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_building_events",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_building_events",
        null=True,
        blank=True,
    )
    updated_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["-starts_at", "-pk"]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["building", "starts_at"], name="operations_bldg_start_idx"
            ),
            models.Index(
                fields=["status", "starts_at"], name="operations_status_start_idx"
            ),
        ]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")),
                name="operations_event_time_order",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(event_type="common_area") | models.Q(common_area_name="")
                ),
                name="operations_area_name_only_for_area_event",
            ),
        ]

    def __str__(self):
        return f"{self.event_type} at {self.unit} ({self.pk})"

    def clean(self):
        if (
            self.unit_id
            and self.building_id
            and self.unit.building_id != self.building_id
        ):
            raise ValidationError(
                {"unit": "La unidad debe pertenecer al edificio seleccionado."}
            )
        if self.ends_at and self.starts_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": "Debe ser posterior a starts_at."})
        if self.event_type == self.EventType.COMMON_AREA and not self.common_area_name:
            raise ValidationError(
                {"common_area_name": "Indica el área común utilizada o solicitada."}
            )

    def complete(self, actor):
        self.status = self.Status.COMPLETED
        self.completed_at = timezone.now()
        self.updated_by = actor
        self.updated_at = self.completed_at
