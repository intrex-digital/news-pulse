"""Middleware that attaches the active user's primary role to the request."""
from django.utils.functional import SimpleLazyObject

from apps.core.permissions import get_primary_role


def _get_primary_role(request):
    if not hasattr(request, "user") or not request.user.is_authenticated:
        return None
    return get_primary_role(request.user)


class RoleContextMiddleware:
    """Expose ``request.role`` for views and templates."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.role = SimpleLazyObject(lambda: _get_primary_role(request))
        return self.get_response(request)
