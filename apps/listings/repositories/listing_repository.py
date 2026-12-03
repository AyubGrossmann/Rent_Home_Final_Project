from apps.listings.models import Listing


class ListingRepository:
    @staticmethod
    def active_listings():
        return Listing.objects.filter(
            is_active=True,
            is_deleted=False,
        ).select_related("owner")

    @staticmethod
    def find_by_id(listing_id):
        return Listing.objects.filter(
            id=listing_id,
            is_deleted=False,
        ).first()
