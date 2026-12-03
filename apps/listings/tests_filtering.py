from django.test import TestCase
from rest_framework.test import APIClient
from django.contrib.auth.models import Group
from apps.accounts.models import User
from apps.listings.models import Listing


class ListingFilterTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            username="ownerfilter", email="ownerfilter@example.com",
            password="StudentPass123!"
        )
        self.owner.groups.add(Group.objects.get_or_create(name="Landlord")[0])
        Listing.objects.create(
            owner=self.owner, title="Small flat", description="Near park",
            city="Leipzig", district="Mitte", price=600, rooms=2,
            property_type="apartment"
        )
        Listing.objects.create(
            owner=self.owner, title="Large house", description="Garden",
            city="Berlin", district="West", price=1600, rooms=4,
            property_type="house"
        )

    def test_filter_by_price_and_rooms(self):
        result = self.client.get(
            "/api/listings/?min_price=500&max_price=1000&min_rooms=1&max_rooms=3"
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["count"], 1)
