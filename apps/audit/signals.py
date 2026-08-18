"""Audit signals for authentication events."""
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver

from apps.audit.utils import log_action


@receiver(user_logged_in)
def on_login(sender, request, user, **kwargs):
    log_action(action="login", entity_type="auth.user", entity_id=user.pk, request=request)


@receiver(user_logged_out)
def on_logout(sender, request, user, **kwargs):
    log_action(action="logout", entity_type="auth.user", entity_id=user.pk if user else "", request=request)
