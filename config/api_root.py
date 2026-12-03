from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, inline_serializer


class ApiRootView(APIView):
    """Краткий список основных адресов API."""

    authentication_classes = []
    permission_classes = []

    @extend_schema(
        responses=inline_serializer(
            name="ApiRootResponse",
            fields={
                "project": serializers.CharField(),
                "message": serializers.CharField(),
                "endpoints": serializers.DictField(
                    child=serializers.CharField()
                ),
            },
        )
    )
    def get(self, request):
        return Response({
            "project": "Rent Home API",
            "message": "Добро пожаловать в API проекта аренды жилья.",
            "endpoints": {
                "registration": "/api/auth/register/",
                "login": "/api/auth/login/",
                "logout": "/api/auth/logout/",
                "refresh": "/api/auth/refresh/",
                "listings": "/api/listings/",
                "popular_listings": "/api/listings/popular/",
                "reservations": "/api/reservations/",
                "reviews": "/api/reviews/",
                "history": "/api/history/",
                "admin": "/admin/",
            },
        })
