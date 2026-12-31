from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from structure.models import Building, Unit, Zone

from .models import AccessAuthorization, AccessRecord


class AccessEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=cls.zone
        )
        cls.other_building = Building.objects.create(
            name="Annex", address="Main St 2", floors=3, zone=cls.zone
        )
        cls.unit = Unit.objects.create(name="4A", building=cls.building)
        cls.second_unit = Unit.objects.create(name="5A", building=cls.building)
        cls.other_unit = Unit.objects.create(name="5B", building=cls.other_building)
        cls.security = User.objects.create_user(
            username="security",
            email="security@example.com",
            role=User.Role.SECURITY,
            first_name="Sam",
            last_name="Guard",
        )
        cls.security.buildings.add(cls.building)
        cls.resident = User.objects.create_user(
            username="resident", email="resident@example.com", role=User.Role.RESIDENT
        )
        cls.admin = User.objects.create_user(
            username="admin", email="admin@example.com", role=User.Role.ADMIN
        )
        cls.admin.buildings.add(cls.building, cls.other_building)

    def setUp(self):
        self.client.force_authenticate(self.security)

    def authorization_payload(self, **overrides):
        payload = {
            "visitor_name": "Taylor Visitor",
            "visitor_document": "ID-123",
            "visitor_phone": "+591 70000000",
            "purpose": "Guest",
            "building": self.building.pk,
            "unit": self.unit.pk,
            "valid_from": timezone.now().isoformat(),
            "valid_until": (timezone.now() + timedelta(hours=3)).isoformat(),
        }
        payload.update(overrides)
        return payload

    def create_authorization(self, **overrides):
        return self.client.post(
            reverse("access-authorization-list"),
            self.authorization_payload(**overrides),
            format="json",
        )

    def manual_check_in_payload(self, **overrides):
        payload = {
            "visitor_name": "Morgan Manual",
            "visitor_document": "ID-MANUAL",
            "purpose": "Delivery",
            "building": self.building.pk,
            "unit": self.unit.pk,
        }
        payload.update(overrides)
        return payload

    def check_in(self, payload=None):
        return self.client.post(
            reverse("access-record-check-in"),
            payload or self.manual_check_in_payload(),
            format="json",
        )

    def check_out(self, record_id):
        return self.client.post(
            reverse("access-record-check-out", kwargs={"pk": record_id}),
            {},
            format="json",
        )

    def create_record(self, **overrides):
        values = {
            "visitor_name": "Filter Visitor",
            "building": self.building,
            "unit": self.unit,
            "checked_in_by": self.security,
        }
        values.update(overrides)
        return AccessRecord.objects.create(**values)

    def test_all_endpoints_reject_anonymous_users(self):
        self.client.force_authenticate(user=None)
        urls = [
            reverse("access-authorization-list"),
            reverse("access-record-check-in"),
            reverse("access-record-list"),
            reverse("access-record-detail", kwargs={"pk": 1}),
            reverse("access-record-check-out", kwargs={"pk": 1}),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = (
                    self.client.get(url)
                    if url.endswith("/") and "check-" not in url
                    else self.client.post(url, {}, format="json")
                )
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_resident_cannot_access_logbook(self):
        self.client.force_authenticate(self.resident)
        response = self.client.get(reverse("access-record-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_authorization_records_authorizer_and_unit(self):
        response = self.create_authorization()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        authorization = AccessAuthorization.objects.get(pk=response.data["id"])
        self.assertEqual(authorization.authorized_by, self.security)
        self.assertEqual(authorization.unit, self.unit)
        self.assertFalse(response.data["used"])

    def test_cannot_authorize_outside_assigned_building(self):
        response = self.create_authorization(building=self.other_building.pk, unit=None)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AccessAuthorization.objects.count(), 0)

    def test_cannot_authorize_unit_from_another_building(self):
        response = self.create_authorization(unit=self.other_unit.pk)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AccessAuthorization.objects.count(), 0)

    def test_valid_authorization_is_consumed_once_at_check_in(self):
        authorization_response = self.create_authorization()
        authorization_id = authorization_response.data["id"]

        first = self.check_in({"authorization_id": authorization_id})
        second = self.check_in({"authorization_id": authorization_id})

        self.assertEqual(first.status_code, status.HTTP_201_CREATED, first.data)
        self.assertEqual(second.status_code, status.HTTP_409_CONFLICT)
        record = AccessRecord.objects.get(authorization_id=authorization_id)
        authorization = AccessAuthorization.objects.get(pk=authorization_id)
        self.assertEqual(record.checked_in_by, self.security)
        self.assertEqual(record.visitor_name, "Taylor Visitor")
        self.assertIsNotNone(authorization.used_at)
        self.assertEqual(AccessRecord.objects.count(), 1)

    def test_record_clean_rejects_drift_from_authorization_snapshot(self):
        authorization_response = self.create_authorization()
        authorization = AccessAuthorization.objects.get(
            pk=authorization_response.data["id"]
        )
        record = AccessRecord.objects.create(
            authorization=authorization,
            visitor_name=authorization.visitor_name,
            visitor_document=authorization.visitor_document,
            visitor_phone=authorization.visitor_phone,
            purpose=authorization.purpose,
            building=authorization.building,
            unit=authorization.unit,
            checked_in_by=self.security,
        )
        record.visitor_name = "Changed after check-in"

        with self.assertRaises(ValidationError):
            record.full_clean()

    def test_expired_authorization_cannot_be_used(self):
        response = self.create_authorization(
            valid_from=(timezone.now() - timedelta(hours=3)).isoformat(),
            valid_until=(timezone.now() - timedelta(hours=1)).isoformat(),
        )
        check_in = self.check_in({"authorization_id": response.data["id"]})
        self.assertEqual(check_in.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AccessRecord.objects.count(), 0)

    def test_manual_check_in_is_available_in_assigned_building(self):
        response = self.check_in()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        record = AccessRecord.objects.get(pk=response.data["id"])
        self.assertIsNone(record.authorization)
        self.assertEqual(record.checked_in_by, self.security)
        self.assertEqual(record.status, "checked_in")

    def test_manual_check_in_rejects_unassigned_building(self):
        response = self.check_in(
            self.manual_check_in_payload(building=self.other_building.pk, unit=None)
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AccessRecord.objects.count(), 0)

    def test_manual_check_in_rejects_mismatched_unit(self):
        response = self.check_in(self.manual_check_in_payload(unit=self.other_unit.pk))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_check_out_updates_the_same_record_and_records_actor(self):
        check_in = self.check_in()
        record_id = check_in.data["id"]

        response = self.check_out(record_id)

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(AccessRecord.objects.count(), 1)
        record = AccessRecord.objects.get(pk=record_id)
        self.assertEqual(record.checked_out_by, self.security)
        self.assertGreaterEqual(record.checked_out_at, record.checked_in_at)
        self.assertEqual(response.data["status"], "checked_out")

    def test_repeated_check_out_returns_conflict(self):
        checked_in_at = timezone.now() - timedelta(minutes=1)
        record = AccessRecord.objects.create(
            visitor_name="Done Visitor",
            building=self.building,
            checked_in_by=self.security,
            checked_in_at=checked_in_at,
            checked_out_at=checked_in_at + timedelta(seconds=1),
            checked_out_by=self.security,
        )
        response = self.check_out(record.pk)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_check_out_outside_assigned_building_is_hidden(self):
        record = AccessRecord.objects.create(
            visitor_name="Outside Visitor",
            building=self.other_building,
            checked_in_by=self.admin,
        )
        response = self.check_out(record.pk)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_list_filters_by_building_unit_visitor_date_and_status(self):
        in_scope = self.check_in()
        completed = self.check_in(
            self.manual_check_in_payload(visitor_name="Taylor Archive")
        )
        self.check_out(completed.data["id"])
        AccessRecord.objects.create(
            visitor_name="Other Visitor",
            building=self.other_building,
            checked_in_by=self.admin,
        )
        today = timezone.localdate().isoformat()

        response = self.client.get(
            reverse("access-record-list"),
            {
                "building": self.building.pk,
                "unit": self.unit.pk,
                "visitor": "Taylor",
                "date_from": today,
                "date_to": today,
                "status": "checked_out",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], completed.data["id"])
        self.assertNotEqual(response.data["results"][0]["id"], in_scope.data["id"])

    def test_invalid_filter_date_returns_400(self):
        response = self.client.get(
            reverse("access-record-list"), {"date_from": "yesterday"}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_date_to_filter_returns_400(self):
        response = self.client.get(
            reverse("access-record-list"), {"date_to": "not-a-date"}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_record_status_filter_returns_400(self):
        response = self.client.get(reverse("access-record-list"), {"status": "pending"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_authorization_status_filter_returns_400(self):
        response = self.client.get(
            reverse("access-authorization-list"), {"status": "expired"}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_record_filter_by_building(self):
        self.client.force_authenticate(self.admin)
        selected = self.create_record()
        other = self.create_record(
            visitor_name="Other Building", building=self.other_building, unit=None
        )

        response = self.client.get(
            reverse("access-record-list"), {"building": self.building.pk}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [selected.pk])
        self.assertNotIn(other.pk, [row["id"] for row in response.data["results"]])

    def test_record_filter_by_unit(self):
        selected = self.create_record()
        other = self.create_record(unit=self.second_unit, visitor_name="Other Unit")

        response = self.client.get(
            reverse("access-record-list"), {"unit": self.unit.pk}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [selected.pk])
        self.assertNotIn(other.pk, [row["id"] for row in response.data["results"]])

    def test_record_filter_searches_visitor_name(self):
        selected = self.create_record(visitor_name="Taylor Example")
        self.create_record(visitor_name="Morgan Example")

        response = self.client.get(reverse("access-record-list"), {"visitor": "Taylor"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [selected.pk])

    def test_record_filter_searches_visitor_document(self):
        selected = self.create_record(
            visitor_name="Taylor Example", visitor_document="DOC-7788"
        )
        self.create_record(visitor_name="Morgan Example", visitor_document="DOC-1122")

        response = self.client.get(reverse("access-record-list"), {"visitor": "7788"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [selected.pk])

    def test_record_filter_by_date_from(self):
        today = timezone.localdate()
        selected = self.create_record(
            checked_in_at=timezone.make_aware(datetime.combine(today, time(hour=12)))
        )
        self.create_record(
            checked_in_at=timezone.make_aware(
                datetime.combine(today - timedelta(days=1), time(hour=12))
            )
        )

        response = self.client.get(
            reverse("access-record-list"), {"date_from": today.isoformat()}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [selected.pk])

    def test_record_filter_by_date_to(self):
        today = timezone.localdate()
        selected = self.create_record(
            checked_in_at=timezone.make_aware(
                datetime.combine(today - timedelta(days=1), time(hour=12))
            )
        )
        self.create_record(
            checked_in_at=timezone.make_aware(datetime.combine(today, time(hour=12)))
        )

        response = self.client.get(
            reverse("access-record-list"),
            {"date_to": (today - timedelta(days=1)).isoformat()},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [selected.pk])

    def test_record_filter_by_checked_in_status(self):
        selected = self.create_record()
        self.create_record(
            checked_out_at=timezone.now() + timedelta(seconds=1),
            checked_out_by=self.security,
        )

        response = self.client.get(
            reverse("access-record-list"), {"status": "checked_in"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [selected.pk])

    def test_record_filter_by_checked_out_status(self):
        self.create_record()
        selected = self.create_record(
            checked_out_at=timezone.now() + timedelta(seconds=1),
            checked_out_by=self.security,
        )

        response = self.client.get(
            reverse("access-record-list"), {"status": "checked_out"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [selected.pk])

    def test_detail_is_scoped_by_building(self):
        record = AccessRecord.objects.create(
            visitor_name="Outside Visitor",
            building=self.other_building,
            checked_in_by=self.admin,
        )
        response = self.client.get(
            reverse("access-record-detail", kwargs={"pk": record.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class AccessRecordConstraintTests(TestCase):
    def test_checkout_cannot_precede_checkin_at_database_level(self):
        zone = Zone.objects.create(name="North")
        building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=zone
        )
        user = User.objects.create_user(
            username="guard", email="guard@example.com", role=User.Role.SECURITY
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            AccessRecord.objects.create(
                visitor_name="Invalid Visitor",
                building=building,
                checked_in_by=user,
                checked_in_at=timezone.now(),
                checked_out_at=timezone.now() - timedelta(days=1),
                checked_out_by=user,
            )

    def test_authorization_rejects_invalid_validity_interval_at_database_level(self):
        zone = Zone.objects.create(name="North")
        building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=zone
        )
        user = User.objects.create_user(
            username="guard", email="guard@example.com", role=User.Role.SECURITY
        )
        valid_from = timezone.now()

        with self.assertRaises(IntegrityError), transaction.atomic():
            AccessAuthorization.objects.create(
                visitor_name="Invalid Visitor",
                building=building,
                authorized_by=user,
                valid_from=valid_from,
                valid_until=valid_from - timedelta(seconds=1),
            )


class AccessAuthorizationFilterTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        zone = Zone.objects.create(name="North")
        cls.building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=zone
        )
        cls.security = User.objects.create_user(
            username="security",
            email="security@example.com",
            role=User.Role.SECURITY,
        )
        cls.security.buildings.add(cls.building)

    def setUp(self):
        self.client.force_authenticate(self.security)

    def authorization(self, *, valid_from, valid_until, used_at=None, name="Visitor"):
        return AccessAuthorization.objects.create(
            visitor_name=name,
            building=self.building,
            authorized_by=self.security,
            valid_from=valid_from,
            valid_until=valid_until,
            used_at=used_at,
        )

    def test_authorization_available_filter_excludes_used_and_expired(self):
        now = timezone.now()
        available = self.authorization(
            valid_from=now - timedelta(hours=1),
            valid_until=now + timedelta(hours=1),
            name="Available",
        )
        self.authorization(
            valid_from=now - timedelta(hours=1),
            valid_until=now + timedelta(hours=1),
            used_at=now,
            name="Used",
        )
        self.authorization(
            valid_from=now - timedelta(days=2),
            valid_until=now - timedelta(days=1),
            name="Expired",
        )

        response = self.client.get(
            reverse("access-authorization-list"), {"status": "available"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [row["id"] for row in response.data["results"]], [available.pk]
        )

    def test_authorization_used_filter_returns_used_only(self):
        now = timezone.now()
        used = self.authorization(
            valid_from=now - timedelta(hours=1),
            valid_until=now + timedelta(hours=1),
            used_at=now,
            name="Used",
        )
        self.authorization(
            valid_from=now - timedelta(hours=1),
            valid_until=now + timedelta(hours=1),
            name="Available",
        )
        self.authorization(
            valid_from=now - timedelta(days=2),
            valid_until=now - timedelta(days=1),
            name="Expired",
        )

        response = self.client.get(
            reverse("access-authorization-list"), {"status": "used"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [used.pk])

    def test_authorization_filter_dates_use_valid_from(self):
        today = timezone.localdate()
        current = self.authorization(
            valid_from=timezone.make_aware(datetime.combine(today, time(hour=12))),
            valid_until=timezone.make_aware(
                datetime.combine(today + timedelta(days=2), time(hour=12))
            ),
        )
        self.authorization(
            valid_from=timezone.make_aware(
                datetime.combine(today - timedelta(days=1), time(hour=12))
            ),
            valid_until=timezone.make_aware(
                datetime.combine(today + timedelta(days=1), time(hour=12))
            ),
        )

        response = self.client.get(
            reverse("access-authorization-list"), {"date_from": today.isoformat()}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [current.pk])

    def test_authorization_date_to_filter_uses_valid_from(self):
        today = timezone.localdate()
        before = self.authorization(
            valid_from=timezone.make_aware(datetime.combine(today, time(hour=12))),
            valid_until=timezone.make_aware(
                datetime.combine(today + timedelta(days=2), time(hour=12))
            ),
        )
        self.authorization(
            valid_from=timezone.make_aware(
                datetime.combine(today + timedelta(days=1), time(hour=12))
            ),
            valid_until=timezone.make_aware(
                datetime.combine(today + timedelta(days=3), time(hour=12))
            ),
        )

        response = self.client.get(
            reverse("access-authorization-list"), {"date_to": today.isoformat()}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [before.pk])
