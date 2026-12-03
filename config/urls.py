from django.contrib import admin
from django.urls import include, path
from config.api_root import ApiRootView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
urlpatterns = [
    path("api/", ApiRootView.as_view(), name="api-root"),
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/listings/", include("apps.listings.urls")),
    path("api/reservations/", include("apps.reservations.urls")),
    path("api/reviews/", include("apps.reviews.urls")),
    path("api/history/", include("apps.history.urls")),
path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
path("api/schema/swagger-ui/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
