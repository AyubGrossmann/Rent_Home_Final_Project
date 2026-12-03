from django.db.models import Count, Avg
from django.utils import timezone

from apps.listings.models import Listing, ListingView


class ListingService:
    @staticmethod
    def record_view(listing, user=None):
        ListingView.objects.create(listing=listing, user=user)

    @staticmethod
    def soft_delete(listing):
        # Не удаляем строку из базы данных и не меняем is_active.
        listing.is_deleted = True
        listing.deleted_at = timezone.now()
        listing.save(update_fields=["is_deleted", "deleted_at"])

    @staticmethod
    def restore(listing):
        listing.is_deleted = False
        listing.deleted_at = None
        listing.save(update_fields=["is_deleted", "deleted_at"])

    @staticmethod
    def popular_listings():
        return Listing.objects.filter(is_active=True, is_deleted=False).annotate(
            views_count=Count("views", distinct=True),
            reviews_count=Count("reviews", distinct=True),
            average_rating=Avg("reviews__rating"),
        ).order_by("-views_count", "-reviews_count", "-created_at")
