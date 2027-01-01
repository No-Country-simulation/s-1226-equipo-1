from threading import Barrier, Thread
from unittest import skipUnless

from django.db import close_old_connections, connection
from django.test import TransactionTestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from structure.models import Building, Zone


class InitialBuildingSetupTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="setup-admin",
            email="setup-admin@example.com",
            role=User.Role.ADMIN,
        )
        self.url = reverse("initial-building-setup")
        self.payload = {
            "zone_name": "Zona Norte",
            "building_name": "Torre Central",
            "address": "Av. Principal 123",
            "floors": 8,
        }
        self.client.force_authenticate(self.admin)

    def test_creates_first_building_and_assigns_authenticated_admin(self):
        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Zone.objects.count(), 1)
        self.assertEqual(Building.objects.count(), 1)
        building = Building.objects.get()
        self.assertEqual(building.zone.name, "Zona Norte")
        self.assertEqual(list(self.admin.buildings.all()), [building])
        self.assertEqual(response.data["building"]["id"], building.pk)

    def test_user_without_admin_role_is_rejected(self):
        resident = User.objects.create_user(
            username="setup-resident",
            email="setup-resident@example.com",
            role=User.Role.RESIDENT,
        )
        self.client.force_authenticate(resident)

        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Zone.objects.count(), 0)
        self.assertEqual(Building.objects.count(), 0)

    def test_second_creation_is_rejected_without_creating_partial_data(self):
        self.client.post(self.url, self.payload, format="json")
        self.payload["zone_name"] = "Otra zona"

        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Zone.objects.count(), 1)
        self.assertEqual(Building.objects.count(), 1)

    def test_invalid_building_data_does_not_create_zone(self):
        self.payload["floors"] = -1

        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Zone.objects.count(), 0)
        self.assertEqual(Building.objects.count(), 0)


@skipUnless(connection.vendor == "postgresql", "Concurrency lock requires PostgreSQL")
class InitialBuildingSetupConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def test_concurrent_requests_create_only_one_building(self):
        admin = User.objects.create_user(
            username="race-admin", email="race-admin@example.com", role=User.Role.ADMIN
        )
        barrier = Barrier(2)
        results = []
        payload = {
            "zone_name": "Zona concurrente",
            "building_name": "Edificio inicial",
            "address": "Calle 1",
            "floors": 2,
        }

        def submit():
            close_old_connections()
            client = APIClient()
            client.force_authenticate(admin)
            barrier.wait()
            response = client.post(
                reverse("initial-building-setup"), payload, format="json"
            )
            results.append(response.status_code)
            close_old_connections()

        threads = [Thread(target=submit) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)

        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertCountEqual(
            results, [status.HTTP_201_CREATED, status.HTTP_409_CONFLICT]
        )
        self.assertEqual(Building.objects.count(), 1)
        self.assertEqual(Zone.objects.count(), 1)
