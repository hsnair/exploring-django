from datetime import timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Booking, Event


class TicketBookingAPITestCase(APITestCase):
    def setUp(self):
        self.client = APIClient(raise_request_exception=False)
        self.event = Event.objects.create(
            title="Django Summit 2026",
            description="Annual backend engineering conference.",
            venue="Convention Center",
            event_date=timezone.now() + timedelta(days=30),
            total_seats=50,
            available_seats=50,
            ticket_price=Decimal("45.00"),
        )
        self.limited_event = Event.objects.create(
            title="VIP Architecture Workshop",
            description="Small-group systems design session.",
            venue="Room 204",
            event_date=timezone.now() + timedelta(days=45),
            total_seats=5,
            available_seats=5,
            ticket_price=Decimal("120.00"),
        )
        self.events_url = reverse("event-list-create")
        self.bookings_url = reverse("booking-list-create")

    def test_list_events(self):
        response = self.client.get(self.events_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        titles = [item["title"] for item in response.data]
        self.assertIn("Django Summit 2026", titles)
        self.assertIn("VIP Architecture Workshop", titles)

    def test_create_event(self):
        payload = {
            "title": "API Security Bootcamp",
            "description": "Hands-on OWASP API top 10 workshop.",
            "venue": "Tech Hub",
            "event_date": (timezone.now() + timedelta(days=60)).isoformat(),
            "total_seats": 80,
            "ticket_price": "75.50",
        }
        response = self.client.post(self.events_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Event.objects.count(), 3)
        self.assertEqual(response.data["available_seats"], 80)
        self.assertEqual(Decimal(response.data["ticket_price"]), Decimal("75.50"))

    def test_retrieve_event_detail(self):
        url = reverse("event-detail", kwargs={"pk": self.event.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.event.pk)
        self.assertEqual(response.data["title"], "Django Summit 2026")
        self.assertEqual(response.data["available_seats"], 50)

    def test_list_bookings_and_filter_by_event(self):
        Booking.objects.create(
            event=self.event,
            customer_name="Bob Lee",
            customer_email="bob@example.com",
            quantity=2,
            total_price=Decimal("90.00"),
        )
        Booking.objects.create(
            event=self.limited_event,
            customer_name="Carol Wu",
            customer_email="carol@example.com",
            quantity=1,
            total_price=Decimal("120.00"),
        )

        response = self.client.get(self.bookings_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

        filtered = self.client.get(self.bookings_url, {"event_id": self.event.pk})
        self.assertEqual(filtered.status_code, status.HTTP_200_OK)
        self.assertEqual(len(filtered.data), 1)
        self.assertEqual(filtered.data[0]["customer_email"], "bob@example.com")
        self.assertEqual(Decimal(filtered.data[0]["total_price"]), Decimal("90.00"))

    def test_create_booking_returns_201_created(self):
        payload = {
            "event": self.event.pk,
            "customer_name": "Alice Smith",
            "customer_email": "alice@example.com",
            "quantity": 2,
        }
        response = self.client.post(self.bookings_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(Decimal(response.data["total_price"]), Decimal("90.00"))

    def test_create_booking_deducts_available_seats(self):
        payload = {
            "event": self.event.pk,
            "customer_name": "David Kim",
            "customer_email": "david@example.com",
            "quantity": 4,
        }
        self.client.post(self.bookings_url, payload, format="json")
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 46)

    def test_booking_rejects_zero_and_negative_quantity(self):
        for invalid_qty in (0, -2):
            payload = {
                "event": self.event.pk,
                "customer_name": "Eve Patel",
                "customer_email": f"eve{invalid_qty}@example.com",
                "quantity": invalid_qty,
            }
            response = self.client.post(self.bookings_url, payload, format="json")
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Booking.objects.count(), 0)

    def test_booking_rejects_quantity_exceeding_available_seats(self):
        payload = {
            "event": self.limited_event.pk,
            "customer_name": "Frank Chen",
            "customer_email": "frank@example.com",
            "quantity": 6,
        }
        response = self.client.post(self.bookings_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Booking.objects.count(), 0)
        self.limited_event.refresh_from_db()
        self.assertEqual(self.limited_event.available_seats, 5)

    def test_retrieve_nonexistent_event_returns_404(self):
        url = reverse("event-detail", kwargs={"pk": 99999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_duplicate_booking_for_same_email_and_event_is_rejected(self):
        Booking.objects.create(
            event=self.event,
            customer_name="Grace Hopper",
            customer_email="grace@example.com",
            quantity=1,
            total_price=Decimal("45.00"),
        )
        payload = {
            "event": self.event.pk,
            "customer_name": "Grace Hopper",
            "customer_email": "grace@example.com",
            "quantity": 2,
        }
        response = self.client.post(self.bookings_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            Booking.objects.filter(
                event=self.event,
                customer_email="grace@example.com",
            ).count(),
            1,
        )
