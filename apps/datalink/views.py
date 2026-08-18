"""DataLink Manager views: list, CRUD, connectivity test, credential export.

Access is restricted to admins because the stored credentials are highly
sensitive (they grant read access to the broadcast database).
"""
from django.contrib import messages
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.permissions import ROLE_ADMIN, role_required
from apps.datalink import services
from apps.datalink.forms import DataLinkForm
from apps.datalink.models import DataLinkConnection


@role_required(ROLE_ADMIN)
def datalink_list(request):
    conns = DataLinkConnection.objects.active().select_related("created_by").order_by("name")
    context = {"page_title": "DataLink Manager", "connections": conns}
    return render(request, "datalink/board.html", context)


@role_required(ROLE_ADMIN)
def datalink_create(request):
    if request.method == "POST":
        form = DataLinkForm(request.POST)
        if form.is_valid():
            services.create_connection(user=request.user, **form.cleaned_data)
            messages.success(request, "DataLink connection created.")
            return redirect("datalink:board")
    else:
        form = DataLinkForm()
    return render(request, "datalink/form.html", {"page_title": "New DataLink Connection", "form": form})


@role_required(ROLE_ADMIN)
def datalink_edit(request, pk):
    conn = get_object_or_404(DataLinkConnection, pk=pk, is_deleted=False)
    if request.method == "POST":
        form = DataLinkForm(request.POST, instance=conn)
        if form.is_valid():
            data = form.cleaned_data
            password = data.pop("password") or None
            services.update_connection(conn, user=request.user, password=password, **data)
            messages.success(request, "DataLink connection updated.")
            return redirect("datalink:board")
    else:
        form = DataLinkForm(instance=conn)
    return render(request, "datalink/form.html", {"page_title": "Edit Connection", "form": form, "conn": conn})


@role_required(ROLE_ADMIN)
def datalink_test(request, pk):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")
    conn = get_object_or_404(DataLinkConnection, pk=pk, is_deleted=False)
    try:
        services.test_connection(conn)
        services.record_test_result(conn, user=request.user, success=True)
        messages.success(request, f"Connection '{conn.name}' succeeded.")
    except Exception as exc:  # noqa: BLE001
        services.record_test_result(conn, user=request.user, success=False, error=str(exc)[:500])
        messages.error(request, f"Connection failed: {exc}")
    return redirect("datalink:board")


@role_required(ROLE_ADMIN)
def datalink_credentials(request, pk):
    """Show the decrypted credential sheet the CG DataLink server will use."""
    conn = get_object_or_404(DataLinkConnection, pk=pk, is_deleted=False)
    sheet = services.build_credential_sheet(conn)
    grant_sql = services.build_readonly_grant_sql(conn)
    from apps.audit.utils import log_action
    log_action(action="other", entity_type="datalink", entity_id=conn.id,
               description=f"Viewed credentials for: {conn.name}", request=request, actor=request.user)
    context = {"page_title": "CG Credentials", "conn": conn, "sheet": sheet, "grant_sql": grant_sql}
    return render(request, "datalink/credentials.html", context)


@role_required(ROLE_ADMIN)
def datalink_export(request, pk):
    """Download the credential bundle as a plaintext file for the CG operator."""
    conn = get_object_or_404(DataLinkConnection, pk=pk, is_deleted=False)
    sheet = services.build_credential_sheet(conn)
    text = (
        f"# News Pulse — CG DataLink Credentials: {sheet['name']}\n"
        f"host={sheet['host']}\nport={sheet['port']}\n"
        f"database={sheet['database']}\nuser={sheet['user']}\n"
        f"password={sheet['password']}\nsslmode={sheet['sslmode']}\n"
    )
    from apps.audit.utils import log_action
    log_action(action="other", entity_type="datalink", entity_id=conn.id,
               description=f"Exported credentials for: {conn.name}", request=request, actor=request.user)
    response = HttpResponse(text, content_type="text/plain")
    response["Content-Disposition"] = f'attachment; filename="datalink_{conn.name}.txt"'
    return response


@role_required(ROLE_ADMIN)
def datalink_delete(request, pk):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")
    conn = get_object_or_404(DataLinkConnection, pk=pk, is_deleted=False)
    services.delete_connection(conn, user=request.user)
    messages.success(request, "DataLink connection deleted.")
    return redirect("datalink:board")
