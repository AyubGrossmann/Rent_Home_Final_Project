from django.urls import path
from apps.history.views import (
    SearchHistoryView, ListingVisitHistoryView, PopularSearchView
)

urlpatterns = [
    path("searches/", SearchHistoryView.as_view(), name="search-history"),
    path("views/", ListingVisitHistoryView.as_view(), name="view-history"),
    path("popular-searches/", PopularSearchView.as_view(), name="popular-searches"),
]
