import hashlib

from django.db import IntegrityError, transaction
from django.db.models import Count, Avg
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.listings.models import Listing, ListingView
from apps.reservations.models import Reservation


class ListingService:
    @staticmethod
    def record_view(listing, user=None, remote_addr="", user_agent=""):
        if user is not None and user.is_authenticated:
            visitor_key = hashlib.sha256(f"user:{user.pk}".encode()).hexdigest()
        else:
            raw_key = f"ip:{remote_addr}|ua:{user_agent}"
            visitor_key = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        try:
            with transaction.atomic():
                view, created = ListingView.objects.get_or_create(
                    listing=listing, visitor_key=visitor_key,
                    defaults={"user": user if getattr(user, "is_authenticated", False) else None},
                )
                return created
        except IntegrityError:
            # Повторный параллельный запрос того же посетителя не увеличивает счётчик.
            return False

    @staticmethod
    def _ensure_no_active_reservations(listing):
        today = timezone.localdate()
        active = Reservation.objects.filter(
            listing=listing,
            status__in=[Reservation.Status.PENDING, Reservation.Status.CONFIRMED],
            end_date__gte=today,
        ).exists()
        if active:
            raise ValidationError(
                "Нельзя скрыть или удалить объявление: есть ожидающие или будущие подтверждённые бронирования."
            )

    @staticmethod
    @transaction.atomic
    def ensure_can_hide_or_delete(listing):
        locked = Listing.objects.select_for_update().get(pk=listing.pk)
        ListingService._ensure_no_active_reservations(locked)

    @staticmethod
    @transaction.atomic
    def update_listing(listing, validated_data):
        locked = Listing.objects.select_for_update().get(pk=listing.pk)
        if validated_data.get("is_active") is False and locked.is_active:
            ListingService._ensure_no_active_reservations(locked)
        for field, value in validated_data.items():
            setattr(locked, field, value)
        locked.save()
        return locked

    @staticmethod
    @transaction.atomic
    def soft_delete(listing):
        locked = Listing.objects.select_for_update().get(pk=listing.pk)
        ListingService._ensure_no_active_reservations(locked)
        locked.is_deleted = True
        locked.deleted_at = timezone.now()
        locked.save(update_fields=["is_deleted", "deleted_at"])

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
