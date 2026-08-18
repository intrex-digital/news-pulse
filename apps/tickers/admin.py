from django.contrib import admin

from apps.core.admin import BaseModelAdmin
from apps.tickers.models import Ticker


@admin.register(Ticker)
class TickerAdmin(BaseModelAdmin):
    list_display = ("__str__", "status", "priority", "style", "approved_by", "scheduled_start", "created_at")
    list_filter = BaseModelAdmin.list_filter + ("status", "style")
    search_fields = ("text",)
    readonly_fields = BaseModelAdmin.readonly_fields + ("approved_by", "approved_at", "id")
