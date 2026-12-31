from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from structure.models import Building, Unit, UnitResident, Zone

from .models import Package


class PackageEndpointTests(APITestCase):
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
        cls.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            role=User.Role.ADMIN,
        )
        cls.admin.buildings.add(cls.building)
        cls.resident = User.objects.create_user(
            username="resident",
            email="resident@example.com",
            first_name="Riley",
            last_name="Resident",
            role=User.Role.RESIDENT,
        )
        cls.resident.units.add(cls.unit)
        cls.other_resident = User.objects.create_user(
            username="other-resident",
            email="other-resident@example.com",
            role=User.Role.RESIDENT,
        )
        cls.other_resident.units.add(cls.other_unit)

    def setUp(self):
        self.client.force_authenticate(self.security)

    def package_payload(self, **overrides):
        payload = {
            "carrier": "DHL Express",
            "tracking_reference": "DHL-5501",
            "description": "Sobre",
            "building": self.building.pk,
            "unit": self.unit.pk,
            "recipient": self.resident.pk,
        }
        payload.update(overrides)
        return payload

    def create_package(self, **overrides):
        return self.client.post(
            reverse("package-list"), self.package_payload(**overrides), format="json"
        )

    def deliver_package(self, package_id):
        return self.client.post(
            reverse("package-deliver", kwargs={"pk": package_id}), {}, format="json"
        )

    def test_anonymous_users_cannot_access_package_endpoints(self):
        self.client.force_authenticate(user=None)
        endpoints = [
            ("get", reverse("package-list")),
            ("post", reverse("package-list")),
            ("get", reverse("package-detail", kwargs={"pk": 1})),
            ("patch", reverse("package-detail", kwargs={"pk": 1})),
            ("post", reverse("package-deliver", kwargs={"pk": 1})),
        ]
        for method, url in endpoints:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url, {}, format="json")
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_security_can_register_package_and_backend_records_receiver_and_time(self):
        response = self.create_package()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        package = Package.objects.get(pk=response.data["id"])
        self.assertEqual(package.received_by, self.security)
        self.assertLessEqual(package.received_at, timezone.now())
        self.assertEqual(package.status, "pending")
        self.assertEqual(response.data["recipient_email"], self.resident.email)

    def test_staff_cannot_register_package_outside_assigned_building(self):
        response = self.create_package(building=self.other_building.pk)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Package.objects.count(), 0)

    def test_package_unit_must_belong_to_selected_building(self):
        response = self.create_package(unit=self.other_unit.pk)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Package.objects.count(), 0)

    def test_recipient_must_be_a_resident_assigned_to_the_unit(self):
        unassigned = User.objects.create_user(
            username="unassigned",
            email="unassigned@example.com",
            role=User.Role.RESIDENT,
        )
        response = self.create_package(recipient=unassigned.pk)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("recipient", response.data)

    def test_inactive_unit_relationship_cannot_receive_a_package(self):
        UnitResident.objects.filter(user=self.resident, unit=self.unit).update(
            is_active=False
        )
        self.client.force_authenticate(user=self.security)

        response = self.create_package()

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Package.objects.count(), 0)

    def test_recipient_must_have_resident_role(self):
        response = self.create_package(recipient=self.admin.pk)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Package.objects.count(), 0)

    def test_list_search_filter_and_pending_history(self):
        pending_response = self.create_package()
        pending_id = pending_response.data["id"]
        delivered_response = self.create_package(
            carrier="Amazon MX", tracking_reference="AMZ-9482", description="Caja"
        )
        self.deliver_package(delivered_response.data["id"])

        pending = self.client.get(reverse("package-list"), {"status": "pending"})
        history = self.client.get(reverse("package-list"), {"status": "delivered"})
        search = self.client.get(
            reverse("package-list"), {"search": "Riley", "status": "pending"}
        )

        self.assertEqual(pending.status_code, status.HTTP_200_OK)
        self.assertEqual(pending.data["count"], 1)
        self.assertEqual(pending.data["results"][0]["id"], pending_id)
        self.assertEqual(history.data["count"], 1)
        self.assertEqual(search.data["count"], 1)

    def test_building_scope_is_enforced_for_staff_and_residents_only_see_their_own(
        self,
    ):
        own_package = self.create_package().data
        outsider_package = Package.objects.create(
            carrier="Other carrier",
            building=self.other_building,
            unit=self.other_unit,
            recipient=self.other_resident,
            received_by=self.other_security,
        )

        staff_list = self.client.get(reverse("package-list"))
        self.assertEqual(staff_list.data["count"], 1)
        self.assertEqual(staff_list.data["results"][0]["id"], own_package["id"])
        inaccessible = self.client.get(
            reverse("package-detail", kwargs={"pk": outsider_package.pk})
        )
        self.assertEqual(inaccessible.status_code, status.HTTP_404_NOT_FOUND)

        self.client.force_authenticate(self.resident)
        resident_list = self.client.get(reverse("package-list"))
        self.assertEqual(resident_list.data["count"], 1)
        self.assertEqual(resident_list.data["results"][0]["id"], own_package["id"])
        self.assertEqual(self.create_package().status_code, status.HTTP_403_FORBIDDEN)

    def test_delivery_records_actor_and_time_and_cannot_be_repeated(self):
        package_id = self.create_package().data["id"]

        response = self.deliver_package(package_id)
        second_response = self.deliver_package(package_id)

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        package = Package.objects.get(pk=package_id)
        self.assertEqual(package.delivered_by, self.security)
        self.assertLessEqual(package.delivered_at, timezone.now())
        self.assertEqual(response.data["status"], "delivered")
        self.assertEqual(second_response.status_code, status.HTTP_409_CONFLICT)

    def test_only_carrier_reference_and_description_can_be_updated_before_delivery(
        self,
    ):
        package_id = self.create_package().data["id"]
        url = reverse("package-detail", kwargs={"pk": package_id})

        response = self.client.patch(url, {"tracking_reference": "DHL-UPDATED"})
        forbidden_fields = self.client.patch(url, {"recipient": self.other_resident.pk})

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["tracking_reference"], "DHL-UPDATED")
        self.assertEqual(forbidden_fields.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delivered_package_cannot_be_updated(self):
        package_id = self.create_package().data["id"]
        self.deliver_package(package_id)

        response = self.client.patch(
            reverse("package-detail", kwargs={"pk": package_id}),
            {"description": "Changed"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_status_is_rejected(self):
        response = self.client.get(reverse("package-list"), {"status": "lost"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_non_numeric_filter_is_rejected(self):
        response = self.client.get(reverse("package-list"), {"building": "tower"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_can_register_and_deliver_packages(self):
        self.client.force_authenticate(self.admin)
        response = self.create_package()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        delivered = self.deliver_package(response.data["id"])
        self.assertEqual(delivered.status_code, status.HTTP_200_OK, delivered.data)
