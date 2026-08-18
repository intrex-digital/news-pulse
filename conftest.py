"""Pytest bootstrap: point tests at a local SQLite DB and a dev secret."""
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "news_pulse.settings.dev")
os.environ.setdefault("DATABASE_URL", "sqlite:///test_news_pulse.sqlite3")
os.environ.setdefault("SECRET_KEY", "test-secret-key")
