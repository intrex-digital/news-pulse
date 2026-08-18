"""DataLink connection profile model.

Each record describes how the CG DataLink server should connect to THIS
application's PostgreSQL database to pull live ticker/justin rows. The DB
password is stored encrypted (see ``apps.datalink.crypto``).
"""
import uuid

from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel
from apps.datalink.crypto import decrypt_secret, encrypt_secret


class DataLinkConnection(BaseModel):
    """Encrypted connection profile handed to the CG DataLink server."""

    name = models.CharField(max_length=100, unique=True, help_text="Friendly name for this CG connection.")
    host = models.CharField(max_length=255, help_text="Database host the CG server should connect to.")
    port = models.IntegerField(default=5432)
    db_name = models.CharField(max_length=128, help_text="Target database name.")
    db_user = models.CharField(max_length=128, help_text="Read-only DB role for the CG server.")
    password_enc = models.TextField(help_text="Encrypted DB password (never stored in plaintext).")
    enabled = models.BooleanField(default=True, db_index=True)
    description = models.TextField(blank=True)
    last_sync_at = models.DateTimeField(null=True, blank=True, help_text="Last successful connectivity check.")
    last_sync_error = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "DataLink Connection"
        verbose_name_plural = "DataLink Connections"

    def __str__(self) -> str:
        return f"{self.name} ({self.db_user}@{self.host}:{self.port})"

    # ----- password handling -----
    def set_password(self, plaintext: str) -> None:
        """Encrypt and store a new plaintext password."""
        self.password_enc = encrypt_secret(plaintext)

    @property
    def password(self) -> str:
        """Decrypted password (use only in export / connectivity checks)."""
        return decrypt_secret(self.password_enc)

    def mask_password(self) -> str:
        return "•" * 12
