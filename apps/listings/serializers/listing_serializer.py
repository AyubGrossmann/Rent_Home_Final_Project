from rest_framework import serializers
from apps.listings.models import Listing


class ListingSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    views_count = serializers.IntegerField(read_only=True)
    reviews_count = serializers.IntegerField(read_only=True)
    average_rating = serializers.FloatField(read_only=True)

    class Meta:
        model = Listing
        fields = [
            "id", "owner", "owner_email", "title", "description", "city",
            "district", "address", "price", "rooms", "property_type",
            "is_active", "is_deleted", "deleted_at", "created_at", "views_count", "reviews_count",
            "average_rating",
        ]
        read_only_fields = [
            "id", "owner", "owner_email", "is_deleted", "deleted_at", "created_at", "views_count",
            "reviews_count", "average_rating",
        ]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Цена должна быть больше нуля.")
        return value

    def validate_rooms(self, value):
        if value < 1:
            raise serializers.ValidationError("Количество комнат должно быть не меньше 1.")
        return value
