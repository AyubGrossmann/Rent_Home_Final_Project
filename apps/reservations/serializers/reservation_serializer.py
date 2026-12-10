from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from apps.reservations.models import Reservation


class ReservationSerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(source="listing.title", read_only=True)

    class Meta:
        model = Reservation
        fields = [
            "id", "listing", "listing_title", "tenant", "start_date",
            "end_date", "status", "created_at",
        ]
        read_only_fields = ["id", "tenant", "status", "created_at"]

    def validate(self, data):
        if self.instance and "listing" in self.initial_data:
            raise serializers.ValidationError({
                "listing": "Нельзя менять объявление в уже созданной заявке."
            })

        listing = data.get("listing", getattr(self.instance, "listing", None))
        start_date = data.get("start_date", getattr(self.instance, "start_date", None))
        end_date = data.get("end_date", getattr(self.instance, "end_date", None))

        if listing is None or start_date is None or end_date is None:
            return data
        if listing.is_deleted or not listing.is_active:
            raise serializers.ValidationError("Это объявление сейчас недоступно.")

        today = timezone.localdate()
        max_advance = int(getattr(settings, "MAX_BOOKING_ADVANCE_DAYS", 365))
        max_stay = int(getattr(settings, "MAX_STAY_DAYS", 30))
        if start_date < today:
            raise serializers.ValidationError({"start_date": "Дата заезда не может быть в прошлом."})
        if start_date > today + timedelta(days=max_advance):
            raise serializers.ValidationError({"start_date": f"Бронирование возможно не более чем на {max_advance} дней вперёд."})
        if start_date >= end_date:
            raise serializers.ValidationError({"end_date": "Дата выезда должна быть позже даты заезда."})
        if (end_date - start_date).days > max_stay:
            raise serializers.ValidationError({"end_date": f"Максимальная продолжительность проживания — {max_stay} дней."})
        if self.instance and self.instance.status != Reservation.Status.PENDING:
            raise serializers.ValidationError("Изменять можно только ожидающее бронирование.")

        overlapping = Reservation.objects.filter(
            listing=listing, start_date__lt=end_date, end_date__gt=start_date,
        ).exclude(status__in=[Reservation.Status.CANCELLED, Reservation.Status.REJECTED])
        if self.instance:
            overlapping = overlapping.exclude(pk=self.instance.pk)

        if overlapping.filter(status=Reservation.Status.CONFIRMED).exists():
            raise serializers.ValidationError("На эти даты уже есть подтверждённое бронирование.")

        pending_limit = int(getattr(settings, "MAX_OVERLAPPING_PENDING_RESERVATIONS", 3))
        pending_cutoff = timezone.now() - timedelta(
            hours=int(getattr(settings, "PENDING_RESERVATION_TTL_HOURS", 24))
        )
        pending_count = overlapping.filter(
            status=Reservation.Status.PENDING, created_at__gt=pending_cutoff
        ).count()
        if not self.instance and pending_count >= pending_limit:
            raise serializers.ValidationError(
                f"На эти даты уже есть максимальное количество ожидающих заявок ({pending_limit})."
            )
        return data
