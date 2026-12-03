from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from django.contrib.auth.models import Group
from apps.accounts.models import User
from apps.listings.models import Listing
from apps.reservations.models import Reservation


class ReservationApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.landlord = User.objects.create_user(
            username="owner", email="owner@example.com",
            password="StudentPass123!"
        )
        self.tenant = User.objects.create_user(
            username="renter", email="renter@example.com",
            password="StudentPass123!"
        )
        self.landlord.groups.add(Group.objects.get_or_create(name="Landlord")[0])
        self.tenant.groups.add(Group.objects.get_or_create(name="Tenant")[0])
        self.listing = Listing.objects.create(
            owner=self.landlord, title="Home", description="Nice home",
            city="Leipzig", price=900, rooms=2, property_type="apartment"
        )

    def test_tenant_can_create_reservation(self):
        self.client.force_authenticate(self.tenant)
        start = timezone.localdate() + timedelta(days=10)
        result = self.client.post("/api/reservations/", {
            "listing": self.listing.id,
            "start_date": str(start),
            "end_date": str(start + timedelta(days=4)),
        }, format="json")
        self.assertEqual(result.status_code, 201)

    def test_owner_cannot_book_own_listing(self):
        self.client.force_authenticate(self.landlord)
        start = timezone.localdate() + timedelta(days=10)
        result = self.client.post("/api/reservations/", {
            "listing": self.listing.id,
            "start_date": str(start),
            "end_date": str(start + timedelta(days=4)),
        }, format="json")
        self.assertEqual(result.status_code, 400)

    def test_overlapping_reservation_is_rejected(self):
        start = timezone.localdate() + timedelta(days=10)
        Reservation.objects.create(
            listing=self.listing, tenant=self.tenant,
            start_date=start, end_date=start + timedelta(days=4),
            status="confirmed"
        )
        other_tenant = User.objects.create_user(
            username="other", email="other@example.com", password="StudentPass123!"
        )
        self.client.force_authenticate(other_tenant)
        result = self.client.post("/api/reservations/", {
            "listing": self.listing.id,
            "start_date": str(start + timedelta(days=1)),
            "end_date": str(start + timedelta(days=3)),
        }, format="json")
        self.assertEqual(result.status_code, 400)

    def test_tenant_cannot_book_soft_deleted_listing(self):
        self.listing.is_deleted = True
        self.listing.save(update_fields=["is_deleted"])

        self.client.force_authenticate(self.tenant)
        start = timezone.localdate() + timedelta(days=10)
        result = self.client.post("/api/reservations/", {
            "listing": self.listing.id,
            "start_date": str(start),
            "end_date": str(start + timedelta(days=4)),
        }, format="json")

        self.assertEqual(result.status_code, 400)

