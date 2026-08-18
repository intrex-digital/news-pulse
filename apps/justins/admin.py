from django.contrib import admin

from apps.core.admin import BaseModelAdmin
from apps.justins.models import Justin


@admin.register(Justin)
class JustinAdmin(BaseModelAdmin):
    list_display = ("__str__", "template", "status", "priority", "style", "approved_by", "created_at")
    list_filter = BaseModelAdmin.list_filter + ("status", "template", "style")
    search_fields = ("headline", "subtext")
    readonly_fields = BaseModelAdmin.readonly_fields + ("approved_by", "approved_at", "id")
