from rest_framework import generics, permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.history.models import SearchHistory, ListingVisitHistory
from apps.history.serializers import SearchHistorySerializer, ListingVisitHistorySerializer
from apps.history.services.history_service import HistoryService
from drf_spectacular.utils import extend_schema

class PopularSearchSerializer(serializers.Serializer):
    query = serializers.CharField()
    total = serializers.IntegerField()

class SearchHistoryView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SearchHistorySerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return SearchHistory.objects.none()

        return SearchHistory.objects.filter(user=self.request.user)


class ListingVisitHistoryView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ListingVisitHistorySerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ListingVisitHistory.objects.none()

        return ListingVisitHistory.objects.filter(
            user=self.request.user
        ).select_related("listing")


class PopularSearchView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=PopularSearchSerializer(many=True))
    def get(self, request):
        return Response(list(HistoryService.popular_searches()[:10]))
