from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from django.contrib.auth.models import Group
from apps.accounts.models import User
from apps.listings.models import Listing
from apps.reservations.models import Reservation
from apps.reservations.services.reservation_service import ReservationService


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
    def test_only_three_overlapping_pending_requests_are_allowed(self):
        start = timezone.localdate() + timedelta(days=10)
        for index in range(3):
            tenant = User.objects.create_user(
                username=f"pending{index}", email=f"pending{index}@example.com",
                password="StudentPass123!",
            )
            tenant.groups.add(Group.objects.get_or_create(name="Tenant")[0])
            self.client.force_authenticate(tenant)
            result = self.client.post("/api/reservations/", {
                "listing": self.listing.id, "start_date": str(start),
                "end_date": str(start + timedelta(days=2)),
            }, format="json")
            self.assertEqual(result.status_code, 201)

        extra = User.objects.create_user(
            username="pending_extra", email="pending_extra@example.com",
            password="StudentPass123!",
        )
        extra.groups.add(Group.objects.get_or_create(name="Tenant")[0])
        self.client.force_authenticate(extra)
        result = self.client.post("/api/reservations/", {
            "listing": self.listing.id, "start_date": str(start),
            "end_date": str(start + timedelta(days=2)),
        }, format="json")
        self.assertEqual(result.status_code, 400)

    def test_patch_cannot_change_listing(self):
        start = timezone.localdate() + timedelta(days=10)
        reservation = Reservation.objects.create(
            listing=self.listing, tenant=self.tenant, start_date=start,
            end_date=start + timedelta(days=2),
        )
        other_listing = Listing.objects.create(
            owner=self.landlord, title="Other", description="Other home",
            city="Leipzig", price=700, rooms=1, property_type="studio",
        )
        self.client.force_authenticate(self.tenant)
        result = self.client.patch(
            f"/api/reservations/{reservation.id}/",
            {"listing": other_listing.id}, format="json",
        )
        self.assertEqual(result.status_code, 400)

    def test_owner_can_cancel_confirmed_reservation(self):
        start = timezone.localdate() + timedelta(days=10)
        reservation = Reservation.objects.create(
            listing=self.listing, tenant=self.tenant, start_date=start,
            end_date=start + timedelta(days=2), status=Reservation.Status.CONFIRMED,
        )
        self.client.force_authenticate(self.landlord)
        result = self.client.post(f"/api/reservations/{reservation.id}/cancel/")
        self.assertEqual(result.status_code, 200)
        reservation.refresh_from_db()
        self.assertEqual(reservation.status, Reservation.Status.CANCELLED)

    def test_booking_duration_limit_is_enforced(self):
        self.client.force_authenticate(self.tenant)
        start = timezone.localdate() + timedelta(days=10)
        result = self.client.post("/api/reservations/", {
            "listing": self.listing.id, "start_date": str(start),
            "end_date": str(start + timedelta(days=31)),
        }, format="json")
        self.assertEqual(result.status_code, 400)
    def test_owner_cannot_confirm_reservation_after_check_in_date(self):
        reservation = Reservation.objects.create(
            listing=self.listing, tenant=self.tenant,
            start_date=timezone.localdate() - timedelta(days=1),
            end_date=timezone.localdate() + timedelta(days=2),
            status=Reservation.Status.PENDING,
        )
        self.client.force_authenticate(self.landlord)
        result = self.client.post(
            f"/api/reservations/{reservation.id}/change-status/",
            {"status": Reservation.Status.CONFIRMED}, format="json",
        )
        self.assertEqual(result.status_code, 400)

    def test_expired_pending_reservations_are_cancelled(self):
        from django.utils import timezone as django_timezone
        reservation = Reservation.objects.create(
            listing=self.listing, tenant=self.tenant,
            start_date=timezone.localdate() + timedelta(days=10),
            end_date=timezone.localdate() + timedelta(days=12),
        )
        Reservation.objects.filter(pk=reservation.pk).update(
            created_at=django_timezone.now() - timedelta(hours=25)
        )
        ReservationService.expire_pending_reservations()
        reservation.refresh_from_db()
        self.assertEqual(reservation.status, Reservation.Status.CANCELLED)

    def test_finished_reservations_are_completed_automatically(self):
        reservation = Reservation.objects.create(
            listing=self.listing, tenant=self.tenant,
            start_date=timezone.localdate() - timedelta(days=4),
            end_date=timezone.localdate() - timedelta(days=1),
            status=Reservation.Status.CONFIRMED,
        )
        ReservationService.complete_finished_reservations()
        reservation.refresh_from_db()
        self.assertEqual(reservation.status, Reservation.Status.COMPLETED)

