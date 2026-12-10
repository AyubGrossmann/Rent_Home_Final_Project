from datetime import timedelta
from django.test import TestCase
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.listings.models import Listing
from apps.reservations.models import Reservation


class ReviewApiTests(TestCase):
    def test_only_completed_booking_can_be_reviewed(self):
        client = APIClient()
        owner = User.objects.create_user(
            username="owner", email="owner@sample.com",
            password="StudentPass123!"
        )
        tenant = User.objects.create_user(
            username="tenant", email="tenant@sample.com", password="StudentPass123!"
        )
        owner.groups.add(Group.objects.get_or_create(name="Landlord")[0])
        tenant.groups.add(Group.objects.get_or_create(name="Tenant")[0])
        listing = Listing.objects.create(
            owner=owner, title="Room", description="Description",
            city="Leipzig", price=500, rooms=1, property_type="room"
        )
        reservation = Reservation.objects.create(
            listing=listing, tenant=tenant,
            start_date=timezone.localdate() - timedelta(days=5),
            end_date=timezone.localdate() - timedelta(days=1),
            status="completed"
        )
        client.force_authenticate(tenant)
        result = client.post("/api/reviews/", {
            "reservation": reservation.id, "rating": 5, "comment": "Good"
        }, format="json")
        self.assertEqual(result.status_code, 201)
    def test_review_is_rejected_after_fourteen_day_window(self):
        client = APIClient()
        owner = User.objects.create_user(
            username="owner2", email="owner2@sample.com", password="StudentPass123!"
        )
        tenant = User.objects.create_user(
            username="tenant2", email="tenant2@sample.com", password="StudentPass123!"
        )
        listing = Listing.objects.create(
            owner=owner, title="Flat", description="Description", city="Leipzig",
            price=500, rooms=1, property_type="room",
        )
        reservation = Reservation.objects.create(
            listing=listing, tenant=tenant,
            start_date=timezone.localdate() - timedelta(days=30),
            end_date=timezone.localdate() - timedelta(days=20),
            status=Reservation.Status.COMPLETED,
        )
        client.force_authenticate(tenant)
        result = client.post("/api/reviews/", {
            "reservation": reservation.id, "rating": 5, "comment": "Good"
        }, format="json")
        self.assertEqual(result.status_code, 400)

