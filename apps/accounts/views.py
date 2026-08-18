"""User management views with RBAC enforcement."""
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import CreateView, ListView, UpdateView

from apps.core.permissions import ALL_ROLES, ROLE_ADMIN, assign_role, get_user_roles


class RoleLoginView(LoginView):
    """Branded login screen."""

    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class RoleLogoutView(LogoutView):
    next_page = reverse_lazy("accounts:login")


@method_decorator(login_required, name="dispatch")
class UserListView(ListView):
    """List all users (Admin / Auditor only)."""

    model = User
    template_name = "accounts/user_list.html"
    context_object_name = "users"
    paginate_by = 25

    def dispatch(self, request, *args, **kwargs):
        roles = get_user_roles(request.user)
        if ROLE_ADMIN not in roles and "auditor" not in roles:
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return User.objects.all().order_by("username")


class UserCreateView(CreateView):
    """Create a user and assign a single role."""

    model = User
    form_class = UserCreationForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("accounts:user_list")

    def dispatch(self, request, *args, **kwargs):
        if ROLE_ADMIN not in get_user_roles(request.user):
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        role = self.request.POST.get("role", "auditor")
        assign_role(self.object, role)
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["role_choices"] = ALL_ROLES
        return ctx


class UserUpdateView(UpdateView):
    """Edit an existing user (admin only)."""

    model = User
    fields = ["username", "email", "first_name", "last_name", "is_active", "is_staff"]
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("accounts:user_list")

    def dispatch(self, request, *args, **kwargs):
        if ROLE_ADMIN not in get_user_roles(request.user):
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["editing"] = True
        ctx["role_choices"] = ALL_ROLES
        ctx["current_role"] = get_user_roles(self.object)[0] if get_user_roles(self.object) else "auditor"
        return ctx

    def form_valid(self, form):
        response = super().form_valid(form)
        role = self.request.POST.get("role")
        if role:
            assign_role(self.object, role)
        return response
