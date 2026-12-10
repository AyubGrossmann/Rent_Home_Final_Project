from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.listings.models import Listing
from apps.reservations.models import Reservation


class ReservationService:
    @staticmethod
    def _validate_dates(start_date, end_date):
        today = timezone.localdate()
        max_advance = int(getattr(settings, "MAX_BOOKING_ADVANCE_DAYS", 365))
        max_stay = int(getattr(settings, "MAX_STAY_DAYS", 30))
        if start_date < today:
            raise ValidationError({"start_date": "Дата заезда не может быть в прошлом."})
        if start_date > today + timedelta(days=max_advance):
            raise ValidationError({"start_date": f"Бронирование возможно не более чем на {max_advance} дней вперёд."})
        if start_date >= end_date:
            raise ValidationError({"end_date": "Дата выезда должна быть позже даты заезда."})
        if (end_date - start_date).days > max_stay:
            raise ValidationError({"end_date": f"Максимальная продолжительность проживания — {max_stay} дней."})

    @staticmethod
    def _check_availability(listing, start_date, end_date, exclude_id=None):
        overlapping = Reservation.objects.filter(
            listing=listing, start_date__lt=end_date, end_date__gt=start_date,
        ).exclude(status__in=[Reservation.Status.CANCELLED, Reservation.Status.REJECTED])
        if exclude_id:
            overlapping = overlapping.exclude(pk=exclude_id)
        if overlapping.filter(status=Reservation.Status.CONFIRMED).exists():
            raise ValidationError("На эти даты уже есть подтверждённое бронирование.")
        pending_limit = int(getattr(settings, "MAX_OVERLAPPING_PENDING_RESERVATIONS", 3))
        pending_cutoff = timezone.now() - timedelta(
            hours=int(getattr(settings, "PENDING_RESERVATION_TTL_HOURS", 24))
        )
        if overlapping.filter(
            status=Reservation.Status.PENDING, created_at__gt=pending_cutoff
        ).count() >= pending_limit:
            raise ValidationError(f"Достигнут лимит ожидающих заявок: {pending_limit}.")

    @staticmethod
    @transaction.atomic
    def create_reservation(*, listing_id, tenant, start_date, end_date):
        # Блокируем строку объявления: все параллельные бронирования одного объекта
        # будут последовательно проверять доступность в рамках транзакции.
        listing = Listing.objects.select_for_update().get(pk=listing_id)
        if listing.owner_id == tenant.id:
            raise ValidationError("Нельзя бронировать собственное объявление.")
        if listing.is_deleted or not listing.is_active:
            raise ValidationError("Это объявление сейчас недоступно.")
        ReservationService._validate_dates(start_date, end_date)
        ReservationService._check_availability(listing, start_date, end_date)
        return Reservation.objects.create(
            listing=listing, tenant=tenant, start_date=start_date, end_date=end_date,
        )

    @staticmethod
    @transaction.atomic
    def update_reservation(reservation, user, validated_data):
        listing_id = Reservation.objects.only("listing_id").get(pk=reservation.pk).listing_id
        listing = Listing.objects.select_for_update().get(pk=listing_id)
        locked = Reservation.objects.select_for_update().get(pk=reservation.pk)
        if locked.tenant_id != user.id:
            raise PermissionDenied("Изменять бронирование может только арендатор.")
        if locked.status != Reservation.Status.PENDING:
            raise ValidationError("Изменять можно только ожидающее бронирование.")
        start_date = validated_data.get("start_date", locked.start_date)
        end_date = validated_data.get("end_date", locked.end_date)
        ReservationService._validate_dates(start_date, end_date)
        ReservationService._check_availability(listing, start_date, end_date, exclude_id=locked.pk)
        for field, value in validated_data.items():
            if field != "listing":
                setattr(locked, field, value)
        locked.save()
        return locked

    @staticmethod
    @transaction.atomic
    def change_status(reservation, user, new_status):
        # Сначала блокируем объявление — в том же порядке, что и при создании брони.
        listing_id = Reservation.objects.only("listing_id").get(pk=reservation.pk).listing_id
        listing = Listing.objects.select_for_update().get(pk=listing_id)
        reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
        if listing.owner_id != user.id:
            raise PermissionDenied("Только владелец объявления может менять статус.")
        if reservation.status != Reservation.Status.PENDING:
            raise ValidationError("Менять статус можно только у ожидающей заявки.")
        if new_status not in [Reservation.Status.CONFIRMED, Reservation.Status.REJECTED]:
            raise ValidationError("Можно выбрать только confirmed или rejected.")

        if new_status == Reservation.Status.CONFIRMED:
            expires_after = timedelta(hours=int(getattr(settings, "PENDING_RESERVATION_TTL_HOURS", 24)))
            if reservation.created_at <= timezone.now() - expires_after:
                reservation.status = Reservation.Status.CANCELLED
                reservation.save(update_fields=["status"])
                return reservation
            if reservation.start_date < timezone.localdate():
                raise ValidationError("Нельзя подтвердить бронирование, дата заезда которого уже прошла.")
            ReservationService._validate_dates(reservation.start_date, reservation.end_date)
            conflict = Reservation.objects.select_for_update().filter(
                listing=listing, start_date__lt=reservation.end_date,
                end_date__gt=reservation.start_date, status=Reservation.Status.CONFIRMED,
            ).exclude(pk=reservation.pk).exists()
            if conflict:
                raise ValidationError("На эти даты уже есть подтверждённое бронирование.")

        reservation.status = new_status
        reservation.save(update_fields=["status"])
        if new_status == Reservation.Status.CONFIRMED:
            # Остальные ожидающие заявки на пересекающиеся даты больше не могут быть подтверждены.
            Reservation.objects.filter(
                listing=listing,
                start_date__lt=reservation.end_date,
                end_date__gt=reservation.start_date,
                status=Reservation.Status.PENDING,
            ).exclude(pk=reservation.pk).update(status=Reservation.Status.CANCELLED)
        return reservation

    @staticmethod
    @transaction.atomic
    def cancel(reservation, user):
        listing_id = Reservation.objects.only("listing_id").get(pk=reservation.pk).listing_id
        listing = Listing.objects.select_for_update().get(pk=listing_id)
        reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
        is_tenant = reservation.tenant_id == user.id
        is_owner = listing.owner_id == user.id
        if not (is_tenant or is_owner):
            raise PermissionDenied("Отменить бронирование может только арендатор или владелец объявления.")
        if reservation.status not in [Reservation.Status.PENDING, Reservation.Status.CONFIRMED]:
            raise ValidationError("Это бронирование нельзя отменить.")

        if is_tenant and not is_owner:
            last_allowed_day = reservation.start_date - timedelta(
                days=int(getattr(settings, "CANCELLATION_LIMIT_DAYS", 0))
            )
            if timezone.localdate() >= last_allowed_day:
                raise ValidationError("Срок отмены бронирования уже истёк.")

        reservation.status = Reservation.Status.CANCELLED
        reservation.save(update_fields=["status"])
        return reservation

    @staticmethod
    @transaction.atomic
    def expire_pending_reservations():
        ttl = timedelta(hours=int(getattr(settings, "PENDING_RESERVATION_TTL_HOURS", 24)))
        cutoff = timezone.now() - ttl
        return Reservation.objects.select_for_update().filter(
            status=Reservation.Status.PENDING, created_at__lte=cutoff,
        ).update(status=Reservation.Status.CANCELLED)

    @staticmethod
    @transaction.atomic
    def complete_finished_reservations():
        today = timezone.localdate()
        return Reservation.objects.select_for_update().filter(
            status=Reservation.Status.CONFIRMED, end_date__lt=today,
        ).update(status=Reservation.Status.COMPLETED)

    @staticmethod
    def process_reservations():
        expired = ReservationService.expire_pending_reservations()
        completed = ReservationService.complete_finished_reservations()
        return {"expired_count": expired, "completed_count": completed}
