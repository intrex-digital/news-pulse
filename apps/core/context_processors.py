"""Template context processor exposing theme + nav configuration."""
from django.conf import settings

from apps.core.permissions import ROLE_ADMIN, get_user_roles

ALL_NAV_ITEMS = [
    {"label": "Dashboard", "url": "/", "icon": "grid-1x2"},
    {"label": "Ticker Board", "url": "/tickers/", "icon": "type"},
    {"label": "Justin Board", "url": "/justins/", "icon": "card-heading"},
    {"label": "DataLink", "url": "/datalink/", "icon": "plug"},
    {"label": "Users", "url": "/accounts/users/", "icon": "people"},
    {"label": "Audit Logs", "url": "/audit/", "icon": "shield-check"},
]


def _can_see(url: str, roles: set) -> bool:
    """Visibility rules for nav items based on RBAC roles."""
    is_admin = ROLE_ADMIN in roles
    if url == "/accounts/users/":
        return is_admin
    if url == "/audit/":
        return is_admin or "auditor" in roles
    if url == "/datalink/":
        return is_admin
    if url.startswith("/tickers/"):
        return is_admin or "ticker_agent" in roles
    if url.startswith("/justins/"):
        return is_admin or "justin_agent" in roles
    return True  # Dashboard is always visible when authenticated


def theme_context(request):
    """Provide global UI context to all templates."""
    roles = set(get_user_roles(request.user)) if request.user.is_authenticated else set()
    nav_items = [item for item in ALL_NAV_ITEMS if _can_see(item["url"], roles)]
    return {
        "SITE_NAME": "News Pulse",
        "THEME_DEFAULT": getattr(settings, "THEME_DEFAULT", "dark"),
        "NAV_ITEMS": nav_items,
    }
