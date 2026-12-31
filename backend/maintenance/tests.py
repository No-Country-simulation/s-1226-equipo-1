from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework import serializers, status
from rest_framework.fields import ImageField
from rest_framework.test import APITestCase

from accounts.models import User
from structure.models import Building, Unit, UnitResident, Zone

from .models import MaintenanceTicket, TicketHistory
from .validators import validate_maintenance_photo


class MaintenancePhotoValidationTests(SimpleTestCase):
    @staticmethod
    def image_file(image_format):
        content = BytesIO()
        Image.new("RGB", (2, 2), color="red").save(content, format=image_format)
        return SimpleUploadedFile(
            f"test.{image_format.lower()}", content.getvalue(), content_type="image/*"
        )

    def test_jpeg_png_and_webp_are_allowed(self):
        field = ImageField(validators=[validate_maintenance_photo])

        for image_format in ("JPEG", "PNG", "WEBP"):
            with self.subTest(image_format=image_format):
                field.run_validation(self.image_file(image_format))

    @override_settings(MAINTENANCE_PHOTO_ALLOWED_FORMATS=("JPEG", "PNG", "WEBP"))
    def test_other_decodable_image_format_is_rejected(self):
        field = ImageField(validators=[validate_maintenance_photo])

        with self.assertRaises(serializers.ValidationError):
            field.run_validation(self.image_file("BMP"))

    @override_settings(MAINTENANCE_PHOTO_MAX_SIZE_BYTES=10)
    def test_file_larger_than_configured_limit_is_rejected(self):
        field = ImageField(validators=[validate_maintenance_photo])

        with self.assertRaises(serializers.ValidationError):
            field.run_validation(self.image_file("PNG"))


