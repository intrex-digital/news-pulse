"""RBAC helpers built on top of Django Groups.

Predefined roles (groups):
  * admin          — full control
  * ticker_agent   — manage Tickers
  * justin_agent   — manage Justins (lower-thirds)
  * auditor        — read-only + audit access
"""
from functools import wraps

from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest

ROLE_ADMIN = "admin"
ROLE_TICKER_AGENT = "ticker_agent"
ROLE_JUSTIN_AGENT = "justin_agent"
ROLE_AUDITOR = "auditor"

ALL_ROLES = [ROLE_ADMIN, ROLE_TICKER_AGENT, ROLE_JUSTIN_AGENT, ROLE_AUDITOR]


def get_user_roles(user) -> list[str]:
    """Return the list of role names assigned to a user.

    Superusers implicitly hold the ``admin`` role even if no group is
    explicitly assigned, so admin-only views stay reachable.
    """
    if not user or not user.is_authenticated:
        return []
    roles = list(user.groups.values_list("name", flat=True))
    if user.is_superuser and ROLE_ADMIN not in roles:
        roles.append(ROLE_ADMIN)
    return roles


def get_primary_role(user) -> str | None:
    """Return the highest-privilege role for a user, if any."""
    roles = get_user_roles(user)
    for role in [ROLE_ADMIN, ROLE_TICKER_AGENT, ROLE_JUSTIN_AGENT, ROLE_AUDITOR]:
        if role in roles:
            return role
    return roles[0] if roles else None


def has_role(user, roles) -> bool:
    """Check whether the user has at least one of the given roles."""
    if not roles:
        return True
    allowed = set(roles)
    if ROLE_ADMIN in allowed:
        allowed.add(ROLE_ADMIN)
    return bool(allowed & set(get_user_roles(user)))


def role_required(*roles):
    """View decorator restricting access to users with one of ``roles``.

    Admin always passes. Raises ``PermissionDenied`` otherwise.
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request: HttpRequest, *args, **kwargs):
            if not request.user.is_authenticated:
                from django.contrib.auth.views import redirect_to_login

                return redirect_to_login(request.get_full_path())
            if ROLE_ADMIN in get_user_roles(request.user):
                return view_func(request, *args, **kwargs)
            if not has_role(request.user, roles):
                raise PermissionDenied("You do not have permission to access this resource.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def seed_default_groups() -> None:
    """Create default role groups (idempotent)."""
    for role in ALL_ROLES:
        Group.objects.get_or_create(name=role)


def assign_role(user, role: str) -> None:
    """Assign a single role to a user (replacing other role groups)."""
    if role not in ALL_ROLES:
        raise ValueError(f"Unknown role: {role}")
    group = Group.objects.get(name=role)
    user.groups.set([group])
