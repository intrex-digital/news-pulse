"""Root URL configuration for News Pulse."""
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.tickers.api import LiveTickerViewSet
from apps.justins.api import LiveJustinViewSet

api_router = DefaultRouter()
api_router.register(r"tickers", LiveTickerViewSet, basename="ticker")
api_router.register(r"justins", LiveJustinViewSet, basename="justin")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("audit/", include("apps.audit.urls")),
    path("tickers/", include("apps.tickers.urls")),
    path("justins/", include("apps.justins.urls")),
    path("datalink/", include("apps.datalink.urls")),
    path("api/v1/", include(api_router.urls)),
    path("", include("apps.core.urls")),
]
