"""Core views: dashboard landing page."""
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_protect

from apps.audit.models import AuditLog
from apps.core.permissions import get_user_roles
from apps.datalink.models import DataLinkConnection
from apps.justins.models import Justin, STATUS_ON_AIR
from apps.tickers.models import Ticker

# Statuses a CG DataLink server should consider "broadcastable" for tickers.
LIVE_TICKER_STATUSES = ["approved", "on_air"]


@login_required
def dashboard(request):
    """Render the main dashboard with live KPI counts."""
    roles = get_user_roles(request.user)

    live_tickers = Ticker.objects.active().filter(status__in=LIVE_TICKER_STATUSES).count()
    on_air_justins = Justin.objects.active().filter(status=STATUS_ON_AIR).count()
    pending = (
        Ticker.objects.active().filter(status="pending").count()
        + Justin.objects.active().filter(status="pending").count()
    )
    active_datalinks = DataLinkConnection.objects.active().filter(enabled=True).count()

    recent = AuditLog.objects.select_related("actor").all()[:8]

    context = {
        "page_title": "Dashboard",
        "roles": roles,
        "kpis": [
            {"label": "Live Tickers", "value": live_tickers, "icon": "broadcast", "tone": "primary",
             "url": "/tickers/?status=approved"},
            {"label": "On-Air Justins", "value": on_air_justins, "icon": "card-heading", "tone": "secondary",
             "url": "/justins/?status=on_air"},
            {"label": "Pending Approval", "value": pending, "icon": "hourglass-split", "tone": "warning",
             "url": "/tickers/?status=pending"},
            {"label": "Active DataLinks", "value": active_datalinks, "icon": "plug", "tone": "info",
             "url": "/datalink/"},
        ],
        "recent_activity": recent,
    }
    return render(request, "core/dashboard.html", context)


@csrf_protect
def theme_set(request):
    """Persist the user's theme preference in the session."""
    if request.method == "POST":
        theme = request.GET.get("theme") or request.POST.get("theme")
        if theme in ("light", "dark"):
            request.session["theme"] = theme
    return HttpResponse("ok")
