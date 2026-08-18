from django.contrib import admin

from apps.core.models import BaseModel  # noqa: F401  (re-export for convenience)


class BaseModelAdmin(admin.ModelAdmin):
    """Common admin behaviour for audit-trailed models."""

    readonly_fields = ("created_at", "updated_at", "created_by", "updated_by")
    list_filter = ("is_deleted", "created_at")
