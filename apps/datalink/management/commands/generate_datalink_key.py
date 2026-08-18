"""Generate a Fernet key for DataLink credential encryption."""
from cryptography.fernet import Fernet
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Generate a DATALINK_FERNET_KEY value for encrypting DataLink credentials."

    def handle(self, *args, **options):
        key = Fernet.generate_key().decode()
        self.stdout.write(self.style.SUCCESS("Add the following to your environment (.env / secret):"))
        self.stdout.write("")
        self.stdout.write(f"DATALINK_FERNET_KEY={key}")
        self.stdout.write("")
        self.stdout.write(self.style.WARNING("Store this secret securely; it cannot be recovered."))
