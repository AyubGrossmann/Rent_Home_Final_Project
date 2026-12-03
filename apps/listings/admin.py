from django.contrib import admin

from apps.listings.models import Listing, ListingView
from apps.listings.services.listing_service import ListingService


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        "id", "title", "owner", "city", "price", "is_active",
        "is_deleted", "deleted_at",
    )
    list_filter = ("is_active", "is_deleted", "property_type", "city")
    search_fields = ("title", "description", "city", "owner__email")
    readonly_fields = ("created_at", "deleted_at")

    def delete_model(self, request, obj):
        ListingService.soft_delete(obj)

    def delete_queryset(self, request, queryset):
        for listing in queryset:
            ListingService.soft_delete(listing)


@admin.register(ListingView)
class ListingViewAdmin(admin.ModelAdmin):
    list_display = ("id", "listing", "user", "viewed_at")
    list_filter = ("viewed_at",)
