"""Justin board views: list, CRUD and workflow transitions with RBAC."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.permissions import ROLE_ADMIN, get_user_roles, role_required
from apps.justins import services
from apps.justins.forms import JustinForm
from apps.justins.models import Justin, JUSTIN_STATUS_CHOICES

MANAGER_ROLES = [ROLE_ADMIN, "justin_agent"]


@login_required
def justin_board(request):
    qs = Justin.objects.active().select_related("created_by", "approved_by")

    status = request.GET.get("status")
    if status:
        qs = qs.filter(status=status)
    q = request.GET.get("q")
    if q:
        qs = qs.filter(headline__icontains=q)

    order = request.GET.get("order", "priority")
    if order not in ("priority", "created_at", "scheduled_start", "status"):
        order = "priority"
    direction = "-" if request.GET.get("dir") != "asc" else ""
    qs = qs.order_by(f"{direction}{order}")

    context = {
        "page_title": "Justin Board",
        "justins": qs[:500],
        "statuses": JUSTIN_STATUS_CHOICES,
        "selected_status": status or "",
        "q": q or "",
        "order": order,
        "dir": request.GET.get("dir", "desc"),
        "can_manage": bool(set(MANAGER_ROLES) & set(get_user_roles(request.user))),
        "can_approve": ROLE_ADMIN in get_user_roles(request.user),
    }
    return render(request, "justins/board.html", context)


@role_required(*MANAGER_ROLES)
def justin_create(request):
    if request.method == "POST":
        form = JustinForm(request.POST)
        if form.is_valid():
            services.create_justin(user=request.user, **form.cleaned_data)
            messages.success(request, "Justin created as draft.")
            return redirect("justins:board")
    else:
        form = JustinForm()
    return render(request, "justins/form.html", {"page_title": "New Justin", "form": form})


@role_required(*MANAGER_ROLES)
def justin_edit(request, pk):
    justin = get_object_or_404(Justin, pk=pk, is_deleted=False)
    if request.method == "POST":
        form = JustinForm(request.POST, instance=justin)
        if form.is_valid():
            try:
                services.update_justin(justin, user=request.user, **form.cleaned_data)
                messages.success(request, "Justin updated.")
                return redirect("justins:board")
            except ValueError as exc:
                messages.error(request, str(exc))
    else:
        form = JustinForm(instance=justin)
    return render(request, "justins/form.html", {"page_title": "Edit Justin", "form": form, "justin": justin})


@role_required(*MANAGER_ROLES)
def justin_transition(request, pk, action):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")
    justin = get_object_or_404(Justin, pk=pk, is_deleted=False)
    user = request.user

    if action in ("approve", "reject") and ROLE_ADMIN not in get_user_roles(user):
        raise PermissionDenied("Only admins can approve/reject justins.")

    try:
        if action == "submit":
            services.submit_for_approval(justin, user=user)
            messages.success(request, "Submitted for approval.")
        elif action == "approve":
            services.approve_justin(justin, user=user)
            messages.success(request, "Justin approved.")
        elif action == "reject":
            services.reject_justin(justin, user=user, reason=request.POST.get("reason", ""))
            messages.success(request, "Justin rejected.")
        elif action == "on_air":
            services.set_on_air(justin, user=user)
            messages.success(request, "Justin is now ON AIR.")
        elif action == "aired":
            services.set_aired(justin, user=user)
            messages.success(request, "Justin marked aired.")
        elif action == "recall":
            services.recall_justin(justin, user=user)
            messages.success(request, "Justin recalled to draft.")
        elif action == "delete":
            services.delete_justin(justin, user=user)
            messages.success(request, "Justin deleted.")
        else:
            return HttpResponseBadRequest("Unknown action")
    except ValueError as exc:
        messages.error(request, str(exc))

    return redirect("justins:board")
