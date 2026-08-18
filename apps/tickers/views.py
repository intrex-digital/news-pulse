"""Ticker board views: list, CRUD and workflow transitions with RBAC."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.permissions import ROLE_ADMIN, get_user_roles, role_required
from apps.tickers import services
from apps.tickers.forms import TickerForm
from apps.tickers.models import (
    STATUS_APPROVED,
    STATUS_AIRED,
    STATUS_DRAFT,
    STATUS_ON_AIR,
    STATUS_PENDING,
    STATUS_REJECTED,
    Ticker,
    TICKER_STATUS_CHOICES,
)

# Roles that may author/manage tickers.
MANAGER_ROLES = [ROLE_ADMIN, "ticker_agent"]


# ---------------------------------------------------------------- Board
@login_required
def ticker_board(request):
    """Filterable, sortable board of all (non-deleted) tickers."""
    qs = Ticker.objects.active().select_related("created_by", "approved_by")

    status = request.GET.get("status")
    if status:
        qs = qs.filter(status=status)

    q = request.GET.get("q")
    if q:
        qs = qs.filter(text__icontains=q)

    order = request.GET.get("order", "priority")
    if order not in ("priority", "created_at", "scheduled_start", "status"):
        order = "priority"
    direction = "-" if request.GET.get("dir") != "asc" else ""
    qs = qs.order_by(f"{direction}{order}")

    context = {
        "page_title": "Ticker Board",
        "tickers": qs[:500],
        "statuses": TICKER_STATUS_CHOICES,
        "selected_status": status or "",
        "q": q or "",
        "order": order,
        "dir": request.GET.get("dir", "desc"),
        "can_manage": bool(set(MANAGER_ROLES) & set(get_user_roles(request.user))),
        "can_approve": ROLE_ADMIN in get_user_roles(request.user),
    }
    return render(request, "tickers/board.html", context)


# ---------------------------------------------------------------- CRUD
@role_required(*MANAGER_ROLES)
def ticker_create(request):
    if request.method == "POST":
        form = TickerForm(request.POST)
        if form.is_valid():
            services.create_ticker(user=request.user, **form.cleaned_data)
            messages.success(request, "Ticker created as draft.")
            return redirect("tickers:board")
    else:
        form = TickerForm()
    return render(request, "tickers/form.html", {"page_title": "New Ticker", "form": form})


@role_required(*MANAGER_ROLES)
def ticker_edit(request, pk):
    ticker = get_object_or_404(Ticker, pk=pk, is_deleted=False)
    if request.method == "POST":
        form = TickerForm(request.POST, instance=ticker)
        if form.is_valid():
            try:
                services.update_ticker(ticker, user=request.user, **form.cleaned_data)
                messages.success(request, "Ticker updated.")
                return redirect("tickers:board")
            except ValueError as exc:
                messages.error(request, str(exc))
    else:
        form = TickerForm(instance=ticker)
    return render(request, "tickers/form.html", {"page_title": "Edit Ticker", "form": form, "ticker": ticker})


# ---------------------------------------------------------------- Workflow
@role_required(*MANAGER_ROLES)
def ticker_transition(request, pk, action):
    """Handle submit / approve / reject / on_air / aired / recall / delete."""
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")
    ticker = get_object_or_404(Ticker, pk=pk, is_deleted=False)
    user = request.user

    approve_only = action in ("approve", "reject")
    if approve_only and ROLE_ADMIN not in get_user_roles(user):
        raise PermissionDenied("Only admins can approve/reject tickers.")

    try:
        if action == "submit":
            services.submit_for_approval(ticker, user=user)
            messages.success(request, "Submitted for approval.")
        elif action == "approve":
            services.approve_ticker(ticker, user=user)
            messages.success(request, "Ticker approved.")
        elif action == "reject":
            services.reject_ticker(ticker, user=user, reason=request.POST.get("reason", ""))
            messages.success(request, "Ticker rejected.")
        elif action == "on_air":
            services.set_on_air(ticker, user=user)
            messages.success(request, "Ticker is now ON AIR.")
        elif action == "aired":
            services.set_aired(ticker, user=user)
            messages.success(request, "Ticker marked aired.")
        elif action == "recall":
            services.recall_ticker(ticker, user=user)
            messages.success(request, "Ticker recalled to draft.")
        elif action == "delete":
            services.delete_ticker(ticker, user=user)
            messages.success(request, "Ticker deleted.")
        else:
            return HttpResponseBadRequest("Unknown action")
    except ValueError as exc:
        messages.error(request, str(exc))

    return redirect("tickers:board")
