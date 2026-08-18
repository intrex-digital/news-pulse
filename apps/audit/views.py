from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render

from apps.audit.models import AuditLog
from apps.core.permissions import get_user_roles


@login_required
def audit_list(request):
    """Read-only audit log viewer (Admin / Auditor)."""
    roles = get_user_roles(request.user)
    if "auditor" not in roles and "admin" not in roles:
        raise PermissionDenied

    qs = AuditLog.objects.all()
    action = request.GET.get("action")
    if action:
        qs = qs.filter(action=action)

    logs = qs.select_related("actor")[:200]
    context = {
        "page_title": "Audit Logs",
        "logs": logs,
        "actions": AuditLog.ACTION_CHOICES,
    }
    return render(request, "audit/audit_list.html", context)


@login_required
def audit_export(request):
    """Export the (optionally filtered) audit log as CSV."""
    roles = get_user_roles(request.user)
    if "auditor" not in roles and "admin" not in roles:
        raise PermissionDenied

    qs = AuditLog.objects.all()
    action = request.GET.get("action")
    if action:
        qs = qs.filter(action=action)
    qs = qs.select_related("actor").order_by("-timestamp")[:5000]

    import csv

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="audit_log.csv"'
    writer = csv.writer(response)
    writer.writerow(["timestamp", "actor", "action", "entity_type", "entity_id", "description", "ip_address"])
    for log in qs:
        writer.writerow([
            log.timestamp.isoformat() if log.timestamp else "",
            log.actor_username,
            log.action,
            log.entity_type,
            log.entity_id,
            log.description,
            log.ip_address or "",
        ])
    return response
