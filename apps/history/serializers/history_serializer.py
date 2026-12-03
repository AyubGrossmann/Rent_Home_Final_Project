from rest_framework import serializers
from apps.history.models import SearchHistory, ListingVisitHistory


class SearchHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SearchHistory
        fields = ["id", "query", "created_at"]


class ListingVisitHistorySerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(source="listing.title", read_only=True)

    class Meta:
        model = ListingVisitHistory
        fields = ["id", "listing", "listing_title", "visited_at"]
