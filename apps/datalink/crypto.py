"""Fernet-based encryption for DataLink database credentials.

The CG DataLink server needs DB credentials to pull ticker/justin rows. Those
secrets are encrypted at rest with a key that lives ONLY in the environment
(``DATALINK_FERNET_KEY``) — never in the database or source control.
"""
from django.conf import settings
from cryptography.fernet import Fernet, InvalidToken


def _get_fernet() -> Fernet:
    key = getattr(settings, "DATALINK_FERNET_KEY", "")
    if not key:
        raise RuntimeError(
            "DATALINK_FERNET_KEY is not configured. Generate one with "
            "`python manage.py generate_datalink_key` and store it in the environment."
        )
    if isinstance(key, bytes):
        key = key.decode()
    return Fernet(key)


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a plaintext secret; returns a Fernet token string."""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(token: str) -> str:
    """Decrypt a Fernet token; raises on tamper/invalid key."""
    try:
        return _get_fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise RuntimeError("Unable to decrypt DataLink secret") from exc
