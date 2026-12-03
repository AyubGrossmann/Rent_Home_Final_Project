from django.contrib import admin
from apps.history.models import SearchHistory, ListingVisitHistory
admin.site.register(SearchHistory)
admin.site.register(ListingVisitHistory)
