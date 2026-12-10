from django.test import TestCase
from rest_framework.test import APIClient
from django.contrib.auth.models import Group

from apps.accounts.models import User
from apps.listings.models import Listing


class ListingApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.landlord = User.objects.create_user(
            username="landlord",
            email="landlord@example.com",
            password="StudentPass123!",
        )
        self.tenant = User.objects.create_user(
            username="tenant",
            email="tenant@example.com",
            password="StudentPass123!",
        )
        self.landlord.groups.add(Group.objects.get_or_create(name="Landlord")[0])
        self.tenant.groups.add(Group.objects.get_or_create(name="Tenant")[0])

    def create_listing(self, **kwargs):
        data = {
            "owner": self.landlord,
            "title": "Sunny flat",
            "description": "Near city centre",
            "city": "Leipzig",
            "district": "Mitte",
            "price": "800.00",
            "rooms": 2,
            "property_type": "apartment",
        }
        data.update(kwargs)
        return Listing.objects.create(**data)

    def test_landlord_can_create_listing(self):
        self.client.force_authenticate(self.landlord)
        data = {
            "title": "Sunny flat",
            "description": "Near city centre",
            "city": "Leipzig",
            "district": "Mitte",
            "price": "800.00",
            "rooms": 2,
            "property_type": "apartment",
        }
        result = self.client.post("/api/listings/", data, format="json")
        self.assertEqual(result.status_code, 201)

    def test_tenant_cannot_create_listing(self):
        self.client.force_authenticate(self.tenant)
        result = self.client.post(
            "/api/listings/",
            {
                "title": "Flat",
                "description": "Text",
                "city": "Leipzig",
                "price": "800.00",
                "rooms": 2,
                "property_type": "apartment",
            },
            format="json",
        )
        self.assertEqual(result.status_code, 403)

    def test_anonymous_user_sees_active_listing(self):
        self.create_listing()
        result = self.client.get("/api/listings/")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["count"], 1)

    def test_delete_is_soft_and_owner_can_restore(self):
        listing = self.create_listing()
        self.client.force_authenticate(self.landlord)

        delete_result = self.client.delete(f"/api/listings/{listing.id}/")
        self.assertEqual(delete_result.status_code, 204)

        listing.refresh_from_db()
        self.assertTrue(listing.is_deleted)
        self.assertIsNotNone(listing.deleted_at)
        self.assertTrue(listing.is_active)  # Soft delete не меняет доступность.

        # Запись физически остаётся в базе.
        self.assertTrue(Listing.objects.filter(pk=listing.pk).exists())

        # В публичном списке удалённое объявление не отображается.
        public_result = self.client.get("/api/listings/")
        self.assertEqual(public_result.data["count"], 0)

        # Владелец может восстановить своё объявление.
        restore_result = self.client.post(f"/api/listings/{listing.id}/restore/")
        self.assertEqual(restore_result.status_code, 200)

        listing.refresh_from_db()
        self.assertFalse(listing.is_deleted)
        self.assertIsNone(listing.deleted_at)
        self.assertTrue(listing.is_active)

    def test_tenant_cannot_restore_deleted_listing(self):
        listing = self.create_listing(is_deleted=True)
        self.client.force_authenticate(self.tenant)

        result = self.client.post(f"/api/listings/{listing.id}/restore/")
        self.assertEqual(result.status_code, 403)

    def test_owner_can_restore_only_own_deleted_listing(self):
        another_landlord = User.objects.create_user(
            username="another",
            email="another@example.com",
            password="StudentPass123!",
        )
        another_landlord.groups.add(Group.objects.get_or_create(name="Landlord")[0])
        listing = self.create_listing(is_deleted=True)
        self.client.force_authenticate(another_landlord)

        result = self.client.post(f"/api/listings/{listing.id}/restore/")
        self.assertEqual(result.status_code, 404)
    def test_cannot_soft_delete_listing_with_pending_reservation(self):
        from datetime import timedelta
        from django.utils import timezone
        from apps.reservations.models import Reservation

        listing = self.create_listing()
        tenant = User.objects.create_user(
            username="booking_tenant", email="booking@example.com",
            password="StudentPass123!",
        )
        Reservation.objects.create(
            listing=listing, tenant=tenant,
            start_date=timezone.localdate() + timedelta(days=5),
            end_date=timezone.localdate() + timedelta(days=7),
            status=Reservation.Status.PENDING,
        )
        self.client.force_authenticate(self.landlord)
        result = self.client.delete(f"/api/listings/{listing.id}/")
        self.assertEqual(result.status_code, 400)
        listing.refresh_from_db()
        self.assertFalse(listing.is_deleted)

    def test_repeated_detail_get_counts_one_view_per_visitor(self):
        listing = self.create_listing()
        first = self.client.get(f"/api/listings/{listing.id}/")
        second = self.client.get(f"/api/listings/{listing.id}/")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(listing.views.count(), 1)

    def test_public_view_post_action_is_not_available(self):
        listing = self.create_listing()
        result = self.client.post(f"/api/listings/{listing.id}/view/")
        self.assertEqual(result.status_code, 404)

