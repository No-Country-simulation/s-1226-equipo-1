from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from maintenance.models import MaintenanceTicket
from operations.models import BuildingEvent
from packages.models import Package
from structure.models import Building, Unit, Zone


class DashboardSummaryTests(APITestCase):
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
        cls.admin = User.objects.create_user(
            username="admin", email="admin@example.com", role=User.Role.ADMIN
        )
        cls.admin.buildings.add(cls.building)
        cls.security = User.objects.create_user(
            username="security", email="security@example.com", role=User.Role.SECURITY
        )
        cls.security.buildings.add(cls.building)
        cls.resident = User.objects.create_user(
            username="resident", email="resident@example.com", role=User.Role.RESIDENT
        )
        cls.resident.units.add(cls.unit)
        cls.technician = User.objects.create_user(
            username="tech", email="tech@example.com", role=User.Role.MAINTENANCE
        )
        cls.technician.buildings.add(cls.other_building)
        cls.outside_resident = User.objects.create_user(
            username="other-resident",
            email="other-resident@example.com",
            role=User.Role.RESIDENT,
        )
        cls.outside_resident.units.add(cls.other_unit)

        cls.pending_package = Package.objects.create(
            carrier="DHL",
            building=cls.building,
            unit=cls.unit,
            recipient=cls.resident,
            received_by=cls.security,
        )
        Package.objects.create(
            carrier="UPS",
            building=cls.other_building,
            unit=cls.other_unit,
            recipient=cls.outside_resident,
            received_by=cls.security,
        )
        cls.common_area_request = BuildingEvent.objects.create(
            event_type=BuildingEvent.EventType.COMMON_AREA,
            common_area_name="Salón",
            building=cls.building,
            unit=cls.unit,
            starts_at=timezone.now() + timedelta(days=2),
            ends_at=timezone.now() + timedelta(days=2, hours=2),
            created_by=cls.resident,
        )
        cls.move = BuildingEvent.objects.create(
            event_type=BuildingEvent.EventType.MOVE,
            building=cls.building,
            unit=cls.unit,
            starts_at=timezone.now() + timedelta(days=3),
            ends_at=timezone.now() + timedelta(days=3, hours=2),
            status=BuildingEvent.Status.SCHEDULED,
            created_by=cls.security,
        )
        cls.ticket = MaintenanceTicket.objects.create(
            title="Fuga",
            description="Agua",
            building=cls.building,
            unit=cls.unit,
            created_by=cls.resident,
        )
        cls.assigned_ticket = MaintenanceTicket.objects.create(
            title="Ascensor",
            description="Ruido",
            building=cls.other_building,
            location="Ascensor",
            created_by=cls.security,
            assigned_to=cls.technician,
            status=MaintenanceTicket.Status.IN_PROGRESS,
        )

    def get_dashboard(self, user=None):
        self.client.force_authenticate(user)
        return self.client.get(reverse("dashboard-summary"))

    def test_anonymous_user_gets_401(self):
        response = self.get_dashboard()

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_summary_is_scoped_to_assigned_buildings(self):
        response = self.get_dashboard(self.admin)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["initial_setup_required"])
        self.assertEqual(
            response.data["summary"],
            {
                "pending_packages": 1,
                "pending_common_area_requests": 1,
                "upcoming_moves": 1,
                "open_maintenance_tickets": 1,
            },
        )
        self.assertEqual(
            response.data["buildings"],
            [{"id": self.building.pk, "name": self.building.name}],
        )
        self.assertNotIn(
            self.other_building.pk,
            [item["building"]["id"] for item in response.data["recent_activity"]],
        )

    def test_security_receives_authorized_operations_summary(self):
        response = self.get_dashboard(self.security)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["initial_setup_required"])
        self.assertEqual(response.data["summary"]["upcoming_moves"], 1)

    def test_resident_receives_only_own_records_and_no_admin_move_count(self):
        response = self.get_dashboard(self.resident)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["initial_setup_required"])
        self.assertEqual(
            response.data["summary"],
            {
                "pending_packages": 1,
                "pending_common_area_requests": 1,
                "upcoming_moves": None,
                "open_maintenance_tickets": 1,
            },
        )
        self.assertEqual(len(response.data["buildings"]), 1)
        self.assertEqual(
            {item["type"] for item in response.data["recent_activity"]},
            {"package", "common_area", "maintenance_ticket"},
        )

    def test_maintenance_receives_only_assigned_ticket_information(self):
        response = self.get_dashboard(self.technician)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["initial_setup_required"])
        self.assertEqual(
            response.data["summary"],
            {
                "pending_packages": None,
                "pending_common_area_requests": None,
                "upcoming_moves": None,
                "open_maintenance_tickets": 1,
            },
        )
        self.assertEqual(
            response.data["buildings"],
            [{"id": self.other_building.pk, "name": self.other_building.name}],
        )
        self.assertEqual(
            [item["id"] for item in response.data["recent_activity"]],
            [self.assigned_ticket.pk],
        )

    def test_empty_dashboard_returns_zero_counts_and_empty_lists(self):
        user = User.objects.create_user(
            username="empty-admin", email="empty@example.com", role=User.Role.ADMIN
        )
        response = self.get_dashboard(user)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["initial_setup_required"])
        self.assertEqual(response.data["buildings"], [])
        self.assertEqual(response.data["recent_activity"], [])
        self.assertEqual(response.data["summary"]["pending_packages"], 0)


class DashboardInitialSetupStateTests(APITestCase):
    def test_admin_is_told_when_no_buildings_exist(self):
        admin = User.objects.create_user(
            username="first-admin", email="first@example.com", role=User.Role.ADMIN
        )
        self.client.force_authenticate(admin)

        response = self.client.get(reverse("dashboard-summary"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["initial_setup_required"])

    def test_non_admin_is_not_told_to_run_initial_setup(self):
        user = User.objects.create_user(
            username="first-resident",
            email="first-resident@example.com",
            role=User.Role.RESIDENT,
        )
        self.client.force_authenticate(user)

        response = self.client.get(reverse("dashboard-summary"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["initial_setup_required"])
