from django.apps import AppConfig


class TickersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tickers"
    verbose_name = "Ticker Board"
