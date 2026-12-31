from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from structure.models import Building, Unit, UnitResident, Zone

from .models import BuildingEvent


class BuildingEventEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        zone = Zone.objects.create(name="North")
        cls.building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=zone
        )
        cls.other_building = Building.objects.create(
            name="Annex", address="Main St 2", floors=3, zone=zone
        )
        cls.unit = Unit.objects.create(name="4A", building=cls.building)
        cls.other_unit = Unit.objects.create(name="5B", building=cls.other_building)
        cls.security = User.objects.create_user(
            username="security",
            email="security@example.com",
            role=User.Role.SECURITY,
            first_name="Sam",
            last_name="Guard",
        )
        cls.security.buildings.add(cls.building)
        cls.other_security = User.objects.create_user(
            username="other-security",
            email="other-security@example.com",
            role=User.Role.SECURITY,
        )
        cls.other_security.buildings.add(cls.other_building)
        cls.resident = User.objects.create_user(
            username="resident",
            email="resident@example.com",
            role=User.Role.RESIDENT,
        )
        cls.resident.units.add(cls.unit)

    def setUp(self):
        self.client.force_authenticate(self.resident)

    def payload(self, **overrides):
        starts_at = timezone.now() + timedelta(days=1)
        values = {
            "event_type": "common_area",
            "common_area_name": "Salón de eventos",
            "building": self.building.pk,
            "unit": self.unit.pk,
            "starts_at": starts_at.isoformat(),
            "ends_at": (starts_at + timedelta(hours=2)).isoformat(),
            "notes": "Reunión familiar",
        }
        values.update(overrides)
        return values

    def create_event(self, **overrides):
        return self.client.post(
            reverse("building-event-list"), self.payload(**overrides), format="json"
        )

    def test_anonymous_users_cannot_list_or_create_building_events(self):
        self.client.force_authenticate(user=None)

        listed = self.client.get(reverse("building-event-list"))
        created = self.client.post(
            reverse("building-event-list"), self.payload(), format="json"
        )

        self.assertEqual(listed.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(created.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_resident_can_request_common_area_and_actor_is_recorded(self):
        response = self.create_event()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        event = BuildingEvent.objects.get(pk=response.data["id"])
        self.assertEqual(event.created_by, self.resident)
        self.assertEqual(event.status, BuildingEvent.Status.REQUESTED)
        self.assertEqual(event.common_area_name, "Salón de eventos")

    def test_resident_cannot_register_move_or_choose_initial_status(self):
        move = self.create_event(event_type="move", common_area_name="")
        status_override = self.create_event(status="scheduled")

        self.assertEqual(move.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(status_override.status_code, status.HTTP_400_BAD_REQUEST)

    def test_resident_can_only_request_for_assigned_unit(self):
        response = self.create_event(
            unit=self.other_unit.pk, building=self.other_building.pk
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_resident_cannot_request_for_an_inactive_unit_relationship(self):
        UnitResident.objects.filter(user=self.resident, unit=self.unit).update(
            is_active=False
        )
        response = self.create_event()

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(BuildingEvent.objects.count(), 0)

    def test_event_requires_valid_time_range_and_area_name(self):
        starts_at = timezone.now() + timedelta(days=1)
        invalid_range = self.create_event(
            starts_at=starts_at.isoformat(),
            ends_at=(starts_at - timedelta(minutes=1)).isoformat(),
        )
        missing_area = self.create_event(common_area_name=" ")

        self.assertEqual(invalid_range.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(missing_area.status_code, status.HTTP_400_BAD_REQUEST)

    def test_security_can_log_move_without_resident_request(self):
        self.client.force_authenticate(self.security)
        response = self.client.post(
            reverse("building-event-list"),
            self.payload(event_type="move", common_area_name=""),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        event = BuildingEvent.objects.get(pk=response.data["id"])
        self.assertEqual(event.created_by, self.security)
        self.assertEqual(event.status, BuildingEvent.Status.SCHEDULED)

    def test_staff_can_record_completed_common_area_use_without_request(self):
        self.client.force_authenticate(self.security)
        response = self.client.post(
            reverse("building-event-list"),
            self.payload(status="completed"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        event = BuildingEvent.objects.get(pk=response.data["id"])
        self.assertEqual(event.status, BuildingEvent.Status.COMPLETED)
        self.assertEqual(event.updated_by, self.security)
        self.assertIsNotNone(event.completed_at)

    def test_staff_can_approve_and_complete_request_once(self):
        event_id = self.create_event().data["id"]
        self.client.force_authenticate(self.security)
        url = reverse("building-event-detail", kwargs={"pk": event_id})

        approved = self.client.patch(url, {"status": "scheduled"}, format="json")
        completed = self.client.patch(url, {"status": "completed"}, format="json")
        duplicate = self.client.patch(url, {"status": "completed"}, format="json")

        self.assertEqual(approved.status_code, status.HTTP_200_OK, approved.data)
        self.assertEqual(completed.status_code, status.HTTP_200_OK, completed.data)
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        event = BuildingEvent.objects.get(pk=event_id)
        self.assertEqual(event.updated_by, self.security)
        self.assertIsNotNone(event.completed_at)

    def test_staff_list_is_limited_to_assigned_buildings(self):
        own_event = self.create_event().data["id"]
        other_event = BuildingEvent.objects.create(
            event_type=BuildingEvent.EventType.MOVE,
            building=self.other_building,
            unit=self.other_unit,
            starts_at=timezone.now(),
            ends_at=timezone.now() + timedelta(hours=1),
            status=BuildingEvent.Status.SCHEDULED,
            created_by=self.other_security,
        )
        self.client.force_authenticate(self.security)

        response = self.client.get(reverse("building-event-list"))
        inaccessible = self.client.get(
            reverse("building-event-detail", kwargs={"pk": other_event.pk})
        )

        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], own_event)
        self.assertEqual(inaccessible.status_code, status.HTTP_404_NOT_FOUND)

    def test_resident_sees_only_own_requests_and_cannot_change_status(self):
        event_id = self.create_event().data["id"]
        self.client.force_authenticate(self.security)
        other = self.client.post(
            reverse("building-event-list"),
            self.payload(event_type="move", common_area_name=""),
            format="json",
        ).data["id"]
        self.client.force_authenticate(self.resident)

        response = self.client.get(reverse("building-event-list"))
        forbidden = self.client.patch(
            reverse("building-event-detail", kwargs={"pk": event_id}),
            {"status": "scheduled"},
            format="json",
        )
        hidden = self.client.get(reverse("building-event-detail", kwargs={"pk": other}))

        self.assertEqual(response.data["count"], 1)
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)

    def test_staff_can_filter_operations_by_type_and_status(self):
        self.client.force_authenticate(self.security)
        self.client.post(
            reverse("building-event-list"),
            self.payload(event_type="move", common_area_name="", status="completed"),
            format="json",
        )
        self.client.post(
            reverse("building-event-list"),
            self.payload(status="scheduled"),
            format="json",
        )

        response = self.client.get(
            reverse("building-event-list"),
            {"event_type": "move", "status": "completed"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["event_type"], "move")

    def test_invalid_operation_filters_return_400(self):
        invalid_id = self.client.get(reverse("building-event-list"), {"unit": "0"})
        invalid_status = self.client.get(
            reverse("building-event-list"), {"status": "unknown"}
        )

        self.assertEqual(invalid_id.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(invalid_status.status_code, status.HTTP_400_BAD_REQUEST)
