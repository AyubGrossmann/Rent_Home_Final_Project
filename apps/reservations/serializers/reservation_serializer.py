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
        listing = data.get("listing", getattr(self.instance, "listing", None))
        start_date = data.get("start_date", getattr(self.instance, "start_date", None))
        end_date = data.get("end_date", getattr(self.instance, "end_date", None))

        if listing is None or start_date is None or end_date is None:
            return data
        if listing.is_deleted or not listing.is_active:
            raise serializers.ValidationError("Это объявление сейчас недоступно.")
        if start_date < timezone.localdate():
            raise serializers.ValidationError("Дата заезда не может быть в прошлом.")
        if start_date >= end_date:
            raise serializers.ValidationError("Дата выезда должна быть позже даты заезда.")
        if self.instance and self.instance.status != Reservation.Status.PENDING:
            raise serializers.ValidationError("Изменять можно только ожидающее бронирование.")

        overlapping = Reservation.objects.filter(
            listing=listing,
            start_date__lt=end_date,
            end_date__gt=start_date,
        ).exclude(status__in=[
            Reservation.Status.CANCELLED, Reservation.Status.REJECTED
        ])
        if self.instance:
            overlapping = overlapping.exclude(pk=self.instance.pk)
        if overlapping.exists():
            raise serializers.ValidationError("На эти даты жильё уже забронировано.")
        return data
