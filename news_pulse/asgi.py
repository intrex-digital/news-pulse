"""ASGI config for News Pulse."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "news_pulse.settings.prod")

application = get_asgi_application()
