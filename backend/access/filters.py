from datetime import date

from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError


def filter_access_queryset(queryset, params, *, authorization=False):
    building = params.get("building")
    unit = params.get("unit")
    visitor = params.get("visitor")
    date_from = params.get("date_from")
    date_to = params.get("date_to")
    state = params.get("status")

    if building:
        queryset = queryset.filter(building_id=building)
    if unit:
        queryset = queryset.filter(unit_id=unit)
    if visitor:
        queryset = queryset.filter(
            Q(visitor_name__icontains=visitor) | Q(visitor_document__icontains=visitor)
        )
    date_field = "valid_from__date" if authorization else "checked_in_at__date"
    if date_from:
        queryset = queryset.filter(**{f"{date_field}__gte": _parse_date(date_from)})
    if date_to:
        queryset = queryset.filter(**{f"{date_field}__lte": _parse_date(date_to)})
    if state:
        if authorization:
            if state == "used":
                queryset = queryset.filter(used_at__isnull=False)
            elif state == "available":
                now = timezone.now()
                queryset = queryset.filter(
                    used_at__isnull=True, valid_from__lte=now, valid_until__gte=now
                )
            else:
                raise ValidationError(
                    {"status": "Use available or used for authorizations."}
                )
        elif state == "checked_in":
            queryset = queryset.filter(checked_out_at__isnull=True)
        elif state == "checked_out":
            queryset = queryset.filter(checked_out_at__isnull=False)
        else:
            raise ValidationError(
                {"status": "Use checked_in or checked_out for records."}
            )
    return queryset


def _parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            {"date_from/date_to": "Use ISO date format YYYY-MM-DD."}
        ) from exc
