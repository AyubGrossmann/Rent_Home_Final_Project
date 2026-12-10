from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers
from apps.reviews.models import Review
from apps.reservations.models import Reservation


class ReviewSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Review
        fields = [
            "id", "listing", "reservation", "user", "user_email",
            "rating", "comment", "created_at",
        ]
        read_only_fields = ["id", "listing", "user", "user_email", "created_at"]

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Оценка должна быть от 1 до 5.")
        return value

    def validate_reservation(self, reservation):
        user = self.context["request"].user
        if reservation.tenant_id != user.id:
            raise serializers.ValidationError("Отзыв может оставить только арендатор.")
        if reservation.status != Reservation.Status.COMPLETED:
            raise serializers.ValidationError("Отзыв доступен после завершения аренды.")
        review_days = int(getattr(settings, "REVIEW_SUBMISSION_WINDOW_DAYS", 14))
        deadline = reservation.end_date + timedelta(days=review_days)
        if timezone.localdate() > deadline:
            raise serializers.ValidationError(
                f"Срок публикации отзыва истёк. Отзыв можно оставить в течение {review_days} дней после выезда."
            )
        if Review.objects.filter(reservation=reservation).exists():
            raise serializers.ValidationError("Для этого бронирования отзыв уже оставлен.")
        return reservation

    def create(self, validated_data):
        reservation = validated_data["reservation"]
        validated_data["listing"] = reservation.listing
        return super().create(validated_data)
