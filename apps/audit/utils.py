"""Utility to record audit events from anywhere in the application."""
import json

from django.http import HttpRequest

from apps.audit.models import AuditLog


def _extract_ip(request: HttpRequest | None) -> str | None:
    if not request:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_action(
    *,
    action: str,
    entity_type: str = "",
    entity_id: str | int = "",
    description: str = "",
    changes: dict | None = None,
    request: HttpRequest | None = None,
    actor=None,
) -> AuditLog:
    """Persist an audit record.

    ``actor`` is taken from ``request.user`` when not explicitly provided.
    """
    user = actor or (request.user if request and getattr(request, "user", None) else None)
    return AuditLog.objects.create(
        actor=user if (user and user.is_authenticated) else None,
        actor_username=user.username if (user and user.is_authenticated) else "system",
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id != "" else "",
        description=description,
        changes=changes or {},
        ip_address=_extract_ip(request),
    )
