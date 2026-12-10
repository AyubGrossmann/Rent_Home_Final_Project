from django.db.models import Count, Avg, Q
from rest_framework import viewsets, permissions, decorators, response, status
from rest_framework.exceptions import PermissionDenied
from apps.listings.models import Listing
from apps.listings.serializers import ListingSerializer
from apps.listings.filters import ListingFilter
from apps.listings.permissions import IsLandlordOwnerOrReadOnly
from apps.listings.services.listing_service import ListingService
from apps.history.services.history_service import HistoryService


class ListingViewSet(viewsets.ModelViewSet):
    serializer_class = ListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsLandlordOwnerOrReadOnly]
    filterset_class = ListingFilter
    search_fields = ["title", "description"]
    ordering_fields = ["price", "created_at", "views_count", "reviews_count", "average_rating"]
    ordering = ["-created_at"]

    def get_queryset(self):
        listings = Listing.objects.select_related("owner").annotate(
            views_count=Count("views", distinct=True),
            reviews_count=Count("reviews", distinct=True),
            average_rating=Avg("reviews__rating"),
        )

        # Для восстановления владелец получает только свои удалённые объявления.
        if getattr(self, "action", None) == "restore":
            if not self.request.user.is_authenticated:
                return Listing.objects.none()
            return listings.filter(
                owner=self.request.user,
                is_deleted=True,
            )

        # В обычных запросах удалённые объявления недоступны.
        listings = listings.filter(is_deleted=False)

        # Неактивные объявления видит только их владелец.
        if self.request.user.is_authenticated:
            return listings.filter(
                Q(is_active=True) | Q(owner=self.request.user)
            ).distinct()

        return listings.filter(is_active=True)

    def perform_create(self, serializer):
        if not self.request.user.groups.filter(name="Landlord").exists():
            raise PermissionDenied("Создавать объявления может только арендодатель.")
        serializer.save(owner=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        listing = self.get_object()
        ListingService.record_view(
            listing,
            request.user if request.user.is_authenticated else None,
            request.META.get("REMOTE_ADDR", ""),
            request.META.get("HTTP_USER_AGENT", ""),
        )
        if request.user.is_authenticated:
            from apps.history.services.history_service import HistoryService
            HistoryService.save_listing_visit(request.user, listing)
        serializer = self.get_serializer(listing)
        return response.Response(serializer.data)

    def list(self, request, *args, **kwargs):
        search_text = request.query_params.get("search", "").strip()
        if request.user.is_authenticated and search_text:
            HistoryService.save_search(request.user, search_text)
        return super().list(request, *args, **kwargs)

    def perform_update(self, serializer):
        instance = self.get_object()
        self._updated_listing = ListingService.update_listing(
            instance, serializer.validated_data
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return response.Response(self.get_serializer(self._updated_listing).data)

    def perform_destroy(self, instance):
        # Мягкое удаление: строка остаётся в MySQL.
        ListingService.soft_delete(instance)

    @decorators.action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        # Восстановить объявление может только его владелец.
        listing = self.get_object()
        if listing.owner_id != request.user.id:
            raise PermissionDenied("Восстановить можно только своё объявление.")
        if not listing.is_deleted:
            return response.Response(
                {"message": "Объявление не было удалено."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ListingService.restore(listing)
        return response.Response(
            {"message": "Объявление восстановлено."},
            status=status.HTTP_200_OK,
        )

    @decorators.action(detail=False, methods=["get"], permission_classes=[permissions.AllowAny])
    def popular(self, request):
        queryset = ListingService.popular_listings()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        return response.Response(self.get_serializer(queryset, many=True).data)
