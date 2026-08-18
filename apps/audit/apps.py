from django.apps import AppConfig


class AuditConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.audit"
    verbose_name = "Audit Logs"

    def ready(self):
        # Connect authentication audit signals.
        from apps.audit import signals  # noqa: F401
