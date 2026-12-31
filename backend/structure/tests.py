from unittest.mock import patch

from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APIRequestFactory, APITestCase

from accounts.models import User
from accounts.permissions import ROLE_PERMISSIONS, Permission

from .models import Building, Unit, UnitResident, Zone
from .views import (
    BuildingDetailView,
    BuildingListView,
    UnitDetailView,
    UnitListView,
)


class ZoneEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=cls.zone
        )
        cls.admin = User.objects.create_user(
            username="zone-admin", role=User.Role.ADMIN
        )
        cls.admin.buildings.add(cls.building)

    def setUp(self):
        self.client.force_authenticate(user=self.admin)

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

    def test_delete_returns_404_for_a_zone_without_buildings(self):
        empty_zone = Zone.objects.create(name="Empty")

        response = self.client.delete(self.detail_url(empty_zone.pk))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Zone.objects.filter(pk=empty_zone.pk).exists())

    def test_delete_returns_409_for_a_zone_with_buildings(self):
        # ADR 0001: a zone that still has buildings cannot be deleted.
        response = self.client.delete(self.detail_url(self.zone.pk))

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            response.json(), {"detail": "Cannot delete a zone that has buildings."}
        )
        self.assertTrue(Zone.objects.filter(pk=self.zone.pk).exists())
        self.assertTrue(Building.objects.filter(pk=self.building.pk).exists())

    def test_delete_returns_404_for_a_missing_zone(self):
        response = self.client.delete(self.detail_url(999))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ZonePermissionTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.north = Zone.objects.create(name="North")
        cls.south = Zone.objects.create(name="South")
        cls.tower_n1 = Building.objects.create(
            name="Tower N1", address="Main St 1", floors=5, zone=cls.north
        )
        cls.tower_n2 = Building.objects.create(
            name="Tower N2", address="Main St 2", floors=5, zone=cls.north
        )
        cls.tower_s = Building.objects.create(
            name="Tower S", address="Side St 1", floors=3, zone=cls.south
        )
        cls.admin = User.objects.create_user(
            username="zone-perm-admin",
            email="zone-perm-admin@example.com",
            role=User.Role.ADMIN,
        )
        cls.admin.buildings.add(cls.tower_n1, cls.tower_n2)
        cls.other_admin = User.objects.create_user(
            username="zone-perm-other",
            email="zone-perm-other@example.com",
            role=User.Role.ADMIN,
        )
        cls.other_admin.buildings.add(cls.tower_s)
        cls.resident = User.objects.create_user(
            username="zone-perm-resident",
            email="zone-perm-resident@example.com",
            role=User.Role.RESIDENT,
        )
        cls.resident.buildings.add(cls.tower_n1)
        cls.technical = User.objects.create_superuser(
            username="zone-perm-technical",
            email="tech@example.com",
            password="x",
            role=User.Role.ADMIN,
        )

    def detail_url(self, pk):
        return reverse("zone-detail", kwargs={"pk": pk})

    def test_anonymous_gets_401_on_every_method(self):
        requests = [
            lambda: self.client.get(reverse("zone-list")),
            lambda: self.client.post(
                reverse("zone-list"), {"name": "X"}, format="json"
            ),
            lambda: self.client.get(self.detail_url(self.north.pk)),
            lambda: self.client.patch(
                self.detail_url(self.north.pk), {"name": "X"}, format="json"
            ),
            lambda: self.client.delete(self.detail_url(self.north.pk)),
        ]
        for request in requests:
            self.assertEqual(request().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Zone.objects.count(), 2)

    def test_authenticated_user_without_view_permission_cannot_list(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.get(reverse("zone-list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authenticated_user_without_view_permission_cannot_retrieve(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.get(self.detail_url(self.north.pk))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_without_manage_permission_cannot_create_edit_or_delete(self):
        self.client.force_authenticate(user=self.resident)

        created = self.client.post(reverse("zone-list"), {"name": "X"}, format="json")
        edited = self.client.patch(
            self.detail_url(self.north.pk), {"name": "X"}, format="json"
        )
        deleted = self.client.delete(self.detail_url(self.north.pk))

        self.assertEqual(created.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(edited.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(deleted.status_code, status.HTTP_403_FORBIDDEN)
        self.north.refresh_from_db()
        self.assertEqual(self.north.name, "North")
        self.assertEqual(Zone.objects.count(), 2)

    def test_superuser_only_lists_zones_in_scope(self):
        # Being a superuser does not bypass the buildings__users scope.
        self.client.force_authenticate(user=self.technical)

        response = self.client.get(reverse("zone-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), [])

    def test_admin_lists_only_zones_in_scope_without_duplicates(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("zone-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.json()], [self.north.pk])

    def test_admin_gets_404_for_zone_out_of_scope(self):
        self.client.force_authenticate(user=self.admin)

        self.assertEqual(
            self.client.get(self.detail_url(self.south.pk)).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(
                self.detail_url(self.south.pk), {"name": "X"}, format="json"
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(self.detail_url(self.south.pk)).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.south.refresh_from_db()
        self.assertEqual(self.south.name, "South")

    def test_admin_can_edit_zone_in_scope(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.north.pk), {"name": "Center"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.north.refresh_from_db()
        self.assertEqual(self.north.name, "Center")

    def test_admin_can_create_zone(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("zone-list"), {"name": "East"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Zone.objects.filter(name="East").exists())

    def test_zone_created_without_buildings_is_outside_its_creator_scope(self):
        self.client.force_authenticate(user=self.admin)
        created = self.client.post(
            reverse("zone-list"), {"name": "East"}, format="json"
        )
        new_pk = created.json()["id"]

        self.assertEqual(
            self.client.get(self.detail_url(new_pk)).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_read_and_write_permissions_are_checked_separately(self):
        read_only = frozenset({Permission.VIEW_ZONES})
        self.client.force_authenticate(user=self.resident)

        with patch.dict(ROLE_PERMISSIONS, {User.Role.RESIDENT: read_only}):
            read = self.client.get(reverse("zone-list"))
            write = self.client.post(reverse("zone-list"), {"name": "X"}, format="json")
            read_detail = self.client.get(self.detail_url(self.north.pk))
            write_detail = self.client.patch(
                self.detail_url(self.north.pk), {"name": "X"}, format="json"
            )

        self.assertEqual(read.status_code, status.HTTP_200_OK)
        self.assertEqual(write.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(read_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(write_detail.status_code, status.HTTP_403_FORBIDDEN)


class BuildingEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=cls.zone
        )
        cls.admin = User.objects.create_user(
            username="building-admin",
            email="building-admin@example.com",
            role=User.Role.ADMIN,
        )
        cls.admin.buildings.add(cls.building)

    def setUp(self):
        self.client.force_authenticate(user=self.admin)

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

    def test_list_returns_the_assigned_building(self):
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

    def test_delete_returns_409_for_a_building_with_units(self):
        unit = Unit.objects.create(name="101", building=self.building)

        response = self.client.delete(self.detail_url(self.building.pk))

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            response.json(), {"detail": "Cannot delete a building that has units."}
        )
        self.assertTrue(Building.objects.filter(pk=self.building.pk).exists())
        self.assertTrue(Unit.objects.filter(pk=unit.pk).exists())


class BuildingListPermissionTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.tower_a = Building.objects.create(
            name="Tower A", address="Main St 1", floors=5, zone=cls.zone
        )
        cls.tower_b = Building.objects.create(
            name="Tower B", address="Main St 2", floors=8, zone=cls.zone
        )
        cls.admin = User.objects.create_user(
            username="list-admin",
            email="list-admin@example.com",
            role=User.Role.ADMIN,
        )
        cls.admin.buildings.add(cls.tower_a)
        cls.resident = User.objects.create_user(
            username="list-resident",
            email="list-resident@example.com",
            role=User.Role.RESIDENT,
        )
        cls.resident.buildings.add(cls.tower_a)

    def valid_payload(self):
        return {
            "name": "Annex",
            "address": "Main St 3",
            "floors": 3,
            "zone": self.zone.pk,
        }

    def test_anonymous_cannot_list_buildings(self):
        response = self.client.get(reverse("building-list"))

        # Unauthenticated (no Bearer token): JWTAuthentication advertises
        # WWW-Authenticate, so DRF answers 401 instead of 403.
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_resident_without_permission_cannot_list_buildings(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.get(reverse("building-list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_lists_only_assigned_buildings(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("building-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.json()], [self.tower_a.pk])

    def test_admin_can_create_a_building(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("building-list"), self.valid_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Building.objects.filter(name="Annex").exists())

    def test_admin_is_assigned_to_building_they_create(self):
        self.client.force_authenticate(user=self.admin)

        self.client.post(reverse("building-list"), self.valid_payload(), format="json")

        created = Building.objects.get(name="Annex")
        self.assertIn(self.admin, created.users.all())
        self.assertIn(created, self.admin.buildings.all())

    def test_resident_cannot_create_a_building(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.post(
            reverse("building-list"), self.valid_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Building.objects.count(), 2)

    def test_get_permissions_asks_view_permission_for_safe_methods(self):
        view = BuildingListView()
        view.request = APIRequestFactory().get("/")

        permission = view.get_permissions()[0]

        self.assertEqual(permission.required_permission, Permission.VIEW_BUILDINGS)

    def test_get_permissions_asks_manage_permission_for_writes(self):
        view = BuildingListView()
        view.request = APIRequestFactory().post("/", {}, format="json")

        permission = view.get_permissions()[0]

        self.assertEqual(permission.required_permission, Permission.MANAGE_BUILDINGS)


class BuildingDetailPermissionTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.tower_a = Building.objects.create(
            name="Tower A", address="Main St 1", floors=5, zone=cls.zone
        )
        cls.tower_b = Building.objects.create(
            name="Tower B", address="Main St 2", floors=8, zone=cls.zone
        )
        cls.admin = User.objects.create_user(
            username="detail-admin",
            email="detail-admin@example.com",
            role=User.Role.ADMIN,
        )
        cls.admin.buildings.add(cls.tower_a)
        cls.resident = User.objects.create_user(
            username="detail-resident",
            email="detail-resident@example.com",
            role=User.Role.RESIDENT,
        )
        cls.resident.buildings.add(cls.tower_a)

    def detail_url(self, pk):
        return reverse("building-detail", kwargs={"pk": pk})

    def test_admin_can_retrieve_assigned_building(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.detail_url(self.tower_a.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["id"], self.tower_a.pk)

    def test_admin_gets_404_for_unassigned_building(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.detail_url(self.tower_b.pk))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_resident_without_permission_cannot_retrieve(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.get(self.detail_url(self.tower_a.pk))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_cannot_retrieve(self):
        response = self.client.get(self.detail_url(self.tower_a.pk))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_resident_without_permission_cannot_patch(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.patch(
            self.detail_url(self.tower_a.pk), {"floors": 9}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.tower_a.refresh_from_db()
        self.assertEqual(self.tower_a.floors, 5)

    def test_admin_can_patch_assigned_building(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.tower_a.pk), {"floors": 9}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.tower_a.refresh_from_db()
        self.assertEqual(self.tower_a.floors, 9)

    def test_delete_with_units_returns_409(self):
        Unit.objects.create(name="101", building=self.tower_a)
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(self.detail_url(self.tower_a.pk))

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            response.json(), {"detail": "Cannot delete a building that has units."}
        )
        self.assertTrue(Building.objects.filter(pk=self.tower_a.pk).exists())

    def test_get_permissions_asks_view_permission_for_safe_methods(self):
        view = BuildingDetailView()
        view.request = APIRequestFactory().get("/")

        permission = view.get_permissions()[0]

        self.assertEqual(permission.required_permission, Permission.VIEW_BUILDINGS)

    def test_get_permissions_asks_manage_permission_for_writes(self):
        view = BuildingDetailView()
        view.request = APIRequestFactory().patch("/", {}, format="json")

        permission = view.get_permissions()[0]

        self.assertEqual(permission.required_permission, Permission.MANAGE_BUILDINGS)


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


class UnitEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.building = Building.objects.create(
            name="Tower", address="Main St 1", floors=5, zone=cls.zone
        )
        cls.unit = Unit.objects.create(name="101", building=cls.building)
        cls.other_building = Building.objects.create(
            name="Other Tower", address="Main St 2", floors=3, zone=cls.zone
        )
        cls.other_unit = Unit.objects.create(name="201", building=cls.other_building)
        cls.admin = User.objects.create_user(
            username="unit-admin",
            email="unit-admin@example.com",
            role=User.Role.ADMIN,
        )
        cls.admin.buildings.add(cls.building)

    def setUp(self):
        self.client.force_authenticate(user=self.admin)

    def detail_url(self, pk):
        return reverse("unit-detail", kwargs={"pk": pk})

    def valid_payload(self, **overrides):
        payload = {"name": "102", "building": self.building.pk}
        payload.update(overrides)
        return payload

    def test_list_returns_only_units_of_assigned_buildings(self):
        response = self.client.get(reverse("unit-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            [{"id": self.unit.pk, "name": "101", "building": self.building.pk}],
        )

    def test_create_saves_the_unit_in_its_building(self):
        response = self.client.post(
            reverse("unit-list"), self.valid_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Unit.objects.get(pk=response.json()["id"])
        self.assertEqual(created.name, "102")
        self.assertEqual(created.building, self.building)

    def test_create_rejects_a_missing_building(self):
        response = self.client.post(
            reverse("unit-list"), self.valid_payload(building=999), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("building", response.json())
        self.assertEqual(Unit.objects.count(), 2)

    def test_retrieve_returns_the_unit(self):
        response = self.client.get(self.detail_url(self.unit.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["name"], "101")
        self.assertEqual(response.json()["building"], self.building.pk)

    def test_retrieve_returns_404_for_a_missing_unit(self):
        response = self.client.get(self.detail_url(999))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_updates_only_the_sent_fields(self):
        response = self.client.patch(
            self.detail_url(self.unit.pk), {"name": "103"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.unit.refresh_from_db()
        self.assertEqual(self.unit.name, "103")
        self.assertEqual(self.unit.building, self.building)

    def test_delete_removes_the_unit(self):
        response = self.client.delete(self.detail_url(self.unit.pk))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Unit.objects.filter(pk=self.unit.pk).exists())


class UnitPermissionTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zone = Zone.objects.create(name="North")
        cls.tower_a = Building.objects.create(
            name="Tower A", address="Main St 1", floors=5, zone=cls.zone
        )
        cls.tower_b = Building.objects.create(
            name="Tower B", address="Main St 2", floors=8, zone=cls.zone
        )
        cls.unit_a = Unit.objects.create(name="101", building=cls.tower_a)
        cls.unit_b = Unit.objects.create(name="102", building=cls.tower_a)
        cls.unit_other = Unit.objects.create(name="201", building=cls.tower_b)
        cls.admin = User.objects.create_user(
            username="unit-perm-admin",
            email="unit-perm-admin@example.com",
            role=User.Role.ADMIN,
        )
        cls.admin.buildings.add(cls.tower_a)
        cls.resident = User.objects.create_user(
            username="unit-perm-resident",
            email="unit-perm-resident@example.com",
            role=User.Role.RESIDENT,
        )
        cls.resident.buildings.add(cls.tower_a)
        cls.resident.units.add(cls.unit_a)
        cls.security = User.objects.create_user(
            username="unit-perm-security",
            email="unit-perm-security@example.com",
            role=User.Role.SECURITY,
        )

    def detail_url(self, pk):
        return reverse("unit-detail", kwargs={"pk": pk})

    def valid_payload(self, **overrides):
        payload = {"name": "103", "building": self.tower_a.pk}
        payload.update(overrides)
        return payload

    def test_anonymous_cannot_list_units(self):
        response = self.client.get(reverse("unit-list"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_anonymous_cannot_create_units(self):
        response = self.client.post(
            reverse("unit-list"), self.valid_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_without_view_units_cannot_list_units(self):
        self.client.force_authenticate(user=self.security)

        response = self.client.get(reverse("unit-list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_without_view_units_cannot_retrieve_a_unit(self):
        self.client.force_authenticate(user=self.security)

        response = self.client.get(self.detail_url(self.unit_a.pk))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_lists_only_units_of_assigned_buildings(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("unit-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item["id"] for item in response.json()],
            [self.unit_a.pk, self.unit_b.pk],
        )

    def test_admin_gets_404_for_a_unit_outside_their_buildings(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.detail_url(self.unit_other.pk))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_cannot_create_a_unit_in_an_unassigned_building(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("unit-list"),
            self.valid_payload(building=self.tower_b.pk),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Unit.objects.count(), 3)

    def test_admin_cannot_move_a_unit_to_an_unassigned_building(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.unit_a.pk),
            {"building": self.tower_b.pk},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.unit_a.refresh_from_db()
        self.assertEqual(self.unit_a.building, self.tower_a)

    def test_resident_lists_only_assigned_units(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.get(reverse("unit-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.json()], [self.unit_a.pk])

    def test_active_owner_relationship_grants_unit_access_but_inactive_does_not(self):
        UnitResident.objects.filter(user=self.resident, unit=self.unit_a).update(
            relationship_type=UnitResident.RelationshipType.OWNER
        )
        UnitResident.objects.create(
            user=self.resident,
            unit=self.unit_b,
            relationship_type=UnitResident.RelationshipType.RESIDENT,
            is_active=False,
        )
        self.client.force_authenticate(user=self.resident)

        listing = self.client.get(reverse("unit-list"))
        inactive_detail = self.client.get(self.detail_url(self.unit_b.pk))

        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in listing.json()], [self.unit_a.pk])
        self.assertEqual(inactive_detail.status_code, status.HTTP_404_NOT_FOUND)

    def test_resident_retrieves_an_assigned_unit(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.get(self.detail_url(self.unit_a.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["name"], "101")

    def test_resident_gets_404_for_an_unassigned_unit_in_their_building(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.get(self.detail_url(self.unit_b.pk))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_resident_cannot_create_units(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.post(
            reverse("unit-list"), self.valid_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Unit.objects.count(), 3)

    def test_resident_cannot_edit_an_assigned_unit(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.patch(
            self.detail_url(self.unit_a.pk), {"name": "X"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_resident_cannot_delete_an_assigned_unit(self):
        self.client.force_authenticate(user=self.resident)

        response = self.client.delete(self.detail_url(self.unit_a.pk))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_get_permissions_asks_view_permission_for_safe_methods(self):
        view = UnitListView()
        view.request = APIRequestFactory().get("/")

        permission = view.get_permissions()[0]

        self.assertEqual(permission.required_permission, Permission.VIEW_UNITS)

    def test_get_permissions_asks_manage_permission_for_writes(self):
        view = UnitDetailView()
        view.request = APIRequestFactory().patch("/", {}, format="json")

        permission = view.get_permissions()[0]

        self.assertEqual(permission.required_permission, Permission.MANAGE_UNITS)


class UnitSchemaTests(APITestCase):
    """The API docs are generated without a logged-in user."""

    @classmethod
    def setUpTestData(cls):
        cls.schema = (
            APIClient().get(reverse("schema"), HTTP_ACCEPT="application/json").json()
        )

    def test_schema_describes_the_unit_fields(self):
        self.assertIn("Unit", self.schema["components"]["schemas"])
        self.assertEqual(
            set(self.schema["components"]["schemas"]["Unit"]["properties"]),
            {"id", "name", "building"},
        )

    def test_schema_describes_the_unit_list_as_an_array(self):
        operation = self.schema["paths"][reverse("unit-list")]["get"]

        content = operation["responses"]["200"].get("content")
        self.assertIsNotNone(content)
        self.assertEqual(content["application/json"]["schema"]["type"], "array")

    def test_schema_describes_the_body_to_create_a_unit(self):
        operation = self.schema["paths"][reverse("unit-list")]["post"]

        self.assertIn("requestBody", operation)
        self.assertEqual(
            operation["requestBody"]["content"]["application/json"]["schema"],
            {"$ref": "#/components/schemas/UnitRequest"},
        )
