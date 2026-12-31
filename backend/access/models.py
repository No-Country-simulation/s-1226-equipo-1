from typing import ClassVar

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class AccessAuthorization(models.Model):
    visitor_name = models.CharField(max_length=150)
    visitor_document = models.CharField(max_length=100, blank=True)
    visitor_phone = models.CharField(max_length=30, blank=True)
    purpose = models.CharField(max_length=250, blank=True)
    building = models.ForeignKey(
        "structure.Building",
        on_delete=models.PROTECT,
        related_name="access_authorizations",
    )
    unit = models.ForeignKey(
        "structure.Unit",
        on_delete=models.PROTECT,
        related_name="access_authorizations",
        null=True,
        blank=True,
    )
    authorized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="issued_access_authorizations",
    )
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["-created_at", "-pk"]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["building", "valid_from"], name="access_auth_bldg_valid_idx"
            ),
            models.Index(
                fields=["used_at", "valid_until"], name="access_auth_use_until_idx"
            ),
        ]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=models.Q(valid_until__gte=models.F("valid_from")),
                name="access_authorization_validity_order",
            ),
        ]

    def __str__(self):
        return f"Authorization for {self.visitor_name} ({self.pk})"

    def clean(self):
        if (
            self.unit_id
            and self.building_id
            and self.unit.building_id != self.building_id
        ):
            raise ValidationError(
                {"unit": "The unit must belong to the selected building."}
            )
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValidationError({"valid_until": "Must not precede valid_from."})


class AccessRecord(models.Model):
    authorization = models.OneToOneField(
        AccessAuthorization,
        on_delete=models.PROTECT,
        related_name="access_record",
        null=True,
        blank=True,
    )
    visitor_name = models.CharField(max_length=150)
    visitor_document = models.CharField(max_length=100, blank=True)
    visitor_phone = models.CharField(max_length=30, blank=True)
    purpose = models.CharField(max_length=250, blank=True)
    building = models.ForeignKey(
        "structure.Building", on_delete=models.PROTECT, related_name="access_records"
    )
    unit = models.ForeignKey(
        "structure.Unit",
        on_delete=models.PROTECT,
        related_name="access_records",
        null=True,
        blank=True,
    )
    checked_in_at = models.DateTimeField(default=timezone.now)
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_access_check_ins",
    )
    checked_out_at = models.DateTimeField(null=True, blank=True)
    checked_out_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_access_check_outs",
        null=True,
        blank=True,
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["-checked_in_at", "-pk"]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["building", "checked_in_at"], name="access_record_bldg_in_idx"
            ),
            models.Index(
                fields=["checked_out_at", "checked_in_at"],
                name="access_record_status_in_idx",
            ),
        ]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=(
                    models.Q(checked_out_at__isnull=True)
                    | models.Q(checked_out_at__gte=models.F("checked_in_at"))
                ),
                name="access_checkout_not_before_checkin",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(checked_out_at__isnull=True, checked_out_by__isnull=True)
                    | models.Q(
                        checked_out_at__isnull=False, checked_out_by__isnull=False
                    )
                ),
                name="access_checkout_actor_with_time",
            ),
        ]

    def __str__(self):
        return f"{self.visitor_name}: {self.status}"

    def clean(self):
        if (
            self.unit_id
            and self.building_id
            and self.unit.building_id != self.building_id
        ):
            raise ValidationError(
                {"unit": "The unit must belong to the selected building."}
            )
        if self.authorization_id:
            snapshot_fields = (
                "visitor_name",
                "visitor_document",
                "visitor_phone",
                "purpose",
                "building_id",
                "unit_id",
            )
            if any(
                getattr(self, field) != getattr(self.authorization, field)
                for field in snapshot_fields
            ):
                raise ValidationError(
                    "The record must preserve the visitor and location data "
                    "from its authorization."
                )

    @property
    def status(self):
        return "checked_out" if self.checked_out_at else "checked_in"
