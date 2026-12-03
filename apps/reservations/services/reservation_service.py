from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from apps.reservations.models import Reservation


class ReservationService:
    @staticmethod
    @transaction.atomic
    def change_status(reservation, user, new_status):
        reservation = Reservation.objects.select_for_update().select_related(
            "listing"
        ).get(pk=reservation.pk)

        if reservation.listing.owner_id != user.id:
            raise PermissionDenied("Только владелец объявления может менять статус.")
        if reservation.status != Reservation.Status.PENDING:
            raise ValidationError("Менять статус можно только у ожидающей заявки.")
        if new_status not in [Reservation.Status.CONFIRMED, Reservation.Status.REJECTED]:
            raise ValidationError("Можно выбрать только confirmed или rejected.")

        if new_status == Reservation.Status.CONFIRMED:
            # Повторно проверяем даты перед подтверждением.
            conflict = Reservation.objects.select_for_update().filter(
                listing=reservation.listing,
                start_date__lt=reservation.end_date,
                end_date__gt=reservation.start_date,
                status=Reservation.Status.CONFIRMED,
            ).exclude(pk=reservation.pk).exists()
            if conflict:
                raise ValidationError("На эти даты уже есть подтверждённое бронирование.")

        reservation.status = new_status
        reservation.save(update_fields=["status"])
        return reservation

    @staticmethod
    @transaction.atomic
    def cancel(reservation, user):
        reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
        if reservation.tenant_id != user.id:
            raise PermissionDenied("Отменить бронирование может только арендатор.")
        if reservation.status not in [
            Reservation.Status.PENDING, Reservation.Status.CONFIRMED
        ]:
            raise ValidationError("Это бронирование нельзя отменить.")

        last_allowed_day = reservation.start_date - timedelta(
            days=settings.CANCELLATION_LIMIT_DAYS
        )
        if timezone.localdate() >= last_allowed_day:
            raise ValidationError("Срок отмены бронирования уже истёк.")

        reservation.status = Reservation.Status.CANCELLED
        reservation.save(update_fields=["status"])
        return reservation

    @staticmethod
    def complete_finished_reservations():
        today = timezone.localdate()
        return Reservation.objects.filter(
            status=Reservation.Status.CONFIRMED,
            end_date__lte=today,
        ).update(status=Reservation.Status.COMPLETED)
