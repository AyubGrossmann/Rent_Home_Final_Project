from django.db.models import Count
from apps.history.models import SearchHistory, ListingVisitHistory


class HistoryService:
    @staticmethod
    def save_search(user, query):
        clean_query = query.strip()
        if clean_query:
            SearchHistory.objects.create(user=user, query=clean_query[:255])

    @staticmethod
    def save_listing_visit(user, listing):
        if user and user.is_authenticated:
            ListingVisitHistory.objects.create(user=user, listing=listing)

    @staticmethod
    def popular_searches():
        return SearchHistory.objects.values("query").annotate(
            total=Count("id")
        ).order_by("-total", "query")