class MaintenanceTicketEndpointTests(APITestCase):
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
            username="admin",
            email="admin@example.com",
            role=User.Role.ADMIN,
            first_name="Ari",
            last_name="Admin",
        )
        cls.admin.buildings.add(cls.building)
        cls.security = User.objects.create_user(
            username="security",
            email="security@example.com",
            role=User.Role.SECURITY,
        )
        cls.security.buildings.add(cls.building)
        cls.resident = User.objects.create_user(
            username="resident",
            email="resident@example.com",
            first_name="Riley",
            last_name="Resident",
            role=User.Role.RESIDENT,
        )
        cls.resident.units.add(cls.unit)
        cls.technician = User.objects.create_user(
            username="technician",
            email="technician@example.com",
            first_name="Terry",
            last_name="Tech",
            role=User.Role.MAINTENANCE,
        )
        cls.technician.buildings.add(cls.building)
        cls.outside_technician = User.objects.create_user(
            username="outside-tech",
            email="outside-tech@example.com",
            role=User.Role.MAINTENANCE,
        )
        cls.outside_technician.buildings.add(cls.other_building)

    def setUp(self):
        self.client.force_authenticate(self.resident)

    def payload(self, **overrides):
        values = {
            "title": "Fuga en pasillo",
            "description": "Hay agua saliendo debajo de la tubería.",
            "building": self.building.pk,
            "unit": self.unit.pk,
        }
        values.update(overrides)
        return values

    def create_ticket(self, **overrides):
        return self.client.post(
            reverse("ticket-list"), self.payload(**overrides), format="json"
        )

    def ticket_url(self, ticket_id):
        return reverse("ticket-detail", kwargs={"pk": ticket_id})

    def assign(self, ticket_id, payload):
        return self.client.post(
            reverse("ticket-assign", kwargs={"pk": ticket_id}),
            payload,
            format="json",
        )

    def close(self, ticket_id, payload):
        return self.client.post(
            reverse("ticket-close", kwargs={"pk": ticket_id}),
            payload,
            format="json",
        )

    def test_anonymous_users_cannot_list_or_create_tickets(self):
        self.client.force_authenticate(user=None)

        listed = self.client.get(reverse("ticket-list"))
        created = self.client.post(
            reverse("ticket-list"), self.payload(), format="json"
        )

        self.assertEqual(listed.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(created.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_resident_creates_open_ticket_for_assigned_unit(self):
        response = self.create_ticket()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        ticket = MaintenanceTicket.objects.get(pk=response.data["id"])
        self.assertEqual(ticket.status, MaintenanceTicket.Status.OPEN)
        self.assertEqual(ticket.created_by, self.resident)
        self.assertEqual(ticket.history.count(), 1)
        self.assertEqual(response.data["history"][0]["status_to"], "open")

    def test_resident_cannot_create_ticket_for_inactive_unit_relationship(self):
        UnitResident.objects.filter(user=self.resident, unit=self.unit).update(
            is_active=False
        )
        response = self.client.post(
            reverse("ticket-list"),
            {
                "title": "Fuga",
                "description": "Hay agua.",
                "building": self.building.pk,
                "unit": self.unit.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(MaintenanceTicket.objects.count(), 0)

    def test_security_can_create_ticket_for_common_area(self):
        self.client.force_authenticate(self.security)
        response = self.create_ticket(unit=None, location="Ascensor principal")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["location"], "Ascensor principal")

    def test_ticket_requires_exactly_one_location_and_matching_unit(self):
        no_location = self.create_ticket(unit=None, location="")
        both_locations = self.create_ticket(location="Pasillo")
        wrong_building = self.create_ticket(unit=self.other_unit.pk)

        self.assertEqual(no_location.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(both_locations.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(wrong_building.status_code, status.HTTP_400_BAD_REQUEST)

    def test_resident_cannot_create_ticket_outside_assigned_building(self):
        response = self.create_ticket(
            building=self.other_building.pk,
            unit=self.other_unit.pk,
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_assigns_internal_technician_and_starts_work(self):
        ticket_id = self.create_ticket().data["id"]
        self.client.force_authenticate(self.admin)

        response = self.assign(ticket_id, {"assigned_to": self.technician.pk})

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        ticket = MaintenanceTicket.objects.get(pk=ticket_id)
        self.assertEqual(ticket.status, MaintenanceTicket.Status.IN_PROGRESS)
        self.assertEqual(ticket.assigned_to, self.technician)
        self.assertEqual(ticket.assignee_name, "Terry Tech")

    def test_admin_can_assign_external_provider_without_creating_account(self):
        ticket_id = self.create_ticket().data["id"]
        self.client.force_authenticate(self.admin)

        response = self.assign(ticket_id, {"assignee_name": "Servicios Norte S.A."})

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIsNone(MaintenanceTicket.objects.get(pk=ticket_id).assigned_to)
        self.assertEqual(response.data["assignee_name"], "Servicios Norte S.A.")
        self.assertFalse(
            User.objects.filter(email__iexact="servicios norte s.a.").exists()
        )

    def test_assignment_requires_exactly_one_assignee_in_building_scope(self):
        ticket_id = self.create_ticket().data["id"]
        self.client.force_authenticate(self.admin)

        missing = self.assign(ticket_id, {})
        both = self.assign(
            ticket_id,
            {
                "assigned_to": self.technician.pk,
                "assignee_name": "Provider",
            },
        )
        outside = self.assign(ticket_id, {"assigned_to": self.outside_technician.pk})

        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(both.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(outside.status_code, status.HTTP_400_BAD_REQUEST)

    def test_security_and_resident_cannot_assign_tickets(self):
        ticket_id = self.create_ticket().data["id"]
        self.client.force_authenticate(self.security)
        forbidden_security = self.assign(
            ticket_id, {"assignee_name": "Proveedor externo"}
        )
        self.client.force_authenticate(self.resident)
        forbidden_resident = self.assign(
            ticket_id, {"assignee_name": "Proveedor externo"}
        )

        self.assertEqual(forbidden_security.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(forbidden_resident.status_code, status.HTTP_403_FORBIDDEN)

    def test_assigned_technician_sees_only_own_tickets_and_writes_internal_history(
        self,
    ):
        first_id = self.create_ticket().data["id"]
        other_id = self.create_ticket(title="Otra falla").data["id"]
        self.client.force_authenticate(self.admin)
        self.assign(first_id, {"assigned_to": self.technician.pk})
        self.client.force_authenticate(self.technician)

        listed = self.client.get(reverse("ticket-list"))
        hidden = self.client.get(self.ticket_url(other_id))
        updated = self.client.post(
            reverse("ticket-update", kwargs={"pk": first_id}),
            {"comment": "Se aisló la zona para trabajar.", "visibility": "public"},
            format="json",
        )

        self.assertEqual(listed.data["count"], 1)
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(updated.status_code, status.HTTP_201_CREATED, updated.data)
        self.assertEqual(updated.data["history"][-1]["visibility"], "internal")

    def test_resident_does_not_see_internal_history(self):
        ticket_id = self.create_ticket().data["id"]
        TicketHistory.objects.create(
            ticket_id=ticket_id,
            actor=self.security,
            comment="Nota privada de recepción.",
            visibility=TicketHistory.Visibility.INTERNAL,
        )

        response = self.client.get(self.ticket_url(ticket_id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["history"]), 1)
        self.assertEqual(
            response.data["history"][0]["comment"], "Incidencia registrada."
        )
        self.assertNotIn("internal_notes", response.data)

    def test_admin_can_add_public_update_visible_to_resident(self):
        ticket_id = self.create_ticket().data["id"]
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("ticket-update", kwargs={"pk": ticket_id}),
            {"comment": "El técnico asistirá mañana.", "visibility": "public"},
            format="json",
        )
        self.client.force_authenticate(self.resident)
        detail = self.client.get(self.ticket_url(ticket_id))

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(detail.data["history"]), 2)
        self.assertEqual(
            detail.data["history"][1]["comment"], "El técnico asistirá mañana."
        )

    def test_admin_must_assign_before_closing_and_closure_requires_solution(self):
        ticket_id = self.create_ticket().data["id"]
        self.client.force_authenticate(self.admin)

        not_in_progress = self.close(ticket_id, {"solution": "Reparado"})
        self.assign(ticket_id, {"assignee_name": "Proveedor"})
        missing_solution = self.close(ticket_id, {"solution": "   "})
        closed = self.close(ticket_id, {"solution": "Se cambió el sello."})
        duplicate = self.close(ticket_id, {"solution": "Segunda vez"})

        self.assertEqual(not_in_progress.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(missing_solution.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(closed.status_code, status.HTTP_200_OK, closed.data)
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        ticket = MaintenanceTicket.objects.get(pk=ticket_id)
        self.assertEqual(ticket.status, MaintenanceTicket.Status.CLOSED)
        self.assertEqual(ticket.solution, "Se cambió el sello.")
        self.assertEqual(ticket.closed_by, self.admin)
        self.assertLessEqual(ticket.closed_at, timezone.now())

    def test_technician_cannot_close_ticket(self):
        ticket_id = self.create_ticket().data["id"]
        self.client.force_authenticate(self.admin)
        self.assign(ticket_id, {"assigned_to": self.technician.pk})
        self.client.force_authenticate(self.technician)

        response = self.close(ticket_id, {"solution": "Hecho"})

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_list_is_scoped_to_assigned_buildings_and_filters_status(self):
        own_id = self.create_ticket().data["id"]
        self.client.force_authenticate(self.security)
        outside_ticket = MaintenanceTicket.objects.create(
            title="Outside",
            description="Otro edificio",
            building=self.other_building,
            unit=self.other_unit,
            created_by=self.resident,
        )

        listed = self.client.get(reverse("ticket-list"), {"status": "open"})
        hidden = self.client.get(self.ticket_url(outside_ticket.pk))
        invalid_filter = self.client.get(reverse("ticket-list"), {"status": "unknown"})

        self.assertEqual(listed.data["count"], 1)
        self.assertEqual(listed.data["results"][0]["id"], own_id)
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(invalid_filter.status_code, status.HTTP_400_BAD_REQUEST)
