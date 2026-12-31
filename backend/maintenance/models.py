from typing import ClassVar

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class MaintenanceTicket(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        CLOSED = "closed", "Closed"

    title = models.CharField(max_length=160)
    description = models.TextField()
    building = models.ForeignKey(
        "structure.Building",
        on_delete=models.PROTECT,
        related_name="maintenance_tickets",
    )
    unit = models.ForeignKey(
        "structure.Unit",
        on_delete=models.PROTECT,
        related_name="maintenance_tickets",
        null=True,
        blank=True,
    )
    location = models.CharField(max_length=160, blank=True)
    photo = models.ImageField(upload_to="tickets/", blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_maintenance_tickets",
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.OPEN
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_maintenance_tickets",
        null=True,
        blank=True,
    )
    assignee_name = models.CharField(max_length=150, blank=True)
    solution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="closed_maintenance_tickets",
        null=True,
        blank=True,
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["-created_at", "-pk"]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["building", "status", "created_at"],
                name="maint_bldg_status_date_idx",
            ),
            models.Index(
                fields=["assigned_to", "status"], name="maint_assignee_status_idx"
            ),
        ]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=(
                    models.Q(unit__isnull=False, location="")
                    | models.Q(unit__isnull=True) & ~models.Q(location="")
                ),
                name="maint_ticket_single_location",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status="closed",
                        closed_at__isnull=False,
                        closed_by__isnull=False,
                    )
                    | models.Q(
                        ~models.Q(status="closed"),
                        closed_at__isnull=True,
                        closed_by__isnull=True,
                    )
                ),
                name="maint_ticket_closed_audit",
            ),
        ]

    def __str__(self):
        return f"{self.title} ({self.pk})"

    def clean(self):
        if self.unit_id and self.unit.building_id != self.building_id:
            raise ValidationError(
                {"unit": "La unidad debe pertenecer al edificio seleccionado."}
            )
        if bool(self.unit_id) == bool(self.location.strip()):
            raise ValidationError(
                "Indica una unidad o una ubicación de área común, pero no ambas."
            )
        if self.assigned_to_id and self.assigned_to.role != "maintenance":
            raise ValidationError(
                {
                    "assigned_to": "El usuario asignado debe ser personal de mantenimiento."
                }
            )

    def close(self, actor, solution):
        self.status = self.Status.CLOSED
        self.solution = solution.strip()
        self.closed_by = actor
        self.closed_at = timezone.now()


class TicketHistory(models.Model):
    class Visibility(models.TextChoices):
        PUBLIC = "public", "Public"
        INTERNAL = "internal", "Internal"

    ticket = models.ForeignKey(
        MaintenanceTicket, on_delete=models.CASCADE, related_name="history"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="maintenance_ticket_history",
    )
    status_from = models.CharField(max_length=20, blank=True)
    status_to = models.CharField(max_length=20, blank=True)
    comment = models.TextField(blank=True)
    visibility = models.CharField(
        max_length=20, choices=Visibility.choices, default=Visibility.PUBLIC
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["created_at", "pk"]

    def __str__(self):
        return f"Ticket {self.ticket_id} update by {self.actor_id}"
