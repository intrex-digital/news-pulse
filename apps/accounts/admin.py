from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from apps.core.permissions import ALL_ROLES, ROLE_ADMIN

User = get_user_model()


admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "email", "is_active", "is_staff", "get_roles", "last_login")
    list_filter = UserAdmin.list_filter + ("groups",)

    @admin.display(description="Roles")
    def get_roles(self, obj):
        return ", ".join(obj.groups.values_list("name", flat=True)) or "—"
