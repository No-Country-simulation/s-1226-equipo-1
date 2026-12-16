from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Building, Unit, Zone


class ZoneEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")

    def detail_url(self, pk):
        return reverse("zone-detail", kwargs={"pk": pk})

    def test_list_returns_all_zones(self):
        response = self.client.get(reverse("zone-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), [{"id": self.zone.pk, "name": "North"}])

    def test_create_saves_the_zone(self):
        response = self.client.post(
            reverse("zone-list"), {"name": "South"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()["name"], "South")
        self.assertTrue(Zone.objects.filter(name="South").exists())

    def test_create_rejects_a_blank_name(self):
        response = self.client.post(reverse("zone-list"), {"name": ""}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.json())
        self.assertEqual(Zone.objects.count(), 1)

    def test_create_rejects_a_name_longer_than_100_characters(self):
        response = self.client.post(
            reverse("zone-list"), {"name": "a" * 101}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.json())
        self.assertEqual(Zone.objects.count(), 1)

    def test_retrieve_returns_the_zone(self):
        response = self.client.get(self.detail_url(self.zone.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"id": self.zone.pk, "name": "North"})

    def test_retrieve_returns_404_for_a_missing_zone(self):
        response = self.client.get(self.detail_url(999))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_put_replaces_the_zone(self):
        response = self.client.put(
            self.detail_url(self.zone.pk), {"name": "Center"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.name, "Center")

    def test_patch_updates_only_the_sent_fields(self):
        response = self.client.patch(
            self.detail_url(self.zone.pk), {"name": "East"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.name, "East")

    def test_delete_removes_a_zone_without_buildings(self):
        response = self.client.delete(self.detail_url(self.zone.pk))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Zone.objects.filter(pk=self.zone.pk).exists())

    def test_delete_returns_409_for_a_zone_with_buildings(self):
        # ADR 0001: a zone that still has buildings cannot be deleted.
        building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=self.zone
        )

        response = self.client.delete(self.detail_url(self.zone.pk))

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            response.json(), {"detail": "Cannot delete a zone that has buildings."}
        )
        self.assertTrue(Zone.objects.filter(pk=self.zone.pk).exists())
        self.assertTrue(Building.objects.filter(pk=building.pk).exists())

    def test_delete_returns_404_for_a_missing_zone(self):
        response = self.client.delete(self.detail_url(999))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class BuildingEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=cls.zone
        )

    def detail_url(self, pk):
        return reverse("building-detail", kwargs={"pk": pk})

    def valid_payload(self, **overrides):
        payload = {
            "name": "Annex",
            "address": "Main St 2",
            "floors": 3,
            "zone": self.zone.pk,
        }
        payload.update(overrides)
        return payload

    def test_list_returns_all_buildings(self):
        response = self.client.get(reverse("building-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            [
                {
                    "id": self.building.pk,
                    "name": "Tower",
                    "address": "Main St 1",
                    "floors": 5,
                    "zone": self.zone.pk,
                }
            ],
        )

    def test_create_saves_the_building_in_its_zone(self):
        response = self.client.post(
            reverse("building-list"), self.valid_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Building.objects.get(pk=response.json()["id"])
        self.assertEqual(created.name, "Annex")
        self.assertEqual(created.zone, self.zone)

    def test_create_rejects_negative_floors(self):
        response = self.client.post(
            reverse("building-list"), self.valid_payload(floors=-1), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("floors", response.json())
        self.assertEqual(Building.objects.count(), 1)

    def test_create_rejects_a_missing_zone(self):
        response = self.client.post(
            reverse("building-list"), self.valid_payload(zone=999), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("zone", response.json())
        self.assertEqual(Building.objects.count(), 1)

    def test_retrieve_returns_404_for_a_missing_building(self):
        response = self.client.get(self.detail_url(999))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_updates_only_the_sent_fields(self):
        response = self.client.patch(
            self.detail_url(self.building.pk), {"floors": 8}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.building.refresh_from_db()
        self.assertEqual(self.building.floors, 8)
        self.assertEqual(self.building.name, "Tower")

    def test_delete_removes_the_building(self):
        response = self.client.delete(self.detail_url(self.building.pk))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Building.objects.filter(pk=self.building.pk).exists())


class UnitModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=cls.zone
        )
        cls.unit = Unit.objects.create(name="101", building=cls.building)

    def test_unit_belongs_to_its_building(self):
        self.assertEqual(self.unit.building, self.building)
        self.assertEqual(list(self.building.units.all()), [self.unit])

    def test_building_with_units_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.building.delete()
        self.assertTrue(Building.objects.filter(pk=self.building.pk).exists())
