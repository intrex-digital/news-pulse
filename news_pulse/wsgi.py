"""WSGI config for News Pulse."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "news_pulse.settings.prod")

application = get_wsgi_application()
