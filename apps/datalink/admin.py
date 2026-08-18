from django.contrib import admin

from apps.core.admin import BaseModelAdmin
from apps.datalink.models import DataLinkConnection


@admin.register(DataLinkConnection)
class DataLinkConnectionAdmin(BaseModelAdmin):
    list_display = ("name", "db_user", "host", "port", "enabled", "last_sync_at", "created_at")
    list_filter = BaseModelAdmin.list_filter + ("enabled",)
    search_fields = ("name", "host", "db_user")
    readonly_fields = BaseModelAdmin.readonly_fields + ("password_enc", "last_sync_at", "last_sync_error", "id")
