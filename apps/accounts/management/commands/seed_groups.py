"""Management command to seed default RBAC role groups."""
from django.core.management.base import BaseCommand

from apps.core.permissions import seed_default_groups


class Command(BaseCommand):
    help = "Create the default News Pulse role groups (admin, ticker_agent, justin_agent, auditor)."

    def handle(self, *args, **options):
        seed_default_groups()
        self.stdout.write(self.style.SUCCESS("Default role groups ensured."))
